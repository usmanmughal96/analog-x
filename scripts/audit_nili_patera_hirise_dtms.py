#!/usr/bin/env python3
"""Audit attached PDS labels for additional Nili Patera HiRISE DTM footprints.

Only the first 1 MiB of each PDS .IMG is streamed. Raster payloads are not
downloaded or decoded by this footprint-only audit.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/validation/nili_patera_hirise_dtm_catalog_audit.json"
MAX_LABEL_BYTES = 1_048_576

# Nili Patera DTM catalogue entries not already processed in the local DTM study.
PRODUCTS = (
    {
        "product_id": "DTEED_013582_1895_020940_1895_A01",
        "title": "Mound on Nili Patera floor",
        "catalogue_center_latitude_deg": 9.1,
        "catalogue_center_longitude_east_deg": 67.3,
        "catalogue_created_on": "2012-06-01",
        "url": (
            "https://www.uahirise.org/PDS/DTM/ESP/ORB_013500_013599/"
            "ESP_013582_1895_ESP_020940_1895/"
            "DTEED_013582_1895_020940_1895_A01.IMG"
        ),
    },
    {
        "product_id": "DTEEC_043779_1890_043423_1890_A01",
        "title": "Nili Patera",
        "catalogue_center_latitude_deg": 8.7,
        "catalogue_center_longitude_east_deg": 67.3,
        "catalogue_created_on": "2018-05-09",
        "url": (
            "https://www.uahirise.org/PDS/DTM/ESP/ORB_043700_043799/"
            "ESP_043779_1890_ESP_043423_1890/"
            "DTEEC_043779_1890_043423_1890_A01.IMG"
        ),
    },
    {
        "product_id": "DTEEC_050438_1890_051071_1890_A01",
        "title": "Nili Patera monitoring",
        "catalogue_center_latitude_deg": 8.7,
        "catalogue_center_longitude_east_deg": 67.3,
        "catalogue_created_on": "2018-05-09",
        "url": (
            "https://www.uahirise.org/PDS/DTM/ESP/ORB_050400_050499/"
            "ESP_050438_1890_ESP_051071_1890/"
            "DTEEC_050438_1890_051071_1890_A01.IMG"
        ),
    },
)

# Original MOLA comparison window from data/terrain/terrain_comparison.json.
MOLA_AOI = {
    "west_longitude_east_deg": 66.74385693018546,
    "east_longitude_east_deg": 67.25614306981454,
    "south_latitude_deg": 8.646940927128272,
    "north_latitude_deg": 9.153059072871729,
}


def parse_pds3_label_text(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.split("/*", 1)[0].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().upper()
        if key and not key.startswith(("OBJECT", "END_OBJECT", "GROUP", "END_GROUP")):
            values[key] = value.strip().strip('"').strip()
    return values


def parse_pds3_number(value: str | None) -> float | None:
    if value is None:
        return None
    match = re.match(r"\s*([-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?)", value)
    return float(match.group(1)) if match else None


def extract_attached_label(prefix: bytes) -> tuple[str, dict[str, str]]:
    marker = re.search(rb"(?m)^END\s*(?:\r?\n|$)", prefix)
    if marker is None:
        raise ValueError("Attached PDS3 label terminator END not found in first MiB")
    label_text = prefix[: marker.end()].decode("ascii", errors="strict")
    return label_text, parse_pds3_label_text(label_text)


def read_label_prefix(url: str, session: requests.Session) -> tuple[str, dict[str, str], dict[str, Any]]:
    response = session.get(
        url,
        headers={
            "Range": f"bytes=0-{MAX_LABEL_BYTES - 1}",
            "Accept-Encoding": "identity",
        },
        stream=True,
        timeout=(30, 90),
    )
    try:
        if response.status_code not in (200, 206):
            response.raise_for_status()
            raise RuntimeError(f"Unexpected HTTP status {response.status_code} for {url}")
        prefix = bytearray()
        terminated = False
        for chunk in response.iter_content(chunk_size=65536):
            if not chunk:
                continue
            remaining = MAX_LABEL_BYTES - len(prefix)
            prefix.extend(chunk[:remaining])
            if re.search(rb"(?m)^END\s*(?:\r?\n|$)", prefix):
                terminated = True
                break
            if len(prefix) >= MAX_LABEL_BYTES:
                break
        if not terminated:
            raise ValueError(f"No complete PDS3 END label found within first MiB: {url}")
        label_text, label = extract_attached_label(bytes(prefix))
        metadata = {
            "http_status": response.status_code,
            "content_length_header": response.headers.get("Content-Length"),
            "content_range_header": response.headers.get("Content-Range"),
            "label_prefix_bytes_read": len(prefix),
            "label_bytes_through_end": len(label_text.encode("ascii")),
            "label_sha256": hashlib.sha256(label_text.encode("ascii")).hexdigest(),
            "range_request_honoured": response.status_code == 206,
        }
        return label_text, label, metadata
    finally:
        response.close()


def required_number(label: dict[str, str], key: str) -> float:
    value = parse_pds3_number(label.get(key))
    if value is None:
        raise ValueError(f"Required PDS label coordinate is missing or invalid: {key}")
    return value


def label_footprint(label: dict[str, str]) -> dict[str, Any]:
    min_lat = required_number(label, "MINIMUM_LATITUDE")
    max_lat = required_number(label, "MAXIMUM_LATITUDE")
    west_lon = required_number(label, "WESTERNMOST_LONGITUDE") % 360.0
    east_lon = required_number(label, "EASTERNMOST_LONGITUDE") % 360.0
    if min_lat >= max_lat:
        raise ValueError("PDS label latitude bounds are not ordered")
    if west_lon >= east_lon:
        raise ValueError(
            "PDS longitude bounds wrap 0/360 or are not ordered; this audit "
            "does not silently reinterpret wrapped longitudes"
        )
    return {
        "west_longitude_east_deg": west_lon,
        "east_longitude_east_deg": east_lon,
        "south_latitude_deg": min_lat,
        "north_latitude_deg": max_lat,
    }


def rectangular_intersection(
    footprint: dict[str, Any],
    aoi: dict[str, Any] = MOLA_AOI,
) -> dict[str, Any]:
    west = max(footprint["west_longitude_east_deg"], aoi["west_longitude_east_deg"])
    east = min(footprint["east_longitude_east_deg"], aoi["east_longitude_east_deg"])
    south = max(footprint["south_latitude_deg"], aoi["south_latitude_deg"])
    north = min(footprint["north_latitude_deg"], aoi["north_latitude_deg"])
    intersects = west < east and south < north
    return {
        "positive_area_bbox_intersection": intersects,
        "intersection_bbox_deg": (
            {
                "west_longitude_east_deg": west,
                "east_longitude_east_deg": east,
                "south_latitude_deg": south,
                "north_latitude_deg": north,
            }
            if intersects
            else None
        ),
        "interpretation": (
            "PDS label rectangular footprint bounds overlap the original MOLA "
            "AOI; this is a footprint screen, not raster-valid-data coverage."
            if intersects
            else
            "PDS label rectangular footprint bounds do not overlap the original "
            "MOLA AOI; no raster processing for this AOI is warranted from this product."
        ),
    }


def audit_product(product: dict[str, Any], session: requests.Session) -> dict[str, Any]:
    _, label, transfer = read_label_prefix(product["url"], session)
    observed_id = label.get("PRODUCT_ID") or label.get("FILE_NAME")
    if observed_id and observed_id.upper() != product["product_id"].upper():
        raise ValueError(
            f"Product identity mismatch: expected {product['product_id']}, "
            f"label reports {observed_id}"
        )
    lines = int(required_number(label, "LINES"))
    samples = int(required_number(label, "LINE_SAMPLES"))
    footprint = label_footprint(label)
    return {
        **product,
        "label_product_id": observed_id,
        "pds_label": {
            "lines": lines,
            "line_samples": samples,
            "map_projection_type": label.get("MAP_PROJECTION_TYPE"),
            "map_resolution": label.get("MAP_RESOLUTION"),
            "map_scale": label.get("MAP_SCALE"),
            "minimum_latitude_deg": footprint["south_latitude_deg"],
            "maximum_latitude_deg": footprint["north_latitude_deg"],
            "westernmost_longitude_east_deg": footprint["west_longitude_east_deg"],
            "easternmost_longitude_east_deg": footprint["east_longitude_east_deg"],
        },
        "footprint": footprint,
        "original_mola_aoi_intersection": rectangular_intersection(footprint),
        "label_transfer": transfer,
        "raster_payload_downloaded": False,
        "raster_pixels_processed": False,
    }


def build_report(session: requests.Session | None = None) -> dict[str, Any]:
    owned_session = session is None
    session = session or requests.Session()
    try:
        products = [audit_product(product, session) for product in PRODUCTS]
    finally:
        if owned_session:
            session.close()
    overlap = [p for p in products if p["original_mola_aoi_intersection"]["positive_area_bbox_intersection"]]
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "purpose": (
            "Audit exact attached PDS3 label footprints of additional catalogue-listed "
            "Nili Patera HiRISE DTM products against the original MOLA comparison AOI."
        ),
        "original_mola_aoi": MOLA_AOI,
        "catalogue_inventory_note": (
            "The HiRISE public catalogue lists these Nili Patera DTM products. The "
            "catalogue centre coordinates are rounded and are not used as footprint bounds."
        ),
        "products_audited": len(products),
        "products_with_positive_area_bbox_overlap": len(overlap),
        "products": products,
        "limitations": [
            "This reads only the embedded PDS3 label prefix; raster payloads are not downloaded or decoded.",
            "A rectangular label-footprint intersection does not guarantee valid stereo correlation or complete raster coverage inside the AOI.",
            "A product with no AOI overlap cannot validate the original MOLA comparison window, but may remain useful as a separate local study.",
            "For an intersecting product, a separate raster-validity, nodata, co-registration and MOLA-count-support assessment is still required.",
            "No rover suitability or safety conclusion follows from a DTM footprint match.",
        ],
    }


def main() -> None:
    report = build_report()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUT.relative_to(ROOT)),
        "products_audited": report["products_audited"],
        "products_with_positive_area_bbox_overlap": report["products_with_positive_area_bbox_overlap"],
        "statuses": [
            {
                "product_id": p["product_id"],
                "intersects_original_mola_aoi": p["original_mola_aoi_intersection"]["positive_area_bbox_intersection"],
            }
            for p in report["products"]
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
