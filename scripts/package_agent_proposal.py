#!/usr/bin/env python3
"""Package a bounded, text-only autonomous proposal for a separate PR publisher.

The research job has read-only GitHub permissions. This helper exports only a
small allowlisted Git diff; the publisher validates the artifact again before
applying it. It is not a general patch applier.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
MAX_FILES = 30
MAX_FILE_BYTES = 1_000_000
MAX_PATCH_BYTES = 5_000_000
ALLOWED_PREFIXES = ("docs/", "scripts/", "tests/", "science/", "backend/", "assets/")
PROTECTED_PATHS = {
    "scripts/package_agent_proposal.py",
    "scripts/validate_project.mjs",
    "scripts/validate_field_observations.py",
    "scripts/validate_evidence_inventory.py",
}


class ProposalError(ValueError):
    """A proposed change violates the autonomous publishing contract."""


def _git(root: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout


def _nul_paths(raw: bytes) -> list[str]:
    return [part.decode("utf-8") for part in raw.split(b"\0") if part]


def validate_repo_path(value: str) -> str:
    if not value or value.startswith("/") or "\\" in value or any(c in value for c in "\r\n\t"):
        raise ProposalError(f"unsafe repository path: {value!r}")
    path = PurePosixPath(value)
    if any(part in {"", ".", ".."} for part in path.parts):
        raise ProposalError(f"unsafe repository path: {value!r}")
    if value != "README.md" and not value.startswith(ALLOWED_PREFIXES):
        if not (value.endswith(".html") and "/" not in value):
            raise ProposalError(f"path is outside the autonomous allowlist: {value}")
    if value in PROTECTED_PATHS:
        raise ProposalError(f"protected validation/handoff tool cannot be changed by the agent: {value}")
    return value


def _check_file(root: Path, relative: str) -> bytes:
    validate_repo_path(relative)
    current = root
    for part in PurePosixPath(relative).parts:
        current = current / part
        if current.is_symlink():
            raise ProposalError(f"symbolic links are not allowed in proposals: {relative}")
    if not current.is_file():
        raise ProposalError(f"changed path is not a regular file: {relative}")
    payload = current.read_bytes()
    if len(payload) > MAX_FILE_BYTES:
        raise ProposalError(f"file exceeds {MAX_FILE_BYTES} bytes: {relative}")
    if b"\0" in payload:
        raise ProposalError(f"binary files are not allowed in autonomous proposals: {relative}")
    try:
        payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ProposalError(f"file is not UTF-8 text: {relative}") from exc
    return payload


def _changed_paths(root: Path) -> list[str]:
    deleted = _nul_paths(_git(root, "diff", "--name-only", "--diff-filter=D", "-z", "HEAD"))
    renamed = _nul_paths(_git(root, "diff", "--name-only", "--diff-filter=R", "-z", "HEAD"))
    copied = _nul_paths(_git(root, "diff", "--name-only", "--diff-filter=C", "-z", "HEAD"))
    if deleted:
        raise ProposalError("deletions are not allowed in autonomous proposals: " + ", ".join(deleted))
    if renamed or copied:
        raise ProposalError("renames/copies are not allowed in autonomous proposals")
    tracked = _nul_paths(_git(root, "diff", "--name-only", "--diff-filter=ACM", "-z", "HEAD"))
    untracked = _nul_paths(_git(root, "ls-files", "--others", "--exclude-standard", "-z"))
    paths = sorted(set(tracked + untracked))
    if len(paths) > MAX_FILES:
        raise ProposalError(f"proposal touches {len(paths)} files; maximum is {MAX_FILES}")
    if len(paths) == 0:
        return []
    total = 0
    for relative in paths:
        total += len(_check_file(root, relative))
    if total > MAX_PATCH_BYTES:
        raise ProposalError(f"changed text exceeds {MAX_PATCH_BYTES} bytes")
    return paths


def validate_patch(patch: bytes) -> list[str]:
    if not patch:
        return []
    if len(patch) > MAX_PATCH_BYTES:
        raise ProposalError(f"patch exceeds {MAX_PATCH_BYTES} bytes")
    try:
        text = patch.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ProposalError("patch must be UTF-8 text") from exc
    if "\0" in text or "GIT binary patch" in text or "Binary files " in text:
        raise ProposalError("binary patches are not allowed")
    lines = text.splitlines()
    sections: list[tuple[str, list[str]]] = []
    current_path: str | None = None
    current_lines: list[str] = []
    for line in lines:
        if line.startswith("diff --git "):
            if current_path is not None:
                sections.append((current_path, current_lines))
            prefix = "diff --git a/"
            if not line.startswith(prefix) or " b/" not in line:
                raise ProposalError("malformed or quoted diff header")
            old_path, new_path = line[len(prefix):].split(" b/", 1)
            if old_path != new_path:
                raise ProposalError("renames are not allowed in autonomous proposals")
            current_path = validate_repo_path(new_path)
            current_lines = []
        elif current_path is not None:
            current_lines.append(line)
    if current_path is not None:
        sections.append((current_path, current_lines))
    if not sections:
        raise ProposalError("patch contains no Git file sections")
    if len(sections) > MAX_FILES:
        raise ProposalError(f"patch touches more than {MAX_FILES} files")
    seen: set[str] = set()
    for relative, section in sections:
        if relative in seen:
            raise ProposalError(f"duplicate patch section: {relative}")
        seen.add(relative)
        for line in section:
            if line.startswith(("rename from ", "rename to ", "copy from ", "copy to ")):
                raise ProposalError("renames/copies are not allowed")
            if line.startswith(("new file mode ", "old mode ", "new mode ")):
                mode = line.rsplit(" ", 1)[-1]
                if mode != "100644":
                    raise ProposalError(f"non-regular file mode is not allowed: {relative}")
            if line.startswith("deleted file mode ") or line == "+++ /dev/null":
                raise ProposalError(f"file deletions are not allowed: {relative}")
            if line.startswith("--- "):
                old_name = line[4:]
                if old_name != "/dev/null" and old_name != f"a/{relative}":
                    raise ProposalError(f"old path does not match diff header: {relative}")
            if line.startswith("+++ "):
                new_name = line[4:]
                if new_name != f"b/{relative}":
                    raise ProposalError(f"new path does not match diff header: {relative}")
    return sorted(seen)


def package_patch(root: Path, output: Path) -> list[str]:
    root = root.resolve()
    output = output.resolve()
    if output == root or root in output.parents:
        raise ProposalError("patch output must be outside the repository")
    paths = _changed_paths(root)
    if not paths:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(b"")
        return []
    untracked = _nul_paths(_git(root, "ls-files", "--others", "--exclude-standard", "-z"))
    if untracked:
        subprocess.run(
            ["git", "add", "--intent-to-add", "--", *untracked],
            cwd=root,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    patch = _git(root, "-c", "core.quotePath=false", "diff", "--no-ext-diff", "--no-renames", "--no-color", "--no-textconv", "HEAD", "--", *paths)
    validate_patch(patch)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(patch)
    return paths


def set_output(name: str, value: str) -> None:
    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as stream:
            stream.write(f"{name}={value}\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, help="Write the patch outside the repository.")
    parser.add_argument("--validate-patch", type=Path, help="Validate a previously packaged patch.")
    args = parser.parse_args()
    try:
        if args.validate_patch:
            paths = validate_patch(args.validate_patch.read_bytes())
            print(f"Proposal patch valid: {len(paths)} allowlisted file(s)")
            return 0
        output = args.output or Path("/tmp/analogx-agent-proposal.patch")
        paths = package_patch(ROOT, output)
        set_output("has_changes", "true" if paths else "false")
        print(f"Packaged {len(paths)} file(s) into {output}")
        for path in paths:
            print(f" - {path}")
        return 0
    except (ProposalError, OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Agent proposal packaging failed: {exc}") from exc


if __name__ == "__main__":
    raise SystemExit(main())
