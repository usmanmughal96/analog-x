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


def complete_global():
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
            "moon": {"candidate_windows": []},
            "mars": {"candidate_windows": []},
        },
    }


def land_row(fractions, valid=100):
    return {
        "state": "processed",
        "valid_pixel_percent": valid,
        "class_fractions_percent": fractions,
    }


class EnvironmentalScreenTests(unittest.TestCase):
    def test_filters_before_sorting_and_keeps_core_score_unchanged(self):
        global_data = complete_global()
        global_data["targets"] = {
            "moon": {"candidate_windows": [
                candidate("forest-high-score", 99.9, 10, 10),
                candidate("moon-bare-ground-lower-score", 91.0, 20, 20),
            ]},
            "mars": {"candidate_windows": [
                candidate("rangeland-high-score", 99.9, 30, 30),
                candidate("mars-bare-ground-lower-score", 90.0, 40, 40),
            ]},
        }
        land = {
            "state": "partially_processed",
            "source": {"year": 2023, "native_resolution_m": 10},
            "candidate_results": {
                "forest-high-score": land_row({"trees": 98, "bare_ground": 2}),
                "moon-bare-ground-lower-score": land_row({"bare_ground": 90, "rangeland": 10}),
                "rangeland-high-score": land_row({"rangeland": 100}),
                "mars-bare-ground-lower-score": land_row({"bare_ground": 60, "rangeland": 35, "water": 5}),
            },
        }
        power = {"candidate_results": [
            climate(10, 10), climate(20, 20), climate(30, 30), climate(40, 40)
        ]}
        report = screen.build_report(global_data, land, power)
        moon = report["targets"]["moon"]["candidates"]
        mars = report["targets"]["mars"]["candidates"]
        self.assertEqual([row["id"] for row in moon], ["moon-bare-ground-lower-score"])
        self.assertEqual([row["id"] for row in mars], ["mars-bare-ground-lower-score"])
        self.assertEqual(moon[0]["core_terrain_index"], 91.0)
        self.assertEqual(mars[0]["core_terrain_index"], 90.0)
        self.assertEqual(moon[0]["screen_rank"], 1)
        self.assertEqual(mars[0]["screen_rank"], 1)
        self.assertTrue(report["method"]["no_composite_environmental_score"])

    def test_inventory_metadata_reads_completion_contract(self):
        report = screen.build_report(complete_global(), {"candidate_results": {}}, {"candidate_results": []})
        scope = report["scope"]
        self.assertEqual(scope["global_land_tile_inventory_total"], 26475)
        self.assertEqual(scope["global_glo90_land_tiles_processed"], 26475)
        self.assertEqual(scope["global_terrain_windows_evaluated"], 5852396)
        self.assertEqual(scope["global_tile_failures"], 0)
        self.assertTrue(scope["global_inventory_complete"])

    def test_incomplete_global_scan_is_never_labelled_complete(self):
        payload = complete_global()
        payload["completion_contract"]["tile_failures"] = 1
        report = screen.build_report(payload, {"candidate_results": {}}, {"candidate_results": []})
        self.assertFalse(report["scope"]["global_inventory_complete"])

    def test_unavailable_environmental_inputs_are_unresolved_not_failed(self):
        global_data = complete_global()
        global_data["targets"] = {
            "moon": {"candidate_windows": [candidate("missing-lulc", 99, 1, 1)]},
            "mars": {"candidate_windows": [candidate("missing-power", 99, 2, 2)]},
        }
        land = {"source": {}, "candidate_results": {
            "missing-lulc": {"state": "unavailable", "valid_pixel_percent": 0}
        }}
        power = {"candidate_results": [climate(1, 1)]}
        report = screen.build_report(global_data, land, power)
        self.assertEqual(report["targets"]["moon"]["counts"]["unresolved"], 1)
        self.assertEqual(report["targets"]["moon"]["counts"]["eligible"], 0)
        self.assertEqual(report["targets"]["mars"]["counts"]["unresolved"], 1)
        self.assertEqual(report["targets"]["mars"]["counts"]["eligible"], 0)

    def test_mars_rangeland_alone_does_not_pass_as_bare_ground(self):
        row = candidate("rangeland-only", 99, 5, 5)
        land = land_row({"rangeland": 100})
        value, outcome = screen.evaluate_candidate("mars", row, land, climate(5, 5), 1)
        self.assertIsNone(value)
        self.assertEqual(outcome, "environmental_filter_failed")

    def test_dry_bare_mars_candidate_passes_rule_without_combining_rangeland(self):
        row = candidate("exposed-surface", 95, 6, 6)
        land = land_row({"bare_ground": 65, "rangeland": 30, "water": 5})
        value, outcome = screen.evaluate_candidate("mars", row, land, climate(6, 6), 1)
        self.assertIsNotNone(value)
        self.assertEqual(outcome, "eligible")
        self.assertTrue(all(value["eligibility_checks"].values()))

    def test_cloud_fraction_above_threshold_is_unresolved(self):
        row = candidate("cloud-obscured", 95, 7, 7)
        land = land_row({"bare_ground": 60, "rangeland": 34, "clouds": 6})
        value, outcome = screen.evaluate_candidate("mars", row, land, climate(7, 7), 1)
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_cloud_fraction_above_threshold")

    def test_inconsistent_class_fraction_total_is_unresolved(self):
        row = candidate("incomplete-fractions", 95, 8, 8)
        land = land_row({"bare_ground": 60, "rangeland": 20})
        value, outcome = screen.evaluate_candidate("moon", row, land, climate(8, 8), 1)
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_fraction_total_inconsistent")

    def test_unknown_landcover_classes_are_not_inferred(self):
        row = candidate("unknown-class", 95, 9, 9)
        land = land_row({"bare_ground": 60, "rangeland": 30, "novel_class": 10})
        value, outcome = screen.evaluate_candidate("moon", row, land, climate(9, 9), 1)
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_unknown_class")

    def test_dry_open_filter_requires_both_precipitation_and_humidity(self):
        row = candidate("dry-but-humid", 95, 11, 11)
        land = land_row({"bare_ground": 90, "rangeland": 10})
        value, outcome = screen.evaluate_candidate("moon", row, land, climate(11, 11, 0.5, 90), 1)
        self.assertIsNone(value)
        self.assertEqual(outcome, "environmental_filter_failed")

    def test_invalid_climate_and_non_finite_landcover_are_unresolved(self):
        row = candidate("invalid-values", 95, 12, 12)
        land = land_row({"bare_ground": float("nan"), "rangeland": 10})
        value, outcome = screen.evaluate_candidate("moon", row, land, climate(12, 12), 1)
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_fraction_invalid")

        valid_land = land_row({"bare_ground": 90, "rangeland": 10})
        bad_climate = climate(12, 12, float("nan"), 45)
        value, outcome = screen.evaluate_candidate("moon", row, valid_land, bad_climate, 1)
        self.assertIsNone(value)
        self.assertEqual(outcome, "nasa_power_climate_value_missing")


if __name__ == "__main__":
    unittest.main()
