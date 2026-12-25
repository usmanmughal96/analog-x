import gzip
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from datetime import date, timedelta

from scripts.crosscheck_era5_climate import (
    EXPECTED_DATES,
    EXPECTED_DAYS,
    build_cross_source_summary,
    fetch_era5,
    run,
    select_sample,
    summarize_location,
)


class FakeResponse:
    def __init__(self, payload, status_code=200, url="https://example.invalid/archive"):
        self._payload = payload
        self.status_code = status_code
        self.url = url
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append({"url": url, "params": dict(params), "timeout": timeout})
        if not self.responses:
            raise AssertionError("Unexpected extra API request")
        return self.responses.pop(0)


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
        self.assertEqual(result["era5_same_threshold_decision"], "unresolved")
        self.assertAlmostEqual(result["era5_2001_2025_daily_means"]["precipitation_mm_day"], 0.5)
        self.assertEqual(result["source_data_coverage"]["coverage_by_metric"]["precipitation_mm_day"]["valid_days"], EXPECTED_DAYS - 100)

    def test_fetch_uses_single_location_requests_and_stops_after_provider_error(self):
        screen = self.make_screen()
        selected = select_sample(screen, samples_per_target=4)
        good = {
            "latitude": 30.01,
            "longitude": 60.01,
            "daily": {"time": ["2001-01-01"], "precipitation_sum": [0.0]},
        }
        failure = {"error": True, "reason": "synthetic invalid request for test", "http_status": 400}
        session = FakeSession([
            FakeResponse(good, 200, "https://example.invalid/first"),
            FakeResponse(failure, 400, "https://example.invalid/second"),
        ])

        payloads, request_urls, metadata = fetch_era5(selected, session=session)

        self.assertEqual(len(session.calls), 2)
        self.assertEqual(len(payloads), 13)
        self.assertEqual(len(request_urls), 2)
        self.assertNotIn(",", session.calls[0]["params"]["latitude"])
        self.assertNotIn(",", session.calls[0]["params"]["longitude"])
        self.assertEqual(session.calls[0]["params"]["models"], "era5")
        self.assertEqual(session.calls[0]["params"]["elevation"], "nan")
        self.assertEqual(payloads[1]["reason"], "synthetic invalid request for test")
        self.assertTrue(payloads[2]["not_attempted"])
        self.assertEqual(metadata["attempted_location_count"], 2)
        self.assertEqual(metadata["logged_sample_count"], 13)
        self.assertEqual(metadata["not_attempted_location_count"], 11)
        self.assertIn("synthetic invalid request for test", metadata["stop_reason"])

    def test_run_preserves_provider_error_body_and_raw_artifact(self):
        screen = self.make_screen()
        failure = {"error": True, "reason": "synthetic provider diagnostic", "http_status": 400}
        session = FakeSession([FakeResponse(failure, 400, "https://example.invalid/archive")])
        with tempfile.TemporaryDirectory() as directory:
            raw_path = Path(directory) / "era5.json.gz"
            report = run(
                screen,
                samples_per_target=4,
                session=session,
                fetched_at_utc="2026-12-16T00:00:00+00:00",
                raw_output=raw_path,
            )
            self.assertTrue(raw_path.is_file())
            with gzip.open(raw_path, "rt", encoding="utf-8") as stream:
                raw = json.load(stream)
            self.assertEqual(len(raw["responses"]), 13)
            self.assertEqual(raw["responses"][0]["reason"], "synthetic provider diagnostic")
            self.assertIn("synthetic provider diagnostic", report["scope"]["request_error"])
            self.assertEqual(report["request"]["raw_response_sha256"], hashlib.sha256(raw_path.read_bytes()).hexdigest())
            self.assertEqual(report["status"], "unavailable")
            self.assertIn("not ground truth", report["interpretation"].lower())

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
        self.assertIn("not a representative", report["interpretation"])


if __name__ == "__main__":
    unittest.main()
