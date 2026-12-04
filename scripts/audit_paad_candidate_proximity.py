#!/usr/bin/env python3
"""Reproduce the PAAD centre-to-centre proximity audit (no labels, no AUC)."""
from __future__ import annotations
import argparse, csv, hashlib, json, math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

R_KM = 6371.0
PAAD_CSV = Path("data/validation/sciencebase_priority_data/usgs_paad_2023/Planetary Aeolian Analog Database_core attributes.csv")
INVENTORY = Path("data/validation/sciencebase_priority_data_inventory.json")
DISCOVERY = Path("data/global_discovery/global_discovery.json")
SCREEN = Path("data/global_discovery/environmental_screen.json")
OUTPUT = Path("data/validation/paad_candidate_proximity_audit.json")

def haversine_km(a: dict[str, Any], b: dict[str, Any]) -> float:
    p1, p2 = math.radians(a["latitude"]), math.radians(b["latitude"])
    dp = math.radians(b["latitude"] - a["latitude"])
    dl = math.radians(b["longitude"] - a["longitude"])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_KM * math.asin(math.sqrt(min(1.0, max(0.0, h))))

def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    pos = (len(ordered) - 1) * p
    lo, hi = math.floor(pos), math.ceil(pos)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)

def nearest(site: dict[str, Any], candidates: list[dict[str, Any]]) -> dict[str, Any]:
    if not candidates:
        raise ValueError("Candidate set is empty")
    candidate = min(candidates, key=lambda c: haversine_km(site, c))
    return {
        "distance_km": round(haversine_km(site, candidate), 3),
        "candidate_id": candidate["id"],
        "latitude": candidate["latitude"], "longitude": candidate["longitude"],
        "core_terrain_index": candidate.get("core_terrain_index"),
        "shortlist_rank": candidate.get("shortlist_rank", candidate.get("terrain_rank_before_screen")),
        "surface_screen_rank": candidate.get("screen_rank"),
        "climate_status": candidate.get("climate_status"),
    }

def distance_summary(values: list[float]) -> dict[str, Any]:
    ordered = sorted(values)
    within = lambda limit: sum(value <= limit for value in ordered)
    return {
        "n": len(values), "min_km": round(min(values), 2),
        "p25_km": round(percentile(values, .25), 2),
        "median_km": round(percentile(values, .5), 2),
        "p75_km": round(percentile(values, .75), 2), "max_km": round(max(values), 2),
        "within_5_55_km": within(5.55), "within_25_km": within(25),
        "within_50_km": within(50), "within_100_km": within(100),
        "within_250_km": within(250), "within_500_km": within(500),
    }

def read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object at {path}")
    return data

