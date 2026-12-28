import copy
import json
import unittest
from pathlib import Path

from scripts.validate_evaporite_evidence_register import validate_register

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "data/pakistan/evaporite/gypsum_evidence_register.json"


class EvaporiteEvidenceRegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(REGISTER.read_text(encoding="utf-8"))

    def test_register_has_source_backed_claim_cards_and_no_numeric_confidence(self):
        result = validate_register(self.payload)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["claim_count"], 7)
        self.assertGreaterEqual(result["source_count"], 10)
        self.assertEqual(result["numeric_confidence_score_fields"], 0)
        self.assertEqual(result["project_observation_claims"], 0)

    def test_usgs_regional_samples_are_not_gypsum_training_labels(self):
        claim = next(row for row in self.payload["claims"] if row["claim_id"] == "SR-USGS-CONTEXT-001")
        self.assertFalse(claim["direct_gypsum_sample"])
        self.assertEqual(claim["evidence_class"], "regional_geologic_context_only")
        self.assertIn("not gypsum samples", " ".join(claim["limitations"]).lower())

    def test_missing_source_is_rejected(self):
        broken = copy.deepcopy(self.payload)
        broken["claims"][0]["source_ids"] = ["not-a-real-source"]
        with self.assertRaisesRegex(ValueError, "unknown source"):
            validate_register(broken)

    def test_numeric_confidence_fields_are_rejected(self):
        broken = copy.deepcopy(self.payload)
        broken["claims"][0]["confidence_percent"] = 94
        with self.assertRaisesRegex(ValueError, "numeric confidence"):
            validate_register(broken)

    def test_member_claim_cannot_be_laundered_into_a_direct_sample(self):
        broken = copy.deepcopy(self.payload)
        member = next(row for row in broken["claims"] if row["claim_id"] == "SR-KHEWRA-001")
        member["direct_gypsum_sample"] = True
        with self.assertRaisesRegex(ValueError, "not automatically a direct sample"):
            validate_register(broken)


if __name__ == "__main__":
    unittest.main()
