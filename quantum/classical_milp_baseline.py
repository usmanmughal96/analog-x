#!/usr/bin/env python3
"""Benchmark a conventional hard-constrained mixed-integer site-portfolio solver.

The four-site ANALOG-X example is real candidate research context but uses
analyst-set illustrative planning assumptions. Larger cases are deterministic
synthetic stress inputs; they do not represent actual sites or field logistics.
No QAOA or quantum hardware job is run by this module.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import random
import time
from pathlib import Path
from typing import Any

try:
    from .field_campaign_qubo import (
        assignment_for_sites,
        build_model,
        evaluate_energy,
        evaluate_portfolio_objective,
        portfolio_objective_coefficients,
        solve_exact,
    )
except ImportError:
    from field_campaign_qubo import (
        assignment_for_sites,
        build_model,
        evaluate_energy,
        evaluate_portfolio_objective,
        portfolio_objective_coefficients,
        solve_exact,
    )


def solve_milp(
    problem: dict[str, Any],
    *,
    time_limit_seconds: float = 10.0,
    mip_rel_gap: float = 0.0,
) -> dict[str, Any]:
    """Solve the same portfolio objective with hard count/budget constraints.

    Pair products z_ij = x_i*x_j are linearized with the standard three binary
    constraints. The model is a MILP, not a quantum solver or an approximation
    to the QUBO penalty terms. For every feasible site set, its objective equals
    the corresponding QUBO energy after exact budget-slack decoding.
    """
    if time_limit_seconds <= 0:
        raise ValueError("time_limit_seconds must be positive")
    if mip_rel_gap < 0:
        raise ValueError("mip_rel_gap cannot be negative")

    model = build_model(problem)
    sites = model["sites"]
    n_sites = len(sites)
    objective = portfolio_objective_coefficients(problem)
    pairwise = [
        item for item in objective["pairwise"]
        if abs(float(item["coefficient"])) > 1e-12
    ]
    pair_count = len(pairwise)
    variable_count = n_sites + pair_count

    try:
        import numpy as np
        import scipy
        from scipy.optimize import Bounds, LinearConstraint, milp
        from scipy.sparse import coo_matrix
    except ImportError as exc:
        raise RuntimeError(
            "Install SciPy from quantum/requirements.txt to run the MILP baseline."
        ) from exc

    costs = [int(site["cost_units"]) for site in sites]
    selected_count = int(model["selected_site_count"])
    budget = int(model["budget_units"])

    c = np.zeros(variable_count, dtype=float)
    c[:n_sites] = np.asarray(objective["linear"], dtype=float)
    for offset, item in enumerate(pairwise):
        c[n_sites + offset] = float(item["coefficient"])

    row_indices: list[int] = []
    column_indices: list[int] = []
    values: list[float] = []
    lower_bounds: list[float] = []
    upper_bounds: list[float] = []

    def add_constraint(
        coefficients: list[tuple[int, float]],
        lower: float,
        upper: float,
    ) -> None:
        row = len(lower_bounds)
        for column, value in coefficients:
            if abs(value) > 1e-12:
                row_indices.append(row)
                column_indices.append(column)
                values.append(float(value))
        lower_bounds.append(float(lower))
        upper_bounds.append(float(upper))

    # Exact selected-site count and the physical budget are hard constraints.
    add_constraint([(i, 1.0) for i in range(n_sites)], selected_count, selected_count)
    add_constraint(
        [(i, float(costs[i])) for i in range(n_sites)],
        -math.inf,
        float(budget),
    )

    # z_ij <= x_i; z_ij <= x_j; x_i + x_j - z_ij <= 1.
    for offset, item in enumerate(pairwise):
        i = int(item["i"])
        j = int(item["j"])
        z = n_sites + offset
        add_constraint([(z, 1.0), (i, -1.0)], -math.inf, 0.0)
        add_constraint([(z, 1.0), (j, -1.0)], -math.inf, 0.0)
        add_constraint([(i, 1.0), (j, 1.0), (z, -1.0)], -math.inf, 1.0)

    matrix = coo_matrix(
        (values, (row_indices, column_indices)),
        shape=(len(lower_bounds), variable_count),
        dtype=float,
    ).tocsr()
    constraints = LinearConstraint(
        matrix,
        np.asarray(lower_bounds, dtype=float),
        np.asarray(upper_bounds, dtype=float),
    )
    bounds = Bounds(
        np.zeros(variable_count, dtype=float),
        np.ones(variable_count, dtype=float),
    )
    integrality = np.ones(variable_count, dtype=np.int32)

    started = time.perf_counter()
    result = milp(
        c,
        integrality=integrality,
        bounds=bounds,
        constraints=constraints,
        options={
            "time_limit": float(time_limit_seconds),
            "mip_rel_gap": float(mip_rel_gap),
        },
    )
    elapsed = time.perf_counter() - started

    status_names = {
        0: "optimal",
        1: "limit_reached",
        2: "infeasible",
        3: "unbounded",
        4: "solver_error",
    }
    status = status_names.get(int(result.status), "unknown")
    solution = result.x
    selected_indices: list[int] | None = None
    feasible = False
    objective_value: float | None = None
    qubo_energy: float | None = None
    selected_cost: int | None = None

    if solution is not None:
        selected_indices = [
            i for i, value in enumerate(solution[:n_sites]) if float(value) >= 0.5
        ]
        selected_cost = sum(costs[i] for i in selected_indices)
        feasible = (
            len(selected_indices) == selected_count
            and selected_cost <= budget
            and all(
                abs(float(value) - round(float(value))) <= 1e-5
                for value in solution
            )
        )
        if feasible:
            objective_value = evaluate_portfolio_objective(problem, selected_indices)
            bits = assignment_for_sites(model, tuple(selected_indices))
            qubo_energy = evaluate_energy(model, bits)
            if not math.isclose(
                objective_value, qubo_energy, rel_tol=1e-8, abs_tol=1e-6
            ):
                raise RuntimeError(
                    "Hard-constrained MILP objective does not match the feasible QUBO energy"
                )
        else:
            selected_indices = None
            selected_cost = None

    selected_rows = (
        [
            {"id": sites[i]["id"], "name": sites[i].get("name", sites[i]["id"])}
            for i in selected_indices
        ]
        if selected_indices is not None
        else []
    )

    return {
        "solver": "scipy.optimize.milp / HiGHS",
        "solver_status": status,
        "status_code": int(result.status),
        "success": bool(result.success),
        "has_feasible_solution": feasible,
        "candidate_count": n_sites,
        "selected_site_count_required": selected_count,
        "selected_site_count_returned": len(selected_rows) if feasible else None,
        "budget_units": budget,
        "selected_cost_units": selected_cost,
        "selected_sites": selected_rows,
        "objective_value_minimized": objective_value,
        "feasible_qubo_energy_cross_check": qubo_energy,
        "mip_relative_gap": (
            float(result.mip_gap) if getattr(result, "mip_gap", None) is not None else None
        ),
        "mip_node_count": (
            int(result.mip_node_count)
            if getattr(result, "mip_node_count", None) is not None
            else None
        ),
        "solver_objective_bound": (
            float(result.mip_dual_bound)
            if getattr(result, "mip_dual_bound", None) is not None
            else None
        ),
        "solve_time_seconds": elapsed,
        "binary_variables": variable_count,
        "site_variables": n_sites,
        "pair_product_auxiliary_variables": pair_count,
        "constraint_rows": len(lower_bounds),
        "scipy_version": scipy.__version__,
        "solver_message": str(result.message),
        "interpretation": (
            "Conventional classical mixed-integer optimisation with hard site-count "
            "and budget constraints. An optimal status proves optimality only for "
            "this finite input and its analyst-supplied objective coefficients."
        ),
    }


def generate_synthetic_problem(candidate_count: int, seed: int, selected_site_count: int = 3) -> dict[str, Any]:
    """Create a deterministic algorithm-stress input, not a real site catalogue."""
    if candidate_count < 4:
        raise ValueError("Synthetic candidate_count must be at least four")
    if selected_site_count < 1 or selected_site_count > candidate_count:
        raise ValueError("selected_site_count must be between one and candidate_count")

    rng = random.Random(seed + 7919 * candidate_count)
    objective_names = [
        "aeolian", "sediment", "volcanic", "cryosphere",
        "remote_sensing", "hydrology", "thermal", "geomorphology",
    ]
    families = ["playa", "volcanic", "glacier", "coastal", "desert", "highland"]
    sites = []
    for index in range(candidate_count):
        tag_count = rng.randint(1, 4)
        sites.append({
            "id": f"synthetic_site_{index + 1:03d}",
            "name": f"Synthetic candidate {index + 1:03d}",
            "environment_family": rng.choice(families),
            "planning_priority": round(rng.uniform(0.4, 1.8), 3),
            "cost_units": rng.randint(1, 8),
            "objective_tags": sorted(rng.sample(objective_names, tag_count)),
            "evidence_state": "synthetic_algorithm_benchmark_only",
        })

    selected_count = int(selected_site_count)
    cheapest_costs = sorted(int(site["cost_units"]) for site in sites)[:selected_count]
    budget = sum(cheapest_costs) + selected_count * 4
    return {
        "problem_name": (
            f"Synthetic classical portfolio stress case ({candidate_count} candidates)"
        ),
        "selected_site_count": selected_count,
        "budget_units": budget,
        "priority_weight": 1.0,
        "complementarity_weight": 0.35,
        "redundancy_weight": 0.45,
        "same_family_penalty": 0.75,
        "mission_objectives": {
            name: round(rng.uniform(0.5, 2.0), 2) for name in objective_names
        },
        "scenario_assumptions": {
            "status": "synthetic_algorithm_benchmark_only",
            "seed": seed,
            "generation": "Deterministic Python random.Random inputs, seeded by candidate count.",
            "not_real": (
                "Synthetic IDs, families, priorities, costs and objective tags do not "
                "describe physical locations, measured logistics, field access, or "
                "planetary analog suitability."
            ),
        },
        "sites": sites,
    }


def build_benchmark_report(
    reference_problem: dict[str, Any],
    *,
    sizes: tuple[int, ...] = (4, 12, 24, 40),
    seed: int = 20261209,
    time_limit_seconds: float = 10.0,
    exact_max_sites: int = 24,
) -> dict[str, Any]:
    if not sizes or any(size < 4 for size in sizes):
        raise ValueError("sizes must contain candidate counts of at least four")
    if len(set(sizes)) != len(sizes):
        raise ValueError("sizes must be unique")

    cases = []
    for size in sizes:
        if size == len(reference_problem.get("sites", [])):
            problem = reference_problem
            input_kind = "existing_four_candidate_illustrative_ANALOG-X_problem"
        else:
            problem = generate_synthetic_problem(size, seed)
            input_kind = "deterministic_synthetic_stress_case"

        model = build_model(problem)
        milp_result = solve_milp(
            problem,
            time_limit_seconds=time_limit_seconds,
            mip_rel_gap=0.0,
        )
        exact_result = None
        exact_match = None
        if size <= exact_max_sites:
            exact_result = solve_exact(model)
            if milp_result["has_feasible_solution"]:
                exact_match = math.isclose(
                    float(exact_result["qubo_energy"]),
                    float(milp_result["feasible_qubo_energy_cross_check"]),
                    rel_tol=1e-8,
                    abs_tol=1e-6,
                )
            else:
                exact_match = False

        cases.append({
            "candidate_count": size,
            "input_kind": input_kind,
            "selected_site_count": int(model["selected_site_count"]),
            "budget_units": int(model["budget_units"]),
            "qubo_binary_variable_count": len(model["variable_order"]),
            "exact_enumeration": (
                {
                    "performed": True,
                    "status": exact_result["status"],
                    "combinations_checked": exact_result["combinations_checked"],
                    "feasible_combinations": exact_result["feasible_combinations"],
                    "optimal_qubo_energy": exact_result["qubo_energy"],
                    "selected_site_ids": [
                        row["id"] for row in exact_result["selected_sites"]
                    ],
                    "milp_energy_match": exact_match,
                }
                if exact_result is not None
                else {"performed": False, "reason": "above exact_max_sites"}
            ),
            "milp": milp_result,
        })

    exact_cases = [
        case for case in cases if case["exact_enumeration"]["performed"]
    ]
    exact_checks_passed = all(
        case["exact_enumeration"]["milp_energy_match"] is True
        for case in exact_cases
    )
    all_milp_optimal = all(case["milp"]["solver_status"] == "optimal" for case in cases)
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "report_type": "classical_milp_scaling_and_exact_cross_check",
        "status": (
            "all_cases_optimal"
            if all_milp_optimal
            else "completed_with_nonoptimal_or_time_limited_cases"
        ),
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "method": {
            "solver": "SciPy scipy.optimize.milp backed by HiGHS",
            "formulation": (
                "Binary site variables plus binary pair-product variables; pairwise "
                "objective interactions are linearized with three inequalities per "
                "nonzero pair. Site count and total abstract cost are hard constraints."
            ),
            "objective_source": "Shared unpenalized portfolio objective also used by the QUBO builder.",
            "requested_relative_mip_gap": 0.0,
            "time_limit_seconds_per_case": time_limit_seconds,
            "synthetic_seed": seed,
            "exact_enumeration_max_candidate_count": exact_max_sites,
        },
        "cases": cases,
        "checks": {
            "all_small_instance_milp_objectives_match_exact_enumeration": exact_checks_passed,
            "small_instance_exact_check_count": len(exact_cases),
            "all_milp_cases_proved_optimal": all_milp_optimal,
        },
        "quantum_comparison": {
            "qaoa_run_performed": False,
            "ibm_qpu_used": False,
            "hardware_job_submitted": False,
            "quantum_advantage_claimed": False,
            "note": (
                "This establishes a conventional classical baseline and a larger "
                "synthetic problem family for later matched comparisons. It does not "
                "compare QAOA at these sizes and makes no quantum speedup claim."
            ),
        },
        "limitations": [
            "The four named Pakistan research areas use analyst-set priorities and abstract costs, not measured field logistics or approved access.",
            "All larger benchmark candidates and attributes are deterministic synthetic inputs, not real locations or scientific evidence.",
            "Optimality applies only to the finite model and its declared objective coefficients.",
            "A time-limited incumbent is feasible but is not a proven optimum; its reported MIP gap and solver status must be retained.",
            "This is an optimisation-method benchmark, not analog validation, field-campaign authorisation, or mission-suitability evidence.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="quantum/examples/pakistan_field_campaign.json",
        help="Four-site reference problem used for the existing ANALOG-X case.",
    )
    parser.add_argument("--output", default="/tmp/analogx_classical_milp_benchmark.json")
    parser.add_argument("--sizes", type=int, nargs="+", default=[4, 12, 24, 40])
    parser.add_argument("--seed", type=int, default=20261209)
    parser.add_argument("--time-limit-seconds", type=float, default=10.0)
    parser.add_argument("--exact-max-sites", type=int, default=24)
    args = parser.parse_args()
    if args.time_limit_seconds <= 0:
        parser.error("--time-limit-seconds must be positive")

    reference = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report = build_benchmark_report(
        reference,
        sizes=tuple(args.sizes),
        seed=args.seed,
        time_limit_seconds=args.time_limit_seconds,
        exact_max_sites=args.exact_max_sites,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "checks": report["checks"],
        "cases": [
            {
                "candidate_count": case["candidate_count"],
                "milp_status": case["milp"]["solver_status"],
                "milp_gap": case["milp"]["mip_relative_gap"],
                "solve_time_seconds": case["milp"]["solve_time_seconds"],
                "exact_match": case["exact_enumeration"].get("milp_energy_match"),
            }
            for case in report["cases"]
        ],
        "quantum_advantage_claimed": report["quantum_comparison"]["quantum_advantage_claimed"],
    }, indent=2))


if __name__ == "__main__":
    main()
