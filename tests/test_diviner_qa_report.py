import unittest

from scripts.build_diviner_qa_report import build_report


class DivinerQaReportTests(unittest.TestCase):
    def source(self):
        return {
            "product": "Diviner PRP V2.0",
            "provider": "NASA LRO Diviner",
            "generated_at_utc": "2026-11-29T00:00:00Z",
            "source_semantics": {"product_context": "Model-derived first-year mapping data."},
            "results": {
                "declared_records": 100,
                "processed_records": 100,
                "south_polar_candidate_records": 20,
                "aoi_triangle_records": 4,
                "temperature_average_at_2cm_K": {
                    "count": 4, "minimum": 50, "p10": 60, "median": 100,
                    "mean": 100, "p90": 140, "maximum": 150,
                },
                "annual_maximum_surface_temperature_K": {
                    "count": 4, "minimum": 70, "p10": 80, "median": 200,
                    "mean": 200, "p90": 250, "maximum": 270,
                },
                "ice_depth_model": {
                    "valid_count": 2,
                    "censored_beyond_2_8738m_count": 1,
                    "invalid_negative_or_unreadable_count": 1,
                    "unexpected_above_threshold_count": 0,
                    "record_accounting": {"accounts_for_all_selected_triangles": True},
                    "valid_depth_range_m": [0, 2.8738],
                    "maximum": 2.0,
                    "median": 0.5,
                    "p90": 1.5,
                    "surface_stable_count": 1,
                    "invalid_constant": -999,
                },
            },
            "limitations": ["Thermal-model output, not direct ice detection."],
        }

    def test_censored_invalid_and_valid_records_are_accounted_separately(self):
        report = build_report(self.source())
        self.assertEqual(report["status"], "qa_accounting_passed_interpretation_limited")
        self.assertEqual(report["record_accounting"]["accounting_total"], 4)
        self.assertEqual(report["ice_depth_model_qa"]["censored_minus999_count"], 1)
        self.assertEqual(report["ice_depth_model_qa"]["invalid_negative_or_unreadable_count"], 1)
        self.assertEqual(report["uncertainty_and_validation_status"]["statistical_uncertainty_propagated"], False)

    def test_refuses_incomplete_record_accounting(self):
        source = self.source()
        source["results"]["ice_depth_model"]["invalid_negative_or_unreadable_count"] = 0
        report = build_report(source)
        self.assertEqual(report["status"], "qa_failed")
        self.assertIn("ice_depth_categories_account_for_every_aoi_triangle", report["failed_checks"])

    def test_does_not_treat_censored_values_as_surface_stable(self):
        report = build_report(self.source())
        self.assertEqual(report["ice_depth_model_qa"]["surface_stable_zero_count"], 1)
        self.assertIn("not a zero", report["ice_depth_model_qa"]["semantics"])

    def test_requires_all_aoi_triangles_in_temperature_summaries(self):
        source = self.source()
        source["results"]["temperature_average_at_2cm_K"]["count"] = 3
        report = build_report(source)
        self.assertEqual(report["status"], "qa_failed")


if __name__ == "__main__":
    unittest.main()
