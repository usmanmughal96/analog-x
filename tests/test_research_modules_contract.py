import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import test_independent_review_multirater


def load_tests(loader, standard_tests, pattern):
    standard_tests.addTests(loader.loadTestsFromModule(test_independent_review_multirater))
    return standard_tests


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
            self.assertIn("ground_reply_delay", {item["id"] for item in scenario["interruptions"]})

    def test_analog_scouts_manifest_has_quality_and_rights_gates(self):
        manifest = json.loads((ROOT / "data/citizen_science/task_manifest.json").read_text())
        self.assertEqual(manifest["status"], "pilot_protocol_only_not_official_nasa_citizen_science")
        self.assertGreaterEqual(manifest["minimum_quality_protocol"]["independent_annotations_per_image_target"], 3)
        self.assertIn("consensus", manifest["minimum_quality_protocol"])
        self.assertIn("rights", manifest["minimum_quality_protocol"])
        self.assertTrue(all(task["not_in_scope"] for task in manifest["pilot_tasks"]))

    def test_crewops_candidate_link_is_provenance_only(self):
        crew = (ROOT / "crewops.html").read_text()
        script = (ROOT / "assets/analogx-crewops.js").read_text()
        service_worker = (ROOT / "service-worker.js").read_text()
        self.assertIn('id="candidateSite"', crew)
        self.assertIn('id="candidateEvidence"', crew)
        self.assertIn("./data/agents/candidate_catalog.json", script)
        self.assertIn("candidate_site_interpretation", script)
        self.assertIn("Candidate research lead only", script)
        self.assertIn('"./data/agents/candidate_catalog.json"', service_worker)
        self.assertIn("does not verify site access", script)

    def test_pages_disclose_their_evidence_boundaries(self):
        crew = (ROOT / "crewops.html").read_text()
        scouts = (ROOT / "analog-scouts.html").read_text()
        self.assertIn("not flight software", crew.lower())
        crew_script = (ROOT / "assets/analogx-crewops.js").read_text()
        self.assertIn("task_events", crew_script)
        self.assertIn("elapsed_seconds", crew_script)
        self.assertIn("not an official NASA citizen-science project", scouts)
        self.assertIn("No records are uploaded", crew)
        self.assertIn("does not upload", scouts)
        index = (ROOT / "index.html").read_text()
        self.assertIn("crewops.html", index)
        self.assertIn("analog-scouts.html", index)

    def test_scout_comparison_flow_is_provenance_gated_and_privacy_preserving(self):
        scouts = (ROOT / "analog-scouts.html").read_text()
        script = (ROOT / "assets/analogx-scouts.js").read_text()
        self.assertIn('id="campaignId"', scouts)
        self.assertIn('id="contributorCode"', scouts)
        self.assertIn('id="contributionFiles"', scouts)
        self.assertIn("source.sha256", script)
        self.assertIn("multi_code_proximity_candidate_for_expert_review", script)
        self.assertIn("uncoded_point_annotations_excluded_from_proximity_groups", script)
        self.assertNotIn("file_name:file.name", script)
        self.assertIn("opaqueCode", script)
        self.assertIn("point_proximity_tolerance_normalized_coordinate_distance", script)
        self.assertIn('pattern="[A-Za-z0-9_-]{1,40}"', scouts)

    def test_new_module_assets_are_precached_using_the_html_request_urls(self):
        service_worker = (ROOT / "service-worker.js").read_text()
        self.assertIn('CACHE_VERSION="analogx-offline-v35"', service_worker)
        for path in (
            '"./assets/analogx-crewops.js"',
            '"./assets/analogx-crewops.css"',
            '"./assets/analogx-scouts.js"',
            '"./assets/analogx-scouts.css"',
        ):
            self.assertIn(path, service_worker)
        self.assertNotIn('"./assets/analogx-scouts.js?v=20261207"', service_worker)

    def test_new_modules_are_in_the_offline_app_and_data_cache(self):
        service_worker = (ROOT / "service-worker.js").read_text()
        self.assertIn('CACHE_VERSION="analogx-offline-v35"', service_worker)
        for path in (
            '"./crewops.html"',
            '"./analog-scouts.html"',
            '"./assets/analogx-crewops.js"',
            '"./assets/analogx-scouts.js"',
            '"./data/crewops/scenario_manifest.json"',
            '"./data/citizen_science/task_manifest.json"',
            '"./data/citizen_science/nasa_companion_projects.json"',
            '"./data/field_validation/paired_site_experiment_protocol.json"',
            '"./data/validation/lees_ferry_longitudinal_response.json"',
            '"./data/quantum/local_qaoa_ci_benchmark_2026-12-07.json"',
            '"./data/quantum/qaoa_robustness_sweep_2026-12-07.json"',
        ):
            self.assertIn(path, service_worker)


    def test_independent_review_desk_captures_conflicts_and_enforces_complete_decisions(self):
        html = (ROOT / "independent-review.html").read_text(encoding="utf-8")
        self.assertIn('id="conflictOfInterest"', html)
        self.assertIn("conflict_of_interest:d.conflictOfInterest", html)
        self.assertIn('$("conflictOfInterest").value=review.conflict_of_interest', html)
        self.assertIn("validUtcIso(review.review_date_utc)", html)
        self.assertIn('if(!$("confidence").value)', html)
        self.assertIn("if(!r.label)return false;", html)
        self.assertIn('label==="insufficient_evidence"', html)
        self.assertIn("conflict declaration", html.lower())
        self.assertIn("const importedReviews=new Map()", html)
        self.assertIn("if(importedReviews.has(response.review_case_id))", html)
        self.assertIn("response.target!==base.target", html)
        self.assertIn("allowedReviewFields.has(key)", html)
        self.assertIn("independent_review:importedReviews.get(c.review_case_id)", html)


if __name__ == "__main__":
    unittest.main()
