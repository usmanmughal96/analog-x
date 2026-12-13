from __future__ import annotations

import unittest

from quantum.qaoa_runtime_profile import build_runtime_profile


class QaoaRuntimeProfileTests(unittest.TestCase):
    def test_profile_is_explicitly_non_optimizing_and_hardware_free(self) -> None:
        report = build_runtime_profile(
            candidate_count=4,
            problem_seed=20261210,
            selected_site_count=2,
            reps=1,
            shots=8,
            seed=7,
        )
        self.assertEqual(report["status"], "runtime_profile_completed_no_optimizer")
        self.assertEqual(report["report_type"], "qaoa_runtime_profile_only")
        self.assertEqual(report["experiment_design"]["optimizer_run"], False)
        self.assertEqual(report["experiment_design"]["optimizer_iterations"], 0)
        self.assertEqual(report["profile"]["circuit_flattened"], True)
        self.assertEqual(report["profile"]["qubit_count"], 8)
        for phase in (
            "synthetic_problem_generation",
            "qubo_model_build",
            "sparse_pauli_operator_build",
            "flattened_qaoa_ansatz_build",
            "parameter_binding",
            "single_statevector_expectation",
            "measurement_circuit_build",
            "statevector_sampling",
        ):
            self.assertGreaterEqual(report["profile"]["timings_ms"][phase], 0.0)
        self.assertFalse(report["hardware"]["qiskit_hardware_used"])
        self.assertFalse(report["hardware"]["hardware_job_submitted"])
        self.assertFalse(report["hardware"]["quantum_advantage_claimed"])


if __name__ == "__main__":
    unittest.main()
