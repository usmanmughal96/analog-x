import itertools
import json
import math
import unittest
from pathlib import Path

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

    def test_report_disclaims_quantum_speedup(self):
        report = build_report(self.problem)
        self.assertFalse(report["quantum_speedup_claimed"])
        self.assertEqual(report["status"], "classical_baseline_completed_quantum_hardware_not_run")
        self.assertTrue(report["pauli_terms_for_qiskit"])

    def test_infeasible_portfolio_is_not_silently_returned(self):
        impossible = dict(self.problem)
        impossible["selected_site_count"] = 4
        impossible["budget_units"] = 7
        with self.assertRaises(ValueError):
            solve_exact(build_model(impossible))


if __name__ == "__main__":
    unittest.main()
