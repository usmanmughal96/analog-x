import json
import unittest
from pathlib import Path

from scripts.audit_candidate_feature_correlations import (
    average_ranks,
    build_report as build_candidate_feature_correlation_report,
    spearman_pair,
)

ROOT = Path(__file__).resolve().parents[1]


class ResearchImpactContractTests(unittest.TestCase):
    def test_impact_ledger_separates_global_source_reach_from_downstream_adoption(self):
        payload = json.loads((ROOT / "data/impact/research_impact_evidence.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["research_maturity"]["current_level"], "R2")
        self.assertIn("not NASA Technology Readiness Level", payload["research_maturity"]["rubric"])
        footprint = payload["demonstrated_global_research_footprint"]
        self.assertEqual(footprint["global_land_tiles_processed"], 26475)
        self.assertEqual(footprint["terrain_windows_evaluated"], 5852396)
        self.assertEqual(footprint["paad_reference_centres"], 45)
        self.assertEqual(footprint["paad_country_count"], 12)
        impact = payload["downstream_worldwide_impact"]
        self.assertEqual(impact["status"], "not_yet_verified")
        self.assertEqual(impact["verified_external_research_groups"], 0)
        self.assertEqual(impact["independently_reproduced_results"], 0)
        self.assertEqual(impact["scholarly_citations_of_analog_x"], 0)
        self.assertEqual(payload["project_validation_gates"]["pakistan_project_owned_field_observations"], 0)
        self.assertEqual(payload["project_validation_gates"]["returned_blind_terrain_decisions"], 0)
        self.assertEqual(payload["demonstrated_global_research_footprint"]["antarctic_usap_dataset_references"], 6)
        self.assertEqual(payload["demonstrated_global_research_footprint"]["additional_2026_usgs_aeolian_references"], 2)
        self.assertEqual(payload["downstream_worldwide_impact"]["verified_impact_records"], [])
        provenance = footprint["provenance_graph"]
        source_registry = json.loads((ROOT / "data/source_registry.json").read_text(encoding="utf-8"))
        self.assertEqual(provenance["registered_sources"], len(source_registry["sources"]))
        self.assertEqual(provenance["registered_sources"], 67)
        self.assertEqual(provenance["unique_artifact_paths"], 140)
        self.assertEqual(provenance["declared_artifact_links"], 202)
        self.assertEqual(provenance["present_artifact_paths"], 140)
        self.assertEqual(provenance["missing_artifact_paths"], 0)
        meda = footprint["meda_catalogue_pipeline"]
        self.assertEqual(meda["pds_collection_version"], "17.0")
        self.assertTrue(meda["inventory_downloaded"])
        self.assertEqual(meda["product_lids_recorded"], 11429)
        self.assertEqual(meda["distinct_sols_recorded"], 1862)
        self.assertEqual(meda["sols_recorded"], 1862)
        self.assertEqual(meda["product_lids_by_family"]["wind"], 265)
        self.assertEqual(meda["sensor_measurement_rows_decoded"], 0)
        snapshot = json.loads((ROOT / "data/planetary/meda_catalog_inventory_snapshot_2026-12-25.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["retrieval"]["unique_product_lids"], 11429)
        self.assertEqual(snapshot["retrieval"]["distinct_sols"], 1862)
        self.assertEqual(snapshot["science_payload"]["measurement_rows_decoded"], 0)
        schema = json.loads((ROOT / "data/impact/impact_event_schema.json").read_text(encoding="utf-8"))
        self.assertIn("third_party_reproduction", schema["properties"]["event_type"]["enum"])
        self.assertIn("independently_confirmed", schema["properties"]["verification_state"]["enum"])
        self.assertIn("personal email addresses", schema["privacy_policy"])

    def test_public_dashboard_does_not_claim_worldwide_adoption(self):
        html = (ROOT / "research-impact.html").read_text(encoding="utf-8").lower()
        self.assertIn("r2", html)
        self.assertIn("worldwide impact is not yet verified", html)
        self.assertIn("no auditable record", html)
        self.assertIn("researcher onboarding", html)
        service_worker = (ROOT / "service-worker.js").read_text(encoding="utf-8")
        self.assertIn("analogx-offline-v54", service_worker)
        self.assertIn('"./research-impact.html"', service_worker)
        index_page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="./research-impact.html"', index_page)
        self.assertIn("140/140", html)
        self.assertIn("67", html)
        self.assertIn("11,429 · 1,862", html)
        self.assertIn("67 · 140/140", html)
        self.assertIn("166,248", html)
        self.assertIn("6,646 / 5,691", html)
        self.assertIn("16 / 16 · 3 / 4", html)
        self.assertIn("calibrated collection is not claimed as decoded", html)
        self.assertNotIn("impact proven worldwide", html)
        self.assertNotIn("nasa endorsed", html)


    def test_candidate_feature_correlation_audit_rebuilds_and_discloses_shortlist_scope(self):
        source = ROOT / "data/global_discovery/global_discovery.json"
        report_path = ROOT / "data/validation/candidate_feature_correlation_audit.json"
        committed = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(build_candidate_feature_correlation_report(source), committed)
        self.assertEqual(committed["targets"]["moon"]["shortlist_window_count"], 1200)
        self.assertEqual(committed["targets"]["mars"]["shortlist_window_count"], 1200)
        self.assertEqual(committed["targets"]["moon"]["maximum_absolute_spearman_rho"], 0.478)
        self.assertEqual(committed["targets"]["mars"]["maximum_absolute_spearman_rho"], 0.54)
        self.assertEqual(committed["targets"]["moon"]["pairs_at_or_above_review_threshold"], [])
        self.assertEqual(committed["targets"]["mars"]["pairs_at_or_above_review_threshold"], [])
        self.assertEqual(
            committed["targets"]["mars"]["constant_features"],
            [{"feature": "slope_over_20_deg_pct", "value": 0.0}],
        )
        self.assertIn("not all 5,852,396", committed["method"]["sample"])
        self.assertIn("does not modify candidate scores", committed["method"]["usage"])

    def test_candidate_feature_correlation_helpers_handle_ties_missing_and_constants(self):
        self.assertEqual(average_ranks([10, 10, 20, 30]), [1.5, 1.5, 3.0, 4.0])
        result = spearman_pair([1, 2, None, 4, 5], [5, 4, 3, 2, 1])
        self.assertEqual(result["complete_pair_count"], 4)
        self.assertEqual(result["spearman_rho"], -1.0)
        constant = spearman_pair([1, 1, 1, 1], [1, 2, 3, 4])
        self.assertIsNone(constant["spearman_rho"])
        self.assertEqual(constant["status"], "constant_feature_or_zero_rank_variance")

    def test_readme_and_demo_publish_the_same_impact_boundaries(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        demo = (ROOT / "demo.html").read_text(encoding="utf-8")
        self.assertIn("Research maturity and worldwide reach", readme)
        self.assertIn("Worldwide downstream impact is not yet verified", readme)
        self.assertIn("research-impact.html", readme)
        slides = [part.split("</section>", 1)[0] for part in demo.split('<section class="slide')[1:]]
        self.assertEqual(len(slides), 7)
        self.assertIn("RESEARCH IMPACT", slides[6])
        self.assertIn("Worldwide downstream adoption is not yet verified", slides[6])
        self.assertIn("catalogue audit records 11,429 product IDs across 1,862 sols", slides[6])
        self.assertIn("166,248 rows across SOL 661, 1322 and 1979", slides[6])
        self.assertIn("6,646 search records / 5,691 unique scene IDs", slides[6])
        self.assertIn("16 distinct DJF/MAM/JJA/SON granules", slides[6])
        self.assertIn("NASADEM vs Copernicus GLO-30", slides[6])


if __name__ == "__main__":
    unittest.main()
