import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import import_independent_review_responses as intake
import build_independent_review_agreement as agreement


def make_key():
    return {
        "review_version": intake.CRITERION_VERSION,
        "cases": {
            "AX-M-CASE-01": {
                "target": "mars",
                "candidate_id": "private-candidate-001",
                "spatial_group": "private-geology-block-01",
                "core_terrain_index": 71.25,
            }
        },
    }


def make_review(name="Reviewer One", affiliation="External University", label="positive"):
    return {
        "label": label,
        "criterion_version": intake.CRITERION_VERSION,
        "evidence_refs": ["https://example.org/independent-map"] if label in {"positive", "negative"} else [],
        "reviewer_name": name,
        "reviewer_affiliation": affiliation,
        "reviewer_qualification": "Planetary geomorphology",
        "conflict_of_interest": "None declared; no prior ANALOG-X involvement.",
        "review_date_utc": "2026-12-07T12:00:00Z",
        "confidence_1_to_5": 4,
        "independent_of_analogx_score": True,
        "rationale": "The independent evidence supports this limited review decision.",
        "limitations": ["The map coverage is incomplete."] if label == "insufficient_evidence" else [],
    }


def make_packet(review=None, target="mars"):
    return {
        "schema_version": "1.0.0",
        "review_version": intake.CRITERION_VERSION,
        "cases": [{
            "review_case_id": "AX-M-CASE-01",
            "target": target,
            "independent_review": review or {
                "label": None,
                "criterion_version": intake.CRITERION_VERSION,
                "evidence_refs": [],
                "reviewer_name": None,
                "reviewer_affiliation": None,
                "reviewer_qualification": None,
                "conflict_of_interest": None,
                "review_date_utc": None,
                "confidence_1_to_5": None,
                "independent_of_analogx_score": None,
                "rationale": None,
                "limitations": [],
            },
        }],
    }


