import unittest

import numpy as np

from scripts.model_shackleton_mission_illumination import build_observer_grid
from scripts.model_shackleton_mission_illumination_80m import summarize_return_counts


class WideAreaLola80mTests(unittest.TestCase):
    def test_wide_area_observer_grid_exceeds_nine_points_and_stays_interior(self):
        grid5 = build_observer_grid(370, 370, 5)
        grid7 = build_observer_grid(370, 370, 7)
        self.assertEqual(len(grid5), 25)
        self.assertEqual(len(grid7), 49)
        self.assertEqual(len(set(grid5)), 25)
        self.assertEqual(len(set(grid7)), 49)
        self.assertTrue(all(0 < row < 369 and 0 < col < 369 for row, col in grid7))

    def test_return_counts_report_support_separately_from_uncertainty(self):
        values = np.array([[0, 1, 2], [-999, np.nan, 0]], dtype=float)
        result = summarize_return_counts(values, -999)
        self.assertEqual(result["valid_count_pixels"], 4)
        self.assertEqual(result["positive_return_pixels"], 2)
        self.assertEqual(result["zero_return_pixels"], 2)
        self.assertEqual(result["invalid_or_nodata_pixels"], 2)
        self.assertIn("not an elevation error", result["interpretation_limit"])

    def test_all_invalid_return_counts_do_not_divide_by_zero(self):
        result = summarize_return_counts(np.full((2, 2), -999.0), -999.0)
        self.assertEqual(result["valid_count_pixels"], 0)
        self.assertIsNone(result["positive_return_fraction_of_valid_pixels_pct"])


if __name__ == "__main__":
    unittest.main()
