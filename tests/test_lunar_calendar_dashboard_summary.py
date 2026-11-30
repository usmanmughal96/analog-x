import unittest

from scripts.build_lunar_calendar_dashboard_summary import build_summary


class LunarCalendarDashboardSummaryTests(unittest.TestCase):
    def setUp(self):
        self.report = {
            "status": "computed_exploratory_calendar_year_baseline",
            "generated_at_utc": "2026-11-30T17:56:00Z",
            "analysis_context": {
                "type": "exploratory_calendar_year_baseline",
                "calendar_year_utc": 2027,
                "operator_supplied_mission_dates": False,
                "mission_designation": None,
            },
            "mission_interval": {
                "start_utc": "2027-01-01T00:00:00Z",
                "end_utc": "2028-01-01T00:00:00Z",
                "time_step_minutes": 60,
                "time_steps_including_exact_end_if_needed": 8761,
                "time_basis": "UTC",
                "ephemeris_time_basis": "SPICE ET/TDB",
                "purpose": "Calendar baseline only.",
            },
            "results": {
                "observer_count": 9,
                "mean_illuminated_time_fraction_pct_across_observers": 19.7821,
                "mean_one_rms_sensitivity_low_illumination_fraction_pct": 19.2811,
                "mean_one_rms_sensitivity_high_illumination_fraction_pct": 20.3478,
                "minimum_observer_illumination_fraction_pct": 10.3869,
                "median_observer_illumination_fraction_pct": 20.1119,
                "maximum_observer_illumination_fraction_pct": 23.7073,
                "observer_summaries": [{
                    "sample_id": f"observer-{i}",
                    "latitude_planetocentric_deg": -89.8 + i / 100,
                    "longitude_east_360_deg": 120 + i,
                    "illuminated_time_fraction_pct": 10 + i,
                    "shadowed_time_fraction_pct": 90 - i,
                    "one_rms_sensitivity_low_illumination_fraction_pct": 9 + i,
                    "one_rms_sensitivity_high_illumination_fraction_pct": 11 + i,
                    "longest_continuous_sampled_shadow_hours": 4000 + i,
                } for i in range(9)],
                "central_observer_time_series": [{"utc": "2027-01-01T00:00:00Z"}] * 8761,
            },
            "release_gate": {
                "mission_interval_explicitly_supplied": False,
                "SPICE_kernels_loaded": True,
                "local_horizon_from_5m_DEM_computed": True,
                "terrain_uncertainty_propagated": True,
                "terrain_uncertainty_method": "deterministic one-RMS",
                "probabilistic_uncertainty_established": False,
                "independent_lunar_science_review": "awaiting",
                "operational_suitability": "not_established",
                "exploratory_calendar_year_baseline_computed": True,
            },
            "limitations": ["Hourly sampling can miss short events."],
        }

    def test_summary_projects_2027_results_without_central_hourly_series(self):
        summary = build_summary(self.report)
        self.assertEqual(summary["results"]["mean_illuminated_time_fraction_pct_across_observers"], 19.7821)
        self.assertEqual(summary["results"]["minimum_observer_illumination_fraction_pct"], 10.3869)
        self.assertEqual(summary["results"]["maximum_observer_illumination_fraction_pct"], 23.7073)
        self.assertEqual(len(summary["results"]["observer_summaries"]), 9)
        self.assertNotIn("central_observer_time_series", summary["results"])
        self.assertEqual(summary["mission_interval"]["time_steps_including_exact_end_if_needed"], 8761)
        self.assertFalse(summary["analysis_context"]["operator_supplied_mission_dates"])
        self.assertEqual(summary["release_gate"]["operational_suitability"], "not_established")

    def test_summary_rejects_wrong_year_or_operator_supplied_mission(self):
        bad = dict(self.report, analysis_context=dict(self.report["analysis_context"], calendar_year_utc=2028))
        with self.assertRaisesRegex(ValueError, "calendar year must be 2027"):
            build_summary(bad)
        bad = dict(self.report, analysis_context=dict(self.report["analysis_context"], operator_supplied_mission_dates=True))
        with self.assertRaisesRegex(ValueError, "operator-supplied"):
            build_summary(bad)

    def test_summary_rejects_missing_or_duplicate_checkpoint_observers(self):
        bad = dict(self.report, results=dict(self.report["results"], observer_summaries=self.report["results"]["observer_summaries"][:8]))
        with self.assertRaisesRegex(ValueError, "all nine"):
            build_summary(bad)
        dupes = [dict(x) for x in self.report["results"]["observer_summaries"]]
        dupes[-1]["sample_id"] = dupes[0]["sample_id"]
        bad = dict(self.report, results=dict(self.report["results"], observer_summaries=dupes))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            build_summary(bad)

    def test_summary_rejects_operational_clearance(self):
        bad = dict(self.report, release_gate=dict(self.report["release_gate"], operational_suitability="approved"))
        with self.assertRaisesRegex(ValueError, "must not establish operational"):
            build_summary(bad)


if __name__ == "__main__":
    unittest.main()
