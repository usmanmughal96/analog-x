import unittest
from datetime import date, timedelta

from scripts.crosscheck_era5_climate import (
    EXPECTED_DATES,
    EXPECTED_DAYS,
    build_cross_source_summary,
    select_sample,
    summarize_location,
)


def make_candidate(identifier, target, rank, decision):
    return {
        "id": identifier,
        "target": target,
        "screen_rank": rank,
        "surface_screen_rank": rank,
        "terrain_rank_before_screen": rank,
        "latitude": 30.0 + rank / 100.0,
        "longitude": 60.0 + rank / 100.0,
        "climate_status": "climate_context_pass" if decision == "pass" else "climate_filter_failed",
        "power_screen_decision": decision,
        "nasa_power": {
            "annual_precipitation_mm_day": 0.5 if decision == "pass" else 1.2,
            "annual_relative_humidity_percent": 40.0 if decision == "pass" else 70.0,
            "annual_air_temperature_2m_c": 10.0,
        },
    }


class Era5ClimateCrosscheckTests(unittest.TestCase):
    def make_screen(self):
        targets = {}
        for target, count in (("moon", 22), ("mars", 35)):
            passing = [make_candidate(f"{target}-pass-{i:03d}", target, i + 1, "pass") for i in range(count)]
            failing_count = 4 if target == "moon" else 1
            failed = [make_candidate(f"{target}-fail-{i:03d}", target, i + 1, "fail") for i in range(failing_count)]
            targets[target] = {
                "climate_verified_candidates": passing,
                "surface_candidates": failed,
            }
        return {"targets": targets}

    def test_sample_includes_every_power_failure_and_systematic_pass_controls(self):
        selected = select_sample(self.make_screen(), samples_per_target=4)
        self.assertEqual(len(selected), 13)
        for target, failures in (("moon", 4), ("mars", 1)):
            subset = [row for row in selected if row["target"] == target]
            self.assertEqual(len(subset), failures + 4)
            self.assertEqual(sum(row["power_screen_decision"] == "fail" for row in subset), failures)
            self.assertEqual(sum(row["power_screen_decision"] == "pass" for row in subset), 4)
        self.assertEqual(len({row["id"] for row in selected}), 13)

    def test_expected_period_is_complete_2001_to_2025(self):
        self.assertEqual(EXPECTED_DAYS, 9131)
        self.assertEqual(EXPECTED_DATES[0], "2001-01-01")
        self.assertEqual(EXPECTED_DATES[-1], "2025-12-31")

    def test_daily_aggregation_and_same_threshold_decision(self):
        candidate = make_candidate("moon-pass", "moon", 1, "pass")
        payload = {
            "latitude": 30.0,
            "longitude": 60.0,
            "daily": {
                "time": EXPECTED_DATES,
                "precipitation_sum": [0.5] * EXPECTED_DAYS,
                "relative_humidity_2m_mean": [50.0] * EXPECTED_DAYS,
                "temperature_2m_mean": [12.0] * EXPECTED_DAYS,
            },
        }
        result = summarize_location(payload, candidate)
        self.assertEqual(result["state"], "processed")
        self.assertEqual(result["era5_same_threshold_decision"], "pass")
        self.assertAlmostEqual(result["era5_2001_2025_daily_means"]["precipitation_mm_day"], 0.5)
        self.assertAlmostEqual(result["era5_2001_2025_daily_means"]["relative_humidity_2m_pct"], 50.0)
        self.assertEqual(len(result["annual_summaries"]), 25)
        self.assertEqual(result["source_data_coverage"]["coverage_by_metric"]["precipitation_mm_day"]["valid_days"], EXPECTED_DAYS)

    def test_missing_data_is_not_zeroed_and_can_fail_coverage_gate(self):
        candidate = make_candidate("moon-missing", "moon", 1, "pass")
        precip = [0.5] * EXPECTED_DAYS
        precip[:100] = [None] * 100
        payload = {
            "latitude": 30.0,
            "longitude": 60.0,
            "daily": {
                "time": EXPECTED_DATES,
                "precipitation_sum": precip,
                "relative_humidity_2m_mean": [50.0] * EXPECTED_DAYS,
                "temperature_2m_mean": [12.0] * EXPECTED_DAYS,
            },
        }
        result = summarize_location(payload, candidate)
        self.assertEqual(result["state"], "insufficient_daily_coverage")
        self.assertIsNone(result["era5_same_threshold_decision"])
        self.assertIsNone(result["era5_2001_2025_daily_means"]["precipitation_mm_day"] if result["source_data_coverage"]["coverage_by_metric"]["precipitation_mm_day"]["coverage_percent"] < 0 else "sentinel")
        self.assertEqual(result["source_data_coverage"]["coverage_by_metric"]["precipitation_mm_day"]["valid_days"], EXPECTED_DAYS - 100)

    def test_cross_source_comparison_counts_disagreements_not_accuracy(self):
        rows = [
            {
                "state": "processed",
                "target": "moon",
                "era5_same_threshold_decision": "pass",
                "nasa_power_2001_2025": {"original_screen_decision": "pass"},
                "era5_minus_nasa_power": {"precipitation_mm_day": 0.1, "relative_humidity_2m_pct": 2.0, "air_temperature_2m_c": -1.0},
            },
            {
                "state": "processed",
                "target": "mars",
                "era5_same_threshold_decision": "pass",
                "nasa_power_2001_2025": {"original_screen_decision": "fail"},
                "era5_minus_nasa_power": {"precipitation_mm_day": -0.2, "relative_humidity_2m_pct": -5.0, "air_temperature_2m_c": 0.5},
            },
        ]
        report = build_cross_source_summary(rows)
        self.assertEqual(report["classification_agreements"], 1)
        self.assertEqual(report["classification_disagreements"], 1)
        self.assertEqual(report["classification_crosswalk"]["fail"]["era5_pass_count"], 1)
        self.assertEqual(report["sample_count"], 2)
        self.assertIn("not representative", report["interpretation"])


if __name__ == "__main__":
    unittest.main()
