#!/usr/bin/env python3
"""Build a full-shortlist, coverage-aware ANALOG-X environmental-first screen.

All 1,200 retained terrain candidates per target are checked against the
available land-cover enrichment. NASA POWER is queried for every observed
surface-screen survivor plus the original top-100 terrain sample. Curated-site
proximity is a coordinate-distance diagnostic only, not a field-data join.
Missing evidence is unresolved, never silently interpreted as zero or pass.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = ROOT / "data/global_discovery/global_discovery.json"
LANDCOVER = ROOT / "data/global_discovery/global_landcover_enrichment.json"
POWER = ROOT / "data/global_discovery/global_power_enrichment.json"
OUTPUT = ROOT / "data/global_discovery/environmental_screen.json"
SITES = ROOT / "scripts/sites.json"
TARGETS = ("moon", "mars")
KNOWN_CLASSES = {
    "water", "trees", "flooded_vegetation", "crops", "built_area",
    "bare_ground", "snow_ice", "clouds", "rangeland",
}
EXCLUDED_COVER = ("trees", "crops", "built_area", "water", "flooded_vegetation")

RULES: dict[str, dict[str, Any]] = {
    "moon": {
        "screen_name": "Exposed, low-vegetation surface rehearsal",
        "minimum_bare_ground_percent": 60.0,
        "maximum_rangeland_percent": 20.0,
        "maximum_snow_ice_percent": 10.0,
        "maximum_cloud_fraction_percent": 5.0,
        "maximum_combined_trees_crops_built_water_flooded_percent": 10.0,
        "maximum_nasa_power_annual_precipitation_mm_day": 1.0,
        "maximum_nasa_power_annual_relative_humidity_percent": 65.0,
        "minimum_landcover_valid_pixel_percent": 90.0,
        "rule": (
            "Land cover: bare ground >= 60%; rangeland <= 20%; snow/ice <= 10%; "
            "cloud class <= 5%; trees + crops + built + water + flooded vegetation "
            "<= 10%. Where NASA POWER is available: annual precipitation <= 1.0 "
            "mm/day and relative humidity <= 65%."
        ),
    },
    "mars": {
        "screen_name": "Dry, predominantly bare-surface field-process rehearsal",
        "minimum_bare_ground_percent": 50.0,
        "maximum_rangeland_percent": 40.0,
        "maximum_snow_ice_percent": 15.0,
        "maximum_cloud_fraction_percent": 5.0,
        "maximum_combined_trees_crops_built_water_flooded_percent": 10.0,
        "maximum_nasa_power_annual_precipitation_mm_day": 1.0,
        "maximum_nasa_power_annual_relative_humidity_percent": 65.0,
        "minimum_landcover_valid_pixel_percent": 90.0,
        "rule": (
            "Land cover: bare ground >= 50%; rangeland <= 40%; snow/ice <= 15%; "
            "cloud class <= 5%; trees + crops + built + water + flooded vegetation "
            "<= 10%. Where NASA POWER is available: annual precipitation <= 1.0 "
            "mm/day and relative humidity <= 65%."
        ),
    },
}


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def records(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        return [item for item in value.values() if isinstance(item, dict)]
    return []


def finite_number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def summarize_climate_verified_terrain(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize regional terrain metrics for candidates passing both screens.

    These are shortlist diagnostics at each candidate's stated analysis
    support. They are not rover-scale mobility or hazard assessments.
    """
    metric_units = {
        "median_slope_deg": "degrees",
        "p90_slope_deg": "degrees",
        "p90_local_relief_m": "metres",
        "detrended_roughness_rms_m": "metres",
    }
    metrics: dict[str, Any] = {}
    for key, units in metric_units.items():
        values = sorted(
            value
            for value in (
                finite_number((candidate.get("terrain") or {}).get(key))
                for candidate in candidates
            )
            if value is not None
        )

        def at_quantile(q: float) -> float | None:
            if not values:
                return None
            position = (len(values) - 1) * q
            lower = math.floor(position)
            upper = math.ceil(position)
            weight = position - lower
            value = values[lower] * (1.0 - weight) + values[upper] * weight
            return round(value, 2)

        metrics[key] = {
            "units": units,
            "sample_count": len(values),
            "minimum": round(values[0], 2) if values else None,
            "p25": at_quantile(0.25),
            "median": at_quantile(0.50),
            "p75": at_quantile(0.75),
            "maximum": round(values[-1], 2) if values else None,
        }

    supports = sorted({
        value for value in (
            finite_number(candidate.get("analysis_support_m"))
            for candidate in candidates
        ) if value is not None
    })
    footprints = sorted({
        value for value in (
            finite_number(candidate.get("window_footprint_km"))
            for candidate in candidates
        ) if value is not None
    })
    return {
        "population": "Only candidates passing both the land-cover surface screen and NASA POWER climate proxy.",
        "candidate_count": len(candidates),
        "analysis_support_m_values": supports,
        "window_footprint_km_values": footprints,
        "metrics": metrics,
        "limitation": (
            "Regional shortlist terrain descriptors at the stated analysis support. "
            "They do not establish rover-scale mobility, local hazards, trafficability "
            "or mission safety; the rank and feature families are not independent validation."
        ),
    }


