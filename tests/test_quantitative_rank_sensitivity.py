import unittest

from scripts.build_quantitative_validation import (
    blend_rank_sensitivity,
    documented_analog_reference_report,
    feature_weight_sensitivity,
)


class RankSensitivityTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"id": "a", "core_terrain_index": 99.0, "secondary_diagnostic_index": 10.0},
            {"id": "b", "core_terrain_index": 90.0, "secondary_diagnostic_index": 80.0},
            {"id": "c", "core_terrain_index": 70.0, "secondary_diagnostic_index": 95.0},
            {"id": "d", "core_terrain_index": 10.0, "secondary_diagnostic_index": 99.0},
        ]

    def test_endpoints_match_the_declared_core_and_secondary_orders(self):
        report = blend_rank_sensitivity(self.rows, top_k=2)
        self.assertEqual(report["status"], "computed_diagnostic_only")
        self.assertEqual(len(report["weight_trials"]), 11)
        low_core = report["weight_trials"][0]
        high_core = report["weight_trials"][-1]
        self.assertEqual(low_core["top_candidates"], ["d", "c"])
        self.assertEqual(high_core["top_candidates"], ["a", "b"])
        self.assertEqual(high_core["top_2_overlap_with_core"], 2)

    def test_candidate_selection_frequency_is_reproducible(self):
        first = blend_rank_sensitivity(self.rows, top_k=2)
        second = blend_rank_sensitivity(self.rows, top_k=2)
        self.assertEqual(first, second)
        self.assertEqual(first["summary"]["trial_count"], 11)
        self.assertTrue(first["limitations"])

    def test_rejects_duplicate_candidate_ids(self):
        rows = self.rows + [dict(self.rows[0])]
        with self.assertRaisesRegex(ValueError, "unique candidate IDs"):
            blend_rank_sensitivity(rows)

    def test_rejects_nonfinite_scores(self):
        rows = [dict(self.rows[0]), dict(self.rows[1])]
        rows[0]["core_terrain_index"] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite"):
            blend_rank_sensitivity(rows)


if __name__ == "__main__":
    unittest.main()


class FeatureWeightSensitivityTests(unittest.TestCase):
    def setUp(self):
        self.reference = {
            "median_slope_deg": 8.0,
            "p90_slope_deg": 18.0,
            "p90_local_relief_m": 80.0,
        }
        self.scales = {
            "median_slope_deg": 4.0,
            "p90_slope_deg": 8.0,
            "p90_local_relief_m": 40.0,
        }
        self.keys = list(self.reference)
        raw = [
            ("a", 8.1, 18.1, 81.0),
            ("b", 9.0, 18.0, 80.0),
            ("c", 8.0, 20.0, 95.0),
            ("d", 12.0, 26.0, 120.0),
            ("e", 6.0, 15.0, 65.0),
        ]
        self.rows = []
        for candidate_id, median, p90, relief in raw:
            terrain = {
                "median_slope_deg": median,
                "p90_slope_deg": p90,
                "p90_local_relief_m": relief,
            }
            gap = sum(
                abs(terrain[key] - self.reference[key]) / self.scales[key]
                for key in self.keys
            ) / len(self.keys)
            self.rows.append({
                "id": candidate_id,
                "core_terrain_index": round(100.0 * __import__("math").exp(-gap), 4),
                "secondary_diagnostic_index": 50.0,
                "terrain": terrain,
            })

    def test_equal_weight_reproduces_published_score_and_runs_feature_perturbations(self):
        report = feature_weight_sensitivity(
            self.rows, self.reference, self.scales, self.keys, top_k=3
        )
        self.assertEqual(report["status"], "computed_feature_weight_diagnostic_only")
        self.assertTrue(report["baseline_reproduction"]["passed"])
        self.assertEqual(report["baseline_reproduction"]["max_absolute_score_difference"], 0.0)
        self.assertEqual(report["scenario_count"], 10)
        self.assertEqual(report["top_k"], 3)
        self.assertIsNotNone(report["summary"]["spearman_vs_published_core_max"])
        self.assertGreaterEqual(report["summary"]["spearman_vs_published_core_max"], report["summary"]["spearman_vs_published_core_median"])
        names = {trial["scenario"] for trial in report["weight_scenarios"]}
        self.assertIn("exclude_median_slope_deg", names)
        self.assertIn("upweight_p90_slope_deg_2x", names)
        self.assertIn("downweight_p90_local_relief_m_0_5x", names)
        self.assertTrue(report["limitations"])

    def test_feature_perturbation_is_deterministic(self):
        first = feature_weight_sensitivity(
            self.rows, self.reference, self.scales, self.keys, top_k=3
        )
        second = feature_weight_sensitivity(
            self.rows, self.reference, self.scales, self.keys, top_k=3
        )
        self.assertEqual(first, second)

    def test_baseline_formula_mismatch_withholds_perturbation(self):
        rows = [dict(row) for row in self.rows]
        rows[0] = dict(rows[0], core_terrain_index=rows[0]["core_terrain_index"] + 1.0)
        report = feature_weight_sensitivity(
            rows, self.reference, self.scales, self.keys, top_k=3
        )
        self.assertEqual(report["status"], "baseline_formula_mismatch")
        self.assertNotIn("weight_scenarios", report)

    def test_missing_feature_or_nonpositive_scale_is_rejected(self):
        rows = [dict(row) for row in self.rows]
        rows[0] = dict(rows[0], terrain={"median_slope_deg": 8.1})
        with self.assertRaisesRegex(ValueError, "missing/non-finite feature input"):
            feature_weight_sensitivity(rows, self.reference, self.scales, self.keys)
        with self.assertRaisesRegex(ValueError, "Feature scale must be positive"):
            feature_weight_sensitivity(
                self.rows, self.reference, {**self.scales, "median_slope_deg": 0}, self.keys
            )