def build(root: Path) -> dict[str, Any]:
    with (root / PAAD_CSV).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"Country", "Field_Site", "Center_Latitude", "Center_Longitude", "Dune_Type", "Köppen_Geiger_Climate_Classification"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError(f"PAAD CSV missing required columns: {sorted(required - set(reader.fieldnames or []))}")
        columns = len(reader.fieldnames or [])
        sites = []
        row_width_mismatches = 0
        for line, row in enumerate(reader, start=2):
            extra_fields = row.get(None) or []
            missing_fields = [name for name in (reader.fieldnames or []) if row.get(name) is None]
            if extra_fields or missing_fields:
                row_width_mismatches += 1
            try:
                lat, lon = float(row["Center_Latitude"]), float(row["Center_Longitude"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid PAAD coordinates on line {line}") from exc
            if not (math.isfinite(lat) and -90 <= lat <= 90 and math.isfinite(lon) and -180 <= lon <= 180):
                raise ValueError(f"Out-of-range PAAD coordinates on line {line}")
            sites.append({
                "country": row["Country"], "field_site": row["Field_Site"],
                "latitude": lat, "longitude": lon, "dune_type": row["Dune_Type"],
                "climate_class": row.get("Köppen_Geiger_Climate_Classification"),
                "csv_extra_fields": extra_fields,
                "csv_missing_fields": missing_fields,
            })
    if len(sites) != 45 or len({s["field_site"] for s in sites}) != 45:
        raise ValueError(f"Expected 45 unique PAAD sites; found {len(sites)}")

    inventory = read_json(root / INVENTORY)
    discovery = read_json(root / DISCOVERY)
    screen = read_json(root / SCREEN)
    source = next(s for s in inventory["sources"] if s["source_id"] == "usgs_paad_2023")
    file_record = source["files"][0]
    actual_csv_bytes = (root / PAAD_CSV).read_bytes()
    actual_csv_sha256 = hashlib.sha256(actual_csv_bytes).hexdigest()
    expected_csv_sha256 = file_record["download"]["sha256"]
    expected_csv_bytes = file_record["download"]["bytes_read"]
    if actual_csv_sha256 != expected_csv_sha256:
        raise ValueError(f"PAAD CSV SHA-256 mismatch: expected {expected_csv_sha256}, got {actual_csv_sha256}")
    if len(actual_csv_bytes) != expected_csv_bytes:
        raise ValueError(f"PAAD CSV byte-count mismatch: expected {expected_csv_bytes}, got {len(actual_csv_bytes)}")
    mars = discovery["targets"]["mars"]["candidate_windows"]
    surface = screen["targets"]["mars"]["surface_candidates"]
    climate = [c for c in surface if c.get("climate_status") == "climate_context_pass"]
    if len(mars) != 1200 or len(surface) != 36 or len(climate) != 35:
        raise ValueError("Expected 1,200 terrain candidates, 36 surface survivors and 35 climate-proxy passes")

    results = []
    for site in sites:
        results.append({
            **site,
            "nearest_mars_terrain_shortlist": nearest(site, mars),
            "nearest_mars_surface_screen": nearest(site, surface),
            "nearest_mars_climate_proxy_pass": nearest(site, climate),
        })
    d1 = [r["nearest_mars_terrain_shortlist"]["distance_km"] for r in results]
    d2 = [r["nearest_mars_surface_screen"]["distance_km"] for r in results]
    d3 = [r["nearest_mars_climate_proxy_pass"]["distance_km"] for r in results]
    countries = len({s["country"] for s in sites})
    return {
        "schema_version": "1.0.0", "project": "ANALOG-X",
        "status": "reference_proximity_audit_only_no_benchmark_labels",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source": {
            "publisher": "U.S. Geological Survey Astrogeology Science Center",
            "title": "PAAD: The Planetary Aeolian Analog Database",
            "doi": "10.5066/P9IFVZEX", "license": "CC0 1.0 Universal",
            "source_item_id": source["item_id"], "file_name": file_record["filename"],
            "file_sha256": actual_csv_sha256,
            "file_hash_verified": True,
            "file_bytes": len(actual_csv_bytes),
            "file_bytes_verified": True,
            "observed_records": len(sites), "unique_field_sites": len(sites),
            "unique_countries": countries, "valid_coordinate_records": len(sites),
            "csv_columns": columns,
            "rows_with_field_count_mismatch": row_width_mismatches,
            "csv_schema_audit": {
                "delimiter": ",",
                "column_count": columns,
                "record_count": len(sites),
                "rows_with_field_count_mismatch": row_width_mismatches,
                "blank_header_column_count": sum(1 for name in (reader.fieldnames or []) if not name),
                "coordinate_rows_valid": len(sites),
                "coordinate_rows_invalid_or_missing": 0,
            },
        },
        "candidate_sets": {
            "mars_terrain_shortlist": {"count": len(mars), "source": str(DISCOVERY), "reference": "Nili Patera", "scope": "Stored 1,200-candidate shortlist; not all 5,852,396 terrain windows."},
            "mars_surface_screen": {"count": len(surface), "source": str(SCREEN), "scope": "36 retained candidates passing the heuristic surface screen."},
            "mars_climate_proxy_pass": {"count": len(climate), "source": str(SCREEN), "scope": "35 retained candidates passing both heuristic surface and NASA POWER precipitation/humidity proxy screens."},
        },
        "method": {
            "distance": "Great-circle Haversine distance between each PAAD representative centre coordinate and the nearest candidate-window centre.",
            "unit": "kilometres", "thresholds_km": [5.55, 25, 50, 100, 250, 500],
            "window_width_km": 5.55, "spatial_intersection": False,
            "geometry_used": "PAAD representative centre coordinates only; verified dune polygons or complete field-study footprints are not used.",
            "labels_created": 0, "auc_computed": False,
        },
        "summary": {
            "paad_site_count": len(sites), "unique_countries": countries,
            "distance_to_nearest_candidate_km": {
                "mars_terrain_shortlist": distance_summary(d1),
                "mars_surface_screen": distance_summary(d2),
                "mars_climate_proxy_pass": distance_summary(d3),
            },
        },
        "results": results,
        "interpretation": [
            "PAAD is an external inventory of aeolian analog field-site contexts, not a set of interchangeable positive labels for every Mars terrain criterion.",
            "Nearest-centre distance is a proximity diagnostic only. It does not establish candidate-window intersection, identical dune morphology, process equivalence, site coverage or field validation.",
            "The compared Mars candidates are only the stored 1,200-window shortlist and its 36/35 environmental-screen subsets, not all 5,852,396 terrain windows.",
            "PAAD representative coordinates and approximate areal-coverage fields do not provide verified site polygons in this audit.",
            "No positive/negative labels, AUC, precision, recall or model-accuracy claims are produced.",
        ],
    }

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    report = build(args.root)
    output = args.output if args.output.is_absolute() else args.root / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output), "paad_sites": report["summary"]["paad_site_count"],
        "countries": report["summary"]["unique_countries"],
        "distance_summaries": report["summary"]["distance_to_nearest_candidate_km"],
        "auc_computed": report["method"]["auc_computed"],
    }, indent=2))

if __name__ == "__main__":
    main()
