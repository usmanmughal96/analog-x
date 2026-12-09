#!/usr/bin/env python3
"""Study local QAOA convergence as the COBYLA evaluation budget increases.

A single deterministic synthetic four-candidate portfolio is held fixed across
exact enumeration, hard-constrained MILP and ideal local statevector QAOA.
This is an optimisation-method pilot, not planetary analog evidence or a QPU
benchmark. No IBM service is contacted.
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
DEFAULT_BUDGETS = (4, 20, 60)


def _compact_best_sample(sample: dict[str, Any] | None) -> dict[str, Any] | None:
    if sample is None:
        return None
    return {
        "selected_sites": list(sample["selected_sites"]),
        "selected_count": int(sample["selected_count"]),
        "selected_cost_units": int(sample["selected_cost_units"]),
        "budget_slack_residual": int(sample["budget_slack_residual"]),
        "qubo_energy": float(sample["qubo_energy"]),
        "sample_count": int(sample["count"]),
        "sample_probability": float(sample["probability"]),
    }


def build_convergence_report(
    *,
    problem_seed: int = 20261210,
    qaoa_seeds: tuple[int, ...] = DEFAULT_SEEDS,
    maxiter_budgets: tuple[int, ...] = DEFAULT_BUDGETS,
    reps: int = 1,
    shots: int = 512,
    milp_time_limit_seconds: float = 10.0,
) -> dict[str, Any]:
    """Run fixed-seed local QAOA across increasing optimiser budgets."""
    if len(qaoa_seeds) < 2 or len(set(qaoa_seeds)) != len(qaoa_seeds):
        raise ValueError("At least two distinct QAOA seeds are required")
    if any(not isinstance(seed, int) or seed < 0 for seed in qaoa_seeds):
        raise ValueError("QAOA seeds must be non-negative integers")
    if not maxiter_budgets or any(not isinstance(x, int) or x < 1 for x in maxiter_budgets):
        raise ValueError("Every maxiter budget must be a positive integer")
    if tuple(sorted(set(maxiter_budgets))) != maxiter_budgets:
        raise ValueError("maxiter_budgets must be strictly increasing and unique")
    if reps < 1 or shots < 1 or milp_time_limit_seconds <= 0:
        raise ValueError("reps, shots and MILP time limit must be positive")

    # Freeze the same finite synthetic problem used by the matched pilot.
    problem = generate_synthetic_problem(
        candidate_count=4,
        seed=problem_seed,
        selected_site_count=2,
    )
    model = build_model(problem)
    exact = solve_exact(model)
    milp = solve_milp(
        problem,
        time_limit_seconds=milp_time_limit_seconds,
        mip_rel_gap=0.0,
    )
    exact_energy = float(exact["qubo_energy"])
    milp_energy = (
        float(milp["feasible_qubo_energy_cross_check"])
        if milp["has_feasible_solution"]
        else None
    )
    milp_matches_exact = (
        milp_energy is not None
        and milp["solver_status"] == "optimal"
        and math.isclose(milp_energy, exact_energy, rel_tol=1e-8, abs_tol=1e-6)
    )
    if not milp_matches_exact:
        raise RuntimeError("MILP must prove and match the exact reference before QAOA convergence study")

    runs_by_budget: dict[int, list[dict[str, Any]]] = {}
    for maxiter in maxiter_budgets:
        rows: list[dict[str, Any]] = []
        for seed in qaoa_seeds:
            run = run_local_qaoa(
                model,
                reps=reps,
                shots=shots,
                maxiter=maxiter,
                seed=seed,
                initialization="seeded_random",
            )
            trace = [float(value) for value in run["optimization"]["objective_trace"]]
            if not trace:
                raise RuntimeError("QAOA optimiser returned an empty objective trace")
            sampling = run["sampling"]
            best = sampling["best_feasible_sample"]
            gap = run["comparison"]["best_feasible_sample_energy_gap_from_exact"]

            if best is not None:
                if not best["feasible"]:
                    raise RuntimeError("QAOA best sample failed the model feasibility check")
                if int(best["selected_count"]) != int(model["selected_site_count"]):
                    raise RuntimeError("QAOA sample violates selected-site cardinality")
                if int(best["selected_cost_units"]) > int(model["budget_units"]):
                    raise RuntimeError("QAOA sample exceeds the synthetic budget")
                if int(best["cardinality_residual"]) != 0 or int(best["budget_slack_residual"]) != 0:
                    raise RuntimeError("QAOA sample fails encoded hard-constraint residual checks")
                if gap is None or float(gap) < -1e-7:
                    raise RuntimeError("QAOA sample has an invalid negative gap from exact optimum")

            rows.append({
                "seed": seed,
                "initialization": run["simulation"]["initialization_strategy"],
                "qubit_count": int(run["simulation"]["qubit_count"]),
                "reps": int(run["simulation"]["qaoa_reps"]),
                "shots": int(sampling["total_shots"]),
                "maxiter_budget": maxiter,
                "optimizer_success": bool(run["optimization"]["success"]),
                "optimizer_message": str(run["optimization"]["message"]),
                "optimizer_iterations": int(run["optimization"]["iterations"]),
                "objective_evaluations": int(run["optimization"]["objective_evaluations"]),
                "initial_expected_qubo_energy": trace[0],
                "final_expected_qubo_energy": trace[-1],
                "expected_energy_reduction": trace[0] - trace[-1],
                "objective_trace": trace,
                "feasible_shots": int(sampling["feasible_shots"]),
                "feasible_shot_fraction": float(sampling["feasible_shot_fraction"]),
                "best_feasible_sample": _compact_best_sample(best),
                "best_feasible_energy_gap_from_exact": (
                    float(gap) if gap is not None else None
                ),
                "exact_energy_recovered": (
                    gap is not None and abs(float(gap)) <= 1e-7
                ),
                "qiskit_hardware_used": bool(run["simulation"]["qiskit_hardware_used"]),
                "hardware_job_submitted": bool(run["simulation"]["hardware_job_submitted"]),
            })
        runs_by_budget[maxiter] = rows

    baseline_budget = maxiter_budgets[0]
    baseline_by_seed = {row["seed"]: row for row in runs_by_budget[baseline_budget]}
    budget_summaries = []
    for maxiter, rows in runs_by_budget.items():
        rates = [row["feasible_shot_fraction"] for row in rows]
        reductions = [row["expected_energy_reduction"] for row in rows]
        available_gaps = [
            row["best_feasible_energy_gap_from_exact"]
            for row in rows
            if row["best_feasible_energy_gap_from_exact"] is not None
        ]
        improvements = []
        for row in rows:
            baseline_gap = baseline_by_seed[row["seed"]]["best_feasible_energy_gap_from_exact"]
            current_gap = row["best_feasible_energy_gap_from_exact"]
            if baseline_gap is not None and current_gap is not None:
                improvements.append(float(baseline_gap) - float(current_gap))
        budget_summaries.append({
            "maxiter_budget": maxiter,
            "seed_count": len(rows),
            "optimizer_success_count": sum(row["optimizer_success"] for row in rows),
            "runs_with_any_feasible_sample": sum(row["feasible_shots"] > 0 for row in rows),
            "exact_energy_recovered_runs": sum(row["exact_energy_recovered"] for row in rows),
            "mean_feasible_shot_fraction": statistics.fmean(rates),
            "minimum_feasible_shot_fraction": min(rates),
            "maximum_feasible_shot_fraction": max(rates),
            "mean_expected_energy_reduction": statistics.fmean(reductions),
            "best_feasible_energy_gap_from_exact": min(available_gaps) if available_gaps else None,
            "mean_best_gap_improvement_vs_first_budget": (
                statistics.fmean(improvements) if improvements else None
            ),
        })

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "report_type": "qaoa_optimizer_budget_convergence_study",
        "status": "completed_exploratory_local_statevector_convergence_study",
        "experiment_date": "2026-12-09",
        "problem": problem,
        "problem_summary": {
            "candidate_count": len(problem["sites"]),
            "selected_site_count": int(model["selected_site_count"]),
            "budget_units": int(model["budget_units"]),
            "qubo_binary_variable_count": len(model["variable_order"]),
            "problem_seed": problem_seed,
            "input_status": "synthetic_algorithm_benchmark_only",
        },
        "classical_reference": {
            "exact_solver": "exhaustive feasible-subset enumeration",
            "exact_status": exact["status"],
            "exact_energy": exact_energy,
            "exact_selected_sites": [row["id"] for row in exact["selected_sites"]],
            "exact_combinations_checked": exact["combinations_checked"],
            "milp_solver": "SciPy scipy.optimize.milp / HiGHS",
            "milp_status": milp["solver_status"],
            "milp_proved_optimal": milp["solver_status"] == "optimal",
            "milp_energy": milp_energy,
            "milp_relative_gap": milp["mip_relative_gap"],
            "milp_matches_exact": milp_matches_exact,
        },
        "experiment_design": {
            "same_problem_across_all_runs": True,
            "same_seed_initial_angles_across_budgets": True,
            "qaoa_initialization": "seeded_random",
            "qaoa_seeds": list(qaoa_seeds),
            "reps": reps,
            "shots_per_run": shots,
            "optimizer": "SciPy COBYLA",
            "maxiter_budgets": list(maxiter_budgets),
            "first_budget_is_matched_pilot_cap": baseline_budget,
            "comparison_outputs": [
                "optimizer objective trace and expected-energy reduction",
                "optimizer convergence flag, iterations and evaluation count",
                "feasible-shot fraction and best feasible sample",
                "best feasible energy gap from exact optimum",
                "paired per-seed best-gap improvement versus first budget",
            ],
        },
        "runs": [
            {"maxiter_budget": budget, "seed_results": runs_by_budget[budget]}
            for budget in maxiter_budgets
        ],
        "budget_summary": budget_summaries,
        "reproducibility": {
            "wall_clock_times_included": False,
            "byte_comparison_expected_across_python_hash_seeds": True,
            "note": (
                "Runner-dependent wall-clock timing is deliberately excluded. The "
                "deterministic objective trace, sampled counts, optimiser diagnostics "
                "and paired-seed comparisons are preserved."
            ),
        },
        "interpretation_limits": [
            "One four-candidate synthetic portfolio is a controlled optimiser-budget pilot, not broad QAOA benchmarking.",
            "Two seeded initialisations are not enough to estimate general performance or statistical uncertainty.",
            "A higher expected-energy reduction does not by itself imply better feasible portfolios; feasibility and best-feasible gap are reported separately.",
            "COBYLA may reach its evaluation cap without optimizer_success; this must not be called convergence.",
            "Ideal local statevector only; no IBM QPU, device noise, quantum speedup or quantum-advantage claim.",
            "Synthetic candidate records, weights and abstract costs are not physical sites, field measurements or analog evidence.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--problem-seed", type=int, default=20261210)
    parser.add_argument("--qaoa-seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--budgets", type=int, nargs="+", default=list(DEFAULT_BUDGETS))
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=512)
    parser.add_argument("--milp-time-limit-seconds", type=float, default=10.0)
    parser.add_argument("--output", default="/tmp/analogx_qaoa_convergence.json")
    args = parser.parse_args()
    try:
        report = build_convergence_report(
            problem_seed=args.problem_seed,
            qaoa_seeds=tuple(args.qaoa_seeds),
            maxiter_budgets=tuple(args.budgets),
            reps=args.reps,
            shots=args.shots,
            milp_time_limit_seconds=args.milp_time_limit_seconds,
        )
    except ValueError as exc:
        parser.error(str(exc))

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "candidate_count": report["problem_summary"]["candidate_count"],
        "qubits": report["problem_summary"]["qubo_binary_variable_count"],
        "exact_energy": report["classical_reference"]["exact_energy"],
        "milp_status": report["classical_reference"]["milp_status"],
        "budget_summary": report["budget_summary"],
        "qiskit_hardware_used": False,
        "quantum_advantage_claimed": False,
    }, indent=2))


if __name__ == "__main__":
    main()
