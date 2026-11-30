import unittest

from scripts.build_lunar_calendar_baseline import build_calendar_year_baseline


class LunarCalendarBaselineTests(unittest.TestCase):
    def fake_model(self, start_utc, end_utc, step_minutes):
        self.model_args = (start_utc, end_utc, step_minutes)
        return {
            "status": "computed_preliminary_local_horizon_screen",
            "mission_interval": {
                "start_utc": start_utc,
                "end_utc": end_utc,
                "time_step_minutes": step_minutes,
                "time_steps_including_exact_end_if_needed": 8761,
            },
            "results": {
                "observer_count": 9,
                "mean_illuminated_time_fraction_pct_across_observers": 22.5,
            },
            "release_gate": {
                "mission_interval_explicitly_supplied": True,
                "operational_suitability": "not_established",
            },
            "limitations": ["Original model limitation."],
        }

    def test_calendar_year_is_explicitly_not_a_mission_window(self):
        report = build_calendar_year_baseline(
            2027, 60, model_runner=self.fake_model
        )
        self.assertEqual(
            self.model_args,
            ("2027-01-01T00:00:00Z", "2028-01-01T00:00:00Z", 60),
        )
        self.assertEqual(report["status"], "computed_exploratory_calendar_year_baseline")
        self.assertFalse(report["release_gate"]["mission_interval_explicitly_supplied"])
        self.assertTrue(report["release_gate"]["exploratory_calendar_year_baseline_computed"])
        self.assertIsNone(report["analysis_context"]["mission_designation"])
        self.assertIn("not an operator-supplied", report["mission_interval"]["purpose"])
        self.assertIn(
            "Hourly temporal sampling can miss brief illumination events and shadow transitions between samples.",
            report["limitations"],
        )
        self.assertEqual(report["release_gate"]["operational_suitability"], "not_established")

    def test_invalid_year_is_rejected_before_model_execution(self):
        called = []
        def should_not_run(*args):
            called.append(args)
            raise AssertionError("model must not run for an invalid year")

        for value in (1999, 2100, True, 2027.5):
            with self.subTest(year=value):
                with self.assertRaisesRegex(ValueError, "year"):
                    build_calendar_year_baseline(value, 60, model_runner=should_not_run)
        self.assertEqual(called, [])

    def test_step_size_is_validated_before_model_execution(self):
        called = []
        def should_not_run(*args):
            called.append(args)
            raise AssertionError("model must not run for an invalid step")

        for step in (0, -1, 2, 121):
            with self.subTest(step=step):
                with self.assertRaises(ValueError):
                    build_calendar_year_baseline(2027, step, model_runner=should_not_run)
        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