def haversine_km(
    latitude_a: Any, longitude_a: Any, latitude_b: Any, longitude_b: Any
) -> float:
    """Great-circle distance between two valid WGS84 coordinates."""
    lat_a, lon_a = coordinate_key(latitude_a, longitude_a)
    lat_b, lon_b = coordinate_key(latitude_b, longitude_b)
    rad = math.radians
    d_lat = rad(lat_b - lat_a)
    d_lon = rad(lon_b - lon_a)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(rad(lat_a)) * math.cos(rad(lat_b)) * math.sin(d_lon / 2) ** 2
    )
    return 2 * 6371.0088 * math.asin(math.sqrt(min(1.0, max(0.0, a))))


def build_curated_site_proximity(
    target_reports: dict[str, dict[str, Any]],
    curated_sites: dict[str, dict[str, Any]] | None,
    radius_thresholds_km: tuple[float, ...] = (25.0, 50.0, 100.0, 250.0, 500.0),
) -> dict[str, Any]:
    """Compare shortlist survivor centroids with curated site reference points.

    This is geographic proximity only. It does not identify observations,
    establish overlap with the named site footprint, or validate an analog.
    """
    if not curated_sites:
        return {
            "status": "not_computed_no_curated_sites_supplied",
            "candidate_population": "Candidates passing both environmental proxy screens.",
            "radius_thresholds_km": list(radius_thresholds_km),
            "sites": {},
        }

    sites_output: dict[str, Any] = {}
    for site_id, site in sorted(curated_sites.items()):
        if not isinstance(site, dict):
            continue
        site_name = str(site.get("name") or site_id)
        site_lat, site_lon = coordinate_key(site.get("latitude"), site.get("longitude"))
        targets_output: dict[str, Any] = {}

        for target in TARGETS:
            candidates = target_reports.get(target, {}).get("climate_verified_candidates", [])
            distances: list[tuple[float, dict[str, Any]]] = []
            for candidate in candidates:
                try:
                    distance = haversine_km(
                        candidate.get("latitude"),
                        candidate.get("longitude"),
                        site_lat,
                        site_lon,
                    )
                except ValueError:
                    continue
                distances.append((distance, candidate))
            distances.sort(key=lambda item: (item[0], str(item[1].get("id", ""))))

            def compact_candidate(distance: float, candidate: dict[str, Any]) -> dict[str, Any]:
                return {
                    "candidate_id": candidate.get("id"),
                    "latitude": candidate.get("latitude"),
                    "longitude": candidate.get("longitude"),
                    "distance_km": round(distance, 2),
                    "climate_proxy_screen_rank": candidate.get("screen_rank"),
                    "original_terrain_rank": candidate.get("terrain_rank_before_screen"),
                    "core_terrain_index": candidate.get("core_terrain_index"),
                    "climate_context": candidate.get("nasa_power"),
                    "regional_terrain": candidate.get("terrain"),
                }

            targets_output[target] = {
                "climate_proxy_pass_candidate_count": len(distances),
                "nearest_candidates": [
                    compact_candidate(distance, candidate)
                    for distance, candidate in distances[:3]
                ],
                "candidate_count_within_radius": {
                    f"{int(radius)}_km": sum(
                        1 for distance, _ in distances if distance <= radius
                    )
                    for radius in radius_thresholds_km
                },
            }

        sites_output[site_id] = {
            "site": {
                "name": site_name,
                "country": site.get("country"),
                "environment": site.get("environment"),
                "reference_coordinate": {
                    "latitude": site_lat,
                    "longitude": site_lon,
                },
            },
            "targets": targets_output,
            "interpretation_limit": (
                "Nearest candidate-window centroid only. Proximity is not spatial "
                "overlap, field observation, geological match, sample provenance, "
                "terrain traversability or planetary-analog validation."
            ),
        }

    return {
        "status": "computed_proximity_only",
        "candidate_population": (
            "Only retained-shortlist candidates passing both the land-cover surface "
            "screen and NASA POWER precipitation/humidity proxy."
        ),
        "distance_method": "Haversine great-circle distance on WGS84 coordinates; mean spherical Earth radius 6371.0088 km.",
        "radius_thresholds_km": list(radius_thresholds_km),
        "sites": sites_output,
        "limitations": [
            "Distances are between a candidate-window centre and a curated reference coordinate; they are not a spatial overlap, footprint intersection or surveyed-boundary distances.",
            "A nearby candidate is not an observation at the curated site and does not validate the site's geology, surface strength, hydrology or operations.",
            "Candidate windows have regional (~925 m) terrain support and a 5.55 km footprint; the proximity calculation does not test footprint intersection.",
            "The candidate population is a heuristic shortlist screen, not a global search over all terrain windows.",
        ],
    }


