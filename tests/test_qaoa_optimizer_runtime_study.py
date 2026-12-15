from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from quantum.qaoa_optimizer_runtime_study import run_runtime_study


class QaoaOptimizerRuntimeStudyTests(unittest.TestCase):
    def test_fixed_initialization_is_explicit_in_runtime_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            report = run_runtime_study(
                candidate_count=4,
                problem_seed=20261210,
                seed=42,
                reps=1,
                shots=8,
                maxiter=1,
                milp_time_limit_seconds=10.0,
                initialization="fixed",
                output=Path(temp_dir) / "fixed-profile.json",
            )
            self.assertEqual(report["status"], "completed")
            self.assertEqual(report["experiment_design"]["initialization"], "fixed")
            self.assertFalse(report["hardware"]["qiskit_hardware_used"])
            self.assertFalse(report["hardware"]["hardware_job_submitted"])

    def test_bounded_profile_records_each_optimizer_phase_and_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "profile.json"
            report = run_runtime_study(
                candidate_count=4,
                problem_seed=20261210,
                seed=7,
                reps=1,
                shots=8,
                maxiter=1,
                milp_time_limit_seconds=10.0,
                initialization="seeded_random",
                output=output,
            )
            self.assertTrue(output.is_file())
            self.assertEqual(report["status"], "completed")
            self.assertEqual(report["experiment_design"]["initialization"], "seeded_random")
            self.assertTrue(report["classical_reference"]["milp_proved_optimal"])
            self.assertTrue(report["classical_reference"]["milp_matches_exact"])
            self.assertFalse(report["hardware"]["qiskit_hardware_used"])
            self.assertFalse(report["hardware"]["hardware_job_submitted"])
            self.assertFalse(report["hardware"]["quantum_advantage_claimed"])

            event_names = [event["event"] for event in report["events"]]
            for expected in (
                "phase_started",
                "phase_completed",
                "circuit_prepared",
                "statevector_determinism_preflight",
                "optimizer_started",
                "objective_started",
                "objective_parameters_bound",
                "objective_completed",
                "optimizer_completed",
                "sampling_started",
                "sampling_completed",
                "exact_baseline_started",
                "exact_baseline_completed",
                "study_completed",
            ):
                self.assertIn(expected, event_names)

            started = [x for x in report["events"] if x["event"] == "objective_started"]
            completed = [x for x in report["events"] if x["event"] == "objective_completed"]
            self.assertEqual(len(started), len(completed))
            self.assertGreaterEqual(len(completed), 1)
            self.assertTrue(all(x["expectation_ms"] >= 0 for x in completed))
            self.assertTrue(all(x["binding_ms"] >= 0 for x in completed))
            preflight = next(
                x for x in report["events"]
                if x["event"] == "statevector_determinism_preflight"
            )
            self.assertEqual(preflight["non_unitary_operations"], [])
            self.assertTrue(preflight["expected_to_be_exact"])
            self.assertLessEqual(preflight["max_absolute_delta"], 1e-10)
            self.assertIn("runtime_environment", report)
            self.assertEqual(
                report["runtime_environment"]["dependency_versions"]["qiskit"],
                "2.6.2",
            )


if __name__ == "__main__":
    unittest.main()
