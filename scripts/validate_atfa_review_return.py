#!/usr/bin/env python3
"""Validate a private ATFA external reviewer return against the current blind packet."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / "data/validation/atfa_external_review_packet.json"
ALLOWED_DECISIONS = {
    "accept_with_scope", "revise_rule", "reject_transfer_claim", "insufficient_evidence"
}
ALLOWED_CLASSES = {"high", "moderate", "limited", "not_transferable", None}
SCHEMA_VERSION = "1.1.0"


def packet_fingerprint(packet: dict[str, Any]) -> str:
    canonical = json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def packet_version(packet: dict[str, Any]) -> str:
    return "sha256:" + packet_fingerprint(packet)



def validate_return(packet: dict[str, Any], submission: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(packet, dict):
        packet = {}
        errors.append("issued packet must be a JSON object")
    if not isinstance(submission, dict):
        submission = {}
        errors.append("submission must be a JSON object")
    reviewer_value = submission.get("reviewer")
    if not isinstance(reviewer_value, dict):
        reviewer_value = {}
        errors.append("reviewer must be a JSON object")
    reviewer = reviewer_value
    if submission.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    expected_version = packet_version(packet)
    if submission.get("packet_version") != expected_version:
        errors.append("packet_version does not match the exact issued packet SHA-256; use --print-packet-version with the packet supplied to the reviewer")
    for field, minimum in (("name", 2), ("affiliation", 2), ("domain_qualification", 10), ("review_date_utc", 2)):
        if not isinstance(reviewer.get(field), str) or len(reviewer[field].strip()) < minimum:
            errors.append(f"reviewer.{field} must contain at least {minimum} characters")
    if not isinstance(reviewer.get("has_conflict_of_interest"), bool):
        errors.append("reviewer.has_conflict_of_interest must be boolean")
    if not isinstance(reviewer.get("conflict_details"), str):
        errors.append("reviewer.conflict_details must be a string")
    if reviewer.get("has_conflict_of_interest") is True and not str(reviewer.get("conflict_details", "")).strip():
        errors.append("reviewer.conflict_details is required when a conflict is declared")
    if reviewer.get("independent_reviewer_attestation") is not True:
        errors.append("reviewer must attest to independent review")
    if reviewer.get("data_handling_acknowledgement") is not True:
        errors.append("reviewer must acknowledge the reviewer data-handling notice")
    try:
        timestamp = datetime.fromisoformat(str(reviewer.get("review_date_utc", "")).replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            errors.append("reviewer.review_date_utc must include a timezone")
        elif timestamp.utcoffset() is None or timestamp.utcoffset().total_seconds() != 0:
            errors.append("reviewer.review_date_utc must be normalized to UTC (Z or +00:00)")
    except ValueError:
        errors.append("reviewer.review_date_utc must be valid ISO-8601 date-time")

    packet_cases = packet.get("cases", [])
    if not isinstance(packet_cases, list) or any(not isinstance(item, dict) for item in packet_cases):
        packet_cases = []
        errors.append("issued packet cases must be an array of objects")
    packet_ids = {case.get("case_id") for case in packet_cases}
    seen: set[str] = set()
    decisions: dict[str, int] = {}
    reviewed_ids: list[str] = []
    cases_value = submission.get("case_reviews")
    if not isinstance(cases_value, list):
        cases_value = []
        errors.append("case_reviews must be an array")
    for index, case in enumerate(cases_value):
        prefix = f"case_reviews[{index}]"
        if not isinstance(case, dict):
            errors.append(f"{prefix} must be a JSON object")
            continue
        case_id = case.get("case_id")
        if case_id not in packet_ids:
            errors.append(f"{prefix}.case_id is not present in the issued blind packet")
            continue
        if case_id in seen:
            errors.append(f"{prefix}.case_id is duplicated: {case_id}")
            continue
        seen.add(case_id)
        reviewed_ids.append(case_id)

        judgement = case.get("judgement")
        if judgement not in ALLOWED_DECISIONS:
            errors.append(f"{prefix}.judgement is not an allowed decision")
        else:
            decisions[judgement] = decisions.get(judgement, 0) + 1

        if case.get("recommended_class") not in ALLOWED_CLASSES:
            errors.append(f"{prefix}.recommended_class is invalid")
        if judgement == "insufficient_evidence" and case.get("recommended_class") not in (None, "limited", "not_transferable"):
            errors.append(f"{prefix} must not recommend high/moderate for insufficient_evidence")
        confidence = case.get("confidence_1_to_5")
        if not isinstance(confidence, int) or isinstance(confidence, bool) or not 1 <= confidence <= 5:
            errors.append(f"{prefix}.confidence_1_to_5 must be an integer 1..5")
        rationale = case.get("rationale")
        if not isinstance(rationale, str) or len(rationale.strip()) < 30:
            errors.append(f"{prefix}.rationale must contain at least 30 characters")

        sources = case.get("independent_sources")
        unique_references: set[str] = set()
        if not isinstance(sources, list) or len(sources) < 1:
            errors.append(f"{prefix}.independent_sources must contain at least one reference")
        else:
            for source_index, source in enumerate(sources):
                if not isinstance(source, dict):
                    errors.append(f"{prefix}.independent_sources[{source_index}] must be an object")
                    continue
                reference = source.get("reference")
                supports = source.get("supports")
                if not isinstance(reference, str) or len(reference.strip()) < 5:
                    errors.append(f"{prefix}.independent_sources[{source_index}].reference is required")
                else:
                    unique_references.add(reference.strip())
                if not isinstance(supports, str) or len(supports.strip()) < 10:
                    errors.append(f"{prefix}.independent_sources[{source_index}].supports must explain relevance")
        if case.get("recommended_class") == "high":
            if judgement != "accept_with_scope":
                errors.append(f"{prefix} may recommend high only with accept_with_scope")
            if len(unique_references) < 2:
                errors.append(f"{prefix} high class requires at least two distinct independent source references")

        if case.get("reviewer_attestation") is not True:
            errors.append(f"{prefix}.reviewer_attestation must be true")

    if not reviewed_ids:
        errors.append("at least one reviewed case is required")

    return {
        "status": "valid_return" if not errors else "invalid_return",
        "packet_case_count": len(packet_ids),
        "reviewed_case_count": len(reviewed_ids),
        "unreviewed_case_count": len(packet_ids - set(reviewed_ids)),
        "decision_counts": decisions,
        "reviewer_identity_present": bool(reviewer.get("name") and reviewer.get("affiliation")),
        "conflict_declared": reviewer.get("has_conflict_of_interest"),
        "packet_version_verified": submission.get("packet_version") == expected_version,
        "errors": errors,
        "interpretation": (
            "A structurally valid response still requires source verification and maintainer review. "
            "One review is not consensus, an accuracy estimate or operational approval."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("response_json", nargs="?", type=Path)
    parser.add_argument("--packet", type=Path, default=PACKET, help="Exact issued public packet version")
    parser.add_argument("--print-packet-version", action="store_true", help="Print the token reviewers must copy")
    args = parser.parse_args()
    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    if args.print_packet_version:
        print(packet_version(packet))
        return
    if args.response_json is None:
        parser.error("response_json is required unless --print-packet-version is used")
    response = json.loads(args.response_json.read_text(encoding="utf-8"))
    report = validate_return(packet, response)
    print(json.dumps(report, indent=2))
    if report["status"] != "valid_return":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