def coordinate_key(latitude: Any, longitude: Any) -> tuple[float, float]:
    lat = finite_number(latitude)
    lon = finite_number(longitude)
    if lat is None or lon is None or not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("Candidate coordinate is missing or outside WGS84 bounds")
    return round(lat, 5), round(lon, 5)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def screen_landcover(
    target: str, row: dict[str, Any], land: dict[str, Any] | None, terrain_rank: int
) -> tuple[dict[str, Any] | None, str, dict[str, bool] | None]:
    """Apply only evidence actually present in the land-cover record."""
    rule = RULES[target]
    if not land or land.get("state") != "processed":
        return None, "landcover_unavailable", None

    valid_pct = finite_number(land.get("valid_pixel_percent"))
    if valid_pct is None or not 0 <= valid_pct <= 100:
        return None, "landcover_validity_missing_or_invalid", None
    if valid_pct < rule["minimum_landcover_valid_pixel_percent"]:
        return None, "landcover_coverage_below_threshold", None

    raw = land.get("class_fractions_percent")
    if not isinstance(raw, dict) or not raw:
        return None, "landcover_fractions_missing", None
    if set(raw) - KNOWN_CLASSES:
        return None, "landcover_unknown_class", None

    fractions: dict[str, float] = {}
    for name, raw_value in raw.items():
        value = finite_number(raw_value)
        if value is None or not 0 <= value <= 100:
            return None, "landcover_fraction_invalid", None
        fractions[name] = value

    total = sum(fractions.values())
    if not 99.5 <= total <= 100.5:
        return None, "landcover_fraction_total_inconsistent", None

    def frac(name: str) -> float:
        # An omitted class is treated as zero only after the supplied class
        # vector has passed the completeness/sum checks above.
        return fractions.get(name, 0.0)

    clouds = frac("clouds")
    if clouds > rule["maximum_cloud_fraction_percent"]:
        return None, "landcover_cloud_fraction_above_threshold", None

    bare = frac("bare_ground")
    rangeland = frac("rangeland")
    snow = frac("snow_ice")
    excluded = sum(frac(name) for name in EXCLUDED_COVER)
    checks = {
        "bare_ground_pass": bare >= rule["minimum_bare_ground_percent"],
        "rangeland_limit_pass": rangeland <= rule["maximum_rangeland_percent"],
        "snow_ice_pass": snow <= rule["maximum_snow_ice_percent"],
        "cloud_fraction_pass": clouds <= rule["maximum_cloud_fraction_percent"],
        "other_cover_pass": (
            excluded <= rule["maximum_combined_trees_crops_built_water_flooded_percent"]
        ),
    }
    if not all(checks.values()):
        return None, "landcover_surface_filter_failed", checks

    latitude = finite_number(row.get("latitude"))
    longitude = finite_number(row.get("longitude"))
    core_index = finite_number(row.get("core_terrain_index"))
    if (
        latitude is None or longitude is None or core_index is None
        or not -90 <= latitude <= 90 or not -180 <= longitude <= 180
    ):
        return None, "candidate_terrain_record_invalid", None

    candidate = {
        "id": row["id"],
        "latitude": latitude,
        "longitude": longitude,
        "terrain_rank_before_screen": terrain_rank,
        "surface_screen_rank": None,
        "core_terrain_index": core_index,
        "analysis_support_m": row.get("analysis_support_m"),
        "window_footprint_km": row.get("window_footprint_km"),
        "terrain": row.get("terrain", {}),
        "land_cover": {
            "source": "Impact Observatory / Esri / Microsoft Planetary Computer io-lulc-annual-v02, year 2023",
            "valid_pixel_percent": valid_pct,
            "class_fractions_percent": fractions,
        },
        "surface_eligibility_checks": checks,
        "climate_status": "pending_nasa_power_context",
        "nasa_power": None,
        "climate_eligibility_checks": None,
        "interpretation": (
            "Passes the heuristic land-cover surface screen and is eligible for "
            "climate-context review; not a validated planetary analog or rover "
            "suitability decision."
        ),
    }
    return candidate, "surface_eligible", checks


