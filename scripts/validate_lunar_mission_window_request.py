#!/usr/bin/env python3
"""Fail-closed preflight for a real, operator-declared lunar mission window."""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REQUEST = ROOT / "data" / "moon" / "mission_window_request.template.json"


def parse_utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError(f"{field} must be an explicit ISO-8601 UTC timestamp ending in Z")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise ValueError(f"{field} is not a valid ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError(f"{field} must have zero UTC offset")
    return parsed.astimezone(timezone.utc)


def validate_request(payload: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    window = payload.get("mission_window")
    confirmation = payload.get("operator_confirmation")
    if not isinstance(window, dict):
        window = {}
        errors.append("mission_window must be an object")
    if not isinstance(confirmation, dict):
        confirmation = {}
        errors.append("operator_confirmation must be an object")

    mission_id = window.get("mission_or_campaign_id")
    if not isinstance(mission_id, str) or not mission_id.strip():
        errors.append("mission_or_campaign_id is required")
    source = window.get("window_source_or_plan_reference")
    if not isinstance(source, str) or not source.strip():
        errors.append("window_source_or_plan_reference is required")

    start = end = None
    try:
        start = parse_utc(window.get("start_utc"), "start_utc")
    except ValueError as exc:
        errors.append(str(exc))
    try:
        end = parse_utc(window.get("end_utc"), "end_utc")
    except ValueError as exc:
        errors.append(str(exc))
    if start is not None and end is not None:
        if end <= start:
            errors.append("end_utc must be later than start_utc")
        elif (end - start).total_seconds() > 366 * 86400:
            errors.append("mission window cannot exceed 366 days")

    step = window.get("sampling_step_minutes")
    if isinstance(step, bool) or not isinstance(step, int) or not 5 <= step <= 120:
        errors.append("sampling_step_minutes must be an integer from 5 to 120")

    if confirmation.get("confirmed") is not True:
        errors.append("operator_confirmation.confirmed must be true")
    if not isinstance(confirmation.get("confirmed_by_role"), str) or not confirmation["confirmed_by_role"].strip():
        errors.append("operator_confirmation.confirmed_by_role is required")
    if not isinstance(confirmation.get("confirmation_reference"), str) or not confirmation["confirmation_reference"].strip():
        errors.append("operator_confirmation.confirmation_reference is required")
    try:
        parse_utc(confirmation.get("confirmed_at_utc"), "confirmed_at_utc")
    except ValueError as exc:
        errors.append(str(exc))

    ready = not errors
    return {
        "status": "ready_for_operator_supplied_spice_run" if ready else "awaiting_operator_declared_window",
        "ready": ready,
        "mission_or_campaign_id": mission_id if isinstance(mission_id, str) else None,
        "start_utc": window.get("start_utc"),
        "end_utc": window.get("end_utc"),
        "sampling_step_minutes": step,
        "errors": errors,
        "interpretation_limit": (
            "This validates the declaration structure only. It does not verify a launch schedule, mission approval, flight plan, mission feasibility or safety."
        ),
        "must_not_substitute": "An exploratory calendar-year baseline, an example date or a guessed window is not an actual operator-declared mission window.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, default=DEFAULT_REQUEST)
    parser.add_argument("--require-ready", action="store_true", help="Exit non-zero unless the operator declaration is complete.")
    args = parser.parse_args()
    payload = json.loads(args.request.read_text(encoding="utf-8"))
    result = validate_request(payload)
    print(json.dumps(result, indent=2))
    if args.require_ready and not result["ready"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
