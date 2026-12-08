#!/usr/bin/env python3
"""Safely archive multiple independent reviews per opaque case code.

The archive contains reviewer identities and therefore belongs outside the
repository. This script never writes model labels and never computes AUC.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from independent_review_packet_utils import ensure_private_directory, require_owner_only_file, reviewer_visible_case_fingerprint

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARCHIVE = Path.home() / ".analogx-private" / "independent-review-responses.json"
CRITERION_VERSION = "terrain_morphology_transfer_v1"
DECISIONS = {"positive", "negative", "inconclusive", "insufficient_evidence"}
REVIEW_FIELDS = {"label", "criterion_version", "evidence_refs", "reviewer_name", "reviewer_affiliation", "reviewer_qualification", "conflict_of_interest", "data_handling_acknowledgement", "review_date_utc", "confidence_1_to_5", "independent_of_analogx_score", "rationale", "limitations"}


def require_private_input_outside_repo(path: Path, description: str) -> Path:
    """Resolve a private input path and reject anything inside the Git working tree."""
    resolved = path.expanduser().resolve()
    try:
        resolved.relative_to(ROOT.resolve())
    except ValueError:
        return resolved
    raise ValueError(f"{description} must be kept outside the repository working tree")


def valid_utc_datetime(value: Any) -> bool:
    """Accept ISO-8601 timestamps with an explicit zero UTC offset only."""
    if not isinstance(value, str) or not value.strip():
        return False
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() == timezone.utc.utcoffset(parsed)


def _required_text(review: dict[str, Any], field: str, case_id: str) -> str:
    value = review.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{case_id}: {field} is required")
    return value.strip()


def _reviewer_key(name: str, affiliation: str) -> str:
    normalized = "|".join(" ".join(value.casefold().split()) for value in (name, affiliation))
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _is_unanswered(review: dict[str, Any]) -> bool:
    fields = (
        "label", "reviewer_name", "reviewer_affiliation", "reviewer_qualification",
        "conflict_of_interest", "data_handling_acknowledgement", "review_date_utc", "confidence_1_to_5", "independent_of_analogx_score",
        "rationale",
    )
    return (
        all(review.get(field) in (None, "") for field in fields)
        and review.get("evidence_refs", []) == []
        and review.get("limitations", []) == []
    )


def empty_archive() -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "review_version": CRITERION_VERSION,
        "purpose": "Private reviewer-level response archive. Do not commit or share publicly.",
        "records": [],
    }


def convert_response_packet(
    packet: dict[str, Any],
    key: dict[str, Any],
    archive: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Append completed decisions while retaining multiple reviewers per case."""
    if packet.get("schema_version") != "1.0.0":
        raise ValueError("Unsupported reviewer packet schema_version")
    if packet.get("review_version") != key.get("review_version"):
        raise ValueError("Review packet and private key versions do not match")
    if packet.get("review_version") != CRITERION_VERSION:
        raise ValueError("Reviewer packet criterion version is not supported")
    cases = packet.get("cases")
    private_cases = key.get("cases")
    if not isinstance(cases, list) or not isinstance(private_cases, dict):
        raise ValueError("Reviewer packet cases and private key cases must be objects/arrays")

    result = dict(archive or empty_archive())
    if result.get("schema_version") != "1.0.0" or result.get("review_version") != CRITERION_VERSION:
        raise ValueError("Unsupported private response archive schema or criterion version")
    archive_records = result.get("records")
    if not isinstance(archive_records, list) or any(not isinstance(row, dict) for row in archive_records):
        raise ValueError("Private response archive must contain a records array of objects")
    # Work on a copy: a malformed later case must not partially mutate the caller's archive.
    records = [dict(row) for row in archive_records]

    existing_pairs: set[tuple[str, str, str]] = set()
    for row in records:
        code = row.get("review_case_id")
        packet_sha = row.get("source_packet_sha256")
        identity = row.get("reviewer_identity_sha256")
        if (
            not isinstance(code, str)
            or not isinstance(packet_sha, str)
            or len(packet_sha) != 64
            or not isinstance(identity, str)
        ):
            raise ValueError("Existing private archive record is missing case, packet-version or reviewer identity")
        pair = (code, packet_sha, identity)
        if pair in existing_pairs:
            raise ValueError("Existing private archive contains duplicate reviewer/case/version records")
        existing_pairs.add(pair)

    packet_case_ids: set[str] = set()
    if any(not isinstance(case, dict) for case in cases):
        raise ValueError("Each reviewer packet case must be an object")
    packet_reviewer_identity: str | None = None
    added = {
        "positive": 0,
        "negative": 0,
        "inconclusive": 0,
        "insufficient_evidence": 0,
        "unanswered": 0,
    }

    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("Each reviewer packet case must be an object")
        case_id = case.get("review_case_id")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("Each packet case requires a non-empty review_case_id")
        case_id = case_id.strip()
        if case_id in packet_case_ids:
            raise ValueError(f"Duplicate review_case_id in packet: {case_id}")
        packet_case_ids.add(case_id)
        packet_sha = reviewer_visible_case_fingerprint(packet, case)
        private = private_cases.get(case_id)
        if not isinstance(private, dict):
            raise ValueError(f"Unknown review_case_id in private key: {case_id}")
        target = case.get("target")
        if target not in {"moon", "mars"} or private.get("target") != target:
            raise ValueError(f"{case_id}: target does not match private key")
        # Validate the private mapping, but never copy IDs, scores or groups here.
        if private.get("source_packet_sha256") != packet_sha:
            raise ValueError(f"{case_id}: reviewer-visible case definition does not match the owner-private case key")
        if not isinstance(private.get("candidate_id"), str) or not private["candidate_id"]:
            raise ValueError(f"{case_id}: private key candidate_id is missing")
        if not isinstance(private.get("spatial_group"), str) or not private["spatial_group"]:
            raise ValueError(f"{case_id}: private key spatial_group is missing")
        score = private.get("core_terrain_index")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(float(score)) or not 0 <= float(score) <= 100:
            raise ValueError(f"{case_id}: private key core_terrain_index must be finite numeric data in [0, 100]")

        review = case.get("independent_review") or {}
        if not isinstance(review, dict):
            raise ValueError(f"{case_id}: independent_review must be an object")
        unsupported_fields = set(review) - REVIEW_FIELDS
        if unsupported_fields:
            raise ValueError(f"{case_id}: unsupported independent_review field(s): {sorted(unsupported_fields)}")
        if review.get("label") in (None, ""):
            if _is_unanswered(review):
                added["unanswered"] += 1
                continue
            raise ValueError(f"{case_id}: incomplete response has fields but no decision")
        decision = review.get("label")
        if not isinstance(decision, str) or decision not in DECISIONS:
            raise ValueError(f"{case_id}: unsupported review decision {decision!r}")

        criterion = _required_text(review, "criterion_version", case_id)
        if criterion != CRITERION_VERSION:
            raise ValueError(f"{case_id}: criterion_version must be {CRITERION_VERSION}")
        reviewer_name = _required_text(review, "reviewer_name", case_id)
        reviewer_affiliation = _required_text(review, "reviewer_affiliation", case_id)
        reviewer_qualification = _required_text(review, "reviewer_qualification", case_id)
        conflict_of_interest = _required_text(review, "conflict_of_interest", case_id)
        if review.get("data_handling_acknowledgement") is not True:
            raise ValueError(f"{case_id}: reviewer must acknowledge the completed data-handling notice")
        rationale = _required_text(review, "rationale", case_id)
        if review.get("independent_of_analogx_score") is not True:
            raise ValueError(f"{case_id}: reviewer must attest independence from ANALOG-X scores")

        confidence = review.get("confidence_1_to_5")
        if isinstance(confidence, bool) or not isinstance(confidence, int) or not 1 <= confidence <= 5:
            raise ValueError(f"{case_id}: confidence_1_to_5 must be an integer from 1 to 5")
        review_date = review.get("review_date_utc")
        if not valid_utc_datetime(review_date):
            raise ValueError(f"{case_id}: review_date_utc must be an explicit ISO-8601 UTC date-time")

        evidence_refs = review.get("evidence_refs", [])
        if not isinstance(evidence_refs, list) or any(not isinstance(item, str) or not item.strip() for item in evidence_refs):
            raise ValueError(f"{case_id}: evidence_refs must be a list of non-empty strings")
        evidence_refs = [item.strip() for item in evidence_refs]
        if decision in {"positive", "negative"} and not evidence_refs:
            raise ValueError(f"{case_id}: positive/negative decisions require independent evidence references")

        limitations = review.get("limitations", [])
        if not isinstance(limitations, list) or any(not isinstance(item, str) or not item.strip() for item in limitations):
            raise ValueError(f"{case_id}: limitations must be a list of non-empty strings")
        limitations = [item.strip() for item in limitations]
        if decision == "insufficient_evidence" and not limitations:
            raise ValueError(f"{case_id}: insufficient_evidence requires a reason in limitations")

        identity = _reviewer_key(reviewer_name, reviewer_affiliation)
        if packet_reviewer_identity is None:
            packet_reviewer_identity = identity
        elif identity != packet_reviewer_identity:
            raise ValueError("A response packet must contain decisions from one reviewer identity only")
        pair = (case_id, packet_sha, identity)
        if pair in existing_pairs:
            raise ValueError(f"{case_id}: this reviewer already has a response for this packet version; do not overwrite an archived decision")

        record_id = hashlib.sha256(
            f"{packet_sha}|{case_id}|{identity}|{review_date.strip()}".encode("utf-8")
        ).hexdigest()
        records.append({
            "record_id": record_id,
            "source_packet_sha256": packet_sha,
            "review_case_id": case_id,
            "target": target,
            "decision": decision,
            "criterion_version": criterion,
            "reviewer_identity_sha256": identity,
            "reviewer_name": reviewer_name,
            "reviewer_affiliation": reviewer_affiliation,
            "reviewer_qualification": reviewer_qualification,
            "conflict_of_interest": conflict_of_interest,
            "data_handling_acknowledgement": True,
            "review_date_utc": review_date.strip(),
            "confidence_1_to_5": confidence,
            "independent_of_analogx_score": True,
            "evidence_refs": evidence_refs,
            "rationale": rationale,
            "limitations": limitations,
        })
        existing_pairs.add(pair)
        added[decision] += 1

    result["records"] = records
    return result, added


