from __future__ import annotations

import unittest

from scripts.evaluate_science_library_retrieval import (
    ROOT,
    build_report,
    science_tokens,
    search_science_library,
)


class ScienceLibraryRetrievalAuditTests(unittest.TestCase):
    def test_tokenizer_matches_worker_stopword_contract(self) -> None:
        self.assertEqual(
            science_tokens("NASA's DIVINER thermal-model uncertainty, field-Teams!"),
            ["nasa", "diviner", "thermal", "model", "uncertainty", "field", "teams"],
        )

    def test_target_filter_and_tie_break_are_deterministic(self) -> None:
        library = {
            "chunks": [
                {
                    "chunk_id": "z-earth", "source_path": "earth.md",
                    "source_title": "Evidence", "section": "Climate",
                    "target_scope": ["Earth"], "text": "NASA climate thermal evidence",
                },
                {
                    "chunk_id": "a-moon", "source_path": "moon.md",
                    "source_title": "Evidence", "section": "Climate",
                    "target_scope": ["Moon"], "text": "NASA climate thermal evidence",
                },
            ]
        }
        moon = search_science_library(library, "NASA climate thermal evidence", "Moon", 5)
        both = search_science_library(library, "NASA climate thermal evidence", "Both", 5)
        invalid_target = search_science_library(library, "NASA climate thermal evidence", "System", 5)
        self.assertEqual([row["source_path"] for row in moon], ["moon.md"])
        self.assertEqual([row["chunk_id"] for row in both], ["a-moon", "z-earth"])
        self.assertEqual([row["chunk_id"] for row in invalid_target], ["a-moon", "z-earth"])

    def test_python_mirror_parameters_stay_aligned_with_worker(self) -> None:
        worker = (ROOT / "agent-worker" / "index.js").read_text(encoding="utf-8")
        self.assertIn('const k1 = 1.2, b = 0.75;', worker)
        self.assertIn('if (row.titleTokens.includes(term)) score += idf * 1.5;', worker)
        self.assertIn('if (row.chunk.text.toLowerCase().includes(query.toLowerCase())) score += 2.0;', worker)
        self.assertIn('Math.max(1, Math.min(5,', worker)

    def test_full_corpus_retrieval_baseline_and_source_presence(self) -> None:
        report = build_report()
        import json
        print("MEASURED_JEPA_SCIENCE_LIBRARY_AUDIT", json.dumps({
            "corpus": report["corpus"],
            "metrics_at_k": report["metrics_at_k"],
            "per_case": [{
                "case_id": row["case_id"],
                "expected_source_ranks_in_top10": row["expected_source_ranks_in_top10"],
                "experimental_source_diversity_top5": row["experimental_source_diversity_top5"],
            } for row in report["per_case"]],
            "experimental_source_diversity_candidate": report["experimental_source_diversity_candidate"]["metrics"],
        }, sort_keys=True))
        import json
        primary = json.loads((ROOT / "data/science_library/index.json").read_text(encoding="utf-8"))
        supplemental = json.loads((ROOT / "data/science_library/supplemental_index.json").read_text(encoding="utf-8"))
        self.assertEqual(report["corpus"]["combined_documents"], len(primary["sources"]) + len(supplemental["sources"]))
        self.assertEqual(report["corpus"]["supplemental_passages"], supplemental["chunk_count"])
        self.assertEqual(report["corpus"]["combined_passages"], primary["chunk_count"] + supplemental["chunk_count"])
        self.assertEqual(report["evaluation_spec"]["case_count"], 15)
        self.assertEqual(report["evaluation_spec"]["expected_markdown_source_references"], 17)
        self.assertEqual(report["evaluation_spec"]["indexed_markdown_source_references"], 17)
        self.assertEqual(report["evaluation_spec"]["markdown_source_presence_coverage"], 1.0)

        at1 = report["metrics_at_k"]["1"]
        self.assertEqual(at1["retrieved_expected_source_references"], 8)
        self.assertEqual(at1["micro_recall"], 0.470588)
        self.assertEqual(at1["macro_case_recall"], 0.488889)
        self.assertEqual(at1["cases_with_all_expected_sources_in_top_k"], 7)

        at3 = report["metrics_at_k"]["3"]
        self.assertEqual(at3["retrieved_expected_source_references"], 13)
        self.assertEqual(at3["micro_recall"], 0.764706)
        self.assertEqual(at3["macro_case_recall"], 0.777778)
        self.assertEqual(at3["cases_with_all_expected_sources_in_top_k"], 11)

        at5 = report["metrics_at_k"]["5"]
        self.assertEqual(at5["retrieved_expected_source_references"], 16)
        self.assertEqual(at5["expected_source_references"], 17)
        self.assertEqual(at5["micro_recall"], 0.941176)
        self.assertEqual(at5["macro_case_recall"], 0.933333)
        self.assertEqual(at5["cases_with_all_expected_sources_in_top_k"], 14)

        at10 = report["metrics_at_k"]["10"]
        self.assertEqual(at10["retrieved_expected_source_references"], 17)
        self.assertEqual(at10["micro_recall"], 1.0)
        self.assertEqual(at10["macro_case_recall"], 1.0)
        self.assertEqual(at10["cases_with_all_expected_sources_in_top_k"], 15)

        cases = {row["case_id"]: row for row in report["per_case"]}
        diviner_path = "docs/LUNAR_SOUTH_POLE_OPERATIONS_EVIDENCE_PLAN.md"
        self.assertEqual(cases["MOON-DIVINER-001"]["expected_source_ranks_in_top10"][diviner_path], 6)
        self.assertEqual(cases["GLOBAL-001"]["expected_source_ranks_in_top10"]["README.md"], 1)
        review_ranks = cases["REVIEW-001"]["expected_source_ranks_in_top10"]
        self.assertEqual(review_ranks["docs/INDEPENDENT_REVIEWER_GUIDE.md"], 1)
        self.assertEqual(review_ranks["docs/INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md"], 2)
        self.assertEqual(review_ranks["docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md"], 5)

        # Exploratory source diversification: one highest-ranked passage per source.
        # This is measured on the same evaluation specification and is not deployed.
        candidate = report["experimental_source_diversity_candidate"]
        self.assertEqual(candidate["status"], "exploratory_same_spec_not_held_out_or_deployed")
        self.assertEqual(candidate["metrics"]["retrieved_expected_source_references"], 17)
        self.assertEqual(candidate["metrics"]["expected_source_references"], 17)
        self.assertEqual(candidate["metrics"]["micro_recall"], 1.0)
        self.assertEqual(candidate["metrics"]["macro_case_recall"], 1.0)
        self.assertEqual(candidate["metrics"]["cases_with_all_expected_sources_in_top_k"], 15)
        self.assertEqual(
            candidate["per_case"]["MOON-DIVINER-001"]["retrieved_expected_sources"], 1
        )
        self.assertEqual(
            candidate["per_case"]["GLOBAL-001"]["retrieved_expected_sources"], 1
        )
        self.assertEqual(
            candidate["per_case"]["REVIEW-001"]["retrieved_expected_sources"], 3
        )
        self.assertIn("held-out benchmark", candidate["caution"])

    def test_reviewer_status_and_owner_notice_gate_are_explicit(self) -> None:
        guide = (ROOT / "docs/INDEPENDENT_REVIEWER_GUIDE.md").read_text(encoding="utf-8").lower()
        notice = (ROOT / "docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md").read_text(encoding="utf-8").lower()
        protocol = (ROOT / "docs/INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md").read_text(encoding="utf-8").lower()

        for document in (guide, notice, protocol):
            self.assertIn("96 blind", document)
            self.assertIn("41 atfa", document)
            self.assertIn("zero", document)
            self.assertIn("independent binary labels", document)
            self.assertIn("notice", document)
        self.assertIn("zero external reviewer decisions", notice)
        self.assertIn("zero adjudicated outcomes", protocol)
        self.assertIn("retention/deletion", notice)
        self.assertIn("private contact route", guide)
        self.assertIn("prepared review packets only", guide)
        self.assertIn("not completed external expert validation", protocol)

    def test_report_is_byte_for_byte_deterministic(self) -> None:
        self.assertEqual(build_report(), build_report())


if __name__ == "__main__":
    unittest.main()
