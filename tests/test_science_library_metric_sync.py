import unittest

from scripts.update_science_library_metrics import update_text


class ScienceLibraryMetricSynchronizationTests(unittest.TestCase):
    def test_current_text_metrics_are_refreshed(self):
        source = "Pages publishes 20 documents / 386 passages. Demo: 20 docs / 386 passages."
        updated = update_text(source, 20, 394)
        self.assertEqual(updated, "Pages publishes 20 documents / 394 passages. Demo: 20 docs / 394 passages.")

    def test_historical_baseline_is_preserved_but_current_count_is_refreshed(self):
        source = "| Earlier | Historical 12 December snapshot: 20 documents / 378 passages. Superseded by the current 16 December corpus of 20 documents / 386 passages; not a second index. |"
        updated = update_text(source, 20, 394)
        self.assertIn("Historical 12 December snapshot: 20 documents / 378 passages", updated)
        self.assertIn("current 16 December corpus of 20 documents / 394 passages", updated)

    def test_demo_versioned_index_label_becomes_current_count(self):
        source = "Space Intelligence: 9 playbooks · 14 roles · 20 docs · versioned retrieval index"
        self.assertIn("20 docs / 394 passages", update_text(source, 20, 394))


if __name__ == "__main__":
    unittest.main()
