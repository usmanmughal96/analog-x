#!/usr/bin/env python3
"""Intersect LROC's companion South Pole PSR shapefile with the Shackleton AOI.

This is an independent LROC mosaic companion digitization, not the PGDA
506k-feature vector source and not an ice-detection product. The source
describes polygons >5 km², 80°S–90°S, with 60–120 m polar-DTM horizon support.
Only a compact comparison report is committed; the original ZIP is CI-cached.
"""
from __future__ import annotations

import hashlib
import json
import math
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
import shapefile
from pyproj import CRS, Transformer
from shapely.affinity import scale, translate
from shapely.geometry import box, shape
from shapely.ops import transform as transform_geometry, unary_union

ROOT = Path(__file__).resolve().parents[1]
PGDA_REPORT = ROOT / "data/moon/lola_psr_site_overlap.json"
OUTPUT = ROOT / "data/moon/lroc_psr_mosaic_site_overlap.json"
SOURCE_PAGE = "https://data.lroc.im-ldi.com/lroc/view_rdr/NAC_POLE_PSR_SOUTH"
ZIP_URL = (
    "https://pds.lroc.im-ldi.com/data/LRO-L-LROC-5-RDR-V1.0/LROLRC_2001/"
    "EXTRAS/BROWSE/NAC_POLE/NAC_POLE_PSR_SOUTH/NAC_POLE_PSR_SOUTH.ZIP"
)
MAX_ZIP_BYTES = 20_000_000
MOON_RADIUS_M = 1_737_400.0
ATLAS_REFERENCE = {
    "psr_id": "SP_896450_1282030",
    "url": "https://lroc.im-ldi.com/atlases/psr/SP_896450_1282030",
    "lunar_feature": "Shackleton Crater",
    "centroid_latitude_planetocentric_deg": -89.645,
    "centroid_longitude_east_deg": 128.203,
    "catalogue_area_km2": 233.698,
    "catalogue_perimeter_km": 70.320,
    "pixel_scale_range_m_per_pixel": [20, 20],
    "coverage_pct": 65,
    "data_quality_code": 1,
    "feature_of_interest": (
        "2012-258 (M1102304370R): 129.549, -89.632 (S803 L1622) - "
        "central peak on crater floor"
    ),
    "interpretation_limit": (
        "This is an Atlas catalogue centroid and metadata record. The Atlas record "
        "is not treated as a polygon boundary or as proof of geometric intersection."
    ),
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download_zip(session: requests.Session, destination: Path) -> dict[str, Any]:
    digest = hashlib.sha256()
    total = 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    temporary.unlink(missing_ok=True)
    with session.get(ZIP_URL, stream=True, timeout=(30, 180)) as response:
        response.raise_for_status()
        with temporary.open("wb") as stream:
            for chunk in response.iter_content(1024 * 1024):
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_ZIP_BYTES:
                    raise ValueError(f"LROC PSR ZIP exceeded {MAX_ZIP_BYTES} byte safety limit")
                digest.update(chunk)
                stream.write(chunk)
    if total < 1000:
        temporary.unlink(missing_ok=True)
        raise ValueError("LROC PSR companion ZIP is unexpectedly small")
    temporary.replace(destination)
    return {
        "url": ZIP_URL,
        "source_page": SOURCE_PAGE,
        "file_size_bytes": total,
        "sha256": digest.hexdigest(),
    }


def safe_shapefile_members(archive: zipfile.ZipFile) -> tuple[str, dict[str, str]]:
    """Find one coherent .shp/.shx/.dbf/.prj group; reject ambiguous archives."""
    files = [name for name in archive.namelist() if not name.endswith("/")]
    shp_names = [name for name in files if name.lower().endswith(".shp")]
    if len(shp_names) != 1:
        raise ValueError(f"Expected exactly one .shp file in LROC ZIP, found {len(shp_names)}")
    shp_name = shp_names[0]
    stem = shp_name[:-4].lower()
    same_dir = shp_name.rsplit("/", 1)[0] + "/" if "/" in shp_name else ""
    members = {}
    for extension in (".shp", ".shx", ".dbf", ".prj"):
        candidates = [
            name for name in files
            if (name.rsplit("/", 1)[0] + "/" if "/" in name else "") == same_dir
            and name[:-4].lower() == stem
            and name.lower().endswith(extension)
        ]
        if len(candidates) != 1:
            raise ValueError(f"Expected one {extension} companion for {shp_name}, found {len(candidates)}")
        members[extension] = candidates[0]
    return shp_name, members


def read_shapefile_from_zip(zip_path: Path, workdir: Path) -> tuple[shapefile.Reader, dict[str, Any]]:
    with zipfile.ZipFile(zip_path) as archive:
        shp_name, members = safe_shapefile_members(archive)
        sidecar_info = {}
        paths = {}
        for extension, member in members.items():
            data = archive.read(member)
            filename = Path(member).name
            destination = workdir / filename
            destination.write_bytes(data)
            paths[extension] = destination
            sidecar_info[extension] = {
                "archive_member": member,
                "file_size_bytes": len(data),
                "sha256": sha256_bytes(data),
            }
    reader = shapefile.Reader(
        shp=str(paths[".shp"]),
        shx=str(paths[".shx"]),
        dbf=str(paths[".dbf"]),
        encoding="latin1",
    )
    fields = [item[0] for item in reader.fields[1:]]
    prj_text = paths[".prj"].read_text(encoding="utf-8").strip()
    if not prj_text:
        reader.close()
        raise ValueError("LROC companion shapefile PRJ file is empty")
    source_crs = CRS.from_wkt(prj_text)
    if not source_crs.is_projected:
        reader.close()
        raise ValueError("LROC companion PSR shapefile CRS must be projected")
    if not source_crs.geodetic_crs or not math.isclose(
        source_crs.geodetic_crs.ellipsoid.semi_major_metre,
        MOON_RADIUS_M,
        rel_tol=0,
        abs_tol=2.0,
    ):
        reader.close()
        raise ValueError("LROC companion PSR shapefile has an unexpected lunar radius/datum")
    return reader, {
        "shapefile_name": shp_name,
        "fields": fields,
        "source_crs_wkt": source_crs.to_wkt(),
        "source_crs_name": source_crs.name,
        "source_crs_method": source_crs.coordinate_operation.method_name,
        "source_geodetic_crs": source_crs.geodetic_crs.name,
        "source_semi_major_radius_m": source_crs.geodetic_crs.ellipsoid.semi_major_metre,
        "sidecars": sidecar_info,
        "source_crs": source_crs,
    }


def transform_lroc_features(
    records,
    source_crs: CRS,
    target_crs: CRS,
):
    transformer = Transformer.from_crs(source_crs, target_crs, always_xy=True)
    features = []
    repairs = 0
    invalid_after = 0
    for index, (attrs, geom) in enumerate(records, start=1):
        if geom is None or geom.is_empty:
            invalid_after += 1
            continue
        projected = transform_geometry(transformer.transform, geom)
        valid_before = projected.is_valid
        if not valid_before:
            projected = projected.buffer(0)
            repairs += 1
        if projected.is_empty or not projected.is_valid:
            invalid_after += 1
            continue
        features.append({
            "source_feature_index_1_based": index,
            "attributes": attrs,
            "geometry": projected,
            "repaired": not valid_before,
        })
    return features, repairs, invalid_after


def json_safe(value: Any) -> Any:
    """Convert DBF attribute values into strict JSON-safe primitives."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def build_feature_id(attributes: dict[str, Any], index: int) -> str:
    lowered = {str(k).lower(): v for k, v in attributes.items()}
    for field in ("psr_id", "id", "objectid", "fid", "gid", "name"):
        value = lowered.get(field)
        if value not in (None, ""):
            return str(value).strip()
    return f"lroc-feature-{index}"


def polygon_comparison(
    aoi,
    pgda_clipped_geometries: list,
    lroc_features: list[dict[str, Any]],
) -> dict[str, Any]:
    pgda_union = unary_union(pgda_clipped_geometries) if pgda_clipped_geometries else None
    lroc_clipped = []
    feature_rows = []
    intersecting_count = 0
    positive_overlap_count = 0
    lroc_pgda_matches = 0
    for feature in lroc_features:
        geom = feature["geometry"]
        intersects_aoi = bool(geom.intersects(aoi))
        if not intersects_aoi:
            continue
        intersecting_count += 1
        clipped = geom.intersection(aoi)
        if clipped.is_empty or clipped.area <= 0:
            continue
        positive_overlap_count += 1
        lroc_clipped.append(clipped)
        match_area = (
            float(clipped.intersection(pgda_union).area)
            if pgda_union is not None else 0.0
        )
        if match_area > 0:
            lroc_pgda_matches += 1
        attrs = feature["attributes"]
        feature_rows.append({
            "source_feature_index_1_based": feature["source_feature_index_1_based"],
            "source_id": build_feature_id(attrs, feature["source_feature_index_1_based"]),
            "source_attributes": {str(k): json_safe(v) for k, v in attrs.items()},
            "source_geometry_repaired": feature["repaired"],
            "source_polygon_area_projected_map_plane_km2": round(float(geom.area) / 1_000_000.0, 6),
            "clipped_overlap_area_projected_map_plane_km2": round(float(clipped.area) / 1_000_000.0, 6),
            "overlap_with_pgda_union_projected_map_plane_km2": round(match_area / 1_000_000.0, 6),
            "intersects_pgda_union": match_area > 0,
        })
    lroc_union = unary_union(lroc_clipped) if lroc_clipped else None
    pgda_area = float(pgda_union.area) if pgda_union is not None else 0.0
    lroc_area = float(lroc_union.area) if lroc_union is not None else 0.0
    intersection_area = (
        float(pgda_union.intersection(lroc_union).area)
        if pgda_union is not None and lroc_union is not None else 0.0
    )
    pgda_features_overlapping_lroc = 0
    if lroc_union is not None:
        pgda_features_overlapping_lroc = sum(
            1 for geometry in pgda_clipped_geometries
            if not geometry.is_empty and geometry.intersection(lroc_union).area > 0
        )
    union_area = (
        float(pgda_union.union(lroc_union).area)
        if pgda_union is not None and lroc_union is not None
        else pgda_area + lroc_area
    )
    return {
        "lroc_intersecting_feature_count": intersecting_count,
        "lroc_positive_area_intersection_count": positive_overlap_count,
        "lroc_features_overlapping_pgda_union_count": lroc_pgda_matches,
        "pgda_features_overlapping_lroc_union_count": pgda_features_overlapping_lroc,
        "pgda_union_area_projected_map_plane_km2": round(pgda_area / 1_000_000.0, 6),
        "lroc_union_area_projected_map_plane_km2": round(lroc_area / 1_000_000.0, 6),
        "pgda_lroc_union_intersection_area_projected_map_plane_km2": round(intersection_area / 1_000_000.0, 6),
        "pgda_lroc_union_union_area_projected_map_plane_km2": round(union_area / 1_000_000.0, 6),
        "pgda_lroc_union_jaccard_iou": round(intersection_area / union_area, 6) if union_area else None,
        "lroc_feature_details": sorted(
            feature_rows,
            key=lambda row: (-row["overlap_with_pgda_union_projected_map_plane_km2"], row["source_id"]),
        ),
        "interpretation_limit": (
            "The LROC shapefile is a separate image-mosaic companion digitization of PSRs >5 km². "
            "Polygon agreement is cross-product consistency, not independent truth, a field observation "
            "or evidence of water ice. Both products are LOLA-derived and therefore not independent sensors."
        ),
    }


def build_atlas_centroid_reference(target_crs: CRS, aoi) -> dict[str, Any]:
    geographic = target_crs.geodetic_crs
    transformer = Transformer.from_crs(geographic, target_crs, always_xy=True)
    lon = ATLAS_REFERENCE["centroid_longitude_east_deg"]
    lat = ATLAS_REFERENCE["centroid_latitude_planetocentric_deg"]
    x, y = transformer.transform(lon, lat)
    from shapely.geometry import Point
    point = Point(x, y)
    return {
        **ATLAS_REFERENCE,
        "centroid_projected_x_m": round(x, 3),
        "centroid_projected_y_m": round(y, 3),
        "centroid_distance_to_aoi_edge_projected_map_plane_km": round(point.distance(aoi) / 1000.0, 6),
        "centroid_inside_aoi": bool(aoi.covers(point)),
        "geometry_warning": "Atlas record metadata provides a centroid and aggregate area/perimeter, not an ingestible boundary geometry. Centroid inclusion is not polygon intersection.",
    }


def load_pgda_clipped_geometries(pgda: dict, center: tuple[float, float]):
    from shapely.geometry import shape
    geometries = []
    for row in pgda["analysis"]["intersecting_psrs"]:
        clipped = row.get("clipped_geometry_site_relative_km")
        if clipped:
            geom = shape(clipped)
            geom = scale(geom, xfact=1000.0, yfact=1000.0, origin=(0, 0))
            geom = translate(geom, xoff=center[0], yoff=center[1])
            if not geom.is_empty:
                geometries.append(geom)
    if not geometries:
        return []
    return geometries


def update_source_registry(coordinate_extent: dict[str, Any]) -> None:
    registry_path = ROOT / "data/source_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    row = next((item for item in registry.get("sources", []) if item.get("id") == "lroc_psr_atlas"), None)
    if row is None:
        raise ValueError("LROC PSR Atlas source row is missing from source registry")
    row.update({
        "state": "processed",
        "data_type": "LROC South Pole PSR Mosaic companion shapefile, transformed and compared against NASA PGDA LOLA PSR polygons",
        "coverage": (
            "LROC South Pole companion vector layer of mapped PSRs >5 km²; measured transformed polygon-boundary latitude extent "
            f"{coordinate_extent['transformed_polygon_boundary_latitude_min_deg']} to "
            f"{coordinate_extent['transformed_polygon_boundary_latitude_max_deg']}° planetocentric. "
            "The mosaic page's image coverage description is tracked separately."
        ),
        "artifacts": [
            "data/moon/lroc_psr_mosaic_site_overlap.json",
            "data/moon/lola_psr_site_overlap.json"
        ],
        "url": SOURCE_PAGE,
        "limitations": [
            "Companion shapefile is digitized from LROC PSR mosaic imagery and includes polygons larger than 5 km²; it is a distinct product from the full PGDA 506,349-feature vector inventory.",
            "The page reports horizon support from polar DTMs at 60–120 m/pixel; it is not a 10 m or 20 m native PSR boundary product.",
            "Both the LROC companion and PGDA source are LOLA/horizon-derived, so their comparison is cross-product consistency, not independent sensor ground truth.",
            "The shapefile geometry is not evidence of water ice, resource abundance or accessibility, nor a mission-date illumination forecast or rover-safety clearance."
        ]
    })
    registry_path.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    pgda = json.loads(PGDA_REPORT.read_text(encoding="utf-8"))
    target_crs = CRS.from_wkt(pgda["source"]["crs_wkt"])
    bounds = pgda["study_window"]["bounds_projected_m"]
    aoi = box(*bounds)
    center = tuple(pgda["study_window"]["center_projected_m"])
    pgda_clipped_geometries = load_pgda_clipped_geometries(pgda, center)
    if not pgda_clipped_geometries:
        raise ValueError("PGDA report does not contain clipped Shackleton polygon geometry")

    session = requests.Session()
    session.headers.update({"User-Agent": "ANALOG-X/1.2 (LROC PSR companion shapefile research)"})
    with tempfile.TemporaryDirectory(prefix="analogx-lroc-psr-") as folder:
        workdir = Path(folder)
        zip_path = workdir / "NAC_POLE_PSR_SOUTH.ZIP"
        zip_provenance = download_zip(session, zip_path)
        reader, shapefile_metadata = read_shapefile_from_zip(zip_path, workdir)
        lroc_source_crs = shapefile_metadata.pop("source_crs")
        lroc_records = []
        for shape_record in reader.iterShapeRecords():
            attrs = shape_record.record.as_dict()
            geom = (
                shape(shape_record.shape.__geo_interface__)
                if getattr(shape_record.shape, "points", None)
                else None
            )
            lroc_records.append((attrs, geom))
        reader.close()
        source_count = len(lroc_records)
        features, repair_count, invalid_count = transform_lroc_features(
            lroc_records, lroc_source_crs, target_crs
        )
        to_geographic = Transformer.from_crs(target_crs, target_crs.geodetic_crs, always_xy=True)
        source_latitudes = []
        source_longitudes = []
        for feature in features:
            attrs = {str(k).lower(): v for k, v in feature["attributes"].items()}
            try:
                if attrs.get("latitude") not in (None, ""):
                    source_latitudes.append(float(attrs["latitude"]))
                if attrs.get("longitude") not in (None, ""):
                    source_longitudes.append(float(attrs["longitude"]) % 360.0)
            except (TypeError, ValueError):
                pass
        boundary_lat_min = float("inf")
        boundary_lat_max = float("-inf")
        for feature in features:
            geographic_geometry = transform_geometry(to_geographic.transform, feature["geometry"])
            if not geographic_geometry.is_empty:
                boundary_lat_min = min(boundary_lat_min, float(geographic_geometry.bounds[1]))
                boundary_lat_max = max(boundary_lat_max, float(geographic_geometry.bounds[3]))
        coordinate_extent = {
            "feature_centroid_latitude_min_deg": round(min(source_latitudes), 6) if source_latitudes else None,
            "feature_centroid_latitude_max_deg": round(max(source_latitudes), 6) if source_latitudes else None,
            "feature_centroid_longitude_min_east_deg_0_360": round(min(source_longitudes), 6) if source_longitudes else None,
            "feature_centroid_longitude_max_east_deg_0_360": round(max(source_longitudes), 6) if source_longitudes else None,
            "transformed_polygon_boundary_latitude_min_deg": round(boundary_lat_min, 6) if math.isfinite(boundary_lat_min) else None,
            "transformed_polygon_boundary_latitude_max_deg": round(boundary_lat_max, 6) if math.isfinite(boundary_lat_max) else None,
            "note": "These extents are measured from the 653 downloaded vector features; they are not inferred from the mosaic image-coverage text.",
        }
        comparison = polygon_comparison(aoi, pgda_clipped_geometries, features)
        atlas = build_atlas_centroid_reference(target_crs, aoi)

    output = {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "processed_lroc_companion_psr_geometry_crosscheck",
        "study_window": {
            "site": pgda["site"],
            "bounds_projected_m_in_pgda_crs": [round(float(v), 3) for v in bounds],
            "area_projected_map_plane_km2": round(aoi.area / 1_000_000.0, 6),
            "target_crs_wkt": target_crs.to_wkt(),
            "note": "Exact same analyst-defined AOI and target CRS as data/moon/lola_psr_site_overlap.json.",
        },
        "source": {
            "product": "LROC NAC_POLE_PSR_SOUTH companion LOLA South Pole PSR Shapefile",
            "provider": "NASA LRO Camera / Arizona State University LROC Science Operations Center",
            "source_page": SOURCE_PAGE,
            "zip": zip_provenance,
            "shapefile": shapefile_metadata,
            "source_feature_count": source_count,
            "source_feature_coordinate_extent": coordinate_extent,
            "valid_reprojected_geometry_count": len(features),
            "geometry_repair_count": repair_count,
            "invalid_or_empty_geometry_count": invalid_count,
            "published_scope": {
                "minimum_polygon_area_km2": 5.0,
                "support": "LOLA-derived horizon analysis from polar DTMs; the source page describes 60 m/pixel support at 82°S–90°S and 120 m/pixel support at 81°S–82°S; full vector feature extent is measured separately above",
                "product_filename": "LOLA_PSR_75S_120M_82S_060M_5KM2_FINAL.shp",
                "mosaic_image_coverage_description": "The 10 m/pixel PSR mosaic page describes its imagery coverage as 80°S to the pole; this must not be substituted for the vector shapefile's measured geometry extent.",
                "digitization": "Companion shapefile digitized from LROC South Pole PSR Mosaic images.",
            },
        },
        "lroc_atlas_reference": atlas,
        "lroc_vs_pgda_geometry_comparison": comparison,
        "interpretation": [
            "This is an independent product-level cross-check of two separate LOLA-derived PSR vector products, not independent sensor validation; both rely on LOLA topography/horizon information.",
            "PGDA LPSR_80S_20MPP_ADJ is the full 506,349-feature mapped inventory; the LROC companion shapefile is a separate image-mosaic digitization of mapped PSRs larger than 5 km².",
            "Differences can arise from source DTM resolution (LROC companion: 60–120 m), image digitization, polygon generalization, size thresholds, CRS transformations, AOI clipping and boundary definitions.",
            "The LROC Atlas Shackleton record SP_896450_1282030 is included as catalogue metadata. Its centroid can be tested against the AOI, but its catalogue area is not used as a boundary polygon.",
            "Neither layer detects water ice, estimates resource abundance or accessibility, or certifies future illumination, a landing site or rover route.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": output["status"],
        "source_features": source_count,
        "valid_reprojected_features": len(features),
        "lroc_aoi_intersections": comparison["lroc_positive_area_intersection_count"],
        "pgda_polygons_overlapping_lroc": comparison["pgda_features_overlapping_lroc_union_count"],
        "pgda_lroc_iou": comparison["pgda_lroc_union_jaccard_iou"],
        "atlas_centroid_inside_aoi": atlas["centroid_inside_aoi"],
    }, indent=2))


if __name__ == "__main__":
    main()
