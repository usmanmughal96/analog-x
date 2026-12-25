import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ResearchMaturityImpactTests(unittest.TestCase):
    def test_maturity_record_is_bounded_and_evidence_scoped(self):
        data = json.loads((ROOT / "data/impact/research_maturity.json").read_text(encoding="utf-8"))
        self.assertEqual(data["project"], "ANALOG-X")
        self.assertFalse(data["overall"]["not_a_nasa_trl_or_certification"])
        self.assertFalse(data["overall"]["single_average_score_reported"])
        dimensions = {item["id"]: item for item in data["dimensions"]}
        self.assertEqual(dimensions["global_data_engineering"]["level"], 3)
        self.assertEqual(dimensions["project_field_validation"]["level"], 0)
        self.assertEqual(dimensions["independent_review"]["level"], 0)
        self.assertEqual(dimensions["external_adoption"]["level"], 0)
        self.assertEqual(data["worldwide_data_footprint"]["global_land_tiles_processed"], 26475)
        self.assertEqual(data["worldwide_data_footprint"]["paad_country_count"], 12)
        self.assertTrue(any("not global field coverage" in item.lower() for item in data["guardrails"]))

    def test_external_use_register_does_not_invent_adoption(self):
        data = json.loads((ROOT / "data/impact/external_use_register.json").read_text(encoding="utf-8"))
        self.assertEqual(data["entries"], [])
        self.assertEqual(data["current_recorded_totals"]["verified_external_institutional_uses"], 0)
        self.assertIn("evidence_url_or_approved_private_confirmation", data["required_entry_fields"])
        self.assertTrue(any("source authors" in item.lower() for item in data["acceptance_policy"]))

    def test_meda_inventory_preserves_archive_quality_rules(self):
        data = json.loads((ROOT / "data/planetary/meda_source_inventory.json").read_text(encoding="utf-8"))
        self.assertEqual(data["evidence_state"], "metadata_only")
        self.assertEqual(data["collection"]["doi"], "10.17189/1522849")
        self.assertEqual(data["collection"]["version"], "17.0")
        rules = " ".join(data["mandatory_quality_rules"])
        self.assertIn("Sol 63", rules)
        self.assertIn("Sol 36", rules)
        self.assertIn("9999999999", rules)
        self.assertIn("no raw or calibrated science files downloaded", data["access"]["access_state"].lower())

    def test_public_impact_page_separates_global_coverage_from_adoption(self):
        page = (ROOT / "research-impact.html").read_text(encoding="utf-8")
        self.assertIn("GLOBAL DATA FOOTPRINT: DOCUMENTED", page)
        self.assertIn("WORLDWIDE ADOPTION: NOT YET DEMONSTRATED", page)
        self.assertIn("26,475 / 26,475", page)
        self.assertIn("0 / 96", page)
        self.assertIn("0 / 41", page)
        self.assertIn("No NASA endorsement", page)
        self.assertIn("not a formal NASA Technology Readiness Level", page)

    def test_research_maturity_document_keeps_external_impact_claim_bounded(self):
        doc = (ROOT / "docs/RESEARCH_MATURITY_AND_GLOBAL_IMPACT.md").read_text(encoding="utf-8")
        self.assertIn("evidence-rich research prototype", doc.lower())
        self.assertIn("Worldwide adoption and real-world impact", doc)
        self.assertIn("Not demonstrated yet", doc)
        self.assertIn("not a formal NASA Technology Readiness Level", doc)
        self.assertIn("AX-PAIRED-HAMUN-001", doc)
        self.assertIn("No MEDA-derived result is currently part", (ROOT / "docs/MARS_MEDA_DATA_INTAKE.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
