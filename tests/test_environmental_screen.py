import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_environmental_screen as screen


def candidate(identifier, score, latitude, longitude):
    return {
        "id": identifier,
        "latitude": latitude,
        "longitude": longitude,
        "core_terrain_index": score,
        "analysis_support_m": 925,
        "window_footprint_km": 5.55,
        "terrain": {"median_slope_deg": 1.0},
    }


def climate(latitude, longitude, precipitation=0.5, humidity=45):
    return {
        "coordinate": {"latitude": latitude, "longitude": longitude},
        "annual_metrics": {
            "corrected_precipitation_mm_day": precipitation,
            "relative_humidity_2m_pct": humidity,
            "air_temperature_2m_c": 20,
        },
    }


def complete_global(moon_rows=None, mars_rows=None):
    return {
        "status": "complete",
        "completion_contract": {
            "global_land_tile_inventory_total": 26475,
            "tiles_processed": 26475,
            "tile_failures": 0,
            "candidate_windows_evaluated": 5852396,
            "complete_global_land_inventory_scan": True,
        },
        "targets": {
            "moon": {"candidate_windows": moon_rows or []},
            "mars": {"candidate_windows": mars_rows or []},
        },
    }


def land_row(fractions, valid=100):
    return {
        "state": "processed",
        "valid_pixel_percent": valid,
        "class_fractions_percent": fractions,
    }


