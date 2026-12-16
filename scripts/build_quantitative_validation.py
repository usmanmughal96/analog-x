#!/usr/bin/env python3
"""Build transparent global, robustness, second-source, geology and field evidence diagnostics."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = ROOT / "data/global_discovery/global_discovery.json"
NASADEM = ROOT / "data/validation/nasadem_crosscheck.json"
ERA5_CLIMATE = ROOT / "data/validation/era5_climate_crosscheck.json"
LANDCOVER = ROOT / "data/global_discovery/global_landcover_enrichment.json"
POWER = ROOT / "data/global_discovery/global_power_enrichment.json"
LITHOLOGY = ROOT / "data/global_discovery/global_lithology_enrichment.json"
FIELD = ROOT / "data/field_validation/observations.json"
LABEL_VALIDATION = ROOT / "data/validation/independent_analog_label_validation.json"
REFERENCE_CASES = ROOT / "data/validation/known_analog_reference_cases.json"
USGS_ANALOG_POINTS = ROOT / "data/validation/usgs_terrestrial_analog_sites.geojson"
REGISTRY = ROOT / "data/source_registry.json"
MANIFEST = ROOT / "data/provenance/reproducibility_manifest.json"
OUT = ROOT / "data/validation/quantitative_validation.json"
PUBLIC_REPORT = ROOT / "data/validation/ranking_robustness_report.json"


def read(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def average_rank(values: list[float]) -> np.ndarray:
    """One-based average ranks, including deterministic handling of ties."""
    order = np.argsort(np.asarray(values), kind="mergesort")
    ranks = np.empty(len(values), dtype=float)
    start = 0
    while start < len(order):
        end = start + 1
        while end < len(order) and values[order[end]] == values[order[start]]:
            end += 1
        ranks[order[start:end]] = (start + 1 + end) / 2.0
        start = end
    return ranks


def spearman(a: list[float], b: list[float]) -> float | None:
    if len(a) < 3:
        return None
    ra, rb = average_rank(a), average_rank(b)
    if np.std(ra) == 0 or np.std(rb) == 0:
        return None
    return round(float(np.corrcoef(ra, rb)[0, 1]), 4)


def ranking_integrity(global_data: dict[str, Any]) -> dict[str, Any]:
    """Verify the published shortlist really follows the declared core-only contract."""
    checks: dict[str, Any] = {}
    all_valid = global_data.get("schema_version") == "1.1.0"
    for target in ("moon", "mars"):
        rows = global_data.get("targets", {}).get(target, {}).get("candidate_windows", [])
        ids = [row.get("id") for row in rows]
        expected = sorted(rows, key=lambda row: (-float(row["core_terrain_index"]), row["id"]))
        order_ok = ids == [row.get("id") for row in expected]
        primary_ranks = [row.get("shortlist_rank") for row in rows]
        secondary_ranks = [row.get("secondary_rank_within_primary_shortlist") for row in rows]
        rank_ok = primary_ranks == list(range(1, len(rows) + 1))
        secondary_ok = (
            len(secondary_ranks) == len(rows)
            and all(isinstance(rank, int) and not isinstance(rank, bool) for rank in secondary_ranks)
            and sorted(secondary_ranks) == list(range(1, len(rows) + 1))
        )
        unique_ok = len(ids) == len(set(ids))
        target_ok = bool(rows) and order_ok and rank_ok and secondary_ok and unique_ok
        checks[target] = {
            "candidate_count": len(rows),
            "primary_core_order_valid": order_ok,
            "primary_ranks_sequential": rank_ok,
            "secondary_diagnostic_ranks_permutation": secondary_ok,
            "candidate_ids_unique": unique_ok,
            "ranking_valid": target_ok,
        }
        all_valid = all_valid and target_ok
    contract = global_data.get("ranking_contract", {})
    contract_ok = (
        contract.get("ranking_ready") is True
        and contract.get("primary_feature_family") == "core"
        and contract.get("consensus_score") is False
    )
    completion = global_data.get("completion_contract", {})
    inventory_complete = (
        global_data.get("status") == "complete"
        and completion.get("complete_global_land_inventory_scan") is True
        and completion.get("shards_received") == completion.get("shards_expected") == 24
        and completion.get("tiles_assigned_to_shards") == completion.get("global_land_tile_inventory_total")
        and completion.get("tiles_processed") == completion.get("global_land_tile_inventory_total")
        and completion.get("tile_failures") == 0
    )
    ready = bool(all_valid and contract_ok and inventory_complete)
    return {
        "status": "ready" if ready else "stale_or_invalid",
        "ranking_ready": ready,
        "dataset_schema_version": global_data.get("schema_version"),
        "required_schema_version": "1.1.0",
        "ranking_contract_present": contract_ok,
        "complete_failure_free_inventory": inventory_complete,
        "targets": checks,
        "note": "Ranking readiness verifies data schema, ordering and rank integrity only. It does not establish independent scientific accuracy or planetary analog validity.",
    }


def blend_rank_sensitivity(
    rows: list[dict[str, Any]],
    *,
    top_k: int = 25,
    weights: tuple[float, ...] = tuple(round(i / 10, 1) for i in range(11)),
) -> dict[str, Any]:
    """Stress-test shortlist membership across core/secondary rank-family weights.

    The rank-percentile blend avoids mixing raw score distributions. It remains
    a sensitivity diagnostic because both families derive from the same GLO-90
    source and the candidate pool is already a bounded shortlist.
    """
    if not rows:
        return {"status": "no_global_candidates"}
    ids = [str(row["id"]) for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Rank sensitivity requires unique candidate IDs")
    core = [float(row["core_terrain_index"]) for row in rows]
    secondary = [float(row["secondary_diagnostic_index"]) for row in rows]
    if not all(math.isfinite(value) for value in core + secondary):
        raise ValueError("Rank sensitivity scores must be finite")

    n = len(rows)
    k = min(max(int(top_k), 1), n)
    core_order = sorted(range(n), key=lambda i: (-core[i], ids[i]))
    secondary_order = sorted(range(n), key=lambda i: (-secondary[i], ids[i]))
    core_ranks = average_rank(core)
    secondary_ranks = average_rank(secondary)
    denominator = max(n - 1, 1)
    core_percentiles = [(rank - 1.0) / denominator for rank in core_ranks]
    secondary_percentiles = [(rank - 1.0) / denominator for rank in secondary_ranks]
    core_top = {ids[i] for i in core_order[:k]}

    trials = []
    inclusion: Counter[str] = Counter()
    for weight in weights:
        if not 0.0 <= weight <= 1.0:
            raise ValueError("Rank-family weights must be in [0, 1]")
        blend = [
            weight * core_percentiles[i] + (1.0 - weight) * secondary_percentiles[i]
            for i in range(n)
        ]
        order = sorted(range(n), key=lambda i: (-blend[i], ids[i]))
        selected = {ids[i] for i in order[:k]}
        inclusion.update(selected)
        overlap = len(core_top & selected)
        trials.append({
            "core_family_weight": round(float(weight), 2),
            "secondary_family_weight": round(1.0 - float(weight), 2),
            "spearman_vs_core_rank": spearman(core, blend),
            f"top_{k}_overlap_with_core": overlap,
            f"top_{k}_overlap_pct_with_core": round(overlap / k * 100.0, 2),
            "top_candidates": [ids[i] for i in order[:k]],
        })

    ordered_inclusion = sorted(
        inclusion.items(),
        key=lambda item: (-item[1], item[0]),
    )
    overlap_values = [trial[f"top_{k}_overlap_with_core"] for trial in trials]
    rho_values = [
        trial["spearman_vs_core_rank"]
        for trial in trials
        if trial["spearman_vs_core_rank"] is not None
    ]
    return {
        "status": "computed_diagnostic_only",
        "method": "Blend core and secondary rank percentiles at fixed 0.1 increments from 0:100 to 100:0; compare each blended top-K with the declared core-only top-K.",
        "candidate_pool_size": n,
        "top_k": k,
        "weight_trials": trials,
        "summary": {
            "trial_count": len(trials),
            "top_k_overlap_min": min(overlap_values),
            "top_k_overlap_median": float(np.median(overlap_values)),
            "top_k_overlap_max": max(overlap_values),
            "spearman_vs_core_min": min(rho_values) if rho_values else None,
            "spearman_vs_core_median": float(np.median(rho_values)) if rho_values else None,
            "candidates_in_core_top_k_at_all_weights": [
                candidate_id for candidate_id in sorted(core_top)
                if inclusion[candidate_id] == len(trials)
            ],
            "top_candidates_by_sweep_frequency": [
                {"candidate_id": candidate_id, "selected_trials": count,
                 "selection_frequency_pct": round(count / len(trials) * 100.0, 2)}
                for candidate_id, count in ordered_inclusion[:min(50, n)]
            ],
        },
        "limitations": [
            "Both score families are derived from the same Copernicus GLO-90 source; this is not independent-source validation.",
            "The test blends rank percentiles within the retained shortlist; it does not perturb the original raw feature weights or rescan the global inventory.",
            "Rank stability does not establish analog validity, field truth, calibrated accuracy or mission suitability.",
        ],
    }



def feature_weight_sensitivity(
    rows: list[dict[str, Any]],
    reference_profile: dict[str, Any] | None,
    scales: dict[str, Any] | None,
    feature_keys: list[str] | None = None,
    *,
    top_k: int = 25,
) -> dict[str, Any]:
    """Perturb one core terrain feature at a time without changing the release rank.

    The baseline must reproduce the published core index before any sensitivity
    result is reported. Every scenario re-ranks only the retained candidate
    shortlist; it does not rescan the global DEM inventory.
    """
    if not rows:
        return {"status": "no_global_candidates"}
    if not isinstance(reference_profile, dict) or not isinstance(scales, dict):
        return {"status": "not_available_missing_reference_profile"}
    keys = list(feature_keys or [])
    if len(keys) < 2 or len(set(keys)) != len(keys):
        return {"status": "not_available_invalid_feature_family"}

    ids = [str(row.get("id", "")) for row in rows]
    if not all(ids) or len(ids) != len(set(ids)):
        raise ValueError("Feature-weight sensitivity requires unique non-empty candidate IDs")

    normalized_gaps: list[dict[str, float]] = []
    published_scores: list[float] = []
    for index, row in enumerate(rows):
        terrain = row.get("terrain")
        if not isinstance(terrain, dict):
            raise ValueError(f"Candidate {ids[index]} is missing terrain metrics")
        gaps: dict[str, float] = {}
        for key in keys:
            observed = terrain.get(key)
            reference = reference_profile.get(key)
            scale = scales.get(key)
            if any(isinstance(value, bool) or not isinstance(value, (int, float))
                   or not math.isfinite(float(value)) for value in (observed, reference, scale)):
                raise ValueError(f"Candidate {ids[index]} has missing/non-finite feature input: {key}")
            if float(scale) <= 0:
                raise ValueError(f"Feature scale must be positive: {key}")
            gaps[key] = abs(float(observed) - float(reference)) / float(scale)
        normalized_gaps.append(gaps)

        published = row.get("core_terrain_index")
        if isinstance(published, bool) or not isinstance(published, (int, float)) or not math.isfinite(float(published)):
            raise ValueError(f"Candidate {ids[index]} has an invalid published core score")
        published_scores.append(float(published))

    def score_with_factors(factors: dict[str, float]) -> list[float]:
        denominator = sum(factors.values())
        if denominator <= 0 or any(value < 0 or not math.isfinite(value) for value in factors.values()):
            raise ValueError("Feature-weight factors must be finite, non-negative and not all zero")
        return [
            round(100.0 * math.exp(
                -sum(gaps[key] * factors[key] for key in keys) / denominator
            ), 4)
            for gaps in normalized_gaps
        ]

    baseline_factors = {key: 1.0 for key in keys}
    baseline_scores = score_with_factors(baseline_factors)
    max_baseline_error = max(
        abs(expected - observed)
        for expected, observed in zip(baseline_scores, published_scores)
    )
    if max_baseline_error > 0.00011:
        return {
            "status": "baseline_formula_mismatch",
            "max_absolute_score_difference": round(max_baseline_error, 6),
            "note": "The perturbation audit was withheld because equal-weight recomputation did not reproduce the published core index.",
        }

    baseline_order = sorted(range(len(rows)), key=lambda i: (-published_scores[i], ids[i]))
    baseline_top = {ids[i] for i in baseline_order[:min(max(int(top_k), 1), len(rows))]}
    k = len(baseline_top)

    scenarios: list[tuple[str, dict[str, float]]] = [("equal_weight_baseline", baseline_factors)]
    for key in keys:
        lower = dict(baseline_factors)
        lower[key] = 0.5
        scenarios.append((f"downweight_{key}_0_5x", lower))
        higher = dict(baseline_factors)
        higher[key] = 2.0
        scenarios.append((f"upweight_{key}_2x", higher))
        excluded = dict(baseline_factors)
        excluded[key] = 0.0
        scenarios.append((f"exclude_{key}", excluded))

    trials = []
    inclusion: Counter[str] = Counter()
    overlaps: list[int] = []
    correlations: list[float] = []
    for name, factors in scenarios:
        scores = score_with_factors(factors)
        order = sorted(range(len(rows)), key=lambda i: (-scores[i], ids[i]))
        selected = {ids[i] for i in order[:k]}
        overlap = len(baseline_top & selected)
        inclusion.update(selected)
        overlaps.append(overlap)
        rho = spearman(published_scores, scores)
        if rho is not None:
            correlations.append(rho)
        trials.append({
            "scenario": name,
            "weight_factors": factors,
            "spearman_vs_published_core": rho,
            f"top_{k}_overlap_with_published_core": overlap,
            f"top_{k}_overlap_pct_with_published_core": round(100.0 * overlap / k, 2),
            "top_candidates": [ids[i] for i in order[:k]],
        })

    stable = sorted(candidate_id for candidate_id in baseline_top
                    if inclusion[candidate_id] == len(scenarios))
    frequency = sorted(inclusion.items(), key=lambda item: (-item[1], item[0]))
    return {
        "status": "computed_feature_weight_diagnostic_only",
        "method": (
            "Recompute the original IQR-normalized exponential terrain-distance score. "
            "For each core feature, separately apply 0.5x, 2x and exclusion perturbations; "
            "retain all other feature factors at 1.0. Compare top-K membership and rank "
            "correlation with the released equal-weight core ranking."
        ),
        "feature_keys": keys,
        "candidate_pool_size": len(rows),
        "top_k": k,
        "scenario_count": len(scenarios),
        "baseline_reproduction": {
            "passed": True,
            "max_absolute_score_difference": round(max_baseline_error, 6),
        },
        "weight_scenarios": trials,
        "summary": {
            "top_k_overlap_min": min(overlaps),
            "top_k_overlap_median": float(np.median(overlaps)),
            "top_k_overlap_max": max(overlaps),
            "spearman_vs_published_core_min": min(correlations) if correlations else None,
            "spearman_vs_published_core_median": float(np.median(correlations)) if correlations else None,
            "spearman_vs_published_core_max": max(correlations) if correlations else None,
            "published_top_k_candidates_retained_in_every_scenario": stable,
            "candidate_selection_frequency": [
                {
                    "candidate_id": candidate_id,
                    "selected_scenarios": count,
                    "selection_frequency_pct": round(100.0 * count / len(scenarios), 2),
                }
                for candidate_id, count in frequency[:min(50, len(frequency))]
            ],
        },
        "limitations": [
            "This is a feature-weight sensitivity diagnostic, not an independent-source validation or accuracy estimate.",
            "The score is recomputed only for the retained candidate shortlist; the global land inventory is not rescanned under each perturbation.",
            "All features still originate from the same Copernicus GLO-90 DSM and share its resolution, surface-object and coverage limitations.",
            "A stable ranking does not establish geological process equivalence, field truth, material similarity, resource access or rover suitability.",
        ],
    }


def documented_analog_reference_report(registry: dict[str, Any] | None) -> dict[str, Any]:
    """Summarize literature-documented analog contexts without turning them into labels."""
    if registry is None:
        return {
            "status": "awaiting_reference_registry",
            "case_count": 0,
            "auc_eligible_labels": 0,
            "note": "No external reference-case registry is present; no labels or benchmark results are inferred.",
        }
    if registry.get("schema_version") != "1.0.0":
        raise ValueError("Known-analog reference registry schema_version must be 1.0.0")
    cases = registry.get("cases")
    negatives = registry.get("negative_controls")
    if not isinstance(cases, list) or not isinstance(negatives, list):
        raise ValueError("Known-analog registry requires cases and negative_controls arrays")

    external_datasets = registry.get("external_spatial_reference_datasets", [])
    if not isinstance(external_datasets, list):
        raise ValueError("external_spatial_reference_datasets must be an array")
    for index, dataset in enumerate(external_datasets):
        if (not isinstance(dataset, dict)
                or not isinstance(dataset.get("title"), str)
                or not dataset["title"].strip()
                or not isinstance(dataset.get("doi"), str)
                or not dataset["doi"].strip()
                or not isinstance(dataset.get("url"), str)
                or not dataset["url"].startswith("https://")):
            raise ValueError(
                f"external spatial reference dataset[{index}] requires title, DOI and HTTPS URL"
            )

    seen: set[str] = set()
    target_counts = {"moon": 0, "mars": 0}
    awaiting_review = 0
    awaiting_footprint = 0
    adjudicated = 0
    for index, case in enumerate(cases):
        prefix = f"known analog case[{index}]"
        if not isinstance(case, dict):
            raise ValueError(f"{prefix} must be an object")
        case_id = case.get("case_id")
        if not isinstance(case_id, str) or not case_id or case_id in seen:
            raise ValueError(f"{prefix} requires a unique non-empty case_id")
        seen.add(case_id)
        if case.get("target") not in target_counts:
            raise ValueError(f"{prefix} target must be moon or mars")
        if not isinstance(case.get("site_name"), str) or not case["site_name"].strip():
            raise ValueError(f"{prefix} site_name is required")
        if not isinstance(case.get("task"), str) or not case["task"].strip():
            raise ValueError(f"{prefix} task is required")
        sources = case.get("sources")
        if not isinstance(sources, list) or not sources:
            raise ValueError(f"{prefix} requires at least one source")
        for source in sources:
            if (not isinstance(source, dict)
                    or not isinstance(source.get("url"), str)
                    or not source["url"].startswith("https://")
                    or not isinstance(source.get("publisher"), str)
                    or not source["publisher"].strip()):
                raise ValueError(f"{prefix} source requires publisher and HTTPS URL")
        if case.get("benchmark_label") is not None:
            raise ValueError(f"{prefix} benchmark_label must remain null until independent adjudication")
        if case.get("review_status") == "independently_adjudicated":
            adjudicated += 1
        else:
            awaiting_review += 1
        if case.get("geospatial_footprint_status") != "verified":
            awaiting_footprint += 1
        target_counts[case["target"]] += 1

    negative_ids: set[str] = set()
    for index, control in enumerate(negatives):
        prefix = f"negative control[{index}]"
        if not isinstance(control, dict):
            raise ValueError(f"{prefix} must be an object")
        case_id = control.get("case_id")
        if not isinstance(case_id, str) or not case_id or case_id in seen or case_id in negative_ids:
            raise ValueError(f"{prefix} requires a unique non-empty case_id")
        negative_ids.add(case_id)
        if control.get("target") not in target_counts:
            raise ValueError(f"{prefix} target must be moon or mars")
        for key in ("site_name", "task", "failure_criterion", "geospatial_footprint_ref"):
            if not isinstance(control.get(key), str) or not control[key].strip():
                raise ValueError(f"{prefix} requires {key}")
        sources = control.get("sources")
        if not isinstance(sources, list) or not sources:
            raise ValueError(f"{prefix} requires independent sources")
        for source in sources:
            if (not isinstance(source, dict)
                    or not isinstance(source.get("url"), str)
                    or not source["url"].startswith("https://")
                    or not isinstance(source.get("publisher"), str)
                    or not source["publisher"].strip()):
                raise ValueError(f"{prefix} source requires publisher and HTTPS URL")
        if control.get("benchmark_label") is not None:
            raise ValueError(f"{prefix} benchmark_label must remain null until independent adjudication")

    return {
        "status": "reference_context_registry_prepared" if cases else "awaiting_reference_cases",
        "case_count": len(cases),
        "target_counts": target_counts,
        "awaiting_independent_review": awaiting_review,
        "awaiting_verified_geospatial_footprint": awaiting_footprint,
        "independently_adjudicated_reference_cases": adjudicated,
        "negative_control_count": len(negatives),
        "external_spatial_reference_dataset_count": len(external_datasets),
        "auc_eligible_labels": 0,
        "interpretation": (
            "These are externally documented planetary-analog research contexts for reviewer "
            "benchmark design. They are not ANALOG-X field observations, candidate labels, "
            "classifier ground truth or an AUC dataset. A separate task-specific reviewer "
            "decision and verified spatial footprint are required before evaluation."
        ),
    }


def _valid_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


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


def usgs_analog_point_proximity_report(
    global_data: dict[str, Any],
    reference_layer: dict[str, Any] | None,
) -> dict[str, Any]:
    """Nearest-centre context only; never infer point-in-window or benchmark labels."""
    if not isinstance(reference_layer, dict):
        return {
            "status": "usgs_point_snapshot_unavailable",
            "interpretation": "No spatial proximity result was calculated.",
        }
    if reference_layer.get("type") != "FeatureCollection":
        raise ValueError("USGS reference point data must be a GeoJSON FeatureCollection")
    features = reference_layer.get("features")
    if not isinstance(features, list):
        raise ValueError("USGS GeoJSON FeatureCollection is missing its features array")

    output: dict[str, Any] = {}
    for target in ("moon", "mars"):
        rows = global_data.get("targets", {}).get(target, {}).get("candidate_windows", [])
        valid_rows = [
            row for row in rows
            if isinstance(row, dict)
            and isinstance(row.get("id"), str)
            and _valid_coordinate_pair(row.get("latitude"), row.get("longitude"))
        ]
        point_results = []
        for feature in features:
            if not isinstance(feature, dict):
                raise ValueError("USGS point feature must be an object")
            geometry = feature.get("geometry")
            properties = feature.get("properties")
            if not isinstance(geometry, dict) or geometry.get("type") != "Point":
                raise ValueError("USGS reference feature must have Point geometry")
            coordinates = geometry.get("coordinates")
            if not isinstance(coordinates, list) or len(coordinates) < 2:
                raise ValueError("USGS point geometry has invalid coordinates")
            geom_lon, geom_lat = coordinates[:2]
            if not _valid_coordinate_pair(geom_lat, geom_lon):
                raise ValueError("USGS point geometry coordinates are invalid")
            properties = properties if isinstance(properties, dict) else {}
            result = {
                "source_object_id": feature.get("id"),
                "site_name": properties.get("Name"),
                "analog_type": properties.get("AnalogType"),
                "analog_body_source_field": properties.get("AnalogBody"),
                "geometry_lon_lat": [geom_lon, geom_lat],
            }
            attr_lat, attr_lon = properties.get("Lat"), properties.get("Lon")
            if _valid_coordinate_pair(attr_lat, attr_lon):
                result["source_attribute_lat_lon"] = [attr_lat, attr_lon]
                offset = haversine_km(float(geom_lat), float(geom_lon), float(attr_lat), float(attr_lon))
                result["geometry_attribute_offset_km"] = round(offset, 4)
                result["coordinate_review_required"] = offset > 0.1
            else:
                result["source_attribute_lat_lon"] = None
                result["geometry_attribute_offset_km"] = None
                result["coordinate_review_required"] = True

            def nearest(lat: float, lon: float) -> dict[str, Any] | None:
                if not valid_rows:
                    return None
                match = min(
                    valid_rows,
                    key=lambda row: haversine_km(
                        lat, lon, float(row["latitude"]), float(row["longitude"])
                    ),
                )
                return {
                    "candidate_id": match["id"],
                    "candidate_global_sample_rank": match.get("global_sample_rank"),
                    "candidate_latitude": match["latitude"],
                    "candidate_longitude": match["longitude"],
                    "candidate_core_terrain_index": match.get("core_terrain_index"),
                    "window_footprint_km": match.get("window_footprint_km"),
                    "centre_distance_km": round(
                        haversine_km(
                            lat, lon, float(match["latitude"]), float(match["longitude"])
                        ),
                        4,
                    ),
                }

            result["nearest_shortlisted_candidate_from_feature_geometry"] = nearest(
                float(geom_lat), float(geom_lon)
            )
            result["nearest_shortlisted_candidate_from_source_attributes"] = (
                nearest(float(attr_lat), float(attr_lon))
                if _valid_coordinate_pair(attr_lat, attr_lon) else None
            )
            point_results.append(result)

        output[target] = {
            "shortlisted_candidate_count": len(valid_rows),
            "reference_point_count": len(point_results),
            "points": point_results,
        }

    return {
        "status": "nearest_candidate_centres_computed",
        "method": (
            "For each USGS point, compute great-circle distance to the nearest candidate "
            "centre among the retained global shortlist for each target. When the source "
            "Lat/Lon attributes are present, compute a second nearest-centre result from "
            "those coordinates as well."
        ),
        "moon": output["moon"],
        "mars": output["mars"],
        "limitations": [
            "Nearest-centre distance is not a polygon intersection, point-in-window test, analog verdict or benchmark label.",
            "The comparison is limited to the retained 1,200-row candidate shortlist per target, not all 5,852,396 globally evaluated windows.",
            "The USGS layer contains four points, not field-study polygons or instrument/traverse footprints.",
            "The source AnalogBody field is blank in the downloaded records; no target body is inferred.",
            "A coordinate discrepancy greater than 0.1 km is flagged and both coordinate representations are retained.",
            "All four USGS records are classified as Volcanic by the source layer; process similarity alone does not establish task transferability.",
        ],
        "auc_eligible_labels": 0,
    }


def _valid_coordinate_pair(latitude: Any, longitude: Any) -> bool:
    return (
        _valid_number(latitude)
        and _valid_number(longitude)
        and -90 <= float(latitude) <= 90
        and -180 <= float(longitude) <= 180
    )


def target_report(
    rows: list[dict[str, Any]],
    reference: dict[str, Any] | None = None,
    scales: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not rows:
        return {"status": "no_global_candidates"}
    core = [float(row["core_terrain_index"]) for row in rows]
    secondary = [float(row["secondary_diagnostic_index"]) for row in rows]
    core_order = np.argsort(np.asarray(core))[::-1]
    secondary_order = np.argsort(np.asarray(secondary))[::-1]
    id_to_secondary_rank = {
        rows[idx]["id"]: rank for rank, idx in enumerate(secondary_order, 1)
    }
    report: dict[str, Any] = {
        "candidate_pool_size": len(rows),
        "primary_ranking": "core_terrain_index descending",
        "secondary_ranking": "secondary_diagnostic_index descending, diagnostic only",
        "core_vs_secondary_spearman": spearman(core, secondary),
        "top_25_overlap": len(set(core_order[:25]) & set(secondary_order[:25])),
        "top_100_overlap": len(set(core_order[:100]) & set(secondary_order[:100])),
        "median_score_family_gap_points": round(float(np.median([
            abs(a - b) for a, b in zip(core, secondary)
        ])), 4),
        "rank_family_blend_sensitivity": blend_rank_sensitivity(rows),
        "core_feature_weight_sensitivity": feature_weight_sensitivity(
            rows,
            (reference or {}).get("profile", {}),
            scales or {},
            (reference or {}).get("feature_families", {}).get("core", []),
        ),
        "top_25_secondary_rank_range": [
            int(min(id_to_secondary_rank[rows[idx]["id"]] for idx in core_order[:min(25, len(rows))])),
            int(max(id_to_secondary_rank[rows[idx]["id"]] for idx in core_order[:min(25, len(rows))])),
        ],
        "interpretation": (
            "This diagnostic compares two different feature families derived from the same "
            "Copernicus GLO-90 source within the retained primary shortlist. It tests rank "
            "sensitivity to feature choice; it is not independent-source validation, model "
            "accuracy, field truth or a calibrated probability."
        ),
    }
    for n in (25, 100, 500):
        selected = [rows[i] for i in core_order[:min(n, len(rows))]]
        report[f"top_{n}_unique_source_tiles"] = len({row["tile_id"] for row in selected})
        report[f"top_{n}_occupied_10deg_cells"] = len({
            (int((row["latitude"] + 90) // 10), int((row["longitude"] + 180) // 10))
            for row in selected
        })
    return report


def build_public_robustness_report(payload: dict[str, Any]) -> dict[str, Any]:
    """Create the compact evidence-dashboard projection from the full report."""
    target_summaries: dict[str, Any] = {}
    for target in ("moon", "mars"):
        diagnostic = (
            payload.get("targets", {})
            .get(target, {})
            .get("core_feature_weight_sensitivity", {})
        )
        summary = diagnostic.get("summary", {})
        target_summaries[target] = {
            "candidate_pool_size": diagnostic.get("candidate_pool_size", 0),
            "top_k": diagnostic.get("top_k", 25),
            "scenario_count": diagnostic.get("scenario_count", 0),
            "baseline_reproduction": diagnostic.get("baseline_reproduction", {
                "passed": False,
                "max_absolute_score_difference": None,
            }),
            "top_25_overlap": {
                "min": summary.get("top_k_overlap_min"),
                "median": summary.get("top_k_overlap_median"),
                "max": summary.get("top_k_overlap_max"),
            },
            "spearman_vs_published_core": {
                "min": summary.get("spearman_vs_published_core_min"),
                "median": summary.get("spearman_vs_published_core_median"),
                "max": summary.get("spearman_vs_published_core_max"),
            },
            "stable_top_25_count": len(
                summary.get("published_top_k_candidates_retained_in_every_scenario", [])
            ),
            "stable_candidate_ids": summary.get(
                "published_top_k_candidates_retained_in_every_scenario", []
            ),
            "scenarios": [
                {
                    "name": trial.get("scenario"),
                    "spearman": trial.get("spearman_vs_published_core"),
                    "top_25_overlap": trial.get(
                        f"top_{diagnostic.get('top_k', 25)}_overlap_with_published_core"
                    ),
                }
                for trial in diagnostic.get("weight_scenarios", [])
            ],
        }

    proximity = payload.get("usgs_analog_point_proximity", {})
    moon_points = {
        str(point.get("source_object_id")): point
        for point in proximity.get("moon", {}).get("points", [])
    }
    mars_points = {
        str(point.get("source_object_id")): point
        for point in proximity.get("mars", {}).get("points", [])
    }
    site_ids = list(dict.fromkeys([*moon_points.keys(), *mars_points.keys()]))
    sites = []
    for site_id in site_ids:
        moon_point = moon_points.get(site_id, {})
        mars_point = mars_points.get(site_id, {})
        source = moon_point or mars_point

        def nearest(point: dict[str, Any], key: str) -> dict[str, Any] | None:
            result = point.get(key)
            if not isinstance(result, dict):
                return None
            return {
                "candidate_id": result.get("candidate_id"),
                "candidate_global_sample_rank": result.get("candidate_global_sample_rank"),
                "centre_distance_km": result.get("centre_distance_km"),
            }

        sites.append({
            "id": source.get("source_object_id"),
            "name": source.get("site_name"),
            "type": source.get("analog_type"),
            "geometry_lon_lat": source.get("geometry_lon_lat"),
            "source_attribute_lat_lon": source.get("source_attribute_lat_lon"),
            "coordinate_offset_km": source.get("geometry_attribute_offset_km"),
            "coordinate_review_required": bool(
                moon_point.get("coordinate_review_required")
                or mars_point.get("coordinate_review_required")
            ),
            "moon_nearest_from_geometry": nearest(
                moon_point, "nearest_shortlisted_candidate_from_feature_geometry"
            ),
            "moon_nearest_from_attributes": nearest(
                moon_point, "nearest_shortlisted_candidate_from_source_attributes"
            ),
            "mars_nearest_from_geometry": nearest(
                mars_point, "nearest_shortlisted_candidate_from_feature_geometry"
            ),
            "mars_nearest_from_attributes": nearest(
                mars_point, "nearest_shortlisted_candidate_from_source_attributes"
            ),
        })

    scan = payload.get("global_scan", {})
    references = payload.get("documented_analog_reference_registry", {})
    field = payload.get("ground_truth_validation", {})
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": payload.get("generated_at_utc"),
        "source": {
            "full_quantitative_report": "data/validation/quantitative_validation.json",
            "generator": "scripts/build_quantitative_validation.py",
            "interpretation": "This compact file is a display projection of the full quantitative report; use the full report for complete diagnostics and source data.",
        },
        "global_inventory": {
            "land_tiles_processed": scan.get("tiles_processed"),
            "land_tile_inventory_total": scan.get("global_land_tile_inventory_total"),
            "terrain_windows_evaluated": scan.get("candidate_windows_evaluated"),
            "shortlist_per_target": max(
                (value.get("candidate_pool_size", 0) for value in target_summaries.values()),
                default=0,
            ),
        },
        "ranking_sensitivity": {
            "method": (
                "For each core terrain descriptor, independently test 0.5x, 2x and exclusion "
                "weights, plus the equal-weight baseline. The baseline must reproduce the "
                "published core score before perturbations are reported."
            ),
            **target_summaries,
        },
        "documented_analog_reference_registry": {
            key: references.get(key)
            for key in (
                "status",
                "case_count",
                "target_counts",
                "awaiting_independent_review",
                "awaiting_verified_geospatial_footprint",
                "independently_adjudicated_reference_cases",
                "negative_control_count",
                "external_spatial_reference_dataset_count",
                "auc_eligible_labels",
            )
        },
        "usgs_point_proximity": {
            "status": proximity.get("status"),
            "method": proximity.get("method"),
            "auc_eligible_labels": proximity.get("auc_eligible_labels", 0),
            "sites": sites,
        },
        "field_validation": {
            "state": field.get("state"),
            "observations_total": field.get("observations_total", 0),
            "independently_reviewed_observations": field.get(
                "independently_reviewed_observations", 0
            ),
        },
        "interpretation": [
            "Feature-weight results are shortlist sensitivity diagnostics, not accuracy or independent-source validation.",
            "All core descriptors come from the same Copernicus GLO-90 source family; the global inventory is not rescanned under each alternative weighting.",
            "USGS distances are nearest-centre distances, not point-in-window intersections or evidence that the listed sites fail to be analogs.",
            "The downloaded USGS records are volcanic context points with no populated AnalogBody field; Baugur has a geometry/attribute coordinate discrepancy that requires review.",
            "No independent reviewer labels, AUC-eligible benchmark cases or ANALOG-X physical field observations are present unless separately recorded in the full report.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-ranking-ready", action="store_true")
    args = parser.parse_args()
    global_data = read(GLOBAL)
    if not global_data:
        payload: dict[str, Any] = {
            "schema_version": "2.0.0",
            "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "status": "awaiting_global_scan",
        }
    else:
        contract = global_data.get("completion_contract", {})
        targets: dict[str, Any] = {}
        reference_profiles = global_data.get("method", {}).get("target_reference_profiles", {})
        for target in ("moon", "mars"):
            rows = global_data.get("targets", {}).get(target, {}).get("candidate_windows", [])
            targets[target] = target_report(
                rows,
                reference_profiles.get(target),
                reference_profiles.get("earth_iqr", {}),
            )
        complete = (
            global_data.get("status") == "complete"
            and contract.get("complete_global_land_inventory_scan") is True
            and contract.get("tiles_processed") == contract.get("global_land_tile_inventory_total")
            and contract.get("tile_failures") == 0
        )
        payload = {
            "schema_version": "2.1.0",
            "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "status": "diagnostic_only",
            "ranking_release": ranking_integrity(global_data),
            "global_scan": {
                "status": global_data.get("status"),
                "global_land_tile_inventory_total": contract.get("global_land_tile_inventory_total"),
                "tiles_assigned_to_shards": contract.get("tiles_assigned_to_shards"),
                "tiles_processed": contract.get("tiles_processed"),
                "tile_failures": contract.get("tile_failures"),
                "tile_processing_coverage_pct": contract.get("tile_processing_coverage_pct"),
                "candidate_windows_evaluated": contract.get("candidate_windows_evaluated"),
                "shards_expected": contract.get("shards_expected"),
                "shards_received": contract.get("shards_received"),
                "complete_global_land_inventory_scan": complete,
                "coverage_definition": contract.get("coverage_definition"),
            },
            "targets": targets,
            "interpretation": (
                "Global terrain screening is complete only for the enumerated Copernicus GLO-90 "
                "land-tile inventory. The stored list is a bounded shortlist, not all evaluated "
                "windows. Primary rank uses the core terrain family only; the alternative family "
                "is diagnostic. Neither score is a probability, calibrated accuracy or analog verdict."
            ),
        }

    if not global_data:
        payload["ranking_release"] = {
            "status": "awaiting_global_scan",
            "ranking_ready": False,
            "required_schema_version": "1.1.0",
            "targets": {},
        }

    payload["documented_analog_reference_registry"] = documented_analog_reference_report(read(REFERENCE_CASES))
    payload["usgs_analog_point_proximity"] = usgs_analog_point_proximity_report(global_data or {}, read(USGS_ANALOG_POINTS))

    label_validation = read(LABEL_VALIDATION)
    payload["independent_analog_label_validation"] = label_validation or {
        "status": "awaiting_reference_labels",
        "note": "No independently sourced, reviewed positive/negative analog label file is present. No AUC or accuracy is inferred.",
    }

    landcover = read(LANDCOVER)
    if landcover:
        payload["global_land_cover_enrichment"] = {
            "state": landcover.get("state"),
            "shortlist_candidate_windows_unique": landcover.get("shortlist_candidate_windows_unique", 0),
            "processed_candidate_windows": landcover.get("processed_candidate_windows", 0),
            "coverage_percent_of_shortlist": landcover.get("coverage_percent_of_shortlist", 0),
            "source_collection": landcover.get("source", {}).get("collection"),
            "year": landcover.get("source", {}).get("year"),
            "interpretation": "2023 Sentinel-2-derived land-cover context for retained shortlist windows only; not geology or field truth.",
        }
    else:
        payload["global_land_cover_enrichment"] = {"state": "awaiting_enrichment"}

    power = read(POWER)
    if power:
        payload["global_nasa_power_climatology"] = {
            "state": power.get("state"),
            "scope": power.get("scope", {}),
            "parameters": power.get("source", {}).get("parameters", []),
            "interpretation": "NASA POWER gridded climatology at retained candidate coordinates, not in-situ observations or a full global climate raster.",
        }
    else:
        payload["global_nasa_power_climatology"] = {"state": "awaiting_enrichment"}

    lithology = read(LITHOLOGY)
    if lithology:
        payload["global_lithology_context"] = {
            "state": lithology.get("state"),
            "scope": lithology.get("scope", {}),
            "source": lithology.get("source", {}),
            "method": lithology.get("method", {}),
            "limitations": lithology.get("limitations", []),
            "interpretation": "Generalized GLiM centre-point context for retained candidates only. Not area-weighted, field-verified geology; excluded from candidate scoring.",
        }
    else:
        payload["global_lithology_context"] = {"state": "awaiting_enrichment"}

    nasadem = read(NASADEM)
    if nasadem:
        payload["independent_dem_crosscheck"] = {
            "state": nasadem.get("status"),
            "sites_attempted": nasadem.get("sites_attempted"),
            "sites_crosschecked": nasadem.get("sites_crosschecked", 0),
            "rank_concordance": nasadem.get("rank_concordance", {}),
            "source": nasadem.get("source"),
            "limits": nasadem.get("limitations", []),
            "interpretation": "Independent elevation-source check on a small selected overlap set; not field validation or a global accuracy estimate.",
        }
    else:
        payload["independent_dem_crosscheck"] = {"state": "awaiting_validation_run"}

    era5_climate = read(ERA5_CLIMATE)
    if era5_climate:
        era5_scope = era5_climate.get("scope", {})
        era5_summary = era5_climate.get("summary", {})
        payload["independent_climate_crosscheck"] = {
            "state": era5_climate.get("status"),
            "sampled_candidate_centres": era5_scope.get("sampled_candidate_centres", era5_summary.get("sample_count", 0)),
            "processed_candidate_centres": era5_scope.get("processed_candidate_centres", era5_summary.get("processed_count", 0)),
            "unique_era5_grid_cells": era5_summary.get("unique_era5_grid_cells_in_sample", 0),
            "classification_agreements": era5_summary.get("classification_agreements", 0),
            "classification_disagreements": era5_summary.get("classification_disagreements", 0),
            "cross_source_summary": era5_summary,
            "source": era5_climate.get("source", {}),
            "limitations": era5_climate.get("limitations", []),
            "interpretation": "A stratified source-sensitivity diagnostic against Copernicus ERA5; model-based reanalysis comparison, not ground truth, analogue accuracy or candidate relabeling.",
        }
    else:
        payload["independent_climate_crosscheck"] = {"state": "awaiting_validation_run"}

    field = read(FIELD) or {"status": "not_started", "observations": []}
    observations = field.get("observations", [])
    reviewed = [row for row in observations if row.get("review_status") == "independently_reviewed"]
    payload["ground_truth_validation"] = {
        "state": "independently_reviewed_observations_present" if reviewed else (
            "field_observations_unreviewed" if observations else "not_available"
        ),
        "observations_total": len(observations),
        "independently_reviewed_observations": len(reviewed),
        "note": (
            "Physical field validation can only be claimed for properties and locations covered by "
            "documented measurements and independent review. Protocols, proposed stations and desk data do not count."
        ),
    }

    manifest = read(MANIFEST)
    payload["reproducibility"] = {
        "manifest_state": "present" if manifest else "not_built",
        "manifest_sha256": sha256(MANIFEST),
        "hashed_repository_file_count": manifest.get("file_count") if manifest else 0,
        "source_registry_records": len(manifest.get("source_registry_records", [])) if manifest else 0,
        "manifest_generated_at_utc": manifest.get("generated_at_utc") if manifest else None,
        "quantitative_report_excluded_from_manifest": True,
        "manifest_reference_semantics": "manifest_sha256 and hashed_repository_file_count refer to the manifest loaded when this report was generated; the report itself is excluded from the manifest to avoid a circular dependency.",
        "limitations": [
            "SHA-256 establishes byte-level identity, not scientific validity or source authenticity.",
            "The manifest records the repository commit before its own final commit; it cannot hash its final committed bytes.",
            "The quantitative report is deliberately excluded from the manifest; the manifest does not attest the exact bytes of this report.",
            "Historical external retrieval metadata may be incomplete and must be traced through source registry and product-specific records.",
        ],
    }

    registry = read(REGISTRY) or {"sources": []}
    state_counts = Counter(row.get("state", "missing") for row in registry.get("sources", []))
    payload["evidence_registry"] = {
        "source_records": len(registry.get("sources", [])),
        "state_counts": dict(sorted(state_counts.items())),
        "rule": "browse_only, metadata_only and reference_only records are not represented as fully processed quantitative science inputs.",
    }

    payload["release_gate"] = {
        "ranking_release": "ready only when schema 1.1.0 core-only ordering and rank-integrity checks pass",
        "independent_analog_validation": "awaiting independently sourced, reviewed labels and spatially blocked held-out evaluation",
        "global_scan": "complete only when every enumerated land tile is processed and tile_failures=0",
        "quantitative_validation": "diagnostic-only until independent labels, spatially blocked tests and defensible held-out validation are available",
        "field_validation": "requires georeferenced observations, instrument/calibration provenance, permissions and independent review",
        "data_depth": "each source retains a state; browse images and catalogue metadata are not decoded science arrays",
        "reproducibility": "manifest and per-product source/method/parameter/provenance records required; hashes alone do not prove validity",
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    PUBLIC_REPORT.parent.mkdir(parents=True, exist_ok=True)
    public_report = build_public_robustness_report(payload)
    PUBLIC_REPORT.write_text(json.dumps(public_report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} ({payload['status']})")
    print(f"Wrote {PUBLIC_REPORT.relative_to(ROOT)}")
    ranking = payload.get("ranking_release", {})
    print(f"Ranking release: {ranking.get('status', 'unknown')}")
    if args.require_ranking_ready and ranking.get("ranking_ready") is not True:
        raise SystemExit("Ranking release gate failed: regenerate and verify the schema 1.1.0 core-only shortlist.")


if __name__ == "__main__":
    main()
