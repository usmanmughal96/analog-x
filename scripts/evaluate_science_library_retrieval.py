#!/usr/bin/env python3
"""Measure source-document retrieval against the Space Intelligence evaluation spec.

This is a deterministic offline mirror of the BM25 scorer in agent-worker/index.js.
It measures whether expected Markdown documents occur among the top-ranked passages.
It does not score generated answers, entailment, scientific truth or reviewer agreement.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

try:
    from .build_science_library import build_index as build_primary_index
    from .build_science_library_supplement import build_index as build_supplemental_index
except ImportError:
    # Support direct execution in GitHub Actions as well as package-style test imports.
    from build_science_library import build_index as build_primary_index
    from build_science_library_supplement import build_index as build_supplemental_index

ROOT = Path(__file__).resolve().parents[1]
EVAL_SPEC = ROOT / "data" / "ai" / "space_intelligence_eval_spec.json"
TOP_K_VALUES = (1, 3, 5, 10)
MAX_RESULTS = max(TOP_K_VALUES)

SCIENCE_STOP_WORDS = {
    "about", "after", "again", "also", "among", "and", "are", "because", "been",
    "before", "being", "between", "both", "but", "can", "could", "does", "each",
    "from", "have", "into", "its", "more", "most", "not", "only", "our", "over",
    "same", "should", "that", "their", "then", "there", "these", "they", "this",
    "those", "through", "under", "using", "was", "were", "what", "when", "where",
    "which", "while", "with", "would", "your",
}


def science_tokens(value: Any) -> list[str]:
    """Keep tokenization and stop-word filtering aligned with the Worker."""
    import re

    return [
        token for token in re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip().split(" ")
        if len(token) > 2 and token not in SCIENCE_STOP_WORDS
    ]


def search_science_library(library: dict[str, Any], query: str, target_body: str = "Both", limit: int = 5) -> list[dict[str, Any]]:
    """Return the same deterministic BM25-ranked passages as the Worker."""
    query = str(query or "").strip()
    if len(query) < 4 or len(query) > 320:
        return []

    chunks = library.get("chunks") if isinstance(library.get("chunks"), list) else []
    if not chunks:
        return []

    target = target_body if target_body in {"Earth", "Moon", "Mars", "Both"} else "Both"
    limit = max(1, min(len(chunks), int(limit)))
    terms = list(dict.fromkeys(science_tokens(query)))
    if not terms:
        return []

    eligible = [
        chunk for chunk in chunks
        if target == "Both"
        or not isinstance(chunk.get("target_scope"), list)
        or target in chunk["target_scope"]
    ]
    if not eligible:
        return []

    tokenized: list[dict[str, Any]] = []
    for chunk in eligible:
        text_tokens = science_tokens(chunk.get("text", ""))
        title_tokens = science_tokens(
            str(chunk.get("source_title", "")) + " " + str(chunk.get("section", ""))
        )
        frequencies: dict[str, int] = defaultdict(int)
        for token in text_tokens:
            frequencies[token] += 1
        tokenized.append({
            "chunk": chunk,
            "title_tokens": title_tokens,
            "frequencies": frequencies,
            "length": len(text_tokens),
        })

    average_length = sum(row["length"] for row in tokenized) / max(1, len(tokenized))
    document_frequency = {
        term: sum(1 for row in tokenized if row["frequencies"].get(term, 0))
        for term in terms
    }

    ranked: list[tuple[float, dict[str, Any]]] = []
    for row in tokenized:
        score = 0.0
        for term in terms:
            tf = row["frequencies"].get(term, 0)
            df = document_frequency.get(term, 0)
            if not tf or not df:
                continue
            idf = math.log(1 + (len(tokenized) - df + 0.5) / (df + 0.5))
            k1, b = 1.2, 0.75
            denominator = tf + k1 * (1 - b + b * row["length"] / max(1, average_length))
            score += idf * (tf * (k1 + 1)) / denominator
            if term in row["title_tokens"]:
                score += idf * 1.5
        passage = str(row["chunk"].get("text", ""))
        if query.lower() in passage.lower():
            score += 2.0
        if score > 0:
            ranked.append((score, row["chunk"]))

    ranked.sort(key=lambda item: (-item[0], str(item[1].get("chunk_id", ""))))
    return [
        {
            "chunk_id": chunk.get("chunk_id"),
            "source_id": chunk.get("source_id"),
            "source_path": chunk.get("source_path"),
            "section": chunk.get("section"),
            "retrieval_score": round(score, 4),
        }
        for score, chunk in ranked[:limit]
    ]


def select_distinct_source_results(
    ranked_results: list[dict[str, Any]], limit: int = 5
) -> list[dict[str, Any]]:
    """Experimental selector: keep the highest-ranked passage from each source.

    This is a source-diversity diagnostic, not the deployed Worker retrieval
    policy. It scans the full BM25 ranking and returns up to one passage per
    Markdown document so one long document cannot occupy every result slot.
    """
    selected: list[dict[str, Any]] = []
    seen_sources: set[str] = set()
    for result in ranked_results:
        source_path = result.get("source_path")
        if not isinstance(source_path, str) or source_path in seen_sources:
            continue
        selected.append(result)
        seen_sources.add(source_path)
        if len(selected) >= max(1, int(limit)):
            break
    return selected



def build_report() -> dict[str, Any]:
    primary = build_primary_index()
    supplemental = build_supplemental_index()
    combined = {
        "sources": list(primary["sources"]) + list(supplemental["sources"]),
        "chunks": list(primary["chunks"]) + list(supplemental["chunks"]),
    }
    spec = json.loads(EVAL_SPEC.read_text(encoding="utf-8"))
    known_paths = {source["path"] for source in combined["sources"]}

    case_results: list[dict[str, Any]] = []
    all_expected = 0
    all_indexed = 0
    for case in spec["cases"]:
        expected = [
            path for path in case.get("expected_source_paths", [])
            if isinstance(path, str) and path.lower().endswith(".md")
        ]
        indexed = [path for path in expected if path in known_paths]
        missing = [path for path in expected if path not in known_paths]
        if missing:
            raise ValueError(
                f"{case.get('case_id')}: expected Markdown sources missing from library: {missing}"
            )

        mission_target = case.get("mission_target", "System")
        target_filter = mission_target if mission_target in {"Earth", "Moon", "Mars"} else "Both"
        question = case.get("question", "")
        top = search_science_library(combined, question, target_filter, MAX_RESULTS)
        top_paths = [result["source_path"] for result in top]
        all_ranked = search_science_library(
            combined, question, target_filter, len(combined["chunks"])
        )
        diversified_top5 = select_distinct_source_results(all_ranked, limit=5)
        diversified_paths = [result["source_path"] for result in diversified_top5]
        diversified_found = sum(1 for path in indexed if path in diversified_paths)
        ranks = {
            path: (top_paths.index(path) + 1 if path in top_paths else None)
            for path in indexed
        }
        recall = {}
        for k in TOP_K_VALUES:
            found = sum(1 for path in indexed if path in top_paths[:k])
            recall[str(k)] = {
                "retrieved_expected_sources": found,
                "expected_sources": len(indexed),
                "recall": round(found / len(indexed), 6) if indexed else None,
            }

        all_expected += len(expected)
        all_indexed += len(indexed)
        case_results.append({
            "case_id": case["case_id"],
            "mission_target": mission_target,
            "target_filter": target_filter,
            "expected_markdown_sources": indexed,
            "expected_source_ranks_in_top10": ranks,
            "recall_at_k": recall,
            "top10_passages": top,
            "experimental_source_diversity_top5": {
                "selector": "one highest-ranked BM25 passage per distinct source document",
                "retrieved_expected_sources": diversified_found,
                "expected_sources": len(indexed),
                "recall": round(diversified_found / len(indexed), 6) if indexed else None,
                "source_paths": diversified_paths,
                "passages": diversified_top5,
            },
        })

    summary: dict[str, Any] = {}
    for k in TOP_K_VALUES:
        matched = sum(
            row["recall_at_k"][str(k)]["retrieved_expected_sources"]
            for row in case_results
        )
        cases_all = sum(
            1 for row in case_results
            if row["recall_at_k"][str(k)]["recall"] == 1.0
        )
        macro = sum(row["recall_at_k"][str(k)]["recall"] or 0.0 for row in case_results) / max(1, len(case_results))
        summary[str(k)] = {
            "retrieved_expected_source_references": matched,
            "expected_source_references": all_expected,
            "micro_recall": round(matched / all_expected, 6) if all_expected else None,
            "macro_case_recall": round(macro, 6),
            "cases_with_all_expected_sources_in_top_k": cases_all,
            "case_count": len(case_results),
        }

    diversified_matched = sum(
        row["experimental_source_diversity_top5"]["retrieved_expected_sources"]
        for row in case_results
    )
    diversified_complete = sum(
        1 for row in case_results
        if row["experimental_source_diversity_top5"]["recall"] == 1.0
    )
    diversified_macro = sum(
        row["experimental_source_diversity_top5"]["recall"] or 0.0
        for row in case_results
    ) / max(1, len(case_results))
    source_diversity_candidate = {
        "status": "exploratory_same_spec_not_held_out_or_deployed",
        "selector": "Scan the complete BM25 ranking; keep the highest-ranked passage from each distinct source document until five results are selected.",
        "top_k": 5,
        "metrics": {
            "retrieved_expected_source_references": diversified_matched,
            "expected_source_references": all_expected,
            "micro_recall": round(diversified_matched / all_expected, 6) if all_expected else None,
            "macro_case_recall": round(diversified_macro, 6),
            "cases_with_all_expected_sources_in_top_k": diversified_complete,
            "case_count": len(case_results),
        },
        "per_case": {
            row["case_id"]: {
                "retrieved_expected_sources": row["experimental_source_diversity_top5"]["retrieved_expected_sources"],
                "expected_sources": row["experimental_source_diversity_top5"]["expected_sources"],
                "recall": row["experimental_source_diversity_top5"]["recall"],
                "source_paths": row["experimental_source_diversity_top5"]["source_paths"],
            }
            for row in case_results
        },
        "caution": "This selector is evaluated on the same 15-case specification used to observe it. Treat the improvement as an exploratory candidate only; do not deploy without an independently authored held-out benchmark and checks for semantic support, evidence precision and abstention.",
    }

    indexed_cases = sum(1 for row in case_results if row["expected_markdown_sources"])
    return {
        "schema_version": "1.0.0",
        "title": "ANALOG-X Science Library BM25 retrieval audit",
        "status": "offline_retrieval_diagnostic_not_answer_evaluation",
        "corpus": {
            "primary_documents": len(primary["sources"]),
            "primary_passages": primary["chunk_count"],
            "supplemental_documents": len(supplemental["sources"]),
            "supplemental_passages": supplemental["chunk_count"],
            "combined_documents": len(combined["sources"]),
            "combined_passages": len(combined["chunks"]),
        },
        "evaluation_spec": {
            "schema_version": spec.get("schema_version"),
            "status": spec.get("status"),
            "case_count": len(case_results),
            "expected_markdown_source_references": all_expected,
            "indexed_markdown_source_references": all_indexed,
            "markdown_source_presence_coverage": round(all_indexed / all_expected, 6) if all_expected else None,
            "cases_with_expected_markdown_sources": indexed_cases,
        },
        "retrieval_method": {
            "name": "BM25 lexical ranking",
            "implementation": "Deterministic Python mirror of searchScienceLibrary in agent-worker/index.js",
            "parameters": {"k1": 1.2, "b": 0.75, "title_term_boost": 1.5, "exact_phrase_bonus": 2.0},
            "ranking_unit": "passage",
            "live_worker_max_results": 5,
            "offline_audit_max_results": MAX_RESULTS,
            "metric_unit": "expected Markdown source document present among top-k ranked passages",
        },
        "metrics_at_k": summary,
        "experimental_source_diversity_candidate": source_diversity_candidate,
        "per_case": case_results,
        "interpretation_limits": [
            "Source-presence coverage is not passage recall or ranking quality.",
            "Recall@k measures expected Markdown document presence among ranked passages; duplicate passages from one document can occupy multiple ranks.",
            "The evaluation specification's non-Markdown JSON, code and API source references remain outside this Markdown BM25 audit.",
            "A retrieved URL or passage does not prove semantic claim support, source correctness, scientific validity or independent review.",
            "This diagnostic does not execute an LLM, score generated answers, measure tool-call correctness or establish AGI capability.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, help="Write the JSON report to this path.")
    args = parser.parse_args()
    report = build_report()
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        destination = args.output if args.output.is_absolute() else ROOT / args.output
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(payload, encoding="utf-8")
        print(json.dumps({
            "output": str(destination.relative_to(ROOT)) if destination.is_relative_to(ROOT) else str(destination),
            "corpus": report["corpus"],
            "source_presence": report["evaluation_spec"],
            "recall_at_k": report["metrics_at_k"],
        }, ensure_ascii=False, indent=2))
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
