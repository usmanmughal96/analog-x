"""Canonical version fingerprint for reviewer-visible blind case definitions."""
from __future__ import annotations

import hashlib
import json
from typing import Any


def reviewer_visible_case_fingerprint(packet: dict[str, Any], case: dict[str, Any]) -> str:
    """Hash packet-level criterion metadata plus one case, excluding reviewer answers.

    The case-level fingerprint is stable across different returned subsets and
    reviewers' independently completed response blocks. Any change to the
    reviewer-visible case definition or packet header produces a new version.
    """
    if not isinstance(packet, dict) or not isinstance(case, dict):
        raise ValueError("Packet and case must be objects")
    packet_header = {name: value for name, value in packet.items() if name != "cases"}
    case_definition = {name: value for name, value in case.items() if name != "independent_review"}
    payload = dict(packet_header)
    payload["case"] = case_definition
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
