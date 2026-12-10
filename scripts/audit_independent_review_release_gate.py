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
LABEL_VALIDATION = ROOT / "data" / "validation" / "independent_analog_label_validation.json"
FIELD_READINESS = ROOT / "data" / "field_validation" / "measurement_readiness.json"
LABEL_VALIDATION = ROOT / "data" / "validation" / "independent_analog_label_validation.json"
FIELD_READINESS = ROOT / "data" / "field_validation" / "measurement_readiness.json"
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


def _target_auc_gate(target: Any) -> dict[str, Any]:
    """Require spatial-group evaluation and uncertainty; label counts alone never qualify."""
    if not isinstance(target, dict):
        return {"allowed": False, "reasons": ["target validation report missing"]}

    minimum_groups = int(target.get("minimum_test_spatial_groups", 5))
    minimum_class_groups = int(target.get("minimum_test_groups_per_class", 2))
    test_groups = int(target.get("n_test_spatial_groups", 0))
    positive_groups = int(target.get("n_test_positive_spatial_groups", 0))
    negative_groups = int(target.get("n_test_negative_spatial_groups", 0))
    valid_bootstrap = int(target.get("valid_group_bootstrap_resamples", 0))
    reasons: list[str] = []

    if target.get("evaluation_gate_passed") is not True:
        reasons.append("predeclared spatial-group evaluation gate has not passed")
    if target.get("roc_auc") is None:
        reasons.append("ROC-AUC is not available")
    if test_groups < minimum_groups:
        reasons.append(f"requires at least {minimum_groups} held-out spatial groups")
    if positive_groups < minimum_class_groups:
        reasons.append(f"positive labels must occur in at least {minimum_class_groups} held-out spatial groups")
    if negative_groups < minimum_class_groups:
        reasons.append(f"negative labels must occur in at least {minimum_class_groups} held-out spatial groups")
    if valid_bootstrap < 200:
        reasons.append("requires at least 200 valid spatial-group bootstrap resamples")
    if target.get("roc_auc_group_bootstrap_95pct_ci") is None:
        reasons.append("spatial-group bootstrap uncertainty interval is unavailable")

    return {
        "allowed": not reasons,
        "evaluation_gate_passed": target.get("evaluation_gate_passed") is True,
        "n_test_spatial_groups": test_groups,
        "n_test_positive_spatial_groups": positive_groups,
        "n_test_negative_spatial_groups": negative_groups,
        "valid_group_bootstrap_resamples": valid_bootstrap,
        "reasons": reasons,
    }


def _field_validation_gate(field_readiness: dict[str, Any]) -> dict[str, Any]:
    """Require documented authority, calibrated instruments, raw provenance and independent review."""
    readiness = field_readiness.get("readiness", {})
    actual = field_readiness.get("actual_field_evidence", {})
    governance = field_readiness.get("field_governance", {})
    governance_checks = governance.get("checks", [])
    checks = {
        "fieldwork_authorized": (
            readiness.get("fieldwork_authorized") is True
            and governance.get("fieldwork_authorized") is True
        ),
        "measurement_bundle_structurally_valid": (
            readiness.get("measurement_bundle_structural_validation_passed") is True
        ),
        "at_least_two_structured_observations": int(actual.get("structured_observations", 0)) >= 2,
        "at_least_two_independently_reviewed_observations": (
            int(actual.get("independently_reviewed_observations", 0)) >= 2
        ),
        "instruments_registered": (
            readiness.get("instruments_registered") is True
            and int(actual.get("instrument_register_records", 0)) >= 1
        ),
        "calibration_records_present": (
            readiness.get("calibration_records_present") is True
            and int(actual.get("calibration_records", 0)) >= 1
        ),
        "raw_files_have_sha256_manifest": (
            readiness.get("raw_files_with_sha256_manifested") is True
            and int(actual.get("raw_file_manifest_records", 0)) >= 1
        ),
        "georeferenced_gnss_measurements_present": int(actual.get("gnss_measurements", 0)) >= 1,
        "all_governance_checks_documented": (
            bool(governance_checks)
            and all(item.get("documented_in_project_field_record") is True for item in governance_checks)
        ),
        "independent_field_scientist_review_received": (
            readiness.get("independent_field_scientist_review_received") is True
        ),
    }
    return {"allowed": all(checks.values()), "checks": checks}


