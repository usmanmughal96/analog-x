import unittest
import numpy as np
from rasterio.crs import CRS
from rasterio.transform import Affine

from scripts.model_shackleton_mission_illumination import (
    calculate_horizon_profile,
    longest_false_run,
    parse_utc,
    validate_interval,
)


class MissionIlluminationTests(unittest.TestCase):
    def test_interval_requires_explicit_utc_and_valid_order(self):
        start, end = validate_interval(
            "2027-01-01T00:00:00Z",
            "2027-01-02T00:00:00Z",
            30,
        )
        self.assertLess(start, end)
        with self.assertRaises(ValueError):
            parse_utc("2027-01-01T00:00:00")
        with self.assertRaises(ValueError):
            validate_interval(
                "2027-01-02T00:00:00Z",
                "2027-01-01T00:00:00Z",
                30,
            )

    def test_interval_rejects_oversized_or_invalid_step(self):
        with self.assertRaises(ValueError):
            validate_interval(
                "2027-01-01T00:00:00Z",
                "2028-02-02T00:00:00Z",
                30,
            )
        with self.assertRaises(ValueError):
            validate_interval(
                "2027-01-01T00:00:00Z",
                "2027-01-02T00:00:00Z",
                1,
            )

    def test_longest_sampled_shadow_run(self):
        self.assertAlmostEqual(
            longest_false_run([False, False, True, False, False, False], 1800),
            1.5,
        )
        self.assertEqual(longest_false_run([True, True], 1800), 0.0)

    def test_horizon_returns_complete_finite_azimuth_profile(self):
        dem = np.zeros((51, 51), dtype=np.float64)
        # Add an east-side ridge, enough to create a measurable positive horizon.
        dem[20:31, 35:38] = 50.0
        transform = Affine(10, 0, 0, 0, -10, 510)
        crs = CRS.from_proj4("+proj=stere +lat_0=-90 +lat_ts=-90 +lon_0=0 +R=1737400 +units=m +no_defs")
        horizon, site = calculate_horizon_profile(
            dem, transform, crs, 25, 25, step_m=10.0
        )
        self.assertEqual(horizon.shape, (360,))
        self.assertTrue(np.all(np.isfinite(horizon)))
        self.assertGreater(float(np.max(horizon)), 0.0)
        self.assertGreater(site["horizon_radius_m"], 100.0)

    def test_horizon_rejects_edge_observer(self):
        dem = np.zeros((51, 51), dtype=np.float64)
        transform = Affine(10, 0, 0, 0, -10, 510)
        crs = CRS.from_proj4("+proj=stere +lat_0=-90 +lat_ts=-90 +lon_0=0 +R=1737400 +units=m +no_defs")
        with self.assertRaises(ValueError):
            calculate_horizon_profile(dem, transform, crs, 0, 0, step_m=10.0)


if __name__ == "__main__":
    unittest.main()
