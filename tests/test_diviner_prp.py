import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import process_diviner_prp as diviner


class DivinerPDS3LayoutTests(unittest.TestCase):
    LABEL = """PDS_VERSION_ID = PDS3
RECORD_TYPE = FIXED_LENGTH
RECORD_BYTES = 210
FILE_RECORDS = 2880000
OBJECT = HEADER
  BYTES = 210
END_OBJECT = HEADER
OBJECT = TABLE
  ROW_BYTES = 210
  ROWS = 2880000
  COLUMNS = 15
END_OBJECT = TABLE
END
"""

    def test_reads_authoritative_header_and_record_layout(self):
        layout = diviner.parse_pds3_table_layout(self.LABEL)
        self.assertEqual(layout["records"], 2_880_000)
        self.assertEqual(layout["record_length_bytes"], 210)
        self.assertEqual(layout["header_offset_bytes"], 210)
        self.assertEqual(layout["columns"], 15)
        self.assertEqual(layout["declared_file_bytes"], 604_800_210)

    def test_rejects_mismatched_record_and_row_bytes(self):
        label = self.LABEL.replace("ROW_BYTES = 210", "ROW_BYTES = 209")
        with self.assertRaisesRegex(RuntimeError, "disagrees with RECORD_BYTES"):
            diviner.parse_pds3_table_layout(label)

    def test_rejects_missing_table_layout(self):
        with self.assertRaisesRegex(RuntimeError, "HEADER and TABLE"):
            diviner.parse_pds3_table_layout("RECORD_BYTES = 210")

    def test_rejects_record_count_mismatch(self):
        label = self.LABEL.replace("ROWS = 2880000", "ROWS = 2879999")
        with self.assertRaisesRegex(RuntimeError, "row count disagrees"):
            diviner.parse_pds3_table_layout(label)


    def test_classifies_documented_censor_and_invalid_values(self):
        self.assertEqual(diviner.classify_ice_depth(-999.0), "censored_beyond_2_8738m")
        self.assertEqual(diviner.classify_ice_depth(None), "unreadable")
        self.assertEqual(diviner.classify_ice_depth(-1.0), "invalid_negative")

    def test_accepts_only_nonnegative_depths_within_documented_limit(self):
        self.assertEqual(diviner.classify_ice_depth(0.0), "valid")
        self.assertEqual(diviner.classify_ice_depth(0.5), "valid")
        self.assertEqual(diviner.classify_ice_depth(2.8738), "valid")
        self.assertEqual(diviner.classify_ice_depth(2.8739), "unexpected_above_threshold")

    def test_censored_sentinel_tolerance_is_explicit(self):
        self.assertEqual(diviner.classify_ice_depth(-999.0000001), "censored_beyond_2_8738m")

    def test_spatial_block_bootstrap_is_deterministic_and_reports_representativeness(self):
        blocks = {}
        for index in range(6):
            blocks[(index % 3, index // 3)] = {
                "triangle_count": 4,
                "temp_avg_K": [80.0 + index, 82.0 + index],
                "temp_max_K": [200.0 + 2 * index, 204.0 + 2 * index],
                "valid_ice_depth_m": [0.0, 0.1 + 0.01 * index],
                "ice_depth_categories": {
                    "valid": 2,
                    "censored": 1,
                    "invalid": 1,
                    "unexpected_above_threshold": 0,
                    "surface_stable": 1,
                },
            }
        first = diviner.spatial_block_bootstrap(blocks, resamples=250, seed=42)
        second = diviner.spatial_block_bootstrap(blocks, resamples=250, seed=42)
        self.assertEqual(first, second)
        self.assertEqual(first["status"], "computed_spatial_representativeness_only")
        self.assertEqual(first["spatial_block_count"], 6)
        self.assertEqual(first["aoi_triangle_count"], 24)
        avg = first["temperature_statistics_K"]["annual_average_at_2cm_mean"]
        interval = avg["spatial_block_bootstrap_95pct_interval"]
        self.assertLessEqual(interval["lower_2_5"], avg["point_estimate"])
        self.assertGreaterEqual(interval["upper_97_5"], avg["point_estimate"])
        category_fractions = first["ice_depth_category_fraction_of_aoi_pct"]
        exclusive = [category_fractions[key]["point_estimate"] for key in (
            "valid", "censored", "invalid", "unexpected_above_threshold"
        )]
        self.assertAlmostEqual(sum(exclusive), 100.0, places=6)
        self.assertLessEqual(
            category_fractions["surface_stable"]["point_estimate"],
            category_fractions["valid"]["point_estimate"],
        )
        self.assertIn("not thermal-model", first["interpretation"])

    def test_spatial_bootstrap_requires_at_least_five_occupied_blocks(self):
        report = diviner.spatial_block_bootstrap({}, resamples=250)
        self.assertEqual(report["status"], "insufficient_spatial_blocks")
        self.assertEqual(report["spatial_block_count"], 0)


if __name__ == "__main__":
    unittest.main()
