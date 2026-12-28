from __future__ import annotations

import unittest

import numpy as np

from scripts.analyze_hls_candidate_chip_indices import (
    analyze_chip,
    safe_normalized_difference,
    summarize,
)


class HlsSpectralIndexTests(unittest.TestCase):
    def test_normalized_difference_formula(self):
        first = np.array([[0.6, 0.2]], dtype=np.float32)
        second = np.array([[0.2, 0.1]], dtype=np.float32)
        values, valid = safe_normalized_difference(
            first, second, np.ones((1, 2), dtype=bool)
        )
        self.assertTrue(valid.all())
        np.testing.assert_allclose(values, [[0.5, 1.0 / 3.0]], rtol=1e-6)

    def test_zero_denominator_is_excluded_not_imputed(self):
        first = np.array([[0.2, 0.0]], dtype=np.float32)
        second = np.array([[-0.2, 0.0]], dtype=np.float32)
        values, valid = safe_normalized_difference(
            first, second, np.ones((1, 2), dtype=bool)
        )
        self.assertFalse(valid[0, 0])
        self.assertFalse(valid[0, 1])
        self.assertTrue(np.isnan(values).all())

    def test_input_mask_and_nonfinite_values_are_excluded(self):
        first = np.array([[0.6, np.nan, 0.3]], dtype=np.float32)
        second = np.array([[0.2, 0.1, 0.1]], dtype=np.float32)
        mask = np.array([[True, True, False]])
        values, valid = safe_normalized_difference(first, second, mask)
        self.assertEqual(int(valid.sum()), 1)
        self.assertAlmostEqual(float(values[0, 0]), 0.5, places=6)
        self.assertTrue(np.isnan(values[0, 1]))
        self.assertTrue(np.isnan(values[0, 2]))

    def test_minimum_coverage_gate_is_explicit(self):
        values = np.arange(100, dtype=np.float32).reshape(10, 10)
        result = summarize(values, np.ones((10, 10), dtype=bool), min_pixels=25)
        self.assertTrue(result["eligible_for_descriptive_screen"])
        low = summarize(values, np.eye(10, dtype=bool), min_pixels=25)
        self.assertFalse(low["eligible_for_descriptive_screen"])
        self.assertEqual(low["status"], "insufficient_valid_pixels_do_not_interpret")

    def test_aerosol_and_landcover_masks_are_applied_by_index(self):
        shape = (2, 2)
        reflectance = np.empty((6, *shape), dtype=np.float32)
        reflectance[0] = 0.1  # blue
        reflectance[1] = 0.2  # green
        reflectance[2] = 0.1  # red
        reflectance[3] = 0.5  # nir
        reflectance[4] = 0.3  # swir1
        reflectance[5] = 0.2  # swir2
        clear = np.ones(shape, dtype=bool)
        clear_land = np.array([[True, True], [False, True]])
        water = np.array([[False, False], [True, False]])
        snow = np.zeros(shape, dtype=bool)
        high_aerosol = np.array([[False, True], [False, False]])
        result = analyze_chip(
            reflectance, clear, clear_land, water, snow, high_aerosol,
            min_pixels=1,
        )
        # NDVI and BSI use only clear land and exclude the high-aerosol pixel.
        self.assertEqual(result["indices"]["NDVI"]["valid_pixel_count"], 2)
        self.assertEqual(result["indices"]["BSI"]["valid_pixel_count"], 2)
        # NDWI retains the water QA class separately but excludes high aerosol.
        self.assertEqual(result["indices"]["NDWI"]["valid_pixel_count"], 3)
        self.assertEqual(
            result["indices"]["NDWI"]["fmask_water_subset"]["valid_pixel_count"], 1
        )
        self.assertEqual(
            result["indices"]["NDWI"]["fmask_nonwater_subset"]["valid_pixel_count"], 2
        )
        # No snow pixels exist; NDSI's snow subset is correctly empty.
        self.assertEqual(
            result["indices"]["NDSI"]["fmask_snow_ice_subset"]["valid_pixel_count"], 0
        )

    def test_shape_mismatch_fails_closed(self):
        with self.assertRaises(ValueError):
            safe_normalized_difference(
                np.ones((2, 2)), np.ones((2, 2)), np.ones((2, 3), dtype=bool)
            )


if __name__ == "__main__":
    unittest.main()
