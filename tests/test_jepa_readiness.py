import json
import unittest
from pathlib import Path

from scripts.build_jepa_readiness import build_report


class JepaReadinessTests(unittest.TestCase):
    def test_committed_readiness_report_matches_repository_inventory(self):
        root = Path(__file__).resolve().parents[1]
        committed = json.loads((root / "data/ai/jepa_readiness.json").read_text(encoding="utf-8"))
        self.assertEqual(committed, build_report())

    def test_readiness_is_fail_closed_for_training_and_prediction(self):
        report = build_report()
        self.assertEqual(report["current_inventory"]["existing_single_scene_sentinel2_profiles"], 4)
        self.assertEqual(report["current_inventory"]["sentinel1_or_sar_registry_records"], 0)
        self.assertEqual(report["current_inventory"]["independent_analog_label_count"], 0)
        self.assertFalse(report["readiness_gates"]["jepa_training_completed"])
        self.assertFalse(report["readiness_gates"]["jepa_inference_completed"])
        self.assertFalse(report["readiness_gates"]["ready_to_publish_jepa_predictions"])
        self.assertFalse(report["quantum_integration"]["validated_prediction_bundle_present"])
        self.assertTrue(report["quantum_integration"]["jepa_to_qubo_bridge_implemented"])


if __name__ == "__main__":
    unittest.main()
