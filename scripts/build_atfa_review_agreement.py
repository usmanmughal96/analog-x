#!/usr/bin/env python3
"""Build a de-identified descriptive agreement report from private ATFA reviews."""
from __future__ import annotations
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

try:
    from independent_review_packet_utils import require_owner_only_file
except ModuleNotFoundError:
    from scripts.independent_review_packet_utils import require_owner_only_file

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARCHIVE = Path.home() / ".analogx-private" / "atfa-review-responses.json"
DECISIONS = ("accept_with_scope", "revise_rule", "reject_transfer_claim", "insufficient_evidence")


def require_private_archive_outside_repo(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    try:
        resolved.relative_to(ROOT.resolve())
    except ValueError:
        return resolved
    raise ValueError("Private ATFA reviewer archive must be kept outside the repository working tree")


def build_agreement_report(archive: dict[str, Any]) -> dict[str, Any]:
    if archive.get("schema_version") != "1.0.0" or archive.get("review_type") != "atfa_site_experiment_domain_review":
        raise ValueError("Unsupported private ATFA response archive")
    records = archive.get("records")
    if not isinstance(records, list) or any(not isinstance(row, dict) for row in records):
        raise ValueError("Private ATFA archive must contain a records array of objects")

    by_case: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    pair_keys: set[tuple[str, str, str]] = set()
    record_ids: set[str] = set()
    for index, row in enumerate(records):
        prefix = f"records[{index}]"
        case_id, version = row.get("case_id"), row.get("packet_version")
        identity, record_id, judgement = row.get("reviewer_identity_sha256"), row.get("record_id"), row.get("judgement")
        if not isinstance(case_id, str) or not case_id.startswith("ATFA-"):
            raise ValueError(f"{prefix}: case_id is missing or invalid")
        if not isinstance(version, str) or len(version) != 71 or not version.startswith("sha256:"):
            raise ValueError(f"{prefix}: packet_version is missing or invalid")
        if not isinstance(identity, str) or len(identity) != 64:
            raise ValueError(f"{prefix}: reviewer identity fingerprint is missing or invalid")
        if not isinstance(record_id, str) or not record_id:
            raise ValueError(f"{prefix}: record_id is required")
        if judgement not in DECISIONS:
            raise ValueError(f"{prefix}: unsupported judgement")
        if record_id in record_ids:
            raise ValueError(f"{prefix}: duplicate record_id")
        record_ids.add(record_id)
        key = (case_id, version, identity)
        if key in pair_keys:
            raise ValueError(f"{prefix}: duplicate reviewer response for one case and packet version")
        pair_keys.add(key)
        by_case[(case_id, version)].append(row)

    case_rows, version_rows = [], []
    total_decisions = Counter()
    total_pairs = agreeing_pairs_total = 0
    for version in sorted({key[1] for key in by_case}):
        version_cases = sorted(case_id for case_id, row_version in by_case if row_version == version)
        version_decisions, version_reviewers = Counter(), set()
        version_pairs = agreeing_pairs = unanimous = discordant = 0
        for case_id in version_cases:
            rows = by_case[(case_id, version)]
            counts = Counter(row["judgement"] for row in rows)
            version_decisions.update(counts)
            version_reviewers.update(row["reviewer_identity_sha256"] for row in rows)
            n = len(rows)
            pair_count = n * (n - 1) // 2
            agreeing = sum(count * (count - 1) // 2 for count in counts.values())
            version_pairs += pair_count
            agreeing_pairs += agreeing
            status = "single_review" if n == 1 else "unanimous" if len(counts) == 1 else "discordant"
            if status == "unanimous":
                unanimous += 1
            elif status == "discordant":
                discordant += 1
            case_rows.append({
                "case_id": case_id,
                "packet_version": version,
                "response_count": n,
                "judgement_counts": {decision: counts.get(decision, 0) for decision in DECISIONS},
                "status": status,
                "pairwise_agreement_fraction": round(agreeing / pair_count, 4) if pair_count else None,
            })
        total_decisions.update(version_decisions)
        total_pairs += version_pairs
        agreeing_pairs_total += agreeing_pairs
        version_rows.append({
            "packet_version": version,
            "cases_reviewed": len(version_cases),
            "reviewer_count": len(version_reviewers),
            "response_count": sum(len(by_case[(case_id, version)]) for case_id in version_cases),
            "cases_with_multiple_reviews": sum(len(by_case[(case_id, version)]) >= 2 for case_id in version_cases),
            "unanimous_cases": unanimous,
            "discordant_cases": discordant,
            "judgement_counts": {decision: version_decisions.get(decision, 0) for decision in DECISIONS},
            "pair_count": version_pairs,
            "agreeing_pairs": agreeing_pairs,
            "pairwise_agreement_fraction": round(agreeing_pairs / version_pairs, 4) if version_pairs else None,
        })

    reviewer_ids = {row["reviewer_identity_sha256"] for row in records}
    return {
        "schema_version": "1.0.0",
        "status": "awaiting_external_reviews" if not records else "descriptive_agreement_only",
        "response_count": len(records),
        "reviewer_count": len(reviewer_ids),
        "cases_reviewed": len(by_case),
        "unique_atfa_case_codes": len({case_id for case_id, _ in by_case}),
        "cases_with_multiple_reviews": sum(len(rows) >= 2 for rows in by_case.values()),
        "unanimous_cases": sum(len(rows) >= 2 and len({row["judgement"] for row in rows}) == 1 for rows in by_case.values()),
        "discordant_cases": sum(len(rows) >= 2 and len({row["judgement"] for row in rows}) > 1 for rows in by_case.values()),
        "judgement_counts": {decision: total_decisions.get(decision, 0) for decision in DECISIONS},
        "pair_count": total_pairs,
        "agreeing_pairs": agreeing_pairs_total,
        "pairwise_agreement_fraction": round(agreeing_pairs_total / total_pairs, 4) if total_pairs else None,
        "packet_versions": version_rows,
        "cases": case_rows,
        "interpretation": "Descriptive agreement between submitted ATFA reviewer decisions only; not representative inter-rater reliability, consensus, ground truth, adjudication, transferability accuracy, model accuracy or AUC.",
        "privacy": "Names, affiliations, qualifications, conflict details, evidence references, rationales and reviewer identity fingerprints are excluded. Case identifiers and packet fingerprints remain.",
        "label_promotion": "none",
        "roc_auc": None,
        "transferability_accuracy": None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--output", type=Path, help="Optional de-identified report destination")
    args = parser.parse_args()
    archive_path = require_private_archive_outside_repo(args.archive)
    if not archive_path.exists():
        raise SystemExit("Private ATFA response archive not found; import reviewer packets first.")
    archive_path = require_owner_only_file(archive_path, "Private ATFA response archive")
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
        "label_promotion": "none",
        "roc_auc": None,
        "report_output": "file" if args.output else "stdout",
    }))


if __name__ == "__main__":
    main()
