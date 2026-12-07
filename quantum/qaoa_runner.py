#!/usr/bin/env python3
"""Optional IBM Quantum QAOA runner for the ANALOG-X field-campaign QUBO.

No quantum service call is made unless this script is explicitly executed with
an IBM Quantum account configured. Use the classical exact baseline first.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

try:
    from .field_campaign_qubo import build_model, evaluate_energy, solve_exact, to_pauli_terms
except ImportError:
    from field_campaign_qubo import build_model, evaluate_energy, solve_exact, to_pauli_terms


def to_sparse_pauli_op(model: dict[str, Any]):
    try:
        from qiskit.quantum_info import SparsePauliOp
    except ImportError as exc:
        raise RuntimeError("Install the optional Qiskit requirements in quantum/requirements.txt") from exc
    terms = to_pauli_terms(model)
    return SparsePauliOp.from_list([(item["pauli"], complex(item["coefficient"])) for item in terms])


def assignment_from_counts_bitstring(bitstring: str, variable_count: int) -> list[int]:
    compact = bitstring.replace(" ", "")
    bits = [int(value) for value in compact[::-1]]
    if len(bits) != variable_count:
        raise ValueError("Sampled bitstring length does not match QUBO variable count")
    return bits


def evaluate_sample(model: dict[str, Any], bits: list[int]) -> dict[str, Any]:
    n_sites = len(model["sites"])
    n_variables = len(model["variable_order"])
    if len(bits) != n_variables or any(bit not in (0, 1) for bit in bits):
        raise ValueError("Sample must contain one binary value per QUBO variable")
    selected = [i for i, bit in enumerate(bits[:n_sites]) if bit]
    cost = sum(int(model["sites"][i]["cost_units"]) for i in selected)
    slack = sum(
        int(item["weight"]) * bits[int(item["index"])]
        for item in model["variable_order"][n_sites:]
    )
    budget_slack_residual = cost + slack - int(model["budget_units"])
    cardinality_residual = len(selected) - int(model["selected_site_count"])
    feasible = cardinality_residual == 0 and budget_slack_residual == 0
    return {
        "feasible": feasible,
        "selected_sites": [model["sites"][i]["id"] for i in selected],
        "selected_count": len(selected),
        "selected_cost_units": cost,
        "budget_slack_units": slack,
        "budget_slack_residual": budget_slack_residual,
        "cardinality_residual": cardinality_residual,
        "qubo_energy": evaluate_energy(model, bits),
        "binary_assignment": bits,
    }


def run_qaoa(model: dict[str, Any], backend_name: str | None, reps: int, shots: int, maxiter: int) -> dict[str, Any]:
    try:
        import numpy as np
        from scipy.optimize import minimize
        from qiskit.circuit.library import QAOAAnsatz
        from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
        from qiskit_ibm_runtime import QiskitRuntimeService, EstimatorV2, SamplerV2
    except ImportError as exc:
        raise RuntimeError("Install the optional Qiskit requirements in quantum/requirements.txt") from exc

    token = os.environ.get("IBM_QUANTUM_TOKEN")
    service = (
        QiskitRuntimeService(channel="ibm_quantum_platform", token=token)
        if token
        else QiskitRuntimeService()
    )
    required_qubits = len(model["variable_order"])
    backend = (
        service.backend(backend_name)
        if backend_name
        else service.least_busy(operational=True, simulator=False, min_num_qubits=required_qubits)
    )

    cost_hamiltonian = to_sparse_pauli_op(model)
    abstract_circuit = QAOAAnsatz(cost_operator=cost_hamiltonian, reps=reps)
    pass_manager = generate_preset_pass_manager(optimization_level=3, backend=backend)
    isa_circuit = pass_manager.run(abstract_circuit)
    isa_hamiltonian = cost_hamiltonian.apply_layout(isa_circuit.layout)

    # Job mode avoids requiring a long-lived Runtime session. It can incur
    # queue latency for each objective evaluation on plans without Sessions.
    estimator = EstimatorV2(mode=backend)
    estimator.options.default_shots = shots
    objective_trace: list[float] = []

    def objective(parameters):
        result = estimator.run([(isa_circuit, isa_hamiltonian, parameters)]).result()[0]
        value = float(np.asarray(result.data.evs).item())
        objective_trace.append(value)
        return value

    initial = np.asarray([np.pi / 2] * reps + [np.pi] * reps, dtype=float)
    optimization = minimize(
        objective,
        initial,
        method="COBYLA",
        options={"maxiter": maxiter},
        tol=1e-2,
    )

    measured = isa_circuit.copy()
    measured.measure_all()
    measured = measured.assign_parameters(optimization.x)
    sampler = SamplerV2(mode=backend)
    sampler.options.default_shots = shots
    sampler_job = sampler.run([(measured,)], shots=shots)
    counts = sampler_job.result()[0].data.meas.get_counts()

    samples = []
    for bitstring, count in counts.items():
        bits = assignment_from_counts_bitstring(str(bitstring), required_qubits)
        item = evaluate_sample(model, bits)
        item["count"] = int(count)
        item["probability"] = float(count) / float(sum(counts.values()))
        samples.append(item)
    samples.sort(key=lambda item: (not item["feasible"], item["qubo_energy"], -item["count"]))
    feasible_samples = [item for item in samples if item["feasible"]]
    exact = solve_exact(model)

    return {
        "status": "qaoa_hardware_run_completed",
        "backend": str(backend.name),
        "qubit_count": required_qubits,
        "reps": reps,
        "shots": shots,
        "maxiter": maxiter,
        "optimizer_success": bool(optimization.success),
        "optimizer_message": str(optimization.message),
        "objective_trace": objective_trace,
        "sampler_job_id": sampler_job.job_id(),
        "feasible_sample_count": sum(item["count"] for item in feasible_samples),
        "best_feasible_sample": feasible_samples[0] if feasible_samples else None,
        "top_samples": samples[:10],
        "classical_exact_baseline": exact,
        "comparison_note": "A quantum sample is not accepted unless it satisfies the explicit site-count and budget constraints. Compare sampled quality and runtime with the exact classical baseline; do not infer quantum advantage from one run.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="quantum/examples/pakistan_field_campaign.json")
    parser.add_argument("--output", default="quantum/qaoa_hardware_result.json")
    parser.add_argument("--backend", default=None, help="Optional IBM backend name; otherwise choose least-busy eligible hardware.")
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=1000)
    parser.add_argument("--maxiter", type=int, default=60)
    args = parser.parse_args()
    if args.reps < 1 or args.shots < 1 or args.maxiter < 1:
        parser.error("reps, shots and maxiter must be positive")
    problem = json.loads(Path(args.input).read_text(encoding="utf-8"))
    model = build_model(problem)
    result = run_qaoa(model, args.backend, args.reps, args.shots, args.maxiter)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "backend": result["backend"], "best_feasible_sample": result["best_feasible_sample"]}, indent=2))


if __name__ == "__main__":
    main()
