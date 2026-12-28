from __future__ import annotations

import json
import unittest
from pathlib import Path

from scripts.audit_candidate_feature_correlations import (
    average_ranks,
    build_report,
    spearman_pair,
)


class CandidateFeatureCorrelationAuditTests(unittest.TestCase):
    def test_average_ranks_preserves_ties(self):
        self.assertEqual(average_ranks([10, 10, 20, 30]), [1.5, 1.5, 3.0, 4.0])

    def test_spearman_pair_uses_pairwise_complete_values(self):
        result = spearman_pair([1, 2, None, 4, 5], [5, 4, 3, 2, 1])
        self.assertEqual(result["complete_pair_count"], 4)
        self.assertEqual(result["spearman_rho"], -1.0)

    def test_constant_feature_returns_null_instead_of_nan(self):
        result = spearman_pair([1, 1, 1, 1], [1, 2, 3, 4])
        self.assertEqual(
            result["status"], "constant_feature_or_zero_rank_variance"
        )
        self.assertIsNone(result["spearman_rho"])

    def test_too_few_complete_pairs_fail_closed(self):
        result = spearman_pair([1, None], [2, 3])
        self.assertEqual(result["status"], "insufficient_complete_pairs")
        self.assertIsNone(result["spearman_rho"])

    def test_committed_audit_rebuilds_from_the_shortlist_input(self):
        root = Path(__file__).resolve().parents[1]
        input_path = root / "data/global_discovery/global_discovery.json"
        output_path = root / "data/validation/candidate_feature_correlation_audit.json"
        committed = json.loads(output_path.read_text(encoding="utf-8"))
        self.assertEqual(build_report(input_path), committed)
        for target in ("moon", "mars"):
            report = committed["targets"][target]
            self.assertEqual(report["shortlist_window_count"], 1200)
            self.assertEqual(report["pair_count"], 28)
            self.assertEqual(report["pairs_at_or_above_review_threshold"], [])
        self.assertEqual(
            committed["targets"]["mars"]["constant_features"],
            [{"feature": "slope_over_20_deg_pct", "value": 0.0}],
        )


if __name__ == "__main__":
    unittest.main()
