#!/usr/bin/env python3
"""Run an identical synthetic portfolio through exact, MILP and local QAOA solvers.

This is a small algorithm-method comparison. Inputs are deterministic synthetic
records, not physical locations, field measurements, logistics or analog scores.
QAOA uses an ideal local statevector simulator; no IBM service is contacted.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path
from typing import Any

try:
    from .classical_milp_baseline import generate_synthetic_problem, solve_milp
    from .field_campaign_qubo import build_model, solve_exact
    from .local_qaoa_runner import run_local_qaoa
except ImportError:
    from classical_milp_baseline import generate_synthetic_problem, solve_milp
    from field_campaign_qubo import build_model, solve_exact
    from local_qaoa_runner import run_local_qaoa


DEFAULT_SEEDS = (7, 42)


def _compact_milp_result(result: dict[str, Any]) -> dict[str, Any]:
    """Keep deterministic solver evidence; omit environment-dependent wall time."""
    fields = (
        "solver",
        "solver_status",
        "status_code",
        "success",
        "has_feasible_solution",
        "candidate_count",
        "selected_site_count_required",
        "selected_site_count_returned",
        "budget_units",
        "selected_cost_units",
        "selected_sites",
        "objective_value_minimized",
        "feasible_qubo_energy_cross_check",
        "mip_relative_gap",
        "mip_node_count",
        "solver_objective_bound",
        "binary_variables",
        "site_variables",
        "pair_product_auxiliary_variables",
        "constraint_rows",
        "scipy_version",
    )
    return {key: result.get(key) for key in fields}


def build_matched_report(
    *,
    candidate_count: int = 4,
    problem_seed: int = 20261210,
    qaoa_seeds: tuple[int, ...] = DEFAULT_SEEDS,
    reps: int = 1,
    shots: int = 64,
    maxiter: int = 4,
    milp_time_limit_seconds: float = 10.0,
) -> dict[str, Any]:
    if candidate_count < 4:
        raise ValueError("candidate_count must be at least four")
    if len(qaoa_seeds) < 2 or len(set(qaoa_seeds)) != len(qaoa_seeds):
        raise ValueError("At least two distinct QAOA seeds are required")
    if any(not isinstance(seed, int) or seed < 0 for seed in qaoa_seeds):
        raise ValueError("QAOA seeds must be non-negative integers")
    if reps < 1 or shots < 1 or maxiter < 1 or milp_time_limit_seconds <= 0:
        raise ValueError("reps, shots, maxiter and MILP time limit must be positive")

    # One frozen finite problem definition is passed unchanged to every solver.
    problem = generate_synthetic_problem(candidate_count, problem_seed, selected_site_count=2)
    model = build_model(problem)

    exact = solve_exact(model)
    milp_full = solve_milp(
        problem,
        time_limit_seconds=milp_time_limit_seconds,
        mip_rel_gap=0.0,
    )
    exact_energy = float(exact["qubo_energy"])
    if milp_full["has_feasible_solution"]:
        milp_gap_from_exact = (
            float(milp_full["feasible_qubo_energy_cross_check"]) - exact_energy
        )
    else:
        milp_gap_from_exact = None

    qaoa_results = []
    for seed in qaoa_seeds:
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
        gap = run["comparison"]["best_feasible_sample_energy_gap_from_exact"]
        if best is not None:
            if not best["feasible"]:
                raise RuntimeError("QAOA returned a best sample that failed feasibility validation")
            if int(best["selected_count"]) != int(model["selected_site_count"]):
                raise RuntimeError("QAOA feasible sample violates the required site count")
            if int(best["selected_cost_units"]) > int(model["budget_units"]):
                raise RuntimeError("QAOA feasible sample exceeds the abstract budget")
            if int(best["budget_slack_residual"]) != 0 or int(best["cardinality_residual"]) != 0:
                raise RuntimeError("QAOA sample failed the original encoded hard-constraint checks")
            if gap is None or float(gap) < -1e-7:
                raise RuntimeError("QAOA feasible sample has an invalid gap from the exact baseline")

        qaoa_results.append({
            "seed": seed,
            "initialization": run["simulation"]["initialization_strategy"],
            "qubit_count": run["simulation"]["qubit_count"],
            "reps": run["simulation"]["qaoa_reps"],
            "shots": sampling["total_shots"],
            "optimizer_success": run["optimization"]["success"],
            "objective_evaluations": run["optimization"]["objective_evaluations"],
            "feasible_shots": sampling["feasible_shots"],
            "feasible_shot_fraction": sampling["feasible_shot_fraction"],
            "best_feasible_sample": (
                {
                    "selected_sites": best["selected_sites"],
                    "selected_count": best["selected_count"],
                    "selected_cost_units": best["selected_cost_units"],
                    "budget_slack_residual": best["budget_slack_residual"],
                    "qubo_energy": best["qubo_energy"],
                    "sample_count": best["count"],
                    "sample_probability": best["probability"],
                }
                if best is not None
                else None
            ),
            "energy_gap_from_exact": gap,
            "qiskit_hardware_used": run["simulation"]["qiskit_hardware_used"],
            "hardware_job_submitted": run["simulation"]["hardware_job_submitted"],
        })

    rates = [float(item["feasible_shot_fraction"]) for item in qaoa_results]
    gaps = [
        float(item["energy_gap_from_exact"])
        for item in qaoa_results
        if item["energy_gap_from_exact"] is not None
    ]
    exact_recovery = sum(abs(gap) <= 1e-7 for gap in gaps)
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "report_type": "matched_exact_milp_local_qaoa_synthetic_portfolio",
        "status": "matched_synthetic_solver_comparison_completed",
        "experiment_date": "2026-12-09",
        "problem": problem,
        "problem_summary": {
            "candidate_count": candidate_count,
            "selected_site_count": model["selected_site_count"],
            "budget_units": model["budget_units"],
            "qubo_binary_variable_count": len(model["variable_order"]),
            "synthetic_seed": problem_seed,
            "input_status": "synthetic_algorithm_benchmark_only",
        },
        "shared_problem_contract": {
            "same_input_for_all_solvers": True,
            "same_unpenalized_objective": True,
            "site_count_and_budget": "Hard constraints in exact/MILP; independently checked against every QAOA bitstring after sampling.",
            "exact_reference": "Exhaustive feasible-subset enumeration for this finite synthetic input.",
            "milp_reference": "SciPy/HiGHS binary MILP with hard constraints and pairwise-product linearization.",
            "qaoa_reference": "Ideal local Qiskit StatevectorEstimator/StatevectorSampler with seeded random initial angles.",
            "wall_clock_times_in_snapshot": False,
            "timing_note": (
                "Wall-clock timing is omitted from the byte-reproducible JSON because it is "
                "runner/environment dependent. Optimizer evaluation counts, solver gap and "
                "MIP node count are retained."
            ),
        },
        "exact_classical": {
            "status": exact["status"],
            "qubo_energy": exact_energy,
            "selected_sites": [item["id"] for item in exact["selected_sites"]],
            "selected_site_count": exact["selected_site_count"],
            "selected_cost_units": exact["selected_cost_units"],
            "budget_units": exact["budget_units"],
            "combinations_checked": exact["combinations_checked"],
            "feasible_combinations": exact["feasible_combinations"],
        },
        "milp": _compact_milp_result(milp_full),
        "milp_vs_exact": {
            "feasible_solution_available": milp_full["has_feasible_solution"],
            "milp_proved_optimal": milp_full["solver_status"] == "optimal",
            "qubo_energy_gap_from_exact": milp_gap_from_exact,
            "matches_exact_within_tolerance": (
                milp_gap_from_exact is not None and abs(milp_gap_from_exact) <= 1e-6
            ),
        },
        "local_qaoa": {
            "primitive": "Qiskit StatevectorEstimator + StatevectorSampler",
            "qiskit_hardware_used": False,
            "hardware_job_submitted": False,
            "device_noise_modelled": False,
            "quantum_advantage_claimed": False,
            "reps": reps,
            "shots_per_seed": shots,
            "maxiter": maxiter,
            "seeds": list(qaoa_seeds),
            "seed_results": qaoa_results,
            "summary": {
                "seed_count": len(qaoa_results),
                "runs_with_any_feasible_sample": sum(item["feasible_shots"] > 0 for item in qaoa_results),
                "runs_with_best_feasible_sample": sum(item["best_feasible_sample"] is not None for item in qaoa_results),
                "exact_energy_recovered_runs": exact_recovery,
                "feasible_shot_fraction": {
                    "mean": statistics.fmean(rates),
                    "minimum": min(rates),
                    "maximum": max(rates),
                },
                "best_feasible_energy_gap_from_exact": min(gaps) if gaps else None,
            },
        },
        "method_comparison_limits": [
            "This is a same-input algorithm comparison on one small deterministic synthetic problem, not an operational field campaign.",
            "Synthetic IDs, objective tags, priorities, environment families and abstract cost units are not physical sites, measured logistics or analog evidence.",
            "The MILP result is optimal only if solver_status is optimal; any feasible incumbent with a nonzero gap or limit_reached status is not a proven optimum.",
            "QAOA output is an ideal local statevector simulation without hardware noise, calibration, queue time or QPU execution.",
            "The study does not establish quantum speedup, quantum advantage, field access, analog transferability or planetary mission suitability.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-count", type=int, default=4)
    parser.add_argument("--problem-seed", type=int, default=20261210)
    parser.add_argument("--qaoa-seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=64)
    parser.add_argument("--maxiter", type=int, default=4)
    parser.add_argument("--milp-time-limit-seconds", type=float, default=10.0)
    parser.add_argument("--output", default="/tmp/analogx_matched_qaoa_milp.json")
    args = parser.parse_args()

    report = build_matched_report(
        candidate_count=args.candidate_count,
        problem_seed=args.problem_seed,
        qaoa_seeds=tuple(args.qaoa_seeds),
        reps=args.reps,
        shots=args.shots,
        maxiter=args.maxiter,
        milp_time_limit_seconds=args.milp_time_limit_seconds,
    )
    if report["milp_vs_exact"]["milp_proved_optimal"] is False:
        raise RuntimeError("The small matched benchmark MILP did not prove optimality")
    if not report["milp_vs_exact"]["matches_exact_within_tolerance"]:
        raise RuntimeError("MILP objective does not match exact enumeration on the matched small input")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "candidate_count": report["problem_summary"]["candidate_count"],
        "qubits": report["problem_summary"]["qubo_binary_variable_count"],
        "exact_objective": report["exact_classical"]["qubo_energy"],
        "milp_status": report["milp"]["solver_status"],
        "milp_matches_exact": report["milp_vs_exact"]["matches_exact_within_tolerance"],
        "qaoa": report["local_qaoa"]["summary"],
        "qaoa_hardware_used": False,
        "quantum_advantage_claimed": False,
    }, indent=2))


if __name__ == "__main__":
    main()
