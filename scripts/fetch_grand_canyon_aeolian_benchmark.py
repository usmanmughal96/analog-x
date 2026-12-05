#!/usr/bin/env python3
"""Download a narrowly allowlisted set of 2026 USGS Grand Canyon aeolian files for review.

The 58-site environmental CSV and the 24-site tabular/polygon archives are fetched
with source identity, CC0, byte-count and SHA-256 checks. The 449 MB raster archive
is deliberately excluded. No labels or analogue verdicts are created.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlparse

import requests
import shapefile
from pyproj import CRS
from shapely import make_valid
from shapely.geometry import shape as shapely_shape
from shapely.validation import explain_validity
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

MAX_FILE_BYTES = 15 * 1024 * 1024
MAX_TOTAL_BYTES = 15 * 1024 * 1024
MAX_ZIP_ENTRIES = 2000
MAX_ZIP_UNCOMPRESSED_BYTES = 250 * 1024 * 1024
ALLOWED_HOST_SUFFIXES = (".sciencebase.gov", ".usgs.gov")
USER_AGENT = "ANALOG-X/1.0 (USGS Grand Canyon aeolian data integrity review)"

SOURCES: list[dict[str, Any]] = [
    {
        "source_id": "usgs_grand_canyon_58_sbd_environmental_2026",
        "item_id": "6a8de9511ba49bbf954e505e",
        "expected_title": "Environmental data at source-bordering aeolian dunefields in the Grand Canyon Dune Atlas",
        "doi": "10.5066/P14VEMDV",
        "expected_files": [
            "GC_Dune_Atlas_Environmental_Variables.csv",
            "Metadata_EnvironmentalAttributesForSBDs.xml",
        ],
        "role": "58-row environmental predictor table for source-bordering aeolian dunefields",
        "official_landing_page": "https://www.usgs.gov/data/environmental-data-source-bordering-aeolian-dunefields-grand-canyon-dune-atlas",
    },
    {
        "source_id": "usgs_grand_canyon_24_dunefield_change_2026",
        "item_id": "6924db3fd4be022d9b2fdf26",
        "expected_title": "Imagery, topography, and landscape change derived from data collected between 1984 and 2021 for Colorado River-sourced aeolian dunefields within Grand Canyon National Park, Arizona",
        "doi": "10.5066/P133VS88",
        "expected_files": [
            "Tabular_datasets.zip",
            "Shapefile_datasets.zip",
            "FluvialAeolianGeomorph_Metadata.xml",
        ],
        "role": "24-site topographic-change tables and 2021 land-cover polygon archive",
        "official_landing_page": "https://www.usgs.gov/data/imagery-topography-and-landscape-change-derived-data-collected-between-1984-and-2021-colorado",
        "deliberately_excluded_large_files": ["Raster_datasets.zip"],
    },
]


def make_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=4,
        connect=4,
        read=4,
        backoff_factor=0.6,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def allowed_url(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return parsed.scheme == "https" and any(
        host == suffix.lstrip(".") or host.endswith(suffix)
        for suffix in ALLOWED_HOST_SUFFIXES
    )


def select_source_item(discovery: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    item = next(
        (row for row in discovery.get("items", []) if isinstance(row, dict) and row.get("item_id") == source["item_id"]),
        None,
    )
    if item is None:
        raise ValueError(f"Required ScienceBase item missing: {source['item_id']}")
    if item.get("title") != source["expected_title"]:
        raise ValueError(f"ScienceBase title mismatch for {source['source_id']}")
    if item.get("item_detail_status") != "retrieved":
        raise ValueError(f"Full ScienceBase item details missing for {source['source_id']}")
    if source["doi"].lower() not in str(item.get("citation") or "").lower():
        raise ValueError(f"ScienceBase citation DOI mismatch for {source['source_id']}")
    rights = str(item.get("rights") or "").lower()
    if "creative commons zero" not in rights and "cc0" not in rights:
        raise ValueError(f"CC0 rights evidence missing for {source['source_id']}")
    files = item.get("files")
    if not isinstance(files, list):
        raise ValueError(f"ScienceBase files array missing for {source['source_id']}")
    return item


def select_asset(item: dict[str, Any], filename: str) -> dict[str, Any]:
    matches = [row for row in item["files"] if isinstance(row, dict) and row.get("name") == filename]
    if len(matches) != 1:
        raise ValueError(f"Expected one allowlisted file {filename}; found {len(matches)}")
    row = matches[0]
    url = row.get("url")
    size = row.get("size")
    if not isinstance(url, str) or not allowed_url(url):
        raise ValueError(f"Refusing non-USGS or invalid file URL for {filename}")
    if not isinstance(size, int) or isinstance(size, bool) or size < 1 or size > MAX_FILE_BYTES:
        raise ValueError(f"File size outside approved safety range for {filename}: {size}")
    return {
        "filename": filename,
        "url": url,
        "content_type": str(row.get("content_type") or ""),
        "declared_size_bytes": size,
        "original_metadata": bool(row.get("original_metadata")),
    }


def download_asset(session: requests.Session, asset: dict[str, Any], max_bytes: int) -> tuple[bytes, dict[str, Any]]:
    response = session.get(asset["url"], stream=True, timeout=(20, 120))
    try:
        response.raise_for_status()
        final_url = response.url
        if not allowed_url(final_url):
            raise ValueError(f"Redirect left approved USGS domains: {final_url}")
        header_size = response.headers.get("Content-Length")
        if header_size and int(header_size) > max_bytes:
            raise ValueError(f"HTTP Content-Length exceeds safety cap for {asset['filename']}")
        payload = bytearray()
        for chunk in response.iter_content(chunk_size=65536):
            if chunk:
                payload.extend(chunk)
                if len(payload) > max_bytes:
                    raise ValueError(f"Downloaded asset exceeds safety cap: {asset['filename']}")
        raw = bytes(payload)
        if len(raw) != asset["declared_size_bytes"]:
            raise ValueError(
                f"Byte-count mismatch for {asset['filename']}: {len(raw)} != {asset['declared_size_bytes']}"
            )
        return raw, {
            "url": asset["url"],
            "final_url": final_url,
            "http_status": response.status_code,
            "content_type": response.headers.get("Content-Type"),
            "content_length_header": header_size,
            "bytes_read": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
    finally:
        response.close()


def csv_summary(raw: bytes) -> dict[str, Any]:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV header missing")
    rows = list(reader)
    nonempty = [row for row in rows if any(str(v or "").strip() for v in row.values())]
    headers = [str(h).strip() for h in reader.fieldnames]
    duplicates = sorted({h for h in headers if headers.count(h) > 1})
    return {
        "header": headers,
        "record_count": len(nonempty),
        "empty_rows": len(rows) - len(nonempty),
        "duplicate_headers": duplicates,
        "first_two_records_preview": nonempty[:2],
    }


def safe_zip_inventory(raw: bytes, filename: str) -> dict[str, Any]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        if len(infos) > MAX_ZIP_ENTRIES:
            raise ValueError(f"ZIP contains too many files: {filename}")
        total_uncompressed = sum(info.file_size for info in infos)
        if total_uncompressed > MAX_ZIP_UNCOMPRESSED_BYTES:
            raise ValueError(f"ZIP uncompressed size exceeds cap: {filename}")
        names = []
        shapefile_parts: dict[str, set[str]] = {}
        csv_tables = []
        for info in infos:
            name = info.filename
            path = PurePosixPath(name)
            mode = (info.external_attr >> 16) & 0o170000
            if path.is_absolute() or ".." in path.parts or "\\" in name or mode == 0o120000:
                raise ValueError(f"Unsafe ZIP member path or link: {name}")
            names.append(name)
            suffix = path.suffix.lower()
            if suffix in {".shp", ".shx", ".dbf", ".prj"}:
                shapefile_parts.setdefault(str(path.with_suffix("")), set()).add(suffix)
            if suffix == ".csv":
                raw_csv = archive.read(info)
                csv_tables.append({"member": name, **csv_summary(raw_csv)})
        shapefiles = []
        for stem, parts in sorted(shapefile_parts.items()):
            shapefiles.append({
                "stem": stem,
                "components": sorted(parts),
                "has_shp_shx_dbf": {".shp", ".shx", ".dbf"}.issubset(parts),
                "has_prj": ".prj" in parts,
            })
        return {
            "member_count": len(infos),
            "uncompressed_bytes": total_uncompressed,
            "members": sorted(names),
            "shapefile_groups": shapefiles,
            "csv_tables": csv_tables,
            "interpretation_limit": "Archive member inventory only; polygon topology, CRS semantics and field-label validity require separate review.",
        }


def inspect_asset(raw: bytes, filename: str) -> dict[str, Any]:
    lower = filename.lower()
    if lower.endswith(".csv"):
        return {"kind": "csv", **csv_summary(raw)}
    if lower.endswith(".zip"):
        return {"kind": "zip", **safe_zip_inventory(raw, filename)}
    if lower.endswith(".xml"):
        ET.fromstring(raw)
        return {"kind": "xml", "well_formed": True, "bytes": len(raw)}
    raise ValueError(f"Unexpected allowlisted asset type: {filename}")


def build_report(discovery: dict[str, Any], output_dir: Path, session: requests.Session | None = None) -> dict[str, Any]:
    if discovery.get("search_policy", {}).get("bounded_search") is not True:
        raise ValueError("ScienceBase discovery input is not marked bounded")
    own_session = session is None
    session = session or make_session()
    total_bytes = 0
    source_reports = []
    try:
        for source in SOURCES:
            item = select_source_item(discovery, source)
            source_dir = output_dir / source["source_id"]
            source_dir.mkdir(parents=True, exist_ok=True)
            files = []
            for filename in source["expected_files"]:
                asset = select_asset(item, filename)
                remaining = MAX_TOTAL_BYTES - total_bytes
                if remaining <= 0:
                    raise ValueError("Total source-data safety cap exhausted")
                raw, download = download_asset(session, asset, min(MAX_FILE_BYTES, remaining))
                total_bytes += len(raw)
                (source_dir / filename).write_bytes(raw)
                files.append({
                    **asset,
                    "download": download,
                    "local_path": (Path(source["source_id"]) / filename).as_posix(),
                    "inspection": inspect_asset(raw, filename),
                })
            excluded = []
            for filename in source.get("deliberately_excluded_large_files", []):
                matches = [row for row in item["files"] if isinstance(row, dict) and row.get("name") == filename]
                if matches:
                    excluded.append({"filename": filename, "declared_size_bytes": matches[0].get("size"), "reason": "Large raster archive excluded from this bounded first intake."})
            source_reports.append({
                "source_id": source["source_id"],
                "item_id": source["item_id"],
                "title": source["expected_title"],
                "doi": source["doi"],
                "official_landing_page": source["official_landing_page"],
                "source_citation": item.get("citation"),
                "source_rights": item.get("rights"),
                "source_spatial_metadata": item.get("spatial"),
                "source_contacts": item.get("contacts", []),
                "data_role": source["role"],
                "files_downloaded": len(files),
                "files": files,
                "excluded_files": excluded,
            })
        return {
            "schema_version": "1.0.0",
            "project": "ANALOG-X",
            "status": "downloaded_for_integrity_review_not_scientifically_validated",
            "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "total_files_downloaded": sum(row["files_downloaded"] for row in source_reports),
            "total_bytes_downloaded": total_bytes,
            "sources": source_reports,
            "governance": {
                "external_usgs_research_data": True,
                "benchmark_labels_created": 0,
                "independent_review_labels_created": 0,
                "analogx_physical_field_observations_created": 0,
                "field_study_footprints_verified": 0,
                "candidate_window_intersections_created": 0,
                "earth_mars_transferability_claims_created": 0,
                "rover_suitability_claims_created": 0,
            },
            "interpretation_limits": [
                "The 58-row table is a published site-level environmental dataset, not a project-created sample or independent Mars analogue label set.",
                "The 24-site ZIP archive is inventoried without claiming valid polygon topology or a verified CRS.",
                "The 449 MB raster archive is intentionally excluded from this first intake.",
                "No source field categories are converted into ANALOG-X benchmark labels.",
            ],
        }
    finally:
        if own_session:
            session.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--discovery-json", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    discovery = json.loads(args.discovery_json.read_text(encoding="utf-8"))
    report = build_report(discovery, args.output_dir)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "files_downloaded": report["total_files_downloaded"],
        "bytes_downloaded": report["total_bytes_downloaded"],
        "sources": [{"source_id": s["source_id"], "files": s["files_downloaded"]} for s in report["sources"]],
        "benchmark_labels_created": report["governance"]["benchmark_labels_created"],
    }, indent=2))


if __name__ == "__main__":
    main()
