import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.transform import from_origin

from scripts.build_lunar_south_pole_lola_80m import write_native_window_geotiffs


ROOT = Path(__file__).resolve().parents[1]


class LunarNative80mGridOutputTests(unittest.TestCase):
    def test_writes_aligned_native_dem_and_ldec_with_hashes_and_georeferencing(self):
        elevation = np.arange(16, dtype=np.float32).reshape((4, 4))
        counts = np.zeros((4, 4), dtype=np.float32)
        elevation[0, 0] = np.nan
        counts[0, 0] = np.nan
        counts[1, 1] = 3.0
        crs = CRS.from_epsg(3857)  # Placeholder CRS for writer unit-test geometry only.
        transform = from_origin(1000.0, 2000.0, 80.0, 80.0)
        temp = Path(tempfile.mkdtemp(prefix="analogx-native80-", dir=ROOT))
        try:
            result = write_native_window_geotiffs(elevation, counts, crs, transform, temp)
            dem_path = ROOT / result["elevation"]["path"]
            count_path = ROOT / result["count"]["path"]
            self.assertEqual(result["status"], "written")
            self.assertEqual(len(result["elevation"]["sha256"]), 64)
            self.assertEqual(len(result["count"]["sha256"]), 64)
            self.assertEqual(result["grid"]["rows"], 4)
            self.assertEqual(result["grid"]["columns"], 4)
            self.assertEqual(result["grid"]["pixel_size_m"], 80)
            self.assertEqual(result["grid"]["valid_elevation_cells"], 15)
            self.assertEqual(result["grid"]["valid_count_cells"], 15)
            self.assertEqual(result["grid"]["positive_return_cells"], 1)

            with rasterio.open(dem_path) as dem, rasterio.open(count_path) as ldec:
                self.assertEqual(dem.width, 4)
                self.assertEqual(dem.height, 4)
                self.assertEqual(dem.crs, crs)
                self.assertEqual(ldec.crs, crs)
                self.assertEqual(dem.transform, transform)
                self.assertEqual(ldec.transform, transform)
                self.assertEqual(dem.nodata, -9999.0)
                self.assertEqual(ldec.nodata, -9999.0)
                self.assertEqual(float(dem.read(1)[1, 1]), 5.0)
                self.assertEqual(float(ldec.read(1)[1, 1]), 3.0)
                self.assertEqual(float(ldec.read(1)[2, 2]), 0.0)
        finally:
            shutil.rmtree(temp, ignore_errors=True)

    def test_rejects_misaligned_or_non_two_dimensional_inputs(self):
        crs = CRS.from_epsg(3857)
        transform = from_origin(0.0, 0.0, 80.0, 80.0)
        temp = Path(tempfile.mkdtemp(prefix="analogx-native80-invalid-", dir=ROOT))
        try:
            with self.assertRaisesRegex(ValueError, "aligned two-dimensional"):
                write_native_window_geotiffs(np.zeros((2, 3)), np.zeros((3, 2)), crs, transform, temp)
            with self.assertRaisesRegex(ValueError, "aligned two-dimensional"):
                write_native_window_geotiffs(np.zeros((3,)), np.zeros((3,)), crs, transform, temp)
            with self.assertRaisesRegex(ValueError, "requires a declared CRS"):
                write_native_window_geotiffs(np.zeros((2, 2)), np.zeros((2, 2)), None, transform, temp)
        finally:
            shutil.rmtree(temp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
