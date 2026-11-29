import unittest

from scripts.build_quantitative_validation import blend_rank_sensitivity


class RankSensitivityTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {"id": "a", "core_terrain_index": 99.0, "secondary_diagnostic_index": 10.0},
            {"id": "b", "core_terrain_index": 90.0, "secondary_diagnostic_index": 80.0},
            {"id": "c", "core_terrain_index": 70.0, "secondary_diagnostic_index": 95.0},
            {"id": "d", "core_terrain_index": 10.0, "secondary_diagnostic_index": 99.0},
        ]

    def test_endpoints_match_the_declared_core_and_secondary_orders(self):
        report = blend_rank_sensitivity(self.rows, top_k=2)
        self.assertEqual(report["status"], "computed_diagnostic_only")
        self.assertEqual(len(report["weight_trials"]), 11)
        low_core = report["weight_trials"][0]
        high_core = report["weight_trials"][-1]
        self.assertEqual(low_core["top_candidates"], ["d", "c"])
        self.assertEqual(high_core["top_candidates"], ["a", "b"])
        self.assertEqual(high_core["top_2_overlap_with_core"], 2)

    def test_candidate_selection_frequency_is_reproducible(self):
        first = blend_rank_sensitivity(self.rows, top_k=2)
        second = blend_rank_sensitivity(self.rows, top_k=2)
        self.assertEqual(first, second)
        self.assertEqual(first["summary"]["trial_count"], 11)
        self.assertTrue(first["limitations"])

    def test_rejects_duplicate_candidate_ids(self):
        rows = self.rows + [dict(self.rows[0])]
        with self.assertRaisesRegex(ValueError, "unique candidate IDs"):
            blend_rank_sensitivity(rows)

    def test_rejects_nonfinite_scores(self):
        rows = [dict(self.rows[0]), dict(self.rows[1])]
        rows[0]["core_terrain_index"] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite"):
            blend_rank_sensitivity(rows)


if __name__ == "__main__":
    unittest.main()
