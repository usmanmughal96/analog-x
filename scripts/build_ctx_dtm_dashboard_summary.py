#!/usr/bin/env python3
"""Project full CTX/MOLA processing output into a compact dashboard snapshot."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data/mars/nili_patera_ctx_dtm_processed.json"
DEFAULT_OUTPUT = ROOT / "data/mars/nili_patera_ctx_dtm_dashboard_summary.json"


def parse_provider_qa_numbers(qa_report: dict[str, Any]) -> dict[str, float | None]:
    """Read common USGS CTX QA values from the preserved provider text summary."""
    values = qa_report.get("key_values", {})
    aliases = {
        "mean_difference_m": ("Mean difference",),
        "median_difference_m": ("Median difference",),
        "standard_deviation_difference_m": (
            "StdDev of difference",
            "Standard deviation of difference",
        ),
    }
    result: dict[str, float | None] = {}
    for output_key, candidates in aliases.items():
        raw = next(
            (values.get(key) for key in candidates if values.get(key) is not None),
            None,
        )
        match = re.search(
            r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?",
            str(raw),
        ) if raw is not None else None
        result[output_key] = float(match.group(0)) if match else None
    return result


def build_summary(report: dict[str, Any]) -> dict[str, Any]:
    if report.get("status") != "processed_ctx_dtms_over_original_mola_aoi":
        raise ValueError("CTX processing report does not contain a completed original-AOI comparison")
    if not isinstance(report.get("products"), list) or not report["products"]:
        raise ValueError("CTX processing report contains no successfully processed products")
    quality = report.get("quality_review")
    if not isinstance(quality, dict):
        raise ValueError("CTX processing report is missing its provider-QA review summary")

    summary_products = []
    for product in report["products"]:
        comparison = product.get("original_mola_aoi_comparison")
        if not isinstance(comparison, dict):
            raise ValueError(f"Product {product.get('product_id')} is missing its original-AOI comparison")
        paired = comparison.get("paired_elevation_comparison_m")
        if not isinstance(paired, dict):
            raise ValueError(f"Product {product.get('product_id')} has no paired-elevation metrics")
        qa = product.get("qa_metrics", {})
        key_values = qa.get("key_values", {}) if isinstance(qa, dict) else {}
        numeric_qa = parse_provider_qa_numbers(qa) if isinstance(qa, dict) else {}
        screen = product.get("project_quality_screen")
        if not isinstance(screen, dict) or not screen.get("status"):
            raise ValueError(f"Product {product.get('product_id')} is missing project QA triage")
        overlap = product.get("catalogue_bbox_overlap_fraction_of_original_aoi")
        if (
            isinstance(overlap, bool)
            or not isinstance(overlap, (int, float))
            or not 0 <= float(overlap) <= 1
        ):
            raise ValueError(
                f"Product {product.get('product_id')} is missing valid original-AOI catalogue overlap"
            )
        summary_products.append({
            "product_id": product.get("product_id"),
            "catalogue_bbox_overlap_fraction": product.get(
                "catalogue_bbox_overlap_fraction_of_original_aoi"
            ),
            "source_posting_m": product.get("remote_cog_access", {}).get("source_pixel_size", [None])[0],
            "source_crs": product.get("remote_cog_access", {}).get("source_crs"),
            "source_vertical_tags": {
                key: value for key, value in product.get("remote_cog_access", {}).get("source_tags", {}).items()
                if key in {"GEOID", "AREA_OR_POINT"}
            },
            "project_quality_screen": screen,
            "qa_metrics": {
                "mean_difference_m": numeric_qa.get("mean_difference_m"),
                "median_difference_m": numeric_qa.get("median_difference_m"),
                "standard_deviation_difference_m": numeric_qa.get("standard_deviation_difference_m"),
                "source_text": {
                    "mean": key_values.get("Mean difference"),
                    "median": key_values.get("Median difference"),
                    "standard_deviation": key_values.get("StdDev of difference"),
                },
            },
            "original_mola_aoi_comparison": {
                key: comparison.get(key)
                for key in (
                    "ctx_valid_cells_on_mola_grid",
                    "ctx_valid_coverage_pct_of_original_aoi_mola_grid",
                    "paired_observed_ctx_mola_cells",
                    "paired_coverage_pct_of_original_aoi_mola_grid",
                    "paired_coverage_pct_of_observed_mola_cells",
                )
            } | {
                "paired_elevation_comparison_m": {
                    key: paired.get(key)
                    for key in (
                        "paired_cell_count",
                        "bias_dtm_minus_mola_m",
                        "mae_m",
                        "rmse_m",
                        "pearson_r",
                        "spearman_rho",
                        "constant_bias_decomposition",
                    )
                }
            },
            "spatial_block_residual_diagnostic": (
                {
                    "status": product.get("spatial_block_residual_diagnostic", {}).get("status"),
                    "block_grid": product.get("spatial_block_residual_diagnostic", {}).get("block_grid"),
                    "minimum_pairs_per_block": product.get("spatial_block_residual_diagnostic", {}).get("minimum_pairs_per_block"),
                    "total_paired_cells": product.get("spatial_block_residual_diagnostic", {}).get("total_paired_cells"),
                    "blocks_total": product.get("spatial_block_residual_diagnostic", {}).get("blocks_total"),
                    "blocks_with_summaries": product.get("spatial_block_residual_diagnostic", {}).get("blocks_with_summaries"),
                    "block_bias_range_m": product.get("spatial_block_residual_diagnostic", {}).get("block_bias_range_m"),
                    "blocks": [
                        {
                            key: block.get(key)
                            for key in (
                                "block_row",
                                "block_column",
                                "paired_cell_count",
                                "status",
                                "bias_dtm_minus_mola_m",
                                "median_difference_m",
                                "mae_m",
                                "rmse_m",
                                "difference_stddev_m",
                            )
                        }
                        for block in product.get("spatial_block_residual_diagnostic", {}).get("blocks", [])
                    ],
                    "limitations": product.get("spatial_block_residual_diagnostic", {}).get("limitations", []),
                }
                if isinstance(product.get("spatial_block_residual_diagnostic"), dict)
                else {"status": "awaiting_spatial_block_diagnostic"}
            ),
            "mola_control_csv": {
                "row_count": product.get("mola_control_csv", {}).get("row_count"),
                "coordinate_rows_inside_original_aoi": product.get("mola_control_csv", {}).get(
                    "coordinate_rows_inside_original_aoi"
                ),
            },
            "intersection_error_raster": (
                {
                    "status": product.get("intersection_error_raster", {}).get("status"),
                    "minimum": product.get("intersection_error_raster", {}).get("distribution", {}).get("minimum"),
                    "median": product.get("intersection_error_raster", {}).get("distribution", {}).get("median"),
                    "p90": product.get("intersection_error_raster", {}).get("distribution", {}).get("p90"),
                    "maximum": product.get("intersection_error_raster", {}).get("distribution", {}).get("maximum"),
                    "units": "provider/source units; not a calibrated vertical-accuracy interval",
                }
            ),
        })

    mola_grid = report.get("products", [{}])[0].get("original_mola_aoi_comparison", {}).get("mola_grid", {})
    cross = report.get("cross_product_consistency", {})
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "generated_at_utc": report.get("generated_at_utc"),
        "source": {
            "publisher": report.get("source", {}).get("publisher"),
            "collection": report.get("source", {}).get("collection"),
            "documentation": report.get("source", {}).get("collection_documentation"),
            "full_processing_report": "data/mars/nili_patera_ctx_dtm_processed.json",
            "generator": "scripts/build_ctx_dtm_dashboard_summary.py",
            "no_full_source_rasters_committed": True,
        },
        "status": report.get("status"),
        "original_mola_aoi": report.get("original_mola_aoi"),
        "catalogue_inventory": report.get("catalogue_inventory"),
        "mola_coverage": {
            "total_cells": mola_grid.get("total_cells"),
            "observed_cells": mola_grid.get("observed_cells"),
            "observed_cell_coverage_pct": mola_grid.get("observed_cell_coverage_pct"),
            "vertical_reference": mola_grid.get("vertical_reference"),
        },
        "quality_review": quality,
        "products": summary_products,
        "cross_product_consistency": {
            key: cross.get(key)
            for key in (
                "status",
                "common_cells",
                "common_coverage_pct_of_original_aoi_grid",
                "difference_product_2_minus_product_1_m",
                "independence_limit",
            )
        },
        "interpretation": report.get("interpretation", {}),
        "limitations": report.get("limitations", []),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = json.loads(args.input.read_text(encoding="utf-8"))
    summary = build_summary(report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(args.output),
        "processed_products": len(summary["products"]),
        "provider_qa_review_flagged": summary["quality_review"]["products_with_large_difference_flag"],
        "selected_products_flagged": summary["quality_review"]["selected_products_with_large_difference_flag"],
        "official_usgs_threshold": summary["quality_review"]["official_usgs_numeric_acceptance_threshold"],
    }, indent=2))


if __name__ == "__main__":
    main()
