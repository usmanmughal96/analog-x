#!/usr/bin/env python3
"""Extract QA-screened MOD11A2 v061 LST context for one Andes study window.

The INPE Brazil Data Cube distribution is regional (South America). This
workflow deliberately processes only the Chile Andes Moon-surface lead whose
5.55 km window intersects the collection footprint. It does not claim global
MODIS coverage or planetary thermal equivalence.
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import os
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import numpy as np
import rasterio
import requests
from rasterio.windows import Window
from rasterio.warp import transform as transform_coordinates

API_ROOT = "https://data.inpe.br/bdc/stac/v1/"
COLLECTION = "mod11a2-6.1"
CANDIDATE_ID = "Copernicus_DSM_COG_30_S34_00_W071_00_DEM_r12_c72"
LATITUDE = -33.1228
LONGITUDE = -70.25923
WINDOW_WIDTH_M = 5550.0
YEAR = 2025
OUTPUT = Path(__file__).resolve().parents[1] / "data/earth/modis_lst_andes_2025.json"
LOG = logging.getLogger("modis_lst")


def decode_lst_celsius(raw: np.ndarray, qc: np.ndarray) -> np.ndarray:
    """Apply MOD11A2 scale and conservative QA flags; return Celsius or NaN."""
    raw_values = np.asarray(raw, dtype=np.float64)
    qa = np.asarray(qc, dtype=np.uint8)
    if raw_values.shape != qa.shape:
        raise ValueError("LST and QA arrays must have identical shapes")

    mandatory = qa & 0b00000011
    data_quality = (qa >> 2) & 0b00000011
    emissivity_error = (qa >> 4) & 0b00000011
    lst_error = (qa >> 6) & 0b00000011
    qa_pass = (
        (mandatory == 0)
        & (data_quality == 0)
        & (emissivity_error <= 1)
        & (lst_error <= 1)
    )

    valid_range = (raw_values >= 7500) & (raw_values <= 65535)
    kelvin = raw_values * 0.02
    physically_plausible = (kelvin >= 180.0) & (kelvin <= 400.0)
    valid = qa_pass & valid_range & physically_plausible
    result = np.full(raw_values.shape, np.nan, dtype=np.float64)
    result[valid] = kelvin[valid] - 273.15
    return result


def window_for_point(dataset: rasterio.io.DatasetReader, longitude: float, latitude: float) -> Window:
    """Return a centred ~5.55 km (6 x 1 km-pixel) window in the source COG."""
    xs, ys = transform_coordinates("EPSG:4326", dataset.crs, [longitude], [latitude])
    row, col = dataset.index(xs[0], ys[0])
    half = int(math.ceil((WINDOW_WIDTH_M / dataset.res[0]) / 2.0))
    width = max(1, int(round(WINDOW_WIDTH_M / abs(dataset.res[0]))))
    # For the nominal 926.6 m grid, width is 6 pixels; centre the even window
    # with one extra pixel on the lower/right side.
    start_col = col - width // 2
    start_row = row - width // 2
    return Window(start_col, start_row, width, width)


def read_candidate_window(href: str, longitude: float, latitude: float) -> np.ndarray:
    """Read only the local COG window using HTTP range reads."""
    env = {
        "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
        "CPL_VSIL_CURL_USE_HEAD": "NO",
        "GDAL_HTTP_MAX_RETRY": "3",
        "GDAL_HTTP_RETRY_DELAY": "1",
        "GDAL_HTTP_TIMEOUT": "90",
        "GDAL_HTTP_VERSION": "2",
    }
    with rasterio.Env(**env):
        with rasterio.open(href) as dataset:
            window = window_for_point(dataset, longitude, latitude)
            return dataset.read(1, window=window, boundless=True, fill_value=0)


def stac_search(
    session: requests.Session,
    bbox: list[float],
    start: str,
    end: str,
) -> list[dict[str, Any]]:
    """Search all STAC pages intersecting the candidate window and year."""
    params = {
        "collections": COLLECTION,
        "bbox": ",".join(f"{value:.6f}" for value in bbox),
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "limit": 1000,
    }
    url = urljoin(API_ROOT, "search")
    features: list[dict[str, Any]] = []
    seen: set[str] = set()
    for _ in range(20):
        response = session.get(url, params=params, timeout=(20, 120))
        response.raise_for_status()
        payload = response.json()
        for feature in payload.get("features", []):
            identifier = feature.get("id")
            if identifier and identifier not in seen:
                seen.add(identifier)
                features.append(feature)
        next_link = next(
            (link for link in payload.get("links", []) if link.get("rel") == "next"),
            None,
        )
        if not next_link:
            break
        url = urljoin(url, next_link["href"])
        params = {}
    else:
        raise RuntimeError("STAC pagination exceeded 20 pages")
    return features


def feature_datetime(feature: dict[str, Any]) -> datetime | None:
    properties = feature.get("properties") or {}
    value = properties.get("datetime") or properties.get("start_datetime")
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def feature_bbox_centre_distance(feature: dict[str, Any]) -> float:
    bbox = feature.get("bbox")
    if not isinstance(bbox, list) or len(bbox) < 4:
        return float("inf")
    centre_lon = (float(bbox[0]) + float(bbox[2])) / 2
    centre_lat = (float(bbox[1]) + float(bbox[3])) / 2
    # Only used to choose among duplicate tiles for the same composite.
    return (centre_lon - LONGITUDE) ** 2 + (centre_lat - LATITUDE) ** 2


def summarize_series(values: list[dict[str, Any]], label: str) -> dict[str, Any]:
    medians = [item[f"{label.lower()}_median_c"] for item in values if item.get(f"{label.lower()}_median_c") is not None]
    all_pixels = [
        float(value)
        for item in values
        for value in item.get(f"{label.lower()}_pixel_values_c", [])
    ]
    if not medians:
        return {
            "composites_with_valid_pixels": 0,
            "pixel_observations": 0,
            "median_of_8day_medians_c": None,
            "p10_of_8day_medians_c": None,
            "p90_of_8day_medians_c": None,
            "pooled_pixel_median_c": None,
        }
    return {
        "composites_with_valid_pixels": len(medians),
        "pixel_observations": len(all_pixels),
        "median_of_8day_medians_c": round(float(np.median(medians)), 3),
        "p10_of_8day_medians_c": round(float(np.percentile(medians, 10)), 3),
        "p90_of_8day_medians_c": round(float(np.percentile(medians, 90)), 3),
        "pooled_pixel_median_c": round(float(np.median(all_pixels)), 3) if all_pixels else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", type=int, default=YEAR)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--min-composites", type=int, default=20)
    args = parser.parse_args()
    if not 2000 <= args.year <= 2026:
        raise ValueError("Requested year is outside the collection temporal extent")
    if args.min_composites < 1:
        raise ValueError("--min-composites must be positive")

    # A ~5.55 km window; STAC query adds a small geographic margin to ensure
    # that the intersecting MODIS tile is returned.
    lat_margin = 0.07
    lon_margin = 0.08
    bbox = [
        LONGITUDE - lon_margin,
        LATITUDE - lat_margin,
        LONGITUDE + lon_margin,
        LATITUDE + lat_margin,
    ]

    session = requests.Session()
    session.headers.update({
        "User-Agent": "ANALOG-X/1.0 (research reproducibility; NASA MOD11A2 v061)"
    })
    collection_response = session.get(
        urljoin(API_ROOT, f"collections/{COLLECTION}"), timeout=(20, 60)
    )
    collection_response.raise_for_status()
    collection = collection_response.json()
    license_value = collection.get("license")
    assets_expected = {
        "LST_Day_1km", "QC_Day", "LST_Night_1km", "QC_Night"
    }
    features = stac_search(
        session, bbox, f"{args.year:04d}-01-01", f"{args.year:04d}-12-31"
    )
    if not features:
        raise RuntimeError(
            "No MOD11A2 STAC items intersect the Andes candidate and requested year"
        )

    # Some STAC deployments can return more than one granule intersecting the
    # query bbox. Keep the nearest granule per 8-day start date.
    by_date: dict[str, dict[str, Any]] = {}
    for feature in features:
        timestamp = feature_datetime(feature)
        assets = feature.get("assets") or {}
        if timestamp is None or not assets_expected.issubset(assets):
            continue
        date_key = timestamp.date().isoformat()
        current = by_date.get(date_key)
        if current is None or feature_bbox_centre_distance(feature) < feature_bbox_centre_distance(current):
            by_date[date_key] = feature

    if not by_date:
        raise RuntimeError("STAC returned items but none exposed the four required LST/QA assets")

    composites: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    for date_key, feature in sorted(by_date.items()):
        item_assets = feature["assets"]
        record: dict[str, Any] = {
            "item_id": feature["id"],
            "composite_start_utc": date_key,
        }
        pixel_values_for_series: dict[str, list[float]] = {}
        for period, lst_key, qc_key in (
            ("day", "LST_Day_1km", "QC_Day"),
            ("night", "LST_Night_1km", "QC_Night"),
        ):
            try:
                raw = read_candidate_window(
                    item_assets[lst_key]["href"], LONGITUDE, LATITUDE
                )
                qc = read_candidate_window(
                    item_assets[qc_key]["href"], LONGITUDE, LATITUDE
                )
                values = decode_lst_celsius(raw, qc)
                valid = values[np.isfinite(values)]
                pixel_values_for_series[period] = [round(float(x), 3) for x in valid]
                record[f"{period}_valid_pixels"] = int(valid.size)
                record[f"{period}_median_c"] = (
                    round(float(np.median(valid)), 3) if valid.size else None
                )
                record[f"{period}_p10_c"] = (
                    round(float(np.percentile(valid, 10)), 3) if valid.size else None
                )
                record[f"{period}_p90_c"] = (
                    round(float(np.percentile(valid, 90)), 3) if valid.size else None
                )
            except Exception as exc:  # preserve item-level failures in the audit trail
                failures.append({
                    "item_id": feature["id"],
                    "period": period,
                    "error": f"{type(exc).__name__}: {exc}"[:600],
                })
                record[f"{period}_valid_pixels"] = 0
                record[f"{period}_median_c"] = None
                record[f"{period}_p10_c"] = None
                record[f"{period}_p90_c"] = None
                pixel_values_for_series[period] = []
        record["day_pixel_values_c"] = pixel_values_for_series["day"]
        record["night_pixel_values_c"] = pixel_values_for_series["night"]
        record["footprint_pixels_nominal"] = 36
        composites.append(record)
        time.sleep(0.05)

    day_summary = summarize_series(composites, "Day")
    night_summary = summarize_series(composites, "Night")
    usable_dates = sorted({
        item["composite_start_utc"]
        for item in composites
        if item.get("day_valid_pixels", 0) > 0 or item.get("night_valid_pixels", 0) > 0
    })
    day_ok = day_summary["composites_with_valid_pixels"] >= args.min_composites
    night_ok = night_summary["composites_with_valid_pixels"] >= args.min_composites

    report = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": "decoded_regional_modis_lst" if day_ok and night_ok else "decoded_modis_lst_with_thin_temporal_coverage",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "target_earth_candidate": {
            "candidate_id": CANDIDATE_ID,
            "latitude": LATITUDE,
            "longitude": LONGITUDE,
            "window_footprint_km": 5.55,
            "analysis_support_m": 925,
            "region": "Chile Andes",
            "target_analogy_role": "Moon surface-process rehearsal candidate; not a validated lunar analog",
        },
        "data": {
            "product": "NASA Terra MODIS MOD11A2 Version 6.1",
            "collection_id": COLLECTION,
            "host": "INPE Brazil Data Cube STAC / Cloud Optimized GeoTIFF",
            "source_api": API_ROOT,
            "source_collection_url": urljoin(API_ROOT, f"collections/{COLLECTION}"),
            "year": args.year,
            "temporal_resolution": "8-day composite",
            "native_grid_spacing_m": 926.625,
            "spatial_coverage": "Regional South America collection; only the Chile Andes candidate is inside the published collection bbox",
            "collection_bbox_wgs84": [
                -100.00000000000313, -60.0, -21.283555, 20.0
            ],
            "collection_license_flag": license_value,
            "access_note": (
                "The STAC collection is marked bdc:public=true but its metadata "
                "license field is 'proprietary'. Do not redistribute the source "
                "COGs; verify reuse terms before wider republication."
            ),
            "source_attribution": (
                "NASA LP DAAC MOD11A2 v061; hosted/converted to COG by INPE Brazil Data Cube. "
                "NASA MODIS data citation and INPE hosting/processing lineage should be retained."
            ),
        },
        "processing": {
            "assets_used": sorted(assets_expected),
            "lst_scale_factor": 0.02,
            "lst_units_after_scaling": "degrees Celsius",
            "qa_decode": {
                "mandatory_qa_bits_0_1": "00 only",
                "data_quality_bits_2_3": "00 only",
                "emissivity_error_bits_4_5": "00 or 01 (<= 0.02)",
                "lst_error_bits_6_7": "00 or 01 (<= 2 K)",
                "additional_physical_range_kelvin": [180.0, 400.0],
            },
            "spatial_sampling": (
                "A 6 x 6 pixel window centred on the GLO-90 candidate; nominal ~5.56 km "
                "support at the MOD11A2 sinusoidal 926.625 m grid. Each 8-day composite "
                "contributes a spatial median and distribution."
            ),
            "annual_summary": (
                "Median, P10 and P90 of per-composite spatial medians; pooled pixel "
                "median shown separately. Day/night records are never merged."
            ),
            "minimum_composites_for_full_temporal_status": args.min_composites,
            "item_count_found": len(by_date),
            "composites_processed": len(composites),
            "item_level_read_failures": failures,
            "quality_screen_failures": {
                "day_composites_without_valid_pixels": sum(
                    1 for item in composites if item.get("day_valid_pixels", 0) == 0
                ),
                "night_composites_without_valid_pixels": sum(
                    1 for item in composites if item.get("night_valid_pixels", 0) == 0
                ),
            },
        },
        "summary": {
            "day": day_summary,
            "night": night_summary,
            "dates_with_any_valid_day_or_night_pixels": usable_dates,
        },
        "limitations": [
            "This is one regional South American sample, not a global MODIS Earth layer.",
            "MOD11A2 is an 8-day, ~1 km land-surface-temperature product; it is not an air-temperature observation or an in-situ thermometer.",
            "The selected site window has approximately 5.55 km footprint and ~925 m underlying terrain support; it does not resolve rover-scale hazards.",
            "MODIS 2025 statistics are not temporally coincident with lunar Diviner observations and must not be presented as direct sensor-equivalence or thermal-transfer validation.",
            "The land-cover and climate eligibility thresholds remain heuristic and uncalibrated.",
            "The INPE collection metadata is marked proprietary despite being publicly discoverable; derived summaries are published without redistributing source COG assets, and broader reuse requires licence review.",
        ],
        "composites": composites,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(
        f"MOD11A2 {args.year}: {len(composites)} composites; "
        f"day {day_summary['composites_with_valid_pixels']} usable; "
        f"night {night_summary['composites_with_valid_pixels']} usable; "
        f"status={report['status']}"
    )
    if failures:
        LOG.warning("MODIS read failures: %d", len(failures))
    print(f"Saved: {args.output}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
