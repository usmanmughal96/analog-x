#!/usr/bin/env python3
"""Build strict QA accounting for the Shackleton Diviner PRP summary."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/moon/shackleton_diviner_prp.json"
OUT = ROOT / "data/moon/shackleton_diviner_qa.json"
CENSORED_THRESHOLD_M = 2.8738


def build_report(source: dict[str, Any]) -> dict[str, Any]:
    result = source["results"]
    depth = result["ice_depth_model"]
    aoi_count = int(result["aoi_triangle_records"])
    valid_depths = int(depth["valid_count"])
    censored = int(depth["censored_beyond_2_8738m_count"])
    invalid = int(depth["invalid_negative_or_unreadable_count"])
    unexpected = int(depth["unexpected_above_threshold_count"])
    temp_avg = result["temperature_average_at_2cm_K"]
    temp_max = result["annual_maximum_surface_temperature_K"]
    spatial_bootstrap = result.get("spatial_block_bootstrap", {})
    spatial_categories = spatial_bootstrap.get("ice_depth_category_fraction_of_aoi_pct", {})
    exclusive_spatial_categories = [
        spatial_categories.get(key, {}).get("point_estimate")
        for key in ("valid", "censored", "invalid", "unexpected_above_threshold")
    ]
    category_partition_valid = (
        all(value is not None for value in exclusive_spatial_categories)
        and math.isclose(sum(float(value) for value in exclusive_spatial_categories), 100.0, rel_tol=0, abs_tol=0.001)
        and spatial_categories.get("surface_stable", {}).get("point_estimate") is not None
        and float(spatial_categories["surface_stable"]["point_estimate"])
            <= float(spatial_categories["valid"]["point_estimate"])
    )

    checks = {
        "all_declared_source_rows_processed": (
            int(result["processed_records"]) == int(result["declared_records"])
        ),
        "temperature_fields_cover_all_aoi_triangles": (
            int(temp_avg["count"]) == aoi_count
            and int(temp_max["count"]) == aoi_count
        ),
        "ice_depth_categories_account_for_every_aoi_triangle": (
            valid_depths + censored + invalid + unexpected == aoi_count
            and depth["record_accounting"]["accounts_for_all_selected_triangles"] is True
        ),
        "valid_ice_depth_range_is_within_product_threshold": (
            float(depth["valid_depth_range_m"][0]) >= 0
            and math.isclose(
                float(depth["valid_depth_range_m"][1]),
                CENSORED_THRESHOLD_M,
                rel_tol=0,
                abs_tol=1e-9,
            )
            and float(depth["maximum"]) <= CENSORED_THRESHOLD_M
        ),
        "censored_values_are_not_relabelled_as_zero": (
            int(depth["invalid_constant"]) == -999
            and censored > 0
            and int(depth["surface_stable_count"]) <= valid_depths
        ),
        "unexpected_above_threshold_values_absent": unexpected == 0,
        "spatial_block_bootstrap_present_and_reproducible": (
            spatial_bootstrap.get("status") == "computed_spatial_representativeness_only"
            and math.isclose(float(spatial_bootstrap.get("spatial_block_size_km", 0)), 5.0, rel_tol=0, abs_tol=1e-9)
            and int(spatial_bootstrap.get("spatial_block_count", 0)) >= 5
            and int(spatial_bootstrap.get("bootstrap_resamples_requested", 0)) >= 1000
            and int(spatial_bootstrap.get("aoi_triangle_count", 0)) == aoi_count
            and spatial_bootstrap.get("random_seed") == 20261129
            and category_partition_valid
        ),
    }
    failed = [name for name, passed in checks.items() if not passed]
    surface_fraction = (
        float(depth["surface_stable_count"]) / aoi_count * 100 if aoi_count else 0.0
    )
    report = {
        "schema_version": "1.0.0",
        "generated_at_utc": source.get("generated_at_utc"),
        "source_product": source.get("product"),
        "source_provider": source.get("provider"),
        "source_file": "data/moon/shackleton_diviner_prp.json",
        "source_product_context": source.get("source_semantics", {}).get("product_context"),
        "status": "qa_accounting_passed_interpretation_limited" if not failed else "qa_failed",
        "qa_checks": checks,
        "record_accounting": {
            "declared_source_rows": int(result["declared_records"]),
            "processed_source_rows": int(result["processed_records"]),
            "south_polar_candidate_rows": int(result["south_polar_candidate_records"]),
            "selected_aoi_triangles": aoi_count,
            "ice_depth_valid_numeric": valid_depths,
            "ice_depth_censored_minus999": censored,
            "ice_depth_invalid_negative_or_unreadable": invalid,
            "ice_depth_unexpected_above_threshold": unexpected,
            "accounting_total": valid_depths + censored + invalid + unexpected,
        },
        "thermal_model_summaries": {
            "annual_average_temperature_at_2cm_K": {
                "count": int(temp_avg["count"]),
                "minimum": float(temp_avg["minimum"]),
                "p10": float(temp_avg["p10"]),
                "median": float(temp_avg["median"]),
                "mean": float(temp_avg["mean"]),
                "p90": float(temp_avg["p90"]),
                "maximum": float(temp_avg["maximum"]),
            },
            "annual_maximum_surface_temperature_K": {
                "count": int(temp_max["count"]),
                "minimum": float(temp_max["minimum"]),
                "p10": float(temp_max["p10"]),
                "median": float(temp_max["median"]),
                "mean": float(temp_max["mean"]),
                "p90": float(temp_max["p90"]),
                "maximum": float(temp_max["maximum"]),
            },
        },
        "spatial_representativeness": spatial_bootstrap,
        "ice_depth_model_qa": {
            "valid_depth_count": valid_depths,
            "valid_depth_range_m": [
                float(depth["valid_depth_range_m"][0]),
                float(depth["valid_depth_range_m"][1]),
            ],
            "valid_depth_median_m": float(depth["median"]),
            "valid_depth_p90_m": float(depth["p90"]),
            "censored_minus999_count": censored,
            "censored_fraction_of_aoi_pct": round(censored / aoi_count * 100, 4),
            "invalid_negative_or_unreadable_count": invalid,
            "surface_stable_zero_count": int(depth["surface_stable_count"]),
            "surface_stable_fraction_of_all_aoi_pct": round(surface_fraction, 4),
            "censoring_threshold_m": CENSORED_THRESHOLD_M,
            "semantics": (
                "A valid numeric value is the modelled depth at which ice would sublimate "
                "at 1 kg m-2 per billion years. -999 means the depth exceeds 2.8738 m; "
                "it is censored, not a zero or missing-as-zero value. A valid zero means "
                "surface stability under the model criterion, not direct ice detection."
            ),
        },
        "uncertainty_and_validation_status": {
            "spatial_sampling_intervals_computed": (
                spatial_bootstrap.get("status") == "computed_spatial_representativeness_only"
            ),
            "spatial_sampling_uncertainty": (
                "5 km occupied-block bootstrap intervals computed for within-AOI spatial representativeness; "
                "they do not estimate Diviner model parameter uncertainty or instrumental measurement error."
            ),
            "thermal_model_parameter_uncertainty_propagated": False,
            "thermal_model_parameter_uncertainty": "not quantified in this summary",
            "terrain_registration_uncertainty": "not quantified in this summary",
            "illumination_time_dependence": "not modelled for a declared future mission interval",
            "independent_in_situ_validation": "none",
            "required_next_work": [
                "Retain per-triangle source values and quality flags; do not aggregate censored values into numeric depths.",
                "Review PRP model assumptions and fit/quality flags with an independent lunar thermal specialist.",
                "Propagate temperature, terrain, registration and illumination uncertainty through a documented ensemble.",
                "Compare any future local horizon/mission-date model against historical LROC WAC only as a consistency check.",
                "Do not infer exposed ice, abundance, thickness, access, extraction yield or reserves from this product alone.",
            ],
        },
        "limitations": list(source.get("limitations", [])) + [
            "This QA validates summary accounting and value semantics, not the underlying Diviner thermal model.",
            "Spatial-block intervals summarize finite-AOI representativeness only; model-parameter, fit, calibration and spatially correlated measurement uncertainty are not included.",
            "The analyst-defined comparison AOI is not a landing ellipse, resource block or rover traverse.",
        ],
        "release_gate": {
            "accounting_and_semantics": "passed" if not failed else "failed",
            "physical_resource_interpretation": "withheld_pending_independent_specialist_review",
            "resource_accessibility_or_reserves": "not_assessed",
        },
    }
    if failed:
        report["failed_checks"] = failed
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Verify committed QA output matches source-derived report.")
    args = parser.parse_args()
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    report = build_report(source)
    serialized = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != serialized:
            raise SystemExit("Diviner QA report is missing or stale; rerun scripts/build_diviner_qa_report.py")
        if report["status"] != "qa_accounting_passed_interpretation_limited":
            raise SystemExit("Diviner QA accounting failed")
        print("Diviner QA artifact is current; summary accounting passed and interpretation remains limited.")
        return
    OUT.write_text(serialized, encoding="utf-8")
    print(json.dumps({
        "output": str(OUT.relative_to(ROOT)),
        "status": report["status"],
        "checks_passed": sum(report["qa_checks"].values()),
        "checks_total": len(report["qa_checks"]),
        "aoi_triangles": report["record_accounting"]["selected_aoi_triangles"],
        "censored_depths": report["record_accounting"]["ice_depth_censored_minus999"],
        "invalid_depths": report["record_accounting"]["ice_depth_invalid_negative_or_unreadable"],
    }, indent=2))
    if report["status"] != "qa_accounting_passed_interpretation_limited":
        raise SystemExit("Diviner QA checks failed")


if __name__ == "__main__":
    main()