class MultiRaterReviewIntakeTests(unittest.TestCase):
    def test_two_reviewers_for_same_case_are_both_archived(self):
        archive, counts = intake.convert_response_packet(
            make_packet(make_review()), make_key(), intake.empty_archive()
        )
        second_packet = make_packet(make_review("Reviewer Two", "Another University", "negative"))
        unanswered = make_packet()["cases"][0]["independent_review"]
        second_packet["cases"].append({
            "review_case_id": "AX-M-CASE-02",
            "target": "mars",
            "independent_review": unanswered,
        })
        key = make_key()
        key["cases"]["AX-M-CASE-02"] = {
            "target": "mars",
            "candidate_id": "private-candidate-002",
            "spatial_group": "private-geology-block-02",
            "core_terrain_index": 60.0,
        }
        archive, second = intake.convert_response_packet(second_packet, key, archive)
        self.assertEqual(len(archive["records"]), 2)
        self.assertEqual(second["unanswered"], 1)
        self.assertEqual(counts["positive"], 1)
        self.assertEqual(second["negative"], 1)
        self.assertEqual({row["decision"] for row in archive["records"]}, {"positive", "negative"})
        self.assertEqual(
            archive["records"][0]["source_packet_sha256"],
            archive["records"][1]["source_packet_sha256"],
        )
        self.assertNotIn("candidate_id", archive["records"][0])
        self.assertNotIn("spatial_group", archive["records"][0])
        self.assertNotIn("core_terrain_index", archive["records"][0])

    def test_conflict_of_interest_declaration_is_required_and_archived(self):
        review = make_review()
        review.pop("conflict_of_interest")
        with self.assertRaisesRegex(ValueError, "conflict_of_interest is required"):
            intake.convert_response_packet(make_packet(review), make_key(), intake.empty_archive())
        archived, _ = intake.convert_response_packet(
            make_packet(make_review()), make_key(), intake.empty_archive()
        )
        self.assertEqual(
            archived["records"][0]["conflict_of_interest"],
            "None declared; no prior ANALOG-X involvement.",
        )

    def test_single_response_packet_cannot_mix_reviewer_identities(self):
        packet = make_packet(make_review())
        packet["cases"].append({
            "review_case_id": "AX-M-CASE-02",
            "target": "mars",
            "independent_review": make_review("Reviewer Two", "Another University", "negative"),
        })
        key = make_key()
        key["cases"]["AX-M-CASE-02"] = {
            "target": "mars",
            "candidate_id": "private-candidate-002",
            "spatial_group": "private-geology-block-02",
            "core_terrain_index": 60.0,
        }
        with self.assertRaisesRegex(ValueError, "one reviewer identity only"):
            intake.convert_response_packet(packet, key, intake.empty_archive())

    def test_new_packet_revision_is_not_compared_as_same_case_version(self):
        packet = make_packet(make_review())
        archive, _ = intake.convert_response_packet(packet, make_key(), intake.empty_archive())
        revised_packet = make_packet(make_review(label="negative"))
        revised_packet["cases"][0]["analysis_support_m"] = 800
        archive, _ = intake.convert_response_packet(revised_packet, make_key(), archive)
        self.assertEqual(len(archive["records"]), 2)
        self.assertNotEqual(
            archive["records"][0]["source_packet_sha256"],
            archive["records"][1]["source_packet_sha256"],
        )
        report = agreement.build_agreement_report(archive)
        self.assertEqual(report["cases_reviewed"], 2)
        self.assertEqual(report["unique_opaque_case_codes"], 1)
        self.assertEqual(report["cases_with_multiple_reviews"], 0)
        self.assertIsNone(report["pairwise_agreement_fraction"])

    def test_inconclusive_and_insufficient_evidence_responses_are_retained(self):
        inconclusive = intake.convert_response_packet(
            make_packet(make_review(label="inconclusive")), make_key(), intake.empty_archive()
        )[0]
        insufficient = intake.convert_response_packet(
            make_packet(make_review(label="insufficient_evidence")), make_key(), intake.empty_archive()
        )[0]
        self.assertEqual(inconclusive["records"][0]["decision"], "inconclusive")
        self.assertEqual(insufficient["records"][0]["decision"], "insufficient_evidence")

    def test_unanswered_placeholder_is_skipped(self):
        archive, counts = intake.convert_response_packet(make_packet(), make_key(), intake.empty_archive())
        self.assertEqual(archive["records"], [])
        self.assertEqual(counts["unanswered"], 1)

    def test_same_reviewer_cannot_overwrite_their_case_response(self):
        archive, _ = intake.convert_response_packet(
            make_packet(make_review()), make_key(), intake.empty_archive()
        )
        with self.assertRaisesRegex(ValueError, "already has a response"):
            intake.convert_response_packet(
                make_packet(make_review(label="negative")), make_key(), archive
            )

    def test_positive_or_negative_requires_independent_evidence(self):
        review = make_review()
        review["evidence_refs"] = []
        with self.assertRaisesRegex(ValueError, "require independent evidence"):
            intake.convert_response_packet(make_packet(review), make_key(), intake.empty_archive())

    def test_insufficient_evidence_requires_reason(self):
        review = make_review(label="insufficient_evidence")
        review["limitations"] = []
        with self.assertRaisesRegex(ValueError, "requires a reason"):
            intake.convert_response_packet(make_packet(review), make_key(), intake.empty_archive())

    def test_non_utc_timestamp_is_rejected(self):
        review = make_review()
        review["review_date_utc"] = "2026-12-07T17:00:00+05:00"
        with self.assertRaisesRegex(ValueError, "explicit ISO-8601 UTC"):
            intake.convert_response_packet(make_packet(review), make_key(), intake.empty_archive())

    def test_packet_target_must_match_private_key(self):
        with self.assertRaisesRegex(ValueError, "target does not match"):
            intake.convert_response_packet(make_packet(make_review(), "moon"), make_key(), intake.empty_archive())

    def test_partial_unlabelled_response_is_not_silently_skipped(self):
        review = make_packet()["cases"][0]["independent_review"]
        review["reviewer_name"] = "A reviewer"
        with self.assertRaisesRegex(ValueError, "incomplete response"):
            intake.convert_response_packet(make_packet(review), make_key(), intake.empty_archive())

    def test_agreement_report_retains_disagreement_without_exposing_personal_data(self):
        archive, _ = intake.convert_response_packet(
            make_packet(make_review()), make_key(), intake.empty_archive()
        )
        archive, _ = intake.convert_response_packet(
            make_packet(make_review("Reviewer Two", "Another University", "negative")),
            make_key(),
            archive,
        )
        report = agreement.build_agreement_report(archive)
        self.assertEqual(report["status"], "descriptive_agreement_only")
        self.assertEqual(report["cases_with_multiple_reviews"], 1)
        self.assertEqual(report["discordant_cases"], 1)
        self.assertEqual(report["pair_count"], 1)
        self.assertEqual(report["agreeing_pairs"], 0)
        self.assertEqual(report["pairwise_agreement_fraction"], 0.0)
        rendered = str(report).lower()
        for private_value in ("reviewer one", "reviewer two", "external university", "another university", "none declared; no prior analog-x involvement.", "the independent evidence supports this limited review decision.", "https://example.org/independent-map", "candidate_id", "core_terrain_index"):
            self.assertNotIn(private_value.lower(), rendered)
        self.assertIsNone(report["roc_auc"])
        self.assertEqual(report["label_promotion"], "none")

    def test_private_packet_key_and_archive_paths_must_be_outside_repository(self):
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            intake.require_private_input_outside_repo(ROOT / "reviewer-response.json", "Reviewer response packet")
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            intake.require_private_input_outside_repo(ROOT / "private-key.json", "Owner-private case key")
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            agreement.require_private_archive_outside_repo(ROOT / "private-archive.json")
        outside = Path.home() / ".analogx-private" / "reviewer-response.json"
        self.assertEqual(intake.require_private_input_outside_repo(outside, "Reviewer response packet"), outside.resolve())
        self.assertEqual(agreement.require_private_archive_outside_repo(outside), outside.resolve())

    def test_failed_packet_conversion_does_not_mutate_the_existing_archive(self):
        packet = make_packet(make_review())
        second_review = make_review("Reviewer Two", "Another University", "negative")
        second_review.pop("conflict_of_interest")
        packet["cases"].append({
            "review_case_id": "AX-M-CASE-02",
            "target": "mars",
            "independent_review": second_review,
        })
        key = make_key()
        key["cases"]["AX-M-CASE-02"] = {
            "target": "mars",
            "candidate_id": "private-candidate-002",
            "spatial_group": "private-geology-block-02",
            "core_terrain_index": 60.0,
        }
        original = intake.empty_archive()
        with self.assertRaisesRegex(ValueError, "conflict_of_interest is required"):
            intake.convert_response_packet(packet, key, original)
        self.assertEqual(original["records"], [])

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits are not portable")
    def test_private_archive_write_is_owner_only_and_round_trips(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / ".analogx-private" / "review-responses.json"
            archive = intake.empty_archive()
            archive["records"] = [{
                "review_case_id": "AX-M-CASE-01",
                "reviewer_identity_sha256": "a" * 64,
                "decision": "positive",
            }]
            intake.write_private_archive(target, archive)
            self.assertEqual(stat.S_IMODE(target.parent.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), archive)

    def test_unanimous_reviews_are_described_as_agreement_not_ground_truth(self):
        archive, _ = intake.convert_response_packet(
            make_packet(make_review()), make_key(), intake.empty_archive()
        )
        archive, _ = intake.convert_response_packet(
            make_packet(make_review("Reviewer Two", "Another University", "positive")),
            make_key(),
            archive,
        )
        report = agreement.build_agreement_report(archive)
        self.assertEqual(report["unanimous_cases"], 1)
        self.assertEqual(report["discordant_cases"], 0)
        self.assertEqual(report["pairwise_agreement_fraction"], 1.0)
        self.assertIn("not ground truth", report["interpretation"])


if __name__ == "__main__":
    unittest.main()
