#!/usr/bin/env python3
"""Measure local QAOA sensitivity to seeded random initial parameters.

This is an ideal statevector multi-start diagnostic, not a hardware benchmark,
quantum-advantage claim, scientific site ranking, or field-campaign recommendation.
"""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

from typing import Any

try:
    from .field_campaign_qubo import build_model, solve_exact
    from .local_qaoa_runner import run_local_qaoa
except ImportError:
    from field_campaign_qubo import build_model, solve_exact
    from local_qaoa_runner import run_local_qaoa

DEFAULT_SEEDS = (7, 19, 42, 101)


def summarize_seed_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    if not results:
        raise ValueError("At least one seed result is required")
    rates = [float(item["feasible_shot_fraction"]) for item in results]
    gaps = [
        float(item["energy_gap_from_exact"])
        for item in results
        if item.get("energy_gap_from_exact") is not None
    ]
    portfolios = [
        tuple(item["best_feasible_selected_sites"])
        for item in results
        if item.get("best_feasible_selected_sites") is not None
    ]
    return {
        "run_count": len(results),
        "optimizer_success_count": sum(bool(item["optimizer_success"]) for item in results),
        "feasible_shot_fraction": {
            "mean": statistics.fmean(rates),
            "median": statistics.median(rates),
            "minimum": min(rates),
            "maximum": max(rates),
            "sample_standard_deviation": statistics.stdev(rates) if len(rates) > 1 else 0.0,
        },
        "runs_with_any_feasible_shot": sum(int(item["feasible_shots"]) > 0 for item in results),
        "exact_feasible_energy_recovered_runs": sum(gap <= 1e-7 for gap in gaps),
        "best_feasible_portfolio_frequency": {
            "|".join(portfolio): portfolios.count(portfolio)
            for portfolio in sorted(set(portfolios))
        },
        "energy_gap_from_exact": {
            "minimum": min(gaps) if gaps else None,
            "maximum": max(gaps) if gaps else None,
            "median": statistics.median(gaps) if gaps else None,
            "runs_with_gap": len(gaps),
        },
    }


def run_seed_sensitivity(
    problem: dict[str, Any],
    *,
    seeds: tuple[int, ...] = DEFAULT_SEEDS,
    reps: int = 1,
    shots: int = 1200,
    maxiter: int = 45,
) -> dict[str, Any]:
    if len(seeds) < 2:
        raise ValueError("At least two distinct seeds are required for sensitivity analysis")
    if len(set(seeds)) != len(seeds):
        raise ValueError("Seeds must be unique")
    if any(not isinstance(seed, int) or seed < 0 for seed in seeds):
        raise ValueError("Seeds must be non-negative integers")

    # Resolve optional numerical/Qiskit package versions only when the actual
    # experiment is run; lightweight report-summary imports stay dependency-free.
    try:
        import importlib.metadata
        runtime_versions = {
            "qiskit": importlib.metadata.version("qiskit"),
            "numpy": importlib.metadata.version("numpy"),
            "scipy": importlib.metadata.version("scipy"),
        }
    except importlib.metadata.PackageNotFoundError as exc:
        raise RuntimeError(
            "Install quantum/requirements.txt to run the QAOA sensitivity experiment."
        ) from exc

    model = build_model(problem)
    exact = solve_exact(model)
    results = []
    for seed in seeds:
        run = run_local_qaoa(
            model,
            reps=reps,
            shots=shots,
            maxiter=maxiter,
            seed=seed,
            initialization="seeded_random",
        )
        sampling = run["sampling"]
        best = sampling["best_feasible_sample"]
        results.append({
            "seed": seed,
            "initialization_strategy": run["simulation"]["initialization_strategy"],
            "parameter_order": run["simulation"]["parameter_order"],
            "initial_parameters": run["simulation"]["initial_parameters"],
            "optimizer_success": run["optimization"]["success"],
            "objective_evaluations": run["optimization"]["objective_evaluations"],
            "total_shots": sampling["total_shots"],
            "feasible_shots": sampling["feasible_shots"],
            "feasible_shot_fraction": sampling["feasible_shot_fraction"],
            "distinct_bitstrings": sampling["distinct_bitstrings"],
            "best_feasible_selected_sites": best["selected_sites"] if best else None,
            "best_feasible_qubo_energy": best["qubo_energy"] if best else None,
            "energy_gap_from_exact": run["comparison"]["best_feasible_sample_energy_gap_from_exact"],
            "hardware_job_submitted": run["simulation"]["hardware_job_submitted"],
            "qiskit_hardware_used": run["simulation"]["qiskit_hardware_used"],
        })

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "status": "local_statevector_seed_sensitivity_completed",
        "experiment": {
            "method": (
                "Repeat the same finite QUBO input with seeded random initial QAOA angles "
                "and independent seeded statevector sampling; no problem coefficients change."
            ),
            "primitive": "Qiskit StatevectorEstimator + StatevectorSampler",
            "qiskit_hardware_used": False,
            "hardware_job_submitted": False,
            "device_noise_modelled": False,
            "reps": reps,
            "shots_per_seed": shots,
            "maxiter": maxiter,
            "seeds": list(seeds),
            "initialization": "NumPy default_rng(seed), uniform on [0, 2π) for each QAOA parameter",
            "runtime_versions": runtime_versions,
        },
        "exact_feasible_baseline": exact,
        "seed_results": results,
        "summary": summarize_seed_results(results),
        "interpretation_limits": [
            "This is a small four-site illustrative QUBO with analyst-set priorities and abstract cost units.",
            "The experiment measures sensitivity to initial QAOA angles and finite-shot sampling, not runtime advantage.",
            "The exact baseline is exhaustive enumeration for this finite input only; it is not a field-science truth label.",
            "A best feasible sample matching the exact baseline on this toy input does not establish general optimality or quantum advantage.",
            "Local ideal-statevector simulation does not model device noise, calibration drift, queue time or real IBM QPU execution.",
            "No field access, logistics, safety, analog transferability or planetary mission suitability is validated.",
        ],
        "quantum_advantage_claimed": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="quantum/examples/pakistan_field_campaign.json")
    parser.add_argument("--output", default="/tmp/analogx_qaoa_seed_sensitivity.json")
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=1200)
    parser.add_argument("--maxiter", type=int, default=45)
    args = parser.parse_args()
    if args.reps < 1 or args.shots < 1 or args.maxiter < 1:
        parser.error("reps, shots and maxiter must be positive")

    problem = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report = run_seed_sensitivity(
        problem,
        seeds=tuple(args.seeds),
        reps=args.reps,
        shots=args.shots,
        maxiter=args.maxiter,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "summary": report["summary"],
                      "quantum_advantage_claimed": report["quantum_advantage_claimed"]}, indent=2))


if __name__ == "__main__":
    main()
