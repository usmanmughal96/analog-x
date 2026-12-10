#!/usr/bin/env python3
"""Validate the versioned Space Intelligence Council registry and call budgets."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data" / "agents" / "space_intelligence_council.json"
REQUIRED_ROLE_IDS = {
    "earth_analog_scientist",
    "planetary_domain_scientist",
    "evidence_integrity_auditor",
    "mission_operations_engineer",
    "geoai_model_scientist",
    "quantum_optimisation_analyst",
    "skeptic_reviewer",
    "mission_director",
}


def validate_registry(value: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if value.get("schema_version") != "1.0.0":
        errors.append("schema_version must be 1.0.0")
    if value.get("name") != "Space Science Intelligence Engine":
        errors.append("unexpected council name")

    roles = value.get("roles")
    if not isinstance(roles, list):
        return errors + ["roles must be an array"]
    role_ids = [role.get("id") for role in roles if isinstance(role, dict)]
    if len(role_ids) != len(set(role_ids)):
        errors.append("role IDs must be unique")
    if set(role_ids) != REQUIRED_ROLE_IDS:
        errors.append("role IDs must match the declared council role set")

    for role in roles:
        if not isinstance(role, dict):
            errors.append("each role must be an object")
            continue
        for key in ("id", "name", "execution", "purpose", "focus", "tools", "forbidden", "output_fields"):
            if not role.get(key):
                errors.append(f"role {role.get('id', '<unknown>')} missing {key}")
        if role.get("execution") not in {
            "parallel_worker", "sequential_critic", "sequential_final", "conditional_future_role"
        }:
            errors.append(f"role {role.get('id')} has an unknown execution type")

    orchestration = value.get("orchestration", {})
    modes = orchestration.get("modes", {})
    offline = modes.get("offline", {})
    standard = modes.get("standard", {})
    council = modes.get("council", {})
    if orchestration.get("default_mode") != "standard":
        errors.append("standard must remain the default cloud mode")
    if offline.get("llm_calls") != 0:
        errors.append("offline mode must use zero LLM calls")
    if standard.get("maximum_llm_calls") != 2:
        errors.append("standard mode maximum LLM calls must remain two")
    if council.get("parallel_specialist_roles") != 3:
        errors.append("council must use exactly three parallel specialist roles")
    expected_council_calls = (
        council.get("parallel_specialist_roles", 0)
        + council.get("critic_passes", 0)
        + council.get("synthesis_calls", 0)
    )
    if council.get("maximum_llm_calls") != expected_council_calls or expected_council_calls != 5:
        errors.append("council model-call budget must equal 3 specialists + 1 critic + 1 synthesis")
    if orchestration.get("silent_paid_fallback") is not False:
        errors.append("silent paid fallback must remain disabled")
    if orchestration.get("write_tools_enabled") is not False:
        errors.append("Council write tools must remain disabled")

    provider = value.get("provider", {})
    if provider.get("model_id") != "@cf/openai/gpt-oss-20b":
        errors.append("default model ID changed without an explicit reviewed model migration")
    if "same model" not in provider.get("model_instance_policy", "").lower():
        errors.append("provider must disclose that roles share one underlying model")

    if value.get("non_claims") is None or not {"AGI", "artificial superintelligence"}.issubset(set(value["non_claims"])):
        errors.append("AGI and superintelligence must remain explicit non-claims")

    for guardrail in value.get("shared_guardrails", []):
        if not isinstance(guardrail, str) or not guardrail.strip():
            errors.append("shared guardrails must contain non-empty strings")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the committed council registry.")
    args = parser.parse_args()
    if not REGISTRY.is_file():
        raise SystemExit("Space Intelligence Council registry is missing.")
    value = json.loads(REGISTRY.read_text(encoding="utf-8"))
    errors = validate_registry(value)
    if errors:
        raise SystemExit("\n".join(f"- {error}" for error in errors))
    if args.check:
        print("Space Intelligence Council registry is valid.")
    else:
        print(json.dumps({
            "name": value["name"],
            "roles": len(value["roles"]),
            "council_model_calls": value["orchestration"]["modes"]["council"]["maximum_llm_calls"],
            "parallel_specialists": value["orchestration"]["modes"]["council"]["parallel_specialist_roles"],
            "writes_enabled": value["orchestration"]["write_tools_enabled"],
            "agi_claimed": "AGI" in value["non_claims"],
        }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
