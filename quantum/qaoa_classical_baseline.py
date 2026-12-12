#!/usr/bin/env python3
"""Produce exact-enumeration and hard-constrained MILP baselines independently of QAOA.

This checkpoint is intentionally separate from local QAOA optimisation so a long
statevector run cannot erase the classical result for a candidate size.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from .classical_milp_baseline import generate_synthetic_problem, solve_milp
    from .field_campaign_qubo import build_model, solve_exact
except ImportError:
    from classical_milp_baseline import generate_synthetic_problem, solve_milp
    from field_campaign_qubo import build_model, solve_exact


def build_classical_scaling_report(
    *,
    candidate_counts: tuple[int, ...] = (4, 6, 8),
    problem_seed: int = 20261210,
    milp_time_limit_seconds: float = 20.0,
) -> dict[str, Any]:
    sizes = tuple(int(size) for size in candidate_counts)
    if not sizes or len(sizes) != len(set(sizes)):
        raise ValueError("candidate_counts must be a non-empty sequence of unique sizes")
    if any(size < 4 or size > 8 for size in sizes):
        raise ValueError("candidate counts must be between four and eight")
    if milp_time_limit_seconds <= 0:
        raise ValueError("MILP time limit must be positive")

    cases: list[dict[str, Any]] = []
    for candidate_count in sizes:
        problem = generate_synthetic_problem(
            candidate_count,
            problem_seed,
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
        gap = (
            float(milp["feasible_qubo_energy_cross_check"]) - exact_energy
            if milp["has_feasible_solution"]
            else None
        )
        proved_optimal = milp["solver_status"] == "optimal"
        matches_exact = gap is not None and abs(gap) <= 1e-6
        if not proved_optimal:
            raise RuntimeError(
                f"MILP did not prove optimality for the {candidate_count}-candidate case"
            )
        if not matches_exact:
            raise RuntimeError(
                f"MILP does not match exact enumeration for the {candidate_count}-candidate case"
            )

        cases.append({
            "candidate_count": candidate_count,
            "synthetic_seed": problem_seed,
            "selected_site_count": int(model["selected_site_count"]),
            "budget_units": int(model["budget_units"]),
            "qubo_binary_variable_count": len(model["variable_order"]),
            "exact": {
                "status": exact["status"],
                "combinations_checked": int(exact["combinations_checked"]),
                "feasible_combinations": int(exact["feasible_combinations"]),
                "optimal_objective": exact_energy,
                "selected_sites": [
                    row["id"] if isinstance(row, dict) else str(row)
                    for row in exact["selected_sites"]
                ],
            },
            "milp": {
                "solver": milp["solver"],
                "status": milp["solver_status"],
                "status_code": int(milp["status_code"]),
                "proved_optimal": proved_optimal,
                "matches_exact": matches_exact,
                "objective_energy": milp["feasible_qubo_energy_cross_check"],
                "mip_relative_gap": milp["mip_relative_gap"],
                "mip_node_count": milp["mip_node_count"],
                "binary_variables": milp["binary_variables"],
                "site_variables": milp["site_variables"],
                "pair_product_auxiliary_variables": milp["pair_product_auxiliary_variables"],
                "constraint_rows": milp["constraint_rows"],
                "scipy_version": milp["scipy_version"],
            },
        })

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "report_type": "independent_exact_milp_classical_scaling_checkpoint",
        "status": "classical_baselines_completed",
        "experiment_design": {
            "candidate_counts": list(sizes),
            "problem_seed": problem_seed,
            "selected_site_count": 2,
            "milp_time_limit_seconds": milp_time_limit_seconds,
            "solver_comparison": [
                "exact_feasible_subset_enumeration",
                "hard_constrained_scipy_highs_milp",
            ],
            "checkpoint_boundary": (
                "This artifact is uploaded independently before the corresponding local "
                "QAOA scaling job. A missing QAOA artifact does not invalidate these "
                "classical results."
            ),
        },
        "cases": cases,
        "interpretation_limits": [
            "Candidate pools, objective tags, priorities and abstract costs are synthetic.",
            "Exact enumeration and MILP prove only the supplied finite model and declared objective.",
            "This classical checkpoint contains no QAOA result and must not be represented as a quantum comparison.",
            "No hardware job or quantum-advantage claim is involved.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-counts", type=int, nargs="+", default=[4, 6, 8])
    parser.add_argument("--problem-seed", type=int, default=20261210)
    parser.add_argument("--milp-time-limit-seconds", type=float, default=20.0)
    parser.add_argument("--output", default="/tmp/analogx_classical_scaling.json")
    args = parser.parse_args()

    report = build_classical_scaling_report(
        candidate_counts=tuple(args.candidate_counts),
        problem_seed=args.problem_seed,
        milp_time_limit_seconds=args.milp_time_limit_seconds,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "cases": [{
            "candidate_count": case["candidate_count"],
            "exact_combinations_checked": case["exact"]["combinations_checked"],
            "milp_status": case["milp"]["status"],
            "milp_relative_gap": case["milp"]["mip_relative_gap"],
            "matches_exact": case["milp"]["matches_exact"],
        } for case in report["cases"]],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
