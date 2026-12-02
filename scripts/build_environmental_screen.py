#!/usr/bin/env python3
"""Build a bounded environmental-first pilot screen for ANALOG-X.

The cohort is the first 100 rows of each existing 1,200-candidate terrain
shortlist. This script does not rescan the global inventory and must not be
described as a global environmental ranking.
"""
from __future__ import annotations
import argparse
import hashlib
import json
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
EXCLUDED_COVER = ("trees", "crops", "built_area", "water", "flooded_vegetation")
RULES: dict[str, dict[str, Any]] = {
    "moon": {
        "screen_name": "Exposed, low-vegetation surface rehearsal",
        "minimum_bare_ground_percent": 60.0,
        "maximum_snow_ice_percent": 10.0,
        "maximum_combined_trees_crops_built_water_flooded_percent": 10.0,
        "maximum_nasa_power_annual_precipitation_mm_day": 1.0,
        "maximum_nasa_power_annual_relative_humidity_percent": 65.0,
        "minimum_landcover_valid_pixel_percent": 90.0,
        "rule": "bare_ground >= 60%; snow/ice <= 10%; trees + crops + built + water + flooded vegetation <= 10%; NASA POWER precipitation <= 1.0 mm/day; relative humidity <= 65%.",
    },
    "mars": {
        "screen_name": "Dry, open-surface field-process rehearsal",
        "minimum_bare_ground_plus_rangeland_percent": 80.0,
        "maximum_snow_ice_percent": 15.0,
        "maximum_combined_trees_crops_built_water_flooded_percent": 10.0,
        "maximum_nasa_power_annual_precipitation_mm_day": 1.0,
        "maximum_nasa_power_annual_relative_humidity_percent": 65.0,
        "minimum_landcover_valid_pixel_percent": 90.0,
        "rule": "bare ground + rangeland >= 80%; snow/ice <= 15%; trees + crops + built + water + flooded vegetation <= 10%; NASA POWER precipitation <= 1.0 mm/day; relative humidity <= 65%.",
    },
}


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def records(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [row for row in value if isinstance(row, dict)]
    if isinstance(value, dict):
        return [row for row in value.values() if isinstance(row, dict)]
    return []


def coordinate_key(latitude: Any, longitude: Any) -> tuple[float, float]:
    return round(float(latitude), 5), round(float(longitude), 5)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def evaluate_candidate(target: str, row: dict[str, Any], land: dict[str, Any] | None,
                       power: dict[str, Any] | None, terrain_rank: int) -> tuple[dict[str, Any] | None, str]:
    rule = RULES[target]
    if not land or land.get("state") != "processed":
        return None, "landcover_unavailable"
    try:
        valid_pct = float(land.get("valid_pixel_percent", 0))
    except (TypeError, ValueError):
        return None, "landcover_validity_missing"
    if valid_pct < rule["minimum_landcover_valid_pixel_percent"]:
        return None, "landcover_coverage_below_threshold"
    fractions = land.get("class_fractions_percent")
    if not isinstance(fractions, dict):
        return None, "landcover_fractions_missing"
    if not power:
        return None, "nasa_power_missing"
    annual = power.get("annual_metrics") or {}
    try:
        precipitation = float(annual["corrected_precipitation_mm_day"])
        humidity = float(annual["relative_humidity_2m_pct"])
    except (KeyError, TypeError, ValueError):
        return None, "nasa_power_climate_value_missing"

    def fraction(name: str) -> float:
        value = fractions.get(name, 0)
        try:
            return float(value) if value is not None else 0.0
        except (TypeError, ValueError):
            return 0.0

    bare, rangeland, snow = fraction("bare_ground"), fraction("rangeland"), fraction("snow_ice")
    excluded = sum(fraction(name) for name in EXCLUDED_COVER)
    surface_pass = (bare >= rule["minimum_bare_ground_percent"] if target == "moon"
                    else bare + rangeland >= rule["minimum_bare_ground_plus_rangeland_percent"])
    checks = {
        "surface_class_pass": surface_pass,
        "snow_ice_pass": snow <= rule["maximum_snow_ice_percent"],
        "anthropogenic_or_wet_cover_pass": excluded <= rule["maximum_combined_trees_crops_built_water_flooded_percent"],
        "precipitation_proxy_pass": precipitation <= rule["maximum_nasa_power_annual_precipitation_mm_day"],
        "humidity_context_pass": humidity <= rule["maximum_nasa_power_annual_relative_humidity_percent"],
    }
    if not all(checks.values()):
        return None, "environmental_filter_failed"
    return {
        "id": row["id"], "latitude": float(row["latitude"]), "longitude": float(row["longitude"]),
        "terrain_rank_before_screen": terrain_rank,
        "core_terrain_index": float(row["core_terrain_index"]),
        "analysis_support_m": row.get("analysis_support_m"),
        "window_footprint_km": row.get("window_footprint_km"),
        "terrain": row.get("terrain", {}),
        "land_cover": {
            "source": "Impact Observatory / Esri / Microsoft Planetary Computer io-lulc-annual-v02, year 2023",
            "valid_pixel_percent": valid_pct, "class_fractions_percent": fractions,
        },
        "nasa_power": {
            "source": "NASA POWER RE climatology point",
            "annual_precipitation_mm_day": precipitation,
            "annual_relative_humidity_percent": humidity,
            "annual_air_temperature_2m_c": annual.get("air_temperature_2m_c"),
        },
        "eligibility_checks": checks,
        "interpretation": "Eligible for specialist review and field-campaign prioritisation only; not a validated planetary analog or rover-suitability decision.",
    }, "eligible"


def build_report(global_data: dict[str, Any], land_data: dict[str, Any],
                 power_data: dict[str, Any], input_hashes: dict[str, str] | None = None) -> dict[str, Any]:
    land_by_id = land_data.get("candidate_results") or {}
    power_by_coordinate: dict[tuple[float, float], dict[str, Any]] = {}
    for record in records(power_data.get("candidate_results")):
        coordinate = record.get("coordinate") or {}
        if coordinate.get("latitude") is None or coordinate.get("longitude") is None:
            continue
        power_by_coordinate[coordinate_key(coordinate["latitude"], coordinate["longitude"])] = record
    target_reports: dict[str, Any] = {}
    for target in TARGETS:
        rows = (global_data.get("targets", {}).get(target, {}).get("candidate_windows", []))[:SAMPLE_SIZE]
        eligible: list[dict[str, Any]] = []
        counts = {
            "sample_size": len(rows), "power_records_matched": 0,
            "landcover_processed": 0, "landcover_unavailable_or_missing": 0,
            "landcover_below_validity_threshold": 0, "fully_observed": 0,
            "eligible": 0, "excluded": 0, "unresolved": 0,
        }
        for index, row in enumerate(rows, start=1):
            power = power_by_coordinate.get(coordinate_key(row["latitude"], row["longitude"]))
            land = land_by_id.get(row.get("id"))
            if power:
                counts["power_records_matched"] += 1
            if not land or land.get("state") != "processed":
                counts["landcover_unavailable_or_missing"] += 1
            elif float(land.get("valid_pixel_percent", 0) or 0) < RULES[target]["minimum_landcover_valid_pixel_percent"]:
                counts["landcover_below_validity_threshold"] += 1
            else:
                counts["landcover_processed"] += 1
            candidate, outcome = evaluate_candidate(target, row, land, power, index)
            if outcome == "eligible" and candidate is not None:
                counts["fully_observed"] += 1
                eligible.append(candidate)
            elif outcome in {"landcover_unavailable", "landcover_validity_missing",
                              "landcover_coverage_below_threshold", "landcover_fractions_missing",
                              "nasa_power_missing", "nasa_power_climate_value_missing"}:
                counts["unresolved"] += 1
            else:
                counts["fully_observed"] += 1
                counts["excluded"] += 1
        eligible.sort(key=lambda row: (-row["core_terrain_index"], row["id"]))
        for rank, row in enumerate(eligible, start=1):
            row["screen_rank"] = rank
        counts["eligible"] = len(eligible)
        counts["screened_out"] = counts["excluded"]
        target_reports[target] = {
            "status": "pilot_screen_complete_for_sample" if counts["unresolved"] == 0 else "pilot_screen_partial_coverage",
            "target": target, "screen_name": RULES[target]["screen_name"],
            "sample_scope": "First 100 rows of the published target-specific 1,200-candidate terrain shortlist, selected by the existing core-terrain order.",
            "counts": counts, "screening_rule": RULES[target]["rule"],
            "thresholds": {key: value for key, value in RULES[target].items() if key not in {"screen_name", "rule"}},
            "ranking_after_screen": "Environmental eligibility filters are applied first. Eligible survivors are ordered by the unchanged core_terrain_index (descending), then candidate ID. No composite score is added.",
            "candidates": eligible,
        }
    return {
        "schema_version": "1.0.0", "project": "ANALOG-X",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "pilot_environmental_screen",
        "purpose": "Apply explicit environmental eligibility screens before ordering survivors by the existing terrain-only index.",
        "scope": {
            "global_glo90_land_tiles_processed": global_data.get("global_scan", {}).get("tiles_processed"),
            "global_terrain_windows_evaluated": global_data.get("global_scan", {}).get("candidate_windows_evaluated"),
            "published_shortlist_per_target": 1200, "environmental_screen_sample_per_target": SAMPLE_SIZE,
            "source_shortlist_selection": "First 100 rows in each published core-terrain shortlist, not a random or spatially blocked sample.",
            "explicit_boundary": "This is a pilot screen of the retained top-100 sample per target. It is not an environmental re-ranking of all 1,200 candidates, not a filter-before-ranking pass across all 5.85 million terrain windows, and not a newly validated global leaderboard.",
        },
        "sources": {
            "land_cover": {
                "provider": "Impact Observatory / Esri / Microsoft Planetary Computer",
                "collection": "io-lulc-annual-v02", "year": land_data.get("source", {}).get("year", 2023),
                "native_resolution_m": land_data.get("source", {}).get("native_resolution_m", 10),
                "analysis_sampling_resolution_m": 30, "current_enrichment_state": land_data.get("state"),
                "total_candidate_windows": land_data.get("shortlist_candidate_windows_unique"),
                "processed_candidate_windows": land_data.get("processed_candidate_windows"),
                "coverage_percent_of_2400_shortlist": land_data.get("coverage_percent_of_shortlist"),
                "limitations": [
                    "Sentinel-2-derived thematic product; not field observations.",
                    "The current 2,400-row enrichment is partial and especially incomplete in the Mars candidate inventory.",
                    "Rangeland is not equivalent to barren regolith or vegetation-free ground.",
                ],
            },
            "climate": {
                "provider": "NASA Langley Research Center", "product": "POWER RE climatology point API",
                "parameters_used": ["PRECTOTCORR", "RH2M"], "sampled_coordinates_per_target": SAMPLE_SIZE,
                "limitations": [
                    "Gridded climatology, not weather-station data or a forecast.",
                    "Precipitation and humidity thresholds are screening proxies, not a formal UNEP aridity-index or Köppen classification.",
                    "The sample is conditioned on the existing terrain shortlist and is not an unbiased global climate sample.",
                ],
            },
        },
        "method": {
            "order": ["join land-cover and NASA POWER data to candidate coordinates",
                      "exclude rows with missing or inadequate environmental evidence",
                      "apply target-specific hard eligibility filters",
                      "sort eligible rows by unchanged core_terrain_index descending"],
            "excluded_cover_classes": list(EXCLUDED_COVER),
            "no_composite_environmental_score": True, "no_calibrated_probability": True,
            "no_independent_validation": True, "input_sha256": input_hashes or {},
        },
        "targets": target_reports,
        "interpretation": [
            "The screen demonstrates why terrain-only ranking can promote forest, crop, built, wet or snow/ice-covered places that are poor matches for a dry exposed-surface rehearsal.",
            "The Mars survivors are dry, open-land screening leads within the environmentally resolved part of the sampled top-100; unresolved rows must not be treated as failures or passes.",
            "The Moon survivors are exposed-ground screening leads within the sampled top-100; their coarse regional terrain scores do not establish lunar regolith, radiation, vacuum, thermal, resource or mobility equivalence.",
            "The filters are explicit heuristic research-triage rules. They require specialist review, broader coverage, independent labels and field validation before operational use.",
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
    report = build_report(read_json(args.global_path), read_json(args.landcover), read_json(args.power), hashes)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for target in TARGETS:
        counts = report["targets"][target]["counts"]
        print(f"{target}: {counts['eligible']} eligible / {counts['fully_observed']} assessed / {counts['unresolved']} unresolved from {counts['sample_size']} sampled candidates")
    print(f"Saved environmental pilot screen: {args.output}")


if __name__ == "__main__":
    main()
