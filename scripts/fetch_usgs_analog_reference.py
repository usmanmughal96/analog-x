#!/usr/bin/env python3
"""Fetch the public USGS Terrestrial Analog Sites point layer.

The downloader preserves source attributes and converts point coordinates to
WGS84. It treats the layer as a spatial reference inventory, never as labels
for the ANALOG-X score or as field observations.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
LAYER_URL = (
    "https://services.arcgis.com/v01gqwM5QqNysAAi/ArcGIS/rest/services/"
    "Terrestrial_Analog_Sites_for_Planetary_Science/FeatureServer/0"
)
DATA_OUT = ROOT / "data/validation/usgs_terrestrial_analog_sites.geojson"
METADATA_OUT = ROOT / "data/validation/usgs_terrestrial_analog_sites_metadata.json"
DOI = "10.5066/P9J72921"
CATALOG_URL = "https://data.usgs.gov/datacatalog/data/USGS%3A5f88940b82cebb8c13d912ee"
PAGE_SIZE = 500


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "ANALOG-X/1.0 (USGS public terrestrial analog point layer; research use)",
        "Accept": "application/json",
    })
    retry = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=0.75,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def get_json(
    session: requests.Session,
    url: str,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    response = session.get(url, params=params or {"f": "pjson"}, timeout=(15, 60))
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Expected a JSON object from {response.url}")
    if isinstance(payload.get("error"), dict):
        error = payload["error"]
        raise RuntimeError(
            f"ArcGIS error {error.get('code')}: {error.get('message')}"
        )
    return payload


def object_id_field(layer: dict[str, Any]) -> str:
    name = layer.get("objectIdField")
    if isinstance(name, str) and name:
        return name
    for field in layer.get("fields", []):
        if isinstance(field, dict) and field.get("type") == "esriFieldTypeOID":
            name = field.get("name")
            if isinstance(name, str) and name:
                return name
    raise ValueError("ArcGIS layer metadata does not declare an object-ID field")


def chunked(values: list[int], size: int) -> Iterable[list[int]]:
    if size < 1:
        raise ValueError("batch size must be positive")
    for start in range(0, len(values), size):
        yield values[start:start + size]


def _valid_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def to_geojson_feature(
    row: dict[str, Any],
    oid_field: str,
    requested_ids: set[int],
) -> dict[str, Any]:
    attributes = row.get("attributes")
    geometry = row.get("geometry")
    if not isinstance(attributes, dict):
        raise ValueError("ArcGIS feature has no attributes object")
    oid = attributes.get(oid_field)
    if not isinstance(oid, int) or isinstance(oid, bool):
        raise ValueError(f"Feature has invalid {oid_field}: {oid!r}")
    if oid not in requested_ids:
        raise ValueError(f"ArcGIS returned unrequested object ID {oid}")
    if not isinstance(geometry, dict):
        raise ValueError(f"Feature {oid} has null or missing point geometry")
    x, y = geometry.get("x"), geometry.get("y")
    if not _valid_number(x) or not _valid_number(y):
        raise ValueError(f"Feature {oid} has non-finite point coordinates")
    lon, lat = float(x), float(y)
    if not -180 <= lon <= 180 or not -90 <= lat <= 90:
        raise ValueError(
            f"Feature {oid} coordinates are outside WGS84; outSR=4326 may not have been honored"
        )
    return {
        "type": "Feature",
        "id": oid,
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": attributes,
    }


def build_feature_collection(
    rows: list[dict[str, Any]],
    oid_field: str,
    requested_ids: list[int],
) -> dict[str, Any]:
    requested = set(requested_ids)
    if len(requested) != len(requested_ids):
        raise ValueError("Object-ID inventory contains duplicates")
    features = [
        to_geojson_feature(row, oid_field, requested)
        for row in rows
    ]
    observed_ids = [feature["id"] for feature in features]
    if len(observed_ids) != len(set(observed_ids)):
        raise ValueError("Downloaded feature inventory contains duplicate object IDs")
    missing = sorted(requested - set(observed_ids))
    extra = sorted(set(observed_ids) - requested)
    if missing or extra or len(features) != len(requested_ids):
        raise ValueError(
            f"Feature inventory incomplete: requested={len(requested_ids)}, "
            f"received={len(features)}, missing={missing[:10]}, extra={extra[:10]}"
        )
    return {
        "type": "FeatureCollection",
        "name": "USGS Known Terrestrial Analog Sites for Planetary Science",
        "features": features,
    }


def audit_coordinate_attributes(
    features: list[dict[str, Any]],
    *,
    geometry_attribute_tolerance_km: float = 0.1,
) -> dict[str, Any]:
    """Compare geometry coordinates with the layer's separate Lat/Lon attributes."""
    if geometry_attribute_tolerance_km < 0:
        raise ValueError("coordinate tolerance must be non-negative")
    rows = []
    for feature in features:
        props = feature["properties"]
        coords = feature["geometry"]["coordinates"]
        attr_lat, attr_lon = props.get("Lat"), props.get("Lon")
        item = {
            "object_id": feature["id"],
            "name": props.get("Name"),
            "geometry_lon_lat": coords,
            "attribute_lat_lon": [attr_lat, attr_lon],
        }
        if not _valid_number(attr_lat) or not _valid_number(attr_lon):
            item.update({
                "status": "missing_or_invalid_attribute_coordinates",
                "geometry_attribute_distance_km": None,
            })
        else:
            lat1, lon1 = float(coords[1]), float(coords[0])
            lat2, lon2 = float(attr_lat), float(attr_lon)
            if not -90 <= lat2 <= 90 or not -180 <= lon2 <= 180:
                raise ValueError(
                    f"Feature {feature['id']} attribute Lat/Lon are outside WGS84"
                )
            radians = math.radians
            dlat = radians(lat2 - lat1)
            dlon = radians(lon2 - lon1)
            a = (
                math.sin(dlat / 2) ** 2
                + math.cos(radians(lat1)) * math.cos(radians(lat2))
                * math.sin(dlon / 2) ** 2
            )
            distance = 6371.0088 * 2 * math.asin(min(1.0, math.sqrt(a)))
            item["geometry_attribute_distance_km"] = round(distance, 4)
            item["status"] = (
                "consistent_within_tolerance"
                if distance <= geometry_attribute_tolerance_km
                else "coordinate_discrepancy_review_required"
            )
        rows.append(item)

    distances = [
        row["geometry_attribute_distance_km"]
        for row in rows
        if row["geometry_attribute_distance_km"] is not None
    ]
    discrepancies = [
        row for row in rows
        if row["status"] == "coordinate_discrepancy_review_required"
    ]
    return {
        "method": (
            "Great-circle distance between each WGS84 feature geometry and the "
            "source Lat/Lon attributes; 0.1 km is a QA flag threshold, not a "
            "positional-accuracy guarantee."
        ),
        "tolerance_km": geometry_attribute_tolerance_km,
        "features_checked": len(rows),
        "features_with_coordinate_discrepancy": len(discrepancies),
        "maximum_geometry_attribute_distance_km": round(max(distances), 4) if distances else None,
        "features": rows,
        "interpretation": (
            "Discrepancies must be resolved against source metadata or original field "
            "footprints before spatial matching. Do not silently choose one coordinate."
        ),
    }


