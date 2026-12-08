import unittest

from scripts.validate_atfa_review_return import validate_return, packet_version


class AtfaReviewReturnValidatorTests(unittest.TestCase):
    def setUp(self):
        self.packet = {
            "schema_version": "1.0.0",
            "generated_at_utc": "2026-12-08T10:00:00Z",
            "cases": [
                {"case_id": "ATFA-001", "site": {"name": "Chagai"}, "track": "evaporite"},
                {"case_id": "ATFA-002", "site": {"name": "Hispar"}, "track": "cryosphere"},
            ],
        }
        self.response = {
            "schema_version": "1.1.0",
            "packet_version": packet_version(self.packet),
            "reviewer": {
                "name": "Reviewer A",
                "affiliation": "Independent University",
                "domain_qualification": "Planetary geomorphology and remote sensing research.",
                "review_date_utc": "2026-12-08T10:00:00Z",
                "has_conflict_of_interest": False,
                "conflict_details": "",
                "independent_reviewer_attestation": True,
                "data_handling_acknowledgement": True,
            },
            "case_reviews": [{
                "case_id": "ATFA-001",
                "judgement": "accept_with_scope",
                "recommended_class": "moderate",
                "confidence_1_to_5": 4,
                "rationale": "This bounded review supports the stated field rehearsal method within the listed environmental limitations.",
                "independent_sources": [{
                    "reference": "https://doi.org/10.0000/example",
                    "supports": "The source supports the process-specific field method and relevant limits.",
                }],
                "missing_evidence": ["Field mineralogy remains absent."],
                "recommended_rule_changes": ["Retain the explicit hydrology limitation."],
                "reviewer_attestation": True,
            }],
        }

    def test_valid_review_requires_exact_packet_version_and_notice_acknowledgement(self):
        report = validate_return(self.packet, self.response)
        self.assertEqual(report["status"], "valid_return")
        self.assertTrue(report["packet_version_verified"])
        self.assertEqual(report["reviewed_case_count"], 1)
        self.assertEqual(report["unreviewed_case_count"], 1)
        self.assertEqual(report["decision_counts"], {"accept_with_scope": 1})

    def test_stale_packet_fingerprint_is_rejected(self):
        response = dict(self.response)
        response["packet_version"] = "sha256:" + "0" * 64
        report = validate_return(self.packet, response)
        self.assertEqual(report["status"], "invalid_return")
        self.assertTrue(any("exact issued packet SHA-256" in error for error in report["errors"]))

    def test_missing_data_handling_acknowledgement_is_rejected(self):
        response = {**self.response, "reviewer": {**self.response["reviewer"], "data_handling_acknowledgement": False}}
        report = validate_return(self.packet, response)
        self.assertEqual(report["status"], "invalid_return")
        self.assertTrue(any("data-handling notice" in error for error in report["errors"]))

    def test_unknown_case_and_duplicate_case_are_rejected(self):
        response = {
            **self.response,
            "case_reviews": [
                dict(self.response["case_reviews"][0]),
                dict(self.response["case_reviews"][0]),
                {**self.response["case_reviews"][0], "case_id": "ATFA-999"},
            ],
        }
        report = validate_return(self.packet, response)
        self.assertEqual(report["status"], "invalid_return")
        self.assertTrue(any("duplicated" in error for error in report["errors"]))
        self.assertTrue(any("not present" in error for error in report["errors"]))

    def test_missing_independent_sources_and_attestation_are_rejected(self):
        response = {
            **self.response,
            "case_reviews": [{
                **self.response["case_reviews"][0],
                "independent_sources": [],
                "reviewer_attestation": False,
            }],
        }
        report = validate_return(self.packet, response)
        self.assertEqual(report["status"], "invalid_return")
        self.assertTrue(any("independent_sources" in error for error in report["errors"]))
        self.assertTrue(any("reviewer_attestation" in error for error in report["errors"]))

    def test_conflict_requires_details_and_insufficient_evidence_cannot_be_high(self):
        response = {
            **self.response,
            "reviewer": {
                **self.response["reviewer"],
                "has_conflict_of_interest": True,
                "conflict_details": "",
            },
            "case_reviews": [{
                **self.response["case_reviews"][0],
                "judgement": "insufficient_evidence",
                "recommended_class": "high",
            }],
        }
        report = validate_return(self.packet, response)
        self.assertEqual(report["status"], "invalid_return")
        self.assertTrue(any("conflict_details" in error for error in report["errors"]))
        self.assertTrue(any("insufficient_evidence" in error for error in report["errors"]))

    def test_high_class_requires_accept_with_scope_and_two_distinct_sources(self):
        response = {
            **self.response,
            "case_reviews": [{
                **self.response["case_reviews"][0],
                "recommended_class": "high",
            }],
        }
        report = validate_return(self.packet, response)
        self.assertEqual(report["status"], "invalid_return")
        self.assertTrue(any("two distinct" in error for error in report["errors"]))
        response["case_reviews"][0]["independent_sources"] += [
            {"reference": "https://example.org/second", "supports": "This second independent source supports the narrow claim."}
        ]
        report = validate_return(self.packet, response)
        self.assertEqual(report["status"], "valid_return")

    def test_repeated_identical_source_does_not_satisfy_high_class_gate(self):
        response = {
            **self.response,
            "case_reviews": [{
                **self.response["case_reviews"][0],
                "recommended_class": "high",
                "independent_sources": self.response["case_reviews"][0]["independent_sources"] * 2,
            }],
        }
        report = validate_return(self.packet, response)
        self.assertEqual(report["status"], "invalid_return")
        self.assertTrue(any("two distinct" in error for error in report["errors"]))
    def test_reviewer_timestamp_must_be_explicit_utc(self):
        response = {
            **self.response,
            "reviewer": {**self.response["reviewer"], "review_date_utc": "2026-12-08T15:00:00+05:00"},
        }
        report = validate_return(self.packet, response)
        self.assertEqual(report["status"], "invalid_return")
        self.assertTrue(any("normalized to UTC" in error for error in report["errors"]))


if __name__ == "__main__":
    unittest.main()
