#!/usr/bin/env python3
"""Validate ANALOG-X evidence claim cards without inventing confidence scores."""
from __future__ import annotations
import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTER = ROOT / "data/pakistan/evaporite/gypsum_evidence_register.json"
ALLOWED_CLASSES = {
    "mapped_lithostratigraphic_unit", "historical_deposit_record",
    "published_sample_mineralogy", "published_geochemistry",
    "regional_geologic_context_only", "orbital_spectral_proxy",
    "project_field_measurement", "independent_expert_adjudication",
}
REQUIRED_CLAIM_FIELDS = {
    "claim_id", "claim", "locality", "evidence_class", "evidence_status",
    "spatial_precision", "direct_gypsum_sample", "analytical_methods",
    "source_ids", "project_owned_observation", "orbital_spectral_status",
    "limitations", "next_measurements",
}


def _walk_for_forbidden_scores(value: Any, path: str = "$") -> list[str]:
    problems: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            normalised = str(key).lower()
            if normalised in {"confidence_score", "confidence_percent", "probability_score", "evidence_score"}:
                problems.append(f"{path}.{key}: numeric confidence / evidence scores are not allowed")
            problems.extend(_walk_for_forbidden_scores(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            problems.extend(_walk_for_forbidden_scores(child, f"{path}[{index}]"))
    return problems


def validate_register(register: dict[str, Any]) -> dict[str, Any]:
    errors = _walk_for_forbidden_scores(register)
    sources = register.get("sources")
    claims = register.get("claims")
    if register.get("schema_version") != "1.0.0":
        errors.append("$.schema_version: expected 1.0.0")
    if register.get("policy", {}).get("no_numeric_confidence_score") is not True:
        errors.append("$.policy.no_numeric_confidence_score: must be true")
    if not isinstance(sources, list) or not isinstance(claims, list):
        errors.append("$: sources and claims must be arrays")
        raise ValueError("; ".join(errors))

    source_ids = [row.get("source_id") for row in sources if isinstance(row, dict)]
    if len(source_ids) != len(set(source_ids)):
        errors.append("$.sources: duplicate source_id values")
    known_sources = set(source_ids)
    claim_ids: list[str] = []
    classes: Counter[str] = Counter()
    project_observations = 0

    for index, claim in enumerate(claims):
        prefix = f"$.claims[{index}]"
        if not isinstance(claim, dict):
            errors.append(f"{prefix}: claim must be an object")
            continue
        missing = sorted(REQUIRED_CLAIM_FIELDS - set(claim))
        if missing:
            errors.append(f"{prefix}: missing fields {', '.join(missing)}")
            continue
        claim_id = claim.get("claim_id")
        if isinstance(claim_id, str):
            claim_ids.append(claim_id)
        else:
            errors.append(f"{prefix}.claim_id: must be a string")
        evidence_class = claim.get("evidence_class")
        if evidence_class not in ALLOWED_CLASSES:
            errors.append(f"{prefix}.evidence_class: unsupported class {evidence_class!r}")
        else:
            classes[evidence_class] += 1
        for field in ("claim", "locality", "spatial_precision", "evidence_status", "orbital_spectral_status"):
            if not isinstance(claim.get(field), str) or not claim[field].strip():
                errors.append(f"{prefix}.{field}: must be a non-empty string")
        for field in ("analytical_methods", "source_ids", "limitations", "next_measurements"):
            value = claim.get(field)
            if not isinstance(value, list) or not value:
                errors.append(f"{prefix}.{field}: must be a non-empty list")
        for source_id in claim.get("source_ids", []):
            if source_id not in known_sources:
                errors.append(f"{prefix}.source_ids: unknown source {source_id!r}")
        if claim.get("project_owned_observation") is True:
            project_observations += 1
            if not claim.get("project_observation_id"):
                errors.append(f"{prefix}: project observation needs a project_observation_id")
        if evidence_class == "regional_geologic_context_only" and claim.get("direct_gypsum_sample") is True:
            errors.append(f"{prefix}: regional context cannot be promoted to a direct gypsum sample")
        if evidence_class in {"historical_deposit_record", "mapped_lithostratigraphic_unit"} and claim.get("direct_gypsum_sample") is True:
            errors.append(f"{prefix}: deposit/member evidence is not automatically a direct sample analysis")

    if len(claim_ids) != len(set(claim_ids)):
        errors.append("$.claims: duplicate claim_id values")
    if errors:
        raise ValueError("\\n".join(errors))
    return {
        "status": "passed", "claim_count": len(claims), "source_count": len(sources),
        "evidence_class_counts": dict(sorted(classes.items())),
        "project_observation_claims": project_observations,
        "numeric_confidence_score_fields": 0,
        "interpretation": "Structure and provenance completeness checked; scientific truth and claim validity are not adjudicated by this validator.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, default=DEFAULT_REGISTER)
    args = parser.parse_args()
    path = args.register.expanduser().resolve()
    try:
        register = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(register, dict):
            raise ValueError("register root must be a JSON object")
        result = validate_register(register)
    except Exception as exc:
        raise SystemExit(f"Evidence register validation failed: {type(exc).__name__}: {exc}") from exc
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
