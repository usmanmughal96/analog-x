#!/usr/bin/env python3
"""Audit whether independent technical-review invitations and claims may proceed.

This is a fail-closed readiness gate. It never contacts reviewers, modifies
review packets, creates labels or invents owner/custodian/retention details.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
NOTICE = ROOT / "docs" / "REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md"
BLIND_PACKET = ROOT / "data" / "validation" / "independent_analog_review_packet.json"
ATFA_PACKET = ROOT / "data" / "validation" / "atfa_external_review_packet.json"
LABELS = ROOT / "data" / "validation" / "independent_analog_labels.json"
OBSERVATIONS = ROOT / "data" / "field_validation" / "observations.json"
MEASUREMENT_BUNDLE = ROOT / "data" / "field_validation" / "measurement_bundle.json"
OUTPUT = ROOT / "data" / "validation" / "independent_review_release_readiness.json"

REQUIRED_NOTICE_FIELDS = {
    "data_custodian": r"^\s*-\s*\*\*Data custodian / responsible maintainer:\*\*\s*(.+?)\s*$",
    "private_contact_route": r"^\s*-\s*\*\*Private contact route for questions, correction or withdrawal requests:\*\*\s*(.+?)\s*$",
    "retention_period": r"^\s*-\s*\*\*Retention period and planned deletion trigger:\*\*\s*(.+?)\s*$",
    "authorized_access_roles": r"^\s*-\s*\*\*People authorized to access the private archive:\*\*\s*(.+?)\s*$",
    "compensation_arrangement": r"^\s*-\s*\*\*Any compensation, reimbursement or other consideration:\*\*\s*(.+?)\s*$",
}
PLACEHOLDER_MARKERS = (
    "[name or role to be supplied by the project owner]",
    "[maintainer-controlled address or other secure route]",
    "[specific period or event to be agreed and disclosed before invitations]",
    "[list roles, not public credentials]",
    '[state the actual arrangement, or "none" if confirmed]',
)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Required readiness input is missing: {path.relative_to(ROOT)}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object in {path.relative_to(ROOT)}")
    return payload


def _notice_field_values(notice: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for key, pattern in REQUIRED_NOTICE_FIELDS.items():
        match = re.search(pattern, notice, flags=re.MULTILINE)
        values[key] = match.group(1).strip() if match else ""
    return values


def _is_unresolved(value: str) -> bool:
    normalized = value.strip().lower()
    if not normalized or normalized.startswith("[") or normalized.endswith("]"):
        return True
    unresolved_terms = ("to be supplied", "to be agreed", "maintainer-controlled", "list roles", "state the actual")
    return any(term in normalized for term in unresolved_terms)


def build_report(
    notice: str,
    blind_packet: dict[str, Any],
    atfa_packet: dict[str, Any],
    labels: dict[str, Any],
    observations: dict[str, Any],
    measurement_bundle: dict[str, Any] | None = None,
) -> dict[str, Any]:
    notice_values = _notice_field_values(notice)
    unresolved_fields = [key for key, value in notice_values.items() if _is_unresolved(value)]
    placeholder_markers_present = [marker for marker in PLACEHOLDER_MARKERS if marker in notice]

    blind_case_rows = blind_packet.get("cases", [])
    blind_cases = len(blind_case_rows) if isinstance(blind_case_rows, list) else int(blind_case_rows.get("count", 0))
    blind_expected = int(blind_packet.get("sampling", {}).get("cases_per_target", 0)) * 2
    atfa_case_rows = atfa_packet.get("cases", [])
    atfa_cases = int(atfa_packet.get("case_count", len(atfa_case_rows) if isinstance(atfa_case_rows, list) else 0))
    atfa_reviews = int(atfa_packet.get("review_summary", {}).get("reviews_received", 0))
    label_rows = labels.get("labels", [])
    observation_rows = observations.get("observations", [])
    measurement_bundle = measurement_bundle or {}
    measurement_rows = measurement_bundle.get("observations", [])
    instrument_rows = measurement_bundle.get("instruments", [])
    raw_file_rows = measurement_bundle.get("raw_files", [])
    label_count = len(label_rows) if isinstance(label_rows, list) else int(label_rows.get("count", 0))
    observation_count = len(observation_rows) if isinstance(observation_rows, list) else int(observation_rows.get("count", 0))
    bundle_observation_count = len(measurement_rows) if isinstance(measurement_rows, list) else 0
    instrument_count = len(instrument_rows) if isinstance(instrument_rows, list) else 0
    raw_file_count = len(raw_file_rows) if isinstance(raw_file_rows, list) else 0

    # Reuse the exact predeclared 20% SHA-256 spatial-group holdout used by
    # validate_analog_labels.py. A non-empty label file is not a performance gate.
    try:
        from .validate_analog_labels import group_is_held_out, validate_rows
    except ImportError:
        from validate_analog_labels import group_is_held_out, validate_rows

    label_rows_valid = isinstance(label_rows, list)
    label_validation_error = None
    if label_rows_valid:
        try:
            validate_rows(label_rows)
        except (TypeError, ValueError) as error:
            label_rows_valid = False
            label_validation_error = str(error)

    label_target_gates: dict[str, Any] = {}
    for target in ("moon", "mars"):
        target_rows = [row for row in label_rows if isinstance(row, dict) and row.get("target") == target] if isinstance(label_rows, list) else []
        groups = sorted({str(row["spatial_group"]) for row in target_rows if isinstance(row.get("spatial_group"), str)})
        held_out_groups = {group for group in groups if group_is_held_out(group)}
        test_rows = [row for row in target_rows if row.get("spatial_group") in held_out_groups]
        positive_groups = {row["spatial_group"] for row in test_rows if row.get("label") == "positive"}
        negative_groups = {row["spatial_group"] for row in test_rows if row.get("label") == "negative"}
        positive_count = sum(row.get("label") == "positive" for row in test_rows)
        negative_count = sum(row.get("label") == "negative" for row in test_rows)
        reasons: list[str] = []
        if not label_rows_valid:
            reasons.append("independent label records fail the required provenance/schema contract")
        if len(held_out_groups) < 5:
            reasons.append("requires at least 5 held-out spatial groups")
        if positive_count == 0 or negative_count == 0:
            reasons.append("held-out split must contain both positive and negative labels")
        if len(positive_groups) < 2:
            reasons.append("positive labels must occur in at least 2 held-out spatial groups")
        if len(negative_groups) < 2:
            reasons.append("negative labels must occur in at least 2 held-out spatial groups")
        label_target_gates[target] = {
            "label_count": len(target_rows),
            "held_out_spatial_group_count": len(held_out_groups),
            "held_out_positive_count": positive_count,
            "held_out_negative_count": negative_count,
            "held_out_positive_spatial_group_count": len(positive_groups),
            "held_out_negative_spatial_group_count": len(negative_groups),
            "minimum_held_out_spatial_groups": 5,
            "minimum_held_out_groups_per_class": 2,
            "eligible_for_spatial_holdout_performance_metrics": not reasons,
            "gate_reasons": reasons,
        }
    auc_allowed = (
        label_rows_valid
        and all(item["eligible_for_spatial_holdout_performance_metrics"] for item in label_target_gates.values())
    )

    # A physical measurement count alone is not a field-validation gate.
    # Require a matching ledger/bundle record set, explicit independent-review
    # status, geolocation, measurements, registered instruments and raw files.
    instrument_ids = {
        str(row.get("instrument_id"))
        for row in instrument_rows
        if isinstance(row, dict) and row.get("instrument_id")
    } if isinstance(instrument_rows, list) else set()
    bundle_observation_ids = {
        str(row.get("observation_id"))
        for row in measurement_rows
        if isinstance(row, dict) and row.get("observation_id")
    } if isinstance(measurement_rows, list) else set()
    ledger_observation_ids = {
        str(row.get("observation_id"))
        for row in observation_rows
        if isinstance(row, dict) and row.get("observation_id")
    } if isinstance(observation_rows, list) else set()
    ledger_and_bundle_match = (
        bool(ledger_observation_ids)
        and ledger_observation_ids == bundle_observation_ids
        and len(ledger_observation_ids) == observation_count == bundle_observation_count
    )
    def _utc_timestamp(value: Any) -> bool:
        if not isinstance(value, str) or not value.endswith("Z"):
            return False
        try:
            from datetime import datetime
            datetime.fromisoformat(value[:-1] + "+00:00")
            return True
        except ValueError:
            return False

    valid_instruments = {
        str(row.get("instrument_id")): row
        for row in instrument_rows
        if isinstance(row, dict)
        and row.get("instrument_id")
        and row.get("calibration_status") in {"calibrated", "field_check_passed"}
        and "calibration_date_utc" in row
        and "calibration_reference" in row
        and "field_check_result" in row
        and row.get("make")
        and row.get("model")
        and row.get("serial_number")
        and row.get("operator_id")
        and isinstance(row.get("units_supported"), list)
    } if isinstance(instrument_rows, list) else {}
    measurement_rows_reviewed = bool(measurement_rows) and len(valid_instruments) == instrument_count
    if measurement_rows_reviewed:
        for row in measurement_rows:
            if not isinstance(row, dict) or row.get("review_status") != "independently_reviewed":
                measurement_rows_reviewed = False
                break
            review = row.get("review")
            if not (
                isinstance(review, dict)
                and review.get("reviewer_id")
                and review.get("qualification")
                and review.get("affiliation")
                and _utc_timestamp(review.get("review_time_utc"))
                and review.get("review_scope")
                and isinstance(review.get("evidence_refs"), list)
                and len(review["evidence_refs"]) > 0
                and review.get("conflict_of_interest") is not None
                and review.get("decision") == "accepted_with_scope"
            ):
                measurement_rows_reviewed = False
                break
            if not all(row.get(key) for key in ("observation_id", "station_id", "candidate_id", "observation_kind", "interpretation_separation")):
                measurement_rows_reviewed = False
                break
            if not _utc_timestamp(row.get("observed_at_utc")) or not _utc_timestamp(row.get("measurement_time_utc")):
                measurement_rows_reviewed = False
                break
            if not isinstance(row.get("observer_ids"), list) or not row["observer_ids"]:
                measurement_rows_reviewed = False
                break
            if not all(isinstance(row.get(key), list) for key in ("photo_ids", "sample_ids", "instrument_ids")):
                measurement_rows_reviewed = False
                break
            geolocation = row.get("geolocation", {})
            if not isinstance(geolocation, dict):
                measurement_rows_reviewed = False
                break
            if not (
                isinstance(geolocation.get("latitude_wgs84_deg"), (int, float))
                and -90 <= geolocation["latitude_wgs84_deg"] <= 90
                and isinstance(geolocation.get("longitude_wgs84_deg"), (int, float))
                and -180 <= geolocation["longitude_wgs84_deg"] <= 180
                and isinstance(geolocation.get("horizontal_accuracy_m"), (int, float))
                and geolocation["horizontal_accuracy_m"] > 0
                and geolocation.get("reference_frame")
                and geolocation.get("coordinate_method")
                and "height_m" in geolocation
                and geolocation.get("height_reference")
            ):
                measurement_rows_reviewed = False
                break
            measurements = row.get("measurements")
            if not isinstance(measurements, list) or not measurements:
                measurement_rows_reviewed = False
                break
            linked_instruments = set(map(str, row.get("instrument_ids", [])))
            if not linked_instruments or not linked_instruments.issubset(valid_instruments):
                measurement_rows_reviewed = False
                break
            for item in measurements:
                if not isinstance(item, dict):
                    measurement_rows_reviewed = False
                    break
                instrument_id = str(item.get("instrument_id") or "")
                instrument = valid_instruments.get(instrument_id)
                unit = item.get("unit")
                if not (
                    item.get("status") == "measured"
                    and item.get("measurement_id")
                    and item.get("method_or_standard")
                    and item.get("measurement_type")
                    and item.get("domain")
                    and "value" in item
                    and "uncertainty" in item
                    and "repeat_group_id" in item
                    and "replicate_index" in item
                    and item.get("replicate_kind")
                    and _utc_timestamp(item.get("measured_at_utc"))
                    and isinstance(unit, str)
                    and unit
                    and instrument_id in linked_instruments
                    and instrument is not None
                    and unit in instrument.get("units_supported", [])
                ):
                    measurement_rows_reviewed = False
                    break
            if not measurement_rows_reviewed:
                break
    raw_files_verified = bool(raw_file_rows) and all(
        isinstance(row, dict)
        and row.get("raw_file_id")
        and row.get("relative_path_or_uri")
        and isinstance(row.get("sha256"), str)
        and re.fullmatch(r"[0-9a-fA-F]{64}", row["sha256"])
        and _utc_timestamp(row.get("captured_at_utc"))
        and row.get("created_by")
        and row.get("is_original_unmodified") is True
        for row in raw_file_rows
    ) if isinstance(raw_file_rows, list) else False
    field_gate_reasons: list[str] = []
    if observation_count == 0:
        field_gate_reasons.append("no project-specific physical field observations are recorded")
    if not ledger_and_bundle_match:
        field_gate_reasons.append("legacy observation ledger and structured measurement bundle do not contain the same non-empty observation IDs")
    if measurement_bundle.get("status") != "independently_reviewed":
        field_gate_reasons.append("structured measurement bundle is not marked independently_reviewed")
    if not measurement_rows_reviewed:
        field_gate_reasons.append("every measurement record must have measurements, registered instruments and an accepted_with_scope independent reviewer decision")
    if instrument_count == 0:
        field_gate_reasons.append("no registered field instruments are present")
    if not raw_files_verified:
        field_gate_reasons.append("raw-file provenance requires IDs, original-file status, UTC capture time and 64-character SHA-256")
    if not measurement_rows_reviewed:
        field_gate_reasons.append("field measurements must pass instrument, calibration, method, unit, timestamp and GNSS-location checks")
    field_validation_claim_allowed = not field_gate_reasons

    checks = {
        "owner_notice_has_all_required_fields": not unresolved_fields,
        "owner_notice_has_no_unresolved_template_markers": not placeholder_markers_present,
        "blind_review_packet_has_expected_case_count": blind_cases == 96 and blind_cases == blind_expected,
        "atfa_external_packet_has_expected_case_count": atfa_cases == 41,
        "review_decision_count_is_non_negative": atfa_reviews >= 0,
        "independent_label_records_pass_provenance_schema": label_rows_valid,
        "spatial_holdout_performance_gate_passes_for_both_targets": auc_allowed,
        "field_observation_ledger_and_measurement_bundle_match": ledger_and_bundle_match,
        "field_measurements_are_independently_reviewed_and_instrumented": measurement_rows_reviewed,
        "raw_file_provenance_is_complete_for_field_validation": raw_files_verified,
    }

    notice_complete = checks["owner_notice_has_all_required_fields"] and checks["owner_notice_has_no_unresolved_template_markers"]
    packet_instruments_ready = checks["blind_review_packet_has_expected_case_count"] and checks["atfa_external_packet_has_expected_case_count"]
    invitation_allowed = notice_complete and packet_instruments_ready

    blockers: list[str] = []
    if unresolved_fields:
        blockers.append("Complete the owner-controlled notice fields before inviting reviewers: " + ", ".join(unresolved_fields))
    if placeholder_markers_present:
        blockers.append("Remove all unresolved template placeholders from the reviewer notice.")
    if not packet_instruments_ready:
        blockers.append("Regenerate or repair the blind and ATFA review packets before external invitations.")
    if atfa_reviews == 0:
        blockers.append("No external ATFA reviews have been received; no reviewer decisions may be claimed.")
    if not label_rows_valid:
        blockers.append("Independent analog-label records fail provenance/schema validation; performance metrics remain withheld.")
    if not auc_allowed:
        blockers.append("ROC-AUC/accuracy remains withheld until both Moon and Mars pass the predeclared spatial holdout: at least five held-out groups and at least two groups supporting each class.")
    if not field_validation_claim_allowed:
        blockers.append("Project field-validation claims remain blocked: " + "; ".join(field_gate_reasons))

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": (
            "ready_for_controlled_external_invitations"
            if invitation_allowed
            else "blocked_pending_owner_notice_completion"
        ),
        "readiness": {
            "owner_notice_complete": notice_complete,
            "review_packet_instruments_ready": packet_instruments_ready,
            "external_invitations_allowed": invitation_allowed,
            "external_atfa_reviews_received": atfa_reviews,
            "independent_binary_labels_received": label_count,
            "project_field_observations_received": observation_count,
            "roc_auc_or_accuracy_claim_allowed": auc_allowed,
            "project_field_validation_claim_allowed": field_validation_claim_allowed,
            "field_observations_in_structured_bundle": bundle_observation_count,
            "registered_field_instruments": instrument_count,
            "raw_field_file_records": raw_file_count,
        },
        "owner_notice": {
            "required_fields": notice_values,
            "unresolved_fields": unresolved_fields,
            "unresolved_template_markers": placeholder_markers_present,
            "notice_path": "docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md",
        },
        "review_instruments": {
            "blind_terrain_packet": {
                "path": "data/validation/independent_analog_review_packet.json",
                "status": blind_packet.get("status"),
                "cases": blind_cases,
                "expected_cases": 96,
            },
            "atfa_packet": {
                "path": "data/validation/atfa_external_review_packet.json",
                "status": atfa_packet.get("status"),
                "cases": atfa_cases,
                "reviewer_decisions_received": atfa_reviews,
                "expected_cases": 41,
            },
        },
        "label_evaluation_gate": {
            "status": "spatial_holdout_ready_for_both_targets" if auc_allowed else "awaiting_spatially_blocked_labels",
            "validation_method": "Same deterministic 20% SHA-256 spatial_group holdout as scripts/validate_analog_labels.py; target-specific gate applied separately to Moon and Mars.",
            "invalid_record_reason": label_validation_error,
            "targets": label_target_gates,
            "roc_auc_or_accuracy_claim_allowed": auc_allowed,
        },
        "field_validation_gate": {
            "status": "independently_reviewed_measurements_ready" if field_validation_claim_allowed else "blocked_pending_independently_reviewed_measurements",
            "legacy_ledger_observation_count": observation_count,
            "structured_bundle_observation_count": bundle_observation_count,
            "registered_instrument_count": instrument_count,
            "raw_file_record_count": raw_file_count,
            "raw_file_provenance_verified": raw_files_verified,
            "reasons": field_gate_reasons,
            "claim_scope_note": "At most, this gate permits scoped statements about the independently reviewed measurements and locations recorded. It does not validate an Earth–Moon/Mars analogy, a candidate ranking, rover safety or a mission requirement.",
            "project_field_validation_claim_allowed": field_validation_claim_allowed,
        },
        "scientific_validation_state": {
            "independent_binary_labels": label_count,
            "physical_field_observations": observation_count,
            "interpretation": "A sampling packet is not an external review. External review is not field validation. Neither is a substitute for the other.",
        },
        "checks": checks,
        "blockers": blockers,
        "prohibited_shortcuts": [
            "Do not invent the data custodian, private contact route, retention period, access roles or compensation arrangement.",
            "Do not send the private blind case key or exact candidate mapping to reviewers or commit it to the public repository.",
            "Do not infer reviewer acknowledgement from email or informal conversation.",
            "Do not create positive/negative labels from ANALOG-X scores, maps, model outputs or unreviewed opinions.",
            "Do not merge institutional SUPARCO/APSCO field activities into the ANALOG-X project field ledger.",
            "Do not claim a validated AUC, accuracy, consensus, mission certification or planetary analog success rate from these readiness instruments.",
        ],
        "next_actions": [
            "The project owner completes and verifies the five owner-controlled notice fields.",
            "The owner reviews privacy, ethics and any institutional requirements, then supplies the finished notice through a suitable private channel.",
            "Only after the notice is complete may reviewers be invited using the appropriate packet and a private return channel.",
            "Import raw reviewer returns only through the owner-controlled private archive, retaining disagreements and insufficient-evidence responses.",
            "Create an adjudicated binary label only after a separately documented review/adjudication process.",
            "Keep physical site measurements in the separate field protocol and import only after provenance, instrument, units, calibration and uncertainty checks.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the committed gate report is stale.")
    args = parser.parse_args()

    report = build_report(
        NOTICE.read_text(encoding="utf-8"),
        _read_json(BLIND_PACKET),
        _read_json(ATFA_PACKET),
        _read_json(LABELS),
        _read_json(OBSERVATIONS),
        _read_json(MEASUREMENT_BUNDLE),
    )
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != payload:
            raise SystemExit("Independent-review readiness report is stale; run python scripts/audit_independent_review_release_gate.py")
        print(json.dumps({"status": report["status"], "readiness": report["readiness"]}, indent=2))
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload, encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT.relative_to(ROOT)), "status": report["status"], "readiness": report["readiness"], "blockers": report["blockers"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
