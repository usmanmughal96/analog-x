import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_environmental_screen as screen


def candidate(identifier, score, latitude, longitude):
    return {"id": identifier, "latitude": latitude, "longitude": longitude,
            "core_terrain_index": score, "analysis_support_m": 925,
            "window_footprint_km": 5.55, "terrain": {"median_slope_deg": 1.0}}


def climate(latitude, longitude, precipitation=0.5, humidity=45):
    return {"coordinate": {"latitude": latitude, "longitude": longitude},
            "annual_metrics": {"corrected_precipitation_mm_day": precipitation,
                               "relative_humidity_2m_pct": humidity,
                               "air_temperature_2m_c": 20}}


class EnvironmentalScreenTests(unittest.TestCase):
    def test_filters_before_sorting_and_keeps_core_score_unchanged(self):
        global_data = {
            "global_scan": {"tiles_processed": 26475, "candidate_windows_evaluated": 5852396},
            "targets": {
                "moon": {"candidate_windows": [
                    candidate("forest-high-score", 99.9, 10, 10),
                    candidate("bare-ground-lower-score", 91.0, 20, 20)]},
                "mars": {"candidate_windows": [
                    candidate("cropland-high-score", 99.9, 30, 30),
                    candidate("dry-open-lower-score", 90.0, 40, 40)]},
            }}
        land = {
            "source": {"year": 2023, "native_resolution_m": 10},
            "candidate_results": {
                "forest-high-score": {"state": "processed", "valid_pixel_percent": 100,
                                      "class_fractions_percent": {"trees": 98, "bare_ground": 2}},
                "bare-ground-lower-score": {"state": "processed", "valid_pixel_percent": 100,
                                            "class_fractions_percent": {"bare_ground": 90, "rangeland": 5}},
                "cropland-high-score": {"state": "processed", "valid_pixel_percent": 100,
                                        "class_fractions_percent": {"crops": 95, "rangeland": 5}},
                "dry-open-lower-score": {"state": "processed", "valid_pixel_percent": 100,
                                         "class_fractions_percent": {"bare_ground": 60, "rangeland": 35}},
            }}
        power = {"candidate_results": [climate(10, 10), climate(20, 20),
                                       climate(30, 30), climate(40, 40)]}
        report = screen.build_report(global_data, land, power)
        moon = report["targets"]["moon"]["candidates"]
        mars = report["targets"]["mars"]["candidates"]
        self.assertEqual([row["id"] for row in moon], ["bare-ground-lower-score"])
        self.assertEqual([row["id"] for row in mars], ["dry-open-lower-score"])
        self.assertEqual(moon[0]["core_terrain_index"], 91.0)
        self.assertEqual(mars[0]["core_terrain_index"], 90.0)
        self.assertEqual(moon[0]["screen_rank"], 1)
        self.assertEqual(mars[0]["screen_rank"], 1)
        self.assertTrue(report["method"]["no_composite_environmental_score"])

    def test_unavailable_environmental_inputs_are_unresolved_not_failed(self):
        global_data = {"targets": {
            "moon": {"candidate_windows": [candidate("missing-lulc", 99, 1, 1)]},
            "mars": {"candidate_windows": [candidate("missing-power", 99, 2, 2)]}}}
        land = {"source": {}, "candidate_results": {
            "missing-lulc": {"state": "unavailable", "valid_pixel_percent": 0}}}
        power = {"candidate_results": [climate(1, 1)]}
        report = screen.build_report(global_data, land, power)
        self.assertEqual(report["targets"]["moon"]["counts"]["unresolved"], 1)
        self.assertEqual(report["targets"]["moon"]["counts"]["eligible"], 0)
        self.assertEqual(report["targets"]["mars"]["counts"]["unresolved"], 1)
        self.assertEqual(report["targets"]["mars"]["counts"]["eligible"], 0)

    def test_dry_open_filter_requires_both_precipitation_and_humidity(self):
        row = candidate("dry-but-humid", 95, 5, 5)
        land = {"state": "processed", "valid_pixel_percent": 100,
                "class_fractions_percent": {"bare_ground": 90}}
        value, outcome = screen.evaluate_candidate("mars", row, land, climate(5, 5, 0.5, 90), 1)
        self.assertIsNone(value)
        self.assertEqual(outcome, "environmental_filter_failed")

    def test_unknown_landcover_classes_are_not_inferred(self):
        row = candidate("missing-class-fractions", 95, 7, 7)
        land = {"state": "processed", "valid_pixel_percent": 100}
        value, outcome = screen.evaluate_candidate("moon", row, land, climate(7, 7), 1)
        self.assertIsNone(value)
        self.assertEqual(outcome, "landcover_fractions_missing")


if __name__ == "__main__":
    unittest.main()
