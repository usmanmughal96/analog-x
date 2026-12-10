import unittest

from scripts.validate_prithvi_hls_manifest import BAND_ORDER, validate_manifest


def empty_template():
    return {
        "input_contract": {
            "source_collection": "NASA Harmonized Landsat Sentinel-2 (HLS)",
            "temporal_frames": 4,
            "band_order": list(BAND_ORDER),
            "chip_size_px": [224, 224],
            "nominal_pixel_size_m": 30,
            "reflectance_scaling": "Pinned scale/offset from HLS and model config",
            "nodata_and_qa": "HLS QA mask and valid fraction retained",
        },
        "samples": [],
        "label_sets": [],
        "license_review": {"status": "not_started", "decision_reference": None},
        "preprocessing": {},
    }


class PrithviHlsManifestTests(unittest.TestCase):
    def _valid_sample(self):
        frames = []
        for day in (1, 2, 3, 4):
            bands = []
            for band in BAND_ORDER:
                bands.append({
                    "band_id": band,
                    "path": f"data/geoai/chips/chip_{day}_{band}.tif",
                    "sha256": "a" * 64,
                    "shape_px": [224, 224],
                    "pixel_size_m": 30,
                    "crs": "EPSG:32642",
                })
            frames.append({
                "acquired_at_utc": f"2025-01-0{day}T00:00:00Z",
                "product_id": f"HLSL30.synthetic.{day}",
                "bands": bands,
                "qa_asset": {"path": f"data/geoai/chips/chip_{day}_QA.tif", "sha256": "b" * 64},
                "valid_pixel_fraction": 0.96,
            })
        return {
            "sample_id": "CHAGAI-001",
            "collection": "HLSL30",
            "spatial_group": "CHAGAI-GEOBLOCK-01",
            "split": "train",
            "frames": frames,
        }

    def test_empty_template_is_valid_but_not_ready_for_inference(self):
        result = validate_manifest(empty_template())
        self.assertTrue(result["valid"])
        self.assertEqual(result["status"], "awaiting_hls_chips")
        self.assertFalse(result["readiness"]["ready_for_inference"])

    def test_valid_four_frame_six_band_manifest_passes_structure_only(self):
        payload = empty_template()
        payload["samples"] = [self._valid_sample()]
        result = validate_manifest(payload)
        self.assertTrue(result["valid"])
        self.assertEqual(result["sample_count"], 1)
        self.assertTrue(result["readiness"]["approved_hls_chips_present"])
        self.assertFalse(result["readiness"]["license_review_complete"])
        self.assertFalse(result["readiness"]["ready_for_inference"])

    def test_rejects_wrong_band_order_and_frame_count(self):
        payload = empty_template()
        sample = self._valid_sample()
        sample["frames"][0]["bands"][0]["band_id"] = "B08"
        sample["frames"].pop()
        payload["samples"] = [sample]
        errors = validate_manifest(payload)["errors"]
        self.assertTrue(any("exactly four" in x for x in errors))
        self.assertTrue(any("B02,B03,B04,B05,B06,B07" in x for x in errors))

    def test_rejects_out_of_order_or_duplicate_timestamps(self):
        payload = empty_template()
        sample = self._valid_sample()
        sample["frames"][1]["acquired_at_utc"] = "2025-01-01T00:00:00Z"
        payload["samples"] = [sample]
        errors = validate_manifest(payload)["errors"]
        self.assertTrue(any("sorted chronologically" in x for x in errors))
        self.assertTrue(any("four distinct" in x for x in errors))

    def test_rejects_escape_paths_and_bad_checksums(self):
        payload = empty_template()
        sample = self._valid_sample()
        sample["frames"][0]["bands"][0]["path"] = "../../secret.tif"
        sample["frames"][0]["bands"][1]["sha256"] = "not-a-hash"
        payload["samples"] = [sample]
        errors = validate_manifest(payload)["errors"]
        self.assertTrue(any("inside the repository" in x for x in errors))
        self.assertTrue(any("lowercase 64-character SHA-256" in x for x in errors))

    def test_training_readiness_requires_reviewed_labels_and_spatial_split(self):
        payload = empty_template()
        sample = self._valid_sample()
        sample["split"] = "train"
        payload["samples"] = [sample]
        payload["license_review"] = {"status": "approved", "decision_reference": "REUSE-APPROVED-01"}
        payload["preprocessing"] = {
            "code_revision": "abc123",
            "config_sha256": "c" * 64,
            "normalization_reference": "HLS scale/offset from selected checkpoint",
            "temporal_alignment_method": "same tile grid and resampling method",
        }
        payload["label_sets"] = [{"independent_review_status": "independently_reviewed"}]
        result = validate_manifest(payload)
        self.assertTrue(result["readiness"]["ready_for_inference"])
        self.assertTrue(result["readiness"]["ready_for_fine_tuning"])



    def test_huggingface_catalogue_and_portal_are_catalogue_only(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        catalog = json.loads((root / "data/geoai/huggingface_model_catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(catalog["model_count"], 15)
        self.assertEqual(len(catalog["models"]), 15)
        self.assertEqual(len(catalog["datasets"]), 8)
        self.assertEqual(catalog["status"], "catalogued_not_downloaded_or_integrated_for_inference")
        self.assertTrue(all(not item["weights_downloaded"] and not item["inference_run"] for item in catalog["models"]))
        page = (root / "geoai-models.html").read_text(encoding="utf-8")
        self.assertIn("data/geoai/huggingface_model_catalog.json", page)
        self.assertIn("not model-ready HLS tensors", page)

    def test_service_worker_caches_prithvi_catalogue_and_model_library(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        worker = (root / "service-worker.js").read_text(encoding="utf-8")
        self.assertIn('CACHE_VERSION="analogx-offline-v37"', worker)
        self.assertIn('"./geoai-models.html"', worker)
        self.assertIn('"./data/geoai/huggingface_model_catalog.json"', worker)
        self.assertIn('"./data/geoai/prithvi_hls_stack_manifest.template.json"', worker)


if __name__ == "__main__":
    unittest.main()