class DocumentedAnalogReferenceTests(unittest.TestCase):
    def setUp(self):
        self.registry = {
            "schema_version": "1.0.0",
            "cases": [{
                "case_id": "NASA-MARS-TEST-001",
                "target": "mars",
                "site_name": "Test analog context",
                "task": "A narrowly scoped instrument rehearsal",
                "sources": [{
                    "publisher": "NASA",
                    "url": "https://www.nasa.gov/example",
                }],
                "benchmark_label": None,
                "review_status": "awaiting_independent_adjudication",
                "geospatial_footprint_status": "not_verified",
            }],
            "negative_controls": [],
        }

    def test_reference_context_is_not_counted_as_an_auc_label(self):
        report = documented_analog_reference_report(self.registry)
        self.assertEqual(report["status"], "reference_context_registry_prepared")
        self.assertEqual(report["case_count"], 1)
        self.assertEqual(report["target_counts"]["mars"], 1)
        self.assertEqual(report["auc_eligible_labels"], 0)
        self.assertEqual(report["independently_adjudicated_reference_cases"], 0)
        self.assertEqual(report["awaiting_verified_geospatial_footprint"], 1)

    def test_registry_rejects_synthetic_or_preassigned_labels(self):
        case = dict(self.registry["cases"][0], benchmark_label="positive")
        registry = dict(self.registry, cases=[case])
        with self.assertRaisesRegex(ValueError, "benchmark_label must remain null"):
            documented_analog_reference_report(registry)

    def test_registry_rejects_non_https_or_unattributed_sources(self):
        case = dict(self.registry["cases"][0])
        case["sources"] = [{"publisher": "NASA", "url": "http://example.com"}]
        registry = dict(self.registry, cases=[case])
        with self.assertRaisesRegex(ValueError, "publisher and HTTPS URL"):
            documented_analog_reference_report(registry)

    def test_spatial_dataset_requires_doi_and_https_url(self):
        registry = dict(
            self.registry,
            external_spatial_reference_datasets=[{
                "title": "USGS analog site layer",
                "doi": "10.5066/example",
                "url": "https://data.usgs.gov/example",
            }],
        )
        report = documented_analog_reference_report(registry)
        self.assertEqual(report["external_spatial_reference_dataset_count"], 1)
        registry["external_spatial_reference_datasets"][0]["url"] = "http://example.com"
        with self.assertRaisesRegex(ValueError, "title, DOI and HTTPS URL"):
            documented_analog_reference_report(registry)

    def test_hard_negative_requires_task_specific_failure_and_sources(self):
        control = {
            "case_id": "NEG-001",
            "target": "mars",
            "site_name": "Plausible lookalike",
            "task": "Evaporite mapping",
            "failure_criterion": "Independent geology evidence shows no evaporite unit in the defined footprint",
            "geospatial_footprint_ref": "independent map polygon or DOI",
            "sources": [{"publisher": "USGS", "url": "https://www.usgs.gov/example"}],
            "benchmark_label": None,
        }
        report = documented_analog_reference_report(
            dict(self.registry, negative_controls=[control])
        )
        self.assertEqual(report["negative_control_count"], 1)
        control["failure_criterion"] = ""
        with self.assertRaisesRegex(ValueError, "requires failure_criterion"):
            documented_analog_reference_report(
                dict(self.registry, negative_controls=[control])
            )


