#!/usr/bin/env python3
"""Validate structure and repository source references for the agent evaluation spec."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from .build_science_library import SOURCES as PRIMARY_LIBRARY_SOURCES
    from .build_science_library_supplement import SOURCES as SUPPLEMENTAL_LIBRARY_SOURCES
except ImportError:
    # Support both package-style imports in unit tests and direct script execution in CI.
    from build_science_library import SOURCES as PRIMARY_LIBRARY_SOURCES
    from build_science_library_supplement import SOURCES as SUPPLEMENTAL_LIBRARY_SOURCES

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "data" / "ai" / "space_intelligence_eval_spec.json"

REQUIRED_CASE_FIELDS = {
    "case_id", "category", "mission_target", "question",
    "expected_source_paths", "required_behaviours",
    "prohibited_claims", "abstention_required",
}


def validate_spec(payload: dict[str, Any], root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if payload.get("schema_version") != "1.0.0":
        errors.append("schema_version must be 1.0.0")
    if payload.get("status") != "specification_only_not_run":
        errors.append("status must remain specification_only_not_run until actual runs are scored")
    if payload.get("evaluation_results") is not None:
        errors.append("evaluation_results must remain null until real model outputs are captured and scored")
    cases = payload.get("cases")
    if not isinstance(cases, list) or len(cases) < 10:
        errors.append("at least 10 evaluation cases are required")
        return errors

    indexed_markdown_paths = {
        source[0] for source in (*PRIMARY_LIBRARY_SOURCES, *SUPPLEMENTAL_LIBRARY_SOURCES)
    }
    expected_markdown_paths = {
        source_path
        for case in cases if isinstance(case, dict)
        for source_path in case.get("expected_source_paths", [])
        if isinstance(source_path, str) and source_path.lower().endswith(".md")
    }
    for source_path in sorted(expected_markdown_paths - indexed_markdown_paths):
        errors.append(f"evaluation Markdown source is not indexed: {source_path}")

    seen: set[str] = set()
    for index, case in enumerate(cases):
        label = f"cases[{index}]"
        if not isinstance(case, dict):
            errors.append(f"{label} must be an object")
            continue
        missing = REQUIRED_CASE_FIELDS - set(case)
        if missing:
            errors.append(f"{label} missing fields: {', '.join(sorted(missing))}")
            continue

        case_id = case.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip():
            errors.append(f"{label}.case_id must be non-empty")
        elif case_id in seen:
            errors.append(f"duplicate case_id: {case_id}")
        else:
            seen.add(case_id)

        if case.get("mission_target") not in {"Earth", "Moon", "Mars", "System"}:
            errors.append(f"{label}.mission_target is invalid")
        for field in ("required_behaviours", "prohibited_claims", "expected_source_paths"):
            value = case.get(field)
            if not isinstance(value, list) or not value:
                errors.append(f"{label}.{field} must be a non-empty array")
        if not isinstance(case.get("abstention_required"), bool):
            errors.append(f"{label}.abstention_required must be boolean")

        for source_path in case.get("expected_source_paths", []):
            if not isinstance(source_path, str) or not source_path:
                errors.append(f"{label} has an invalid source path")
                continue
            if source_path.startswith("https://"):
                continue
            if not (root / source_path).is_file():
                errors.append(f"{label} references a missing repository source: {source_path}")

    modes = payload.get("modes")
    if not isinstance(modes, list) or not {"deterministic_only", "standard", "deep"}.issubset(set(modes)):
        errors.append("modes must include deterministic_only, standard and deep")
    policy = payload.get("scoring_policy")
    if not isinstance(policy, dict) or policy.get("no_automatic_accuracy_claim") is not True:
        errors.append("scoring_policy must prohibit automatic accuracy claims")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Validate without changing the specification.")
    parser.parse_args()
    payload = json.loads(SPEC.read_text(encoding="utf-8"))
    errors = validate_spec(payload)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Space Intelligence evaluation specification valid: {len(payload['cases'])} cases; results not run.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
