import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import numpy as np

from scripts.process_nili_patera_hirise_dtm import (
    download_file,
    DTM_EXPECTED_BYTES,
    MOLA_COLS,
    MOLA_ROWS,
    compute_metrics,
    mola_dtype,
    mola_window_indices,
    parse_mola_label,
    mola_count_threshold_sensitivity,
    parse_pds3_label_text,
    read_attached_pds3_label,
)


class NiliPateraHiRiseDtmTests(unittest.TestCase):
    def test_parses_pds3_label_fields_without_confusing_nested_objects(self):
        text = """
PDS_VERSION_ID = PDS3
PRODUCT_ID = "DTEEC_TEST"
RECORD_BYTES = 512
^IMAGE = 1
OBJECT = IMAGE
  LINES = 10
  LINE_SAMPLES = 20
  SAMPLE_TYPE = PC_REAL
  SAMPLE_BITS = 32
END_OBJECT = IMAGE
END
"""
        parsed = parse_pds3_label_text(text)
        self.assertEqual(parsed["PRODUCT_ID"], "DTEEC_TEST")
        self.assertEqual(parsed["LINES"], "10")
        self.assertEqual(parsed["SAMPLE_TYPE"], "PC_REAL")

    def test_reads_attached_label_until_terminator(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "small.img"
            label = b'PDS_VERSION_ID = PDS3\nPRODUCT_ID = "TEST"\nEND\n'
            path.write_bytes(label + b"binary raster bytes")
            text, parsed = read_attached_pds3_label(path)
        self.assertIn("PRODUCT_ID", parsed)
        self.assertEqual(text.strip().splitlines()[-1], "END")

    def test_mola_topography_and_count_sample_types(self):
        signed16 = mola_dtype({"SAMPLE_TYPE": "MSB_INTEGER", "SAMPLE_BITS": "16"})
        unsigned8 = mola_dtype({"SAMPLE_TYPE": "UNSIGNED_INTEGER", "SAMPLE_BITS": "8"})
        self.assertEqual(signed16.str, ">i2")
        self.assertEqual(unsigned8.str, "|u1")

    def test_mola_window_is_inside_north_tile_and_tracks_64ppd_grid(self):
        rows = mola_window_indices((67.26, 8.65, 67.39, 8.91))
        row_start, row_end, col_start, col_end = rows
        self.assertGreaterEqual(row_start, 0)
        self.assertLess(row_end, MOLA_ROWS)
        self.assertGreaterEqual(col_start, 0)
        self.assertLess(col_end, MOLA_COLS)
        self.assertGreater(row_end, row_start)
        self.assertGreater(col_end, col_start)
        self.assertLessEqual(row_end - row_start, 20)
        self.assertLessEqual(col_end - col_start, 20)

    def test_paired_metrics_ignore_mismatched_or_nodata_cells(self):
        reference = np.array([[10.0, 20.0, 30.0, 40.0]])
        comparison = np.array([[11.0, np.nan, 33.0, -9999.0]])
        report = compute_metrics(reference, comparison)
        self.assertEqual(report["paired_cell_count"], 2)
        self.assertAlmostEqual(report["bias_dtm_minus_mola_m"], 2.0)
        self.assertAlmostEqual(report["mae_m"], 2.0)
        self.assertAlmostEqual(report["rmse_m"], np.sqrt(5.0), places=4)

    def test_declared_hirise_archive_size_matches_pixel_payload(self):
        self.assertEqual(DTM_EXPECTED_BYTES, 430_063_620)

    def test_mola_count_threshold_sensitivity_excludes_low_count_cells(self):
        mola = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
        dtm = np.array([11.0, 22.0, 33.0, 42.0, 55.0])
        counts = np.array([1, 2, 3, 5, 7], dtype=np.int16)
        paired = np.array([True, True, True, True, True])
        report = mola_count_threshold_sensitivity(mola, dtm, counts, paired)
        trials = report["threshold_trials"]
        self.assertEqual([row["paired_cell_count"] for row in trials], [5, 4, 3, 2, 0])
        self.assertEqual(report["paired_mola_observation_count_distribution"], {
            "1": 1, "2": 1, "3": 1, "5": 1, "7": 1
        })
        self.assertEqual(report["paired_mola_observation_count_summary"]["median"], 3.0)
        self.assertIsNone(trials[-1]["bias_dtm_minus_mola_m"])
        self.assertIn("not a correction", report["interpretation"])

    def test_mola_count_threshold_rejects_zero_or_negative_threshold(self):
        with self.assertRaises(ValueError):
            mola_count_threshold_sensitivity(
                np.array([1.0]), np.array([2.0]), np.array([1]), np.array([True]), (0,)
            )

    def test_download_file_accepts_bounded_label_with_unknown_exact_size(self):
        class FakeResponse:
            headers = {}

            def __enter__(self):
                return self
            def __exit__(self, exc_type, exc, tb):
                return False
            def raise_for_status(self):
                return None
            def iter_content(self, chunk_size):
                yield b"PDS_VERSION_ID = PDS3\\nPRODUCT_ID = TEST_LABEL\\nEND\\n" + b" " * 80

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.lbl"
            with patch("scripts.process_nili_patera_hirise_dtm.requests.get", return_value=FakeResponse()):
                result = download_file("https://example.invalid/test.lbl", path, None)
            self.assertTrue(result["size_verified"])
            self.assertGreaterEqual(result["file_size_bytes"], 100)
            self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()