def write_private_archive(path: Path, archive: dict[str, Any]) -> None:
    """Atomically write reviewer identities to a user-only file on POSIX systems."""
    path = path.expanduser()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    ensure_private_directory(path.parent)
    if path.exists():
        require_owner_only_file(path, "Private response archive")
    payload = json.dumps(archive, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix="." + path.name + ".", suffix=".tmp", dir=path.parent
    )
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
    parser.add_argument("--packet", type=Path, required=True, help="Completed reviewer response packet; keep outside repository")
    parser.add_argument("--key", type=Path, required=True, help="Owner-private case key; never share or commit")
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE, help="Private local response archive (default outside repo)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    try:
        packet_path = require_private_input_outside_repo(args.packet, "Reviewer response packet")
        key_path = require_private_input_outside_repo(args.key, "Owner-private case key")
        archive_path = require_private_input_outside_repo(args.archive, "Private response archive")
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if not key_path.exists():
        raise SystemExit("Private case key not found; generate it locally with build_independent_review_pack.py --key-output PATH")
    if not packet_path.exists():
        raise SystemExit("Completed reviewer response packet not found")
    try:
        packet_path = require_owner_only_file(packet_path, "Reviewer response packet")
        key_path = require_owner_only_file(key_path, "Owner-private case key")
        if archive_path.exists():
            archive_path = require_owner_only_file(archive_path, "Private response archive")
    except PermissionError as exc:
        raise SystemExit(str(exc)) from exc
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    key = json.loads(key_path.read_text(encoding="utf-8"))
    archive = json.loads(archive_path.read_text(encoding="utf-8")) if archive_path.exists() else empty_archive()
    result, counts = convert_response_packet(packet, key, archive)
    print(json.dumps({"dry_run": args.dry_run, "added": counts, "total_archived_responses": len(result["records"])}))
    if not args.dry_run:
        write_private_archive(archive_path, result)


if __name__ == "__main__":
    main()
