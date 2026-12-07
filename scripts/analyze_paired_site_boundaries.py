#!/usr/bin/env python3
"""Compute preregistered paired-site boundary-position errors from future records.

Station records, field-reference boundaries and the frozen orbital interpretation
remain separate inputs. This tool does not create or certify field observations.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
from pathlib import Path
from typing import Any

from scripts.validate_paired_site_experiment import validate_boundary_reference_record

PROTOCOL_ID = "AX-PAIRED-HAMUN-001"


def _finite(value: Any, label: str, *, minimum: float = 0.0) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be numeric") from exc
    if not math.isfinite(result) or result < minimum:
        raise ValueError(f"{label} must be finite and >= {minimum}")
    return result


def _median(values: list[float]) -> float | None:
    return statistics.median(values) if values else None


def _quantile(values: list[float], probability: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def analyze_payload(
    field_export: dict[str, Any],
    orbital_collection: dict[str, Any],
    protocol: dict[str, Any],
    *,
    orbital_file_sha256: str,
    projected_crs: str,
    field_export_sha256: str | None = None,
) -> dict[str, Any]:
    """Compute field-vertex distances to matching frozen orbital boundary lines."""
    try:
        from pyproj import CRS, Transformer
        from shapely.geometry import Point, shape
        from shapely.ops import transform
    except ImportError as exc:
        raise RuntimeError(
            "Install science/field_analysis_requirements.txt to run boundary analysis."
        ) from exc

    if protocol.get("protocol_id") != PROTOCOL_ID:
        raise ValueError(f"Protocol must be {PROTOCOL_ID}")
    if field_export.get("project") != "ANALOG-X":
        raise ValueError("Field export project must be ANALOG-X")
    boundaries = field_export.get("transect_boundaries")
    if not isinstance(boundaries, list) or not boundaries:
        raise ValueError("Field export must contain transect_boundaries")
    if orbital_collection.get("type") != "FeatureCollection":
        raise ValueError("Orbital boundary input must be a GeoJSON FeatureCollection")

    collection_meta = orbital_collection.get("properties") or {}
    for key in ("protocol_id", "frozen_at_utc", "map_analyst_code", "source_scene_ids"):
        if collection_meta.get(key) in (None, "", []):
            raise ValueError(f"Orbital FeatureCollection metadata requires {key}")
    if collection_meta.get("protocol_id") != PROTOCOL_ID:
        raise ValueError("Orbital boundary FeatureCollection protocol_id mismatch")
    from scripts.validate_paired_site_experiment import valid_utc_timestamp
    if not valid_utc_timestamp(collection_meta.get("frozen_at_utc")):
        raise ValueError("Orbital frozen_at_utc must be an explicit ISO 8601 UTC timestamp ending in Z")
    if not isinstance(collection_meta.get("source_scene_ids"), list):
        raise ValueError("Orbital source_scene_ids must be a list")
    if not isinstance(collection_meta.get("map_analyst_code"), str):
        raise ValueError("Orbital map_analyst_code must be a string")

    crs = CRS.from_user_input(projected_crs)
    if not crs.is_projected:
        raise ValueError("projected_crs must be a projected CRS, not geographic")
    if not crs.axis_info:
        raise ValueError("projected_crs has no axis unit metadata")
    unit_to_m = float(crs.axis_info[0].unit_conversion_factor or 0)
    if not math.isfinite(unit_to_m) or unit_to_m <= 0:
        raise ValueError("projected_crs must expose a valid linear unit conversion")
    transformer = Transformer.from_crs("EPSG:4326", crs, always_xy=True)

    features_by_key: dict[tuple[str, str, str, str], tuple[Any, dict[str, Any]]] = {}
    features = orbital_collection.get("features")
    if not isinstance(features, list) or not features:
        raise ValueError("Orbital boundary FeatureCollection must contain features")
    for index, feature in enumerate(features):
        if not isinstance(feature, dict):
            raise ValueError(f"Orbital feature {index} must be an object")
        properties = feature.get("properties") or {}
        key_fields = ("boundary_code", "arm_code", "matched_pair_id", "transect_id")
        for key in key_fields:
            if properties.get(key) in (None, ""):
                raise ValueError(f"Orbital feature {index} missing properties.{key}")
        if properties.get("candidate_id") != "hamun_i_mashkel":
            raise ValueError(f"Orbital feature {index} candidate_id must be hamun_i_mashkel")
        geometry = shape(feature.get("geometry"))
        if geometry.is_empty or geometry.geom_type not in {"LineString", "MultiLineString"}:
            raise ValueError(f"Orbital feature {index} geometry must be LineString or MultiLineString")
        if not geometry.is_valid:
            raise ValueError(f"Orbital feature {index} geometry is invalid")
        projected = transform(transformer.transform, geometry)
        if projected.is_empty or not projected.is_valid:
            raise ValueError(f"Orbital feature {index} could not be projected to {projected_crs}")
        image_pixel_size = _finite(
            properties.get("image_pixel_size_m"),
            f"Orbital feature {index} image_pixel_size_m",
        )
        georeg_uncertainty = _finite(
            properties.get("georegistration_uncertainty_m"),
            f"Orbital feature {index} georegistration_uncertainty_m",
        )
        key = tuple(str(properties[name]) for name in key_fields)
        if key in features_by_key:
            raise ValueError(f"Duplicate orbital feature key: {key}")
        features_by_key[key] = (
            projected,
            {
                "image_pixel_size_m": image_pixel_size,
                "georegistration_uncertainty_m": georeg_uncertainty,
                "source_scene_ids": properties.get(
                    "source_scene_ids", collection_meta["source_scene_ids"]
                ),
                "frozen_at_utc": collection_meta["frozen_at_utc"],
            },
        )

    output_rows: list[dict[str, Any]] = []
    seen_transects: set[tuple[str, str, str]] = set()
    for record_index, record in enumerate(boundaries):
        errors = validate_boundary_reference_record(record, protocol)
        if errors:
            raise ValueError(
                f"transect_boundaries[{record_index}] invalid: " + "; ".join(errors)
            )
        if record.get("frozen_orbital_boundary_sha256", "").lower() != orbital_file_sha256.lower():
            raise ValueError(
                f"{record.get('boundary_record_id')}: frozen orbital boundary SHA-256 does not match supplied GeoJSON"
            )
        key = (
            str(record["frozen_orbital_boundary_code"]),
            str(record["arm_code"]),
            str(record["matched_pair_id"]),
            str(record["transect_id"]),
        )
        if key not in features_by_key:
            raise ValueError(f"No frozen orbital boundary feature matches {key}")
        duplicate_key = (
            str(record["arm_code"]),
            str(record["matched_pair_id"]),
            str(record["transect_id"]),
        )
        if duplicate_key in seen_transects:
            raise ValueError(f"Duplicate field boundary for arm/pair/transect {duplicate_key}")
        seen_transects.add(duplicate_key)

        orbital_line, map_meta = features_by_key[key]
        vertex_errors: list[float] = []
        vertex_rows: list[dict[str, Any]] = []
        for vertex in record["field_reference_vertices"]:
            point = Point(float(vertex["longitude_wgs84"]), float(vertex["latitude_wgs84"]))
            projected_point = transform(transformer.transform, point)
            if projected_point.is_empty:
                raise ValueError(
                    f"{record['boundary_record_id']}: a field vertex could not be projected"
                )
            distance_m = float(projected_point.distance(orbital_line) * unit_to_m)
            vertex_errors.append(distance_m)
            vertex_rows.append(
                {
                    "vertex_id": vertex["vertex_id"],
                    "absolute_boundary_position_error_m": distance_m,
                    "gnss_coordinate_accuracy_m": float(vertex["coordinate_accuracy_m"]),
                    "measurement_time_utc": vertex["measurement_time_utc"],
                    "observer_code": vertex["observer_code"],
                }
            )

        output_rows.append(
            {
                "boundary_record_id": record["boundary_record_id"],
                "arm_code": record["arm_code"],
                "matched_pair_id": record["matched_pair_id"],
                "transect_id": record["transect_id"],
                "field_reference_vertex_count": len(vertex_errors),
                "median_absolute_boundary_position_error_m": _median(vertex_errors),
                "q1_absolute_boundary_position_error_m": _quantile(vertex_errors, 0.25),
                "q3_absolute_boundary_position_error_m": _quantile(vertex_errors, 0.75),
                "maximum_absolute_boundary_position_error_m": max(vertex_errors),
                "map_image_pixel_size_m": map_meta["image_pixel_size_m"],
                "map_georegistration_uncertainty_m": map_meta["georegistration_uncertainty_m"],
                "orbital_source_scene_ids": map_meta["source_scene_ids"],
                "orbital_map_frozen_at_utc": map_meta["frozen_at_utc"],
                "vertex_errors": vertex_rows,
            }
        )

    by_pair: dict[str, dict[str, dict[str, Any]]] = {}
    for row in output_rows:
        arms = by_pair.setdefault(row["matched_pair_id"], {})
        if row["arm_code"] in arms:
            raise ValueError(
                f"Matched pair {row['matched_pair_id']} has more than one transect for arm {row['arm_code']}"
            )
        arms[row["arm_code"]] = row

    paired_differences: list[dict[str, Any]] = []
    incomplete_pairs: list[dict[str, str]] = []
    for pair_id in sorted(by_pair):
        arms = by_pair[pair_id]
        if "A" not in arms or "B" not in arms:
            incomplete_pairs.append(
                {
                    "matched_pair_id": pair_id,
                    "missing_arm": "A" if "A" not in arms else "B",
                }
            )
            continue
        arm_a = float(arms["A"]["median_absolute_boundary_position_error_m"])
        arm_b = float(arms["B"]["median_absolute_boundary_position_error_m"])
        paired_differences.append(
            {
                "matched_pair_id": pair_id,
                "arm_a_median_error_m": arm_a,
                "arm_b_median_error_m": arm_b,
                "arm_a_minus_arm_b_error_m": arm_a - arm_b,
            }
        )

    differences = [row["arm_a_minus_arm_b_error_m"] for row in paired_differences]
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "protocol_id": PROTOCOL_ID,
        "status": "exploratory_boundary_error_analysis_not_independent_planetary_validation",
        "inputs": {
            "field_export_sha256": field_export_sha256,
            "orbital_geojson_sha256": orbital_file_sha256,
            "projected_crs": crs.to_string(),
            "distance_unit": "metres",
            "orbital_map_frozen_at_utc": collection_meta["frozen_at_utc"],
            "orbital_map_analyst_code": collection_meta["map_analyst_code"],
            "source_scene_ids": collection_meta["source_scene_ids"],
        },
        "primary_outcome": {
            "definition": "Median of the shortest horizontal distances from independently surveyed field-reference boundary vertices to the frozen orbital interpretation boundary.",
            "transect_results": output_rows,
            "matched_pair_differences": paired_differences,
            "incomplete_matched_pairs": incomplete_pairs,
            "median_arm_a_minus_arm_b_error_m": _median(differences),
            "minimum_matched_pairs_required_by_protocol": protocol["design"]["minimum_matched_transect_pairs"],
            "complete_matched_pair_count": len(paired_differences),
            "minimum_pair_count_met": len(paired_differences)
            >= protocol["design"]["minimum_matched_transect_pairs"],
            "paired_difference_range_m": (
                {"minimum": min(differences), "maximum": max(differences)} if differences else None
            ),
        },
        "uncertainty_components_not_combined": {
            "note": "GNSS accuracy, image pixel size and georegistration uncertainty are reported separately. No unsupported root-sum-square or confidence interval is calculated.",
            "reported_per_vertex": "gnss_coordinate_accuracy_m",
            "reported_per_transect": [
                "map_image_pixel_size_m",
                "map_georegistration_uncertainty_m",
            ],
        },
        "interpretation_limits": [
            "This computes a boundary-position error for the named Hamun-i-Mashkel surface-mapping task only.",
            "The result is conditional on the supplied frozen map file, selected projected CRS, field-reference vertices and their documented support.",
            "It does not estimate Moon/Mars transferability, mineralogy, subsurface resources, rover mobility, landing safety or mission suitability.",
            "A three-pair pilot is descriptive feasibility evidence, not a powered confirmatory study; no p-value or causal claim is produced.",
            "Exact coordinates are omitted from this summary output; retain controlled raw files and location keys under the agreed data-governance rules.",
        ],
        "independent_review_status": "not_performed_by_this_script",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--field-export", type=Path, required=True)
    parser.add_argument("--orbital-boundary-geojson", type=Path, required=True)
    parser.add_argument(
        "--protocol",
        type=Path,
        default=Path("data/field_validation/paired_site_experiment_protocol.json"),
    )
    parser.add_argument(
        "--projected-crs",
        required=True,
        help="Projected CRS for the AOI, supplied by the analyst (e.g., a suitable local UTM zone).",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    field_bytes = args.field_export.read_bytes()
    orbital_bytes = args.orbital_boundary_geojson.read_bytes()
    field_payload = json.loads(field_bytes)
    orbital_payload = json.loads(orbital_bytes)
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    result = analyze_payload(
        field_payload,
        orbital_payload,
        protocol,
        orbital_file_sha256=hashlib.sha256(orbital_bytes).hexdigest(),
        projected_crs=args.projected_crs,
        field_export_sha256=hashlib.sha256(field_bytes).hexdigest(),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": result["status"],
                "transects": len(result["primary_outcome"]["transect_results"]),
                "complete_matched_pairs": result["primary_outcome"]["complete_matched_pair_count"],
                "minimum_pair_count_met": result["primary_outcome"]["minimum_pair_count_met"],
                "median_arm_a_minus_arm_b_error_m": result["primary_outcome"][
                    "median_arm_a_minus_arm_b_error_m"
                ],
                "independent_review_status": result["independent_review_status"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
