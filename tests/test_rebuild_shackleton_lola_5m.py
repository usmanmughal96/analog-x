"""Unit tests for the source-reproducible Shackleton 5 m LOLA rebuild."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine

from scripts.rebuild_shackleton_lola_5m import (
    assert_common_grid,
    compare_to_prior,
    json_safe,
    read_values,
    summarize,
)


def raster_meta(transform=None, crs="MOON_ME_DE421"):
    return {
        "width": 3200,
        "height": 3200,
        "crs": crs,
        "transform": transform or Affine(5, 0, -9000, 0, -5, 1000),
        "bounds": [-9000, -15000, 7000, 1000],
    }


class TestShackletonLola5m(unittest.TestCase):
    def test_five_rasters_must_share_the_same_5m_grid(self):
        metas = {key: raster_meta() for key in (
            "elevation", "counts", "slope", "elevation_uncertainty", "slope_uncertainty"
        )}
        result = assert_common_grid(metas)
        self.assertEqual(result["status"], "passed")
        self.assertTrue(result["all_five_rasters_same_crs_transform_dimensions"])
        self.assertEqual(result["pixel_size_map_units"], [5.0, -5.0])

    def test_grid_mismatch_is_rejected(self):
        metas = {key: raster_meta() for key in (
            "elevation", "counts", "slope", "elevation_uncertainty", "slope_uncertainty"
        )}
        metas["slope"]["transform"] = Affine(5, 0, -8995, 0, -5, 1000)
        with self.assertRaisesRegex(ValueError, "affine transform differs"):
            assert_common_grid(metas)

    def test_non_5m_grid_is_rejected(self):
        metas = {key: raster_meta() for key in (
            "elevation", "counts", "slope", "elevation_uncertainty", "slope_uncertainty"
        )}
        metas["elevation"] = raster_meta(Affine(10, 0, -9000, 0, -10, 1000))
        for key in metas:
            if key != "elevation":
                metas[key] = raster_meta(Affine(10, 0, -9000, 0, -10, 1000))
        with self.assertRaisesRegex(ValueError, "pixel size expected 5 m"):
            assert_common_grid(metas)

    def test_count_zero_is_valid_data_not_nodata(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "counts.tif"
            values = np.array([[0, 1], [0, 3]], dtype=np.float32)
            with rasterio.open(
                path, "w", driver="GTiff", width=2, height=2, count=1,
                dtype="float32", crs="EPSG:4326",
                transform=Affine(1, 0, 0, 0, -1, 2), nodata=None,
            ) as ds:
                ds.write(values, 1)
            data, valid = read_values(path)
            self.assertEqual(int(valid.sum()), 4)
            self.assertEqual(int(np.sum((data == 0) & valid)), 2)

    def test_percentile_summary_uses_only_valid_pixels(self):
        values = np.array([[0, 1], [2, 999]], dtype=np.float32)
        valid = np.array([[True, True], [True, False]])
        result = summarize(values, valid)
        self.assertEqual(result["count"], 3)
        self.assertEqual(result["min"], 0.0)
        self.assertEqual(result["median"], 1.0)
        self.assertEqual(result["max"], 2.0)

    def test_json_sanitizer_replaces_non_finite_values(self):
        result = json_safe({"nodata": float("nan"), "nested": [np.float64(float("inf")), 2.0]})
        self.assertEqual(result, {"nodata": "NaN", "nested": ["Infinity", 2.0]})

    def test_prior_report_comparison_is_explicit(self):
        old = {"slope_deg_source_lola_product": {"median": 20.0, "count": 4}}
        new = {"slope_deg_source_lola_product": {"median": 21.0, "count": 4}}
        result = compare_to_prior(old, new)
        self.assertEqual(result["slope_deg_source_lola_product"]["status"], "compared")
        self.assertEqual(
            result["slope_deg_source_lola_product"]["rebuilt_minus_previous"]["median"], 1.0
        )


if __name__ == "__main__":
    unittest.main()
