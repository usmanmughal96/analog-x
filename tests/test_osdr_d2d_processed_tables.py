import unittest
from pathlib import Path
import tempfile

from scripts.download_osdr_d2d_tables import (
    ALLOWLIST, MAX_FILE_SIZE, MAX_TOTAL_BYTES, _payload_hint,
    annotate_content_duplicates,
)
from scripts.profile_osdr_d2d_tables import (
    build_content_identity, identifier_like, normalise_headers, profile_csv,
)


class D2DDownloadPolicyTests(unittest.TestCase):
    def test_allowlist_is_limited_to_processed_csvs_and_keeps_study_blocks(self):
        self.assertEqual(set(ALLOWLIST), {"OSD-655", "OSD-780", "OSD-745"})
        names = {name for items in ALLOWLIST.values() for name in items}
        self.assertEqual(len(names), 25)
        self.assertTrue(all(name.lower().endswith(".csv") for name in names))
        self.assertNotIn("OSD-412", ALLOWLIST)

    def test_download_budgets_are_bounded(self):
        self.assertLessEqual(MAX_FILE_SIZE, 100_000)
        self.assertLessEqual(MAX_TOTAL_BYTES, 200_000)

    def test_payload_hint_does_not_guess_when_not_in_filename(self):
        self.assertEqual(_payload_hint("LSDS-109_table_VEG-01A.csv"), "VEG-01A")
        self.assertIn("not_identified", _payload_hint("OSD-655_dictionary.csv"))

    def test_identifier_like_headers_are_only_hints(self):
        self.assertTrue(identifier_like("Sample_ID"))
        self.assertTrue(identifier_like("Harvest"))
        self.assertFalse(identifier_like("Phenolic_mg_g"))

    def test_downloader_rechecks_verified_inventory_and_checksums(self):
        from scripts.download_osdr_d2d_tables import load_file_records
        snapshot = Path(__file__).resolve().parents[1] / "data/biology/osdr_challenge_api_snapshots/OSD-655.json"
        self.assertTrue(snapshot.is_file())
        records, provenance = load_file_records("OSD-655")
        self.assertEqual(len(records), 22)
        self.assertTrue(provenance["metadata_response_sha256"])
        self.assertTrue(all(provenance["file_inventory_page_sha256"]))

    def test_profile_does_not_treat_header_match_as_join(self):
        from scripts.profile_osdr_d2d_tables import build_profile
        import inspect
        source = inspect.getsource(build_profile)
        self.assertIn("potential_shared_header_names", source)
        self.assertIn("Matching header names are only candidate metadata keys", source)
        self.assertIn("No sample join is performed", source)

    def test_normalise_headers_names_blank_and_duplicate_columns(self):
        headers, audit = normalise_headers(["Sample_ID", "", "Value", "Value"])
        self.assertEqual(headers, ["Sample_ID", "__unnamed_column_2", "Value", "Value__duplicate_2"])
        self.assertEqual(len(audit), 2)

    def test_profile_counts_nonblank_records_separately_from_physical_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blank_rows.csv"
            path.write_bytes(
                b"Sample_ID,,Value\r\n"
                b"S1,,1.5\r\n"
                b",,,\r\n"
                b"S2,,\r\n"
                b"\r\n"
            )
            profile = profile_csv(path)
            self.assertEqual(profile["physical_data_row_count"], 4)
            self.assertEqual(profile["row_count"], 2)
            self.assertEqual(profile["blank_placeholder_row_count"], 2)
            self.assertEqual(
                [column["name"] for column in profile["columns"]],
                ["Sample_ID", "__unnamed_column_2", "Value"],
            )
            value = next(column for column in profile["columns"] if column["name"] == "Value")
            self.assertEqual(value["missing_count"], 1)
            self.assertEqual(value["physical_missing_count"], 3)
            self.assertEqual(value["numeric_summary"]["median"], 1.5)

    def test_duplicate_content_groups_by_sha256_not_filename(self):
        rows = [
            {"file_sha256": "a" * 64, "accession": "OSD-745", "file_name": "ORAC_01A.csv"},
            {"file_sha256": "a" * 64, "accession": "OSD-745", "file_name": "Phenolic_01A.csv"},
            {"file_sha256": "b" * 64, "accession": "OSD-745", "file_name": "Table_01B.csv"},
        ]
        summary = build_content_identity(rows)
        self.assertEqual(summary["file_reference_count"], 3)
        self.assertEqual(summary["unique_content_sha256_count"], 2)
        self.assertEqual(summary["duplicate_file_reference_count"], 1)
        annotations = annotate_content_duplicates(rows)
        self.assertEqual(annotations["duplicate_content_group_count"], 1)
        aliases = [row for row in rows if row["is_duplicate_content_alias"]]
        self.assertEqual(len(aliases), 1)
        self.assertEqual(aliases[0]["canonical_content_reference"]["file_name"], "ORAC_01A.csv")


    def test_existing_d2d_subset_profiles_actual_nonblank_rows_and_duplicate_hashes(self):
        from scripts.profile_osdr_d2d_tables import build_profile
        profile = build_profile()
        self.assertEqual(profile["file_reference_count"], 25)
        self.assertEqual(profile["unique_content_sha256_count"], 16)
        self.assertEqual(profile["duplicate_file_reference_count"], 9)
        self.assertEqual(profile["study_count"], 3)
        self.assertEqual(profile["per_study_record_profile"]["OSD-745"]["file_reference_count"], 13)
        self.assertEqual(profile["per_study_record_profile"]["OSD-745"]["unique_content_count"], 3)
        self.assertEqual(profile["per_study_record_profile"]["OSD-745"]["nonblank_data_rows"], 29)
        self.assertEqual(profile["per_study_record_profile"]["OSD-745"]["physical_data_rows"], 144)

    def test_csv_profile_reports_missingness_and_numeric_range_without_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "small.csv"
            path.write_text("Sample_ID,Light,Value\nS1,Blue,1.5\nS2,Red,\n", encoding="utf-8")
            profile = profile_csv(path)
            self.assertEqual(profile["row_count"], 2)
            self.assertEqual(profile["column_count"], 3)
            self.assertEqual(profile["identifier_like_columns"], ["Sample_ID"])
            value = next(column for column in profile["columns"] if column["name"] == "Value")
            self.assertEqual(value["missing_count"], 1)
            self.assertEqual(value["numeric_summary"]["median"], 1.5)


if __name__ == "__main__":
    unittest.main()
