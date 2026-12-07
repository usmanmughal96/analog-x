import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ResearchModuleContractTests(unittest.TestCase):
    def test_crewops_manifest_is_explicitly_simulation_only(self):
        manifest = json.loads((ROOT / "data/crewops/scenario_manifest.json").read_text())
        self.assertEqual(manifest["status"], "illustrative_tabletop_scenarios_not_certified_training")
        self.assertEqual({item["target_body"] for item in manifest["scenarios"]}, {"Moon", "Mars"})
        self.assertGreaterEqual(len(manifest["scenarios"]), 3)
        for scenario in manifest["scenarios"]:
            self.assertGreaterEqual(len(scenario["tasks"]), 5)
            self.assertTrue(scenario["scope_note"])
            self.assertTrue(scenario["interruptions"])
            self.assertTrue(all(task["minutes"] > 0 and task["tools"] for task in scenario["tasks"]))
            self.assertIn("ground_reply_delay", {item["id"] for item in scenario["interruptions"]})

    def test_crewops_exports_delayed_ground_science_handover_packet(self):
        html = (ROOT / "crewops.html").read_text(encoding="utf-8")
        script = (ROOT / "assets/analogx-crewops.js").read_text(encoding="utf-8")
        self.assertIn('id="decisionEnvelope"', html)
        self.assertIn('id="openScienceQuestions"', html)
        self.assertIn("science_handover_packet", script)
        self.assertIn("local_draft_ready_for_ground_review", script)
        self.assertIn('transmission_status:"not_transmitted"', script)
        self.assertIn("state.scenario.communications_profile||null", script)
        self.assertIn("evidence_source_manifest", script)
        self.assertIn("unresolved_science_questions", script)

    def test_crewops_shows_exercise_only_mars_communication_budget(self):
        html = (ROOT / "crewops.html").read_text(encoding="utf-8")
        script = (ROOT / "assets/analogx-crewops.js").read_text(encoding="utf-8")
        for control in ("communicationProfilePanel", "commsOneWay", "commsRoundTrip", "commsRange"):
            self.assertIn(f'id="{control}"', html)
        self.assertIn("function renderCommunicationProfile", script)
        self.assertIn('textContent=(oneWay*2)+" min"', script)
        self.assertIn("Round-trip signal time excludes ground analysis/response time", html)
        self.assertIn("renderCommunicationProfile()", script)

    def test_mars_communications_autonomy_rehearsal_is_evidence_bounded(self):
        manifest = json.loads((ROOT / "data/crewops/scenario_manifest.json").read_text())
        scenario = next(item for item in manifest["scenarios"] if item["id"] == "mars_science_autonomy_comm_delay")
        self.assertEqual(scenario["target_body"], "Mars")
        self.assertEqual(len(scenario["tasks"]), 8)
        self.assertEqual(scenario["communications_profile"]["exercise_one_way_delay_minutes"], 22)
        self.assertEqual(scenario["communications_profile"]["nasa_reference_one_way_delay_minutes"], {"minimum": 4, "maximum": 24})
        self.assertIn("not a mission forecast", scenario["scope_note"])
        self.assertIn("communications_blackout", {item["id"] for item in scenario["interruptions"]})
        self.assertEqual(len(scenario["evidence_sources"]), 2)
        self.assertIn("not a mission prediction", scenario["evidence_sources"][0]["what_it_does_not_support"])
        self.assertTrue(all(task["minutes"] > 0 and task["tools"] for task in scenario["tasks"]))

    def test_analog_scouts_manifest_has_quality_and_rights_gates(self):
        manifest = json.loads((ROOT / "data/citizen_science/task_manifest.json").read_text())
        self.assertEqual(manifest["status"], "pilot_protocol_only_not_official_nasa_citizen_science")
        self.assertGreaterEqual(manifest["minimum_quality_protocol"]["independent_annotations_per_image_target"], 3)
        self.assertIn("consensus", manifest["minimum_quality_protocol"])
        self.assertIn("rights", manifest["minimum_quality_protocol"])
        self.assertTrue(all(task["not_in_scope"] for task in manifest["pilot_tasks"]))

    def test_shackleton_rehearsal_uses_versioned_evidence_sources(self):
        manifest = json.loads((ROOT / "data/crewops/scenario_manifest.json").read_text())
        scenario = next(item for item in manifest["scenarios"] if item["id"] == "shackleton_south_pole_evidence_rehearsal")
        self.assertEqual(scenario["target_body"], "Moon")
        self.assertEqual(len(scenario["evidence_sources"]), 4)
        self.assertIn("historical", scenario["evidence_sources"][1]["evidence_class"].lower())
        self.assertIn("model-derived", scenario["evidence_sources"][2]["evidence_class"].lower())
        self.assertIn("not detected water ice", scenario["evidence_sources"][3]["what_it_does_not_support"].lower())
        self.assertIn("ground_reply_delay", {item["id"] for item in scenario["interruptions"]})
        self.assertTrue(all(task["minutes"] > 0 and task["tools"] for task in scenario["tasks"]))

    def test_crewops_evidence_cards_and_debrief_keep_source_provenance(self):
        crew = (ROOT / "crewops.html").read_text()
        script = (ROOT / "assets/analogx-crewops.js").read_text()
        service_worker = (ROOT / "service-worker.js").read_text()
        self.assertIn('id="scenarioEvidencePanel"', crew)
        self.assertIn("renderScenarioEvidence", script)
        self.assertIn("scenario_evidence_sources", script)
        self.assertIn('CACHE_VERSION="analogx-offline-v34"', service_worker)
        self.assertIn('"./data/moon/lola_5m_reproducibility.json"', service_worker)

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
        self.assertIn("candidate_overlap_for_expert_review", script)
        self.assertIn("not_validated_consensus", script)
        self.assertNotIn("file_name:file.name", script)
        self.assertIn("opaqueCode", script)
        self.assertIn("point_proximity_tolerance_normalized_coordinate_distance", script)
        self.assertIn('pattern="[A-Za-z0-9_-]{1,40}"', scouts)

    def test_new_module_assets_are_precached_using_the_html_request_urls(self):
        service_worker = (ROOT / "service-worker.js").read_text()
        self.assertIn('CACHE_VERSION="analogx-offline-v34"', service_worker)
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
        self.assertIn('CACHE_VERSION="analogx-offline-v34"', service_worker)
        for path in (
            '"./crewops.html"',
            '"./analog-scouts.html"',
            '"./assets/analogx-crewops.js"',
            '"./assets/analogx-scouts.js"',
            '"./data/crewops/scenario_manifest.json"',
            '"./data/citizen_science/task_manifest.json"',
        ):
            self.assertIn(path, service_worker)


if __name__ == "__main__":
    unittest.main()
