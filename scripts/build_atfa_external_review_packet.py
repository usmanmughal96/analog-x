#!/usr/bin/env python3
"""Build a blinded external-review packet for ANALOG-X experiment-track rules.

The packet withholds ANALOG-X's assigned transferability class. It presents
site/process evidence, limitations and the project's proposed transfer rule
for independent domain review. It does not create reviewer labels.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/transferability/transferability.json"
OUT = ROOT / "data/validation/atfa_external_review_packet.json"


def compact_evidence(site: dict) -> dict:
    evidence = site.get("evidence", {})
    result = {}
    for key, value in evidence.items():
        if not isinstance(value, dict):
            continue
        result[key] = {
            "status": value.get("status"),
            "source": value.get("source"),
            "limitation": value.get("limitation"),
            "statement": value.get("statement"),
        }
    return result


def build_packet(data: dict) -> dict:
    tracks = data.get("experiment_tracks", {})
    cases = []
    for site in data.get("sites", []):
        for test in site.get("tests", []):
            track_id = test.get("track_id")
            track = tracks.get(track_id, {})
            case_number = len(cases) + 1
            cases.append({
                "case_id": f"ATFA-{case_number:03d}",
                "site": {
                    "name": site.get("name"),
                    "country": site.get("country"),
                    "region": site.get("region"),
                    "mission_targets": site.get("mission_targets", []),
                    "discovery_tier": site.get("discovery_tier"),
                    "environment_tags": site.get("environment_tags", []),
                    "hypothesis": site.get("hypothesis"),
                },
                "experiment_track": {
                    "track_id": track_id,
                    "label": test.get("track") or track.get("label"),
                    "project_transfer_statement": track.get("what_transfers"),
                    "known_transfer_breaks": track.get("breaks"),
                    "proposed_next_measurement": track.get("next_measurement"),
                    "site_specific_rationale": test.get("why_this_site"),
                    "rehearsal_scope": test.get("what_can_be_rehearsed"),
                    "site_specific_nontransferability": test.get("analogy_breaks"),
                    "evidence_needed": test.get("next_measurement"),
                },
                "evidence_context": {
                    "summary": compact_evidence(site),
                    "source_references": site.get("source_references", []),
                    "site_non_transferable": site.get("site_non_transferable", []),
                },
                "review": {
                    "judgement": None,
                    "recommended_class": None,
                    "confidence_1_to_5": None,
                    "rationale": None,
                    "independent_sources": [],
                    "missing_evidence": [],
                    "recommended_rule_changes": [],
                    "reviewer_attestation": None,
                },
            })
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "awaiting_external_domain_review",
        "source": "data/transferability/transferability.json",
        "source_schema_version": data.get("schema_version"),
        "source_generated_at_utc": data.get("generated_at_utc"),
        "site_count": data.get("site_count", len(data.get("sites", []))),
        "experiment_track_count": len(tracks),
        "case_count": len(cases),
        "blinding": {
            "project_assigned_transferability_classes_withheld": True,
            "project_candidate_scores_and_global_ranks_withheld": True,
            "site_details_visible": True,
            "reason_site_details_are_visible": "The scientific question is site- and process-specific; the assigned class remains hidden.",
        },
        "review_scope": {
            "unit_of_review": "one named Earth environment × one experiment/process track",
            "not_in_scope": [
                "whole-site planetary equivalence",
                "NASA endorsement or certification",
                "ice/mineral/resource confirmation",
                "landing-site or rover safety approval",
            ],
            "permitted_judgements": [
                "accept_with_scope",
                "revise_rule",
                "reject_transfer_claim",
                "insufficient_evidence",
            ],
            "recommended_classes": ["high", "moderate", "limited", "not_transferable"],
            "high_class_policy": "Use only for a narrow, directly evidenced rehearsal method with an explicit criterion and independent support; do not imply environmental equivalence.",
            "minimum_reviewer_evidence": [
                "reviewer name, affiliation and relevant domain qualification",
                "UTC review timestamp and conflict-of-interest statement",
                "independent sources with DOI, official product identifier or stable URL",
                "track-specific rationale and explicit evidence limitations",
                "confidence from 1 to 5",
            ],
        },
        "reviewer_instructions": [
            "Assess the named process or field method, not whole-site resemblance.",
            "Do not use ANALOG-X scores or original transferability classes; those are withheld.",
            "Separate a useful rehearsal method from transfer of the underlying planetary environment.",
            "Use insufficient_evidence when source coverage or site evidence is inadequate.",
            "Require a measurable next observation and define what result would falsify the proposed transfer claim.",
            "Do not claim high transferability from desk imagery, a single spectral index or coarse terrain descriptors.",
        ],
        "cases": cases,
        "review_summary": {
            "reviews_received": 0,
            "cases_with_external_decision": 0,
            "status": "awaiting_reviewers",
        },
        "interpretation": "This is a prepared review instrument, not expert confirmation. No reviewer judgement is present until a qualified external reviewer returns a documented, evidence-backed assessment.",
    }


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"Missing transferability source: {SOURCE}")
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    packet = build_packet(data)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUT.relative_to(ROOT)),
        "sites": packet["site_count"],
        "tracks": packet["experiment_track_count"],
        "cases": packet["case_count"],
        "status": packet["status"],
    }, indent=2))


if __name__ == "__main__":
    main()
