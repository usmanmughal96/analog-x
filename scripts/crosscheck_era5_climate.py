#!/usr/bin/env python3
"""Cross-check NASA POWER shortlist climate decisions against independent ERA5.

This is a bounded, stratified source-sensitivity diagnostic, not model
validation, local weather observation, or a replacement for the published
NASA POWER screen. It selects every NASA POWER climate-screen exclusion plus
four systematic passing controls for each target (13 locations total).

ERA5 daily data are requested at the nearest native 0.25-degree grid cell.
Elevation downscaling is explicitly disabled. The 2001-2025 interval matches
the climatology period reported by the committed NASA POWER snapshot.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import statistics
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
SCREEN = ROOT / "data/global_discovery/environmental_screen.json"
OUTPUT = ROOT / "data/validation/era5_climate_crosscheck.json"
API = "https://archive-api.open-meteo.com/v1/archive"
START_DATE = date(2001, 1, 1)
END_DATE = date(2025, 12, 31)
DAILY_FIELDS = {
    "precipitation_sum": "precipitation_mm_day",
    "relative_humidity_2m_mean": "relative_humidity_2m_pct",
    "temperature_2m_mean": "air_temperature_2m_c",
}
PRECIP_LIMIT_MM_DAY = 1.0
RH_LIMIT_PERCENT = 65.0
MIN_DAILY_COVERAGE_PERCENT = 99.5
SAMPLES_PER_TARGET = 4
MAX_ESTIMATED_FREE_CALLS = 9_000
USER_AGENT = "ANALOG-X/1.0 (open scientific climate-source comparison)"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def finite_number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def expected_dates() -> list[str]:
    result: list[str] = []
    current = START_DATE
    while current <= END_DATE:
        result.append(current.isoformat())
        current += timedelta(days=1)
    return result


EXPECTED_DATES = expected_dates()
EXPECTED_DAYS = len(EXPECTED_DATES)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    rad = math.radians
    dlat = rad(lat2 - lat1)
    dlon = rad(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(rad(lat1)) * math.cos(rad(lat2)) * math.sin(dlon / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(min(1.0, max(0.0, a))))


def _systematic_sample(rows: list[dict[str, Any]], count: int) -> list[dict[str, Any]]:
    """Select deterministic, near-evenly-spaced controls from screen rank order."""
    ordered = sorted(rows, key=lambda row: (int(row.get("screen_rank", 10**9)), str(row.get("id", ""))))
    if count < 1 or len(ordered) < count:
        raise ValueError(f"Need at least {count} climate-pass controls; found {len(ordered)}")
    indices = [int(math.floor((i + 0.5) * len(ordered) / count)) for i in range(count)]
    chosen = [ordered[index] for index in indices]
    if len({row.get("id") for row in chosen}) != count:
        raise ValueError("Systematic sample produced duplicate candidate IDs")
    return chosen


def select_sample(screen: dict[str, Any], samples_per_target: int = SAMPLES_PER_TARGET) -> list[dict[str, Any]]:
    """Return all current POWER failures and systematic pass controls, by target."""
    selected: list[dict[str, Any]] = []
    for target in ("moon", "mars"):
        target_data = screen.get("targets", {}).get(target, {})
        surface = target_data.get("surface_candidates", [])
        failed = [
            row for row in surface
            if row.get("climate_status") == "climate_filter_failed"
        ]
        passed = target_data.get("climate_verified_candidates", [])
        if not failed:
            raise ValueError(f"No NASA POWER climate-screen exclusions found for {target}")
        chosen_passes = _systematic_sample(passed, samples_per_target)
        selected.extend({**row, "target": target, "power_screen_decision": "fail"} for row in
                        sorted(failed, key=lambda row: (int(row.get("surface_screen_rank", 10**9)), str(row.get("id", "")))))
        selected.extend({**row, "target": target, "power_screen_decision": "pass"} for row in chosen_passes)
    ids = [str(row.get("id")) for row in selected]
    if len(ids) != len(set(ids)):
        raise ValueError("ERA5 sample contains duplicate candidate IDs across targets")
    return selected


def mean(values: list[float]) -> float | None:
    return statistics.fmean(values) if values else None


def percentile(values: list[float], quantile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * quantile
    lower = math.floor(position)
    upper = math.ceil(position)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def _annual_summaries(times: list[str], series: dict[str, list[float | None]]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, list[float]]] = {}
    for key in DAILY_FIELDS.values():
        grouped[key] = {}
    for i, timestamp in enumerate(times):
        year = timestamp[:4]
        for source_key, output_key in DAILY_FIELDS.items():
            value = series[output_key][i]
            if value is not None:
                grouped[output_key].setdefault(year, []).append(value)

    summaries = []
    for year in sorted(grouped[DAILY_FIELDS["precipitation_sum"]]):
        metrics: dict[str, Any] = {}
        all_coverage: list[int] = []
        for output_key in DAILY_FIELDS.values():
            values = grouped[output_key].get(year, [])
            metrics[output_key] = mean(values)
            all_coverage.append(len(values))
        summaries.append({
            "year": int(year),
            "precipitation_mm_day": metrics["precipitation_mm_day"],
            "relative_humidity_2m_pct": metrics["relative_humidity_2m_pct"],
            "air_temperature_2m_c": metrics["air_temperature_2m_c"],
            "valid_daily_values_by_metric": dict(zip(DAILY_FIELDS.values(), all_coverage)),
        })
    return summaries


def summarize_location(payload: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
    """Validate daily coverage and derive comparable 25-year aggregate metrics."""
    if payload.get("error"):
        raise ValueError(str(payload.get("reason") or payload.get("error")))
    daily = payload.get("daily")
    if not isinstance(daily, dict):
        raise ValueError("ERA5 response has no daily object")
    times = daily.get("time")
    if not isinstance(times, list) or not times:
        raise ValueError("ERA5 response has no daily time axis")
    if len(times) != len(set(times)):
        raise ValueError("ERA5 daily time axis contains duplicate dates")
    if any(not isinstance(value, str) for value in times):
        raise ValueError("ERA5 daily time axis contains non-string dates")
    if times != sorted(times):
        raise ValueError("ERA5 daily time axis is not sorted")

    series: dict[str, list[float | None]] = {}
    for source_key, output_key in DAILY_FIELDS.items():
        values = daily.get(source_key)
        if not isinstance(values, list) or len(values) != len(times):
            raise ValueError(f"ERA5 {source_key} length does not match its time axis")
        series[output_key] = [finite_number(value) for value in values]

    dates_set = set(times)
    expected_set = set(EXPECTED_DATES)
    unexpected_dates = sorted(dates_set - expected_set)
    missing_dates = sorted(expected_set - dates_set)
    coverage: dict[str, Any] = {}
    metric_values: dict[str, list[float]] = {}
    for output_key, values in series.items():
        valid = [value for value in values if value is not None]
        metric_values[output_key] = valid
        coverage[output_key] = {
            "valid_days": len(valid),
            "expected_days": EXPECTED_DAYS,
            "coverage_percent": round(100.0 * len(valid) / EXPECTED_DAYS, 4),
        }

    aggregate = {key: mean(values) for key, values in metric_values.items()}
    coverage_ok = (
        not unexpected_dates
        and all(item["coverage_percent"] >= MIN_DAILY_COVERAGE_PERCENT for item in coverage.values())
    )
    era5_precip = aggregate["precipitation_mm_day"]
    era5_rh = aggregate["relative_humidity_2m_pct"]
    decision = "unresolved"
    if coverage_ok and era5_precip is not None and era5_rh is not None:
        decision = "pass" if era5_precip <= PRECIP_LIMIT_MM_DAY and era5_rh <= RH_LIMIT_PERCENT else "fail"

    annual = _annual_summaries(times, series)
    annual_precip = [row["precipitation_mm_day"] for row in annual if row["precipitation_mm_day"] is not None]
    annual_rh = [row["relative_humidity_2m_pct"] for row in annual if row["relative_humidity_2m_pct"] is not None]
    annual_temp = [row["air_temperature_2m_c"] for row in annual if row["air_temperature_2m_c"] is not None]

    requested_lat = float(candidate["latitude"])
    requested_lon = float(candidate["longitude"])
    grid_lat = finite_number(payload.get("latitude"))
    grid_lon = finite_number(payload.get("longitude"))
    if grid_lat is None or grid_lon is None:
        raise ValueError("ERA5 response omitted the selected grid-cell coordinates")
    grid_distance = haversine_km(requested_lat, requested_lon, grid_lat, grid_lon)

    nasa = candidate.get("nasa_power") or {}
    power_precip = finite_number(nasa.get("annual_precipitation_mm_day"))
    power_rh = finite_number(nasa.get("annual_relative_humidity_percent"))
    power_temp = finite_number(nasa.get("annual_air_temperature_2m_c"))

    differences = {
        "precipitation_mm_day": round(era5_precip - power_precip, 4) if era5_precip is not None and power_precip is not None else None,
        "relative_humidity_2m_pct": round(era5_rh - power_rh, 4) if era5_rh is not None and power_rh is not None else None,
        "air_temperature_2m_c": round(aggregate["air_temperature_2m_c"] - power_temp, 4) if aggregate["air_temperature_2m_c"] is not None and power_temp is not None else None,
    }

    return {
        "state": "processed" if coverage_ok else "insufficient_daily_coverage",
        "candidate_id": candidate["id"],
        "target": candidate["target"],
        "requested_coordinate_wgs84": {"latitude": requested_lat, "longitude": requested_lon},
        "era5_grid_cell": {
            "latitude": grid_lat,
            "longitude": grid_lon,
            "distance_from_candidate_centre_km": round(grid_distance, 3),
            "note": "Nearest native ERA5 grid cell; grid-cell centres can be displaced from the approximate DEM-window centre.",
        },
        "source_data_coverage": {
            "daily_time_steps_returned": len(times),
            "expected_daily_time_steps": EXPECTED_DAYS,
            "missing_expected_dates_count": len(missing_dates),
            "unexpected_dates_count": len(unexpected_dates),
            "missing_dates_preview": missing_dates[:10],
            "coverage_by_metric": coverage,
            "coverage_gate_percent": MIN_DAILY_COVERAGE_PERCENT,
        },
        "era5_2001_2025_daily_means": {
            "precipitation_mm_day": round(era5_precip, 5) if era5_precip is not None else None,
            "relative_humidity_2m_pct": round(era5_rh, 5) if era5_rh is not None else None,
            "air_temperature_2m_c": round(aggregate["air_temperature_2m_c"], 5) if aggregate["air_temperature_2m_c"] is not None else None,
        },
        "annual_variability_across_25_years": {
            "precipitation_mm_day": {
                "year_count": len(annual_precip),
                "p10": percentile(annual_precip, 0.10),
                "median": percentile(annual_precip, 0.50),
                "p90": percentile(annual_precip, 0.90),
                "minimum": min(annual_precip) if annual_precip else None,
                "maximum": max(annual_precip) if annual_precip else None,
            },
            "relative_humidity_2m_pct": {
                "year_count": len(annual_rh),
                "p10": percentile(annual_rh, 0.10),
                "median": percentile(annual_rh, 0.50),
                "p90": percentile(annual_rh, 0.90),
                "minimum": min(annual_rh) if annual_rh else None,
                "maximum": max(annual_rh) if annual_rh else None,
            },
            "air_temperature_2m_c": {
                "year_count": len(annual_temp),
                "p10": percentile(annual_temp, 0.10),
                "median": percentile(annual_temp, 0.50),
                "p90": percentile(annual_temp, 0.90),
                "minimum": min(annual_temp) if annual_temp else None,
                "maximum": max(annual_temp) if annual_temp else None,
            },
        },
        "annual_summaries": annual,
        "nasa_power_2001_2025": {
            "precipitation_mm_day": power_precip,
            "relative_humidity_2m_pct": power_rh,
            "air_temperature_2m_c": power_temp,
            "original_screen_decision": candidate.get("power_screen_decision"),
        },
        "era5_same_threshold_decision": decision,
        "era5_minus_nasa_power": differences,
        "interpretation": (
            "Independent reanalysis-source comparison only. ERA5 and NASA POWER/MERRA-2 "
            "are both gridded model-based reanalyses; neither is ground truth, a station "
            "observation, or evidence of local field conditions."
        ),
    }


def build_cross_source_summary(results: list[dict[str, Any]]) -> dict[str, Any]:
    processed = [row for row in results if row.get("state") == "processed"]
    comparisons = [row for row in processed if row.get("era5_same_threshold_decision") in {"pass", "fail"}]
    summary: dict[str, Any] = {
        "sample_count": len(results),
        "processed_count": len(processed),
        "unresolved_count": len(results) - len(processed),
        "classification_comparison_count": len(comparisons),
        "classification_agreements": sum(
            row["era5_same_threshold_decision"] == row["nasa_power_2001_2025"]["original_screen_decision"]
            for row in comparisons
        ),
        "classification_disagreements": sum(
            row["era5_same_threshold_decision"] != row["nasa_power_2001_2025"]["original_screen_decision"]
            for row in comparisons
        ),
        "classification_crosswalk": {},
        "median_absolute_difference": {},
        "median_signed_difference": {},
    }
    for decision in ("pass", "fail"):
        rows = [row for row in comparisons if row["nasa_power_2001_2025"]["original_screen_decision"] == decision]
        summary["classification_crosswalk"][decision] = {
            "sampled_nasa_power_count": len(rows),
            "era5_pass_count": sum(row["era5_same_threshold_decision"] == "pass" for row in rows),
            "era5_fail_count": sum(row["era5_same_threshold_decision"] == "fail" for row in rows),
        }

    for metric in ("precipitation_mm_day", "relative_humidity_2m_pct", "air_temperature_2m_c"):
        deltas = [
            row.get("era5_minus_nasa_power", {}).get(metric)
            for row in processed
            if row.get("era5_minus_nasa_power", {}).get(metric) is not None
        ]
        summary["median_absolute_difference"][metric] = percentile([abs(value) for value in deltas], 0.50)
        summary["median_signed_difference"][metric] = percentile(deltas, 0.50)

    summary["by_target"] = {}
    for target in ("moon", "mars"):
        subset = [row for row in results if row.get("target") == target]
        eligible = [row for row in subset if row.get("era5_same_threshold_decision") in {"pass", "fail"}]
        summary["by_target"][target] = {
            "sample_count": len(subset),
            "processed_count": sum(row.get("state") == "processed" for row in subset),
            "nasa_power_pass_count": sum(row["nasa_power_2001_2025"]["original_screen_decision"] == "pass" for row in subset),
            "nasa_power_fail_count": sum(row["nasa_power_2001_2025"]["original_screen_decision"] == "fail" for row in subset),
            "era5_pass_count": sum(row.get("era5_same_threshold_decision") == "pass" for row in subset),
            "era5_fail_count": sum(row.get("era5_same_threshold_decision") == "fail" for row in subset),
            "classification_agreements": sum(
                row["era5_same_threshold_decision"] == row["nasa_power_2001_2025"]["original_screen_decision"]
                for row in eligible
            ),
            "classification_disagreements": sum(
                row["era5_same_threshold_decision"] != row["nasa_power_2001_2025"]["original_screen_decision"]
                for row in eligible
            ),
        }
    grid_keys = {
        (round(row["era5_grid_cell"]["latitude"], 3), round(row["era5_grid_cell"]["longitude"], 3))
        for row in processed if row.get("era5_grid_cell")
    }
    summary["unique_era5_grid_cells_in_sample"] = len(grid_keys)
    summary["grid_cells_shared_by_multiple_candidate_centres"] = len(processed) - len(grid_keys)
    summary["interpretation"] = (
        "The sample is stratified to include every NASA POWER-screened failure and a systematic "
        "subset of pass controls. It is not a representative sample of all 57 climate-pass "
        "candidates, and agreement/disagreement counts are descriptive only."
    )
    return summary


def create_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return session


def fetch_era5(sample: list[dict[str, Any]], session: requests.Session | None = None) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    """Fetch one candidate at a time and preserve provider error bodies.

    One-coordinate requests avoid ambiguity around multi-location query parsing
    and allow a systemic API error to stop the sample before further quota is
    consumed. The returned list always has one entry per sampled candidate so
    the raw audit can retain attempted, failed and deliberately unattempted rows.
    """
    if not sample:
        raise ValueError("Cannot query ERA5 with an empty candidate sample")
    estimated_calls = len(sample) * (EXPECTED_DAYS / 14.0)
    if estimated_calls > MAX_ESTIMATED_FREE_CALLS:
        raise ValueError(
            f"Estimated Open-Meteo free-tier metered request volume {estimated_calls:.1f} "
            f"exceeds the local safety budget {MAX_ESTIMATED_FREE_CALLS}"
        )
    http = session or create_session()
    common_params = {
        "start_date": START_DATE.isoformat(),
        "end_date": END_DATE.isoformat(),
        "daily": ",".join(DAILY_FIELDS.keys()),
        "models": "era5",
        "timezone": "GMT",
        "temperature_unit": "celsius",
        "precipitation_unit": "mm",
        "cell_selection": "nearest",
        "elevation": "nan",
    }
    payloads: list[dict[str, Any]] = []
    request_urls: list[str] = []
    request_log: list[dict[str, Any]] = []
    stop_reason: str | None = None

    for index, candidate in enumerate(sample):
        candidate_id = str(candidate.get("id", f"sample-{index + 1}"))
        if stop_reason is not None:
            payloads.append({
                "error": True,
                "reason": "Request not attempted because the previous ERA5 request failed; no duplicate retry was made.",
                "not_attempted": True,
                "previous_error": stop_reason[:800],
            })
            request_log.append({
                "candidate_id": candidate_id,
                "status": "not_attempted_after_previous_error",
                "latitude": float(candidate["latitude"]),
                "longitude": float(candidate["longitude"]),
            })
            continue

        params = {
            **common_params,
            "latitude": f"{float(candidate['latitude']):.5f}",
            "longitude": f"{float(candidate['longitude']):.5f}",
        }
        try:
            response = http.get(API, params=params, timeout=(30, 600))
            request_url = getattr(response, "url", None)
            request_urls.append(request_url or "")
            try:
                payload = response.json()
            except Exception:
                payload = {
                    "error": True,
                    "reason": "Provider response was not valid JSON.",
                    "response_preview": str(getattr(response, "text", ""))[:1800],
                }

            status_code = int(getattr(response, "status_code", 200))
            if status_code < 200 or status_code >= 300:
                if not isinstance(payload, dict):
                    payload = {"provider_payload": payload}
                payload["error"] = True
                payload["http_status"] = status_code
                payload.setdefault("reason", "Open-Meteo returned a non-success HTTP status.")
                payload["response_preview"] = str(getattr(response, "text", ""))[:1800]
                stop_reason = f"HTTP {status_code}: {payload.get('reason')}"

            if isinstance(payload, dict) and payload.get("error"):
                payload.setdefault("http_status", status_code)
                stop_reason = stop_reason or str(payload.get("reason") or "Provider returned an error object.")

            payloads.append(payload if isinstance(payload, dict) else {"error": True, "reason": "Expected a single-location JSON object.", "provider_payload": payload})
            request_log.append({
                "candidate_id": candidate_id,
                "status": "provider_error" if stop_reason else "retrieved",
                "http_status": status_code,
                "request_url": request_url,
                "latitude": float(candidate["latitude"]),
                "longitude": float(candidate["longitude"]),
                "provider_reason": payload.get("reason") if isinstance(payload, dict) else None,
            })
        except Exception as exc:
            stop_reason = f"{type(exc).__name__}: {exc}"
            payloads.append({
                "error": True,
                "reason": stop_reason[:1200],
                "exception_type": type(exc).__name__,
            })
            request_log.append({
                "candidate_id": candidate_id,
                "status": "request_exception",
                "latitude": float(candidate["latitude"]),
                "longitude": float(candidate["longitude"]),
                "error": stop_reason[:1200],
            })

    metadata = {
        "requested_parameters": common_params,
        "request_urls": request_urls,
        "request_log": request_log,
        "estimated_free_tier_api_call_units": round(estimated_calls, 2),
        "free_tier_daily_limit_reference": "10,000 API calls/day; estimated use is calculated conservatively as locations × requested days / 14.",
        "attempted_location_count": len(request_urls),
        "logged_sample_count": len(request_log),
        "not_attempted_location_count": sum(
            row.get("status") == "not_attempted_after_previous_error" for row in request_log
        ),
        "returned_payload_count": len(payloads),
        "stop_reason": stop_reason,
        "request_strategy": "One ERA5 request per candidate centre; stop after first provider or transport error and preserve explicit not-attempted records for the remaining sample.",
    }
    return payloads, request_urls, metadata

def run(screen: dict[str, Any], *, samples_per_target: int = SAMPLES_PER_TARGET,
        session: requests.Session | None = None, fetched_at_utc: str | None = None,
        raw_output: Path | None = None) -> dict[str, Any]:
    sample = select_sample(screen, samples_per_target)
    results: list[dict[str, Any]] = []
    request_error: str | None = None
    request_meta: dict[str, Any] = {}
    try:
        payloads, request_urls, request_meta = fetch_era5(sample, session=session)
        request_error = request_meta.get("stop_reason")
        if raw_output is not None:
            raw_output.parent.mkdir(parents=True, exist_ok=True)
            raw_document = json.dumps(
                {"request_urls": request_urls, "request_log": request_meta.get("request_log", []), "responses": payloads},
                sort_keys=True, separators=(",", ":"), allow_nan=False,
            ).encode("utf-8")
            with raw_output.open("wb") as compressed_file:
                with gzip.GzipFile(fileobj=compressed_file, mode="wb", filename="", mtime=0) as gzip_stream:
                    gzip_stream.write(raw_document)
            request_meta["raw_response_artifact"] = raw_output.relative_to(ROOT).as_posix() if raw_output.is_relative_to(ROOT) else str(raw_output)
            request_meta["raw_response_sha256"] = sha256(raw_output)
        for candidate, payload in zip(sample, payloads):
            try:
                results.append(summarize_location(payload, candidate))
            except Exception as exc:
                results.append({
                    "state": "unavailable",
                    "candidate_id": candidate.get("id"),
                    "target": candidate.get("target"),
                    "error": str(exc)[:600],
                    "nasa_power_2001_2025": {
                        "precipitation_mm_day": (candidate.get("nasa_power") or {}).get("annual_precipitation_mm_day"),
                        "relative_humidity_2m_pct": (candidate.get("nasa_power") or {}).get("annual_relative_humidity_percent"),
                        "air_temperature_2m_c": (candidate.get("nasa_power") or {}).get("annual_air_temperature_2m_c"),
                        "original_screen_decision": candidate.get("power_screen_decision"),
                    },
                })
    except Exception as exc:
        request_error = str(exc)[:1000]
        if raw_output is not None and raw_output.exists():
            raw_output.unlink()
        for candidate in sample:
            results.append({
                "state": "unavailable",
                "candidate_id": candidate.get("id"),
                "target": candidate.get("target"),
                "error": request_error,
                "nasa_power_2001_2025": {
                    "precipitation_mm_day": (candidate.get("nasa_power") or {}).get("annual_precipitation_mm_day"),
                    "relative_humidity_2m_pct": (candidate.get("nasa_power") or {}).get("annual_relative_humidity_percent"),
                    "air_temperature_2m_c": (candidate.get("nasa_power") or {}).get("annual_air_temperature_2m_c"),
                    "original_screen_decision": candidate.get("power_screen_decision"),
                },
            })

    processed = sum(row.get("state") == "processed" for row in results)
    status = "processed_diagnostic_only" if processed == len(sample) else ("partially_processed" if processed else "unavailable")
    fetched = fetched_at_utc or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    summary = build_cross_source_summary(results)
    summary["sample_design"] = {
        "candidate_count": len(sample),
        "nasa_power_failures_included": sum(row["power_screen_decision"] == "fail" for row in sample),
        "nasa_power_passing_controls_per_target": samples_per_target,
        "target_sample_counts": {target: sum(row["target"] == target for row in sample) for target in ("moon", "mars")},
        "selection": (
            "Include every candidate in the current environmental screen with climate_status=climate_filter_failed; "
            f"then select {samples_per_target} systematic controls from each target's climate_verified_candidates "
            "ordered by screen_rank using midpoint-spaced indices."
        ),
        "not_a_random_or_population_sample": True,
        "no_candidate_reranking_or_label_creation": True,
    }
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": fetched,
        "status": status,
        "purpose": "Independent reanalysis-source sensitivity check on a stratified subset of the published NASA POWER environmental-screen decisions.",
        "source": {
            "provider": "Copernicus Climate Change Service / ECMWF ERA5, served through Open-Meteo Historical Weather API",
            "dataset": "ERA5",
            "native_resolution": "0.25 degrees (~25 km)",
            "temporal_resolution": "Daily aggregates derived from hourly ERA5 fields",
            "period": {"start": START_DATE.isoformat(), "end": END_DATE.isoformat(), "expected_daily_steps": EXPECTED_DAYS},
            "variables": {
                "precipitation_sum": "Daily total precipitation (rain + snow), mm/day after averaging the daily totals over the 25-year period.",
                "relative_humidity_2m_mean": "Daily mean relative humidity at 2 m, percent.",
                "temperature_2m_mean": "Daily mean air temperature at 2 m, degrees Celsius.",
            },
            "api": API,
            "documentation": "https://open-meteo.com/en/docs/historical-weather-api",
            "data_license": "CC BY 4.0; attribute Open-Meteo and indicate changes. ERA5 is Copernicus/ECMWF reanalysis.",
            "retrieved_at_utc": fetched,
        },
        "scope": {
            "sampled_candidate_centres": len(sample),
            "processed_candidate_centres": processed,
            "unavailable_or_insufficient": len(sample) - processed,
            "coverage_gate_percent": MIN_DAILY_COVERAGE_PERCENT,
            "screen_input_sha256": None,
            "request_error": request_error,
        },
        "request": request_meta,
        "summary": summary,
        "candidate_results": results,
        "interpretation": (
            "Diagnostic only. NASA POWER's meteorological climatology is based on MERRA-2/GEOS sources; "
            "ERA5 is a separate ECMWF reanalysis family. They are not station observations or independent "
            "ground truth: both assimilate observations into models. These source products are not ground truth. "
            "The same precipitation (<=1.0 mm/day) "
            "and relative-humidity (<=65%) heuristics are applied to each 2001-2025 period mean solely to "
            "measure source sensitivity. The 0.25-degree ERA5 grid is about 25 km, much wider than a "
            "5.55-km candidate window. Several candidate centres can share the same grid cell. This small "
            "stratified sample cannot establish screening accuracy, analogue validity, a population-wide "
            "disagreement rate, or a corrected candidate ranking."
        ),
        "limitations": [
            "ERA5 and NASA POWER are model-based reanalyses; neither is local station ground truth.",
            "ERA5 uses 0.25-degree (~25 km) grid cells; 5.55-km candidate windows are smaller than the climate support.",
            "Open-Meteo cell_selection=nearest and elevation=nan are used to select the nearest grid cell and disable DEM-based statistical downscaling.",
            "Each single-location daily API response or provider error body is preserved in a compressed, SHA-256-checksummed source artifact; the summary JSON retains derived annual statistics and grid-cell coordinates.",
            "The sample includes every current POWER climate failure and four systematic passing controls per target; it is deliberately stratified and not representative.",
            "The heuristic thresholds were not calibrated against planetary environments, field observations or expert labels.",
            "This does not establish precipitation, brine, subsurface water/ice, surface moisture, dust flux or mission suitability.",
            "Agreement is source sensitivity, not model accuracy; disagreement does not identify which reanalysis is correct.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screen", type=Path, default=SCREEN)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--raw-output", type=Path, default=ROOT / "data/validation/era5_climate_crosscheck_raw.json.gz")
    parser.add_argument("--samples-per-target", type=int, default=SAMPLES_PER_TARGET)
    args = parser.parse_args()

    if not args.screen.is_file():
        raise SystemExit(f"Environmental screen not found: {args.screen}")
    screen = json.loads(args.screen.read_text(encoding="utf-8"))
    sample = select_sample(screen, args.samples_per_target)
    payload = run(screen, samples_per_target=args.samples_per_target, raw_output=args.raw_output)
    payload["scope"]["screen_input_sha256"] = sha256(args.screen)
    payload["scope"]["sampled_candidate_centres"] = len(sample)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": payload["status"],
        "sampled_candidate_centres": payload["scope"]["sampled_candidate_centres"],
        "processed_candidate_centres": payload["scope"]["processed_candidate_centres"],
        "classification_agreements": payload["summary"]["classification_agreements"],
        "classification_disagreements": payload["summary"]["classification_disagreements"],
        "output": str(args.output),
    }, indent=2))
    # Preserve the diagnostic artifact on failure. The workflow's separate
    # acceptance gate decides whether a complete 13/13 result may be published.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
