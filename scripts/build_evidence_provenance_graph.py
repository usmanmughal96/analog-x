#!/usr/bin/env python3
"""Build a conservative provenance graph from the explicit source registry.

Only source-registry -> declared-artifact relationships are represented. The
builder does not infer that an artifact supports or validates a scientific claim.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data" / "source_registry.json"
OUTPUT = ROOT / "data" / "provenance" / "evidence_graph.json"


def git_index_tree() -> str:
    """Return the Git tree for the current index (including staged refreshes)."""
    return subprocess.run(
        ["git", "write-tree"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def git_object(path: str, tree_sha: str) -> tuple[str | None, str | None, int]:
    """Return Git object type/OID and descendant count from one index snapshot."""
    normalized = path.rstrip("/")
    if not normalized:
        return None, None, 0
    try:
        resolved = subprocess.run(
            ["git", "rev-parse", f"{tree_sha}:{normalized}"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except subprocess.CalledProcessError:
        return None, None, 0
    object_type = subprocess.run(
        ["git", "cat-file", "-t", resolved],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if object_type == "blob":
        return object_type, resolved, 1
    if object_type != "tree":
        raise ValueError(f"Unexpected Git object type for {path}: {object_type}")
    listing = subprocess.run(
        ["git", "ls-tree", "-r", "-z", "--name-only", f"{tree_sha}:{normalized}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout
    count = sum(1 for item in listing.split(bytes([0])) if item)
    return object_type, resolved, count

def build_graph(registry: dict[str, Any]) -> dict[str, Any]:
    # Resolve every artifact against one snapshot. Dynamic workflows stage their
    # refreshed outputs before invoking this builder, so the graph fingerprints
    # the same content that will be committed with the report.
    tree_sha = git_index_tree()
    states = registry.get("evidence_states", {})
    sources = registry.get("sources", [])
    if not isinstance(sources, list):
        raise ValueError("source_registry.sources must be an array")

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    source_ids: set[str] = set()
    artifact_index: dict[str, dict[str, Any]] = {}

    for source in sources:
        source_id = str(source.get("id", "")).strip()
        if not source_id or source_id in source_ids:
            raise ValueError(f"Missing or duplicate source id: {source_id!r}")
        source_ids.add(source_id)
        state = source.get("state")
        if state not in states:
            raise ValueError(f"Source {source_id} has unknown evidence state: {state!r}")

        node_id = f"source:{source_id}"
        nodes.append({
            "id": node_id,
            "type": "source",
            "source_id": source_id,
            "name": source.get("name"),
            "provider": source.get("provider"),
            "evidence_state": state,
            "evidence_state_definition": states[state],
            "data_type": source.get("data_type"),
            "resolution": source.get("resolution"),
            "coverage": source.get("coverage"),
            "url": source.get("url"),
            "doi_or_identifier": source.get("doi_or_identifier"),
            "limitations": source.get("limitations", []),
            "source_registry_path": "data/source_registry.json",
        })

        artifacts = source.get("artifacts", [])
        if not isinstance(artifacts, list):
            raise ValueError(f"Source {source_id} artifacts must be an array")
        for artifact_path in artifacts:
            if not isinstance(artifact_path, str) or not artifact_path.strip():
                raise ValueError(f"Source {source_id} has an invalid artifact path")
            artifact_path = artifact_path.strip()
            artifact_id = f"artifact:{artifact_path}"
            if artifact_path not in artifact_index:
                object_type, object_sha1, file_count = git_object(artifact_path, tree_sha)
                artifact_node = {
                    "id": artifact_id,
                    "type": "artifact",
                    "path": artifact_path,
                    "availability": "present" if object_sha1 else "missing_from_checkout",
                    "git_object_type": object_type,
                    "git_object_sha1": object_sha1,
                    "descendant_file_count": file_count,
                    "checksum_semantics": "Git object SHA-1 identifies the repository blob/tree; it is not a SHA-256 checksum of raw scientific pixels.",
                }
                artifact_index[artifact_path] = artifact_node
            edges.append({
                "id": f"declares:{source_id}:{artifact_path}",
                "from": node_id,
                "to": artifact_id,
                "relationship": "declares_artifact",
                "semantics": "The source registry associates this source record with this repository path. This edge does not assert that the artifact independently validates a scientific claim.",
            })

    nodes.extend(artifact_index[path] for path in sorted(artifact_index))
    node_ids = {node["id"] for node in nodes}
    for edge in edges:
        if edge["from"] not in node_ids or edge["to"] not in node_ids:
            raise ValueError(f"Broken provenance edge: {edge['id']}")

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Evidence Provenance Graph",
        "status": "source_registry_artifact_links_only",
        "source_registry_git_blob_sha1": subprocess.run(
            ["git", "rev-parse", f"{tree_sha}:data/source_registry.json"],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout.strip(),
        "source_state_definitions": states,
        "summary": {
            "source_count": len(source_ids),
            "artifact_count": len(artifact_index),
            "edge_count": len(edges),
            "present_artifact_count": sum(x["availability"] == "present" for x in artifact_index.values()),
            "missing_artifact_count": sum(x["availability"] != "present" for x in artifact_index.values()),
            "claim_nodes_created": 0,
            "inferred_supports_or_contradicts_edges": 0,
        },
        "node_types": ["source", "artifact"],
        "relationship_types": ["declares_artifact"],
        "nodes": nodes,
        "edges": edges,
        "interpretation_limits": [
            "A declares_artifact edge records an explicit source-registry association, not a scientific derivation or validation relationship.",
            "The graph contains no claim nodes, expert labels, model outputs or inferred supports/contradicts edges.",
            "An artifact path may be a directory; its Git tree object ID and descendant file count are recorded separately from file blob IDs.",
            "Git object SHA-1 values identify repository objects and are not scientific-data SHA-256 checksums.",
            "Evidence state is copied from the source registry. Graph connectivity never upgrades evidence maturity.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail when the committed graph is stale.")
    args = parser.parse_args()
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    payload = json.dumps(build_graph(registry), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != payload:
            raise SystemExit("Provenance graph is stale; run python scripts/build_evidence_provenance_graph.py")
        print("Evidence provenance graph is current.")
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload, encoding="utf-8")
    print(json.dumps(json.loads(payload)["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
