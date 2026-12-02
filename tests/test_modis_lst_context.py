import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_modis_lst_context as modis


class ModisLSTTests(unittest.TestCase):
    def test_scale_factor_and_kelvin_to_celsius(self):
        raw = np.array([[15000, 16000]], dtype=np.uint16)
        qc = np.array([[0, 0]], dtype=np.uint8)
        result = modis.decode_lst_celsius(raw, qc)
        self.assertAlmostEqual(result[0, 0], 26.85, places=3)
        self.assertAlmostEqual(result[0, 1], 46.85, places=3)

    def test_fill_and_out_of_range_values_are_nan(self):
        raw = np.array([[0, 7499, 20001]], dtype=np.uint16)
        qc = np.array([[0, 0, 0]], dtype=np.uint8)
        result = modis.decode_lst_celsius(raw, qc)
        self.assertTrue(np.isnan(result).all())

    def test_mandatory_qa_must_be_good(self):
        raw = np.array([[15000, 15000, 15000]], dtype=np.uint16)
        qc = np.array([[0b00000000, 0b00000001, 0b00000010]], dtype=np.uint8)
        result = modis.decode_lst_celsius(raw, qc)
        self.assertTrue(np.isfinite(result[0, 0]))
        self.assertTrue(np.isnan(result[0, 1]))
        self.assertTrue(np.isnan(result[0, 2]))

    def test_data_quality_must_be_good(self):
        raw = np.array([[15000, 15000]], dtype=np.uint16)
        qc = np.array([[0b00000000, 0b00000100]], dtype=np.uint8)
        result = modis.decode_lst_celsius(raw, qc)
        self.assertTrue(np.isfinite(result[0, 0]))
        self.assertTrue(np.isnan(result[0, 1]))

    def test_emissivity_and_lst_error_thresholds(self):
        raw = np.array([[15000, 15000, 15000, 15000]], dtype=np.uint16)
        # Emissivity error 1 and LST error 1 are retained; 2 in either field is rejected.
        qc = np.array([[
            (1 << 4) | (1 << 6),
            (2 << 4),
            (2 << 6),
            (3 << 4) | (3 << 6),
        ]], dtype=np.uint8)
        result = modis.decode_lst_celsius(raw, qc)
        self.assertTrue(np.isfinite(result[0, 0]))
        self.assertTrue(np.isnan(result[0, 1]))
        self.assertTrue(np.isnan(result[0, 2]))
        self.assertTrue(np.isnan(result[0, 3]))

    def test_array_shapes_must_match(self):
        with self.assertRaises(ValueError):
            modis.decode_lst_celsius(np.ones((2, 2)), np.ones((1, 2)))

    def test_summary_uses_composite_medians_not_pooled_only(self):
        records = [
            {"day_median_c": 10.0, "day_pixel_values_c": [8.0, 10.0, 12.0]},
            {"day_median_c": 20.0, "day_pixel_values_c": [18.0, 20.0, 22.0]},
            {"day_median_c": 30.0, "day_pixel_values_c": [28.0, 30.0, 32.0]},
        ]
        result = modis.summarize_series(records, "Day")
        self.assertEqual(result["composites_with_valid_pixels"], 3)
        self.assertEqual(result["pixel_observations"], 9)
        self.assertEqual(result["median_of_8day_medians_c"], 20.0)
        self.assertEqual(result["pooled_pixel_median_c"], 20.0)


if __name__ == "__main__":
    unittest.main()
