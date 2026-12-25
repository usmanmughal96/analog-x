import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np

from scripts.process_hls_candidate_chips import (
    AEROSOL_LEVELS,
    BAND_NAMES,
    band_asset_map,
    decode_fmask,
    normalise_reflectance,
    planet_computer_collection,
    reflectance_scale_and_offset,
    load_reusable_pilot,
    load_candidate_rows,
    load_mirror_fallback_candidates,
    resolve_mirror_candidates,
    fetch_pc_items,
    HLSChipError,
)


class HlsCandidateChipTests(unittest.TestCase):
    def test_inventory_provides_exact_16_unique_seasonal_scene_candidates(self):
        root = Path(__file__).resolve().parents[1]
        inventory = json.loads((root / "data/pakistan/hls_temporal_inventory.json").read_text(encoding="utf-8"))
        sites = json.loads((root / "scripts/sites.json").read_text(encoding="utf-8"))
        candidates = load_candidate_rows(inventory, sites)
        self.assertEqual(len(candidates), 16)
        self.assertEqual(len({row["scene_id"] for row in candidates}), 16)
        self.assertEqual({row["season"] for row in candidates}, {"DJF", "MAM", "JJA", "SON"})
        self.assertEqual(
            {row["site_id"] for row in candidates},
            {"koh", "chagai_small_playas", "hamun_i_mashkel", "hispar_glacier"},
        )

    def test_collection_maps_to_planetary_computer_mirror(self):
        self.assertEqual(planet_computer_collection("HLSL30_2.0"), "hls2-l30")
        self.assertEqual(planet_computer_collection("HLSS30_2.0"), "hls2-s30")
        with self.assertRaises(Exception):
            planet_computer_collection("HLSL30.v2.0")

    def test_common_band_mapping_keeps_sensor_specific_assets_explicit(self):
        l30 = band_asset_map("HLSL30_2.0")
        s30 = band_asset_map("HLSS30_2.0")
        self.assertEqual(tuple(l30), BAND_NAMES)
        self.assertEqual(tuple(s30), BAND_NAMES)
        self.assertEqual(tuple(l30.values()), ("B02", "B03", "B04", "B05", "B06", "B07"))
        self.assertEqual(tuple(s30.values()), ("B02", "B03", "B04", "B8A", "B11", "B12"))

    def test_decode_fmask_preserves_water_snow_and_aerosol(self):
        # Bits 1, 4, 5 = cloud, snow/ice, water; bits 6-7 = 11 high aerosol.
        qa = np.array([[2 | 16 | 32 | (3 << 6), 0]], dtype=np.uint8)
        result = decode_fmask(qa)
        self.assertTrue(result["cloud"][0, 0])
        self.assertTrue(result["snow_ice"][0, 0])
        self.assertTrue(result["water"][0, 0])
        self.assertTrue(result["high_aerosol"][0, 0])
        self.assertEqual(int(result["aerosol_level"][0, 0]), 3)
        self.assertEqual(AEROSOL_LEVELS[int(result["aerosol_level"][0, 0])], "high")
        self.assertTrue(result["qa_valid"][0, 0])
        self.assertFalse(result["cloud"][0, 1])

    def test_cloud_adjacency_and_shadow_have_independent_bits(self):
        qa = np.array([[1 << 2, 1 << 3, (2 << 6)]], dtype=np.uint8)
        result = decode_fmask(qa)
        self.assertTrue(result["cloud_shadow_adjacent"][0, 0])
        self.assertFalse(result["cloud_shadow"][0, 0])
        self.assertTrue(result["cloud_shadow"][0, 1])
        self.assertFalse(result["cloud_shadow_adjacent"][0, 1])
        self.assertEqual(int(result["aerosol_level"][0, 2]), 2)
        self.assertEqual(AEROSOL_LEVELS[2], "low")
        self.assertEqual(AEROSOL_LEVELS[1], "medium")

    def test_fill_fmask_255_is_invalid_and_flags_are_not_interpreted(self):
        qa = np.array([[255, 0]], dtype=np.uint8)
        result = decode_fmask(qa)
        self.assertFalse(result["qa_valid"][0, 0])
        self.assertFalse(result["cloud"][0, 0])
        self.assertFalse(result["water"][0, 0])
        self.assertEqual(int(result["aerosol_level"][0, 0]), 255)

    def test_scale_metadata_falls_back_to_hls_v2_scale_when_default(self):
        self.assertEqual(
            reflectance_scale_and_offset((1.0,), (0.0,)),
            (0.0001, 0.0, "HLS v2.0 documented fallback"),
        )
        self.assertEqual(
            reflectance_scale_and_offset((0.0001,), (0.0,)),
            (0.0001, 0.0, "COG band scale/offset metadata"),
        )

    def test_reflectance_scaling_preserves_fill_as_nan_and_validity_mask(self):
        raw = np.array([[10000, -9999], [2500, 0]], dtype=np.int16)
        scaled, valid = normalise_reflectance(raw, 0.0001, 0.0)
        self.assertAlmostEqual(float(scaled[0, 0]), 1.0, places=6)
        self.assertTrue(np.isnan(scaled[0, 1]))
        self.assertTrue(valid[1, 0])
        self.assertFalse(valid[0, 1])
        self.assertAlmostEqual(float(scaled[1, 0]), 0.25, places=6)

    def test_reusable_pilot_requires_current_input_and_archive_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            inventory = root / "inventory.json"
            sites = root / "sites.json"
            output = root / "chips.npz"
            manifest_path = root / "manifest.json"
            inventory.write_text('{"scene":"A"}', encoding="utf-8")
            sites.write_text('{"site":"A"}', encoding="utf-8")
            output.write_bytes(b"bounded-npz-test")
            sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
            manifest = {
                "status": "partially_processed",
                "generated_at_utc": "2026-12-25T00:00:00+00:00",
                "sampling_design": {
                    "inventory_sha256": sha(inventory),
                    "sites_sha256": sha(sites),
                    "processor_sha256": sha(Path(__file__).resolve().parents[1] / "scripts/process_hls_candidate_chips.py"),
                },
                "processing": {"chip_count": 16, "unique_scene_ids": 16},
                "output": {"npz_sha256": sha(output)},
            }
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(
                load_reusable_pilot(inventory, sites, output, manifest_path),
                manifest,
            )
            sites.write_text('{"site":"B"}', encoding="utf-8")
            self.assertIsNone(load_reusable_pilot(inventory, sites, output, manifest_path))

    def test_reflectance_scaling_uses_cog_metadata_offset(self):
        raw = np.array([[100, 200]], dtype=np.int16)
        scaled, valid = normalise_reflectance(raw, 0.0001, -0.1)
        self.assertTrue(valid.all())
        self.assertAlmostEqual(float(scaled[0, 0]), -0.09, places=6)
        self.assertAlmostEqual(float(scaled[0, 1]), -0.08, places=6)


    def test_mirror_fallback_candidates_preserve_site_tile_collection_and_season(self):
        root = Path(__file__).resolve().parents[1]
        inventory = json.loads((root / "data/pakistan/hls_temporal_inventory.json").read_text(encoding="utf-8"))
        sites = json.loads((root / "scripts/sites.json").read_text(encoding="utf-8"))
        candidates = load_candidate_rows(inventory, sites)
        requested = next(
            row for row in candidates
            if row["site_id"] == "koh" and row["season"] == "MAM"
        )
        alternatives = load_mirror_fallback_candidates(
            inventory,
            sites,
            requested,
            excluded_scene_ids={row["scene_id"] for row in candidates},
            limit=5,
        )
        self.assertTrue(alternatives)
        for row in alternatives:
            self.assertEqual(row["site_id"], requested["site_id"])
            self.assertEqual(row["tile_id"], requested["tile_id"])
            self.assertEqual(row["collection"], requested["collection"])
            self.assertEqual(row["season"], requested["season"])
            self.assertNotEqual(row["scene_id"], requested["scene_id"])
        self.assertEqual(alternatives[0]["season_year"], requested["season_year"])
        self.assertLess(alternatives[0]["scene_level_cloud_cover_percent"], 20)

    def test_resolver_logs_original_id_and_uses_first_available_same_season_fallback(self):
        requested = [
            {"scene_id": "REQ-A", "site_id": "site-a", "season": "MAM"},
            {"scene_id": "REQ-B", "site_id": "site-b", "season": "SON"},
        ]
        alternative = {
            "scene_id": "ALT-B",
            "site_id": "site-b",
            "season": "SON",
            "date": "2026-09-12",
            "season_year": 2026,
        }
        resolved = resolve_mirror_candidates(
            requested,
            {"REQ-B": [alternative]},
            {
                "REQ-A": {"id": "REQ-A"},
                "ALT-B": {"id": "ALT-B"},
            },
            expected_count=2,
        )
        self.assertEqual([row[0]["scene_id"] for row in resolved], ["REQ-A", "ALT-B"])
        self.assertFalse(resolved[0][0]["mirror_fallback_applied"])
        self.assertTrue(resolved[1][0]["mirror_fallback_applied"])
        self.assertEqual(resolved[1][0]["requested_scene_id"], "REQ-B")
        self.assertIn("not indexed in the Planetary Computer mirror", resolved[1][0]["mirror_fallback_reason"])

    def test_fetch_pc_items_can_return_partial_mirror_coverage_for_fallback(self):
        candidates = [
            {"scene_id": "PRESENT", "collection": "HLSL30_2.0"},
            {"scene_id": "MISSING", "collection": "HLSL30_2.0"},
        ]
        response = {"features": [{"id": "PRESENT", "collection": "hls2-l30"}]}
        with patch("scripts.process_hls_candidate_chips.fetch_json", return_value=response):
            found = fetch_pc_items(candidates, allow_missing=True)
        self.assertIn("PRESENT", found)
        self.assertNotIn("MISSING", found)
        with patch("scripts.process_hls_candidate_chips.fetch_json", return_value=response):
            with self.assertRaises(HLSChipError):
                fetch_pc_items(candidates, allow_missing=False)


if __name__ == "__main__":
    unittest.main()
