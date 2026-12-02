import unittest

from scripts.build_ctx_dtm_dashboard_summary import build_summary, parse_provider_qa_numbers


class CtxDtmDashboardSummaryTests(unittest.TestCase):
    def setUp(self):
        self.report = {
            "generated_at_utc": "2026-11-30T17:00:00Z",
            "status": "processed_ctx_dtms_over_original_mola_aoi",
            "source": {
                "publisher": "USGS Astrogeology",
                "collection": "mro_ctx_controlled_usgs_dtms",
                "collection_documentation": "https://stac.astrogeology.usgs.gov/docs/data/mars/ctxdtms/",
            },
            "original_mola_aoi": {"name": "Test AOI", "bbox_wsen": [1, 2, 3, 4]},
            "catalogue_inventory": {
                "items_returned_for_original_aoi": 10,
                "items_in_wider_context": 3,
                "selected_product_count": 1,
                "selected_product_ids": ["CTX-A"],
            },
            "quality_review": {
                "status": "selected_products_require_provider_qa_review",
                "products_with_large_difference_flag": 10,
                "catalogue_products_with_retrieved_qa": 10,
                "selected_products_with_large_difference_flag": 1,
                "project_triage_flag_m": 50.0,
                "official_usgs_numeric_acceptance_threshold": None,
            },
            "products": [{
                "product_id": "CTX-A",
                "catalogue_bbox_overlap_fraction_of_original_aoi": 0.73,
                "remote_cog_access": {"source_pixel_size": [20.03, 20.03], "source_crs": "IAU_2015:49910", "source_tags": {"GEOID": "mola", "AREA_OR_POINT": "Area", "OTHER": "discard"}},
                "project_quality_screen": {
                    "status": "large_difference_review_required",
                    "absolute_mean_difference_m": 122.5,
                    "absolute_median_difference_m": 123.4,
                    "standard_deviation_difference_m": 9.5,
                    "official_usgs_numeric_acceptance_threshold": None,
                },
                "qa_metrics": {"key_values": {
                    "Mean difference": "122.5 meters",
                    "Median difference": "123.4 meters",
                    "StdDev of difference": "9.5 meters",
                }},
                "original_mola_aoi_comparison": {
                    "mola_grid": {
                        "total_cells": 1122,
                        "observed_cells": 567,
                        "observed_cell_coverage_pct": 50.5348,
                        "vertical_reference": {
                            "reference_system": "IAU2000; GMM3 areoid, degree/order 50",
                            "coordinate_system_name": "PLANETOCENTRIC",
                            "sample_unit": "METER",
                            "topography_cell_semantics": "Median observed topography within a 0.015625 degree cell.",
                            "observation_epoch": {
                                "start": "1997-09-15T19:10:00.000",
                                "stop": "2001-06-30T11:10:40.000",
                            },
                        },
                    },
                    "ctx_valid_cells_on_mola_grid": 398,
                    "ctx_valid_coverage_pct_of_original_aoi_mola_grid": 35.4724,
                    "paired_observed_ctx_mola_cells": 255,
                    "paired_coverage_pct_of_original_mola_aoi_grid": 22.7273,
                    "paired_coverage_pct_of_observed_mola_cells": 44.9735,
                    "paired_elevation_comparison_m": {
                        "paired_cell_count": 255,
                        "bias_dtm_minus_mola_m": 122.3774,
                        "mae_m": 122.3774,
                        "rmse_m": 122.8888,
                        "pearson_r": 0.995345,
                        "spearman_rho": 0.99396,
                        "constant_bias_decomposition": {
                            "status": "descriptive_constant_bias_decomposition_only",
                            "mean_bias_m": 122.3774,
                            "rmse_after_mean_bias_removal_m": 11.1997,
                            "paired_count": 255,
                        },
                    },
                },
                "spatial_block_residual_diagnostic": {
                    "status": "computed_spatial_block_bias_diagnostic_only",
                    "block_grid": [3, 3],
                    "minimum_pairs_per_block": 5,
                    "total_paired_cells": 255,
                    "blocks_total": 9,
                    "blocks_with_summaries": 8,
                    "block_bias_range_m": {"minimum": 118.0, "maximum": 129.0, "span": 11.0},
                    "blocks": [
                        {
                            "block_row": 0, "block_column": 0,
                            "paired_cell_count": 22, "status": "computed_descriptive_block_summary",
                            "bias_dtm_minus_mola_m": 118.0, "median_difference_m": 118.0,
                            "mae_m": 118.0, "rmse_m": 118.0, "difference_stddev_m": 0.0,
                        },
                        {
                            "block_row": 0, "block_column": 1,
                            "paired_cell_count": 0, "status": "insufficient_paired_cells_for_block_summary",
                            "bias_dtm_minus_mola_m": None, "median_difference_m": None,
                            "mae_m": None, "rmse_m": None, "difference_stddev_m": None,
                        },
                    ],
                    "limitations": ["Diagnostic only, not correction or independent validation."],
                },
                "mola_control_csv": {
                    "row_count": 7372,
                    "coordinate_rows_inside_original_aoi": 1070,
                },
                "intersection_error_raster": {
                    "status": "summarized_over_original_mola_aoi",
                    "distribution": {
                        "minimum": 0.69,
                        "median": 1.80,
                        "p90": 2.74,
                        "maximum": 3.62,
                    },
                },
            }],
            "cross_product_consistency": {
                "status": "computed_on_common_observed_mola_cells",
                "common_cells": 255,
                "common_coverage_pct_of_original_aoi_grid": 22.7273,
                "difference_product_2_minus_product_1_m": {
                    "bias_m": 1.8894,
                    "mae_m": 6.9147,
                    "rmse_m": 9.2956,
                },
                "independence_limit": "Both products are MOLA-controlled.",
            },
            "interpretation": {"not_rover_safety": "Not a safety result."},
            "limitations": ["No independent validation."],
        }

    def test_summary_projects_provider_qa_and_mola_coverage(self):
        summary = build_summary(self.report)
        self.assertEqual(summary["quality_review"]["products_with_large_difference_flag"], 10)
        self.assertIsNone(summary["quality_review"]["official_usgs_numeric_acceptance_threshold"])
        self.assertEqual(summary["mola_coverage"]["observed_cells"], 567)
        self.assertEqual(summary["mola_coverage"]["vertical_reference"]["reference_system"], "IAU2000; GMM3 areoid, degree/order 50")
        product = summary["products"][0]
        self.assertEqual(product["qa_metrics"]["mean_difference_m"], 122.5)
        self.assertEqual(product["qa_metrics"]["median_difference_m"], 123.4)
        self.assertEqual(product["catalogue_bbox_overlap_fraction"], 0.73)
        self.assertEqual(product["source_crs"], "IAU_2015:49910")
        self.assertEqual(product["source_vertical_tags"], {"GEOID": "mola", "AREA_OR_POINT": "Area"})
        self.assertEqual(
            product["original_mola_aoi_comparison"]["paired_elevation_comparison_m"]["rmse_m"],
            122.8888,
        )
        self.assertEqual(
            product["original_mola_aoi_comparison"]["paired_elevation_comparison_m"]["constant_bias_decomposition"]["rmse_after_mean_bias_removal_m"],
            11.1997,
        )
        spatial = product["spatial_block_residual_diagnostic"]
        self.assertEqual(spatial["status"], "computed_spatial_block_bias_diagnostic_only")
        self.assertEqual(spatial["blocks_with_summaries"], 8)
        self.assertEqual(spatial["block_bias_range_m"]["span"], 11.0)
        self.assertIsNone(spatial["blocks"][1]["bias_dtm_minus_mola_m"])

    def test_provider_qa_parser_handles_signs_decimals_and_scientific_notation(self):
        parsed = parse_provider_qa_numbers({
            "key_values": {
                "Mean difference": "+1.24521E+02 meters",
                "Median difference": "-12.345 m",
                "StdDev of difference": "9.46535",
            }
        })
        self.assertEqual(parsed["mean_difference_m"], 124.521)
        self.assertEqual(parsed["median_difference_m"], -12.345)
        self.assertEqual(parsed["standard_deviation_difference_m"], 9.46535)
        missing = parse_provider_qa_numbers({"key_values": {"Mean difference": "not published"}})
        self.assertIsNone(missing["mean_difference_m"])
        self.assertIsNone(missing["median_difference_m"])

    def test_summary_refuses_incomplete_or_unflagged_product_report(self):
        bad = dict(self.report, status="awaiting_data")
        with self.assertRaisesRegex(ValueError, "does not contain a completed"):
            build_summary(bad)
        bad = dict(self.report, quality_review=None)
        with self.assertRaisesRegex(ValueError, "missing its provider-QA review summary"):
            build_summary(bad)
        bad = dict(self.report, products=[dict(self.report["products"][0], project_quality_screen=None)])
        with self.assertRaisesRegex(ValueError, "missing project QA triage"):
            build_summary(bad)
        product = dict(self.report["products"][0])
        product.pop("catalogue_bbox_overlap_fraction_of_original_aoi")
        bad = dict(self.report, products=[product])
        with self.assertRaisesRegex(ValueError, "missing valid original-AOI catalogue overlap"):
            build_summary(bad)


if __name__ == "__main__":
    unittest.main()
