import unittest
from datetime import datetime, timedelta, timezone
import numpy as np
from rasterio.crs import CRS
from rasterio.transform import Affine

from scripts.model_shackleton_mission_illumination import (
    build_sample_times,
    calculate_horizon_profile,
    conservative_horizon_at_azimuth,
    longest_false_run,
    parse_utc,
    spherical_apparent_elevation_deg,
    spice_utc_string,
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

    def test_spice_utc_string_preserves_fractional_seconds_and_normalizes_offset(self):
        value = datetime(
            2027, 1, 1, 5, 30, 15, 123456,
            tzinfo=timezone(timedelta(hours=5, minutes=30)),
        )
        self.assertEqual(spice_utc_string(value), "2027-01-01T00:00:15.123456")
        whole_second = datetime(2027, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(spice_utc_string(whole_second), "2027-01-01T00:00:00")
        with self.assertRaises(ValueError):
            spice_utc_string(datetime(2027, 1, 1))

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

    def test_sample_grid_includes_exact_end_and_never_exceeds_it(self):
        irregular = build_sample_times(0.0, 5100.0, 1800)
        self.assertEqual(irregular, [0.0, 1800.0, 3600.0, 5100.0])
        exact = build_sample_times(0.0, 7200.0, 1800)
        self.assertEqual(exact, [0.0, 1800.0, 3600.0, 5400.0, 7200.0])
        short = build_sample_times(0.0, 300.0, 1800)
        self.assertEqual(short, [0.0, 300.0])
        self.assertTrue(all(t <= 5100.0 for t in irregular))
        with self.assertRaises(ValueError):
            build_sample_times(10.0, 10.0, 60)
        with self.assertRaises(ValueError):
            build_sample_times(0.0, 60.0, 0)

    def test_longest_sampled_shadow_run_uses_elapsed_time_not_sample_count(self):
        values = [False, False, True, False, False, False]
        times = [0, 1800, 3600, 5400, 7200, 9000]
        self.assertAlmostEqual(longest_false_run(values, times), 1.0)
        self.assertEqual(longest_false_run([True, True], [0, 1800]), 0.0)
        self.assertEqual(longest_false_run([False], [0]), 0.0)
        with self.assertRaises(ValueError):
            longest_false_run([False, True], [0])
        with self.assertRaises(ValueError):
            longest_false_run([False, True], [0, 0])

    def test_spherical_horizon_geometry_accounts_for_lunar_curvature(self):
        flat_target_angle = spherical_apparent_elevation_deg(0.0, 0.0, 5000.0)
        self.assertLess(flat_target_angle, 0.0)
        curved_ridge_angle = spherical_apparent_elevation_deg(0.0, 50.0, 100.0)
        planar_ridge_angle = np.degrees(np.arctan2(50.0, 100.0))
        self.assertGreater(curved_ridge_angle, 0.0)
        self.assertLess(curved_ridge_angle, planar_ridge_angle)
        with self.assertRaises(ValueError):
            spherical_apparent_elevation_deg(0.0, 1.0, 0.0)

    def test_conservative_horizon_bins_handle_fractional_and_wraparound_azimuths(self):
        profile = np.zeros(360, dtype=np.float64)
        profile[100] = 2.0
        profile[101] = 4.0
        profile[359] = 3.0
        profile[0] = 5.0
        self.assertEqual(conservative_horizon_at_azimuth(profile, 100.0), 2.0)
        self.assertEqual(conservative_horizon_at_azimuth(profile, 100.2), 4.0)
        self.assertEqual(conservative_horizon_at_azimuth(profile, 359.8), 5.0)
        with self.assertRaises(ValueError):
            conservative_horizon_at_azimuth([0.0, 1.0], 10.0)

    def test_horizon_returns_complete_finite_azimuth_profile(self):
        dem = np.zeros((51, 51), dtype=np.float64)
        # Add an east-side ridge, enough to create a measurable positive horizon.
        dem[20:31, 35:38] = 50.0
        transform = Affine(10, 0, 0, 0, -10, 510)
        crs = CRS.from_proj4(
            "+proj=stere +lat_0=-90 +lat_ts=-90 +lon_0=0 "
            "+R=1737400 +units=m +no_defs"
        )
        horizon, low, high, site = calculate_horizon_profile(
            dem, transform, crs, 25, 25, step_m=10.0
        )
        self.assertEqual(horizon.shape, (360,))
        self.assertTrue(np.all(np.isfinite(horizon)))
        self.assertGreater(float(np.max(horizon)), 0.0)
        self.assertGreater(site["horizon_radius_m"], 100.0)
        self.assertIsNone(low)
        self.assertIsNone(high)

    def test_horizon_rms_sensitivity_scenarios_enclose_nominal_profile(self):
        dem = np.zeros((51, 51), dtype=np.float64)
        dem[20:31, 35:38] = 50.0
        errors = np.full_like(dem, 0.5)
        transform = Affine(10, 0, 0, 0, -10, 510)
        crs = CRS.from_proj4(
            "+proj=stere +lat_0=-90 +lat_ts=-90 +lon_0=0 "
            "+R=1737400 +units=m +no_defs"
        )
        nominal, low, high, _ = calculate_horizon_profile(
            dem,
            transform,
            crs,
            25,
            25,
            elevation_rms_error=errors,
            step_m=10.0,
        )
        self.assertEqual(low.shape, (360,))
        self.assertEqual(high.shape, (360,))
        self.assertTrue(np.all(low <= nominal + 1e-6))
        self.assertTrue(np.all(high >= nominal - 1e-6))
        with self.assertRaises(ValueError):
            calculate_horizon_profile(
                dem,
                transform,
                crs,
                25,
                25,
                elevation_rms_error=np.zeros((50, 50)),
                step_m=10.0,
            )

    def test_horizon_rejects_edge_observer(self):
        dem = np.zeros((51, 51), dtype=np.float64)
        transform = Affine(10, 0, 0, 0, -10, 510)
        crs = CRS.from_proj4(
            "+proj=stere +lat_0=-90 +lat_ts=-90 +lon_0=0 "
            "+R=1737400 +units=m +no_defs"
        )
        with self.assertRaises(ValueError):
            calculate_horizon_profile(dem, transform, crs, 0, 0, step_m=10.0)


if __name__ == "__main__":
    unittest.main()
