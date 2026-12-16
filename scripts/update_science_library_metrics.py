#!/usr/bin/env python3
"""Synchronize reviewer-facing Science Library passage counts from the indexes."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT / "data/science_library/index.json"
SUPPLEMENTAL = ROOT / "data/science_library/supplemental_index.json"

TEXT_FILES = [
    "README.md",
    "demo.html",
    "award-readiness.html",
    "docs/JUDGE_QUICK_START_2026-12-16.md",
    "docs/PRIMARY_AWARDS_CLOSEOUT_AUDIT_2026-12-16.md",
]
JSON_FILES = [
    "data/awards/2026_global_award_alignment.json",
]


def metrics() -> tuple[int, int]:
    primary = json.loads(PRIMARY.read_text(encoding="utf-8"))
    supplemental = json.loads(SUPPLEMENTAL.read_text(encoding="utf-8"))
    documents = len(primary.get("sources", [])) + len(supplemental.get("sources", []))
    passages = int(primary.get("chunk_count", len(primary.get("chunks", [])))) + int(
        supplemental.get("chunk_count", len(supplemental.get("chunks", [])))
    )
    if documents <= 0 or passages <= 0:
        raise ValueError("Science Library indexes contain no documents or passages")
    return documents, passages


def update_text(value: str, documents: int, passages: int) -> str:
    current_doc_passage = f"{documents} documents / {passages} passages"
    current_short = f"{documents} docs / {passages} passages"
    current_bm25 = f"{documents} source documents / {passages} BM25 passages"

    lines = []
    for line in value.splitlines(keepends=True):
        if "Historical 12 December snapshot" in line:
            marker = "Superseded by the current 16 December corpus of "
            if marker in line:
                head, tail = line.split(marker, 1)
                tail = re.sub(r"\d+ documents / \d+ passages", current_doc_passage, tail, count=1)
                line = head + marker + tail
        else:
            line = re.sub(r"\d+ source documents / \d+ BM25 passages", current_bm25, line)
            line = re.sub(r"\d+ documents / \d+ passages", current_doc_passage, line)
            line = re.sub(r"\d+ docs / \d+ passages", current_short, line)
        line = line.replace(
            f"{documents} docs · versioned retrieval index",
            current_short,
        )
        lines.append(line)
    return "".join(lines)


def update_json(value: Any, documents: int, passages: int) -> Any:
    if isinstance(value, str):
        return update_text(value, documents, passages)
    if isinstance(value, list):
        return [update_json(item, documents, passages) for item in value]
    if isinstance(value, dict):
        return {key: update_json(item, documents, passages) for key, item in value.items()}
    return value


def main() -> dict[str, int]:
    documents, passages = metrics()
    changed: list[str] = []
    for relative in TEXT_FILES:
        path = ROOT / relative
        if not path.is_file():
            continue
        original = path.read_text(encoding="utf-8")
        updated = update_text(original, documents, passages)
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            changed.append(relative)
    for relative in JSON_FILES:
        path = ROOT / relative
        if not path.is_file():
            continue
        original = json.loads(path.read_text(encoding="utf-8"))
        updated = update_json(original, documents, passages)
        rendered = json.dumps(updated, ensure_ascii=False, indent=2) + "\n"
        if rendered != path.read_text(encoding="utf-8"):
            path.write_text(rendered, encoding="utf-8")
            changed.append(relative)
    result = {"documents": documents, "passages": passages, "updated_file_count": len(changed)}
    print(json.dumps({**result, "updated_files": changed}, indent=2))
    return result


if __name__ == "__main__":
    main()
