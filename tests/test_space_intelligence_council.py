import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SpaceIntelligenceCouncilRegistryTests(unittest.TestCase):
    def test_council_registry_passes_its_validator(self):
        from scripts.validate_space_intelligence_council import validate_registry

        registry = json.loads((ROOT / "data/agents/space_intelligence_council.json").read_text(encoding="utf-8"))
        self.assertEqual(validate_registry(registry), [])

    def test_registry_separates_offline_standard_and_council_budgets(self):
        registry = json.loads((ROOT / "data/agents/space_intelligence_council.json").read_text(encoding="utf-8"))
        modes = registry["orchestration"]["modes"]
        self.assertEqual(modes["offline"]["llm_calls"], 0)
        self.assertEqual(modes["standard"]["maximum_llm_calls"], 2)
        self.assertEqual(modes["council"]["parallel_specialist_roles"], 3)
        self.assertEqual(modes["council"]["maximum_llm_calls"], 5)

    def test_specialist_roles_are_read_only_and_agi_is_not_claimed(self):
        registry = json.loads((ROOT / "data/agents/space_intelligence_council.json").read_text(encoding="utf-8"))
        self.assertFalse(registry["orchestration"]["write_tools_enabled"])
        self.assertFalse(registry["orchestration"]["silent_paid_fallback"])
        self.assertIn("AGI", registry["non_claims"])
        self.assertIn("artificial superintelligence", registry["non_claims"])
        for role in registry["roles"]:
            self.assertTrue(role["forbidden"])
            self.assertTrue(role["output_fields"])


if __name__ == "__main__":
    unittest.main()
