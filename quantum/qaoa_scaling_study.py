#!/usr/bin/env python3
"""Run a reproducible 4/6/8-candidate exact/MILP/local-QAOA scaling sweep.

All cases are deterministic synthetic optimisation inputs. The runner uses only
local Qiskit statevector primitives and never submits a hardware job.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from .matched_qaoa_milp_benchmark import build_matched_report
except ImportError:
    from matched_qaoa_milp_benchmark import build_matched_report

DEFAULT_CANDIDATE_COUNTS = (4, 6, 8)
DEFAULT_SEEDS = (7, 42)


def build_scaling_report(
    *,
    candidate_counts: tuple[int, ...] = DEFAULT_CANDIDATE_COUNTS,
    problem_seed: int = 20261210,
    qaoa_seeds: tuple[int, ...] = DEFAULT_SEEDS,
    reps: int = 1,
    shots: int = 64,
    maxiter: int = 2,
    milp_time_limit_seconds: float = 20.0,
) -> dict[str, Any]:
    sizes = tuple(int(x) for x in candidate_counts)
    if not sizes or len(sizes) != len(set(sizes)):
        raise ValueError("candidate_counts must be a non-empty sequence of unique sizes")
    if any(size < 4 or size > 8 for size in sizes):
        raise ValueError("candidate counts must be between four and eight for this controlled pilot")
    if len(qaoa_seeds) < 2 or len(qaoa_seeds) != len(set(qaoa_seeds)):
        raise ValueError("At least two distinct QAOA seeds are required")
    if reps < 1 or shots < 1 or maxiter < 1 or milp_time_limit_seconds <= 0:
        raise ValueError("reps, shots, maxiter and MILP time limit must be positive")

    cases = []
    for candidate_count in sizes:
        matched = build_matched_report(
            candidate_count=candidate_count,
            problem_seed=problem_seed,
            qaoa_seeds=qaoa_seeds,
            reps=reps,
            shots=shots,
            maxiter=maxiter,
            milp_time_limit_seconds=milp_time_limit_seconds,
        )
        if matched["milp_vs_exact"]["milp_proved_optimal"] is not True:
            raise RuntimeError(
                f"MILP did not prove optimality for the {candidate_count}-candidate case"
            )
        if matched["milp_vs_exact"]["matches_exact_within_tolerance"] is not True:
            raise RuntimeError(
                f"MILP does not match exact enumeration for the {candidate_count}-candidate case"
            )
        if matched["local_qaoa"]["qiskit_hardware_used"] or matched["local_qaoa"]["hardware_job_submitted"]:
            raise RuntimeError("Scaling study must remain local; hardware use is forbidden")

        cases.append({
            "candidate_count": candidate_count,
            "synthetic_seed": matched["problem_summary"]["synthetic_seed"],
            "selected_site_count": matched["problem_summary"]["selected_site_count"],
            "budget_units": matched["problem_summary"]["budget_units"],
            "qubo_binary_variable_count": matched["problem_summary"]["qubo_binary_variable_count"],
            "exact": {
                "combinations_checked": matched["exact_classical"]["combinations_checked"],
                "feasible_combinations": matched["exact_classical"]["feasible_combinations"],
                "optimal_objective": matched["exact_classical"]["qubo_energy"],
                "selected_sites": matched["exact_classical"]["selected_sites"],
            },
            "milp": {
                "solver": matched["milp"]["solver"],
                "status": matched["milp"]["solver_status"],
                "proved_optimal": matched["milp_vs_exact"]["milp_proved_optimal"],
                "matches_exact": matched["milp_vs_exact"]["matches_exact_within_tolerance"],
                "mip_relative_gap": matched["milp"]["mip_relative_gap"],
                "mip_node_count": matched["milp"]["mip_node_count"],
                "objective_energy": matched["milp"]["feasible_qubo_energy_cross_check"],
            },
            "local_qaoa": {
                "primitive": matched["local_qaoa"]["primitive"],
                "qiskit_hardware_used": False,
                "hardware_job_submitted": False,
                "device_noise_modelled": False,
                "quantum_advantage_claimed": False,
                "reps": matched["local_qaoa"]["reps"],
                "shots_per_seed": matched["local_qaoa"]["shots_per_seed"],
                "maxiter": matched["local_qaoa"]["maxiter"],
                "seeds": matched["local_qaoa"]["seeds"],
                "seed_results": matched["local_qaoa"]["seed_results"],
                "summary": matched["local_qaoa"]["summary"],
            },
        })

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "report_type": "synthetic_qaoa_candidate_count_scaling",
        "status": "controlled_synthetic_scaling_sweep_completed",
        "experiment_design": {
            "candidate_counts": list(sizes),
            "problem_seed": problem_seed,
            "selected_site_count": 2,
            "qaoa_seeds": list(qaoa_seeds),
            "reps": reps,
            "shots_per_seed": shots,
            "cobyla_maxiter": maxiter,
            "milp_time_limit_seconds": milp_time_limit_seconds,
            "objective_definition": "The same deterministic portfolio objective builder is used by exact enumeration, hard-constrained MILP and local QAOA for each finite candidate pool.",
            "cross_size_comparability": "Candidate pools are independently generated synthetic cases at each size. Solver comparisons are matched within each case, not between the identities of candidates across sizes.",
            "budget_profile": "bounded_scaling_pilot",
            "budget_profile_note": "The same deliberately small COBYLA iteration cap and shot count are applied at every candidate count so the 4/6/8 results are directly matched on computational budget. This is a feasibility/scaling pilot, not an optimizer-convergence or final solution-quality study.",
        },
        "cases": cases,
        "interpretation_limits": [
            "Every candidate and planning assumption is synthetic; no physical site, measured travel time, cost, permit, sample capacity or crew logistics is represented.",
            "Exact enumeration proves the optimum only for each supplied finite synthetic candidate pool.",
            "The MILP baseline is called optimal only where its solver status proves optimality and its objective matches exact enumeration.",
            "QAOA uses ideal local statevector simulation; no IBM QPU, device noise, hardware queue, calibration or hardware job is involved.",
            "Feasible-shot fraction and best-feasible gap are separate outcomes; neither alone establishes practical solver performance.",
            "This is a small-instance scaling diagnostic, not a speedup, quantum advantage, field campaign recommendation or planetary science result.",
            "The bounded scaling workflow uses two COBYLA iterations and 64 shots at every candidate count. Results should not be compared for optimizer convergence against the separate 20/60-iteration four-candidate studies.",
        ],
        "hardware": {
            "qiskit_hardware_used": False,
            "hardware_job_submitted": False,
            "device_noise_modelled": False,
            "quantum_advantage_claimed": False,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-counts", type=int, nargs="+", default=list(DEFAULT_CANDIDATE_COUNTS))
    parser.add_argument("--problem-seed", type=int, default=20261210)
    parser.add_argument("--qaoa-seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=256)
    parser.add_argument("--maxiter", type=int, default=8)
    parser.add_argument("--milp-time-limit-seconds", type=float, default=20.0)
    parser.add_argument("--output", default="/tmp/analogx_qaoa_scaling.json")
    args = parser.parse_args()

    report = build_scaling_report(
        candidate_counts=tuple(args.candidate_counts),
        problem_seed=args.problem_seed,
        qaoa_seeds=tuple(args.qaoa_seeds),
        reps=args.reps,
        shots=args.shots,
        maxiter=args.maxiter,
        milp_time_limit_seconds=args.milp_time_limit_seconds,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "cases": [{
            "candidate_count": case["candidate_count"],
            "qubits": case["qubo_binary_variable_count"],
            "exact_combinations": case["exact"]["combinations_checked"],
            "milp_status": case["milp"]["status"],
            "qaoa_exact_recoveries": case["local_qaoa"]["summary"]["exact_energy_recovered_runs"],
            "mean_feasible_shot_fraction": case["local_qaoa"]["summary"]["feasible_shot_fraction"]["mean"],
        } for case in report["cases"]],
        "qiskit_hardware_used": False,
        "quantum_advantage_claimed": False,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
