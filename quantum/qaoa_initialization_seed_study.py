#!/usr/bin/env python3
"""Paired fixed-vs-seeded-random QAOA initialisation study on one synthetic QUBO.

Every seed is run under both initialisation strategies with identical problem,
QAOA depth, optimiser budget and shot count. This is an ideal local statevector
pilot only; no IBM Quantum hardware is contacted.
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


DEFAULT_SEEDS = (7, 19, 42, 101)
INITIALIZATIONS = ("fixed", "seeded_random")


def _compact_sample(sample: dict[str, Any] | None) -> dict[str, Any] | None:
    if sample is None:
        return None
    return {
        "selected_sites": list(sample["selected_sites"]),
        "selected_count": int(sample["selected_count"]),
        "selected_cost_units": int(sample["selected_cost_units"]),
        "cardinality_residual": int(sample["cardinality_residual"]),
        "budget_slack_residual": int(sample["budget_slack_residual"]),
        "qubo_energy": float(sample["qubo_energy"]),
        "sample_count": int(sample["count"]),
        "sample_probability": float(sample["probability"]),
    }


def _summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    rates = [float(row["feasible_shot_fraction"]) for row in rows]
    gaps = [
        float(row["best_feasible_energy_gap_from_exact"])
        for row in rows
        if row["best_feasible_energy_gap_from_exact"] is not None
    ]
    return {
        "seed_count": len(rows),
        "optimizer_success_count": sum(bool(row["optimizer_success"]) for row in rows),
        "runs_with_any_feasible_sample": sum(int(row["feasible_shots"]) > 0 for row in rows),
        "exact_energy_recovered_runs": sum(bool(row["exact_energy_recovered"]) for row in rows),
        "mean_feasible_shot_fraction": statistics.fmean(rates),
        "minimum_feasible_shot_fraction": min(rates),
        "maximum_feasible_shot_fraction": max(rates),
        "best_feasible_energy_gap_from_exact": min(gaps) if gaps else None,
        "mean_best_feasible_energy_gap_from_exact": statistics.fmean(gaps) if gaps else None,
    }


def build_initialization_report(
    *,
    problem_seed: int = 20261210,
    seeds: tuple[int, ...] = DEFAULT_SEEDS,
    reps: int = 1,
    shots: int = 512,
    maxiter: int = 20,
    milp_time_limit_seconds: float = 10.0,
) -> dict[str, Any]:
    if len(seeds) < 4 or len(set(seeds)) != len(seeds):
        raise ValueError("At least four distinct QAOA seeds are required")
    if any(not isinstance(seed, int) or seed < 0 for seed in seeds):
        raise ValueError("QAOA seeds must be non-negative integers")
    if reps < 1 or shots < 1 or maxiter < 1 or milp_time_limit_seconds <= 0:
        raise ValueError("reps, shots, maxiter and MILP time limit must be positive")

    problem = generate_synthetic_problem(
        candidate_count=4,
        seed=problem_seed,
        selected_site_count=2,
    )
    model = build_model(problem)
    exact = solve_exact(model)
    exact_energy = float(exact["qubo_energy"])
    milp = solve_milp(problem, time_limit_seconds=milp_time_limit_seconds, mip_rel_gap=0.0)
    milp_energy = (
        float(milp["feasible_qubo_energy_cross_check"])
        if milp["has_feasible_solution"]
        else None
    )
    milp_matches_exact = (
        milp["solver_status"] == "optimal"
        and milp_energy is not None
        and math.isclose(milp_energy, exact_energy, rel_tol=1e-8, abs_tol=1e-6)
    )
    if not milp_matches_exact:
        raise RuntimeError("MILP must prove and match exact enumeration before QAOA study")

    runs: dict[str, list[dict[str, Any]]] = {name: [] for name in INITIALIZATIONS}
    for initialization in INITIALIZATIONS:
        for seed in seeds:
            run = run_local_qaoa(
                model,
                reps=reps,
                shots=shots,
                maxiter=maxiter,
                seed=seed,
                initialization=initialization,
            )
            trace = [float(value) for value in run["optimization"]["objective_trace"]]
            if not trace:
                raise RuntimeError("QAOA optimiser returned an empty objective trace")
            sampling = run["sampling"]
            best = sampling["best_feasible_sample"]
            gap = run["comparison"]["best_feasible_sample_energy_gap_from_exact"]
            if best is not None:
                if not best["feasible"]:
                    raise RuntimeError("QAOA best sample failed feasibility validation")
                if int(best["selected_count"]) != int(model["selected_site_count"]):
                    raise RuntimeError("QAOA sample violates required site cardinality")
                if int(best["selected_cost_units"]) > int(model["budget_units"]):
                    raise RuntimeError("QAOA sample exceeds the abstract budget")
                if int(best["cardinality_residual"]) != 0 or int(best["budget_slack_residual"]) != 0:
                    raise RuntimeError("QAOA sample has a non-zero hard-constraint residual")
                if gap is None or float(gap) < -1e-7:
                    raise RuntimeError("QAOA sample has invalid gap below exact optimum")

            runs[initialization].append({
                "seed": seed,
                "initialization": initialization,
                "initial_parameters": [float(value) for value in run["simulation"]["initial_parameters"]],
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
                "best_feasible_sample": _compact_sample(best),
                "best_feasible_energy_gap_from_exact": float(gap) if gap is not None else None,
                "exact_energy_recovered": gap is not None and abs(float(gap)) <= 1e-7,
                "qiskit_hardware_used": bool(run["simulation"]["qiskit_hardware_used"]),
                "hardware_job_submitted": bool(run["simulation"]["hardware_job_submitted"]),
            })

    # Explicitly validate the pairing contract: each seed appears once per mode.
    fixed = {row["seed"]: row for row in runs["fixed"]}
    random = {row["seed"]: row for row in runs["seeded_random"]}
    if set(fixed) != set(random):
        raise RuntimeError("Fixed and seeded-random runs do not share the same seed set")
    fixed_initials = [row["initial_parameters"] for row in runs["fixed"]]
    if any(initial != fixed_initials[0] for initial in fixed_initials[1:]):
        raise RuntimeError("Fixed initialisation unexpectedly varies across seeds")
    if len({tuple(row["initial_parameters"]) for row in runs["seeded_random"]}) != len(seeds):
        raise RuntimeError("Seeded-random initial parameters are not distinct across the supplied seeds")

    paired = []
    for seed in seeds:
        f = fixed[seed]
        r = random[seed]
        fg = f["best_feasible_energy_gap_from_exact"]
        rg = r["best_feasible_energy_gap_from_exact"]
        paired.append({
            "seed": seed,
            "fixed_feasible_shot_fraction": f["feasible_shot_fraction"],
            "seeded_random_feasible_shot_fraction": r["feasible_shot_fraction"],
            "feasible_shot_fraction_delta_random_minus_fixed": (
                r["feasible_shot_fraction"] - f["feasible_shot_fraction"]
            ),
            "fixed_best_feasible_energy_gap": fg,
            "seeded_random_best_feasible_energy_gap": rg,
            "best_gap_improvement_random_vs_fixed": (
                float(fg) - float(rg) if fg is not None and rg is not None else None
            ),
            "fixed_exact_energy_recovered": f["exact_energy_recovered"],
            "seeded_random_exact_energy_recovered": r["exact_energy_recovered"],
        })

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "report_type": "paired_fixed_vs_seeded_random_qaoa_initialization_study",
        "status": "completed_exploratory_local_statevector_initialization_study",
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
            "exact_status": exact["status"],
            "exact_energy": exact_energy,
            "exact_selected_sites": [row["id"] for row in exact["selected_sites"]],
            "exact_combinations_checked": exact["combinations_checked"],
            "milp_status": milp["solver_status"],
            "milp_proved_optimal": milp["solver_status"] == "optimal",
            "milp_relative_gap": milp["mip_relative_gap"],
            "milp_energy": milp_energy,
            "milp_matches_exact": milp_matches_exact,
        },
        "experiment_design": {
            "same_problem_across_all_runs": True,
            "paired_seeds_across_initialization_modes": list(seeds),
            "initialization_modes": list(INITIALIZATIONS),
            "qaoa_reps": reps,
            "shots_per_run": shots,
            "cobyla_maxiter": maxiter,
            "optimizer": "SciPy COBYLA",
            "same_optimizer_budget_and_shots_for_both_modes": True,
            "fixed_mode_has_identical_initial_angles_across_seeds": True,
            "seeded_random_mode_has_distinct_initial_angles_per_seed": True,
        },
        "initialization_summary": {
            "fixed": _summarize(runs["fixed"]),
            "seeded_random": _summarize(runs["seeded_random"]),
        },
        "runs": [
            {"initialization": mode, "seed_results": runs[mode]}
            for mode in INITIALIZATIONS
        ],
        "paired_seed_comparison": paired,
        "reproducibility": {
            "wall_clock_times_included": False,
            "byte_comparison_expected_across_python_hash_seeds": True,
            "note": (
                "Deterministic reports retain objective traces and sampling counts; "
                "runner-dependent wall-clock timing is excluded."
            ),
        },
        "interpretation_limits": [
            f"This is one four-candidate synthetic problem; {len(seeds)} paired seeds are a limited exploratory comparison, not a high-powered statistical study.",
            "The optimizer, depth, shots, objective, budget and candidate records are held fixed; only initialization strategy changes.",
            "Expected-QUBO-energy changes do not directly establish better feasible portfolios; feasibility and best-feasible gaps are separately reported.",
            "COBYLA local stopping does not prove global QAOA convergence.",
            "Ideal local statevector only; no IBM QPU, device noise, speedup or quantum-advantage claim.",
            "Synthetic candidate records and abstract costs are not physical sites, field evidence or operational logistics."
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--problem-seed", type=int, default=20261210)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=512)
    parser.add_argument("--maxiter", type=int, default=20)
    parser.add_argument("--milp-time-limit-seconds", type=float, default=10.0)
    parser.add_argument("--output", default="/tmp/analogx_qaoa_initialization.json")
    args = parser.parse_args()
    try:
        report = build_initialization_report(
            problem_seed=args.problem_seed,
            seeds=tuple(args.seeds),
            reps=args.reps,
            shots=args.shots,
            maxiter=args.maxiter,
            milp_time_limit_seconds=args.milp_time_limit_seconds,
        )
    except ValueError as exc:
        parser.error(str(exc))

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "problem": report["problem_summary"],
        "classical_reference": report["classical_reference"],
        "initialization_summary": report["initialization_summary"],
        "paired_seed_comparison": report["paired_seed_comparison"],
        "hardware_used": False,
        "quantum_advantage_claimed": False,
    }, indent=2))


if __name__ == "__main__":
    main()
