import unittest

from scripts.build_atfa_external_review_packet import build_packet


class AtfaExternalReviewPacketTests(unittest.TestCase):
    def setUp(self):
        self.source = {
            "schema_version": "2.0",
            "generated_at_utc": "2026-11-29T00:00:00Z",
            "site_count": 1,
            "experiment_tracks": {
                "evaporite_processes": {
                    "label": "Evaporite / playa process science",
                    "what_transfers": "Facies logging.",
                    "breaks": "Earth hydrology differs.",
                    "next_measurement": "Mineralogy.",
                }
            },
            "sites": [{
                "id": "secret_candidate_id",
                "name": "Test playa",
                "country": "Pakistan",
                "region": "Balochistan",
                "mission_targets": ["Mars"],
                "hypothesis": "Bounded test.",
                "source_references": [{"title": "External paper", "url": "https://example.org"}],
                "evidence": {"terrain": {"status": "processed", "source": "Copernicus", "limitation": "Coarse"}},
                "tests": [{
                    "track_id": "evaporite_processes",
                    "track": "Evaporite / playa process science",
                    "transferability": "moderate",
                    "why_this_site": "Test rationale.",
                    "what_can_be_rehearsed": "Facies logging.",
                    "analogy_breaks": "Earth hydrology differs.",
                    "next_measurement": "Mineralogy.",
                }],
            }],
        }

    def test_hides_project_class_and_candidate_id(self):
        packet = build_packet(self.source)
        case = packet["cases"][0]
        self.assertNotIn("secret_candidate_id", str(packet))
        self.assertNotIn("moderate", str(case))
        self.assertNotIn("transferability", case["experiment_track"])
        self.assertTrue(packet["blinding"]["project_assigned_transferability_classes_withheld"])
        self.assertIsNone(case["review"]["judgement"])

    def test_requires_real_external_review_to_change_status(self):
        packet = build_packet(self.source)
        self.assertEqual(packet["status"], "awaiting_external_domain_review")
        self.assertEqual(packet["review_summary"]["reviews_received"], 0)
        self.assertEqual(packet["review_summary"]["cases_with_external_decision"], 0)

    def test_retains_source_evidence_and_scope(self):
        packet = build_packet(self.source)
        case = packet["cases"][0]
        self.assertEqual(case["evidence_context"]["source_references"][0]["title"], "External paper")
        self.assertEqual(case["experiment_track"]["track_id"], "evaporite_processes")
        self.assertTrue(packet["review_scope"]["not_in_scope"])

    def test_counts_all_site_track_cases(self):
        packet = build_packet(self.source)
        self.assertEqual(packet["case_count"], 1)
        self.assertEqual(packet["experiment_track_count"], 1)


if __name__ == "__main__":
    unittest.main()
