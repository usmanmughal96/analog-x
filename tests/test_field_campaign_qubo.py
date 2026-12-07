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

    def test_qaoa_runner_uses_current_client_side_ibm_primitives(self):
        runner = (ROOT / "quantum/qaoa_runner.py").read_text()
        requirements = (ROOT / "quantum/requirements.txt").read_text()
        self.assertIn("from qiskit_ibm_runtime import QiskitRuntimeService, Estimator, Sampler", runner)
        self.assertNotIn("EstimatorV2", runner)
        self.assertNotIn("SamplerV2", runner)
        self.assertIn("qiskit>=2.6.2,<2.7.0", requirements)
        self.assertIn("qiskit-ibm-runtime>=0.52.0,<0.53", requirements)
    def test_qaoa_runner_uses_current_client_side_ibm_primitives(self):
        runner = (ROOT / "quantum/qaoa_runner.py").read_text()
        requirements = (ROOT / "quantum/requirements.txt").read_text()
        self.assertIn("from qiskit_ibm_runtime import QiskitRuntimeService, Estimator, Sampler", runner)
        self.assertNotIn("EstimatorV2", runner)
        self.assertNotIn("SamplerV2", runner)
        self.assertIn("qiskit>=2.6.2,<2.7.0", requirements)
        self.assertIn("qiskit-ibm-runtime>=0.52.0,<0.53", requirements)
    def test_infeasible_portfolio_is_not_silently_returned(self):
        impossible = dict(self.problem)
        impossible["selected_site_count"] = 4
        impossible["budget_units"] = 7
        with self.assertRaises(ValueError):
            solve_exact(build_model(impossible))


if __name__ == "__main__":
    unittest.main()
