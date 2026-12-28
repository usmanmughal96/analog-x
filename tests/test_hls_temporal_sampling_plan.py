import unittest

from scripts.build_hls_temporal_sampling_plan import (
    SEASONS, assert_unique_site_season_slots, build_support_groups, summarise_granule_usage,
    season_year_from_date, select_primary_support_group,
)


def scene(scene_id, day, cloud, tile="T41RMM", collection="HLSL30_2.0"):
    return {"id": scene_id, "date": day, "cloud_cover_percent_scene_level": cloud,
            "tile_id": tile, "collection": collection}


class HlsTemporalSamplingPlanTests(unittest.TestCase):
    def test_december_is_assigned_to_following_djf_season_year(self):
        self.assertEqual(season_year_from_date("2025-12-22"), (2026, "DJF"))
        self.assertEqual(season_year_from_date("2026-01-08"), (2026, "DJF"))
        self.assertEqual(season_year_from_date("2026-03-01"), (2026, "MAM"))

    def test_lowest_cloud_scene_is_selected_within_each_slot(self):
        rows = [scene("T41RMM-1", "2020-01-02", 18.0),
                scene("T41RMM-2", "2020-02-02", 3.0),
                scene("T41RMM-3", "2020-04-02", 5.0)]
        groups = build_support_groups(rows, 2020, 2020)
        self.assertEqual(len(groups), 1)
        selected = {row["id"] for row in groups[0]["selected"]}
        self.assertIn("T41RMM-2", selected)
        self.assertNotIn("T41RMM-1", selected)

    def test_support_groups_never_mix_tile_or_collection(self):
        rows = [
            scene("a1", "2020-01-01", 1, tile="T41RMM", collection="HLSL30_2.0"),
            scene("a2", "2020-04-01", 1, tile="T41RMM", collection="HLSL30_2.0"),
            scene("b1", "2020-01-01", 0, tile="T41RMM", collection="HLSS30_2.0"),
            scene("b2", "2020-04-01", 0, tile="T41RMM", collection="HLSS30_2.0"),
        ]
        groups = build_support_groups(rows, 2020, 2020)
        self.assertEqual(len(groups), 2)
        self.assertTrue(all(len({row["tile_id"] for row in g["selected"]}) == 1 for g in groups))
        self.assertTrue(all(len({row["collection"] for row in g["selected"]}) == 1 for g in groups))

    def test_complete_low_cloud_fixed_support_passes(self):
        rows = [scene(f"2020-{season}", f"2020-{month:02d}-10", 0.5)
                for month, season in ((1, "DJF"), (4, "MAM"), (7, "JJA"), (10, "SON"))]
        selected = select_primary_support_group(build_support_groups(rows, 2020, 2020), 2020, 2020)
        self.assertEqual(selected["slot_count"], 4)
        self.assertEqual(selected["complete_years"], 1)

    def test_incomplete_fixed_support_fails_closed(self):
        rows = [scene("one", "2020-01-01", 0.0), scene("two", "2020-04-01", 0.0),
                scene("three", "2020-07-01", 0.0)]
        with self.assertRaisesRegex(ValueError, "coverage incomplete"):
            select_primary_support_group(build_support_groups(rows, 2020, 2020), 2020, 2020)

    def test_cloud_threshold_is_enforced(self):
        rows = [scene("djf", "2020-01-01", 0.0), scene("mam", "2020-04-01", 0.0),
                scene("jja", "2020-07-01", 0.0), scene("son", "2020-10-01", 22.0)]
        with self.assertRaisesRegex(ValueError, "scene-cloud metadata gate"):
            select_primary_support_group(build_support_groups(rows, 2020, 2020), 2020, 2020)

    def test_site_season_slots_are_unique_but_granules_may_be_shared(self):
        rows = [
            {"site_id": "chagai_small_playas", "season_year": 2020, "season": "DJF", "scene_id": "shared"},
            {"site_id": "hamun_i_mashkel", "season_year": 2020, "season": "DJF", "scene_id": "shared"},
        ]
        assert_unique_site_season_slots(rows)
        usage = summarise_granule_usage(rows)
        self.assertEqual(usage["unique_granule_count"], 1)
        self.assertEqual(usage["shared_granule_count"], 1)
        self.assertEqual(usage["shared_granules"][0]["site_ids"], ["chagai_small_playas", "hamun_i_mashkel"])
        duplicate_slots = rows + [dict(rows[0])]
        with self.assertRaisesRegex(ValueError, "duplicate site-season"):
            assert_unique_site_season_slots(duplicate_slots)

    def test_invalid_dates_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid scene date"):
            season_year_from_date("not-a-date")

    def test_season_order_is_explicit(self):
        self.assertEqual(SEASONS, ("DJF", "MAM", "JJA", "SON"))


if __name__ == "__main__":
    unittest.main()
