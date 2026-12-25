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
        self.assertIn("raw_pairwise_nominal_label_agreement_on_heuristic_point_groups", script)
        self.assertIn("pairwise_point_label_agreement", script)
        self.assertIn("not_estimable_no_multi_contributor_point_groups", script)
        self.assertIn("chance_corrected:false", script)
        self.assertIn("Candidate point-label agreement", script)
        self.assertIn("not chance-corrected kappa", script)

        self.assertIn('pattern="[A-Za-z0-9_-]{1,40}"', scouts)

    def test_new_module_assets_are_precached_using_the_html_request_urls(self):
        service_worker = (ROOT / "service-worker.js").read_text()
        self.assertIn('CACHE_VERSION="analogx-offline-v53"', service_worker)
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
        self.assertIn('CACHE_VERSION="analogx-offline-v53"', service_worker)
        for path in (
            '"./crewops.html"',
            '"./analog-scouts.html"',
            '"./mission-architecture.html"',
            '"./award-readiness.html"',
            '"./space-intelligence.html"',
            '"./assets/analogx-crewops.js"',
            '"./assets/analogx-scouts.js"',
            '"./data/crewops/scenario_manifest.json"',
            '"./data/citizen_science/task_manifest.json"',
            '"./data/citizen_science/nasa_companion_projects.json"',
            '"./data/mission_architecture/nasa_moon_base_analog_crosswalk_2026.json"',
            '"./data/awards/2026_global_award_alignment.json"',
            '"./data/ai/space_research_software_catalog.json"',
            '"./data/field_validation/geotechnical_trial_schema.json"',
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



class JEPAResearchContractTests(unittest.TestCase):
    def test_jepa_research_registry_and_lab_disclose_project_readiness(self):
        registry = json.loads((ROOT / "data/ai/jepa_research_registry.json").read_text(encoding="utf-8"))
        readiness = json.loads((ROOT / "data/ai/jepa_readiness.json").read_text(encoding="utf-8"))
        lab = (ROOT / "jepa-lab.html").read_text(encoding="utf-8")
        self.assertGreaterEqual(len(registry["papers"]), 8)
        self.assertEqual(readiness["current_inventory"]["existing_single_scene_sentinel2_profiles"], 4)
        self.assertEqual(readiness["current_inventory"]["sentinel1_or_sar_registry_records"], 0)
        self.assertEqual(readiness["current_inventory"]["independent_analog_label_count"], 0)
        self.assertFalse(readiness["readiness_gates"]["ready_to_publish_jepa_predictions"])
        self.assertTrue(readiness["quantum_integration"]["jepa_to_qubo_bridge_implemented"])
        self.assertIn("No paired SAR", lab)
        self.assertIn("Expected information gain", lab)
        self.assertIn("HQ-JEPA", lab)
        self.assertIn("Quantum-JEPA", lab)

    def test_jepa_lab_and_readiness_are_precached_for_offline_access(self):
        service_worker = (ROOT / "service-worker.js").read_text(encoding="utf-8")
        self.assertIn('CACHE_VERSION="analogx-offline-v53"', service_worker)
        self.assertIn('"./jepa-lab.html"', service_worker)
        self.assertIn('"./data/ai/jepa_readiness.json"', service_worker)
        self.assertIn('"./data/ai/jepa_research_registry.json"', service_worker)
        index = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("./jepa-lab.html", index)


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

class FieldEquipmentMethodMatrixTests(unittest.TestCase):
    def test_matrix_covers_required_measurement_domains_and_preserves_no_fieldwork_status(self):
        import json

        matrix = json.loads((ROOT / "data/field_validation/equipment_method_matrix.json").read_text(encoding="utf-8"))
        ids = {item["id"] for item in matrix["measurement_domains"]}
        self.assertEqual(matrix["status"], "planning_and_equipment_requirements_only_no_fieldwork")
        self.assertEqual(matrix["study_design"]["current_observation_count"], 0)
        self.assertTrue({
            "gnss_geodesy", "soil_sediment_sampling", "grain_size", "mineralogy_geochemistry",
            "vegetation_biocrust", "surface_roughness_slope", "moisture",
            "temperature_meteorology", "repeat_calibration", "sample_provenance"
        }.issubset(ids))
        for item in matrix["measurement_domains"]:
            self.assertTrue(item["equipment"])
            self.assertTrue(item["method"])
            self.assertTrue(item["calibration_or_check"])
            self.assertTrue(item["required_fields"])
            self.assertTrue(item["limits"])

    def test_field_equipment_plan_is_linked_from_capture_kit_and_readme(self):
        html = (ROOT / "field-validation.html").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("FIELD_EQUIPMENT_AND_MEASUREMENT_PLAN.md", html)
        self.assertIn("data/field_validation/equipment_method_matrix.json", readme)

class RomanMissionKnowledgeContractTests(unittest.TestCase):
    def test_roman_reference_catalogue_is_pinned_and_reference_only(self):
        import json

        catalogue = json.loads((ROOT / "data/mission_knowledge/roman_technical_reference.json").read_text(encoding="utf-8"))
        self.assertEqual(catalogue["status"], "pinned_external_engineering_reference_catalogue")
        self.assertEqual(catalogue["upstream"]["commit"], "14a9b0c98b0da723d0f2e4c6277956183c1fdd06")
        self.assertEqual(catalogue["upstream"]["release_version"], "1.6.0")
        self.assertEqual(catalogue["upstream"]["declared_license"], "CC0-1.0")
        self.assertEqual(catalogue["source_count"], len(catalogue["sources"]))
        self.assertGreaterEqual(catalogue["source_count"], 20)
        self.assertTrue(all(item["evidence_state"] == "reference_only" for item in catalogue["sources"]))
        self.assertTrue(all(item["source_revision"] == catalogue["upstream"]["commit"] for item in catalogue["sources"]))
        self.assertTrue(all(item["url"].startswith("https://github.com/RomanSpaceTelescope/roman-technical-information/blob/14a9b0c98b0da723d0f2e4c6277956183c1fdd06/") for item in catalogue["sources"]))

    def test_roman_reference_limits_forbid_planetary_surface_or_field_calibration_transfer(self):
        import json

        catalogue = json.loads((ROOT / "data/mission_knowledge/roman_technical_reference.json").read_text(encoding="utf-8"))
        forbidden = set(catalogue["provenance_contract"]["not_a_source_for"])
        self.assertIn("Moon/Mars surface terrain", forbidden)
        self.assertIn("lunar local-horizon illumination", forbidden)
        self.assertIn("field instrument calibration", forbidden)
        self.assertEqual(catalogue["provenance_contract"]["evidence_state"], "reference_only")
        self.assertTrue(any("Roman is a separate astronomical observatory" in item for item in catalogue["limitations"]))


class ScienceLibraryRagContractTests(unittest.TestCase):
    def test_committed_science_library_is_reproducible_from_approved_documents(self):
        import json
        from scripts.build_science_library import SOURCES, build_index

        committed = json.loads((ROOT / "data/science_library/index.json").read_text(encoding="utf-8"))
        rebuilt = build_index()
        self.assertEqual(committed, rebuilt)
        self.assertEqual(len(committed["sources"]), len(SOURCES))
        self.assertEqual(committed["chunk_count"], len(committed["chunks"]))
        self.assertGreater(committed["chunk_count"], 0)
        self.assertEqual(len({item["chunk_id"] for item in committed["chunks"]}), committed["chunk_count"])
        self.assertTrue(all(item["source_blob_sha1"] for item in committed["chunks"]))
        self.assertTrue(all(item["source_url"].startswith("https://github.com/usmanmughal96/analog-x/blob/") for item in committed["chunks"]))

    def test_worker_preloads_science_library_and_exposes_allowlisted_bm25_tool(self):
        worker = (ROOT / "agent-worker/index.js").read_text(encoding="utf-8")
        self.assertIn('fetchJson(base, "/data/science_library/index.json")', worker)
        self.assertIn('name: "search_science_library"', worker)
        self.assertIn('case "search_science_library"', worker)
        self.assertIn("searchScienceLibrary(context.scienceLibrary, args)", worker)
        self.assertIn("retrieval_method: \"BM25 lexical ranking\"", worker)
        self.assertIn("source_blob_sha1", worker)
        self.assertIn("not evidence strength", worker.lower())

    def test_science_library_index_preserves_evidence_class_and_target_scope(self):
        import json

        index = json.loads((ROOT / "data/science_library/index.json").read_text(encoding="utf-8"))
        classes = {item["evidence_class"] for item in index["chunks"]}
        targets = {target for item in index["chunks"] for target in item["target_scope"]}
        self.assertIn("methodology", classes)
        self.assertIn("limitations", classes)
        self.assertIn("instrument_product_review", classes)
        self.assertEqual(targets, {"Earth", "Moon", "Mars"})
        self.assertIn("Retrieval relevance", index["retrieval_contract"]["evidence_semantics"])
        self.assertIn("abstain", index["retrieval_contract"]["abstention_rule"].lower())
class SpaceIntelligenceOrchestrationContractTests(unittest.TestCase):
    def test_agent_bay_ui_is_wired_once_for_standard_deep_and_offline_modes(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        script = (ROOT / "assets/analogx-labs.js").read_text(encoding="utf-8")
        service_worker = (ROOT / "service-worker.js").read_text(encoding="utf-8")
        self.assertIn('id="axAgentOrchestrationMode"', html)
        self.assertIn('value="standard"', html)
        self.assertIn('value="deep"', html)
        self.assertIn("three concurrent role-specific advisory reviews", html)
        self.assertIn('orchestration_mode:state.deepModeEnabled', script)
        self.assertIn('includes("optional deep multi-agent review mode")', script)
        self.assertIn("PARALLEL ADVISORY REVIEWS", script)
        self.assertIn("parallel_specialist_reviews", script)
        self.assertIn("run_manifest:manifest", script)
        self.assertIn("citation_audit:data.citation_audit", script)
        self.assertNotIn("assets/analogx-agent.js", html + service_worker)
        self.assertEqual(html.count('id="axAgentRunCloud"'), 1)
        self.assertNotIn("CLOUDFLARE_API_TOKEN", script)

    def test_agent_worker_exposes_prithvi_field_roman_and_bounded_deep_tools(self):
        worker = (ROOT / "agent-worker/index.js").read_text(encoding="utf-8")
        module = (ROOT / "agent-worker/orchestration.mjs").read_text(encoding="utf-8")
        self.assertIn('name: "search_foundation_models"', worker)
        self.assertIn('name: "search_field_methods"', worker)
        self.assertIn('name: "search_roman_engineering_reference"', worker)
        self.assertIn('case "search_roman_engineering_reference"', worker)
        self.assertIn("runParallelSpecialistAgents", worker)
        self.assertIn("Promise.all(tasks.map(async task", worker)
        self.assertIn("maximum_model_calls", worker)
        self.assertIn("no_compatible_moon_mars_models", module)
        self.assertIn("NOT a Moon/Mars model", module)
        self.assertIn("same_model_role_specialized_prompts_parallel", module)

    def test_space_intelligence_catalogues_are_offline_cached(self):
        service_worker = (ROOT / "service-worker.js").read_text(encoding="utf-8")
        for path in (
            '"./data/ai/foundation_model_registry.json"',
            '"./data/ai/agent_registry.json"',
            '"./data/field_validation/equipment_method_matrix.json"',
            '"./data/mission_knowledge/roman_technical_reference.json"',
            '"./data/science_library/index.json"',
        ):
            self.assertIn(path, service_worker)

    def test_orchestration_has_no_mission_or_field_actuation(self):
        module = (ROOT / "agent-worker/orchestration.mjs").read_text(encoding="utf-8")
        worker = (ROOT / "agent-worker/index.js").read_text(encoding="utf-8")
        self.assertIn("vehicle_or_mission_commands_sent: false", module)
        self.assertIn("field_instruments_triggered: false", module)
        self.assertIn("independent_human_review: false", module)
        self.assertIn("Do not issue mission commands or external side effects", worker)



class IndependentReviewReleaseGateTests(unittest.TestCase):
    def _inputs(self):
        import json

        notice = (ROOT / "docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md").read_text(encoding="utf-8")
        blind = json.loads((ROOT / "data/validation/independent_analog_review_packet.json").read_text(encoding="utf-8"))
        atfa = json.loads((ROOT / "data/validation/atfa_external_review_packet.json").read_text(encoding="utf-8"))
        labels = json.loads((ROOT / "data/validation/independent_analog_labels.json").read_text(encoding="utf-8"))
        observations = json.loads((ROOT / "data/field_validation/observations.json").read_text(encoding="utf-8"))
        measurement_bundle = json.loads((ROOT / "data/field_validation/measurement_bundle.json").read_text(encoding="utf-8"))
        return notice, blind, atfa, labels, observations, measurement_bundle

    def test_committed_review_release_gate_rebuilds_exactly_and_blocks_invitations(self):
        import json
        from scripts.audit_independent_review_release_gate import build_report

        notice, blind, atfa, labels, observations, measurement_bundle = self._inputs()
        committed = json.loads((ROOT / "data/validation/independent_review_release_readiness.json").read_text(encoding="utf-8"))
        self.assertEqual(committed, build_report(notice, blind, atfa, labels, observations, measurement_bundle))
        self.assertEqual(committed["status"], "blocked_pending_owner_notice_completion")
        self.assertFalse(committed["readiness"]["external_invitations_allowed"])
        self.assertFalse(committed["readiness"]["roc_auc_or_accuracy_claim_allowed"])
        self.assertFalse(committed["readiness"]["project_field_validation_claim_allowed"])
        self.assertEqual(committed["readiness"]["external_atfa_reviews_received"], 0)
        self.assertEqual(committed["readiness"]["independent_binary_labels_received"], 0)
        self.assertEqual(committed["readiness"]["project_field_observations_received"], 0)

    def test_five_owner_controlled_notice_fields_are_required(self):
        from scripts.audit_independent_review_release_gate import build_report

        notice, blind, atfa, labels, observations, measurement_bundle = self._inputs()
        report = build_report(notice, blind, atfa, labels, observations, measurement_bundle)
        self.assertEqual(
            set(report["owner_notice"]["unresolved_fields"]),
            {"data_custodian", "private_contact_route", "retention_period", "authorized_access_roles", "compensation_arrangement"},
        )
        self.assertEqual(report["review_instruments"]["blind_terrain_packet"]["cases"], 96)
        self.assertEqual(report["review_instruments"]["atfa_packet"]["cases"], 41)
        self.assertTrue(report["readiness"]["review_packet_instruments_ready"])

    def test_one_label_and_one_observation_do_not_unlock_validation_claims(self):
        import copy
        from scripts.audit_independent_review_release_gate import build_report

        notice, blind, atfa, labels, observations, measurement_bundle = self._inputs()
        labels = copy.deepcopy(labels)
        observations = copy.deepcopy(observations)
        labels["labels"].append({
            "target": "moon", "candidate_id": "one-example", "label": "positive",
            "spatial_group": "one-held-out-block", "evidence_ref": "doi:example",
            "reviewer": "independent reviewer", "review_date_utc": "2026-12-10T12:00:00Z",
            "criterion_version": "terrain_morphology_transfer_v1",
            "review_scope": "One example only; not sufficient for held-out evaluation.",
            "reviewer_confidence_1_to_5": 4, "reviewer_independence_attested": True,
            "core_terrain_index": 60.0,
        })
        observations["observations"].append({"observation_id": "one-field-record"})
        report = build_report(notice, blind, atfa, labels, observations, measurement_bundle)
        self.assertEqual(report["readiness"]["independent_binary_labels_received"], 1)
        self.assertEqual(report["readiness"]["project_field_observations_received"], 1)
        self.assertFalse(report["readiness"]["roc_auc_or_accuracy_claim_allowed"])
        self.assertFalse(report["readiness"]["project_field_validation_claim_allowed"])
        self.assertFalse(report["label_evaluation_gate"]["targets"]["moon"]["eligible_for_spatial_holdout_performance_metrics"])

    def test_spatial_holdout_claim_gate_requires_five_groups_and_two_per_class_for_each_target(self):
        from scripts.audit_independent_review_release_gate import build_report
        import hashlib

        notice, blind, atfa, labels, observations, measurement_bundle = self._inputs()
        rows = []
        for target in ("moon", "mars"):
            groups = []
            counter = 0
            while len(groups) < 5:
                group = f"{target}-review-block-{counter}"
                counter += 1
                if int(hashlib.sha256(group.encode("utf-8")).hexdigest()[:8], 16) % 5 == 0:
                    groups.append(group)
            class_for_group = ["positive", "positive", "negative", "negative", "positive"]
            for index, (group, label) in enumerate(zip(groups, class_for_group)):
                rows.append({
                    "target": target,
                    "candidate_id": f"{target}-candidate-{index}",
                    "label": label,
                    "spatial_group": group,
                    "evidence_ref": f"doi:example/{target}/{index}",
                    "reviewer": "independent reviewer",
                    "review_date_utc": "2026-12-10T12:00:00Z",
                    "criterion_version": "terrain_morphology_transfer_v1",
                    "review_scope": "Predeclared target-specific terrain criterion.",
                    "reviewer_confidence_1_to_5": 4,
                    "reviewer_independence_attested": True,
                    "core_terrain_index": 55.0 + index,
                })
        labels["labels"] = rows
        report = build_report(notice, blind, atfa, labels, observations, measurement_bundle)
        self.assertTrue(report["label_evaluation_gate"]["targets"]["moon"]["eligible_for_spatial_holdout_performance_metrics"])
        self.assertTrue(report["label_evaluation_gate"]["targets"]["mars"]["eligible_for_spatial_holdout_performance_metrics"])
        self.assertTrue(report["readiness"]["roc_auc_or_accuracy_claim_allowed"])

    def test_field_claim_requires_matched_independently_reviewed_measurement_bundle(self):
        from scripts.audit_independent_review_release_gate import build_report
        import copy

        notice, blind, atfa, labels, observations, measurement_bundle = self._inputs()
        observations = copy.deepcopy(observations)
        measurement_bundle = copy.deepcopy(measurement_bundle)
        record = {
            "observation_id": "obs-001",
            "station_id": "station-001",
            "candidate_id": "candidate-001",
            "observed_at_utc": "2026-12-10T12:00:00Z",
            "measurement_time_utc": "2026-12-10T12:01:00Z",
            "observer_ids": ["observer-001"],
            "observation_kind": "instrument_measurement",
            "geolocation": {
                "latitude_wgs84_deg": 25.0,
                "longitude_wgs84_deg": 66.0,
                "horizontal_accuracy_m": 0.5,
                "coordinate_method": "rtk",
                "reference_frame": "WGS 84",
                "height_m": None,
                "height_reference": "not_measured",
            },
            "measurements": [{
                "measurement_id": "m-001",
                "domain": "grain_size",
                "status": "measured",
                "measurement_type": "quantitative_instrument",
                "method_or_standard": "documented field method",
                "measured_at_utc": "2026-12-10T12:01:00Z",
                "unit": "mm",
                "value": 1.2,
                "instrument_id": "instrument-001",
                "uncertainty": None,
                "repeat_group_id": "repeat-001",
                "replicate_index": 1,
                "replicate_kind": "single",
            }],
            "photo_ids": [],
            "sample_ids": [],
            "instrument_ids": ["instrument-001"],
            "review_status": "independently_reviewed",
            "review": {
                "reviewer_id": "reviewer-001",
                "qualification": "qualified field scientist",
                "affiliation": "independent institute",
                "review_time_utc": "2026-12-11T12:00:00Z",
                "review_scope": "Scoped review of this instrument measurement and its provenance.",
                "evidence_refs": ["protocol:field-method-v1"],
                "conflict_of_interest": "None declared",
                "decision": "accepted_with_scope",
            },
            "interpretation_separation": "Direct observation, instrument measurement, laboratory result and interpretation are stored as separate fields/records.",
        }
        ledger_record = {"observation_id": "obs-001"}
        observations["observations"] = [ledger_record]
        measurement_bundle["status"] = "independently_reviewed"
        measurement_bundle["observations"] = [record]
        measurement_bundle["instruments"] = [{
            "instrument_id": "instrument-001",
            "make": "Example",
            "model": "Field Meter",
            "serial_number": "SERIAL-001",
            "measurement_role": "grain size",
            "calibration_status": "calibrated",
            "calibration_date_utc": "2026-12-01T00:00:00Z",
            "calibration_reference": "CAL-001",
            "field_check_result": "passed",
            "operator_id": "operator-001",
            "units_supported": ["mm"],
        }]
        measurement_bundle["raw_files"] = [{
            "raw_file_id": "raw-001",
            "relative_path_or_uri": "raw/field-reading.csv",
            "sha256": "a" * 64,
            "media_type": "text/csv",
            "captured_at_utc": "2026-12-10T12:01:00Z",
            "created_by": "operator-001",
            "is_original_unmodified": True,
        }]
        report = build_report(notice, blind, atfa, labels, observations, measurement_bundle)
        self.assertTrue(report["readiness"]["project_field_validation_claim_allowed"])
        self.assertTrue(report["field_validation_gate"]["project_field_validation_claim_allowed"])

    def test_completed_notice_does_not_create_labels_or_field_validation(self):
        from scripts.audit_independent_review_release_gate import build_report

        notice, blind, atfa, labels, observations, measurement_bundle = self._inputs()
        notice = notice.replace("[name or role to be supplied by the project owner]", "Project custodian role")
        notice = notice.replace("[maintainer-controlled address or other secure route]", "Private contact channel confirmed by owner")
        notice = notice.replace("[specific period or event to be agreed and disclosed before invitations]", "Retention period confirmed by owner before invitations")
        notice = notice.replace("[list roles, not public credentials]", "Project owner only")
        notice = notice.replace('[state the actual arrangement, or "none" if confirmed]', "None (confirmed by owner)")
        report = build_report(notice, blind, atfa, labels, observations, measurement_bundle)
        self.assertTrue(report["readiness"]["owner_notice_complete"])
        self.assertTrue(report["readiness"]["external_invitations_allowed"])
        self.assertFalse(report["readiness"]["roc_auc_or_accuracy_claim_allowed"])
        self.assertFalse(report["readiness"]["project_field_validation_claim_allowed"])


if __name__ == "__main__":
    unittest.main()


class PrithviFoundationModelReadinessTests(unittest.TestCase):
    def test_git_blob_sha1_uses_current_working_tree_content(self):
        import subprocess
        from scripts.build_foundation_model_readiness import git_blob_sha1, ROOT
        source_registry = ROOT / "data/source_registry.json"
        expected = subprocess.run(
            ["git", "hash-object", "--", source_registry.relative_to(ROOT).as_posix()],
            cwd=ROOT, check=True, capture_output=True, text=True,
        ).stdout.strip()
        self.assertEqual(git_blob_sha1(source_registry), expected)

    def test_committed_readiness_report_rebuilds_exactly_from_repo_inputs(self):
        from scripts.build_foundation_model_readiness import (
            LABELS, MODEL_REGISTRY, SOURCE_REGISTRY, IMAGERY_INDEX,
            build_readiness, load_json, repository_paths
        )

        committed = json.loads((ROOT / "data/ai/foundation_model_readiness.json").read_text(encoding="utf-8"))
        rebuilt = build_readiness(
            load_json(MODEL_REGISTRY),
            load_json(SOURCE_REGISTRY),
            load_json(IMAGERY_INDEX),
            load_json(LABELS),
            repository_paths(),
        )
        self.assertEqual(committed, rebuilt)

    def test_prithvi_readiness_refuses_to_promote_sentinel_profiles_to_hls_inputs(self):
        report = json.loads((ROOT / "data/ai/foundation_model_readiness.json").read_text(encoding="utf-8"))
        self.assertEqual(report["earth_observation_inventory"]["site_count"], 4)
        chip_pilot = report["earth_observation_inventory"]["hls_candidate_chip_pilot"]
        chip_manifest = ROOT / "data/pakistan/hls_candidate_chip_manifest.json"
        self.assertEqual(chip_pilot["present"], chip_manifest.is_file())
        if chip_manifest.is_file():
            manifest = json.loads(chip_manifest.read_text(encoding="utf-8"))
            self.assertEqual(chip_pilot["status"], "partially_processed")
            self.assertEqual(chip_pilot["chip_count"], manifest["processing"]["chip_count"])
            self.assertEqual(chip_pilot["unique_scene_ids"], manifest["processing"]["unique_scene_ids"])
            self.assertEqual(chip_pilot["processed_reflectance_pixels"], manifest["processing"]["processed_reflectance_pixels"])
            self.assertEqual(chip_pilot["processed_fmask_pixels"], manifest["processing"]["processed_fmask_pixels"])
            self.assertEqual(chip_pilot["jepa_or_prithvi_inference_runs"], 0)
        else:
            self.assertEqual(chip_pilot["chip_count"], 0)
            self.assertEqual(chip_pilot["processed_reflectance_pixels"], 0)
        self.assertFalse(report["earth_observation_inventory"]["hls_four_frame_chip_manifest"]["present"])
        hls_metadata = report["earth_observation_inventory"]["hls_temporal_metadata_inventory"]
        self.assertTrue(hls_metadata["present"])
        self.assertEqual(hls_metadata["evidence_state"], "metadata_only")
        self.assertEqual(hls_metadata["site_count"], 4)
        self.assertEqual(hls_metadata["scene_records_across_site_searches"], 6646)
        self.assertEqual(hls_metadata["unique_scene_ids_across_sites"], 5691)
        self.assertEqual(hls_metadata["reflectance_pixels_downloaded"], 0)
        self.assertEqual(hls_metadata["qa_pixels_decoded"], 0)
        hls_report = json.loads((ROOT / "data/pakistan/hls_temporal_inventory.json").read_text(encoding="utf-8"))
        seasonal_overlap = hls_report.get("seasonal_candidate_overlap")
        if seasonal_overlap is None:
            # Legacy inventory only; the HLS publisher adds overlap accounting
            # on its next full metadata refresh.
            self.assertEqual(hls_metadata["seasonal_candidate_unique_scene_ids"], 0)
            self.assertEqual(hls_metadata["seasonal_candidate_overlap"], {})
        else:
            self.assertEqual(hls_metadata["seasonal_candidate_frame_slots"], seasonal_overlap["candidate_frame_slots"])
            self.assertEqual(hls_metadata["seasonal_candidate_unique_scene_ids"], seasonal_overlap["unique_scene_ids"])
            self.assertEqual(hls_metadata["seasonal_candidate_duplicate_site_slots"], seasonal_overlap["duplicate_site_slots"])
            self.assertEqual(hls_metadata["site_pairs_with_shared_candidate_scenes"], seasonal_overlap["site_pairs_with_shared_scenes"])
            self.assertEqual(hls_metadata["seasonal_candidate_frame_slots"], 16)
            self.assertEqual(hls_metadata["seasonal_candidate_unique_scene_ids"], 16)
            self.assertEqual(hls_metadata["seasonal_candidate_duplicate_site_slots"], 0)
            self.assertEqual(hls_metadata["site_pairs_with_shared_candidate_scenes"], 0)
            self.assertEqual(seasonal_overlap["candidate_frame_slots"], 16)
            self.assertEqual(seasonal_overlap["unique_scene_ids"], 16)

        self.assertEqual(report["prithvi_eo"]["task_specific_expert_label_count"], 0)
        self.assertFalse(report["prithvi_eo"]["current_input_compatible"])
        self.assertFalse(report["prithvi_eo"]["checkpoint_downloaded"])
        self.assertFalse(report["prithvi_eo"]["inference_run"])
        self.assertFalse(report["prithvi_eo"]["quantitative_performance_claimed"])
        for site in report["earth_observation_inventory"]["sites"]:
            self.assertEqual(site["analysis_grid_m"], 20)
            self.assertEqual(site["representation"], "single-scene derived Sentinel-2 L2A index profile")

    def test_prithvi_wxc_requires_processed_merra2_tensors_and_no_moon_mars_claim(self):
        report = json.loads((ROOT / "data/ai/foundation_model_readiness.json").read_text(encoding="utf-8"))
        self.assertEqual(report["prithvi_wxc"]["merra2_source_state"], "metadata_only")
        self.assertFalse(report["prithvi_wxc"]["processed_merra2_tensor_inputs_present"])
        self.assertFalse(report["prithvi_wxc"]["checkpoint_downloaded"])
        self.assertFalse(report["prithvi_wxc"]["inference_run"])
        self.assertFalse(report["readiness_gates"]["ready_for_substantive_fine_tuning"])
        self.assertTrue(any("No Moon/Mars classifier" in text for text in report["hard_boundaries"]))

    def test_model_registry_records_verified_prithvi_licenses_and_size_boundaries(self):
        registry = json.loads((ROOT / "data/ai/foundation_model_registry.json").read_text(encoding="utf-8"))
        families = {item["family_id"]: item for item in registry["families"]}
        eo_models = {item["id"]: item for item in families["prithvi_eo_2"]["models"]}
        wx_models = {item["id"]: item for item in families["prithvi_wxc_1"]["models"]}
        self.assertEqual(eo_models["prithvi-eo-2.0-tiny-tl"]["license_status"], "Apache-2.0 (Hugging Face model card)")
        self.assertEqual(eo_models["prithvi-eo-2.0-tiny-tl"]["checkpoint_size_approx"], "129 MB")
        self.assertEqual(eo_models["prithvi-eo-2.0-100m-tl"]["license_status"], "Apache-2.0 (Hugging Face model card)")
        self.assertEqual(wx_models["prithvi-wxc-1.0-2300m"]["license"], "CDLA-Permissive-2.0")
        self.assertEqual(wx_models["prithvi-wxc-1.0-2300m-rollout"]["license"], "Apache-2.0")


class GeoAIFeaturePackContractTests(unittest.TestCase):
    def test_geoai_feature_pack_rebuilds_exactly_from_four_source_profiles(self):
        import json
        from scripts.build_geoai_feature_pack import build_pack

        committed = json.loads((ROOT / "data/geoai/feature_pack.json").read_text(encoding="utf-8"))
        self.assertEqual(committed, build_pack())
        self.assertEqual(committed["source_count"], 4)
        self.assertEqual(len(committed["sites"]), 4)
        for site in committed["sites"]:
            self.assertEqual(len(site["features"]), 30)
            self.assertTrue(site["source"]["git_blob_sha1"])
            self.assertEqual(site["label_status"], "no_independent_expert_labels")
            self.assertEqual(site["model_training_status"], "not_training_ready")
            self.assertEqual(site["model_inference_status"], "not_run")

    def test_geoai_pack_does_not_claim_prithvi_compatibility_or_performance(self):
        import json

        pack = json.loads((ROOT / "data/geoai/feature_pack.json").read_text(encoding="utf-8"))
        model = pack["foundation_model_candidate"]
        readiness = pack["training_readiness"]
        self.assertEqual(model["compatibility_status"], "not_input_compatible_yet")
        self.assertFalse(model["weights_downloaded"])
        self.assertFalse(model["inference_run"])
        self.assertFalse(model["fine_tuning_run"])
        self.assertFalse(model["quantitative_performance_claimed"])
        self.assertEqual(model["published_input_config"]["frames"], 4)
        self.assertEqual(model["published_input_config"]["bands_per_frame"], 6)
        self.assertFalse(readiness["ready_to_train"])
        self.assertFalse(readiness["independent_expert_labels_present"])
        self.assertFalse(readiness["six_band_hls_time_series_present"])


class EvidenceProvenanceGraphContractTests(unittest.TestCase):
    def test_graph_rebuilds_from_registry_and_all_edges_resolve(self):
        import json
        from scripts.build_evidence_provenance_graph import build_graph

        registry = json.loads((ROOT / "data/source_registry.json").read_text(encoding="utf-8"))
        committed = json.loads((ROOT / "data/provenance/evidence_graph.json").read_text(encoding="utf-8"))
        self.assertEqual(committed, build_graph(registry))
        node_ids = {node["id"] for node in committed["nodes"]}
        self.assertEqual(committed["summary"]["source_count"], len(registry["sources"]))
        self.assertEqual(committed["summary"]["edge_count"], len(committed["edges"]))
        self.assertEqual(committed["summary"]["missing_artifact_count"], 0)
        for edge in committed["edges"]:
            self.assertIn(edge["from"], node_ids)
            self.assertIn(edge["to"], node_ids)
            self.assertEqual(edge["relationship"], "declares_artifact")

    def test_graph_uses_only_declared_artifact_edges_and_never_promotes_evidence(self):
        import json

        registry = json.loads((ROOT / "data/source_registry.json").read_text(encoding="utf-8"))
        graph = json.loads((ROOT / "data/provenance/evidence_graph.json").read_text(encoding="utf-8"))
        states = registry["evidence_states"]
        for source in registry["sources"]:
            self.assertIn(source["state"], states)
        self.assertEqual(graph["relationship_types"], ["declares_artifact"])
        self.assertEqual(graph["summary"]["claim_nodes_created"], 0)
        self.assertEqual(graph["summary"]["inferred_supports_or_contradicts_edges"], 0)
        self.assertTrue(all(node["type"] in {"source", "artifact"} for node in graph["nodes"]))
        self.assertIn("partially_processed", states)
        self.assertIn("coverage/completeness remains partial", states["partially_processed"])

class QuantumScalingCheckpointContractTests(unittest.TestCase):
    def test_independent_exact_milp_checkpoint_covers_4_6_8(self):
        checkpoint = json.loads(
            (ROOT / "data/quantum/qaoa_classical_scaling_checkpoint_2026-12-12.json").read_text()
        )
        pilot = json.loads(
            (ROOT / "data/quantum/qaoa_bounded_scaling_pilot_2026-12-12.json").read_text()
        )

        self.assertEqual(checkpoint["status"], "classical_baselines_completed")
        self.assertEqual(checkpoint["experiment_design"]["candidate_counts"], [4, 6, 8])
        self.assertEqual(
            [case["exact"]["combinations_checked"] for case in checkpoint["cases"]],
            [6, 15, 28],
        )
        self.assertEqual(
            [case["candidate_count"] for case in checkpoint["cases"]],
            [4, 6, 8],
        )
        for case in checkpoint["cases"]:
            self.assertTrue(case["milp"]["proved_optimal"])
            self.assertTrue(case["milp"]["matches_exact"])
            self.assertEqual(case["milp"]["mip_relative_gap"], 0)
            self.assertAlmostEqual(
                case["exact"]["optimal_objective"],
                case["milp"]["objective_energy"],
                places=8,
            )

        eight = checkpoint["cases"][2]
        self.assertEqual(eight["qubo_binary_variable_count"], 12)
        self.assertEqual(eight["exact"]["feasible_combinations"], 27)
        self.assertEqual(eight["milp"]["binary_variables"], 36)
        self.assertEqual(eight["milp"]["pair_product_auxiliary_variables"], 28)
        self.assertEqual(eight["milp"]["constraint_rows"], 86)
        self.assertIsNone(eight["provenance"]["qaoa_artifact_id"])
        self.assertNotIn("local_qaoa", eight)

        self.assertEqual(
            pilot["status"],
            "partial_qaoa_4_and_6_completed_qaoa_8_cancelled_classical_4_6_8_completed",
        )
        self.assertEqual(
            pilot["qaoa_8_candidate_result"]["status"],
            "cancelled_without_qaoa_result",
        )
        self.assertEqual(
            pilot["qaoa_8_candidate_result"]["workflow_job_conclusion"],
            "cancelled",
        )
        self.assertFalse(pilot["qaoa_8_candidate_result"]["result_artifact_created"])
        self.assertTrue(pilot["qaoa_8_candidate_result"]["classical_checkpoint_available"])

