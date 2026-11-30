#!/usr/bin/env python3
"""Build an explicitly non-mission, calendar-year Shackleton illumination baseline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

from scripts.model_shackleton_mission_illumination import (
    run_model,
    validate_interval,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data/moon/shackleton_2027_calendar_year_illumination_baseline.json"


def build_calendar_year_baseline(
    year: int,
    step_minutes: int = 60,
    *,
    model_runner: Callable[[str, str, int], dict[str, Any]] = run_model,
) -> dict[str, Any]:
    """Run an exploratory full-calendar-year sample, explicitly not a mission plan."""
    if isinstance(year, bool) or not isinstance(year, int) or not 2000 <= year <= 2099:
        raise ValueError("Calendar baseline year must be an integer from 2000 to 2099")
    start_utc = f"{year:04d}-01-01T00:00:00Z"
    end_utc = f"{year + 1:04d}-01-01T00:00:00Z"
    validate_interval(start_utc, end_utc, step_minutes)

    report = model_runner(start_utc, end_utc, step_minutes)
    if not isinstance(report, dict) or not isinstance(report.get("results"), dict):
        raise ValueError("SPICE model did not return its expected results object")
    report = dict(report)
    report["status"] = "computed_exploratory_calendar_year_baseline"
    report["analysis_context"] = {
        "type": "exploratory_calendar_year_baseline",
        "calendar_year_utc": year,
        "operator_supplied_mission_dates": False,
        "mission_designation": None,
        "intended_use": (
            "Temporal reference for research and software validation before an operator "
            "supplies an actual lunar mission interval. This report must not be described "
            "as a planned mission forecast or operational clearance."
        ),
        "sampling_resolution": (
            "Hourly endpoint-inclusive SPICE sampling. Shorter illumination or shadow "
            "transitions between samples can be missed."
        ),
    }
    mission_interval = dict(report.get("mission_interval", {}))
    mission_interval["purpose"] = (
        "Exploratory calendar-year baseline only; this is not an operator-supplied mission interval. "
        "Dates were selected for reproducible research coverage, not provided by a mission operator."
    )
    report["mission_interval"] = mission_interval
    gate = dict(report.get("release_gate", {}))
    gate["mission_interval_explicitly_supplied"] = False
    gate["exploratory_calendar_year_baseline_computed"] = True
    gate["operational_suitability"] = "not_established"
    report["release_gate"] = gate
    limitations = list(report.get("limitations", []))
    limitations.extend([
        "This is a calendar-year baseline, not an operator-supplied mission interval or an operational forecast.",
        "Hourly temporal sampling can miss brief illumination events and shadow transitions between samples.",
        "The model samples nine horizon checkpoints inside the 16 km Site04 DEM; it is not a continuous illumination raster for the full 29.6 km Shackleton comparison AOI.",
        "The computed percentages are geometric Sun visibility above the sampled local terrain horizon; they do not include thermal inertia, scattered/reflected light, power-system response, lander/rover obstruction or mission operations.",
        "The one-RMS terrain perturbations are deterministic sensitivity scenarios, not probabilistic confidence intervals or safety bounds.",
    ])
    report["limitations"] = list(dict.fromkeys(limitations))
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--year", type=int, default=2027)
    parser.add_argument("--step-minutes", type=int, default=60)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = build_calendar_year_baseline(args.year, args.step_minutes)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    results = report["results"]
    print(json.dumps({
        "output": str(args.output),
        "status": report["status"],
        "analysis_context": report["analysis_context"],
        "time_steps": report["mission_interval"]["time_steps_including_exact_end_if_needed"],
        "mean_illumination_pct_across_nine_checkpoints": results["mean_illuminated_time_fraction_pct_across_observers"],
        "minimum_checkpoint_illumination_pct": results["minimum_observer_illumination_fraction_pct"],
        "maximum_checkpoint_illumination_pct": results["maximum_observer_illumination_fraction_pct"],
        "mission_designation": None,
        "operational_suitability": report["release_gate"]["operational_suitability"],
    }, indent=2))


if __name__ == "__main__":
    main()
