import inspect
import unittest
from unittest.mock import patch
from unittest.mock import patch

from quantum.qaoa_scaling_study import build_scaling_report


class QaoaScalingStudyTests(unittest.TestCase):
    def test_default_scaling_budget_is_uniform_bounded_pilot(self):
        signature = inspect.signature(build_scaling_report)
        self.assertEqual(signature.parameters["shots"].default, 64)
        self.assertEqual(signature.parameters["maxiter"].default, 2)

    def test_small_scaling_case_is_matched_and_hardware_free(self):
        from qiskit.circuit.library import QAOAAnsatz as RealQAOAAnsatz

        with patch(
            "qiskit.circuit.library.QAOAAnsatz",
            wraps=RealQAOAAnsatz,
        ) as ansatz_factory:
            from qiskit.circuit.library import QAOAAnsatz as RealQAOAAnsatz

        with patch(
            "qiskit.circuit.library.QAOAAnsatz",
            wraps=RealQAOAAnsatz,
        ) as ansatz_factory:
            report = build_scaling_report(
                    candidate_counts=(4,),
                    problem_seed=20261210,
                    qaoa_seeds=(7, 42),
                    reps=1,
                    shots=8,
                    maxiter=1,
                    milp_time_limit_seconds=10.0,
                )
        
        
            self.assertEqual(len(ansatz_factory.call_args_list), 2)
            for call in ansatz_factory.call_args_list:
                self.assertIs(call.kwargs.get("flatten"), True)
    
    
        self.assertEqual(len(ansatz_factory.call_args_list), 2)
        for call in ansatz_factory.call_args_list:
            self.assertIs(call.kwargs.get("flatten"), True)

        self.assertEqual(report["status"], "controlled_synthetic_scaling_sweep_completed")
        self.assertEqual(report["experiment_design"]["candidate_counts"], [4])
        self.assertEqual(report["experiment_design"]["selected_site_count"], 2)
        self.assertEqual(len(report["cases"]), 1)
        case = report["cases"][0]
        self.assertEqual(case["candidate_count"], 4)
        self.assertEqual(case["exact"]["combinations_checked"], 6)
        self.assertTrue(case["milp"]["proved_optimal"])
        self.assertTrue(case["milp"]["matches_exact"])
        self.assertFalse(case["local_qaoa"]["qiskit_hardware_used"])
        self.assertFalse(case["local_qaoa"]["hardware_job_submitted"])
        self.assertFalse(case["local_qaoa"]["quantum_advantage_claimed"])
        self.assertEqual(len(case["local_qaoa"]["seed_results"]), 2)
        for seed in case["local_qaoa"]["seed_results"]:
            self.assertEqual(seed["shots"], 8)
            self.assertFalse(seed["qiskit_hardware_used"])
            self.assertFalse(seed["hardware_job_submitted"])
            if seed["best_feasible_sample"] is not None:
                self.assertEqual(seed["best_feasible_sample"]["selected_count"], 2)
                self.assertEqual(seed["best_feasible_sample"]["budget_slack_residual"], 0)

    def test_rejects_duplicate_candidate_sizes(self):
        with self.assertRaisesRegex(ValueError, "unique sizes"):
            build_scaling_report(candidate_counts=(4, 4))

    def test_rejects_candidate_sizes_outside_controlled_scope(self):
        with self.assertRaisesRegex(ValueError, "between four and eight"):
            build_scaling_report(candidate_counts=(10,))

    def test_rejects_single_seed(self):
        with self.assertRaisesRegex(ValueError, "At least two distinct"):
            build_scaling_report(candidate_counts=(4,), qaoa_seeds=(7,))


if __name__ == "__main__":
    unittest.main()