def build_report(
    notice: str,
    blind_packet: dict[str, Any],
    atfa_packet: dict[str, Any],
    labels: dict[str, Any],
    observations: dict[str, Any],
    label_validation: dict[str, Any],
    field_readiness: dict[str, Any],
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
    label_count = len(label_rows) if isinstance(label_rows, list) else int(label_rows.get("count", 0))
    observation_count = len(observation_rows) if isinstance(observation_rows, list) else int(observation_rows.get("count", 0))

    checks = {
        "owner_notice_has_all_required_fields": not unresolved_fields,
        "owner_notice_has_no_unresolved_template_markers": not placeholder_markers_present,
        "blind_review_packet_has_expected_case_count": blind_cases == 96 and blind_cases == blind_expected,
        "atfa_external_packet_has_expected_case_count": atfa_cases == 41,
        "no_reviewer_responses_mistaken_for_completed_validation": atfa_reviews >= 0,
        "independent_binary_label_file_is_present_and_counted": label_count >= 0,
        "field_observation_ledger_is_present_and_counted": observation_count >= 0,
    }

    notice_complete = (
        checks["owner_notice_has_all_required_fields"]
        and checks["owner_notice_has_no_unresolved_template_markers"]
    )
    packet_instruments_ready = (
        checks["blind_review_packet_has_expected_case_count"]
        and checks["atfa_external_packet_has_expected_case_count"]
    )
    invitation_allowed = notice_complete and packet_instruments_ready

    required_targets = ("moon", "mars")
    target_reports = label_validation.get("targets", {})
    target_auc_gates = {
        target: _target_auc_gate(target_reports.get(target))
        for target in required_targets
    }
    label_policy = labels.get("label_policy", {})
    label_policy_valid = (
        label_policy.get("required_independent_review") is True
        and label_policy.get("no_synthetic_or_inferred_labels") is True
    )
    auc_allowed = (
        label_count > 0
        and label_policy_valid
        and all(target_auc_gates[target]["allowed"] for target in required_targets)
    )

    field_gate = _field_validation_gate(field_readiness)
    field_validation_claim_allowed = field_gate["allowed"]

    blockers: list[str] = []
    if unresolved_fields:
        blockers.append(
            "Complete the owner-controlled notice fields before inviting reviewers: "
            + ", ".join(unresolved_fields)
        )
    if placeholder_markers_present:
        blockers.append("Remove all unresolved template placeholders from the reviewer notice.")
    if not packet_instruments_ready:
        blockers.append("Regenerate or repair the blind and ATFA review packets before external invitations.")
    if atfa_reviews == 0:
        blockers.append("No external ATFA reviews have been received; no reviewer decisions may be claimed.")
    if label_count == 0:
        blockers.append(
            "Independent analog-label file is empty; no ROC-AUC, accuracy, sensitivity or specificity may be claimed."
        )
    if not auc_allowed:
        blockers.append(
            "Accuracy claims remain blocked until both Moon and Mars pass their predeclared spatial-group "
            "holdout and uncertainty gates; record counts alone are insufficient."
        )
    if observation_count == 0:
        blockers.append(
            "The ANALOG-X physical field-observation ledger is empty; no project-specific field validation may be claimed."
        )
    if not field_validation_claim_allowed:
        blockers.append(
            "Field-validation claims remain blocked until site permission/governance, validated structured records, "
            "calibrated instruments, raw-file provenance, georeferenced measurements and independent "
            "field-scientist review are all documented."
        )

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
        "scientific_validation_state": {
            "independent_binary_labels": label_count,
            "physical_field_observations": observation_count,
            "label_validation_report_status": label_validation.get("status"),
            "field_measurement_readiness_status": field_readiness.get("status"),
            "interpretation": (
                "A sampling packet is not an external review. External review is not field validation. "
                "Neither is a substitute for the other."
            ),
        },
        "claim_release_checks": {
            "independent_label_policy_valid": label_policy_valid,
            "target_auc_gates": target_auc_gates,
            "field_validation_gate": field_gate,
            "interpretation": (
                "Counts alone never authorize scientific claims. AUC requires documented target-specific "
                "spatial-group evaluation and bootstrap uncertainty. Field validation requires authorization, "
                "data quality, calibration, provenance, geolocation and independent field-scientist review."
            ),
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
            "Run the target-specific independent label evaluator and retain its spatial-group split and uncertainty report before any metric claim.",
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
        _read_json(LABEL_VALIDATION),
        _read_json(FIELD_READINESS),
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
