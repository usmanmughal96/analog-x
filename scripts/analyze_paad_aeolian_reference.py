#!/usr/bin/env python3
"""Build a source-faithful PAAD point layer and shortlist-proximity diagnostic.

PAAD contains named terrestrial dune-field analog contexts and literature-derived
core attributes. This script does not create positive/negative labels, interpret
opaque dune-type abbreviations, infer study polygons, or validate Moon/Mars ranks.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "data/validation/sciencebase_priority_data/usgs_paad_2023/Planetary Aeolian Analog Database_core attributes.csv"
DEFAULT_GLOBAL = ROOT / "data/global_discovery/global_discovery.json"
DEFAULT_GEOJSON = ROOT / "data/validation/paad_aeolian_reference_sites.geojson"
DEFAULT_REPORT = ROOT / "data/validation/paad_aeolian_reference_analysis.json"
DOI = "10.5066/P9IFVZEX"
CITATION = (
    "Gullikson, A.L., Titus, T.N., and Hunter, M.A., 2023, PAAD: The Planetary "
    "Aeolian Analog Database: U.S. Geological Survey data release, "
    "https://doi.org/10.5066/P9IFVZEX."
)


def finite_number(value: Any) -> bool:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    return math.isfinite(number)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radians = math.radians
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(radians(lat1)) * math.cos(radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    return 6371.0088 * 2 * math.asin(min(1.0, math.sqrt(a)))


def read_paad(path: Path) -> tuple[list[dict[str, str]], str]:
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(text.splitlines())
    required = {
        "Country",
        "Field_Site",
        "Dune_Type",
        "Sand_Source",
        "Composition_of_Sand",
        "Center_Latitude",
        "Center_Longitude",
        "Köppen_Geiger_Climate_Classification",
        "References",
    }
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValueError(f"PAAD core CSV is missing required fields: {sorted(required - set(reader.fieldnames or []))}")
    rows = list(reader)
    if not rows:
        raise ValueError("PAAD core CSV contains no data rows")
    return rows, hashlib.sha256(raw).hexdigest()


def valid_site_rows(rows: list[dict[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    features: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, row in enumerate(rows, start=1):
        name = (row.get("Field_Site") or "").strip()
        country = (row.get("Country") or "").strip()
        try:
            lat = float(row["Center_Latitude"])
            lon = float(row["Center_Longitude"])
        except (KeyError, TypeError, ValueError):
            rejected.append({"row": index, "field_site": name, "reason": "missing_or_non_numeric_center_coordinates"})
            continue
        if (
            not name
            or not country
            or not math.isfinite(lat)
            or not math.isfinite(lon)
            or not -90 <= lat <= 90
            or not -180 <= lon <= 180
        ):
            rejected.append({"row": index, "field_site": name, "reason": "invalid_name_country_or_wgs84_coordinates"})
            continue
        base_id = f"PAAD-{index:03d}"
        if base_id in seen_ids:
            raise ValueError(f"Duplicate generated PAAD feature ID: {base_id}")
        seen_ids.add(base_id)
        properties = {
            key: (value.strip() if isinstance(value, str) else value)
            for key, value in row.items()
        }
        features.append({
            "type": "Feature",
            "id": base_id,
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": properties,
        })
    return features, rejected


def nearest_shortlist_centres(
    features: list[dict[str, Any]],
    global_data: dict[str, Any] | None,
) -> dict[str, Any]:
    if not isinstance(global_data, dict) or not isinstance(global_data.get("targets"), dict):
        return {
            "status": "global_discovery_unavailable",
            "moon": {"candidate_count": 0, "results": []},
            "mars": {"candidate_count": 0, "results": []},
            "interpretation": "PAAD coordinates were not compared with global candidate centres.",
        }

    output: dict[str, Any] = {}
    for target in ("moon", "mars"):
        rows = global_data.get("targets", {}).get(target, {}).get("candidate_windows", [])
        valid_candidates = [
            row for row in rows
            if isinstance(row, dict)
            and isinstance(row.get("id"), str)
            and finite_number(row.get("latitude"))
            and finite_number(row.get("longitude"))
            and -90 <= float(row["latitude"]) <= 90
            and -180 <= float(row["longitude"]) <= 180
        ]
        if not valid_candidates:
            output[target] = {"candidate_count": 0, "results": [], "summary": None}
            continue

        results = []
        for feature in features:
            lon, lat = feature["geometry"]["coordinates"]
            nearest = min(
                valid_candidates,
                key=lambda row: haversine_km(
                    lat,
                    lon,
                    float(row["latitude"]),
                    float(row["longitude"]),
                ),
            )
            distance = haversine_km(
                lat, lon, float(nearest["latitude"]), float(nearest["longitude"])
            )
            results.append({
                "paad_feature_id": feature["id"],
                "field_site": feature["properties"]["Field_Site"],
                "country": feature["properties"]["Country"],
                "paad_latitude": lat,
                "paad_longitude": lon,
                "nearest_candidate_id": nearest["id"],
                "nearest_candidate_global_sample_rank": nearest.get("global_sample_rank"),
                "nearest_candidate_latitude": nearest["latitude"],
                "nearest_candidate_longitude": nearest["longitude"],
                "nearest_candidate_core_terrain_index": nearest.get("core_terrain_index"),
                "nearest_candidate_center_distance_km": round(distance, 4),
            })
        distances = [row["nearest_candidate_center_distance_km"] for row in results]
        ordered = sorted(results, key=lambda row: row["nearest_candidate_center_distance_km"])
        output[target] = {
            "candidate_count": len(valid_candidates),
            "paad_sites_compared": len(results),
            "nearest_center_distance_km": {
                "minimum": round(min(distances), 4),
                "median": round(float(sorted(distances)[len(distances)//2]) if len(distances) % 2 else (sorted(distances)[len(distances)//2-1] + sorted(distances)[len(distances)//2]) / 2, 4),
                "maximum": round(max(distances), 4),
            },
            "closest_five_sites": ordered[:5],
            "results": results,
        }
    return {
        "status": "nearest_shortlist_centres_computed" if output["moon"]["candidate_count"] and output["mars"]["candidate_count"] else "partial_shortlist_coverage",
        "method": (
            "For each PAAD representative centre point, calculate the great-circle distance "
            "to the nearest candidate centre among the stored 1,200-window shortlist for each "
            "target. This is a centre-to-centre proximity diagnostic only."
        ),
        "moon": output["moon"],
        "mars": output["mars"],
        "limitations": [
            "The PAAD coordinates are representative site centres, not study polygons or complete dune-field boundaries.",
            "A nearest-centre distance is not a point-in-window test or a candidate match.",
            "The global candidate list is a retained shortlist, not all evaluated terrain windows.",
            "The GLO-90 score describes terrain morphology and does not include aeolian sediment supply, grain-size distributions, threshold friction velocity, moisture or wind transport.",
            "PAAD sites are documented Earth aeolian analog contexts, not task-specific positive or negative labels for every Moon or Mars experiment.",
            "No AUC-eligible labels or independent validation decisions are created.",
        ],
        "auc_eligible_labels": 0,
        "labels_created": 0,
    }


def build_analysis(
    csv_path: Path,
    global_path: Path | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    rows, source_sha = read_paad(csv_path)
    features, rejected = valid_site_rows(rows)
    if rejected:
        # Preserve the complete source table separately, but do not silently drop
        # invalid rows from a report advertised as all-site coverage.
        status = "partial_coordinate_coverage_requires_review"
    elif len(features) == 45:
        status = "45_site_reference_inventory_spatially_ready"
    else:
        status = "reference_inventory_parsed_review_expected_count"

    country_counts = Counter(feature["properties"]["Country"] for feature in features)
    dune_type_counts = Counter(feature["properties"]["Dune_Type"] or "UNSPECIFIED" for feature in features)
    climate_counts = Counter(
        feature["properties"]["Köppen_Geiger_Climate_Classification"] or "UNSPECIFIED"
        for feature in features
    )
    global_data = json.loads(global_path.read_text(encoding="utf-8")) if global_path and global_path.exists() else None
    proximity = nearest_shortlist_centres(features, global_data)

    geojson = {
        "type": "FeatureCollection",
        "name": "USGS PAAD representative dune-field centre locations",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "features": features,
    }
    report = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": status,
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source": {
            "publisher": "U.S. Geological Survey, Astrogeology Science Center",
            "title": "PAAD: The Planetary Aeolian Analog Database",
            "doi": DOI,
            "citation": CITATION,
            "landing_page": "https://www.usgs.gov/data/paad-planetary-aeolian-analog-database",
            "license": "CC0 1.0 Universal (official USGS data-release page)",
            "source_csv_path": str(csv_path),
            "source_csv_sha256": source_sha,
        },
        "inventory": {
            "source_record_count": len(rows),
            "valid_coordinate_feature_count": len(features),
            "rejected_coordinate_row_count": len(rejected),
            "country_count": len(country_counts),
            "country_record_counts": dict(sorted(country_counts.items())),
            "dune_type_raw_value_counts": dict(sorted(dune_type_counts.items())),
            "climate_class_value_counts": dict(sorted(climate_counts.items())),
            "coordinate_extent_wgs84": {
                "west": min(f["geometry"]["coordinates"][0] for f in features),
                "south": min(f["geometry"]["coordinates"][1] for f in features),
                "east": max(f["geometry"]["coordinates"][0] for f in features),
                "north": max(f["geometry"]["coordinates"][1] for f in features),
            } if features else None,
            "rejected_rows": rejected,
        },
        "candidate_shortlist_proximity": proximity,
        "interpretation": [
            "This is an ingestion and spatial-context audit of the published PAAD core-attributes table, not a new scientific analog discovery.",
            "The PAAD table is a 45-site literature-synthesized inventory; the coordinate fields are representative centres and not study polygons.",
            "Dune_Type abbreviations are preserved exactly as supplied. The allowlisted core CSV does not contain a separate abbreviation dictionary, so they are not decoded or reclassified.",
            "Areal_Coverage values are preserved as source text because units and notations vary; they are not normalized into comparable areas.",
            "Sand source and composition values are source descriptions/reference summaries, not measurements collected by ANALOG-X.",
            "The global ranking uses terrain descriptors derived from Copernicus GLO-90; it does not explicitly model aeolian sediment supply, grain size, moisture, wind or threshold friction velocity.",
            "The proximity results do not create benchmark labels, candidate matches, field observations or AUC eligibility.",
        ],
        "governance": {
            "external_source_data": True,
            "cc0_license": True,
            "analogx_physical_field_observations_created": 0,
            "independent_review_labels_created": 0,
            "benchmark_labels_created": 0,
            "candidate_verdicts_created": 0,
            "rover_suitability_claims_created": 0,
        },
    }
    return geojson, report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--global-discovery", type=Path, default=DEFAULT_GLOBAL)
    parser.add_argument("--geojson", type=Path, default=DEFAULT_GEOJSON)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    geojson, report = build_analysis(args.csv, args.global_discovery)
    args.geojson.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.geojson.write_text(json.dumps(geojson, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    report["outputs"] = {
        "geojson": args.geojson.as_posix(),
        "report": args.report.as_posix(),
    }
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "source_records": report["inventory"]["source_record_count"],
        "valid_coordinate_features": report["inventory"]["valid_coordinate_feature_count"],
        "country_count": report["inventory"]["country_count"],
        "nearest_moon_median_km": report["candidate_shortlist_proximity"].get("moon", {}).get("nearest_center_distance_km", {}).get("median"),
        "nearest_mars_median_km": report["candidate_shortlist_proximity"].get("mars", {}).get("nearest_center_distance_km", {}).get("median"),
        "labels_created": 0,
        "field_observations_created": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
