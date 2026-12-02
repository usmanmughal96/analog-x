#!/usr/bin/env python3
"""Build a bounded, coverage-aware environmental-first ANALOG-X pilot screen.

The cohort is the first 100 rows of each existing 1,200-candidate terrain
shortlist. This script does not rescan the global inventory and must not be
described as a global environmental ranking.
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
SAMPLE_SIZE = 100
TARGETS = ("moon", "mars")
KNOWN_LANDCOVER_CLASSES = {
    "water", "trees", "flooded_vegetation", "crops", "built_area",
    "bare_ground", "snow_ice", "clouds", "rangeland",
}
EXCLUDED_COVER = ("trees", "crops", "built_area", "water", "flooded_vegetation")

# Deliberately conservative triage thresholds, not calibrated scientific
# boundaries. Rangeland is kept distinct from bare ground; it is not treated
# as barren regolith or as a substitute for exposed substrate.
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
            "bare ground >= 60%; rangeland <= 20%; snow/ice <= 10%; "
            "cloud class <= 5%; trees + crops + built + water + flooded "
            "vegetation <= 10%; NASA POWER annual precipitation <= 1.0 "
            "mm/day; relative humidity <= 65%."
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
            "bare ground >= 50%; rangeland <= 40%; snow/ice <= 15%; "
            "cloud class <= 5%; trees + crops + built + water + flooded "
            "vegetation <= 10%; NASA POWER annual precipitation <= 1.0 "
            "mm/day; relative humidity <= 65%."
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
        return [row for row in value if isinstance(row, dict)]
    if isinstance(value, dict):
        return [row for row in value.values() if isinstance(row, dict)]
    return []


def finite_number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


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


def evaluate_candidate(
    target: str,
    row: dict[str, Any],
    land: dict[str, Any] | None,
    power: dict[str, Any] | None,
    terrain_rank: int,
) -> tuple[dict[str, Any] | None, str]:
    if target not in RULES:
        raise ValueError(f"Unsupported target: {target}")
    rule = RULES[target]

    if not land or land.get("state") != "processed":
        return None, "landcover_unavailable"
    valid_pct = finite_number(land.get("valid_pixel_percent"))
    if valid_pct is None or not 0 <= valid_pct <= 100:
        return None, "landcover_validity_missing_or_invalid"
    if valid_pct < rule["minimum_landcover_valid_pixel_percent"]:
        return None, "landcover_coverage_below_threshold"

    fractions = land.get("class_fractions_percent")
    if not isinstance(fractions, dict) or not fractions:
        return None, "landcover_fractions_missing"
    if set(fractions) - KNOWN_LANDCOVER_CLASSES:
        return None, "landcover_unknown_class"

    parsed_fractions: dict[str, float] = {}
    for name, raw_value in fractions.items():
        value = finite_number(raw_value)
        if value is None or not 0 <= value <= 100:
            return None, "landcover_fraction_invalid"
        parsed_fractions[name] = value

    # The provider's class fractions are mutually exclusive and should sum to
    # approximately 100%. Do not infer missing or malformed classes as zero.
    fraction_total = sum(parsed_fractions.values())
    if not 99.5 <= fraction_total <= 100.5:
        return None, "landcover_fraction_total_inconsistent"

    if not power:
        return None, "nasa_power_missing"
    annual = power.get("annual_metrics")
    if not isinstance(annual, dict):
        return None, "nasa_power_climate_value_missing"
    precipitation = finite_number(annual.get("corrected_precipitation_mm_day"))
    humidity = finite_number(annual.get("relative_humidity_2m_pct"))
    if precipitation is None or precipitation < 0 or humidity is None or not 0 <= humidity <= 100:
        return None, "nasa_power_climate_value_missing"

    def fraction(name: str) -> float:
        # Omitted classes are zero only after the complete class-fraction
        # vector has passed the schema and 100% total checks above.
        return parsed_fractions.get(name, 0.0)

    bare = fraction("bare_ground")
    rangeland = fraction("rangeland")
    snow = fraction("snow_ice")
    clouds = fraction("clouds")
    excluded = sum(fraction(name) for name in EXCLUDED_COVER)

    # Clouds obscure the surface classification. Keep these records unresolved
    # rather than counting cloud-contaminated pixels as environmental failures.
    if clouds > rule["maximum_cloud_fraction_percent"]:
        return None, "landcover_cloud_fraction_above_threshold"

    checks = {
        "bare_ground_pass": bare >= rule["minimum_bare_ground_percent"],
        "rangeland_limit_pass": rangeland <= rule["maximum_rangeland_percent"],
        "snow_ice_pass": snow <= rule["maximum_snow_ice_percent"],
        "cloud_fraction_pass": clouds <= rule["maximum_cloud_fraction_percent"],
        "anthropogenic_or_wet_cover_pass": (
            excluded <= rule["maximum_combined_trees_crops_built_water_flooded_percent"]
        ),
        "precipitation_proxy_pass": (
            precipitation <= rule["maximum_nasa_power_annual_precipitation_mm_day"]
        ),
        "humidity_context_pass": (
            humidity <= rule["maximum_nasa_power_annual_relative_humidity_percent"]
        ),
    }
    if not all(checks.values()):
        return None, "environmental_filter_failed"

    latitude = finite_number(row.get("latitude"))
    longitude = finite_number(row.get("longitude"))
    core_index = finite_number(row.get("core_terrain_index"))
    if (
        latitude is None or longitude is None or core_index is None
        or not -90 <= latitude <= 90 or not -180 <= longitude <= 180
    ):
        return None, "candidate_terrain_record_invalid"

    return {
        "id": row["id"],
        "latitude": latitude,
        "longitude": longitude,
        "terrain_rank_before_screen": terrain_rank,
        "core_terrain_index": core_index,
        "analysis_support_m": row.get("analysis_support_m"),
        "window_footprint_km": row.get("window_footprint_km"),
        "terrain": row.get("terrain", {}),
        "land_cover": {
            "source": "Impact Observatory / Esri / Microsoft Planetary Computer io-lulc-annual-v02, year 2023",
            "valid_pixel_percent": valid_pct,
            "class_fractions_percent": parsed_fractions,
        },
        "nasa_power": {
            "source": "NASA POWER RE climatology point",
            "annual_precipitation_mm_day": precipitation,
            "annual_relative_humidity_percent": humidity,
            "annual_air_temperature_2m_c": annual.get("air_temperature_2m_c"),
        },
        "eligibility_checks": checks,
        "interpretation": (
            "Eligible for specialist review and field-campaign prioritisation only; "
            "not a validated planetary analog or rover-suitability decision."
        ),
    }, "eligible"


def build_report(
    global_data: dict[str, Any],
    land_data: dict[str, Any],
    power_data: dict[str, Any],
    input_hashes: dict[str, str] | None = None,
) -> dict[str, Any]:
    land_by_id = land_data.get("candidate_results") or {}
    if not isinstance(land_by_id, dict):
        raise ValueError("Land-cover candidate_results must be a JSON object")

    power_by_coordinate: dict[tuple[float, float], dict[str, Any]] = {}
    for record in records(power_data.get("candidate_results")):
        coordinate = record.get("coordinate") or {}
        if coordinate.get("latitude") is None or coordinate.get("longitude") is None:
            continue
        try:
            power_by_coordinate[coordinate_key(coordinate["latitude"], coordinate["longitude"])] = record
        except ValueError:
            continue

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

    targets_data = global_data.get("targets") or {}
    target_reports: dict[str, Any] = {}
    shortlist_sizes: dict[str, int] = {}

    for target in TARGETS:
        rows = (targets_data.get(target, {}).get("candidate_windows") or [])[:SAMPLE_SIZE]
        shortlist_sizes[target] = len(targets_data.get(target, {}).get("candidate_windows") or [])
        eligible: list[dict[str, Any]] = []
        counts = {
            "sample_size": len(rows),
            "power_records_matched": 0,
            "landcover_processed": 0,
            "landcover_unavailable_or_missing": 0,
            "landcover_below_validity_threshold": 0,
            "landcover_cloud_screened_unresolved": 0,
            "fully_observed": 0,
            "eligible": 0,
            "excluded": 0,
            "unresolved": 0,
        }
        unresolved_reasons: dict[str, int] = {}

        for index, row in enumerate(rows, start=1):
            power = None
            try:
                power = power_by_coordinate.get(coordinate_key(row["latitude"], row["longitude"]))
            except (KeyError, ValueError):
                pass
            land = land_by_id.get(row.get("id"))

            if power:
                counts["power_records_matched"] += 1
            if not land or land.get("state") != "processed":
                counts["landcover_unavailable_or_missing"] += 1
            else:
                valid_pct = finite_number(land.get("valid_pixel_percent"))
                if valid_pct is None or valid_pct < RULES[target]["minimum_landcover_valid_pixel_percent"]:
                    counts["landcover_below_validity_threshold"] += 1
                else:
                    counts["landcover_processed"] += 1

            candidate, outcome = evaluate_candidate(target, row, land, power, index)
            if outcome == "eligible" and candidate is not None:
                counts["fully_observed"] += 1
                eligible.append(candidate)
            elif outcome.startswith("landcover_cloud_fraction"):
                counts["landcover_cloud_screened_unresolved"] += 1
                counts["unresolved"] += 1
                unresolved_reasons[outcome] = unresolved_reasons.get(outcome, 0) + 1
            elif outcome in {
                "landcover_unavailable",
                "landcover_validity_missing_or_invalid",
                "landcover_coverage_below_threshold",
                "landcover_fractions_missing",
                "landcover_unknown_class",
                "landcover_fraction_invalid",
                "landcover_fraction_total_inconsistent",
                "nasa_power_missing",
                "nasa_power_climate_value_missing",
                "candidate_terrain_record_invalid",
            }:
                counts["unresolved"] += 1
                unresolved_reasons[outcome] = unresolved_reasons.get(outcome, 0) + 1
            else:
                counts["fully_observed"] += 1
                counts["excluded"] += 1
                unresolved_reasons[outcome] = unresolved_reasons.get(outcome, 0) + 1

        eligible.sort(key=lambda row: (-row["core_terrain_index"], row["id"]))
        for rank, row in enumerate(eligible, start=1):
            row["screen_rank"] = rank

        counts["eligible"] = len(eligible)
        counts["screened_out"] = counts["excluded"]
        target_reports[target] = {
            "status": (
                "pilot_screen_complete_for_sample"
                if counts["unresolved"] == 0 else "pilot_screen_partial_coverage"
            ),
            "target": target,
            "screen_name": RULES[target]["screen_name"],
            "sample_scope": (
                f"First {SAMPLE_SIZE} rows of the published target-specific "
                f"{shortlist_sizes[target]}-candidate terrain shortlist, selected "
                "by the existing core-terrain order."
            ),
            "counts": counts,
            "unresolved_reasons": unresolved_reasons,
            "screening_rule": RULES[target]["rule"],
            "thresholds": {
                key: value for key, value in RULES[target].items()
                if key not in {"screen_name", "rule"}
            },
            "ranking_after_screen": (
                "Environmental eligibility filters are applied first. Eligible "
                "survivors are ordered by the unchanged core_terrain_index "
                "(descending), then candidate ID. No composite score is added."
            ),
            "candidates": eligible,
        }

    return {
        "schema_version": "1.1.0",
        "project": "ANALOG-X",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "pilot_environmental_screen",
        "purpose": (
            "Apply explicit environmental eligibility screens before ordering "
            "survivors by the existing terrain-only index."
        ),
        "scope": {
            "global_scan_status": global_data.get("status"),
            "global_inventory_complete": global_scan_complete,
            "global_land_tile_inventory_total": inventory_tiles,
            "global_glo90_land_tiles_processed": processed_tiles,
            "global_tile_failures": tile_failures,
            "global_terrain_windows_evaluated": windows_evaluated,
            "published_shortlist_per_target": shortlist_sizes,
            "environmental_screen_sample_per_target": SAMPLE_SIZE,
            "source_shortlist_selection": (
                f"First {SAMPLE_SIZE} rows in each published core-terrain shortlist, "
                "not a random or spatially blocked sample."
            ),
            "explicit_boundary": (
                "This is a pilot screen of the retained top-100 sample per target. "
                "It is not an environmental re-ranking of all 1,200 candidates, "
                "not a filter-before-ranking pass across all 5.85 million terrain "
                "windows, and not a validated global leaderboard."
            ),
        },
        "sources": {
            "land_cover": {
                "provider": "Impact Observatory / Esri / Microsoft Planetary Computer",
                "collection": "io-lulc-annual-v02",
                "year": land_data.get("source", {}).get("year", 2023),
                "native_resolution_m": land_data.get("source", {}).get("native_resolution_m", 10),
                "analysis_sampling_resolution_m": 30,
                "current_enrichment_state": land_data.get("state"),
                "total_candidate_windows": land_data.get("shortlist_candidate_windows_unique"),
                "processed_candidate_windows": land_data.get("processed_candidate_windows"),
                "coverage_percent_of_2400_shortlist": land_data.get("coverage_percent_of_shortlist"),
                "class_names": sorted(KNOWN_LANDCOVER_CLASSES),
                "cloud_treatment": (
                    "Cloud-class fraction above 5% is unresolved; it is not interpreted "
                    "as land cover or as an environmental failure."
                ),
                "limitations": [
                    "Sentinel-2-derived thematic product; not field observations.",
                    "The current 2,400-row enrichment is partial and especially incomplete in the Mars candidate inventory.",
                    "Rangeland is not equivalent to barren ground, exposed substrate or regolith.",
                    "The 30 m sampling grid does not create 30 m native information from a 10 m thematic product.",
                ],
            },
            "climate": {
                "provider": "NASA Langley Research Center",
                "product": "POWER RE climatology point API",
                "parameters_used": ["PRECTOTCORR", "RH2M"],
                "sampled_coordinates_per_target": SAMPLE_SIZE,
                "limitations": [
                    "Gridded climatology, not weather-station data or a forecast.",
                    "Precipitation and humidity thresholds are heuristic screening proxies, not a formal UNEP aridity-index or Köppen classification.",
                    "The sample is conditioned on the existing terrain shortlist and is not an unbiased global climate sample.",
                    "Two-metre air temperature and climatological precipitation do not measure surface temperature, soil moisture, subsurface ice or mineralogy.",
                ],
            },
        },
        "method": {
            "order": [
                "join land-cover and NASA POWER data to candidate coordinates",
                "exclude rows with missing, invalid, cloudy or inadequate environmental evidence as unresolved",
                "apply target-specific bare-ground, rangeland, snow, land-cover and climate triage filters",
                "sort eligible survivors by unchanged core_terrain_index descending",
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
        "interpretation": [
            "Terrain-only ranking can promote forest, crop, built, wet or snow/ice-covered places that are poor matches for an exposed-surface rehearsal.",
            "Rangeland is not treated as barren ground. The stricter Mars rule therefore removes candidates that passed only because rangeland was added to bare ground.",
            "The Mars survivors are dry, predominantly bare-surface screening leads only within the environmentally resolved part of the sampled top-100; unresolved rows must not be treated as failures or passes.",
            "The Moon survivors are exposed-ground screening leads only within the sampled top-100; coarse regional terrain scores do not establish lunar regolith, radiation, vacuum, thermal, resource or mobility equivalence.",
            "All land-cover and climate thresholds are explicit heuristic research-triage rules. They are not empirically calibrated planetary-analog criteria.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--global", dest="global_path", type=Path, default=GLOBAL)
    parser.add_argument("--landcover", type=Path, default=LANDCOVER)
    parser.add_argument("--power", type=Path, default=POWER)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    for path in (args.global_path, args.landcover, args.power):
        if not path.exists():
            raise FileNotFoundError(f"Required input does not exist: {path}")
    hashes = {
        "global_discovery": sha256(args.global_path),
        "global_landcover_enrichment": sha256(args.landcover),
        "global_power_enrichment": sha256(args.power),
    }
    report = build_report(
        read_json(args.global_path), read_json(args.landcover), read_json(args.power), hashes
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    for target in TARGETS:
        counts = report["targets"][target]["counts"]
        print(
            f"{target}: {counts['eligible']} eligible / "
            f"{counts['fully_observed']} assessed / {counts['unresolved']} unresolved "
            f"from {counts['sample_size']} sampled candidates"
        )
    print(f"Saved environmental pilot screen: {args.output}")


if __name__ == "__main__":
    main()