def apply_climate(
    target: str, candidate: dict[str, Any], power: dict[str, Any] | None
) -> str:
    if not power:
        candidate["climate_status"] = "pending_nasa_power_context"
        return "climate_pending"
    if power.get("state") in {"unavailable", "error"}:
        candidate["climate_status"] = "nasa_power_request_failed"
        return "climate_unresolved"
    annual = power.get("annual_metrics")
    if not isinstance(annual, dict):
        candidate["climate_status"] = "nasa_power_values_missing"
        return "climate_unresolved"

    precipitation = finite_number(annual.get("corrected_precipitation_mm_day"))
    humidity = finite_number(annual.get("relative_humidity_2m_pct"))
    if (
        precipitation is None or precipitation < 0
        or humidity is None or not 0 <= humidity <= 100
    ):
        candidate["climate_status"] = "nasa_power_values_missing"
        return "climate_unresolved"

    rule = RULES[target]
    checks = {
        "precipitation_proxy_pass": (
            precipitation <= rule["maximum_nasa_power_annual_precipitation_mm_day"]
        ),
        "humidity_context_pass": (
            humidity <= rule["maximum_nasa_power_annual_relative_humidity_percent"]
        ),
    }
    candidate["nasa_power"] = {
        "source": "NASA POWER RE climatology point",
        "annual_precipitation_mm_day": precipitation,
        "annual_relative_humidity_percent": humidity,
        "annual_air_temperature_2m_c": annual.get("air_temperature_2m_c"),
    }
    candidate["climate_eligibility_checks"] = checks
    if not all(checks.values()):
        candidate["climate_status"] = "climate_filter_failed"
        return "climate_excluded"

    candidate["climate_status"] = "climate_context_pass"
    candidate["interpretation"] = (
        "Passes the heuristic land-cover surface screen and the available NASA "
        "POWER climatology proxy; eligible for specialist review only, not a "
        "validated planetary analog or rover suitability decision."
    )
    return "climate_eligible"


