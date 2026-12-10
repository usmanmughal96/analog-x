import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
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
        self.assertIn('CACHE_VERSION="analogx-offline-v36"', service_worker)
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
        self.assertIn('CACHE_VERSION="analogx-offline-v36"', service_worker)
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

    def test_independent_review_desk_captures_conflicts_and_prevents_cross_revision_merges(self):
        html = (ROOT / "independent-review.html").read_text(encoding="utf-8")
        self.assertIn('id="conflictOfInterest"', html)
        self.assertIn("conflict_of_interest:d.conflictOfInterest", html)
        self.assertIn("validUtcIso(review.review_date_utc)", html)
        self.assertIn("packetRevisionSignature", html)
        self.assertIn("samePacketRevision(saved.packet,basePacket)", html)
        self.assertIn("samePacketRevision(incoming,basePacket)", html)
        self.assertIn("stashStaleDraft(saved)", html)
        self.assertIn('id="staleDraftPanel"', html)
        self.assertIn("Older packet drafts were kept separate", html)


class PlanetaryComputerSasRetryTests(unittest.TestCase):
    class FakeHTTPError(Exception):
        pass

    class FakeResponse:
        def __init__(self, status_code=200, payload=None):
            self.status_code = status_code
            self.payload = payload or {}

        def raise_for_status(self):
            if self.status_code >= 400:
                raise PlanetaryComputerSasRetryTests.FakeHTTPError(
                    f"{self.status_code} response from test endpoint"
                )

        def json(self):
            return self.payload

    class FakeSession:
        def __init__(self, responses):
            self.responses = list(responses)
            self.calls = 0

        def get(self, url, timeout):
            self.calls += 1
            self.assertions = (url, timeout)
            response = self.responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return response

    TOKEN_URL = "https://planetarycomputer.example.test/sas"

    def call_get_sas(self, responses, **kwargs):
        from scripts.planetary_computer_sas import get_collection_sas

        http = self.FakeSession(responses)
        delays = []
        token = get_collection_sas(
            http.get,
            self.TOKEN_URL,
            sleep=delays.append,
            **kwargs,
        )
        return token, http, delays

    def test_sas_token_retries_gateway_error_then_succeeds(self):
        token, http, delays = self.call_get_sas([
            self.FakeResponse(502, {"error": "upstream gateway"}),
            self.FakeResponse(200, {"token": "?sig=valid"}),
        ])

        self.assertEqual(token, "?sig=valid")
        self.assertEqual(http.calls, 2)
        self.assertEqual(delays, [1.0])

    def test_sas_token_retries_rate_limit_and_service_unavailable_with_backoff(self):
        token, http, delays = self.call_get_sas([
            self.FakeResponse(429, {"error": "rate limited"}),
            self.FakeResponse(503, {"error": "service unavailable"}),
            self.FakeResponse(200, {"token": "sig=valid"}),
        ])

        self.assertEqual(token, "sig=valid")
        self.assertEqual(http.calls, 3)
        self.assertEqual(delays, [1.0, 2.0])

    def test_sas_token_retries_network_exception(self):
        token, http, delays = self.call_get_sas([
            OSError("temporary connection failure"),
            self.FakeResponse(200, {"token": "sig=valid"}),
        ])

        self.assertEqual(token, "sig=valid")
        self.assertEqual(http.calls, 2)
        self.assertEqual(delays, [1.0])

    def test_sas_token_does_not_retry_permanent_client_error(self):
        from scripts.planetary_computer_sas import get_collection_sas

        http = self.FakeSession([self.FakeResponse(403, {"error": "forbidden"})])
        delays = []
        with self.assertRaises(self.FakeHTTPError):
            get_collection_sas(http.get, self.TOKEN_URL, sleep=delays.append)

        self.assertEqual(http.calls, 1)
        self.assertEqual(delays, [])

    def test_sas_token_exhausts_bounded_retries_and_preserves_last_http_error(self):
        from scripts.planetary_computer_sas import get_collection_sas

        http = self.FakeSession([self.FakeResponse(503, {"error": "unavailable"}) for _ in range(4)])
        delays = []
        with self.assertRaises(self.FakeHTTPError):
            get_collection_sas(http.get, self.TOKEN_URL, sleep=delays.append)

        self.assertEqual(http.calls, 4)
        self.assertEqual(delays, [1.0, 2.0, 4.0])

    def test_sas_token_missing_value_fails_without_retry(self):
        from scripts.planetary_computer_sas import get_collection_sas

        http = self.FakeSession([self.FakeResponse(200, {"unexpected": "shape"})])
        delays = []
        with self.assertRaisesRegex(RuntimeError, "contained no token"):
            get_collection_sas(http.get, self.TOKEN_URL, sleep=delays.append)

        self.assertEqual(http.calls, 1)
        self.assertEqual(delays, [])

    def test_sas_retry_arguments_are_validated(self):
        from scripts.planetary_computer_sas import get_collection_sas

        http = self.FakeSession([])
        with self.assertRaisesRegex(ValueError, "max_attempts"):
            get_collection_sas(http.get, self.TOKEN_URL, max_attempts=0)
        with self.assertRaisesRegex(ValueError, "retry_delay_seconds"):
            get_collection_sas(http.get, self.TOKEN_URL, retry_delay_seconds=-1)