class EnvironmentalScreenTests(unittest.TestCase):
    def test_filters_all_supplied_shortlist_rows_before_ordering_survivors(self):
        moon_rows = [
            candidate("forest-high-score", 99.9, 10, 10),
            candidate("moon-bare-lower-score", 91.0, 20, 20),
            candidate("moon-bare-mid-score", 94.0, 21, 21),
        ]
        mars_rows = [
            candidate("rangeland-high-score", 99.9, 30, 30),
            candidate("mars-bare-lower-score", 90.0, 40, 40),
        ]
        global_data = complete_global(moon_rows, mars_rows)
        land = {
            "state": "partially_processed",
            "source": {"year": 2023, "native_resolution_m": 10},
            "shortlist_candidate_windows_unique": 5,
            "processed_candidate_windows": 5,
            "coverage_percent_of_shortlist": 100,
            "candidate_results": {
                "forest-high-score": land_row({"trees": 98, "bare_ground": 2}),
                "moon-bare-lower-score": land_row({"bare_ground": 90, "rangeland": 10}),
                "moon-bare-mid-score": land_row({"bare_ground": 80, "rangeland": 20}),
                "rangeland-high-score": land_row({"rangeland": 100}),
                "mars-bare-lower-score": land_row({"bare_ground": 60, "rangeland": 35, "water": 5}),
            },
        }
        power = {"candidate_results": [
            climate(20, 20), climate(21, 21), climate(40, 40)
        ]}
        report = screen.build_report(global_data, land, power)
        moon = report["targets"]["moon"]
        mars = report["targets"]["mars"]
        self.assertEqual(
            [row["id"] for row in moon["surface_candidates"]],
            ["moon-bare-mid-score", "moon-bare-lower-score"],
        )
        self.assertEqual(
            [row["id"] for row in moon["climate_verified_candidates"]],
            ["moon-bare-mid-score", "moon-bare-lower-score"],
        )
        self.assertEqual(
            [row["id"] for row in mars["surface_candidates"]],
            ["mars-bare-lower-score"],
        )
        self.assertEqual(moon["surface_candidates"][0]["core_terrain_index"], 94.0)
        self.assertEqual(mars["climate_verified_candidates"][0]["core_terrain_index"], 90.0)
        self.assertEqual(moon["surface_candidates"][0]["surface_screen_rank"], 1)
        self.assertEqual(mars["climate_verified_candidates"][0]["screen_rank"], 1)

    def test_curated_site_proximity_uses_climate_proxy_survivors_only(self):
        rows = [
            candidate("nearest", 98, 0.0, 0.5),
            candidate("farther", 97, 0.0, 1.0),
            candidate("climate-fail", 96, 0.0, 0.1),
        ]
        land = {
            "candidate_results": {
                row["id"]: land_row({"bare_ground": 90, "rangeland": 10})
                for row in rows
            }
        }
        power = {
            "candidate_results": [
                climate(0.0, 0.5, 0.5, 45),
                climate(0.0, 1.0, 0.5, 45),
                climate(0.0, 0.1, 0.5, 90),
            ]
        }
        sites = {
            "reference": {
                "name": "Reference field site",
                "country": "Test",
                "environment": "Test environment",
                "latitude": 0.0,
                "longitude": 0.0,
            }
        }
        report = screen.build_report(
            complete_global(rows, []), land, power, curated_sites=sites
        )
        proximity = report["curated_site_proximity"]
        result = proximity["sites"]["reference"]["targets"]["moon"]

        self.assertEqual(proximity["status"], "computed_proximity_only")
        self.assertEqual(result["climate_proxy_pass_candidate_count"], 2)
        self.assertEqual(result["nearest_candidates"][0]["candidate_id"], "nearest")
        self.assertAlmostEqual(
            result["nearest_candidates"][0]["distance_km"], 55.60, delta=0.2
        )
        self.assertEqual(result["candidate_count_within_radius"]["25_km"], 0)
        self.assertEqual(result["candidate_count_within_radius"]["100_km"], 1)
        self.assertIn(
            "not a spatial overlap",
            proximity["limitations"][0].lower(),
        )
        self.assertNotIn(
            "climate-fail",
            [x["candidate_id"] for x in result["nearest_candidates"]],
        )

    def test_terrain_profile_summary_uses_only_climate_verified_survivors(self):
        rows = [
            candidate("pass-a", 98, 1, 1),
            candidate("pass-b", 97, 2, 2),
            candidate("climate-fail", 96, 3, 3),
        ]
        terrain_values = [
            (10.0, 20.0, 100.0, 5.0),
            (20.0, 40.0, 200.0, 15.0),
            (50.0, 80.0, 900.0, 90.0),
        ]
        for row, values in zip(rows, terrain_values):
            row["terrain"].update({
                "median_slope_deg": values[0],
                "p90_slope_deg": values[1],
                "p90_local_relief_m": values[2],
                "detrended_roughness_rms_m": values[3],
            })

        land = {
            "candidate_results": {
                row["id"]: land_row({"bare_ground": 90, "rangeland": 10})
                for row in rows
            }
        }
        power = {
            "candidate_results": [
                climate(1, 1, 0.5, 45),
                climate(2, 2, 0.5, 45),
                climate(3, 3, 0.5, 90),
            ]
        }
        report = screen.build_report(complete_global(rows, []), land, power)
        profile = report["targets"]["moon"]["climate_verified_terrain_profile"]

        self.assertEqual(profile["candidate_count"], 2)
        self.assertEqual(profile["analysis_support_m_values"], [925.0])
        self.assertEqual(profile["window_footprint_km_values"], [5.55])
        self.assertEqual(profile["metrics"]["median_slope_deg"]["sample_count"], 2)
        self.assertEqual(profile["metrics"]["median_slope_deg"]["median"], 15.0)
        self.assertEqual(profile["metrics"]["median_slope_deg"]["p25"], 12.5)
        self.assertEqual(profile["metrics"]["p90_slope_deg"]["median"], 30.0)
        self.assertEqual(profile["metrics"]["p90_local_relief_m"]["median"], 150.0)
        self.assertEqual(profile["metrics"]["detrended_roughness_rms_m"]["median"], 10.0)
        self.assertIn("not establish rover-scale mobility", profile["limitation"])

    def test_inventory_metadata_reads_completion_contract(self):
        report = screen.build_report(
            complete_global(), {"candidate_results": {}}, {"candidate_results": []}
        )
        scope = report["scope"]
        self.assertEqual(scope["global_land_tile_inventory_total"], 26475)
        self.assertEqual(scope["global_glo90_land_tiles_processed"], 26475)
        self.assertEqual(scope["global_terrain_windows_evaluated"], 5852396)
        self.assertEqual(scope["global_tile_failures"], 0)
        self.assertTrue(scope["global_inventory_complete"])
        self.assertEqual(
            report["sources"]["climate"]["nominal_source_grid_resolution"]["meteorological"],
            "0.5 degrees latitude x 0.625 degrees longitude",
        )

    def test_incomplete_global_scan_is_never_labelled_complete(self):
        payload = complete_global()
        payload["completion_contract"]["tile_failures"] = 1
        report = screen.build_report(
            payload, {"candidate_results": {}}, {"candidate_results": []}
        )
        self.assertFalse(report["scope"]["global_inventory_complete"])

    def test_all_shortlist_rows_are_processed_not_only_first_hundred(self):
        rows = [candidate(f"c-{i}", 99 - i / 1000, 1, i / 100) for i in range(125)]
        land = {
            "candidate_results": {
                row["id"]: land_row({"bare_ground": 90, "rangeland": 10})
                for row in rows
            }
        }
        report = screen.build_report(
            complete_global(rows, []), land, {"candidate_results": []}
        )
        result = report["targets"]["moon"]
        self.assertEqual(result["counts"]["shortlist_candidate_count"], 125)
        self.assertEqual(result["counts"]["landcover_processed"], 125)
        self.assertEqual(result["counts"]["surface_eligible"], 125)
        self.assertEqual(result["counts"]["climate_pending"], 125)
        self.assertEqual(len(result["surface_candidates"]), 125)
        self.assertEqual(len(result["climate_verified_candidates"]), 0)

    def test_missing_landcover_is_unresolved_not_failed_or_passed(self):
        moon_rows = [candidate("missing-lulc", 99, 1, 1)]
        report = screen.build_report(
            complete_global(moon_rows, []),
            {"candidate_results": {"missing-lulc": {"state": "unavailable"}}},
            {"candidate_results": [climate(1, 1)]},
        )
        result = report["targets"]["moon"]
        self.assertEqual(result["counts"]["landcover_unavailable_or_missing"], 1)
        self.assertEqual(result["counts"]["surface_eligible"], 0)
        self.assertEqual(result["counts"]["surface_unresolved"], 1)
        self.assertEqual(result["counts"]["climate_eligible"], 0)

    def test_mars_rangeland_alone_does_not_pass_as_bare_ground(self):
        row = candidate("rangeland-only", 99, 5, 5)
        value, outcome, _ = screen.screen_landcover(
            "mars", row, land_row({"rangeland": 100}), 1
        )
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_surface_filter_failed")

    def test_surface_survivor_without_power_stays_climate_pending(self):
        row = candidate("surface-only", 95, 6, 6)
        report = screen.build_report(
            complete_global([row], []),
            {"candidate_results": {
                "surface-only": land_row({"bare_ground": 90, "rangeland": 10})
            }},
            {"candidate_results": []},
        )
        result = report["targets"]["moon"]
        self.assertEqual(result["counts"]["surface_eligible"], 1)
        self.assertEqual(result["counts"]["climate_pending"], 1)
        self.assertEqual(result["counts"]["climate_eligible"], 0)
        self.assertEqual(
            result["surface_candidates"][0]["climate_status"],
            "pending_nasa_power_context",
        )

    def test_cloud_fraction_above_threshold_is_unresolved(self):
        row = candidate("cloud-obscured", 95, 7, 7)
        value, outcome, _ = screen.screen_landcover(
            "mars", row, land_row({"bare_ground": 60, "rangeland": 34, "clouds": 6}), 1
        )
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_cloud_fraction_above_threshold")

    def test_inconsistent_class_fraction_total_is_unresolved(self):
        row = candidate("incomplete-fractions", 95, 8, 8)
        value, outcome, _ = screen.screen_landcover(
            "moon", row, land_row({"bare_ground": 60, "rangeland": 20}), 1
        )
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_fraction_total_inconsistent")

    def test_unknown_landcover_classes_are_not_inferred(self):
        row = candidate("unknown-class", 95, 9, 9)
        value, outcome, _ = screen.screen_landcover(
            "moon",
            row,
            land_row({"bare_ground": 60, "rangeland": 30, "novel_class": 10}),
            1,
        )
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_unknown_class")

    def test_climate_filter_requires_both_precipitation_and_humidity(self):
        row = candidate("dry-but-humid", 95, 11, 11)
        report = screen.build_report(
            complete_global([row], []),
            {"candidate_results": {
                "dry-but-humid": land_row({"bare_ground": 90, "rangeland": 10})
            }},
            {"candidate_results": [climate(11, 11, 0.5, 90)]},
        )
        result = report["targets"]["moon"]
        self.assertEqual(result["counts"]["surface_eligible"], 1)
        self.assertEqual(result["counts"]["climate_excluded"], 1)
        self.assertEqual(result["counts"]["climate_eligible"], 0)

    def test_non_finite_landcover_and_climate_values_are_not_accepted(self):
        row = candidate("invalid-values", 95, 12, 12)
        value, outcome, _ = screen.screen_landcover(
            "moon", row, land_row({"bare_ground": float("nan"), "rangeland": 10}), 1
        )
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_fraction_invalid")

        valid_land = land_row({"bare_ground": 90, "rangeland": 10})
        power = climate(12, 12, float("nan"), 45)
        surface, status, _ = screen.screen_landcover("moon", row, valid_land, 1)
        self.assertIsNotNone(surface)
        outcome = screen.apply_climate("moon", surface, power)
        self.assertEqual(outcome, "climate_unresolved")


    def test_power_request_failure_by_candidate_id_is_unresolved_not_pending(self):
        row = candidate("power-timeout", 95, 13, 13)
        report = screen.build_report(
            complete_global([row], []),
            {"candidate_results": {
                "power-timeout": land_row({"bare_ground": 90, "rangeland": 10})
            }},
            {"candidate_results": {
                "power-timeout": {
                    "state": "unavailable",
                    "error": "HTTP timeout",
                }
            }},
        )
        result = report["targets"]["moon"]
        self.assertEqual(result["counts"]["surface_eligible"], 1)
        self.assertEqual(result["counts"]["climate_pending"], 0)
        self.assertEqual(result["counts"]["climate_unresolved"], 1)
        self.assertEqual(result["counts"]["climate_eligible"], 0)
        self.assertEqual(
            result["surface_candidates"][0]["climate_status"],
            "nasa_power_request_failed",
        )



if __name__ == "__main__":
    unittest.main()
