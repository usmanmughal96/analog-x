#!/usr/bin/env python3
"""Validate the ANALOG-X paired-site field experiment protocol and future records.

This checks study design and data integrity. It does not approve site access,
certify field safety, verify measurements or create observations.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "data/field_validation/paired_site_experiment_protocol.json"
DEFAULT_LEDGER = ROOT / "data/field_validation/observations.json"
SURFACE_CLASSES = {
    "dry_salt_crust", "moist_surface", "exposed_sediment",
    "channel_or_fan", "vegetation_or_other", "uncertain", "not_observed",
}


def valid_utc_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value.endswith("Z"):
        return False
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() == timezone.utc.utcoffset(parsed)


def validate_plan(plan: dict[str, Any], ledger: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    if plan.get("protocol_id") != "AX-PAIRED-HAMUN-001":
        errors.append("protocol_id must be AX-PAIRED-HAMUN-001")
    if plan.get("status") != "draft_protocol_not_registered":
        errors.append("status must remain draft_protocol_not_registered until independent registration")
    if plan.get("fieldwork_status") != "not_started":
        errors.append("fieldwork_status must remain not_started before data capture")
    if plan.get("observation_status") != "not_collected":
        errors.append("observation_status must remain not_collected before data capture")
    if plan.get("independent_review_status") != "not_started":
        errors.append("independent_review_status must remain not_started before data capture")

    scope = plan.get("scope", {})
    if scope.get("primary_study_window") != "hamun_i_mashkel":
        errors.append("primary_study_window must reference campaign-plan candidate hamun_i_mashkel")
    if not scope.get("research_question") or not scope.get("claim_boundary"):
        errors.append("research question and claim boundary are required")

    selection = plan.get("site_selection", {})
    arms = [selection.get("candidate_arm", {}), selection.get("comparator_arm", {})]
    if [arm.get("arm_code") for arm in arms] != ["A", "B"]:
        errors.append("site-selection arms must be ordered and coded A then B")
    if not arms[0].get("selection_method") or not arms[1].get("selection_method"):
        errors.append("both selection methods must be described")
    if arms[0].get("selection_method") == arms[1].get("selection_method"):
        errors.append("ANALOG-X and conventional comparator selection methods must differ")
    if arms[0].get("candidate_id") != "hamun_i_mashkel":
        errors.append("arm A must reference campaign-plan candidate hamun_i_mashkel")
    if not selection.get("freeze_rule") or not selection.get("matching_criteria"):
        errors.append("AOI freeze rule and pre-outcome matching criteria are required")
    if "exact station coordinates" not in selection.get("location_privacy", "").lower():
        errors.append("public protocol must keep exact station coordinates out of the repository")

    design = plan.get("design", {})
    pairs = design.get("minimum_matched_transect_pairs", 0)
    stations_per_transect = design.get("minimum_stations_per_transect", 0)
    if pairs < 3:
        errors.append("pilot requires at least three matched transect pairs")
    if stations_per_transect < 5:
        errors.append("pilot requires at least five stations per transect")
    if design.get("minimum_boundary_vertices_per_transect", 0) < 10:
        errors.append("pilot requires at least ten boundary vertices per transect")
    if design.get("minimum_planned_station_count_per_arm") != pairs * stations_per_transect:
        errors.append("planned station count per arm must equal matched pairs times stations per transect")
    if not 0 < design.get("duplicate_observation_fraction", 0) <= 1:
        errors.append("duplicate_observation_fraction must be in (0, 1]")
    if design.get("repeat_measurements_per_instrument_reading", 0) < 2:
        errors.append("instrument reading repeat count must be at least two")
    if "descriptive feasibility pilot only" not in design.get("pilot_inference", "").lower():
        errors.append("pilot inference must remain descriptive and non-confirmatory")

    roles = plan.get("roles_and_blinding", {})
    for key in ("selection_lead", "field_reference_team", "orbital_mapping_analyst",
                "independent_adjudicators", "data_custodian", "blinding_limits"):
        if not roles.get(key):
            errors.append(f"roles_and_blinding.{key} is required")
    if "without seeing the predicted orbital boundary" not in roles.get("field_reference_team", ""):
        errors.append("field reference team must be blinded to predicted orbital boundary")

    primary = plan.get("primary_outcome", {})
    if primary.get("name") != "median_absolute_boundary_position_error" or primary.get("unit") != "metres":
        errors.append("primary outcome must be median_absolute_boundary_position_error in metres")
    if not primary.get("definition") or not primary.get("uncertainty"):
        errors.append("primary outcome definition and uncertainty requirement are mandatory")

    gates = plan.get("pre_field_go_no_go", [])
    required_phrases = (
        "Written landowner or competent-authority access permission",
        "Current security, travel, weather",
        "Named field lead",
        "Confirmed instruments",
        "AOI and transect freeze",
        "Data-protection review",
    )
    for phrase in required_phrases:
        if not any(phrase.lower() in gate.lower() for gate in gates):
            errors.append(f"missing pre-field gate containing: {phrase}")

    if plan.get("protocol_deviations") != []:
        errors.append("protocol_deviations must start empty; add only timestamped deviations")
    state = plan.get("current_project_data_state", {})
    if state.get("committed_project_field_observation_count") != 0:
        errors.append("protocol must not pre-populate project field observation counts")
    if state.get("fieldwork_performed_under_this_protocol") is not False:
        errors.append("fieldwork_performed_under_this_protocol must be false initially")

    if ledger is not None:
        rows = ledger.get("observations", [])
        if not isinstance(rows, list):
            errors.append("project observation ledger observations must be a list")
        elif rows:
            errors.append("current project observation ledger must remain empty until this protocol is reviewed and fieldwork occurs")
        if ledger.get("status") != "not_started":
            errors.append("project observation ledger status must remain not_started before capture")
    return errors


def validate_observation_record(record: dict[str, Any], protocol: dict[str, Any]) -> list[str]:
    """Validate one future field record. Unit-test fixtures are not project observations."""
    errors: list[str] = []
    required = protocol.get("field_method", {}).get("minimum_record_fields", [])
    for key in required:
        if record.get(key) in (None, "", []):
            errors.append(f"missing required field: {key}")
    if record.get("experiment_id") != protocol.get("protocol_id"):
        errors.append("experiment_id does not match protocol_id")
    if record.get("arm_code") not in {"A", "B"}:
        errors.append("arm_code must be A or B")
    if record.get("surface_class") not in SURFACE_CLASSES:
        errors.append("surface_class is not in the controlled vocabulary")
    for key, low, high in (
        ("latitude_wgs84", -90, 90),
        ("longitude_wgs84", -180, 180),
        ("coordinate_accuracy_m", 0, 1e9),
    ):
        try:
            numeric = float(record.get(key))
            if not math.isfinite(numeric) or not low <= numeric <= high:
                errors.append(f"{key} outside valid numeric range")
        except (TypeError, ValueError):
            errors.append(f"{key} must be finite numeric data")
    for key in ("date_utc", "measurement_time_utc"):
        if not valid_utc_timestamp(record.get(key)):
            errors.append(f"{key} must be explicit ISO 8601 UTC ending in Z")
    if record.get("permission_decision") not in {"documented_for_activity", "not_required_documented"}:
        errors.append("permission_decision must document the applicable permission state")
    for key in ("photo_ids", "instrument_ids"):
        if not isinstance(record.get(key), list):
            errors.append(f"{key} must be a list")
    if not isinstance(record.get("uncertainty_notes"), str) or not record.get("uncertainty_notes").strip():
        errors.append("uncertainty_notes are required, including a reason when uncertainty cannot be estimated")
    return errors


def validate_boundary_reference_record(record: dict[str, Any], protocol: dict[str, Any]) -> list[str]:
    """Validate one separate transect-level field-reference boundary record."""
    errors: list[str] = []
    if record.get("record_type") != "transect_boundary_reference":
        errors.append("record_type must be transect_boundary_reference")
    if record.get("experiment_id") != protocol.get("protocol_id"):
        errors.append("experiment_id does not match protocol_id")
    if record.get("candidate_id") != "hamun_i_mashkel":
        errors.append("candidate_id must be hamun_i_mashkel")
    if record.get("arm_code") not in {"A", "B"}:
        errors.append("arm_code must be A or B")

    for key in (
        "boundary_record_id",
        "matched_pair_id",
        "transect_id",
        "frozen_orbital_boundary_code",
        "observer_code",
        "permission_status",
        "safety_observations",
    ):
        value = record.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"missing boundary field: {key}")

    digest = record.get("frozen_orbital_boundary_sha256")
    if (
        not isinstance(digest, str)
        or len(digest) != 64
        or any(character not in "0123456789abcdefABCDEF" for character in digest)
    ):
        errors.append("frozen_orbital_boundary_sha256 must be a 64-character SHA-256")

    if record.get("permission_decision") not in {
        "documented_for_activity",
        "not_required_documented",
    }:
        errors.append("permission_decision must be documented")
    if record.get("blinding_confirmation") is not True:
        errors.append("blinding_confirmation must be explicitly true")

    vertices = record.get("field_reference_vertices")
    if not isinstance(vertices, list) or len(vertices) < 10:
        errors.append("at least ten field-reference boundary vertices are required")
        vertices = vertices if isinstance(vertices, list) else []

    seen_ids: set[str] = set()
    for index, vertex in enumerate(vertices):
        if not isinstance(vertex, dict):
            errors.append(f"vertex {index} must be an object")
            continue

        vertex_id = vertex.get("vertex_id")
        if not isinstance(vertex_id, str) or not vertex_id.strip() or vertex_id in seen_ids:
            errors.append(f"vertex {index} requires a unique vertex_id")
        else:
            seen_ids.add(vertex_id)

        for key, lower, upper in (
            ("latitude_wgs84", -90, 90),
            ("longitude_wgs84", -180, 180),
            ("coordinate_accuracy_m", 0, 1e9),
        ):
            try:
                numeric = float(vertex.get(key))
                if not math.isfinite(numeric) or not lower <= numeric <= upper:
                    errors.append(f"vertex {index} {key} outside valid numeric range")
            except (TypeError, ValueError):
                errors.append(f"vertex {index} {key} must be finite numeric data")

        if not valid_utc_timestamp(vertex.get("measurement_time_utc")):
            errors.append(
                f"vertex {index} measurement_time_utc must be explicit ISO 8601 UTC ending in Z"
            )
        observer = vertex.get("observer_code")
        if not isinstance(observer, str) or not observer.strip():
            errors.append(f"vertex {index} observer_code is required")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    args = parser.parse_args()
    plan = json.loads(args.protocol.read_text(encoding="utf-8"))
    ledger = json.loads(args.ledger.read_text(encoding="utf-8"))
    errors = validate_plan(plan, ledger)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        raise SystemExit(1)
    print(f"Paired-site protocol valid: {plan['protocol_id']}")
    print("STATUS: draft only; no fieldwork, observations, registration or independent review claimed.")
    print(f"Project observation ledger remains empty: {len(ledger.get('observations', []))} rows.")


if __name__ == "__main__":
    main()
