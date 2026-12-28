import unittest

from scripts.download_osdr_d2d_tables import (
    ALLOWLIST,
    MAX_FILE_SIZE,
    MAX_TOTAL_BYTES,
    _payload_hint,
)
from scripts.profile_osdr_d2d_tables import identifier_like, profile_csv
from pathlib import Path
import tempfile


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

    def test_csv_profile_reports_missingness_and_numeric_range_without_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "small.csv"
            path.write_text("Sample_ID,Light,Value\nS1,Blue,1.5\nS2,Red,\n", encoding="utf-8")
            p = profile_csv(path)
            self.assertEqual(p["row_count"], 2)
            self.assertEqual(p["column_count"], 3)
            self.assertEqual(p["identifier_like_columns"], ["Sample_ID"])
            value = next(c for c in p["columns"] if c["name"] == "Value")
            self.assertEqual(value["missing_count"], 1)
            self.assertEqual(value["numeric_summary"]["median"], 1.5)


if __name__ == "__main__":
    unittest.main()
