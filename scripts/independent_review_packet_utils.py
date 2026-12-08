"""Canonical fingerprints and owner-only file helpers for blind review data."""
from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Any


def ensure_private_directory(path: Path) -> Path:
    """Create a private directory; never silently change an existing folder's permissions."""
    path = path.expanduser()
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == "posix":
        mode = stat.S_IMODE(path.stat().st_mode)
        if mode & 0o077:
            raise PermissionError(f"Private directory {path} is accessible to group/others; set it to owner-only permissions (chmod 700). Existing permissions were not changed.")
    return path


def require_owner_only_file(path: Path, description: str) -> Path:
    """Reject private files or containing directories readable/writable by group or others."""
    resolved = path.expanduser().resolve()
    if not resolved.is_file(): raise FileNotFoundError(f"{description} was not found")
    if os.name == "posix":
        file_mode = stat.S_IMODE(resolved.stat().st_mode)
        directory_mode = stat.S_IMODE(resolved.parent.stat().st_mode)
        if directory_mode & 0o077: raise PermissionError(f"{description} directory {resolved.parent} must have owner-only permissions (chmod 700); the file was not read.")
        if file_mode & 0o077: raise PermissionError(f"{description} {resolved} must have owner-only permissions (chmod 600); the file was not read.")
    return resolved


def reviewer_visible_case_fingerprint(packet: dict[str, Any], case: dict[str, Any]) -> str:
    """Hash packet-level criterion metadata plus one case, excluding reviewer answers."""
    if not isinstance(packet, dict) or not isinstance(case, dict): raise ValueError("Packet and case must be objects")
    packet_header = {name: value for name, value in packet.items() if name != "cases"}
    case_definition = {name: value for name, value in case.items() if name != "independent_review"}
    payload = dict(packet_header); payload["case"] = case_definition
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
