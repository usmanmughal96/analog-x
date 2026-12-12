#!/usr/bin/env python3
"""Build a deterministic, source-versioned lexical RAG index from approved docs."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "science_library" / "supplemental_index.json"
SOURCES = (
    ("README.md", "project_readme", "ANALOG-X Project README", "project_summary", ["Earth","Moon","Mars"]),
    ("docs/FIELD_MEASUREMENT_RECORD_CONTRACT.md", "field_measurement_contract", "Field Measurement Record Contract and Readiness", "field_protocol", ["Earth"]),
    ("docs/LUNAR_SOUTH_POLE_OPERATIONS_EVIDENCE_PLAN.md", "lunar_south_pole_operations", "Lunar South-Pole Operations Evidence Plan", "instrument_product_review", ["Moon"]),
    ("docs/PRITHVI_FOUNDATION_MODELS.md", "prithvi_foundation_models", "IBM/NASA Prithvi Foundation Models", "model_readiness", ["Earth"]),
    ("docs/ROMAN_MISSION_KNOWLEDGE_INTEGRATION.md", "roman_mission_knowledge", "Roman Mission Knowledge Integration", "engineering_reference", ["Earth","Moon","Mars"]),
    ("docs/GLOBAL_DISCOVERY_AND_VALIDATION.md", "global_discovery_validation", "Global Discovery, Quantitative Validation & Field Evidence", "validation_status", ["Earth","Moon","Mars"]),
    ("docs/SPACE_INTELLIGENCE_ORCHESTRATION_ARCHITECTURE.md", "space_intelligence_architecture", "Space Intelligence Orchestration Architecture", "system_architecture", ["Earth","Moon","Mars"]),
    ("docs/INDEPENDENT_REVIEWER_GUIDE.md", "independent_reviewer_guide", "Independent Reviewer Guide", "review_protocol", ["Earth","Moon","Mars"]),
    ("docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md", "reviewer_data_handling_notice", "Reviewer Data Handling Notice Template", "review_governance", ["Earth","Moon","Mars"]),
    ("docs/INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md", "independent_label_validation", "Independent Analog-Label Validation Protocol", "validation_protocol", ["Earth","Moon","Mars"]),
    ("docs/SPACE_INTELLIGENCE_RESEARCH_AND_IMPLEMENTATION_2026-12-11.md", "space_intelligence_research_implementation", "Space Intelligence Research and Implementation", "system_architecture", ["Earth","Moon","Mars"]),
    ("docs/METHODOLOGY.md", "methodology", "ANALOG-X Methodology", "methodology", ["Earth", "Moon", "Mars"]),
    ("docs/LIMITATIONS.md", "limitations", "ANALOG-X Limitations", "limitations", ["Earth", "Moon", "Mars"]),
    ("docs/SCIENTIFIC_VALIDATION_GAP_REGISTER.md", "validation_gaps", "Scientific Validation Gap Register", "validation_status", ["Earth", "Moon", "Mars"]),
    ("docs/SCIENTIFIC_VALIDATION_NEXT_SPRINT.md", "validation_sprint", "Scientific Validation Next Sprint", "validation_status", ["Earth", "Moon", "Mars"]),
    ("docs/MARS_CTX_DTM_QUALITY_REVIEW.md", "mars_ctx_review", "Nili Patera CTX DTM Quality Review", "instrument_product_review", ["Mars"]),
    ("docs/ANALOG_SCOUTS_PROTOCOL.md", "analog_scouts_protocol", "Analog Scouts Protocol", "citizen_science_protocol", ["Earth", "Moon", "Mars"]),
    ("docs/CREWOPS_EVA_REHEARSAL_SPEC.md", "crewops_spec", "CrewOps EVA Rehearsal Specification", "mission_rehearsal_protocol", ["Moon", "Mars"]),
    ("docs/QUANTUM_MISSION_DESIGN_LAB.md", "quantum_lab", "Quantum Mission Design Lab", "optimisation_method_report", ["Earth", "Moon", "Mars"]),
)
MAX_CHARS = 1700


def git_blob_sha1(raw: bytes) -> str:
    header = f"blob {len(raw)}".encode("ascii") + bytes([0])
    return hashlib.sha1(header + raw).hexdigest()


def section_slug(value: str) -> str:
    result = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return result[:55] or "section"


def extract_urls(value: str) -> list[str]:
    found = re.findall(r"https?://[^\s)>\]]+", value)
    return list(dict.fromkeys(item.rstrip(".,;") for item in found))


def split_text(value: str, limit: int = MAX_CHARS) -> list[str]:
    remaining = value.strip()
    parts: list[str] = []
    while remaining:
        cut = min(limit, len(remaining))
        if cut < len(remaining):
            paragraph = remaining.rfind("\n\n", 0, cut)
            if paragraph > 650:
                cut = paragraph
        part = remaining[:cut].strip()
        if part:
            parts.append(part)
        remaining = remaining[cut:].strip()
    return parts


def build_index() -> dict[str, Any]:
    sources: list[dict[str, Any]] = []
    chunks: list[dict[str, Any]] = []
    for relative, source_id, title, evidence_class, targets in SOURCES:
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(f"Approved source document is missing: {relative}")
        raw = path.read_bytes()
        content = raw.decode("utf-8")
        blob_sha = git_blob_sha1(raw)
        section = "Overview"
        buffer: list[str] = []
        ordinal = 0

        def flush() -> None:
            nonlocal ordinal
            body = "\n".join(buffer).strip()
            buffer.clear()
            for part in split_text(body):
                ordinal += 1
                chunks.append({
                    "chunk_id": f"{source_id}:{section_slug(section)}:{ordinal:03d}",
                    "source_id": source_id,
                    "source_title": title,
                    "source_path": relative,
                    "source_url": f"https://github.com/usmanmughal96/analog-x/blob/main/{relative}",
                    "source_blob_sha1": blob_sha,
                    "evidence_class": evidence_class,
                    "target_scope": targets,
                    "section": section,
                    "related_urls": extract_urls(part),
                    "text": part,
                })

        for line in content.splitlines():
            heading = re.match(r"^#{1,3}\s+(.+)$", line)
            if heading:
                flush()
                section = heading.group(1).strip()
                continue
            if sum(len(x) + 1 for x in buffer) + len(line) + 1 > MAX_CHARS and buffer:
                flush()
            buffer.append(line)
        flush()
        sources.append({
            "id": source_id,
            "title": title,
            "path": relative,
            "url": f"https://github.com/usmanmughal96/analog-x/blob/main/{relative}",
            "blob_sha1": blob_sha,
            "evidence_class": evidence_class,
            "target_scope": targets,
            "chunk_count": ordinal,
        })
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Science Library",
        "status": "curated_project_document_retrieval_pilot",
        "retrieval_contract": {
            "method": "BM25 lexical retrieval over versioned Markdown section chunks",
            "chunk_character_limit": MAX_CHARS,
            "evidence_semantics": "Retrieval relevance ranks text passages for reading; it is not a scientific evidence grade, probability, validation result or truth label.",
            "required_answer_fields": ["claim_type", "source_title", "source_url", "source_section", "source_blob_sha1", "target_scope", "evidence_class", "limitations"],
            "abstention_rule": "If no relevant passage is returned, or source scope/evidence class does not support the requested conclusion, abstain and identify the missing evidence.",
        },
        "sources": sources,
        "chunk_count": len(chunks),
        "chunks": chunks,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if the committed index is stale.")
    args = parser.parse_args()
    payload = json.dumps(build_index(), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != payload:
            raise SystemExit("Science Library index is stale; run python scripts/build_science_library.py")
        print("Science Library index is current.")
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload, encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT.relative_to(ROOT)), "sources": len(SOURCES), "chunks": json.loads(payload)["chunk_count"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
