#!/usr/bin/env python3
"""Profile QAOA circuit construction and one local statevector evaluation.

This is a runtime diagnostic only: it does not optimize angles, compare solution
quality, or submit an IBM Quantum hardware job.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Callable

try:
    from .classical_milp_baseline import generate_synthetic_problem
    from .field_campaign_qubo import build_model
    from .qaoa_runner import to_sparse_pauli_op
except ImportError:
    from classical_milp_baseline import generate_synthetic_problem
    from field_campaign_qubo import build_model
    from qaoa_runner import to_sparse_pauli_op


def _timed(
    name: str,
    operation: Callable[[], Any],
    timings: dict[str, float],
    details: dict[str, Any],
) -> Any:
    print(json.dumps({"event": "phase_started", "phase": name}), flush=True)
    started = time.perf_counter()
    result = operation()
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    timings[name] = round(elapsed_ms, 3)
    details[name] = {"elapsed_ms": timings[name]}
    print(
        json.dumps({"event": "phase_completed", "phase": name, "elapsed_ms": timings[name]}),
        flush=True,
    )
    return result


def build_runtime_profile(
    *,
    candidate_count: int = 8,
    problem_seed: int = 20261210,
    selected_site_count: int = 2,
    reps: int = 1,
    shots: int = 16,
    seed: int = 7,
) -> dict[str, Any]:
    if candidate_count < 4 or candidate_count > 8:
        raise ValueError("candidate_count must be between four and eight")
    if selected_site_count < 1 or selected_site_count > candidate_count:
        raise ValueError("selected_site_count must be within the candidate count")
    if reps < 1 or shots < 1:
        raise ValueError("reps and shots must be positive")

    import numpy as np
    import qiskit
    import scipy
    from qiskit.circuit.library import QAOAAnsatz
    from qiskit.primitives import StatevectorEstimator, StatevectorSampler

    timings: dict[str, float] = {}
    details: dict[str, Any] = {}

    problem = _timed(
        "synthetic_problem_generation",
        lambda: generate_synthetic_problem(
            candidate_count,
            problem_seed,
            selected_site_count=selected_site_count,
        ),
        timings,
        details,
    )
    model = _timed(
        "qubo_model_build",
        lambda: build_model(problem),
        timings,
        details,
    )
    observable = _timed(
        "sparse_pauli_operator_build",
        lambda: to_sparse_pauli_op(model),
        timings,
        details,
    )
    details["sparse_pauli_operator_build"].update({
        "pauli_term_count": len(observable),
        "qubit_count": len(model["variable_order"]),
        "qubo_term_count": len(model["qubo_terms"]),
    })

    ansatz = _timed(
        "flattened_qaoa_ansatz_build",
        lambda: QAOAAnsatz(cost_operator=observable, reps=reps, flatten=True),
        timings,
        details,
    )
    parameters = sorted(ansatz.parameters, key=lambda parameter: parameter.name)
    if len(parameters) != 2 * reps:
        raise RuntimeError(
            f"Expected {2 * reps} QAOA parameters for reps={reps}; got {len(parameters)}"
        )
    if ansatz.num_qubits != len(model["variable_order"]):
        raise RuntimeError("QAOA ansatz qubit count does not match the QUBO variable count")
    details["flattened_qaoa_ansatz_build"].update({
        "flatten": True,
        "qubit_count": ansatz.num_qubits,
        "parameter_count": len(parameters),
        "circuit_depth": ansatz.depth(),
        "circuit_instruction_count": ansatz.size(),
    })

    initial = np.asarray([np.pi / 2] * reps + [np.pi] * reps, dtype=float)
    bound = _timed(
        "parameter_binding",
        lambda: ansatz.assign_parameters(
            {parameter: float(value) for parameter, value in zip(parameters, initial)},
            inplace=False,
        ),
        timings,
        details,
    )

    estimator = StatevectorEstimator(seed=seed)
    expectation = _timed(
        "single_statevector_expectation",
        lambda: float(np.asarray(estimator.run([(bound, observable)]).result()[0].data.evs).item()),
        timings,
        details,
    )
    details["single_statevector_expectation"]["expected_energy"] = expectation

    measured = _timed(
        "measurement_circuit_build",
        lambda: bound.copy(),
        timings,
        details,
    )
    measured.measure_all()
    sampler = StatevectorSampler(seed=seed, default_shots=shots)
    counts = _timed(
        "statevector_sampling",
        lambda: sampler.run([(measured,)]).result()[0].data.meas.get_counts(),
        timings,
        details,
    )
    details["statevector_sampling"].update({
        "shots_requested": shots,
        "shots_returned": sum(int(count) for count in counts.values()),
        "distinct_bitstrings": len(counts),
    })

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "report_type": "qaoa_runtime_profile_only",
        "status": "runtime_profile_completed_no_optimizer",
        "experiment_design": {
            "candidate_count": candidate_count,
            "problem_seed": problem_seed,
            "selected_site_count": selected_site_count,
            "qaoa_reps": reps,
            "shots": shots,
            "seed": seed,
            "optimizer_run": False,
            "optimizer_iterations": 0,
            "qaoa_solution_quality_reported": False,
        },
        "environment": {
            "qiskit_version": qiskit.__version__,
            "scipy_version": scipy.__version__,
            "numpy_version": np.__version__,
        },
        "profile": {
            "qubit_count": len(model["variable_order"]),
            "qubo_term_count": len(model["qubo_terms"]),
            "pauli_term_count": len(observable),
            "circuit_flattened": True,
            "timings_ms": timings,
            "phases": details,
        },
        "hardware": {
            "qiskit_hardware_used": False,
            "hardware_job_submitted": False,
            "device_noise_modelled": False,
            "quantum_advantage_claimed": False,
        },
        "interpretation_limits": [
            "This measures construction, binding, one ideal statevector expectation and a small local sample only.",
            "No COBYLA optimization was run and no optimizer convergence or QAOA solution quality is reported.",
            "All candidate records and objective coefficients are synthetic.",
            "No IBM QPU, noise model, speedup or quantum advantage is involved.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-count", type=int, default=8)
    parser.add_argument("--problem-seed", type=int, default=20261210)
    parser.add_argument("--selected-site-count", type=int, default=2)
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=16)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--output", type=Path, default=Path("/tmp/analogx_qaoa_runtime_profile.json"))
    args = parser.parse_args()

    report = build_runtime_profile(
        candidate_count=args.candidate_count,
        problem_seed=args.problem_seed,
        selected_site_count=args.selected_site_count,
        reps=args.reps,
        shots=args.shots,
        seed=args.seed,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "candidate_count": report["experiment_design"]["candidate_count"],
        "qubits": report["profile"]["qubit_count"],
        "pauli_terms": report["profile"]["pauli_term_count"],
        "timings_ms": report["profile"]["timings_ms"],
        "optimizer_run": False,
        "hardware_job_submitted": False,
    }, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
