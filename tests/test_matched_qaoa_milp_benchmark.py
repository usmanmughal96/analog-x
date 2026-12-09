import unittest

from quantum.matched_qaoa_milp_benchmark import build_matched_report


class MatchedQaoaMilpBenchmarkTests(unittest.TestCase):
    def test_exact_milp_and_local_qaoa_share_one_small_problem(self):
        report = build_matched_report(
            candidate_count=8,
            problem_seed=20261210,
            qaoa_seeds=(7, 42),
            reps=1,
            shots=64,
            maxiter=3,
            milp_time_limit_seconds=10.0,
        )

        self.assertTrue(report["shared_problem_contract"]["same_input_for_all_solvers"])
        self.assertTrue(report["shared_problem_contract"]["same_unpenalized_objective"])
        self.assertEqual(
            report["problem"]["scenario_assumptions"]["status"],
            "synthetic_algorithm_benchmark_only",
        )
        self.assertTrue(report["milp_vs_exact"]["milp_proved_optimal"])
        self.assertTrue(report["milp_vs_exact"]["matches_exact_within_tolerance"])
        self.assertAlmostEqual(
            report["milp"]["feasible_qubo_energy_cross_check"],
            report["exact_classical"]["qubo_energy"],
            places=6,
        )

        self.assertFalse(report["local_qaoa"]["qiskit_hardware_used"])
        self.assertFalse(report["local_qaoa"]["hardware_job_submitted"])
        self.assertFalse(report["local_qaoa"]["device_noise_modelled"])
        self.assertFalse(report["local_qaoa"]["quantum_advantage_claimed"])
        self.assertEqual(report["local_qaoa"]["seeds"], [7, 42])
        self.assertEqual(len(report["local_qaoa"]["seed_results"]), 2)

        for item in report["local_qaoa"]["seed_results"]:
            self.assertEqual(item["initialization"], "seeded_random")
            self.assertEqual(item["shots"], 64)
            if item["best_feasible_sample"] is not None:
                best = item["best_feasible_sample"]
                self.assertEqual(best["selected_count"], report["problem_summary"]["selected_site_count"])
                self.assertLessEqual(best["selected_cost_units"], report["problem_summary"]["budget_units"])
                self.assertEqual(best["budget_slack_residual"], 0)
            if item["energy_gap_from_exact"] is not None:
                self.assertGreaterEqual(item["energy_gap_from_exact"], -1e-7)

    def test_rejects_single_seed_sensitivity(self):
        with self.assertRaisesRegex(ValueError, "At least two distinct QAOA seeds"):
            build_matched_report(
                candidate_count=8,
                qaoa_seeds=(7,),
                shots=32,
                maxiter=2,
            )

    def test_rejects_too_small_candidate_pool(self):
        with self.assertRaisesRegex(ValueError, "at least five"):
            build_matched_report(candidate_count=4, qaoa_seeds=(7, 42))


if __name__ == "__main__":
    unittest.main()