class IndependentReviewReleaseGateTests(unittest.TestCase):
    def _inputs(self):
        import json

        notice = (ROOT / "docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md").read_text(encoding="utf-8")
        blind = json.loads((ROOT / "data/validation/independent_analog_review_packet.json").read_text(encoding="utf-8"))
        atfa = json.loads((ROOT / "data/validation/atfa_external_review_packet.json").read_text(encoding="utf-8"))
        labels = json.loads((ROOT / "data/validation/independent_analog_labels.json").read_text(encoding="utf-8"))
        observations = json.loads((ROOT / "data/field_validation/observations.json").read_text(encoding="utf-8"))
        return notice, blind, atfa, labels, observations

    def test_committed_review_release_gate_rebuilds_exactly_and_blocks_invitations(self):
        import json
        from scripts.audit_independent_review_release_gate import build_report

        notice, blind, atfa, labels, observations = self._inputs()
        committed = json.loads((ROOT / "data/validation/independent_review_release_readiness.json").read_text(encoding="utf-8"))
        self.assertEqual(committed, build_report(notice, blind, atfa, labels, observations))
        self.assertEqual(committed["status"], "blocked_pending_owner_notice_completion")
        self.assertFalse(committed["readiness"]["external_invitations_allowed"])
        self.assertFalse(committed["readiness"]["roc_auc_or_accuracy_claim_allowed"])
        self.assertFalse(committed["readiness"]["project_field_validation_claim_allowed"])
        self.assertEqual(committed["readiness"]["external_atfa_reviews_received"], 0)
        self.assertEqual(committed["readiness"]["independent_binary_labels_received"], 0)
        self.assertEqual(committed["readiness"]["project_field_observations_received"], 0)

    def test_five_owner_controlled_notice_fields_are_required(self):
        from scripts.audit_independent_review_release_gate import build_report

        notice, blind, atfa, labels, observations = self._inputs()
        report = build_report(notice, blind, atfa, labels, observations)
        self.assertEqual(
            set(report["owner_notice"]["unresolved_fields"]),
            {"data_custodian", "private_contact_route", "retention_period", "authorized_access_roles", "compensation_arrangement"},
        )
        self.assertEqual(report["review_instruments"]["blind_terrain_packet"]["cases"], 96)
        self.assertEqual(report["review_instruments"]["atfa_packet"]["cases"], 41)
        self.assertTrue(report["readiness"]["review_packet_instruments_ready"])

    def test_gate_counts_future_label_and_field_records_from_arrays(self):
        import copy
        from scripts.audit_independent_review_release_gate import build_report

        notice, blind, atfa, labels, observations = self._inputs()
        labels = copy.deepcopy(labels)
        observations = copy.deepcopy(observations)
        labels["labels"].append({"candidate_id": "external-reviewed-case"})
        observations["observations"].append({"station_id": "field-station-001"})
        report = build_report(notice, blind, atfa, labels, observations)
        self.assertEqual(report["readiness"]["independent_binary_labels_received"], 1)
        self.assertEqual(report["readiness"]["project_field_observations_received"], 1)
        self.assertTrue(report["readiness"]["roc_auc_or_accuracy_claim_allowed"])
        self.assertTrue(report["readiness"]["project_field_validation_claim_allowed"])

    def test_completed_notice_does_not_create_labels_or_field_validation(self):
        from scripts.audit_independent_review_release_gate import build_report

        notice, blind, atfa, labels, observations = self._inputs()
        notice = notice.replace("[name or role to be supplied by the project owner]", "Project custodian role")
        notice = notice.replace("[maintainer-controlled address or other secure route]", "Private contact channel confirmed by owner")
        notice = notice.replace("[specific period or event to be agreed and disclosed before invitations]", "Retention period confirmed by owner before invitations")
        notice = notice.replace("[list roles, not public credentials]", "Project owner only")
        notice = notice.replace('[state the actual arrangement, or "none" if confirmed]', "None (confirmed by owner)")
        report = build_report(notice, blind, atfa, labels, observations)
        self.assertTrue(report["readiness"]["owner_notice_complete"])
        self.assertTrue(report["readiness"]["external_invitations_allowed"])
        self.assertFalse(report["readiness"]["roc_auc_or_accuracy_claim_allowed"])
        self.assertFalse(report["readiness"]["project_field_validation_claim_allowed"])


if __name__ == "__main__":
    unittest.main()
