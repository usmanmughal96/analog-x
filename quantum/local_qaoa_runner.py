#!/usr/bin/env python3
"""Run a small ANALOG-X QAOA experiment using Qiskit's local statevector primitives.

This performs an ideal statevector simulation on the local CPU. It does not use
IBM Quantum hardware, device-noise models, or claim a quantum advantage.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Callable

try:
    from .field_campaign_qubo import build_model, solve_exact
    from .qaoa_runner import evaluate_sample, to_sparse_pauli_op, assignment_from_counts_bitstring
except ImportError:
    from field_campaign_qubo import build_model, solve_exact
    from qaoa_runner import evaluate_sample, to_sparse_pauli_op, assignment_from_counts_bitstring


def run_local_qaoa(
    model: dict[str, Any],
    *,
    reps: int = 1,
    shots: int = 2000,
    maxiter: int = 80,
    seed: int = 7,
    initialization: str = "fixed",
    progress_callback: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    if reps < 1 or shots < 1 or maxiter < 1:
        raise ValueError("reps, shots and maxiter must be positive")
    if initialization not in {"fixed", "seeded_random"}:
        raise ValueError("initialization must be fixed or seeded_random")

    try:
        import numpy as np
        from scipy.optimize import minimize
        from qiskit.circuit.library import QAOAAnsatz
        from qiskit.primitives import StatevectorEstimator, StatevectorSampler
    except ImportError as exc:
        raise RuntimeError(
            "Install quantum/requirements.txt to run the local Qiskit statevector experiment."
        ) from exc

    def emit_progress(event: str, **details: Any) -> None:
        if progress_callback is not None:
            progress_callback({"event": event, **details})

    operator_started = time.perf_counter()
    observable = to_sparse_pauli_op(model)
    operator_build_ms = (time.perf_counter() - operator_started) * 1000.0

    # Qiskit recommends flatten=True for execution; nested ansatz gates can make
    # parameter binding disproportionately expensive as the QUBO grows.
    ansatz_started = time.perf_counter()
    ansatz = QAOAAnsatz(cost_operator=observable, reps=reps, flatten=True)
    ansatz_build_ms = (time.perf_counter() - ansatz_started) * 1000.0
    # Sort by stable parameter name so bindings do not depend on process hash order.
    parameters = sorted(ansatz.parameters, key=lambda parameter: parameter.name)
    emit_progress(
        "circuit_prepared",
        operator_build_ms=round(operator_build_ms, 3),
        ansatz_build_ms=round(ansatz_build_ms, 3),
        qubit_count=ansatz.num_qubits,
        parameter_count=len(parameters),
        pauli_term_count=len(observable),
    )
    if len(parameters) != 2 * reps:
        raise RuntimeError(
            f"Expected {2 * reps} QAOA parameters for reps={reps}; received {len(parameters)}"
        )
    if ansatz.num_qubits != len(model["variable_order"]):
        raise RuntimeError("QAOA circuit qubit count does not match QUBO variable count")

    estimator = StatevectorEstimator(seed=seed)
    objective_trace: list[float] = []

    def objective(values: Any) -> float:
        evaluation = len(objective_trace) + 1
        objective_started = time.perf_counter()
        emit_progress("objective_started", evaluation=evaluation)

        binding_started = time.perf_counter()
        bound = ansatz.assign_parameters(
            {parameter: float(value) for parameter, value in zip(parameters, values)},
            inplace=False,
        )
        binding_ms = (time.perf_counter() - binding_started) * 1000.0
        emit_progress(
            "objective_parameters_bound",
            evaluation=evaluation,
            binding_ms=round(binding_ms, 3),
        )

        expectation_started = time.perf_counter()
        pub_result = estimator.run([(bound, observable)]).result()[0]
        energy = float(np.asarray(pub_result.data.evs).item())
        expectation_ms = (time.perf_counter() - expectation_started) * 1000.0
        if not np.isfinite(energy):
            raise ValueError("StatevectorEstimator returned a non-finite objective value")
        objective_trace.append(energy)
        emit_progress(
            "objective_completed",
            evaluation=evaluation,
            binding_ms=round(binding_ms, 3),
            expectation_ms=round(expectation_ms, 3),
            objective_elapsed_ms=round((time.perf_counter() - objective_started) * 1000.0, 3),
            expected_energy=energy,
        )
        return energy

    # The default matches the hardware runner convention; seeded_random enables a
    # reproducible multi-start sensitivity experiment without changing the QUBO.
    if initialization == "fixed":
        initial = np.asarray([np.pi / 2] * reps + [np.pi] * reps, dtype=float)
    else:
        initial = np.random.default_rng(seed).uniform(0.0, 2.0 * np.pi, size=2 * reps)
    # Qiskit's reference StatevectorEstimator is exact for unitary circuits.
    # Verify that premise in-process before handing the objective to COBYLA.
    # This isolates estimator stochasticity from optimizer/platform sensitivity.
    preflight_bound = ansatz.assign_parameters(
        {parameter: float(value) for parameter, value in zip(parameters, initial)},
        inplace=False,
    )
    preflight_values = []
    preflight_started = time.perf_counter()
    for _ in range(2):
        preflight_result = estimator.run([(preflight_bound, observable)]).result()[0]
        preflight_values.append(float(np.asarray(preflight_result.data.evs).item()))
    preflight_elapsed_ms = (time.perf_counter() - preflight_started) * 1000.0
    preflight_delta = abs(preflight_values[0] - preflight_values[1])
    non_unitary_operations = [
        instruction.operation.name
        for instruction in ansatz.data
        if instruction.operation.name in {"measure", "reset", "initialize"}
    ]
    emit_progress(
        "statevector_determinism_preflight",
        repeated_expectation_values=preflight_values,
        max_absolute_delta=preflight_delta,
        elapsed_ms=round(preflight_elapsed_ms, 3),
        non_unitary_operations=non_unitary_operations,
        expected_to_be_exact=not non_unitary_operations,
    )
    if non_unitary_operations:
        raise RuntimeError(
            "The local QAOA objective circuit must be unitary before measurement; "
            f"found {non_unitary_operations}"
        )
    if preflight_delta > 1e-10:
        raise RuntimeError(
            "Repeated exact statevector expectations differed by more than 1e-10; "
            "refusing to optimize a non-reproducible objective."
        )

    emit_progress(
        "optimizer_started",
        optimizer="SciPy COBYLA",
        maxiter=maxiter,
        seed=seed,
        initialization=initialization,
    )
    optimization_started = time.perf_counter()
    optimization = minimize(
        objective,
        initial,
        method="COBYLA",
        options={"maxiter": maxiter, "rhobeg": 0.5},
        tol=1e-3,
    )
    optimization_elapsed_ms = (time.perf_counter() - optimization_started) * 1000.0
    emit_progress(
        "optimizer_completed",
        elapsed_ms=round(optimization_elapsed_ms, 3),
        objective_evaluations=len(objective_trace),
        iterations=int(getattr(optimization, "nit", len(objective_trace))),
        success=bool(optimization.success),
    )

    optimized = ansatz.assign_parameters(
        {parameter: float(value) for parameter, value in zip(parameters, optimization.x)},
        inplace=False,
    )
    measured = optimized.copy()
    measured.measure_all()
    sampler = StatevectorSampler(seed=seed, default_shots=shots)
    emit_progress("sampling_started", shots=shots)
    sampling_started = time.perf_counter()
    sampled_result = sampler.run([(measured,)]).result()[0]
    sampling_elapsed_ms = (time.perf_counter() - sampling_started) * 1000.0
    counts = sampled_result.data.meas.get_counts()
    emit_progress(
        "sampling_completed",
        elapsed_ms=round(sampling_elapsed_ms, 3),
        shots=sum(int(count) for count in counts.values()),
        distinct_bitstrings=len(counts),
    )
    total_shots = sum(int(count) for count in counts.values())
    if total_shots <= 0:
        raise RuntimeError("Local Qiskit sampler returned no measurement shots")

    samples = []
    for bitstring, count in counts.items():
        bits = assignment_from_counts_bitstring(str(bitstring), len(model["variable_order"]))
        sample = evaluate_sample(model, bits)
        sample["count"] = int(count)
        sample["probability"] = float(count) / total_shots
        samples.append(sample)
    samples.sort(key=lambda row: (not row["feasible"], row["qubo_energy"], -row["count"]))

    feasible_counts = sum(row["count"] for row in samples if row["feasible"])
    feasible_samples = [row for row in samples if row["feasible"]]
    emit_progress("exact_baseline_started")
    exact_started = time.perf_counter()
    exact = solve_exact(model)
    exact_elapsed_ms = (time.perf_counter() - exact_started) * 1000.0
    emit_progress(
        "exact_baseline_completed",
        elapsed_ms=round(exact_elapsed_ms, 3),
        combinations_checked=exact["combinations_checked"],
    )
    best = feasible_samples[0] if feasible_samples else None
    exact_energy = float(exact["qubo_energy"])
    energy_gap = (
        float(best["qubo_energy"]) - exact_energy
        if best is not None
        else None
    )

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "status": "local_statevector_qaoa_completed",
        "simulation": {
            "primitive": "Qiskit StatevectorEstimator + StatevectorSampler",
            "qiskit_hardware_used": False,
            "hardware_job_submitted": False,
            "device_noise_modelled": False,
            "qubit_count": ansatz.num_qubits,
            "qaoa_reps": reps,
            "shots": shots,
            "optimizer": "SciPy COBYLA",
            "maxiter": maxiter,
            "random_seed": seed,
            "initialization_strategy": initialization,
            "parameter_order": [parameter.name for parameter in parameters],
            "initial_parameters": [float(value) for value in initial],
        },
        "optimization": {
            "success": bool(optimization.success),
            "message": str(optimization.message),
            "iterations": int(getattr(optimization, "nit", len(objective_trace))),
            "objective_evaluations": len(objective_trace),
            "final_expected_energy": float(objective_trace[-1]) if objective_trace else None,
            "objective_trace": objective_trace,
        },
        "sampling": {
            "total_shots": total_shots,
            "distinct_bitstrings": len(samples),
            "feasible_shots": feasible_counts,
            "feasible_shot_fraction": feasible_counts / total_shots,
            "best_feasible_sample": best,
            "top_samples": samples[:10],
            "all_samples": samples,
        },
        "classical_exact_baseline": exact,
        "comparison": {
            "best_feasible_sample_energy_gap_from_exact": energy_gap,
            "exact_baseline_for_supplied_finite_input_only": True,
            "quantum_advantage_claimed": False,
            "interpretation": (
                "Ideal local statevector simulation is a correctness and exploration tool, "
                "not a hardware result, noisy-device benchmark, speedup claim or evidence "
                "that a field campaign is scientifically valid or authorized."
            ),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="quantum/examples/pakistan_field_campaign.json")
    parser.add_argument("--output", default="quantum/local_qaoa_result.json")
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=2000)
    parser.add_argument("--maxiter", type=int, default=80)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--initialization", choices=("fixed", "seeded_random"), default="fixed")
    args = parser.parse_args()

    if args.reps < 1 or args.shots < 1 or args.maxiter < 1:
        parser.error("reps, shots and maxiter must be positive")

    problem = json.loads(Path(args.input).read_text(encoding="utf-8"))
    model = build_model(problem)
    report = run_local_qaoa(
        model,
        reps=args.reps,
        shots=args.shots,
        maxiter=args.maxiter,
        seed=args.seed,
        initialization=args.initialization,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "qubits": report["simulation"]["qubit_count"],
        "shots": report["sampling"]["total_shots"],
        "feasible_shot_fraction": report["sampling"]["feasible_shot_fraction"],
        "best_feasible_sample": report["sampling"]["best_feasible_sample"],
        "energy_gap": report["comparison"]["best_feasible_sample_energy_gap_from_exact"],
        "quantum_advantage_claimed": report["comparison"]["quantum_advantage_claimed"],
        "hardware_job_submitted": report["simulation"]["hardware_job_submitted"],
    }, indent=2))


if __name__ == "__main__":
    main()
