import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from pyproj import CRS
from shapely.geometry import box

from scripts.process_lroc_psr_mosaic_vectors import (
    build_atlas_centroid_reference,
    polygon_comparison,
    safe_shapefile_members,
    transform_lroc_features,
)


class LrocPsrMosaicCrosscheckTests(unittest.TestCase):
    def setUp(self):
        self.target_crs = CRS.from_proj4(
            "+proj=stere +lat_0=-90 +lat_ts=-90 +lon_0=0 "
            "+R=1737400 +units=m +no_defs +type=crs"
        )
        self.aoi = box(-14800, -14800, 14800, 14800)

    def test_finds_single_coherent_shapefile_sidecar_group(self):
        archive_bytes = io.BytesIO()
        with zipfile.ZipFile(archive_bytes, "w") as archive:
            for suffix in (".shp", ".shx", ".dbf", ".prj"):
                archive.writestr("subdir/south_pole_psr" + suffix, b"test")
            archive.writestr("subdir/readme.txt", "source note")
        archive_bytes.seek(0)
        with zipfile.ZipFile(archive_bytes) as archive:
            shp, members = safe_shapefile_members(archive)
        self.assertEqual(shp, "subdir/south_pole_psr.shp")
        self.assertEqual(set(members), {".shp", ".shx", ".dbf", ".prj"})

    def test_rejects_ambiguous_shapefile_archives(self):
        archive_bytes = io.BytesIO()
        with zipfile.ZipFile(archive_bytes, "w") as archive:
            for base in ("psr", "psr_buffer"):
                for suffix in (".shp", ".shx", ".dbf", ".prj"):
                    archive.writestr(base + suffix, b"x")
        archive_bytes.seek(0)
        with zipfile.ZipFile(archive_bytes) as archive:
            with self.assertRaisesRegex(ValueError, "exactly one"):
                safe_shapefile_members(archive)

    def test_lroc_features_transform_to_pgda_crs(self):
        source = CRS.from_proj4(
            "+proj=stere +lat_0=-90 +lat_ts=-90 +lon_0=0 "
            "+R=1737400 +units=m +no_defs +type=crs"
        )
        source_geometry = box(-1000, -1000, 1000, 1000)
        rows, repaired, invalid = transform_lroc_features(
            [({"ID": "A", "area": 4.0}, source_geometry)],
            source,
            self.target_crs,
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(repaired, 0)
        self.assertEqual(invalid, 0)
        self.assertTrue(rows[0]["geometry"].is_valid)
        self.assertEqual(rows[0]["attributes"]["ID"], "A")

    def test_cross_product_union_and_jaccard_are_computed_without_double_counting(self):
        aoi = box(0, 0, 10000, 10000)
        pgda_first = box(1000, 1000, 6000, 6000)
        pgda_second = box(5000, 1000, 8000, 6000)
        lroc_geometry = box(4000, 4000, 9000, 9000)
        features = [{
            "source_feature_index_1_based": 1,
            "attributes": {"PSR_ID": "LROC-1", "AREA_KM2": 25},
            "geometry": lroc_geometry,
            "repaired": False,
        }]
        report = polygon_comparison(aoi, [pgda_first, pgda_second], features)
        self.assertEqual(report["lroc_intersecting_feature_count"], 1)
        self.assertEqual(report["lroc_features_overlapping_pgda_union_count"], 1)
        self.assertGreater(report["pgda_lroc_union_intersection_area_projected_map_plane_km2"], 0)
        self.assertGreater(report["pgda_lroc_union_jaccard_iou"], 0)
        self.assertLessEqual(report["pgda_lroc_union_jaccard_iou"], 1)
        self.assertEqual(report["lroc_feature_details"][0]["source_id"], "LROC-1")

    def test_atlas_centroid_is_reported_as_a_point_not_a_polygon_intersection(self):
        target = self.target_crs
        geographic = target.geodetic_crs
        from pyproj import Transformer
        from shapely.geometry import Point
        forward = Transformer.from_crs(geographic, target, always_xy=True)
        cx, cy = forward.transform(188.13, -89.7668)
        aoi = box(cx - 14800, cy - 14800, cx + 14800, cy + 14800)
        result = build_atlas_centroid_reference(target, aoi)
        self.assertEqual(result["psr_id"], "SP_896450_1282030")
        self.assertTrue(result["centroid_inside_aoi"])
        self.assertIn("not polygon intersection", result["geometry_warning"])
        self.assertEqual(result["data_quality_code"], 1)
        self.assertEqual(result["coverage_pct"], 65)


if __name__ == "__main__":
    unittest.main()
