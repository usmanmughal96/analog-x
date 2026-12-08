#!/usr/bin/env python3
"""Validate and privately archive multiple independent ATFA reviewer returns."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import stat
import tempfile
from pathlib import Path
from typing import Any

try:
    from independent_review_packet_utils import ensure_private_directory, require_owner_only_file
    from validate_atfa_review_return import validate_return, packet_version
except ModuleNotFoundError:
    from scripts.independent_review_packet_utils import ensure_private_directory, require_owner_only_file
    from scripts.validate_atfa_review_return import validate_return, packet_version

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKET = ROOT / "data/validation/atfa_external_review_packet.json"
DEFAULT_ARCHIVE = Path.home() / ".analogx-private" / "atfa-review-responses.json"
ARCHIVE_SCHEMA_VERSION = "1.0.0"
DECISIONS = {"accept_with_scope", "revise_rule", "reject_transfer_claim", "insufficient_evidence"}


def require_private_path_outside_repo(path: Path, description: str) -> Path:
    resolved = path.expanduser().resolve()
    try:
        resolved.relative_to(ROOT.resolve())
    except ValueError:
        return resolved
    raise ValueError(f"{description} must be kept outside the repository working tree")


def reviewer_identity_sha256(name: str, affiliation: str) -> str:
    normalized = "|".join(" ".join(value.casefold().split()) for value in (name, affiliation))
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def empty_archive() -> dict[str, Any]:
    return {
        "schema_version": ARCHIVE_SCHEMA_VERSION,
        "project": "ANALOG-X",
        "review_type": "atfa_site_experiment_domain_review",
        "purpose": "Private reviewer-level ATFA response archive. Do not commit or share publicly.",
        "records": [],
    }


def convert_response_packet(
    packet: dict[str, Any],
    submission: dict[str, Any],
    archive: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Append one reviewer's case decisions without overwriting other reviewers."""
    report = validate_return(packet, submission)
    if report["status"] != "valid_return":
        raise ValueError("Invalid ATFA reviewer response: " + "; ".join(report["errors"]))

    result = dict(archive or empty_archive())
    if result.get("schema_version") != ARCHIVE_SCHEMA_VERSION or result.get("review_type") != "atfa_site_experiment_domain_review":
        raise ValueError("Unsupported private ATFA response archive schema or review type")
    raw_records = result.get("records")
    if not isinstance(raw_records, list) or any(not isinstance(row, dict) for row in raw_records):
        raise ValueError("Private ATFA archive must contain a records array of objects")
    records = [dict(row) for row in raw_records]

    existing_pairs: set[tuple[str, str, str]] = set()
    existing_ids: set[str] = set()
    for row in records:
        case_id = row.get("case_id")
        version = row.get("packet_version")
        identity = row.get("reviewer_identity_sha256")
        record_id = row.get("record_id")
        if not isinstance(case_id, str) or not isinstance(version, str) or not version.startswith("sha256:"):
            raise ValueError("Existing ATFA archive row is missing case_id or packet_version")
        if not isinstance(identity, str) or len(identity) != 64 or not isinstance(record_id, str) or not record_id:
            raise ValueError("Existing ATFA archive row is missing reviewer identity or record ID")
        pair = (case_id, version, identity)
        if pair in existing_pairs or record_id in existing_ids:
            raise ValueError("Existing ATFA archive contains duplicate reviewer/case/version records")
        existing_pairs.add(pair)
        existing_ids.add(record_id)

    reviewer = submission["reviewer"]
    name = reviewer["name"].strip()
    affiliation = reviewer["affiliation"].strip()
    identity = reviewer_identity_sha256(name, affiliation)
    version = submission["packet_version"]
    review_date = reviewer["review_date_utc"].strip()
    details = reviewer["conflict_details"].strip()

    counts = {decision: 0 for decision in sorted(DECISIONS)}
    new_records = []
    for case in submission["case_reviews"]:
        case_id = case["case_id"]
        pair = (case_id, version, identity)
        if pair in existing_pairs:
            raise ValueError(f"{case_id}: this reviewer already has a response for this packet version; do not overwrite an archived decision")
        judgement = case["judgement"]
        if judgement not in DECISIONS:
            raise ValueError(f"{case_id}: unsupported judgement")
        record_id = hashlib.sha256(f"{version}|{case_id}|{identity}|{review_date}".encode("utf-8")).hexdigest()
        if record_id in existing_ids:
            raise ValueError("ATFA archive record ID collision")
        record = {
            "record_id": record_id,
            "packet_version": version,
            "case_id": case_id,
            "reviewer_identity_sha256": identity,
            "reviewer_name": name,
            "reviewer_affiliation": affiliation,
            "domain_qualification": reviewer["domain_qualification"].strip(),
            "has_conflict_of_interest": reviewer["has_conflict_of_interest"],
            "conflict_details": details,
            "data_handling_acknowledgement": True,
            "independent_reviewer_attestation": True,
            "review_date_utc": review_date,
            "judgement": judgement,
            "recommended_class": case["recommended_class"],
            "confidence_1_to_5": case["confidence_1_to_5"],
            "rationale": case["rationale"].strip(),
            "independent_sources": case["independent_sources"],
            "missing_evidence": case["missing_evidence"],
            "recommended_rule_changes": case["recommended_rule_changes"],
        }
        new_records.append(record)
        existing_pairs.add(pair)
        existing_ids.add(record_id)
        counts[judgement] += 1

    result["records"] = records + new_records
    return result, counts


