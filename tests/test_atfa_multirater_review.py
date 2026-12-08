import copy
import os
import stat
import tempfile
import unittest
from pathlib import Path

from scripts.import_atfa_review_responses import convert_response_packet, empty_archive, require_private_path_outside_repo, write_private_archive
from scripts.validate_atfa_review_return import packet_version
from scripts.build_atfa_review_agreement import build_agreement_report


def make_packet():
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": "2026-12-08T10:00:00Z",
        "cases": [
            {"case_id": "ATFA-001", "site": {"name": "Chagai"}, "track": "evaporite"},
            {"case_id": "ATFA-002", "site": {"name": "Hispar"}, "track": "cryosphere"},
        ],
    }


def make_case(case_id="ATFA-001", judgement="accept_with_scope"):
    return {
        "case_id": case_id,
        "judgement": judgement,
        "recommended_class": "moderate" if judgement == "accept_with_scope" else None,
        "confidence_1_to_5": 4,
        "rationale": "This narrow assessment identifies the field method and clearly states its transfer boundaries.",
        "independent_sources": [{"reference": "https://doi.org/10.0000/example", "supports": "This source documents the process-specific field method and its limits."}],
        "missing_evidence": ["Independent mineralogy remains unavailable."],
        "recommended_rule_changes": ["Keep the claim restricted to the named field method."],
        "reviewer_attestation": True,
    }


def make_submission(packet, name="Reviewer One", affiliation="External University", judgement="accept_with_scope", cases=None):
    return {
        "schema_version": "1.1.0",
        "packet_version": packet_version(packet),
        "reviewer": {
            "name": name,
            "affiliation": affiliation,
            "domain_qualification": "Planetary geomorphology and field-process research.",
            "review_date_utc": "2026-12-08T12:00:00Z",
            "has_conflict_of_interest": False,
            "conflict_details": "",
            "independent_reviewer_attestation": True,
            "data_handling_acknowledgement": True,
        },
        "case_reviews": cases if cases is not None else [make_case(judgement=judgement)],
    }


class AtfaMultiRaterReviewTests(unittest.TestCase):
    def test_two_reviewers_on_same_case_preserve_disagreement(self):
        packet = make_packet()
        first, _ = convert_response_packet(packet, make_submission(packet), empty_archive())
        second = make_submission(packet, "Reviewer Two", "Another University", "reject_transfer_claim", [make_case(judgement="reject_transfer_claim")])
        archive, counts = convert_response_packet(packet, second, first)
        report = build_agreement_report(archive)
        self.assertEqual(len(archive["records"]), 2)
        self.assertEqual(counts["reject_transfer_claim"], 1)
        self.assertEqual(report["cases_with_multiple_reviews"], 1)
        self.assertEqual(report["discordant_cases"], 1)
        self.assertEqual(report["pairwise_agreement_fraction"], 0.0)
        self.assertIsNone(report["roc_auc"])
        self.assertEqual(report["label_promotion"], "none")

    def test_unanimous_reviews_are_descriptive_not_consensus(self):
        packet = make_packet()
        archive, _ = convert_response_packet(packet, make_submission(packet), empty_archive())
        archive, _ = convert_response_packet(packet, make_submission(packet, "Reviewer Two", "Another University"), archive)
        report = build_agreement_report(archive)
        self.assertEqual(report["unanimous_cases"], 1)
        self.assertEqual(report["pairwise_agreement_fraction"], 1.0)
        self.assertIn("not", report["interpretation"].lower())
        self.assertIsNone(report["transferability_accuracy"])

    def test_duplicate_reviewer_case_packet_revision_is_rejected(self):
        packet = make_packet()
        archive, _ = convert_response_packet(packet, make_submission(packet), empty_archive())
        with self.assertRaisesRegex(ValueError, "already has a response"):
            convert_response_packet(packet, make_submission(packet), archive)

    def test_packet_revision_is_separated_from_old_decisions(self):
        packet = make_packet()
        archive, _ = convert_response_packet(packet, make_submission(packet), empty_archive())
        revised = copy.deepcopy(packet)
        revised["cases"][0]["site"]["name"] = "Updated study area"
        archive, _ = convert_response_packet(revised, make_submission(revised, cases=[make_case(judgement="revise_rule")]), archive)
        report = build_agreement_report(archive)
        self.assertEqual(len(report["packet_versions"]), 2)
        self.assertEqual(report["cases_with_multiple_reviews"], 0)

    def test_incomplete_submission_does_not_mutate_existing_archive(self):
        packet = make_packet()
        archive, _ = convert_response_packet(packet, make_submission(packet), empty_archive())
        original = copy.deepcopy(archive)
        invalid = make_submission(packet, "Reviewer Two", "Another University")
        invalid["case_reviews"][0]["independent_sources"] = []
        with self.assertRaisesRegex(ValueError, "Invalid ATFA reviewer response"):
            convert_response_packet(packet, invalid, archive)
        self.assertEqual(archive, original)

    def test_agreement_report_excludes_personal_data_and_sources(self):
        packet = make_packet()
        archive, _ = convert_response_packet(packet, make_submission(packet), empty_archive())
        report_text = str(build_agreement_report(archive))
        for secret in ("Reviewer One", "External University", "Planetary geomorphology", "https://doi.org", "reviewer_identity_sha256"):
            self.assertNotIn(secret, report_text)
        self.assertIn("ATFA-001", report_text)

    def test_private_path_cannot_point_inside_repository(self):
        root = Path(__file__).resolve().parents[1]
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            require_private_path_outside_repo(root / "private-atfa-archive.json", "Private ATFA archive")

    def test_private_archive_write_is_owner_only_on_posix(self):
        with tempfile.TemporaryDirectory() as directory:
            private_dir = Path(directory) / ".analogx-private"
            private_dir.mkdir(mode=0o700)
            archive_path = private_dir / "atfa-review-responses.json"
            write_private_archive(archive_path, empty_archive())
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(private_dir.stat().st_mode), 0o700)
                self.assertEqual(stat.S_IMODE(archive_path.stat().st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
