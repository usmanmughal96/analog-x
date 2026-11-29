#!/usr/bin/env python3
"""Fail-closed validation for a vehicle-specific rover mobility evidence record."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ASSESSMENT = ROOT / "data/validation/rover_mobility_assessment.json"

VEHICLE_FIELDS = [
    "platform_name_model", "source_reference", "operating_mass_kg", "wheel_count",
    "wheel_radius_m", "wheel_width_m", "ground_clearance_m",
    "maximum_longitudinal_slope_deg", "maximum_cross_slope_deg",
    "maximum_step_height_m", "maximum_obstacle_height_m", "allowable_sinkage_m",
    "maximum_slip_ratio", "minimum_traction_or_shear_limit", "ground_pressure_kpa",
    "turning_radius_m", "maximum_speed_m_s", "braking_distance_m",
    "energy_budget_wh", "thermal_operating_range_c", "communication_constraints",
    "hazard_detection_capability",
]
TERRAIN_FIELDS = [
    "dem_product_id", "dem_resolution_m", "vertical_uncertainty_m",
    "horizontal_registration_uncertainty_m", "valid_coverage_pct",
    "boulder_inventory_source", "crater_scarp_inventory_source",
    "slope_and_local_relief_method", "soil_bearing_strength_source",
    "traction_or_shear_measurement_source", "dust_or_surface_state_source",
    "illumination_and_thermal_model_id",
]


def missing_fields(obj: dict[str, Any], names: list[str]) -> list[str]:
    return [name for name in names if obj.get(name) in (None, "", [])]


def validate_assessment(data: dict[str, Any]) -> dict[str, Any]:
    vehicle = data.get("vehicle_requirements") or {}
    terrain = data.get("terrain_evidence") or {}
    routes = data.get("routes") or []
    trials = data.get("traverse_trials") or []
    review = data.get("engineering_review") or {}

    missing_vehicle = missing_fields(vehicle, VEHICLE_FIELDS)
    missing_terrain = missing_fields(terrain, TERRAIN_FIELDS)
    route_issues = []
    for index, route in enumerate(routes):
        prefix = f"routes[{index}]"
        for field in ("route_id", "hazard_map_source", "dem_resolution_m", "segments"):
            if route.get(field) in (None, "", []):
                route_issues.append(f"{prefix}.{field}")
        for j, segment in enumerate(route.get("segments", [])):
            for field in (
                "segment_id", "max_longitudinal_slope_deg", "max_cross_slope_deg",
                "maximum_step_m", "maximum_obstacle_m", "vertical_uncertainty_m",
                "horizontal_uncertainty_m", "coverage_pct", "bearing_strength_source",
                "traction_evidence_source",
            ):
                if segment.get(field) in (None, ""):
                    route_issues.append(f"{prefix}.segments[{j}].{field}")

    trial_issues = []
    for index, trial in enumerate(trials):
        prefix = f"traverse_trials[{index}]"
        for field in (
            "trial_id", "date_utc", "route_id", "vehicle_configuration",
            "instrumentation", "raw_log_reference", "result", "failure_or_deviation_notes",
        ):
            if trial.get(field) in (None, "", []):
                trial_issues.append(f"{prefix}.{field}")
        if trial.get("result") not in ("pass", "fail", "inconclusive"):
            trial_issues.append(f"{prefix}.result_invalid")

    review_required = (
        "reviewer_name", "affiliation", "qualification", "review_date_utc",
        "evidence_reviewed", "decision", "limitations",
    )
    missing_review = missing_fields(review, list(review_required))
    if review.get("decision") != "approved_for_defined_test_scope":
        missing_review.append("decision_not_approved_for_defined_test_scope")

    blockers = []
    if missing_vehicle:
        blockers.append("Vehicle engineering limits are incomplete: " + ", ".join(missing_vehicle))
    if missing_terrain:
        blockers.append("Terrain/physical-property evidence is incomplete: " + ", ".join(missing_terrain))
    if not routes:
        blockers.append("No route-specific hazard assessment has been supplied.")
    elif route_issues:
        blockers.append("Route/segment evidence is incomplete: " + ", ".join(route_issues))
    if not trials:
        blockers.append("No instrumented traverse trials are recorded.")
    elif trial_issues:
        blockers.append("Traverse-trial records are incomplete: " + ", ".join(trial_issues))
    if missing_review:
        blockers.append("Independent engineering review is incomplete: " + ", ".join(missing_review))

    evidence_complete = not blockers
    return {
        "status": (
            "evidence_package_complete_pending_mission_authority"
            if evidence_complete else "not_established"
        ),
        "evidence_package_complete": evidence_complete,
        "vehicle_specification_complete": not missing_vehicle,
        "terrain_evidence_complete": not missing_terrain,
        "route_assessment_complete": bool(routes) and not route_issues,
        "instrumented_trials_complete": bool(trials) and not trial_issues,
        "independent_engineering_review_complete": not missing_review,
        "blockers": blockers,
        "interpretation": (
            "Completeness of a documented evidence package is not a finding of safety or mission suitability. "
            "Any approval is limited to the named vehicle, configuration, route, load, environmental conditions "
            "and test scope; mission authority and operational hazard acceptance remain separate."
        ),
    }


def main() -> None:
    data = json.loads(ASSESSMENT.read_text(encoding="utf-8"))
    report = validate_assessment(data)
    print(json.dumps(report, indent=2))
    if report["status"] == "not_established":
        print("ROVER OPERATIONAL SUITABILITY: NOT ESTABLISHED")


if __name__ == "__main__":
    main()
