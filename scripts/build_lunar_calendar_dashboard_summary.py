#!/usr/bin/env python3
"""Compact the full exploratory lunar SPICE baseline for the public dashboard."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data/moon/shackleton_2027_calendar_year_illumination_baseline.json"
DEFAULT_OUTPUT = ROOT / "data/moon/shackleton_2027_calendar_year_illumination_summary.json"


def build_summary(report: dict[str, Any]) -> dict[str, Any]:
    context = report.get("analysis_context", {})
    interval = report.get("mission_interval", {})
    gate = report.get("release_gate", {})
    results = report.get("results", {})
    if report.get("status") != "computed_exploratory_calendar_year_baseline":
        raise ValueError("Input is not a completed exploratory calendar-year lunar baseline")
    if context.get("calendar_year_utc") != 2027:
        raise ValueError("Lunar baseline calendar year must be 2027")
    if context.get("operator_supplied_mission_dates") is not False:
        raise ValueError("Calendar baseline must not claim an operator-supplied mission interval")
    if context.get("mission_designation") is not None:
        raise ValueError("Calendar baseline must not claim a mission designation")
    if interval.get("start_utc") != "2027-01-01T00:00:00Z" or interval.get("end_utc") != "2028-01-01T00:00:00Z":
        raise ValueError("Calendar baseline interval does not cover the exact 2027 UTC year")
    if interval.get("time_step_minutes") != 60:
        raise ValueError("Calendar baseline is expected to use hourly samples")
    observers = results.get("observer_summaries")
    if not isinstance(observers, list) or len(observers) != 9:
        raise ValueError("Calendar baseline must include all nine local-horizon checkpoints")
    if results.get("observer_count") != 9:
        raise ValueError("Reported observer count must equal nine")
    if gate.get("mission_interval_explicitly_supplied") is not False:
        raise ValueError("Release gate must identify the interval as not operator-supplied")
    if gate.get("operational_suitability") != "not_established":
        raise ValueError("Calendar baseline must not establish operational suitability")

    required_numeric = (
        "mean_illuminated_time_fraction_pct_across_observers",
        "mean_one_rms_sensitivity_low_illumination_fraction_pct",
        "mean_one_rms_sensitivity_high_illumination_fraction_pct",
        "minimum_observer_illumination_fraction_pct",
        "median_observer_illumination_fraction_pct",
        "maximum_observer_illumination_fraction_pct",
    )
    for key in required_numeric:
        value = results.get(key)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not 0 <= float(value) <= 100
        ):
            raise ValueError(f"Lunar baseline is missing a valid percentage for {key}")

    observer_projection = []
    seen = set()
    for row in observers:
        if not isinstance(row, dict) or not isinstance(row.get("sample_id"), str):
            raise ValueError("Every lunar observer summary requires a sample_id")
        sample_id = row["sample_id"]
        if sample_id in seen:
            raise ValueError(f"Duplicate lunar observer sample_id: {sample_id}")
        seen.add(sample_id)
        percent = row.get("illuminated_time_fraction_pct")
        if isinstance(percent, bool) or not isinstance(percent, (int, float)) or not 0 <= float(percent) <= 100:
            raise ValueError(f"Observer {sample_id} has an invalid illumination fraction")
        observer_projection.append({
            key: row.get(key)
            for key in (
                "sample_id",
                "latitude_planetocentric_deg",
                "longitude_east_360_deg",
                "illuminated_time_fraction_pct",
                "shadowed_time_fraction_pct",
                "one_rms_sensitivity_low_illumination_fraction_pct",
                "one_rms_sensitivity_high_illumination_fraction_pct",
                "longest_continuous_sampled_shadow_hours",
            )
        })

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": "computed_exploratory_calendar_year_baseline",
        "generated_at_utc": report.get("generated_at_utc"),
        "source": {
            "full_report_artifact": "shackleton-2027-calendar-year-illumination-baseline",
            "builder": "scripts/build_lunar_calendar_dashboard_summary.py",
            "sampling": "Hourly endpoint-inclusive SPICE sampling using pinned kernels.",
            "note": "The full 8,761-sample central-observer time series is retained as a CI artifact; the dashboard reads this compact summary."
        },
        "analysis_context": context,
        "mission_interval": {
            key: interval.get(key)
            for key in (
                "start_utc",
                "end_utc",
                "time_step_minutes",
                "time_steps_including_exact_end_if_needed",
                "time_basis",
                "ephemeris_time_basis",
                "purpose",
            )
        },
        "results": {
            key: results.get(key)
            for key in required_numeric + ("observer_count",)
        } | {
            "observer_summaries": observer_projection,
        },
        "release_gate": {
            key: gate.get(key)
            for key in (
                "mission_interval_explicitly_supplied",
                "SPICE_kernels_loaded",
                "local_horizon_from_5m_DEM_computed",
                "terrain_uncertainty_propagated",
                "terrain_uncertainty_method",
                "probabilistic_uncertainty_established",
                "independent_lunar_science_review",
                "operational_suitability",
                "exploratory_calendar_year_baseline_computed",
            )
        },
        "limitations": report.get("limitations", []),
        "interpretation": [
            "This is a 2027 calendar-year research baseline, not an operator-supplied mission window.",
            "Percentages summarize nine discrete local-horizon checkpoints within the Site04 16 km DEM, not a continuous illumination map for the complete Shackleton comparison AOI.",
            "Hourly sampling can miss shorter illumination and shadow events between samples.",
            "The one-RMS low/high values are deterministic opposing terrain-sensitivity scenarios, not probabilistic confidence intervals.",
            "The baseline does not establish PSR boundaries, surface ice, accessible resources, power adequacy, landing safety, rover traversability or operational suitability.",
        ],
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
        "status": summary["status"],
        "mean_illumination_pct": summary["results"]["mean_illuminated_time_fraction_pct_across_observers"],
        "checkpoint_min_pct": summary["results"]["minimum_observer_illumination_fraction_pct"],
        "checkpoint_max_pct": summary["results"]["maximum_observer_illumination_fraction_pct"],
        "observers": summary["results"]["observer_count"],
        "mission_dates_supplied": summary["analysis_context"]["operator_supplied_mission_dates"],
        "operational_suitability": summary["release_gate"]["operational_suitability"],
    }, indent=2))


if __name__ == "__main__":
    main()
