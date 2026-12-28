from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DataToDiscoveryRegistryContractTests(unittest.TestCase):
    def test_registry_contains_four_new_osdr_studies_without_claiming_results(self):
        path = ROOT / "data/biology/osdr_data_to_discovery_registry.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.assertIn(payload["status"], {
            "metadata_discovery_inventory_pending_api_snapshot",
            "four_study_metadata_verified_bounded_processed_table_subset_downloaded_and_profiled_inference_pending",
        })
        self.assertEqual({x["id"] for x in payload["studies"]}, {"OSD-655", "OSD-780", "OSD-412", "OSD-745"})
        self.assertEqual(payload["study_references_in_existing_registry"], ["OSD-766", "OSD-767"])
        for study in payload["studies"]:
            self.assertTrue(study["official_url"].startswith("https://osdr.nasa.gov/"))
            self.assertTrue(study["interpretation_limits"])
            self.assertEqual(study["inventory_state"], "api_file_inventory_pending")
            self.assertTrue(study["no_results_claimed"])
        self.assertIn("not a Phase 1 proposal", payload["challenge"]["note"])

    def test_metadata_workflow_reuses_fail_closed_osdr_inventory_pipeline(self):
        workflow = (ROOT / ".github/workflows/fetch-osdr-challenge-study-inventory.yml").read_text(encoding="utf-8")
        self.assertIn("scripts/fetch_osdr_metadata.py", workflow)
        self.assertIn("--registry data/biology/osdr_data_to_discovery_registry.json", workflow)
        self.assertIn("--output-dir data/biology/osdr_challenge_api_snapshots", workflow)
        self.assertIn('assert report["status"] == "complete"', workflow)
        self.assertIn("commit_generated_data.sh", workflow)


class ExternalAnalogueReviewQueueContractTests(unittest.TestCase):
    def test_external_catalogue_preserves_license_source_review_and_null_labels(self):
        payload = json.loads((ROOT / "data/validation/external_analogue_reference_catalogue.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["summary"]["imported_record_count"], 16)
        self.assertEqual(payload["summary"]["source_marked_draft_count"], 16)
        self.assertEqual(payload["summary"]["source_marked_verified_count"], 0)
        self.assertEqual(payload["summary"]["independent_labels_created"], 0)
        self.assertEqual(payload["summary"]["verified_field_polygons"], 0)
        self.assertEqual(payload["source"]["license"], "CC BY 4.0")
        self.assertEqual(payload["source"]["source_git_blob_sha1"], "156edd871599cf9ac9c083658d14d034f660e35d")
        for record in payload["records"]:
            self.assertEqual(record["source_review_status"], "Draft")
            self.assertIsNone(record["benchmark_label"])
            self.assertEqual(record["independent_review_status"], "not_started")
            self.assertEqual(record["spatial_footprint_status"] == "published_point_only_not_a_field_polygon", bool(record["source_point_wgs84"]))
            if record["sensitive_site"] or record["coordinate_precision"] == "Region only":
                self.assertIsNone(record["source_point_wgs84"])

    def test_hard_negative_queue_contains_hypotheses_not_labels(self):
        payload = json.loads((ROOT / "data/validation/task_specific_hard_negative_candidates.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["summary"]["candidate_control_count"], 7)
        self.assertEqual(payload["summary"]["independent_negative_labels"], 0)
        self.assertEqual(payload["summary"]["pre_registered_controls"], 0)
        for candidate in payload["candidates"]:
            self.assertIsNone(candidate["review_decision"])
            self.assertIsNone(candidate["benchmark_label"])
            self.assertTrue(candidate["required_review"])
            self.assertTrue(candidate["evidence_urls"])

    def test_reviewer_input_template_has_all_reference_and_control_candidates(self):
        with (ROOT / "data/validation/external_analogue_reviewer_input_template.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 81)
        self.assertTrue(all(not row["review_decision"] for row in rows))
        self.assertTrue(all(not row["second_reviewer_decision"] for row in rows))
        self.assertTrue(all(not row["third_adjudication_decision"] for row in rows))
        self.assertEqual(len({row["candidate_id"] for row in rows}), 81)


    def test_paad_references_are_author_designated_points_not_independent_labels(self):
        payload = json.loads((ROOT / "data/validation/paad_aeolian_reference_candidates.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["summary"]["record_count"], 45)
        self.assertEqual(payload["summary"]["country_count"], 12)
        self.assertEqual(payload["summary"]["independent_review_decisions"], 0)
        self.assertEqual(payload["summary"]["benchmark_labels"], 0)
        self.assertEqual(payload["summary"]["verified_field_polygons"], 0)
        self.assertEqual(payload["source"]["doi"], "10.5066/P9IFVZEX")
        self.assertIn("CC0", payload["source"]["license"])
        for record in payload["records"]:
            self.assertEqual(record["source_status"], "usgs_author_designated_reference_not_independent_adjudication")
            self.assertEqual(record["spatial_footprint_status"], "published_representative_centre_only_no_field_polygon")
            self.assertIsNone(record["benchmark_label"])
            self.assertIsNone(record["reviewer_decision"])
        with (ROOT / "data/validation/external_analogue_reviewer_input_template.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        paad_rows = [row for row in rows if row["proposed_control_role"] == "USGS_PAAD_author_designated_aeolian_reference_pending_independent_review"]
        self.assertEqual(len(paad_rows), 45)
        self.assertTrue(all(not row["review_decision"] for row in paad_rows))

    def test_review_plan_and_issue_template_require_independence_and_spatial_evidence(self):
        plan = (ROOT / "docs/INDEPENDENT_ANALOG_REVIEW_PLAN.md").read_text(encoding="utf-8")
        issue = (ROOT / ".github/ISSUE_TEMPLATE/external-analogue-review.yml").read_text(encoding="utf-8")
        self.assertIn("at least 5 held-out spatial groups", plan)
        self.assertIn("two independent domain reviewers", plan)
        self.assertIn("footprint", plan.lower())
        self.assertIn("conflict", issue.lower())
        self.assertIn("not automatically an accepted benchmark label", issue)
