import itertools
import json
import math
import unittest
from pathlib import Path

from quantum.qaoa_runner import evaluate_sample
from quantum.field_campaign_qubo import (
    build_model,
    build_report,
    evaluate_energy,
    evaluate_pauli_basis,
    solve_exact,
    to_pauli_terms,
)

ROOT = Path(__file__).resolve().parents[1]


class FieldCampaignQuboTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.problem = json.loads((ROOT / "quantum/examples/pakistan_field_campaign.json").read_text())
        cls.model = build_model(cls.problem)

    def test_exact_baseline_respects_site_count_and_budget(self):
        result = solve_exact(self.model)
        self.assertEqual(result["status"], "optimal_for_this_finite_input")
        self.assertEqual(result["selected_site_count"], self.problem["selected_site_count"])
        self.assertLessEqual(result["selected_cost_units"], self.problem["budget_units"])
        self.assertTrue(result["budget_feasible"])
        self.assertEqual(result["feasible_combinations"], 5)

    def test_qubo_energy_matches_its_pauli_z_basis_for_all_bitstrings(self):
        paulis = to_pauli_terms(self.model)
        n = len(self.model["variable_order"])
        for bits in itertools.product((0, 1), repeat=n):
            classical = evaluate_energy(self.model, list(bits))
            quantum_basis = evaluate_pauli_basis(paulis, list(bits))
            self.assertTrue(math.isclose(classical, quantum_basis, rel_tol=1e-9, abs_tol=1e-8))

    def test_qaoa_sample_requires_valid_budget_slack_encoding(self):
        exact = solve_exact(self.model)
        valid = evaluate_sample(self.model, exact["binary_assignment"])
        self.assertTrue(valid["feasible"])
        self.assertEqual(valid["budget_slack_residual"], 0)
        corrupted = list(exact["binary_assignment"])
        slack_index = len(self.model["sites"])
        corrupted[slack_index] = 1 - corrupted[slack_index]
        invalid = evaluate_sample(self.model, corrupted)
        self.assertFalse(invalid["feasible"])
        self.assertNotEqual(invalid["budget_slack_residual"], 0)

    def test_qaoa_sample_rejects_wrong_variable_count(self):
        with self.assertRaises(ValueError):
            evaluate_sample(self.model, [0])

    def test_report_disclaims_quantum_speedup(self):
        report = build_report(self.problem)
        self.assertFalse(report["quantum_speedup_claimed"])
        self.assertEqual(report["status"], "classical_baseline_completed_quantum_hardware_not_run")
        self.assertTrue(report["pauli_terms_for_qiskit"])

    def test_local_statevector_runner_is_separate_from_ibm_hardware(self):
        runner = (ROOT / "quantum/local_qaoa_runner.py").read_text()
        self.assertIn("StatevectorEstimator", runner)
        self.assertIn("StatevectorSampler", runner)
        self.assertIn('"qiskit_hardware_used": False', runner)
        self.assertIn('"hardware_job_submitted": False', runner)
        self.assertIn('"quantum_advantage_claimed": False', runner)
        self.assertNotIn("QiskitRuntimeService", runner)

    def test_local_penalty_sensitivity_holds_problem_constant_and_disclaims_advantage(self):
        runner = (ROOT / "quantum/local_qaoa_penalty_sensitivity.py").read_text()
        self.assertIn("DEFAULT_PENALTIES = (25.0, 100.0, 1000.0)", runner)
        self.assertIn("copy.deepcopy(problem)", runner)
        self.assertIn('"quantum_advantage_claimed": False', runner)
        self.assertIn('"qiskit_hardware_used": False', runner)
        self.assertIn('"hardware_job_submitted": False', runner)
        self.assertIn("The exact feasible site portfolio changed under penalty-only adjustments", runner)

    def test_local_qaoa_seed_sensitivity_reports_finite_input_limits(self):
        from quantum.local_qaoa_seed_sensitivity import summarize_seed_results

        summary = summarize_seed_results([
            {"seed": 1, "optimizer_success": True, "feasible_shots": 6,
             "feasible_shot_fraction": 0.5, "energy_gap_from_exact": 0.0,
             "best_feasible_selected_sites": ["A", "B"]},
            {"seed": 2, "optimizer_success": False, "feasible_shots": 2,
             "feasible_shot_fraction": 0.2, "energy_gap_from_exact": 1.0,
             "best_feasible_selected_sites": ["B", "C"]},
        ])
        self.assertEqual(summary["run_count"], 2)
        self.assertEqual(summary["runs_with_any_feasible_shot"], 2)
        self.assertEqual(summary["exact_feasible_energy_recovered_runs"], 1)
        self.assertEqual(summary["feasible_shot_fraction"]["mean"], 0.35)
        self.assertEqual(summary["best_feasible_portfolio_frequency"]["A|B"], 1)

    def test_local_qaoa_seed_sensitivity_uses_seeded_initialization_and_disclaims_advantage(self):
        runner = (ROOT / "quantum/local_qaoa_seed_sensitivity.py").read_text()
        base_runner = (ROOT / "quantum/local_qaoa_runner.py").read_text()
        self.assertIn("DEFAULT_SEEDS = (7, 19, 42, 101)", runner)
        self.assertIn('initialization="seeded_random"', runner)
        self.assertIn('"quantum_advantage_claimed": False', runner)
        self.assertIn('"initial_parameters": [float(value) for value in initial]', base_runner)
        self.assertIn('initialization=args.initialization', base_runner)
        self.assertIn("sorted(ansatz.parameters, key=lambda parameter: parameter.name)", base_runner)
        self.assertIn("parameter_order", runner)

    def test_hardware_runner_requires_explicit_submission_confirmation(self):
        from quantum.qaoa_runner import require_hardware_confirmation

        with self.assertRaisesRegex(ValueError, "--submit-hardware-job"):
            require_hardware_confirmation(False)
        require_hardware_confirmation(True)

    def test_ibm_service_configuration_supports_token_and_instance(self):
        from quantum.qaoa_runner import build_runtime_service_kwargs

        config = build_runtime_service_kwargs("example-token", "example-instance-crn")
        self.assertEqual(config["channel"], "ibm_quantum_platform")
        self.assertEqual(config["token"], "example-token")
        self.assertEqual(config["instance"], "example-instance-crn")
        self.assertEqual(build_runtime_service_kwargs(None, None), {})

    def test_infeasible_portfolio_is_not_silently_returned(self):
        impossible = dict(self.problem)
        impossible["selected_site_count"] = 4
        impossible["budget_units"] = 7
        with self.assertRaises(ValueError):
            solve_exact(build_model(impossible))


if __name__ == "__main__":
    unittest.main()
