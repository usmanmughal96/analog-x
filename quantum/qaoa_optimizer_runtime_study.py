#!/usr/bin/env python3
"""Instrument a bounded local QAOA run to find optimizer/runtime bottlenecks.

Inputs are deterministic synthetic portfolios. No IBM Quantum hardware is used.
The checkpoint JSON is rewritten after each event so CI can preserve partial
progress even when a candidate-size job reaches its time limit.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import io
import json
import os
import platform
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any, Callable

try:
    from .classical_milp_baseline import generate_synthetic_problem, solve_milp
    from .field_campaign_qubo import build_model, solve_exact
    from .local_qaoa_runner import run_local_qaoa
except ImportError:
    from classical_milp_baseline import generate_synthetic_problem, solve_milp
    from field_campaign_qubo import build_model, solve_exact
    from local_qaoa_runner import run_local_qaoa


def runtime_environment() -> dict[str, Any]:
    """Capture enough environment metadata to audit numeric reproducibility."""
    distributions = (
        "qiskit",
        "qiskit-ibm-runtime",
        "numpy",
        "scipy",
        "rustworkx",
        "dill",
        "stevedore",
    )
    versions: dict[str, str | None] = {}
    for name in distributions:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None

    cpu_model = None
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.lower().startswith(("model name", "hardware")):
                cpu_model = line.split(":", 1)[-1].strip()
                if cpu_model:
                    break
    except OSError:
        pass

    thread_variables = (
        "OPENBLAS_NUM_THREADS",
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "BLIS_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "PYTHONHASHSEED",
    )
    return {
        "python_version": sys.version,
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_model": cpu_model,
        "logical_cpu_count": os.cpu_count(),
        "dependency_versions": versions,
        "runner": {
            key: os.environ.get(key)
            for key in (
                "ImageOS",
                "ImageVersion",
                "RUNNER_OS",
                "RUNNER_ARCH",
                "RUNNER_NAME",
                "RUNNER_ENVIRONMENT",
            )
        },
        "numeric_thread_environment": {
            key: os.environ.get(key) for key in thread_variables
        },
    }


def write_checkpoint(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def run_runtime_study(
    *,
    candidate_count: int = 8,
    problem_seed: int = 20261210,
    seed: int = 7,
    reps: int = 1,
    shots: int = 16,
    maxiter: int = 2,
    milp_time_limit_seconds: float = 10.0,
    initialization: str = "seeded_random",
    output: Path = Path("/tmp/analogx_qaoa_optimizer_runtime.json"),
) -> dict[str, Any]:
    if candidate_count < 4 or candidate_count > 8:
        raise ValueError("candidate_count must be between four and eight")
    if seed < 0 or reps < 1 or shots < 1 or maxiter < 1:
        raise ValueError("seed must be non-negative; reps, shots and maxiter must be positive")
    if milp_time_limit_seconds <= 0:
        raise ValueError("MILP time limit must be positive")
    if initialization not in {"fixed", "seeded_random"}:
        raise ValueError("initialization must be fixed or seeded_random")

    report: dict[str, Any] = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Quantum Mission Design Lab",
        "report_type": "instrumented_local_qaoa_optimizer_runtime",
        "status": "in_progress",
        "experiment_design": {
            "candidate_count": candidate_count,
            "problem_seed": problem_seed,
            "selected_site_count": 2,
            "qaoa_seed": seed,
            "initialization": initialization,
            "reps": reps,
            "shots": shots,
            "cobyla_maxiter": maxiter,
            "milp_time_limit_seconds": milp_time_limit_seconds,
            "synthetic_input_only": True,
        },
        "runtime_environment": runtime_environment(),
        "phases": {},
        "events": [],
        "hardware": {
            "qiskit_hardware_used": False,
            "hardware_job_submitted": False,
            "device_noise_modelled": False,
            "quantum_advantage_claimed": False,
        },
        "interpretation_limits": [
            "All candidate records, priorities and cost units are synthetic.",
            "The profile uses one seed and a small optimizer budget; it is diagnostic, not an optimizer-quality study.",
            "Timing values are runner-dependent and are not a scaling law.",
            "No IBM QPU, hardware noise, quantum speedup, field recommendation or planetary analog validity is established.",
        ],
    }
    write_checkpoint(output, report)

    def emit(event: str | dict[str, Any], **details: Any) -> None:
        if isinstance(event, dict):
            row = {**event, **details}
        else:
            row = {"event": event, **details}
        report["events"].append(row)
        print(json.dumps(row, sort_keys=True), flush=True)
        write_checkpoint(output, report)

    def timed_phase(name: str, operation: Callable[[], Any]) -> Any:
        emit("phase_started", phase=name)
        started = time.perf_counter()
        value = operation()
        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 3)
        report["phases"][name] = {"elapsed_ms": elapsed_ms, "status": "completed"}
        emit("phase_completed", phase=name, elapsed_ms=elapsed_ms)
        return value

    try:
        problem = timed_phase(
            "synthetic_problem_generation",
            lambda: generate_synthetic_problem(
                candidate_count,
                problem_seed,
                selected_site_count=2,
            ),
        )
        model = timed_phase("qubo_model_build", lambda: build_model(problem))
        exact = timed_phase("exact_enumeration", lambda: solve_exact(model))
        milp = timed_phase(
            "hard_constrained_milp",
            lambda: solve_milp(
                problem,
                time_limit_seconds=milp_time_limit_seconds,
                mip_rel_gap=0.0,
            ),
        )
        report["classical_reference"] = {
            "exact_combinations_checked": exact["combinations_checked"],
            "exact_feasible_combinations": exact["feasible_combinations"],
            "exact_objective": exact["qubo_energy"],
            "milp_status": milp["solver_status"],
            "milp_proved_optimal": milp["solver_status"] == "optimal",
            "milp_matches_exact": (
                milp["feasible_qubo_energy_cross_check"] is not None
                and abs(float(milp["feasible_qubo_energy_cross_check"]) - float(exact["qubo_energy"])) <= 1e-6
            ),
            "milp_relative_gap": milp["mip_relative_gap"],
            "milp_solve_time_seconds": milp["solve_time_seconds"],
            "milp_binary_variables": milp["binary_variables"],
            "milp_constraint_rows": milp["constraint_rows"],
        }
        write_checkpoint(output, report)

        qaoa_started = time.perf_counter()
        qaoa = run_local_qaoa(
            model,
            reps=reps,
            shots=shots,
            maxiter=maxiter,
            seed=seed,
            initialization=initialization,
            progress_callback=emit,
        )
        report["phases"]["local_qaoa_total"] = {
            "elapsed_ms": round((time.perf_counter() - qaoa_started) * 1000.0, 3),
            "status": "completed",
        }
        report["qaoa"] = {
            "status": qaoa["status"],
            "qubit_count": qaoa["simulation"]["qubit_count"],
            "objective_evaluations": qaoa["optimization"]["objective_evaluations"],
            "optimizer_success": qaoa["optimization"]["success"],
            "optimizer_iterations": qaoa["optimization"]["iterations"],
            "feasible_shots": qaoa["sampling"]["feasible_shots"],
            "total_shots": qaoa["sampling"]["total_shots"],
            "feasible_shot_fraction": qaoa["sampling"]["feasible_shot_fraction"],
            "best_feasible_energy_gap_from_exact": qaoa["comparison"]["best_feasible_sample_energy_gap_from_exact"],
            "initial_parameters": qaoa["simulation"]["initial_parameters"],
            "sample_distribution": [
                {
                    "binary_assignment": row["binary_assignment"],
                    "count": row["count"],
                    "feasible": row["feasible"],
                    "qubo_energy": row["qubo_energy"],
                }
                for row in qaoa["sampling"]["all_samples"]
            ],
            "qiskit_hardware_used": qaoa["simulation"]["qiskit_hardware_used"],
            "hardware_job_submitted": qaoa["simulation"]["hardware_job_submitted"],
            "quantum_advantage_claimed": qaoa["comparison"]["quantum_advantage_claimed"],
        }
        report["status"] = "completed"
        write_checkpoint(output, report)
        emit("study_completed", status=report["status"], qaoa=report["qaoa"])
        return report
    except BaseException as exc:
        report["status"] = "failed_or_interrupted"
        report["error"] = {"type": type(exc).__name__, "message": str(exc)}
        write_checkpoint(output, report)
        emit("study_failed_or_interrupted", error=report["error"])
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-count", type=int, default=8)
    parser.add_argument("--problem-seed", type=int, default=20261210)
    seed_group = parser.add_mutually_exclusive_group()
    seed_group.add_argument("--seed", type=int, default=None)
    seed_group.add_argument("--seeds", type=int, nargs="+", default=None)
    parser.add_argument("--reps", type=int, default=1)
    parser.add_argument("--shots", type=int, default=16)
    parser.add_argument("--maxiter", type=int, default=2)
    parser.add_argument("--milp-time-limit-seconds", type=float, default=10.0)
    parser.add_argument("--initialization", choices=("fixed", "seeded_random"), default="seeded_random")
    parser.add_argument("--output", type=Path, default=Path("/tmp/analogx_qaoa_optimizer_runtime.json"))
    args = parser.parse_args()

    seeds = args.seeds if args.seeds is not None else ([args.seed] if args.seed is not None else [7])
    if not seeds or len(seeds) != len(set(seeds)) or any(seed < 0 for seed in seeds):
        parser.error("provide one or more distinct non-negative seeds")

    summaries = []
    for seed in seeds:
        seed_output = args.output.with_name(
            f"{args.output.stem}_{seed}{args.output.suffix}"
        )
        print(json.dumps({
            "event": "seed_run_started",
            "candidate_count": args.candidate_count,
            "seed": seed,
            "output": str(seed_output),
        }), flush=True)
        report = run_runtime_study(
            candidate_count=args.candidate_count,
            problem_seed=args.problem_seed,
            seed=seed,
            reps=args.reps,
            shots=args.shots,
            maxiter=args.maxiter,
            milp_time_limit_seconds=args.milp_time_limit_seconds,
            initialization=args.initialization,
            output=seed_output,
        )
        summaries.append({
            "seed": seed,
            "initialization": report["experiment_design"]["initialization"],
            "status": report["status"],
            "phases": report["phases"],
            "objective_evaluations": report.get("qaoa", {}).get("objective_evaluations"),
            "optimizer_success": report.get("qaoa", {}).get("optimizer_success"),
            "feasible_shot_fraction": report.get("qaoa", {}).get("feasible_shot_fraction"),
            "best_feasible_energy_gap_from_exact": report.get("qaoa", {}).get("best_feasible_energy_gap_from_exact"),
        })
        print(json.dumps({
            "event": "seed_run_completed",
            "candidate_count": args.candidate_count,
            **summaries[-1],
            "hardware_job_submitted": False,
        }, indent=2), flush=True)

    print(json.dumps({
        "status": "all_seed_runs_completed",
        "candidate_count": args.candidate_count,
        "runs": summaries,
        "hardware_job_submitted": False,
        "quantum_advantage_claimed": False,
    }, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
