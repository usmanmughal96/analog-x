import unittest

from quantum.matched_qaoa_milp_benchmark import build_matched_report


class MatchedQaoaMilpBenchmarkTests(unittest.TestCase):
    def test_exact_milp_and_local_qaoa_share_one_small_problem(self):
        report = build_matched_report(
            candidate_count=4,
            problem_seed=20261210,
            qaoa_seeds=(7, 42),
            reps=1,
            shots=16,
            maxiter=1,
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
            self.assertEqual(item["shots"], 16)
            if item["best_feasible_sample"] is not None:
                best = item["best_feasible_sample"]
                self.assertEqual(best["selected_count"], report["problem_summary"]["selected_site_count"])
                self.assertLessEqual(best["selected_cost_units"], report["problem_summary"]["budget_units"])
                self.assertEqual(best["budget_slack_residual"], 0)
            if item["energy_gap_from_exact"] is not None:
                self.assertGreaterEqual(item["energy_gap_from_exact"], -1e-7)

    def test_committed_matched_result_retains_the_limited_qaoa_outcome(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        report = json.loads(
            (root / "data/quantum/matched_qaoa_milp_2026-12-09.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertTrue(report["milp_vs_exact"]["milp_proved_optimal"])
        self.assertTrue(report["milp_vs_exact"]["matches_exact_within_tolerance"])
        self.assertEqual(report["exact_classical"]["selected_sites"], [
            "synthetic_site_001", "synthetic_site_004"
        ])
        self.assertEqual(report["local_qaoa"]["summary"]["exact_energy_recovered_runs"], 0)
        self.assertAlmostEqual(
            report["local_qaoa"]["summary"]["feasible_shot_fraction"]["mean"],
            0.0234375,
        )
        self.assertTrue(all(not row["optimizer_success"] for row in report["local_qaoa"]["seed_results"]))
        self.assertTrue(report["reproducibility"]["byte_identical_json"])
        self.assertFalse(report["local_qaoa"]["qiskit_hardware_used"])
        self.assertFalse(report["local_qaoa"]["quantum_advantage_claimed"])

    def test_rejects_single_seed_sensitivity(self):
        with self.assertRaisesRegex(ValueError, "At least two distinct QAOA seeds"):
            build_matched_report(
                candidate_count=4,
                qaoa_seeds=(7,),
                shots=16,
                maxiter=1,
            )

    def test_rejects_too_small_candidate_pool(self):
        with self.assertRaisesRegex(ValueError, "at least four"):
            build_matched_report(candidate_count=3, qaoa_seeds=(7, 42))


if __name__ == "__main__":
    unittest.main()
