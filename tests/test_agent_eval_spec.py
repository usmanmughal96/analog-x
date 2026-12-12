from __future__ import annotations

import copy
import json
import unittest

from scripts.validate_agent_eval_spec import ROOT, SPEC, validate_spec


class SpaceIntelligenceEvaluationSpecTests(unittest.TestCase):
    def setUp(self) -> None:
        self.payload = json.loads(SPEC.read_text(encoding="utf-8"))

    def test_committed_spec_is_valid_and_explicitly_unrun(self) -> None:
        self.assertEqual(validate_spec(self.payload, ROOT), [])
        self.assertEqual(self.payload["status"], "specification_only_not_run")
        self.assertIsNone(self.payload["evaluation_results"])
        self.assertGreaterEqual(len(self.payload["cases"]), 10)


    def test_all_evaluation_markdown_sources_are_in_the_combined_library(self) -> None:
        errors = validate_spec(self.payload, ROOT)
        missing = [error for error in errors if "evaluation Markdown source is not indexed" in error]
        self.assertEqual(missing, [])

    def test_duplicate_case_ids_fail_closed(self) -> None:
        payload = copy.deepcopy(self.payload)
        payload["cases"][1]["case_id"] = payload["cases"][0]["case_id"]
        errors = validate_spec(payload, ROOT)
        self.assertTrue(any("duplicate case_id" in error for error in errors))

    def test_missing_source_path_fails_closed(self) -> None:
        payload = copy.deepcopy(self.payload)
        payload["cases"][0]["expected_source_paths"].append("data/not-a-real-source.json")
        errors = validate_spec(payload, ROOT)
        self.assertTrue(any("missing repository source" in error for error in errors))

    def test_evaluation_results_must_not_be_fabricated(self) -> None:
        payload = copy.deepcopy(self.payload)
        payload["evaluation_results"] = {"accuracy": 1.0}
        errors = validate_spec(payload, ROOT)
        self.assertTrue(any("must remain null" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