def fetch_dataset(
    session: requests.Session | None = None,
    *,
    page_size: int = PAGE_SIZE,
) -> tuple[dict[str, Any], dict[str, Any]]:
    if page_size < 1:
        raise ValueError("page_size must be positive")
    owned_session = session is None
    session = session or make_session()
    try:
        layer = get_json(session, LAYER_URL, {"f": "pjson"})
        if layer.get("geometryType") != "esriGeometryPoint":
            raise ValueError(
                f"Expected a point layer, received {layer.get('geometryType')!r}"
            )
        oid_field = object_id_field(layer)
        max_records = layer.get("maxRecordCount")
        if isinstance(max_records, int) and max_records > 0:
            effective_batch = min(page_size, max_records)
        else:
            effective_batch = page_size

        id_payload = get_json(
            session,
            LAYER_URL + "/query",
            {
                "where": "1=1",
                "returnIdsOnly": "true",
                "returnGeometry": "false",
                "f": "json",
            },
        )
        ids = id_payload.get("objectIds")
        if not isinstance(ids, list):
            raise ValueError("ArcGIS returnIdsOnly response omitted objectIds")
        if not all(isinstance(value, int) and not isinstance(value, bool) for value in ids):
            raise ValueError("ArcGIS object-ID inventory contains non-integer values")
        ids = sorted(ids)
        if not ids:
            raise ValueError("USGS analog point layer returned no feature IDs")
        if len(ids) != len(set(ids)):
            raise ValueError("ArcGIS returned duplicate object IDs")

        rows: list[dict[str, Any]] = []
        batch_summaries: list[dict[str, Any]] = []
        for batch_index, batch in enumerate(chunked(ids, effective_batch), start=1):
            payload = get_json(
                session,
                LAYER_URL + "/query",
                {
                    "objectIds": ",".join(str(value) for value in batch),
                    "outFields": "*",
                    "returnGeometry": "true",
                    "outSR": "4326",
                    "f": "json",
                },
            )
            features = payload.get("features")
            if not isinstance(features, list):
                raise ValueError(f"ArcGIS batch {batch_index} omitted features")
            if payload.get("exceededTransferLimit") is True:
                raise RuntimeError(
                    f"ArcGIS batch {batch_index} exceeded transfer limit; lower page size"
                )
            rows.extend(row for row in features if isinstance(row, dict))
            batch_summaries.append({
                "batch": batch_index,
                "requested_object_ids": len(batch),
                "returned_features": len(features),
            })

        collection = build_feature_collection(rows, oid_field, ids)
        properties = [feature["properties"] for feature in collection["features"]]
        field_names = [field.get("name") for field in layer.get("fields", []) if isinstance(field, dict)]
        populated_counts = {
            field: sum(
                1 for attrs in properties
                if attrs.get(field) not in (None, "", " ")
            )
            for field in field_names
        }
        geometry_coords = [
            feature["geometry"]["coordinates"]
            for feature in collection["features"]
        ]
        metadata = {
            "schema_version": "1.0.0",
            "project": "ANALOG-X",
            "source": {
                "publisher": "U.S. Geological Survey, Astrogeology Science Center",
                "title": "Known Terrestrial Analog Sites for Planetary Science",
                "doi": DOI,
                "catalog_url": CATALOG_URL,
                "feature_service_url": LAYER_URL,
                "license": "CC0 1.0 Universal (per USGS catalog record)",
            },
            "fetched_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "download": {
                "status": "complete",
                "geometry_type": layer.get("geometryType"),
                "source_spatial_reference": layer.get("spatialReference"),
                "requested_output_spatial_reference": "EPSG:4326",
                "object_id_field": oid_field,
                "object_id_count": len(ids),
                "feature_count": len(collection["features"]),
                "batch_size": effective_batch,
                "batches": batch_summaries,
                "field_definitions": layer.get("fields", []),
                "field_populated_counts": populated_counts,
                "source_extent": layer.get("extent"),
                "wgs84_extent": {
                    "west": min(point[0] for point in geometry_coords),
                    "south": min(point[1] for point in geometry_coords),
                    "east": max(point[0] for point in geometry_coords),
                    "north": max(point[1] for point in geometry_coords),
                },
                "complete_object_id_coverage": True,
                "source_coordinate_field_crosscheck": audit_coordinate_attributes(
                    collection["features"]
                ),
                "feature_summary": {
                    "analog_type_counts": {
                        str(value): sum(
                            1 for attrs in properties
                            if attrs.get("AnalogType") == value
                        )
                        for value in sorted({
                            attrs.get("AnalogType") for attrs in properties
                            if attrs.get("AnalogType") not in (None, "", " ")
                        })
                    },
                    "analog_body_populated_count": sum(
                        1 for attrs in properties
                        if attrs.get("AnalogBody") not in (None, "", " ")
                    ),
                    "feature_names": [attrs.get("Name") for attrs in properties],
                },
            },
            "interpretation": {
                "role": "External spatial reference inventory for task-specific analog benchmark design",
                "is_analogx_ground_truth": False,
                "is_analogx_field_observation": False,
                "labels_assigned": False,
                "candidate_window_intersections_performed": False,
                "warning": (
                    "The source is a point inventory of named analog contexts, not a "
                    "polygon of field-study footprints or proof that every listed site is "
                    "a positive for every Moon/Mars task. Review attributes, source papers "
                    "and exact study footprints before any candidate intersection or label."
                ),
            },
        }
        return collection, metadata
    finally:
        if owned_session:
            session.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DATA_OUT)
    parser.add_argument("--metadata-output", type=Path, default=METADATA_OUT)
    parser.add_argument("--page-size", type=int, default=PAGE_SIZE)
    args = parser.parse_args()
    collection, metadata = fetch_dataset(page_size=args.page_size)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.metadata_output.parent.mkdir(parents=True, exist_ok=True)
    geojson_text = json.dumps(collection, ensure_ascii=False, allow_nan=False) + "\n"
    args.output.write_text(geojson_text, encoding="utf-8")
    metadata["download"]["geojson_sha256"] = hashlib.sha256(
        geojson_text.encode("utf-8")
    ).hexdigest()
    args.metadata_output.write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": metadata["download"]["status"],
        "source_doi": metadata["source"]["doi"],
        "feature_count": metadata["download"]["feature_count"],
        "object_id_field": metadata["download"]["object_id_field"],
        "fields": [
            field.get("name")
            for field in metadata["download"]["field_definitions"]
        ],
        "field_populated_counts": metadata["download"]["field_populated_counts"],
        "wgs84_extent": metadata["download"]["wgs84_extent"],
        "data_output": str(args.output),
        "metadata_output": str(args.metadata_output),
        "ground_truth_labels_created": False,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
