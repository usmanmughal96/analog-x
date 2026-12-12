from __future__ import annotations

import unittest

from quantum.qaoa_classical_baseline import build_classical_scaling_report


class QaoaClassicalBaselineTests(unittest.TestCase):
    def test_independent_4_6_8_classical_checkpoints(self) -> None:
        report = build_classical_scaling_report(
            candidate_counts=(4, 6, 8),
            problem_seed=20261210,
            milp_time_limit_seconds=20.0,
        )
        self.assertEqual(report["status"], "classical_baselines_completed")
        self.assertEqual(report["experiment_design"]["candidate_counts"], [4, 6, 8])
        self.assertEqual([case["candidate_count"] for case in report["cases"]], [4, 6, 8])
        self.assertEqual(
            [case["exact"]["combinations_checked"] for case in report["cases"]],
            [6, 15, 28],
        )
        for case in report["cases"]:
            self.assertTrue(case["milp"]["proved_optimal"])
            self.assertTrue(case["milp"]["matches_exact"])
            self.assertEqual(case["selected_site_count"], 2)
            self.assertGreaterEqual(case["qubo_binary_variable_count"], case["candidate_count"])
        self.assertIn("missing QAOA artifact", report["experiment_design"]["checkpoint_boundary"])

    def test_rejects_duplicate_or_out_of_scope_candidate_sizes(self) -> None:
        with self.assertRaisesRegex(ValueError, "unique sizes"):
            build_classical_scaling_report(candidate_counts=(4, 4))
        with self.assertRaisesRegex(ValueError, "between four and eight"):
            build_classical_scaling_report(candidate_counts=(10,))

    def test_rejects_non_positive_milp_time_limit(self) -> None:
        with self.assertRaisesRegex(ValueError, "time limit must be positive"):
            build_classical_scaling_report(candidate_counts=(4,), milp_time_limit_seconds=0)


if __name__ == "__main__":
    unittest.main()
