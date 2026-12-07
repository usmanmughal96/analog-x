import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class ScientificValidationGateSnapshotTests(unittest.TestCase):
    def test_ranking_readiness_is_not_scientific_validation(self):
        report = read_json("data/validation/quantitative_validation.json")
        self.assertEqual(report["status"], "diagnostic_only")
        self.assertEqual(report["ranking_release"]["status"], "ready")
        self.assertTrue(report["ranking_release"]["ranking_ready"])
        self.assertIn("does not establish independent scientific accuracy", report["ranking_release"]["note"])

    def test_independent_auc_remains_withheld_without_labels(self):
        report = read_json("data/validation/independent_analog_label_validation.json")
        self.assertEqual(report["status"], "awaiting_spatially_blocked_labels")
        for target in ("moon", "mars"):
            result = report["targets"][target]
            self.assertEqual(result["n_total"], 0)
            self.assertFalse(result["evaluation_gate_passed"])
            self.assertIsNone(result["roc_auc"])

    def test_review_packets_are_requests_not_decisions(self):
        terrain = read_json("data/validation/independent_analog_review_packet.json")
        atfa = read_json("data/validation/atfa_external_review_packet.json")
        self.assertEqual(len(terrain["cases"]), 96)
        self.assertEqual(atfa["case_count"], 41)
        self.assertIn("review", terrain["status"].lower())
        self.assertIn("review", atfa["status"].lower())

    def test_project_field_ledger_is_empty_until_observations_exist(self):
        field = read_json("data/field_validation/observations.json")
        self.assertEqual(field["observations"], [])


if __name__ == "__main__":
    unittest.main()
