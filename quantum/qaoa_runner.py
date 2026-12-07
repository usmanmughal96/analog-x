#!/usr/bin/env python3
"""Optional IBM Quantum QAOA runner for the ANALOG-X field-campaign QUBO.

No quantum service call is made unless this script is explicitly executed with
an IBM Quantum account configured. Use the classical exact baseline first.
"""
from __future__ import annotations

import argparse
import json
import os
import time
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


def build_runtime_service_kwargs(token: str | None, instance: str | None) -> dict[str, str]:
    """Build IBM Quantum Compute Service auth arguments without exposing secrets."""
    kwargs: dict[str, str] = {}
    if token:
        kwargs["channel"] = "ibm_quantum_platform"
        kwargs["token"] = token
    if instance:
        kwargs["instance"] = instance
    return kwargs


def require_hardware_confirmation(confirmed: bool) -> None:
    """Prevent accidental remote QPU submissions from a routine script invocation."""
    if not confirmed:
        raise ValueError(
            "Real IBM Quantum hardware submission is disabled by default. "
            "Pass --submit-hardware-job only after checking your account, instance, "
            "backend access and any applicable usage limits."
        )


def run_qaoa(model: dict[str, Any], backend_name: str | None, reps: int, shots: int, maxiter: int) -> dict[str, Any]:
    try:
        import numpy as np
        from scipy.optimize import minimize
        from qiskit.circuit.library import QAOAAnsatz
        from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
        from qiskit_ibm_runtime import QiskitRuntimeService, Estimator, Sampler
    except ImportError as exc:
        raise RuntimeError("Install the optional Qiskit requirements in quantum/requirements.txt") from exc

    token = os.environ.get("IBM_QUANTUM_TOKEN")
    instance = os.environ.get("IBM_QUANTUM_INSTANCE")
    # IBM Quantum Compute Service was formerly branded Qiskit Runtime.
    # The instance CRN is optional when the account has a configured default,
    # but is recommended for reproducible and unambiguous account selection.
    service = QiskitRuntimeService(**build_runtime_service_kwargs(token, instance))
    required_qubits = len(model["variable_order"])
    backend_selection_started = time.perf_counter()
    backend = (
        service.backend(backend_name)
        if backend_name
        else service.least_busy(operational=True, simulator=False, min_num_qubits=required_qubits)
    )
    backend_selection_seconds = time.perf_counter() - backend_selection_started

    cost_hamiltonian = to_sparse_pauli_op(model)
    abstract_circuit = QAOAAnsatz(cost_operator=cost_hamiltonian, reps=reps)
    transpilation_started = time.perf_counter()
    pass_manager = generate_preset_pass_manager(optimization_level=3, backend=backend)
    isa_circuit = pass_manager.run(abstract_circuit)
    isa_hamiltonian = cost_hamiltonian.apply_layout(isa_circuit.layout)
    transpilation_seconds = time.perf_counter() - transpilation_started

    # Job mode avoids requiring a long-lived Runtime session. It can incur
    # queue latency for each objective evaluation on plans without Sessions.
    estimator = Estimator(mode=backend)
    estimator.options.default_shots = shots
    objective_trace: list[float] = []
    estimator_job_ids: list[str] = []

    def objective(parameters):
        estimator_job = estimator.run([(isa_circuit, isa_hamiltonian, parameters)])
        try:
            estimator_job_ids.append(str(estimator_job.job_id()))
        except Exception:
            pass
        result = estimator_job.result()[0]
        value = float(np.asarray(result.data.evs).item())
        objective_trace.append(value)
        return value

    initial = np.asarray([np.pi / 2] * reps + [np.pi] * reps, dtype=float)
    optimization_started = time.perf_counter()
    optimization = minimize(
        objective,
        initial,
        method="COBYLA",
        options={"maxiter": maxiter},
        tol=1e-2,
    )
    optimization_wall_seconds = time.perf_counter() - optimization_started

    measured = isa_circuit.copy()
    measured.measure_all()
    measured = measured.assign_parameters(optimization.x)
    sampler = Sampler(mode=backend)
    sampler.options.default_shots = shots
    sampler_started = time.perf_counter()
    sampler_job = sampler.run([(measured,)], shots=shots)
    counts = sampler_job.result()[0].data.meas.get_counts()
    sampler_wall_seconds = time.perf_counter() - sampler_started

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
    best = feasible_samples[0] if feasible_samples else None
    total_shots = sum(item["count"] for item in samples)
    feasible_shots = sum(item["count"] for item in feasible_samples)
    energy_gap = (float(best["qubo_energy"]) - float(exact["qubo_energy"])) if best is not None else None
    try:
        properties = backend.properties()
        calibration_value = getattr(properties, "last_update_date", None) if properties else None
        calibration_timestamp = calibration_value.isoformat() if hasattr(calibration_value, "isoformat") else (str(calibration_value) if calibration_value else None)
    except Exception:
        calibration_timestamp = None
    operation_counts = isa_circuit.count_ops()
    two_qubit_gate_count = sum(1 for instruction in isa_circuit.data if getattr(instruction.operation, "num_qubits", 0) == 2)
    backend_num_qubits = getattr(backend, "num_qubits", None)

    return {
        "schema_version": "1.1.0",
        "status": "qaoa_hardware_run_completed",
        "hardware": {
            "provider": "IBM Quantum Compute Service",
            "service_client": "qiskit-ibm-runtime",
            "backend": str(backend.name),
            "backend_num_qubits": int(backend_num_qubits) if backend_num_qubits is not None else None,
            "required_qubits": required_qubits,
            "instance_crn_supplied": bool(instance),
            "token_supplied_via_environment": bool(token),
            "sampler_job_id": str(sampler_job.job_id()),
            "estimator_job_ids": estimator_job_ids,
            "calibration_last_update_utc": calibration_timestamp,
            "qiskit_hardware_used": True,
            "hardware_job_submitted": True,
        },
        "circuit": {
            "qaoa_reps": reps,
            "depth_after_transpilation": int(isa_circuit.depth()),
            "size_after_transpilation": int(isa_circuit.size()),
            "two_qubit_gate_count_after_transpilation": int(two_qubit_gate_count),
            "operation_counts_after_transpilation": {str(name): int(count) for name, count in operation_counts.items()},
        },
        "runtime": {
            "backend_selection_seconds": backend_selection_seconds,
            "transpilation_seconds": transpilation_seconds,
            "optimizer_wall_seconds_including_remote_estimator_wait": optimization_wall_seconds,
            "sampler_wall_seconds_including_remote_wait": sampler_wall_seconds,
            "optimizer_evaluations": len(objective_trace),
        },
        "sampling": {
            "requested_shots": shots,
            "received_shots": int(total_shots),
            "feasible_shots": int(feasible_shots),
            "feasible_shot_fraction": float(feasible_shots) / float(total_shots) if total_shots else 0.0,
            "best_feasible_sample": best,
            "top_samples": samples[:10],
        },
        "optimizer": {
            "maxiter": maxiter,
            "success": bool(optimization.success),
            "message": str(optimization.message),
            "objective_trace": objective_trace,
        },
        "classical_exact_baseline": exact,
        "comparison": {
            "best_feasible_energy_gap_from_exact": energy_gap,
            "exact_baseline_for_supplied_finite_input_only": True,
            "quantum_advantage_claimed": False,
            "interpretation": "This is a real QPU job record. It is not evidence of quantum advantage unless repeated, fair benchmarks against strong classical baselines establish it.",
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="quantum/examples/pakistan_field_campaign.json")
    parser.add_argument("--output", default="quantum/qaoa_hardware_result.json")
    parser.add_argument("--backend", default=None, help="Optional IBM backend name; otherwise choose least-busy eligible hardware.")
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=1000)
    parser.add_argument("--maxiter", type=int, default=60)
    parser.add_argument("--submit-hardware-job", action="store_true", help="Explicitly authorize submission to an IBM Quantum hardware backend.")
    args = parser.parse_args()
    if args.reps < 1 or args.shots < 1 or args.maxiter < 1:
        parser.error("reps, shots and maxiter must be positive")
    try:
        require_hardware_confirmation(args.submit_hardware_job)
    except ValueError as exc:
        parser.error(str(exc))
    problem = json.loads(Path(args.input).read_text(encoding="utf-8"))
    model = build_model(problem)
    result = run_qaoa(model, args.backend, args.reps, args.shots, args.maxiter)
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "backend": result["hardware"]["backend"], "job_id": result["hardware"]["sampler_job_id"], "feasible_shot_fraction": result["sampling"]["feasible_shot_fraction"], "best_feasible_sample": result["sampling"]["best_feasible_sample"], "quantum_advantage_claimed": result["comparison"]["quantum_advantage_claimed"]}, indent=2))


if __name__ == "__main__":
    main()
