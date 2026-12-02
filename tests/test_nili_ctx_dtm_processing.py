import unittest

import numpy as np

from scripts.process_nili_patera_ctx_dtms import (
    AOI,
    overlap_fraction,
    parse_mola_csv,
    parse_qa_metrics,
    mola_aoi_window,
    select_core_products,
    select_products_by_qa,
    trusted_asset_href,
    classify_published_qa,
    summarize_bias_removed_residuals,
    summarize_spatial_block_residuals,
    summarize_mola_vertical_reference,
)


class NiliCtxDtmProcessingTests(unittest.TestCase):
    def test_mola_pds_reference_metadata_is_preserved_and_limited(self):
        result = summarize_mola_vertical_reference({
            "scaling_factor": 1.0,
            "offset": 0.0,
            "label": {
                "DATA_SET_ID": "MGS-M-MOLA-5-MEGDR-L3-V1.0",
                "PRODUCT_ID": "MEGT90N000GB.IMG",
                "PRODUCT_VERSION_ID": "2.0",
                "PRODUCT_CREATION_TIME": "2003-03-21T01:00:00",
                "INSTRUMENT_ID": "MOLA",
                "TARGET_NAME": "MARS",
                "COORDINATE_SYSTEM_TYPE": "BODY-FIXED ROTATING",
                "COORDINATE_SYSTEM_NAME": "PLANETOCENTRIC",
                "MAP_RESOLUTION": "64.0 <PIXEL/DEGREE>",
                "MAP_SCALE": "0.926 <KM/PIXEL>",
                "UNIT": "METER",
                "SAMPLE_TYPE": "MSB_INTEGER",
                "SAMPLE_BITS": "16",
                "DESCRIPTION": "Topographic map; median observed topography per bin.",
                "START_TIME": "1997-09-15T19:10:00.000",
                "STOP_TIME": "2001-06-30T11:10:40.000",
            },
        })
        self.assertEqual(result["reference_system"], "IAU2000; GMM3 areoid, degree/order 50, according to the PDS label.")
        self.assertEqual(result["sample_unit"], "METER")
        self.assertEqual(result["coordinate_system_name"], "PLANETOCENTRIC")
        self.assertEqual(result["map_resolution_pixels_per_degree"], "64.0 <PIXEL/DEGREE>")
        self.assertEqual(result["observation_epoch"]["stop"], "2001-06-30T11:10:40.000")
        self.assertIn("Median observed topography", result["topography_cell_semantics"])
        self.assertTrue(any("positive-count cells still contain median" in item.lower() for item in result["interpretation_limits"]))
        with self.assertRaisesRegex(ValueError, "label metadata is missing"):
            summarize_mola_vertical_reference({"label": None})

    def test_bbox_overlap_fraction_is_spherical_and_bounded(self):
        self.assertAlmostEqual(overlap_fraction(AOI), 1.0, places=10)
        self.assertEqual(overlap_fraction([70, 10, 71, 11]), 0.0)
        self.assertGreater(overlap_fraction([66.7, 8.5, 67.2, 9.2]), 0.0)
        self.assertLess(overlap_fraction([66.7, 8.5, 67.2, 9.2]), 1.0)

    def test_selects_only_original_aoi_matches_and_ranks_by_overlap(self):
        discovery = {
            "interpretation": {"status": "catalogue_complete_for_both_queries"},
            "items": [
                {
                    "id": "context-only",
                    "bbox": [67.3, 8.5, 68.0, 9.2],
                    "original_mola_aoi_stac_intersection": False,
                    "assets": {"dtm": {"href": "https://astrogeo-ard.s3-us-west-2.amazonaws.com/a.tif"}},
                },
                {
                    "id": "partial",
                    "bbox": [67.0, 8.7, 67.5, 9.2],
                    "original_mola_aoi_stac_intersection": True,
                    "assets": {"dtm": {"href": "https://astrogeo-ard.s3-us-west-2.amazonaws.com/b.tif"}},
                },
                {
                    "id": "near-complete",
                    "bbox": [66.7, 8.5, 67.3, 9.2],
                    "original_mola_aoi_stac_intersection": True,
                    "assets": {"dtm": {"href": "https://astrogeo-ard.s3-us-west-2.amazonaws.com/c.tif"}},
                },
            ],
        }
        rows = select_core_products(discovery, max_products=2)
        self.assertEqual([row["id"] for row in rows], ["near-complete", "partial"])
        self.assertGreater(rows[0]["aoi_bbox_overlap_fraction"], rows[1]["aoi_bbox_overlap_fraction"])
        self.assertEqual(len(select_core_products(discovery, max_products=1)), 1)

    def test_provider_qa_selects_lowest_absolute_mean_with_overlap_gate(self):
        discovery = {
            "items": [
                {
                    "id": product_id,
                    "original_mola_aoi_stac_intersection": True,
                    "bbox": bbox,
                    "assets": {"dtm": {"href": "https://astrogeo-ard.s3-us-west-2.amazonaws.com/test.tif"}},
                }
                for product_id, bbox in [
                    ("higher-qa-coverage", [66.7, 8.5, 67.3, 9.2]),
                    ("best-qa", [66.8, 8.6, 67.3, 9.2]),
                    ("too-small", [67.2, 8.8, 67.3, 9.2]),
                ]
            ]
        }
        inventory = [
            {
                "product_id": "higher-qa-coverage",
                "status": "retrieved",
                "catalogue_bbox_overlap_fraction": 0.90,
                "published_qa_numeric_summary": {
                    "mean_difference_m": 80.0,
                    "standard_deviation_difference_m": 20.0,
                },
            },
            {
                "product_id": "best-qa",
                "status": "retrieved",
                "catalogue_bbox_overlap_fraction": 0.60,
                "published_qa_numeric_summary": {
                    "mean_difference_m": -3.0,
                    "standard_deviation_difference_m": 4.0,
                },
            },
            {
                "product_id": "too-small",
                "status": "retrieved",
                "catalogue_bbox_overlap_fraction": 0.05,
                "published_qa_numeric_summary": {
                    "mean_difference_m": 0.5,
                    "standard_deviation_difference_m": 1.0,
                },
            },
        ]
        selected, method = select_products_by_qa(discovery, inventory, max_products=2)
        self.assertEqual([row["id"] for row in selected], ["best-qa", "higher-qa-coverage"])
        self.assertAlmostEqual(selected[0]["aoi_bbox_overlap_fraction"], 0.60)
        self.assertAlmostEqual(selected[1]["aoi_bbox_overlap_fraction"], 0.90)
        self.assertIn("provider QA", method)
        self.assertNotIn("too-small", [row["id"] for row in selected])

    def test_incomplete_catalogue_discovery_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not complete"):
            select_core_products({"interpretation": {"status": "catalogue_search_incomplete"}, "items": []})

    def test_asset_host_is_allowlisted(self):
        item = {"id": "good", "assets": {"dtm": {"href": "https://astrogeo-ard.s3-us-west-2.amazonaws.com/a.tif"}}}
        self.assertTrue(trusted_asset_href(item, "dtm").endswith("/a.tif"))
        bad = {"id": "bad", "assets": {"dtm": {"href": "https://evil.example/a.tif"}}}
        with self.assertRaisesRegex(ValueError, "outside verified USGS asset host"):
            trusted_asset_href(bad, "dtm")

    def test_qa_metrics_are_preserved_without_assuming_numeric_semantics(self):
        report = parse_qa_metrics("Mean error: 1.5\nN Points = 23\nPlain metadata line")
        self.assertEqual(report["line_count"], 3)
        self.assertEqual(report["key_values"]["Mean error"], "1.5")
        self.assertEqual(report["key_values"]["N Points"], "23")
        self.assertIn("Plain metadata line", report["text_excerpt"])

    def test_published_qa_metrics_numeric_summary_is_parsed_without_rewriting_source(self):
        from scripts.process_nili_patera_ctx_dtms import qa_numeric_summary

        report = parse_qa_metrics(
            "Max difference: 283.744 meters\n"
            "Min difference: -70.7225 meters\n"
            "Mean difference: 124.617 meters\n"
            "StdDev of difference: 12.7847 meters\n"
            "Median difference: 125.253 meters\n"
        )
        numeric = qa_numeric_summary(report)
        self.assertEqual(numeric["maximum_difference_m"], 283.744)
        self.assertEqual(numeric["minimum_difference_m"], -70.7225)
        self.assertEqual(numeric["mean_difference_m"], 124.617)
        self.assertEqual(numeric["standard_deviation_difference_m"], 12.7847)
        self.assertEqual(numeric["median_difference_m"], 125.253)
        self.assertIn("124.617 meters", report["text_excerpt"])

    def test_mola_csv_coordinate_rows_are_counted_inside_original_aoi(self):
        text = (
            "latitude,longitude_east,elevation_m\n"
            "8.9,67.0,100\n"
            "8.4,67.0,101\n"
            "8.9,68.0,102\n"
            "not-a-lat,67.0,103\n"
        )
        report = parse_mola_csv(text)
        self.assertEqual(report["row_count"], 4)
        self.assertEqual(report["latitude_column"], "latitude")
        self.assertEqual(report["longitude_column"], "longitude_east")
        self.assertEqual(report["rows_with_valid_coordinates"], 3)
        self.assertEqual(report["coordinate_rows_inside_original_aoi"], 1)

    def test_mola_aoi_grid_indices_match_existing_core_window(self):
        self.assertEqual(mola_aoi_window(), (5174, 5207, 4271, 4305))
        rows = mola_aoi_window()
        self.assertEqual((rows[1] - rows[0], rows[3] - rows[2]), (33, 34))

    def test_project_qa_screen_flags_large_mean_median_and_spread(self):
        result = classify_published_qa({
            "mean_difference_m": 122.5,
            "median_difference_m": 123.4,
            "standard_deviation_difference_m": 9.5,
        })
        self.assertEqual(result["status"], "large_difference_review_required")
        self.assertGreaterEqual(result["absolute_mean_difference_m"], 50.0)
        self.assertIsNone(result["official_usgs_numeric_acceptance_threshold"])
        self.assertIn("absolute_mean_difference_m_at_or_above_50m", result["reasons"])
        self.assertIn("absolute_median_difference_m_at_or_above_50m", result["reasons"])

    def test_project_qa_screen_is_not_a_hidden_acceptance_gate(self):
        result = classify_published_qa({
            "mean_difference_m": 2.1,
            "median_difference_m": -1.4,
            "standard_deviation_difference_m": 4.0,
        })
        self.assertEqual(result["status"], "no_project_triage_flag_not_a_quality_pass")
        self.assertIsNone(result["official_usgs_numeric_acceptance_threshold"])
        self.assertIn("not a USGS pass/fail threshold", result["note"])

    def test_project_qa_screen_withholds_interpretation_when_metrics_missing(self):
        result = classify_published_qa({
            "mean_difference_m": None,
            "median_difference_m": 2.0,
            "standard_deviation_difference_m": 3.0,
        })
        self.assertEqual(result["status"], "not_assessable_missing_provider_qa_metrics")
        self.assertEqual(result["missing_metrics"], ["mean_difference_m"])

    def test_bias_removed_residual_is_diagnostic_and_does_not_mutate_arrays(self):
        reference = np.asarray([100.0, 110.0, 120.0, 130.0])
        candidate = reference + np.asarray([120.0, 121.0, 122.0, 123.0])
        reference_before = reference.copy()
        candidate_before = candidate.copy()
        result = summarize_bias_removed_residuals(reference, candidate)
        self.assertEqual(result["status"], "descriptive_constant_bias_decomposition_only")
        self.assertAlmostEqual(result["mean_bias_m"], 121.5, places=6)
        self.assertEqual(result["rmse_after_mean_bias_removal_m"], 1.118)
        self.assertEqual(result["paired_count"], 4)
        np.testing.assert_array_equal(reference, reference_before)
        np.testing.assert_array_equal(candidate, candidate_before)
        self.assertIn("not a corrected DTM", result["interpretation"])

    def test_bias_removed_residual_handles_no_valid_pairs_and_shape_mismatch(self):
        empty = summarize_bias_removed_residuals(
            np.asarray([np.nan, np.nan]), np.asarray([1.0, 2.0])
        )
        self.assertEqual(empty["status"], "no_paired_finite_values")
        self.assertEqual(empty["paired_count"], 0)
        with self.assertRaisesRegex(ValueError, "identical shapes"):
            summarize_bias_removed_residuals(np.zeros((2,)), np.zeros((3,)))

    def test_spatial_block_residuals_detect_region_to_region_bias_variation(self):
        reference = np.zeros((6, 6), dtype=np.float64)
        candidate = np.zeros((6, 6), dtype=np.float64)
        candidate[:3, :3] = 10.0
        candidate[:3, 3:] = 20.0
        candidate[3:, :3] = 30.0
        candidate[3:, 3:] = 40.0
        paired = np.ones((6, 6), dtype=bool)
        report = summarize_spatial_block_residuals(
            reference, candidate, paired,
            block_rows=2, block_columns=2, minimum_pairs_per_block=5,
        )
        self.assertEqual(report["status"], "computed_spatial_block_bias_diagnostic_only")
        self.assertEqual(report["total_paired_cells"], 36)
        self.assertEqual(report["blocks_with_summaries"], 4)
        self.assertEqual(report["block_bias_range_m"], {
            "minimum": 10.0, "maximum": 40.0, "span": 30.0
        })
        self.assertEqual(
            [row["bias_dtm_minus_mola_m"] for row in report["blocks"]],
            [10.0, 20.0, 30.0, 40.0],
        )
        self.assertTrue(any("not a correction" in item.lower() for item in report["limitations"]))

    def test_spatial_block_diagnostic_withholds_sparse_blocks_and_rejects_bad_shapes(self):
        reference = np.zeros((6, 6), dtype=np.float64)
        candidate = reference + 12.0
        paired = np.zeros((6, 6), dtype=bool)
        paired[0, 0] = True
        paired[0, 1] = True
        paired[1, 0] = True
        paired[1, 1] = True
        report = summarize_spatial_block_residuals(
            reference, candidate, paired,
            block_rows=2, block_columns=2, minimum_pairs_per_block=5,
        )
        self.assertEqual(report["status"], "insufficient_paired_support_for_spatial_block_diagnostic")
        self.assertEqual(report["blocks_with_summaries"], 0)
        self.assertEqual(report["blocks"][0]["status"], "insufficient_paired_cells_for_block_summary")
        with self.assertRaisesRegex(ValueError, "identical shapes"):
            summarize_spatial_block_residuals(reference, candidate[:3, :3], paired)
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            summarize_spatial_block_residuals(reference, candidate, paired, block_rows=7)


if __name__ == "__main__":
    unittest.main()