def write_private_archive(path: Path, archive: dict[str, Any]) -> None:
    """Atomically write reviewer information to a private owner-only file."""
    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    ensure_private_directory(path.parent)
    if path.exists():
        require_owner_only_file(path, "Private ATFA response archive")
    payload = json.dumps(archive, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=path.parent)
    temporary_path = Path(temporary_name)
    try:
        if os.name == "posix":
            os.fchmod(descriptor, stat.S_IRUSR | stat.S_IWUSR)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            descriptor = -1
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
        if os.name == "posix":
            os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
            directory_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        if temporary_path.exists():
            temporary_path.unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=DEFAULT_PACKET, help="Exact public packet revision returned by the reviewer")
    parser.add_argument("--response", type=Path, required=True, help="Private reviewer response JSON; keep outside the repository")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE, help="Private local response archive")
    parser.add_argument("--dry-run", action="store_true", help="Validate and report without changing the archive")
    args = parser.parse_args()
    try:
        response_path = require_private_path_outside_repo(args.response, "Reviewer response packet")
        archive_path = require_private_path_outside_repo(args.archive, "Private ATFA response archive")
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if not args.packet.is_file():
        raise SystemExit("Issued ATFA packet not found")
    if not response_path.is_file():
        raise SystemExit("Private ATFA reviewer response not found")
    try:
        response_path = require_owner_only_file(response_path, "ATFA reviewer response")
        if archive_path.exists():
            archive_path = require_owner_only_file(archive_path, "Private ATFA response archive")
    except PermissionError as exc:
        raise SystemExit(str(exc)) from exc
    try:
        packet = json.loads(args.packet.read_text(encoding="utf-8"))
        submission = json.loads(response_path.read_text(encoding="utf-8"))
        archive = json.loads(archive_path.read_text(encoding="utf-8")) if archive_path.exists() else empty_archive()
        updated, counts = convert_response_packet(packet, submission, archive)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    print(json.dumps({
        "dry_run": args.dry_run,
        "packet_version_verified": submission.get("packet_version") == packet_version(packet),
        "added_case_decisions": counts,
        "total_archived_case_decisions": len(updated["records"]),
        "label_promotion": "none",
        "roc_auc": None,
    }, indent=2))
    if not args.dry_run:
        write_private_archive(archive_path, updated)


if __name__ == "__main__":
    main()
