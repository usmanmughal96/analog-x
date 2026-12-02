import unittest

from scripts.build_quantitative_validation import build_public_robustness_report


class PublicRobustnessReportTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "generated_at_utc": "2026-11-30T12:00:00+00:00",
            "global_scan": {
                "tiles_processed": 100,
                "global_land_tile_inventory_total": 100,
                "candidate_windows_evaluated": 5000,
            },
            "targets": {},
            "documented_analog_reference_registry": {
                "status": "reference_context_registry_prepared",
                "case_count": 2,
                "target_counts": {"moon": 1, "mars": 1},
                "awaiting_independent_review": 2,
                "awaiting_verified_geospatial_footprint": 2,
                "independently_adjudicated_reference_cases": 0,
                "negative_control_count": 0,
                "external_spatial_reference_dataset_count": 1,
                "auc_eligible_labels": 0,
            },
            "usgs_analog_point_proximity": {
                "status": "nearest_candidate_centres_computed",
                "method": "Nearest centre only",
                "auc_eligible_labels": 0,
                "moon": {"points": [{
                    "source_object_id": 11,
                    "site_name": "Example",
                    "analog_type": "Volcanic",
                    "geometry_lon_lat": [1.0, 2.0],
                    "source_attribute_lat_lon": [2.0, 1.0],
                    "geometry_attribute_offset_km": 0.01,
                    "coordinate_review_required": False,
                    "nearest_shortlisted_candidate_from_feature_geometry": {
                        "candidate_id": "moon-a",
                        "candidate_global_sample_rank": 3,
                        "centre_distance_km": 10.0,
                    },
                    "nearest_shortlisted_candidate_from_source_attributes": {
                        "candidate_id": "moon-b",
                        "candidate_global_sample_rank": 4,
                        "centre_distance_km": 11.0,
                    },
                }]},
                "mars": {"points": [{
                    "source_object_id": 11,
                    "site_name": "Example",
                    "analog_type": "Volcanic",
                    "geometry_lon_lat": [1.0, 2.0],
                    "source_attribute_lat_lon": [2.0, 1.0],
                    "geometry_attribute_offset_km": 0.01,
                    "coordinate_review_required": False,
                    "nearest_shortlisted_candidate_from_feature_geometry": {
                        "candidate_id": "mars-a",
                        "candidate_global_sample_rank": 5,
                        "centre_distance_km": 20.0,
                    },
                    "nearest_shortlisted_candidate_from_source_attributes": {
                        "candidate_id": "mars-b",
                        "candidate_global_sample_rank": 6,
                        "centre_distance_km": 21.0,
                    },
                }]},
            },
            "ground_truth_validation": {
                "state": "not_available",
                "observations_total": 0,
                "independently_reviewed_observations": 0,
            },
        }
        for target in ("moon", "mars"):
            self.payload["targets"][target] = {
                "core_feature_weight_sensitivity": {
                    "candidate_pool_size": 1200,
                    "top_k": 25,
                    "scenario_count": 10,
                    "baseline_reproduction": {
                        "passed": True,
                        "max_absolute_score_difference": 0.0,
                    },
                    "summary": {
                        "top_k_overlap_min": 4,
                        "top_k_overlap_median": 15,
                        "top_k_overlap_max": 25,
                        "spearman_vs_published_core_min": 0.5,
                        "spearman_vs_published_core_median": 0.8,
                        "spearman_vs_published_core_max": 1.0,
                        "published_top_k_candidates_retained_in_every_scenario": (
                            ["stable-candidate"] if target == "moon" else []
                        ),
                    },
                    "weight_scenarios": [{
                        "scenario": "equal_weight_baseline",
                        "spearman_vs_published_core": 1.0,
                        "top_25_overlap_with_published_core": 25,
                    }],
                }
            }

    def test_projects_sensitivity_and_reference_counts(self):
        report = build_public_robustness_report(self.payload)
        self.assertEqual(report["ranking_sensitivity"]["moon"]["top_25_overlap"]["median"], 15)
        self.assertEqual(report["ranking_sensitivity"]["moon"]["stable_top_25_count"], 1)
        self.assertEqual(report["ranking_sensitivity"]["mars"]["stable_top_25_count"], 0)
        self.assertEqual(report["documented_analog_reference_registry"]["auc_eligible_labels"], 0)
        self.assertEqual(report["global_inventory"]["terrain_windows_evaluated"], 5000)

    def test_joins_moon_and_mars_nearest_centres_without_assigning_labels(self):
        report = build_public_robustness_report(self.payload)
        self.assertEqual(len(report["usgs_point_proximity"]["sites"]), 1)
        point = report["usgs_point_proximity"]["sites"][0]
        self.assertEqual(point["moon_nearest_from_geometry"]["candidate_id"], "moon-a")
        self.assertEqual(point["mars_nearest_from_geometry"]["candidate_id"], "mars-a")
        self.assertEqual(point["moon_nearest_from_attributes"]["centre_distance_km"], 11.0)
        self.assertFalse(point["coordinate_review_required"])
        self.assertEqual(report["usgs_point_proximity"]["auc_eligible_labels"], 0)

    def test_reports_empty_inputs_as_nonvalidated_not_as_success(self):
        report = build_public_robustness_report({
            "generated_at_utc": None,
            "global_scan": {},
            "targets": {},
            "documented_analog_reference_registry": {},
            "usgs_analog_point_proximity": {},
            "ground_truth_validation": {},
        })
        self.assertIsNone(report["ranking_sensitivity"]["moon"]["baseline_reproduction"]["max_absolute_score_difference"])
        self.assertEqual(report["field_validation"]["observations_total"], 0)
        self.assertIsNone(report["usgs_point_proximity"]["status"])


if __name__ == "__main__":
    unittest.main()
