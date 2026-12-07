#!/usr/bin/env python3
"""Compare local QAOA feasibility under different QUBO penalty weights.

This is a small ideal-statevector method diagnostic, not a hardware benchmark,
quantum-advantage claim, field logistics model, or scientific analog ranking.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any

try:
    from .field_campaign_qubo import build_model, solve_exact
    from .local_qaoa_runner import run_local_qaoa
except ImportError:
    from field_campaign_qubo import build_model, solve_exact
    from local_qaoa_runner import run_local_qaoa


DEFAULT_PENALTIES = (25.0, 100.0, 1000.0)


def run_penalty_sensitivity(
    problem: dict[str, Any],
    *,
    penalties: tuple[float, ...] = DEFAULT_PENALTIES,
    reps: int = 1,
    shots: int = 1200,
    maxiter: int = 45,
    seed: int = 7,
) -> dict[str, Any]:
    if not penalties or any(value <= 0 for value in penalties):
        raise ValueError("Penalty values must be positive and non-empty")
    if len(set(penalties)) != len(penalties):
        raise ValueError("Penalty values must be unique")

    results = []
    exact_reference = None
    for penalty in penalties:
        scenario = copy.deepcopy(problem)
        scenario["cardinality_penalty"] = float(penalty)
        scenario["budget_penalty"] = float(penalty)
        model = build_model(scenario)
        exact = solve_exact(model)
        if exact_reference is None:
            exact_reference = exact
        elif exact["selected_sites"] != exact_reference["selected_sites"]:
            raise RuntimeError("The exact feasible site portfolio changed under penalty-only adjustments")
        elif abs(float(exact["qubo_energy"]) - float(exact_reference["qubo_energy"])) > 1e-8:
            raise RuntimeError("The exact feasible energy changed under penalty-only adjustments")

        result = run_local_qaoa(
            model,
            reps=reps,
            shots=shots,
            maxiter=maxiter,
            seed=seed,
        )
        sampling = result["sampling"]
        comparison = result["comparison"]
        results.append({
            "penalty_weight": float(penalty),
            "cardinality_penalty": float(penalty),
            "budget_penalty": float(penalty),
            "optimizer_success": result["optimization"]["success"],
            "objective_evaluations": result["optimization"]["objective_evaluations"],
            "feasible_shots": sampling["feasible_shots"],
            "total_shots": sampling["total_shots"],
            "feasible_shot_fraction": sampling["feasible_shot_fraction"],
            "best_feasible_sample": sampling["best_feasible_sample"],
            "energy_gap_from_exact": comparison["best_feasible_sample_energy_gap_from_exact"],
        })

    ranked = sorted(
        results,
        key=lambda item: (
            -float(item["feasible_shot_fraction"]),
            float("inf") if item["energy_gap_from_exact"] is None else float(item["energy_gap_from_exact"]),
            item["penalty_weight"],
        ),
    )
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "status": "local_statevector_penalty_sensitivity_completed",
        "experiment": {
            "method": "Repeat the same QAOA problem with identical seed, reps, shots and iteration limit while changing only the cardinality/budget penalty weight.",
            "primitive": "Qiskit StatevectorEstimator + StatevectorSampler",
            "qiskit_hardware_used": False,
            "hardware_job_submitted": False,
            "device_noise_modelled": False,
            "reps": reps,
            "shots_per_setting": shots,
            "maxiter": maxiter,
            "seed": seed,
            "penalty_values": list(penalties),
        },
        "exact_feasible_baseline": exact_reference,
        "results": results,
        "highest_feasible_sampling_rate_setting": ranked[0]["penalty_weight"],
        "interpretation_limits": [
            "This is a small four-site synthetic planning example with analyst-set priorities and abstract cost units.",
            "Only the penalty coefficients vary; the site data, objective tags, initial QAOA parameters, seed and sampling shots are held fixed.",
            "A higher feasible-shot fraction in this single setting is not a general algorithmic advantage or proof of better optimization.",
            "Local statevector simulation is ideal and noiseless; it does not represent IBM hardware noise, calibration or queue conditions.",
            "No field campaign recommendation, site access approval, analog validation or mission suitability is produced.",
        ],
        "quantum_advantage_claimed": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="quantum/examples/pakistan_field_campaign.json")
    parser.add_argument("--output", default="quantum/local_qaoa_penalty_sensitivity.json")
    parser.add_argument("--penalties", nargs="+", type=float, default=list(DEFAULT_PENALTIES))
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=1200)
    parser.add_argument("--maxiter", type=int, default=45)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    problem = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report = run_penalty_sensitivity(
        problem,
        penalties=tuple(args.penalties),
        reps=args.reps,
        shots=args.shots,
        maxiter=args.maxiter,
        seed=args.seed,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "highest_feasible_sampling_rate_setting": report["highest_feasible_sampling_rate_setting"],
        "results": [
            {
                "penalty_weight": item["penalty_weight"],
                "feasible_shot_fraction": item["feasible_shot_fraction"],
                "energy_gap_from_exact": item["energy_gap_from_exact"],
                "best_feasible_sites": (
                    item["best_feasible_sample"]["selected_sites"]
                    if item["best_feasible_sample"] else None
                ),
            }
            for item in report["results"]
        ],
        "quantum_advantage_claimed": report["quantum_advantage_claimed"],
    }, indent=2))


if __name__ == "__main__":
    main()
