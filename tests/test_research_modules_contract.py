import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ResearchModuleContractTests(unittest.TestCase):
    def test_crewops_manifest_is_explicitly_simulation_only(self):
        manifest = json.loads((ROOT / "data/crewops/scenario_manifest.json").read_text())
        self.assertEqual(manifest["status"], "illustrative_tabletop_scenarios_not_certified_training")
        self.assertEqual({item["target_body"] for item in manifest["scenarios"]}, {"Moon", "Mars"})
        for scenario in manifest["scenarios"]:
            self.assertGreaterEqual(len(scenario["tasks"]), 5)
            self.assertTrue(scenario["scope_note"])
            self.assertTrue(scenario["interruptions"])
            self.assertTrue(all(task["minutes"] > 0 and task["tools"] for task in scenario["tasks"]))

    def test_analog_scouts_manifest_has_quality_and_rights_gates(self):
        manifest = json.loads((ROOT / "data/citizen_science/task_manifest.json").read_text())
        self.assertEqual(manifest["status"], "pilot_protocol_only_not_official_nasa_citizen_science")
        self.assertGreaterEqual(manifest["minimum_quality_protocol"]["independent_annotations_per_image_target"], 3)
        self.assertIn("consensus", manifest["minimum_quality_protocol"])
        self.assertIn("rights", manifest["minimum_quality_protocol"])
        self.assertTrue(all(task["not_in_scope"] for task in manifest["pilot_tasks"]))

    def test_pages_disclose_their_evidence_boundaries(self):
        crew = (ROOT / "crewops.html").read_text()
        scouts = (ROOT / "analog-scouts.html").read_text()
        self.assertIn("not flight software", crew.lower())
        self.assertIn("not an official NASA citizen-science project", scouts)
        self.assertIn("No records are uploaded", crew)
        self.assertIn("does not upload", scouts)


if __name__ == "__main__":
    unittest.main()