def build_report(
    global_data: dict[str, Any],
    land_data: dict[str, Any],
    power_data: dict[str, Any],
    input_hashes: dict[str, str] | None = None,
    curated_sites: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    land_by_id = land_data.get("candidate_results") or {}
    if not isinstance(land_by_id, dict):
        raise ValueError("Land-cover candidate_results must be a JSON object")

    power_by_id: dict[str, dict[str, Any]] = {}
    power_by_coordinate: dict[tuple[float, float], dict[str, Any]] = {}
    raw_power_results = power_data.get("candidate_results")
    if isinstance(raw_power_results, dict):
        for candidate_id, record in raw_power_results.items():
            if not isinstance(record, dict):
                continue
            power_by_id[str(candidate_id)] = record
            coordinate = record.get("coordinate") or {}
            if coordinate.get("latitude") is None or coordinate.get("longitude") is None:
                continue
            try:
                power_by_coordinate[coordinate_key(
                    coordinate["latitude"], coordinate["longitude"]
                )] = record
            except ValueError:
                continue
    else:
        # Backward compatibility for earlier list-shaped snapshots.
        for record in records(raw_power_results):
            coordinate = record.get("coordinate") or {}
            if coordinate.get("latitude") is None or coordinate.get("longitude") is None:
                continue
            try:
                power_by_coordinate[coordinate_key(
                    coordinate["latitude"], coordinate["longitude"]
                )] = record
            except ValueError:
                continue

    land_total = (
        land_data.get("shortlist_candidate_windows_unique")
        or land_data.get("shortlist_count")
        or 0
    )
    land_processed = (
        land_data.get("processed_candidate_windows")
        if land_data.get("processed_candidate_windows") is not None
        else land_data.get("processed", 0)
    )
    land_coverage = (
        land_data.get("coverage_percent_of_shortlist")
        if land_data.get("coverage_percent_of_shortlist") is not None
        else land_data.get("coverage")
    )
    land_state = land_data.get("state") or (
        "processed" if land_total and land_processed == land_total
        else "partially_processed" if land_processed else "unavailable"
    )
    power_scope = power_data.get("scope") or {}

    completion = global_data.get("completion_contract") or {}
    processed_tiles = completion.get("tiles_processed")
    inventory_tiles = completion.get("global_land_tile_inventory_total")
    tile_failures = completion.get("tile_failures")
    windows_evaluated = completion.get("candidate_windows_evaluated")
    global_scan_complete = (
        global_data.get("status") == "complete"
        and completion.get("complete_global_land_inventory_scan") is True
        and isinstance(processed_tiles, int)
        and isinstance(inventory_tiles, int)
        and processed_tiles == inventory_tiles
        and tile_failures == 0
    )

    target_reports: dict[str, Any] = {}
    shortlist_sizes: dict[str, int] = {}
    for target in TARGETS:
        rows = (global_data.get("targets", {}).get(target, {}).get("candidate_windows") or [])
        shortlist_sizes[target] = len(rows)
        surface_candidates: list[dict[str, Any]] = []
        counts = {
            "shortlist_candidate_count": len(rows),
            "landcover_processed": 0,
            "landcover_unavailable_or_missing": 0,
            "landcover_below_validity_threshold": 0,
            "landcover_invalid_or_inconsistent": 0,
            "cloud_unresolved": 0,
            "surface_assessed": 0,
            "surface_eligible": 0,
            "surface_excluded": 0,
            "power_points_matched": 0,
            "climate_assessed": 0,
            "climate_eligible": 0,
            "climate_excluded": 0,
            "climate_pending": 0,
            "climate_unresolved": 0,
        }
        surface_exclusion_reasons: dict[str, int] = {}
        unresolved_reasons: dict[str, int] = {}

        for index, row in enumerate(rows, start=1):
            land = land_by_id.get(row.get("id"))
            power = power_by_id.get(str(row.get("id")))
            if power is None:
                try:
                    power = power_by_coordinate.get(
                        coordinate_key(row.get("latitude"), row.get("longitude"))
                    )
                except ValueError:
                    pass
            if power and power.get("state", "processed") == "processed":
                counts["power_points_matched"] += 1
            candidate, outcome, _checks = screen_landcover(target, row, land, index)

            if not land or land.get("state") != "processed":
                counts["landcover_unavailable_or_missing"] += 1
            else:
                counts["landcover_processed"] += 1

            if outcome == "landcover_coverage_below_threshold":
                counts["landcover_below_validity_threshold"] += 1

            if outcome in {
                "landcover_validity_missing_or_invalid", "landcover_fractions_missing",
                "landcover_unknown_class", "landcover_fraction_invalid",
                "landcover_fraction_total_inconsistent",
            }:
                counts["landcover_invalid_or_inconsistent"] += 1

            if outcome == "landcover_cloud_fraction_above_threshold":
                counts["cloud_unresolved"] += 1
                unresolved_reasons[outcome] = unresolved_reasons.get(outcome, 0) + 1
                continue
            if outcome in {
                "landcover_unavailable", "landcover_validity_missing_or_invalid",
                "landcover_coverage_below_threshold", "landcover_fractions_missing",
                "landcover_unknown_class", "landcover_fraction_invalid",
                "landcover_fraction_total_inconsistent", "candidate_terrain_record_invalid",
            }:
                unresolved_reasons[outcome] = unresolved_reasons.get(outcome, 0) + 1
                continue
            if outcome == "landcover_surface_filter_failed":
                counts["surface_assessed"] += 1
                counts["surface_excluded"] += 1
                surface_exclusion_reasons[outcome] = surface_exclusion_reasons.get(outcome, 0) + 1
                continue
            if outcome != "surface_eligible" or candidate is None:
                raise ValueError(f"Unexpected surface-screen outcome: {outcome}")

            counts["surface_assessed"] += 1
            counts["surface_eligible"] += 1
            climate_outcome = apply_climate(target, candidate, power)
            if climate_outcome == "climate_eligible":
                counts["climate_assessed"] += 1
                counts["climate_eligible"] += 1
            elif climate_outcome == "climate_excluded":
                counts["climate_assessed"] += 1
                counts["climate_excluded"] += 1
                surface_exclusion_reasons["climate_filter_failed"] = (
                    surface_exclusion_reasons.get("climate_filter_failed", 0) + 1
                )
            elif climate_outcome == "climate_pending":
                counts["climate_pending"] += 1
            else:
                counts["climate_unresolved"] += 1
                reason = (
                    "nasa_power_request_failed"
                    if candidate.get("climate_status") == "nasa_power_request_failed"
                    else "nasa_power_values_missing"
                )
                unresolved_reasons[reason] = unresolved_reasons.get(reason, 0) + 1
            surface_candidates.append(candidate)

        surface_candidates.sort(
            key=lambda item: (-item["core_terrain_index"], item["id"])
        )
        for rank, candidate in enumerate(surface_candidates, start=1):
            candidate["surface_screen_rank"] = rank
        final_candidates = [
            candidate for candidate in surface_candidates
            if candidate["climate_status"] == "climate_context_pass"
        ]
        final_candidates.sort(
            key=lambda item: (-item["core_terrain_index"], item["id"])
        )
        for rank, candidate in enumerate(final_candidates, start=1):
            candidate["screen_rank"] = rank
        pending_candidates = [
            candidate for candidate in surface_candidates
            if candidate["climate_status"] == "pending_nasa_power_context"
        ]

        counts["surface_unresolved"] = (
            counts["shortlist_candidate_count"] - counts["surface_assessed"]
        )
        counts["climate_checked_surface_candidates"] = (
            counts["climate_assessed"] + counts["climate_unresolved"]
        )
        coverage = (
            100.0 * counts["landcover_processed"] / len(rows) if rows else 0.0
        )
        target_reports[target] = {
            "status": (
                "partial_landcover_coverage"
                if counts["landcover_unavailable_or_missing"] > 0
                or counts["cloud_unresolved"] > 0
                or counts["surface_unresolved"] > 0
                else "surface_screen_complete"
            ),
            "target": target,
            "screen_name": RULES[target]["screen_name"],
            "scope": (
                f"All {len(rows)} retained {target.upper()} terrain-shortlist candidates; "
                "land-cover surface filtering is applied before survivor ordering. "
                "NASA POWER point climatology is attached to every observed land-cover surface survivor plus the original top-100 terrain sample; request failures remain unresolved."
            ),
            "landcover_coverage_percent_of_shortlist": round(coverage, 3),
            "counts": counts,
            "surface_exclusion_reasons": surface_exclusion_reasons,
            "unresolved_reasons": unresolved_reasons,
            "screening_rule": RULES[target]["rule"],
            "thresholds": {
                key: value for key, value in RULES[target].items()
                if key not in {"screen_name", "rule"}
            },
            "ranking_after_screen": (
                "All retained candidates are evaluated against available land cover. "
                "Surface-screen survivors are ordered by the unchanged core_terrain_index "
                "descending, then candidate ID. NASA POWER is a second-stage context check "
                "for every land-cover survivor; no new composite score is used."
            ),
            "surface_candidates": surface_candidates,
            "climate_verified_candidates": final_candidates,
            "climate_pending_candidates": pending_candidates,
            "climate_verified_terrain_profile": summarize_climate_verified_terrain(
                final_candidates
            ),
        }

    return {
        "schema_version": "1.5.0",
        "project": "ANALOG-X",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "full_shortlist_environmental_screen_with_partial_coverage",
        "purpose": (
            "Apply a land-cover eligibility screen to all retained terrain shortlist "
            "rows before ordering surface-screen survivors; append NASA POWER climatology "
            "for all observed surface survivors plus the original top-100 terrain sample; "
            "compare proxy-pass window centres with curated site reference coordinates."
        ),
        "scope": {
            "global_scan_status": global_data.get("status"),
            "global_inventory_complete": global_scan_complete,
            "global_land_tile_inventory_total": inventory_tiles,
            "global_glo90_land_tiles_processed": processed_tiles,
            "global_tile_failures": tile_failures,
            "global_terrain_windows_evaluated": windows_evaluated,
            "published_shortlist_per_target": shortlist_sizes,
            "screening_scope": (
                "All retained terrain candidates per target are iterated. "
                "Land-cover surface filtering is applied before survivor ordering. "
                "NASA POWER point climatology is queried for every observed surface-screen "
                "survivor plus the original top-100 terrain sample; request failures and "
                "missing values remain unresolved."
            ),
            "nasa_power_selection_strategy": power_scope.get(
                "selection_strategy",
                "Legacy snapshot: original top-100 terrain candidates per target only."
            ),
            "nasa_power_coordinates_attempted": power_scope.get(
                "unique_candidate_coordinates_attempted"
            ),
            "nasa_power_coordinates_processed": power_scope.get(
                "unique_coordinates_processed"
            ),
            "nasa_power_coordinates_unavailable": power_scope.get(
                "unavailable_or_failed"
            ),
            "not_a_global_research_inventory": (
                "This is not a new environmental scan of all 5,852,396 terrain windows "
                "or all global land. It filters only the retained 1,200-candidate "
                "shortlists; missing enrichment remains unresolved."
            ),
        },
        "sources": {
            "land_cover": {
                "provider": "Impact Observatory / Esri / Microsoft Planetary Computer",
                "collection": "io-lulc-annual-v02",
                "year": land_data.get("source", {}).get("year", 2023),
                "native_resolution_m": land_data.get("source", {}).get("native_resolution_m", 10),
                "analysis_sampling_resolution_m": 30,
                "current_enrichment_state": land_state,
                "total_candidate_windows": land_total,
                "processed_candidate_windows": land_processed,
                "coverage_percent_of_2400_shortlist": land_coverage,
                "class_names": sorted(KNOWN_CLASSES),
                "cloud_treatment": (
                    "Cloud-class fraction above 5% is unresolved; it is not interpreted "
                    "as land cover or as an environmental failure."
                ),
                "limitations": [
                    "Sentinel-2-derived thematic product; not field observations.",
                    f"The current land-cover snapshot processed {land_processed} of {land_total} retained windows"
                    + (f" ({land_coverage}% coverage)." if land_coverage is not None else "."),
                    "Rangeland is not equivalent to barren ground, exposed substrate or regolith.",
                    "The 30 m sampling grid does not create 30 m native information from a 10 m thematic product.",
                ],
            },
            "climate": {
                "provider": "NASA Langley Research Center",
                "product": "POWER RE climatology point API",
                "parameters_used": ["PRECTOTCORR", "RH2M"],
                "coverage": (
                    f"{power_scope.get('unique_coordinates_processed', len(power_by_id))} processed NASA POWER point records "
                    f"out of {power_scope.get('unique_candidate_coordinates_attempted', len(power_by_id))} attempted coordinates. "
                    + str(power_scope.get(
                        "coverage_note",
                        "This is shortlist point context, not a global climate raster."
                    ))
                ),
                "selection_strategy": power_scope.get(
                    "selection_strategy",
                    "Legacy snapshot: original top-100 terrain candidates per target only."
                ),
                "nominal_source_grid_resolution": power_data.get("source", {}).get(
                    "nominal_source_grid_resolution",
                    {
                        "meteorological": "0.5 degrees latitude x 0.625 degrees longitude",
                        "radiation": "1.0 degree latitude x 1.0 degree longitude"
                    }
                ),
                "limitations": [
                    "Gridded climatology, not weather-station data or a forecast.",
                    "NASA POWER standard meteorological fields use a 0.5 degree latitude x 0.625 degree longitude source grid. Multiple 5.55 km candidate windows can share one climate cell, so per-candidate API records are not independent window-scale climate measurements.",
                    "Precipitation and humidity thresholds are heuristic screening proxies, not a formal UNEP aridity-index or Köppen classification.",
                    "Two-metre air temperature and climatological precipitation do not measure surface temperature, soil moisture, subsurface ice or mineralogy.",
                ],
            },
        },
        "method": {
            "order": [
                "iterate all retained terrain-shortlist candidates for each target",
                "join land-cover classes by candidate ID and leave missing or invalid vectors unresolved",
                "apply explicit bare-ground, rangeland, snow, cloud and other-cover filters before survivor ordering",
                "query NASA POWER RE climatology for all land-cover surface survivors plus the original top-100 terrain sample",
                "join NASA POWER records by candidate ID first, then validated coordinate fallback; keep request failures unresolved",
                "sort surface survivors and climate-eligible survivors separately by unchanged core_terrain_index descending",
            "compare climate-proxy-pass candidate-window centres with curated reference points using Haversine distances; report nearest candidates and radius counts, not spatial overlap or field observation matches",
            ],
            "excluded_cover_classes": list(EXCLUDED_COVER),
            "rangeland_is_not_bare_ground": True,
            "cloud_class_is_unresolved_above_threshold": True,
            "class_fraction_sum_tolerance_percent": [99.5, 100.5],
            "thresholds_are_heuristic_not_calibrated": True,
            "no_composite_environmental_score": True,
            "no_calibrated_probability": True,
            "no_independent_validation": True,
            "input_sha256": input_hashes or {},
        },
        "targets": target_reports,
        "curated_site_proximity": build_curated_site_proximity(
            target_reports, curated_sites
        ),
        "interpretation": [
            "The land-cover pre-screen covers all retained 1,200-row target shortlists, but enrichment coverage is strongly uneven: nearly complete for Moon and sparse for Mars.",
            "NASA POWER is requested for every observed surface-screen survivor. A request failure or missing metric is unresolved, while a candidate without a request record remains pending; neither is treated as a pass or climate failure.",
            "Rangeland is never added to bare-ground fraction. This prevents vegetated steppe from passing as exposed ground merely because it is sparse.",
            "The remaining candidates are research leads for specialist review only; they do not establish regolith, mineralogy, subsurface ice, radiation response, thermal safety, rover mobility or mission suitability.",
            "All filters are heuristic and uncalibrated; independent field observations and expert labels remain absent.",
            "Curated-site proximity is a regional follow-up aid only. It is not polygon overlap, a field-data join, or evidence that a candidate window has been sampled at the named site.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--global", dest="global_path", type=Path, default=GLOBAL)
    parser.add_argument("--landcover", type=Path, default=LANDCOVER)
    parser.add_argument("--power", type=Path, default=POWER)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    for path in (args.global_path, args.landcover, args.power, SITES):
        if not path.exists():
            raise FileNotFoundError(f"Required input does not exist: {path}")
    hashes = {
        "global_discovery": sha256(args.global_path),
        "global_landcover_enrichment": sha256(args.landcover),
        "global_power_enrichment": sha256(args.power),
        "curated_site_registry": sha256(SITES),
    }
    report = build_report(
        read_json(args.global_path),
        read_json(args.landcover),
        read_json(args.power),
        hashes,
        read_json(SITES),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    for target in TARGETS:
        counts = report["targets"][target]["counts"]
        print(
            f"{target}: {counts['surface_eligible']} surface leads; "
            f"{counts['climate_eligible']} climate-verified; "
            f"{counts['climate_pending']} climate pending; "
            f"{counts['landcover_unavailable_or_missing']} land-cover missing "
            f"of {counts['shortlist_candidate_count']}"
        )
    print(f"Saved environmental-first shortlist screen: {args.output}")


if __name__ == "__main__":
    main()
