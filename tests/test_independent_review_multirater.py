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
import build_independent_review_pack as packet_builder
from independent_review_packet_utils import reviewer_visible_case_fingerprint


def make_key(packet=None):
    packet = packet or make_packet()
    private_cases = {}
    for index, case in enumerate(packet["cases"], start=1):
        private_cases[case["review_case_id"]] = {
            "target": case["target"],
            "candidate_id": f"private-candidate-{index:03d}",
            "spatial_group": f"private-geology-block-{index:02d}",
            "core_terrain_index": 71.25 - (index - 1) * 5.0,
            "source_packet_sha256": reviewer_visible_case_fingerprint(packet, case),
        }
    return {"review_version": intake.CRITERION_VERSION, "cases": private_cases}


def make_review(name="Reviewer One", affiliation="External University", label="positive"):
    return {
        "label": label,
        "criterion_version": intake.CRITERION_VERSION,
        "evidence_refs": ["https://example.org/independent-map"] if label in {"positive", "negative"} else [],
        "reviewer_name": name,
        "reviewer_affiliation": affiliation,
        "reviewer_qualification": "Planetary geomorphology",
        "conflict_of_interest": "None declared; no prior ANALOG-X involvement.",
        "data_handling_acknowledgement": True,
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
                "data_handling_acknowledgement": None,
                "review_date_utc": None,
                "confidence_1_to_5": None,
                "independent_of_analogx_score": None,
                "rationale": None,
                "limitations": [],
            },
        }],
    }


