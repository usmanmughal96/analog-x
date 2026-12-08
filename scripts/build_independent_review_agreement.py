#!/usr/bin/env python3
"""Build a de-identified descriptive agreement report from a private review archive.

This report preserves disagreement and does not create gold labels, adjudications,
accuracy estimates or AUC. Keep the input archive outside the repository.
"""
from __future__ import annotations
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from independent_review_packet_utils import require_owner_only_file

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARCHIVE = Path.home() / ".analogx-private" / "independent-review-responses.json"
DECISIONS = ("positive", "negative", "inconclusive", "insufficient_evidence")


def require_private_archive_outside_repo(path: Path) -> Path:
    """Reject reviewer archives stored in the public repository working tree."""
    resolved = path.expanduser().resolve()
    try:
        resolved.relative_to(ROOT.resolve())
    except ValueError:
        return resolved
    raise ValueError("Private reviewer archive must be kept outside the repository working tree")


def build_agreement_report(archive: dict[str, Any]) -> dict[str, Any]:
    if archive.get("schema_version") != "1.0.0":
        raise ValueError("Unsupported private response archive schema_version")
    if archive.get("review_version") != "terrain_morphology_transfer_v1":
        raise ValueError("Unsupported review criterion version")
    records = archive.get("records")
    if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
        raise ValueError("Private response archive must contain a records array of objects")

    by_case: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    pairs: set[tuple[str, str, str]] = set()
    record_ids: set[str] = set()
    for index, row in enumerate(records):
        prefix = f"records[{index}]"
        case_id = row.get("review_case_id")
        target = row.get("target")
        decision = row.get("decision")
        source_packet_sha256 = row.get("source_packet_sha256")
        identity = row.get("reviewer_identity_sha256")
        record_id = row.get("record_id")
        if not isinstance(case_id, str) or not case_id:
            raise ValueError(f"{prefix}: review_case_id is required")
        if target not in {"moon", "mars"}:
            raise ValueError(f"{prefix}: target must be moon or mars")
        if decision not in DECISIONS:
            raise ValueError(f"{prefix}: unsupported decision")
        if not isinstance(source_packet_sha256, str) or len(source_packet_sha256) != 64:
            raise ValueError(f"{prefix}: source packet fingerprint is missing or invalid")
        if not isinstance(identity, str) or len(identity) != 64:
            raise ValueError(f"{prefix}: reviewer identity fingerprint is missing or invalid")
        if not isinstance(record_id, str) or not record_id:
            raise ValueError(f"{prefix}: record_id is required")
        if record_id in record_ids:
            raise ValueError(f"{prefix}: duplicate record_id")
        record_ids.add(record_id)
        pair = (case_id, source_packet_sha256, identity)
        if pair in pairs:
            raise ValueError(f"{prefix}: duplicate reviewer response for one case and packet version")
        pairs.add(pair)
        by_case[(case_id, source_packet_sha256)].append(row)

    case_rows = []
    target_rows: dict[str, Any] = {}
    overall_decisions = Counter()
    overall_pairs = 0
    overall_agreement = 0
    for target in ("moon", "mars"):
        case_keys = sorted(case_key for case_key, rows in by_case.items() if rows[0]["target"] == target)
        target_decisions = Counter()
        target_pairs = 0
        target_agreement = 0
        unique_reviewers = set()
        for case_id, source_packet_sha256 in case_keys:
            case_reviews = by_case[(case_id, source_packet_sha256)]
            if any(row["target"] != target for row in case_reviews):
                raise ValueError(f"{case_id}: mixed target values in one review case version")
            counts = Counter(row["decision"] for row in case_reviews)
            target_decisions.update(counts)
            unique_reviewers.update(row["reviewer_identity_sha256"] for row in case_reviews)
            n = len(case_reviews)
            pair_count = n * (n - 1) // 2
            agreeing_pairs = sum(count * (count - 1) // 2 for count in counts.values())
            target_pairs += pair_count
            target_agreement += agreeing_pairs
            case_status = "single_review" if n == 1 else "unanimous" if len(counts) == 1 else "discordant"
            case_rows.append({
                "review_case_id": case_id,
                "source_packet_sha256": source_packet_sha256,
                "target": target,
                "response_count": n,
                "decision_counts": {decision: counts.get(decision, 0) for decision in DECISIONS},
                "status": case_status,
                "pairwise_agreement_fraction": round(agreeing_pairs / pair_count, 4) if pair_count else None,
            })

        for decision in DECISIONS:
            overall_decisions[decision] += target_decisions[decision]
        overall_pairs += target_pairs
        overall_agreement += target_agreement
        target_rows[target] = {
            "cases_reviewed": len(case_keys),
            "unique_opaque_case_codes": len({case_id for case_id, _ in case_keys}),
            "cases_with_multiple_reviews": sum(len(by_case[key]) >= 2 for key in case_keys),
            "unanimous_cases": sum(len(by_case[key]) >= 2 and len({r["decision"] for r in by_case[key]}) == 1 for key in case_keys),
            "discordant_cases": sum(len(by_case[key]) >= 2 and len({r["decision"] for r in by_case[key]}) > 1 for key in case_keys),
            "reviewer_count": len(unique_reviewers),
            "decision_counts": {decision: target_decisions.get(decision, 0) for decision in DECISIONS},
            "pair_count": target_pairs,
            "agreeing_pairs": target_agreement,
            "pairwise_agreement_fraction": round(target_agreement / target_pairs, 4) if target_pairs else None,
        }

    return {
        "schema_version": "1.0.0",
        "status": "awaiting_external_reviews" if not records else "descriptive_agreement_only",
        "review_version": archive["review_version"],
        "response_count": len(records),
        "reviewer_count": len({row["reviewer_identity_sha256"] for row in records}),
        "cases_reviewed": len(by_case),
        "unique_opaque_case_codes": len({case_id for case_id, _ in by_case}),
        "cases_with_multiple_reviews": sum(len(rows) >= 2 for rows in by_case.values()),
        "unanimous_cases": sum(len(rows) >= 2 and len({row["decision"] for row in rows}) == 1 for rows in by_case.values()),
        "discordant_cases": sum(len(rows) >= 2 and len({row["decision"] for row in rows}) > 1 for rows in by_case.values()),
        "decision_counts": {decision: overall_decisions.get(decision, 0) for decision in DECISIONS},
        "pair_count": overall_pairs,
        "agreeing_pairs": overall_agreement,
        "pairwise_agreement_fraction": round(overall_agreement / overall_pairs, 4) if overall_pairs else None,
        "targets": target_rows,
        "cases": case_rows,
        "interpretation": (
            "Descriptive agreement between independently submitted reviewer decisions only. "
            "Disagreement and non-binary decisions are retained. This report is not ground truth, "
            "an adjudication, a consensus label set, model accuracy or AUC. No response is "
            "automatically promoted into independent_analog_labels.json."
        ),
        "privacy": (
            "Reviewer names, affiliations, qualifications, conflict-of-interest declarations, evidence references, rationales and "
            "reviewer identity fingerprints are excluded from this report. The source archive "
            "contains personal reviewer information and must remain private."
        ),
        "label_promotion": "none",
        "roc_auc": None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--output", type=Path, help="Optional de-identified JSON report destination")
    args = parser.parse_args()
    try:
        archive_path = require_private_archive_outside_repo(args.archive)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if not archive_path.exists():
        raise SystemExit("Private response archive not found; import reviewer packets first.")
    try:
        archive_path = require_owner_only_file(archive_path, "Private response archive")
    except PermissionError as exc:
        raise SystemExit(str(exc)) from exc
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    report = build_agreement_report(archive)
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "responses": report["response_count"],
        "reviewers": report["reviewer_count"],
        "cases": report["cases_reviewed"],
        "multi_review_cases": report["cases_with_multiple_reviews"],
        "discordant_cases": report["discordant_cases"],
        "pairwise_agreement_fraction": report["pairwise_agreement_fraction"],
        "report_output": "file" if args.output else "stdout",
    }))


if __name__ == "__main__":
    main()
