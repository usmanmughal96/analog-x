import unittest

from quantum.qaoa_convergence_study import build_convergence_report


class QaoaConvergenceStudyTests(unittest.TestCase):
    def test_budget_sweep_holds_problem_and_seed_angles_constant(self):
        report = build_convergence_report(
            problem_seed=20261210,
            qaoa_seeds=(7, 42),
            maxiter_budgets=(1, 3),
            reps=1,
            shots=32,
            milp_time_limit_seconds=10.0,
        )

        self.assertTrue(report["experiment_design"]["same_problem_across_all_runs"])
        self.assertTrue(report["experiment_design"]["same_seed_initial_angles_across_budgets"])
        self.assertEqual(report["problem_summary"]["candidate_count"], 4)
        self.assertEqual(report["problem_summary"]["selected_site_count"], 2)
        self.assertEqual(report["experiment_design"]["qaoa_seeds"], [7, 42])
        self.assertEqual(report["experiment_design"]["maxiter_budgets"], [1, 3])
        self.assertTrue(report["classical_reference"]["milp_proved_optimal"])
        self.assertTrue(report["classical_reference"]["milp_matches_exact"])
        self.assertEqual(len(report["runs"]), 2)

        for budget_row, budget in zip(report["runs"], (1, 3)):
            self.assertEqual(budget_row["maxiter_budget"], budget)
            self.assertEqual([row["seed"] for row in budget_row["seed_results"]], [7, 42])
            for row in budget_row["seed_results"]:
                self.assertEqual(row["maxiter_budget"], budget)
                self.assertEqual(row["shots"], 32)
                self.assertEqual(row["qubit_count"], 8)
                self.assertEqual(row["initialization"], "seeded_random")
                self.assertGreaterEqual(row["objective_evaluations"], 1)
                self.assertGreaterEqual(row["feasible_shot_fraction"], 0.0)
                self.assertLessEqual(row["feasible_shot_fraction"], 1.0)
                if row["best_feasible_sample"] is not None:
                    best = row["best_feasible_sample"]
                    self.assertEqual(best["selected_count"], 2)
                    self.assertLessEqual(best["selected_cost_units"], 15)
                    self.assertEqual(best["budget_slack_residual"], 0)
                if row["best_feasible_energy_gap_from_exact"] is not None:
                    self.assertGreaterEqual(row["best_feasible_energy_gap_from_exact"], -1e-7)

        self.assertEqual([row["maxiter_budget"] for row in report["budget_summary"]], [1, 3])
        self.assertFalse(any(
            row["qiskit_hardware_used"] or row["hardware_job_submitted"]
            for group in report["runs"]
            for row in group["seed_results"]
        ))

    def test_rejects_unsorted_or_duplicate_budgets(self):
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            build_convergence_report(
                qaoa_seeds=(7, 42),
                maxiter_budgets=(4, 2),
                shots=16,
            )
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            build_convergence_report(
                qaoa_seeds=(7, 42),
                maxiter_budgets=(4, 4),
                shots=16,
            )

    def test_requires_two_distinct_seeds(self):
        with self.assertRaisesRegex(ValueError, "At least two distinct"):
            build_convergence_report(
                qaoa_seeds=(7,),
                maxiter_budgets=(1, 2),
                shots=16,
            )


if __name__ == "__main__":
    unittest.main()