class MultiRaterReviewIntakeTests(unittest.TestCase):
    def test_case_fingerprint_ignores_response_but_tracks_visible_case_revision(self):
        packet = make_packet()
        original_case = packet["cases"][0]
        fingerprint = reviewer_visible_case_fingerprint(packet, original_case)
        response_changed = json.loads(json.dumps(packet))
        response_changed["cases"][0]["independent_review"] = make_review()
        self.assertEqual(
            fingerprint,
            reviewer_visible_case_fingerprint(response_changed, response_changed["cases"][0]),
        )
        visible_change = json.loads(json.dumps(packet))
        visible_change["cases"][0]["analysis_support_m"] = 800
        self.assertNotEqual(
            fingerprint,
            reviewer_visible_case_fingerprint(visible_change, visible_change["cases"][0]),
        )

    def test_private_key_fixture_uses_case_fingerprints_and_conflict_gate(self):
        packet = make_packet()
        private = make_key(packet)
        self.assertEqual(
            private["cases"]["AX-M-CASE-01"]["source_packet_sha256"],
            reviewer_visible_case_fingerprint(packet, packet["cases"][0]),
        )
        self.assertIn("conflict_of_interest", packet["cases"][0]["independent_review"])
        self.assertIsNone(packet["cases"][0]["independent_review"]["conflict_of_interest"])

    def test_real_blind_packet_builder_fingerprints_every_private_case(self):
        targets = {}
        for target in ("moon", "mars"):
            rows = []
            for rank in range(1, 1201):
                index = rank - 1
                rows.append({
                    "id": f"{target}-candidate-{rank:04d}",
                    "tile_id": f"{target}-tile-{rank:04d}",
                    "latitude": -85.0 + (index % 18) * 10.0,
                    "longitude": -175.0 + ((index // 18) % 36) * 10.0,
                    "shortlist_rank": rank,
                    "core_terrain_index": 100.0 - rank / 100.0,
                    "secondary_diagnostic_index": 50.0 + rank / 100.0,
                    "window_footprint_km": 5.55,
                    "analysis_support_m": 925,
                })
            targets[target] = {"candidate_windows": rows}
        global_data = {
            "schema_version": "1.1.0",
            "status": "complete",
            "generated_at_utc": "2026-12-07T00:00:00Z",
            "ranking_contract": {
                "ranking_ready": True,
                "primary_feature_family": "core",
                "consensus_score": False,
            },
            "completion_contract": {
                "tile_failures": 0,
                "tiles_processed": 26475,
                "global_land_tile_inventory_total": 26475,
                "candidate_windows_evaluated": 5852396,
            },
            "targets": targets,
        }
        _, packet, private_key = packet_builder.build_outputs(global_data, blind_salt="a" * 64)
        self.assertEqual(len(packet["cases"]), 96)
        self.assertEqual(len(private_key["cases"]), 96)
        for case in packet["cases"]:
            self.assertEqual(
                private_key["cases"][case["review_case_id"]]["source_packet_sha256"],
                reviewer_visible_case_fingerprint(packet, case),
            )
            self.assertIn("conflict_of_interest", case["independent_review"])
            self.assertNotIn("candidate_id", case)

    def test_private_key_path_guard_rejects_repository_paths(self):
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            packet_builder.resolve_private_key_output(ROOT / "private-review-key.json")

    def test_private_key_replacement_backs_up_previous_version(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / ".analogx-private" / "case-key.json"
            target.parent.mkdir(mode=0o700)
            old_key = {"blind_case_id_salt": "a" * 64, "version": 1}
            packet_builder.write_versioned_private_key(target, old_key)
            original = target.read_bytes()
            new_key = {"blind_case_id_salt": "a" * 64, "version": 2}
            backup = packet_builder.write_versioned_private_key(target, new_key)
            self.assertIsNotNone(backup)
            self.assertEqual(backup.read_bytes(), original)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["version"], 2)
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
                self.assertEqual(stat.S_IMODE(backup.stat().st_mode), 0o600)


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
        key = make_key(second_packet)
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

    def test_data_handling_acknowledgement_is_required_and_archived(self):
        review = make_review()
        review.pop("data_handling_acknowledgement")
        with self.assertRaisesRegex(ValueError, "data-handling notice"):
            intake.convert_response_packet(make_packet(review), make_key(), intake.empty_archive())
        archived, _ = intake.convert_response_packet(
            make_packet(make_review()), make_key(), intake.empty_archive()
        )
        self.assertIs(archived["records"][0]["data_handling_acknowledgement"], True)

    def test_single_response_packet_cannot_mix_reviewer_identities(self):
        packet = make_packet(make_review())
        packet["cases"].append({
            "review_case_id": "AX-M-CASE-02",
            "target": "mars",
            "independent_review": make_review("Reviewer Two", "Another University", "negative"),
        })
        key = make_key(packet)
        with self.assertRaisesRegex(ValueError, "one reviewer identity only"):
            intake.convert_response_packet(packet, key, intake.empty_archive())

    def test_new_packet_revision_is_not_compared_as_same_case_version(self):
        packet = make_packet(make_review())
        archive, _ = intake.convert_response_packet(packet, make_key(packet), intake.empty_archive())
        revised_packet = make_packet(make_review(label="negative"))
        revised_packet["cases"][0]["analysis_support_m"] = 800
        archive, _ = intake.convert_response_packet(revised_packet, make_key(revised_packet), archive)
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
        key = make_key(packet)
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

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits are not portable")
    def test_shared_directory_permissions_are_rejected_without_chmod(self):
        with tempfile.TemporaryDirectory() as directory:
            shared = Path(directory) / "existing-shared"
            shared.mkdir(mode=0o755)
            os.chmod(shared, 0o755)
            with self.assertRaisesRegex(PermissionError, "Existing permissions were not changed"):
                intake.ensure_private_directory(shared)
            self.assertEqual(stat.S_IMODE(shared.stat().st_mode), 0o755)

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits are not portable")
    def test_private_file_and_parent_directory_must_both_be_owner_only(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / ".analogx-private"
            folder.mkdir(mode=0o700)
            os.chmod(folder, 0o700)
            target = folder / "reviewer-response.json"
            target.write_text("{}", encoding="utf-8")
            os.chmod(target, 0o644)
            with self.assertRaisesRegex(PermissionError, "chmod 600"):
                intake.require_owner_only_file(target, "Reviewer response packet")
            os.chmod(target, 0o600)
            self.assertEqual(intake.require_owner_only_file(target, "Reviewer response packet"), target.resolve())
            os.chmod(folder, 0o755)
            with self.assertRaisesRegex(PermissionError, "chmod 700"):
                intake.require_owner_only_file(target, "Reviewer response packet")

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits are not portable")
    def test_archive_writer_refuses_to_change_existing_shared_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            shared = Path(directory) / "shared"
            shared.mkdir(mode=0o755)
            os.chmod(shared, 0o755)
            target = shared / "archive.json"
            with self.assertRaises(PermissionError):
                intake.write_private_archive(target, intake.empty_archive())
            self.assertFalse(target.exists())
            self.assertEqual(stat.S_IMODE(shared.stat().st_mode), 0o755)


if __name__ == "__main__":
    unittest.main()
