import json
import math
import unittest
from pathlib import Path

from quantum.classical_milp_baseline import (
    build_benchmark_report,
    generate_synthetic_problem,
    solve_milp,
)
from quantum.field_campaign_qubo import (
    assignment_for_sites,
    build_model,
    evaluate_energy,
    evaluate_portfolio_objective,
    solve_exact,
)


ROOT = Path(__file__).resolve().parents[1]


class ClassicalMilpBaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.problem = json.loads(
            (ROOT / "quantum/examples/pakistan_field_campaign.json").read_text(
                encoding="utf-8"
            )
        )
        cls.model = build_model(cls.problem)

    def test_four_site_milp_matches_exact_enumeration(self):
        exact = solve_exact(self.model)
        milp = solve_milp(self.problem, time_limit_seconds=15.0)
        self.assertEqual(milp["solver_status"], "optimal")
        self.assertTrue(milp["has_feasible_solution"])
        self.assertEqual(milp["selected_site_count_returned"], 2)
        self.assertLessEqual(milp["selected_cost_units"], self.problem["budget_units"])
        self.assertTrue(
            math.isclose(
                milp["feasible_qubo_energy_cross_check"],
                exact["qubo_energy"],
                rel_tol=1e-8,
                abs_tol=1e-6,
            )
        )
        self.assertEqual(milp["mip_relative_gap"], 0.0)

    def test_shared_objective_matches_feasible_qubo_energy(self):
        exact = solve_exact(self.model)
        chosen = [
            index for index, bit in enumerate(exact["binary_assignment"][:4]) if bit
        ]
        objective = evaluate_portfolio_objective(self.problem, chosen)
        bits = assignment_for_sites(self.model, tuple(chosen))
        energy = evaluate_energy(self.model, bits)
        self.assertTrue(math.isclose(objective, energy, rel_tol=1e-8, abs_tol=1e-6))

    def test_twelve_candidate_synthetic_case_matches_exact_enumeration(self):
        problem = generate_synthetic_problem(12, 20261209)
        model = build_model(problem)
        exact = solve_exact(model)
        milp = solve_milp(problem, time_limit_seconds=15.0)
        self.assertEqual(milp["solver_status"], "optimal")
        self.assertTrue(milp["has_feasible_solution"])
        self.assertTrue(
            math.isclose(
                milp["feasible_qubo_energy_cross_check"],
                exact["qubo_energy"],
                rel_tol=1e-8,
                abs_tol=1e-6,
            )
        )

    def test_synthetic_problem_generation_is_deterministic_and_explicit(self):
        left = generate_synthetic_problem(24, 20261209)
        right = generate_synthetic_problem(24, 20261209)
        self.assertEqual(left, right)
        self.assertEqual(
            left["scenario_assumptions"]["status"],
            "synthetic_algorithm_benchmark_only",
        )
        self.assertIn("do not describe physical", left["scenario_assumptions"]["not_real"])

    def test_benchmark_report_cross_checks_small_sizes_and_makes_no_quantum_claim(self):
        report = build_benchmark_report(
            self.problem,
            sizes=(4, 12),
            seed=20261209,
            time_limit_seconds=15.0,
            exact_max_sites=12,
        )
        self.assertTrue(
            report["checks"]["all_small_instance_milp_objectives_match_exact_enumeration"]
        )
        self.assertEqual(report["checks"]["small_instance_exact_check_count"], 2)
        self.assertFalse(report["quantum_comparison"]["qaoa_run_performed"])
        self.assertFalse(report["quantum_comparison"]["ibm_qpu_used"])
        self.assertFalse(report["quantum_comparison"]["quantum_advantage_claimed"])

    def test_committed_benchmark_snapshot_preserves_time_limit_boundary(self):
        report = json.loads(
            (ROOT / "data/quantum/classical_milp_benchmark_2026-12-09.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertTrue(
            report["checks"]["all_small_instance_milp_objectives_match_exact_enumeration"]
        )
        self.assertEqual(report["checks"]["small_instance_exact_check_count"], 3)
        cases = {item["candidate_count"]: item for item in report["cases"]}
        for size in (4, 12, 24):
            self.assertEqual(cases[size]["milp"]["solver_status"], "optimal")
            self.assertTrue(cases[size]["exact_enumeration"]["milp_energy_match"])
        self.assertEqual(cases[40]["milp"]["solver_status"], "limit_reached")
        self.assertTrue(cases[40]["milp"]["has_feasible_solution"])
        self.assertGreater(cases[40]["milp"]["mip_relative_gap"], 0.0)
        self.assertFalse(report["quantum_comparison"]["quantum_advantage_claimed"])
        self.assertFalse(report["quantum_comparison"]["ibm_qpu_used"])

    def test_time_limit_is_validated(self):
        with self.assertRaisesRegex(ValueError, "time_limit_seconds"):
            solve_milp(self.problem, time_limit_seconds=0.0)


if __name__ == "__main__":
    unittest.main()
