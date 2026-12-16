from __future__ import annotations

import unittest
from pathlib import Path

from scripts.build_science_library import SOURCES as PRIMARY_SOURCES
from scripts.build_science_library_supplement import MAX_CHARS, SOURCES, build_index, git_blob_sha1


EXPECTED_SUPPLEMENTAL_PATHS = {
    "README.md",
    "docs/FIELD_MEASUREMENT_RECORD_CONTRACT.md",
    "docs/LUNAR_SOUTH_POLE_OPERATIONS_EVIDENCE_PLAN.md",
    "docs/PRITHVI_FOUNDATION_MODELS.md",
    "docs/JEPA_SPACE_OBSERVATION_LAB.md",
    "docs/ROMAN_MISSION_KNOWLEDGE_INTEGRATION.md",
    "docs/GLOBAL_DISCOVERY_AND_VALIDATION.md",
    "docs/SPACE_INTELLIGENCE_ORCHESTRATION_ARCHITECTURE.md",
    "docs/INDEPENDENT_REVIEWER_GUIDE.md",
    "docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md",
    "docs/INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md",
    "docs/SPACE_INTELLIGENCE_RESEARCH_AND_IMPLEMENTATION_2026-12-11.md",
}


class ScienceLibrarySupplementTests(unittest.TestCase):
    def test_supplement_covers_expected_missing_markdown_sources(self) -> None:
        supplemental_paths = {row[0] for row in SOURCES}
        primary_paths = {row[0] for row in PRIMARY_SOURCES}
        self.assertEqual(supplemental_paths, EXPECTED_SUPPLEMENTAL_PATHS)
        self.assertTrue(supplemental_paths.isdisjoint(primary_paths))

    def test_supplement_build_is_deterministic_and_source_versioned(self) -> None:
        first = build_index()
        second = build_index()
        self.assertEqual(first, second)
        self.assertEqual(first["chunk_count"], len(first["chunks"]))
        self.assertEqual(len(first["sources"]), len(EXPECTED_SUPPLEMENTAL_PATHS))
        self.assertEqual({row["path"] for row in first["sources"]}, EXPECTED_SUPPLEMENTAL_PATHS)

        root = Path(__file__).resolve().parents[1]
        for source in first["sources"]:
            raw = (root / source["path"]).read_bytes()
            self.assertEqual(source["blob_sha1"], git_blob_sha1(raw))
            source_chunks = [
                chunk for chunk in first["chunks"]
                if chunk["source_path"] == source["path"]
            ]
            self.assertEqual(len(source_chunks), source["chunk_count"])
            self.assertGreater(len(source_chunks), 0)
            for chunk in source_chunks:
                self.assertEqual(chunk["source_blob_sha1"], source["blob_sha1"])
                self.assertLessEqual(len(chunk["text"]), MAX_CHARS)
                self.assertIn(chunk["evidence_class"], {"project_summary", "field_protocol",
                    "instrument_product_review", "model_readiness", "engineering_reference",
                    "validation_status", "system_architecture", "review_protocol",
                    "review_governance", "validation_protocol"})


if __name__ == "__main__":
    unittest.main()
