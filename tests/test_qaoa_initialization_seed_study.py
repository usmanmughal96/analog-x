import unittest

from quantum.qaoa_initialization_seed_study import build_initialization_report


class QaoaInitializationSeedStudyTests(unittest.TestCase):
    def test_fixed_and_random_initialization_are_paired_on_same_problem(self):
        report = build_initialization_report(
            problem_seed=20261210,
            seeds=(7, 19, 42, 101),
            reps=1,
            shots=16,
            maxiter=1,
            milp_time_limit_seconds=10.0,
        )

        self.assertTrue(report["experiment_design"]["same_problem_across_all_runs"])
        self.assertTrue(report["experiment_design"]["paired_seeds_across_initialization_modes"])
        self.assertEqual(report["problem_summary"]["candidate_count"], 4)
        self.assertEqual(report["problem_summary"]["selected_site_count"], 2)
        self.assertTrue(report["classical_reference"]["milp_proved_optimal"])
        self.assertTrue(report["classical_reference"]["milp_matches_exact"])
        self.assertEqual(report["experiment_design"]["initialization_modes"], ["fixed", "seeded_random"])

        groups = {row["initialization"]: row["seed_results"] for row in report["runs"]}
        self.assertEqual(set(groups), {"fixed", "seeded_random"})
        self.assertEqual(
            [row["seed"] for row in groups["fixed"]],
            [7, 19, 42, 101],
        )
        self.assertEqual(
            [row["seed"] for row in groups["seeded_random"]],
            [7, 19, 42, 101],
        )

        fixed_initials = {tuple(row["initial_parameters"]) for row in groups["fixed"]}
        random_initials = {tuple(row["initial_parameters"]) for row in groups["seeded_random"]}
        self.assertEqual(len(fixed_initials), 1)
        self.assertEqual(len(random_initials), 4)

        for mode, rows in groups.items():
            for row in rows:
                self.assertEqual(row["shots"], 16)
                self.assertEqual(row["maxiter_budget"], 1)
                self.assertEqual(row["initialization"], mode)
                self.assertEqual(row["qubit_count"], 8)
                self.assertFalse(row["qiskit_hardware_used"])
                self.assertFalse(row["hardware_job_submitted"])
                if row["best_feasible_sample"] is not None:
                    best = row["best_feasible_sample"]
                    self.assertEqual(best["selected_count"], 2)
                    self.assertLessEqual(best["selected_cost_units"], 15)
                    self.assertEqual(best["cardinality_residual"], 0)
                    self.assertEqual(best["budget_slack_residual"], 0)
                if row["best_feasible_energy_gap_from_exact"] is not None:
                    self.assertGreaterEqual(row["best_feasible_energy_gap_from_exact"], -1e-7)

        self.assertEqual(len(report["paired_seed_comparison"]), 4)
        self.assertTrue(any("4 paired seeds" in item for item in report["interpretation_limits"]))

    def test_rejects_insufficient_seed_count(self):
        with self.assertRaisesRegex(ValueError, "At least four distinct"):
            build_initialization_report(
                seeds=(7, 42),
                shots=16,
                maxiter=1,
            )

    def test_rejects_duplicate_seeds(self):
        with self.assertRaisesRegex(ValueError, "At least four distinct"):
            build_initialization_report(
                seeds=(7, 7, 42, 101),
                shots=16,
                maxiter=1,
            )


if __name__ == "__main__":
    unittest.main()
