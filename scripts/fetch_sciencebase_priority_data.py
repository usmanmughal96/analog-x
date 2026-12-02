#!/usr/bin/env python3
"""Fetch a narrow, auditable set of USGS ScienceBase CSV source datasets.

Only exact, pre-reviewed file names from three ScienceBase item IDs are fetched.
No labels, project field observations, or candidate-window matches are created.
Large raster/point-cloud archives and metadata XML payloads are deliberately excluded.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DISCOVERY = ROOT / "data/validation/sciencebase_terrestrial_analog_discovery.json"
DEFAULT_OUTPUT_DIR = ROOT / "data/validation/sciencebase_priority_data"
DEFAULT_REPORT = ROOT / "data/validation/sciencebase_priority_data_inventory.json"

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 5 * 1024 * 1024
ALLOWED_HOST_SUFFIXES = (".sciencebase.gov", ".usgs.gov")
USER_AGENT = "ANALOG-X/1.0 (USGS ScienceBase priority CSV audit; research use)"

# Exact IDs, titles, DOI identifiers, filenames and intended-use boundaries are
# deliberately fixed. This prevents a broad keyword result from becoming a
# download instruction and avoids fetching multi-hundred-MB point-cloud assets.
PRIORITY_SOURCES: list[dict[str, Any]] = [
    {
        "source_id": "usgs_paad_2023",
        "item_id": "64d418c3d34ef477cf3ced10",
        "expected_title": "PAAD: The Planetary Aeolian Analog Database",
        "doi": "10.5066/P9IFVZEX",
        "expected_filenames": [
            "Planetary Aeolian Analog Database_core attributes.csv",
        ],
        "expected_records": 45,
        "data_role": "published terrestrial dune-field analog context inventory",
        "intended_use": (
            "Prepare task-specific aeolian-process reference cases and inspect site "
            "attributes; do not use catalogue points as field-study polygons or automatic labels."
        ),
        "official_usgs_landing_page": "https://www.usgs.gov/data/paad-planetary-aeolian-analog-database",
        "official_license": "CC0 1.0 Universal",
        "rights_note": "USGS landing page explicitly marks this release CC0 1.0 Universal.",
        "allowed_for_repository_redistribution": True,
    },
    {
        "source_id": "usgs_colorado_plateau_aeolian_flux_2023",
        "item_id": "638f657dd34ed907bf7cb46f",
        "expected_title": "Aeolian mass flux data for the Colorado Plateau",
        "doi": "10.5066/P9ZQNFMZ",
        "expected_filenames": [
            "Flux_Data.csv",
            "Plots_Data.csv",
        ],
        "expected_records": None,
        "data_role": "published field-sampler aeolian sediment mass/flux observations",
        "intended_use": (
            "Inspect measured wind-driven sediment flux, sampler metadata, dates and "
            "site coordinates for an Earth aeolian process reference; not Mars ground truth."
        ),
        "official_usgs_landing_page": "https://www.usgs.gov/data/aeolian-mass-flux-data-colorado-plateau",
        "official_license": "CC0 1.0 Universal",
        "rights_note": (
            "The ScienceBase item requests author contact for intended use and interpretation; "
            "the official USGS data-release page separately marks the release CC0 1.0 Universal. "
            "Publish with attribution while retaining the contact request as an interpretation advisory."
        ),
        "allowed_for_repository_redistribution": True,
    },
    {
        "source_id": "usgs_lees_ferry_aeolian_threshold_velocity_2022",
        "item_id": "634d6e85d34e47431c14d371",
        "expected_title": "Threshold friction velocities for aeolian transport of river-sourced sand, with related moisture content, grain size, topographic, and wind data from Lees Ferry, Arizona",
        "doi": "10.5066/P91WBUYO",
        "expected_filenames": [
            "AeolianThresholdFrictionVelocity_Related_Data.csv",
            "Moisture_Transect_Data.csv",
            "Wind_Data.csv",
        ],
        "expected_records": None,
        "data_role": "Observed and theoretical aeolian threshold friction velocities with sand grain-size, sediment moisture, roughness and wind measurements",
        "intended_use": (
            "Inspect task-relevant field data for wind-driven sediment initiation, moisture effects "
            "and grain-size controls; this is a Colorado River sandbar/dune field study, not Mars "
            "ground truth or an ANALOG-X candidate observation."
        ),
        "official_usgs_landing_page": "https://www.usgs.gov/data/threshold-friction-velocities-aeolian-transport-river-sourced-sand-related-moisture-content",
        "official_license": "CC0 1.0 Universal",
        "rights_note": (
            "The ScienceBase item requests author contact for intended use and interpretation; "
            "the official USGS data-release page separately marks the release CC0 1.0 Universal. "
            "Publish with attribution while retaining the contact request as an interpretation advisory."
        ),
        "allowed_for_repository_redistribution": True,
    },
    {
        "source_id": "usgs_lees_ferry_dune_topographic_change_2024",
        "item_id": "658efe37d34e3265ab14d2c1",
        "expected_title": "Aerial imagery analysis and topographic change detection (digital surface models), field observations and topographic change (terrestrial lidar surveys), and 4-minute wind speed record data for an aeolian dune field near Lees Ferry, AZ",
        "doi": "10.5066/P9UW0LR4",
        "expected_filenames": [
            "DSM_ChangeSummary.csv",
            "TLS_ChangeSummary.csv",
        ],
        "expected_records": None,
        "data_role": "Repeat-survey DSM and terrestrial-lidar topographic change summary tables for an aeolian dune field",
        "intended_use": (
            "Inspect how repeat topographic change summaries relate to measured/modelled sediment "
            "transport and dune mobility. The larger 4-minute wind CSV and raster assets are not "
            "included in this bounded intake."
        ),
        "official_usgs_landing_page": "https://www.usgs.gov/data/compilation-topographic-data-aerial-imagery-and-land-cover-classification-collected-between",
        "official_license": "CC0 1.0 Universal",
        "rights_note": (
            "The ScienceBase item requests author contact for intended use and interpretation; "
            "the official USGS data-release page separately marks the release CC0 1.0 Universal. "
            "Publish with attribution while retaining the contact request as an interpretation advisory."
        ),
        "allowed_for_repository_redistribution": True,
    },
    {
        "source_id": "usgs_las_vegas_paleowetland_aeolian_2021",
        "item_id": "6061e55ad34ec5fa65f12e77",
        "expected_title": "Supporting data for Aeolian sediments in paleowetland deposits of the Las Vegas Formation",
        "doi": "10.5066/P96578BP",
        "expected_filenames": [
            "0_Data_Dictionary_tusk_dust.csv",
            "1_wetland_sample_info.csv",
            "2_alluvial_sample_info.csv",
            "3_dust_trap_info.csv",
            "4_particle_size_summary.csv",
            "5_particle_size_detail.csv",
            "6_mineralogy_wetland_samples.csv",
            "7_mineralogy_alluvial_samples.csv",
            "8_magnetic_susceptibilty.csv",
            "9_geochemistry.csv",
        ],
        "expected_records": None,
        "data_role": "published paleowetland/aeolian sediment particle-size, mineralogy and geochemistry support data",
        "intended_use": (
            "Inspect material-property and sedimentological observations for task-specific "
            "Mars paleowetland/aeolian process rehearsal; no geological equivalence is inferred."
        ),
        "official_usgs_landing_page": "https://www.usgs.gov/data/supporting-data-physical-and-chemical-evidence-aeolian-component-paleowetland-deposits",
        "official_license": "CC0 1.0 Universal",
        "rights_note": (
            "The retrieved ScienceBase item detail did not populate a rights field; the official "
            "USGS data-release page separately marks the release CC0 1.0 Universal. Publish with "
            "attribution and preserve the original metadata omission in this audit."
        ),
        "allowed_for_repository_redistribution": True,
    },
]


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "*/*"})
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


def allowed_sciencebase_url(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return (
        parsed.scheme == "https"
        and (
            host == "sciencebase.gov"
            or any(host.endswith(suffix) for suffix in ALLOWED_HOST_SUFFIXES)
        )
    )


def load_discovery(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise ValueError("ScienceBase discovery input must contain an items array")
    if payload.get("search_policy", {}).get("bounded_search") is not True:
        raise ValueError("ScienceBase discovery report is not marked as bounded")
    return payload


def select_source_files(
    discovery: dict[str, Any],
    source: dict[str, Any],
) -> list[dict[str, Any]]:
    items = discovery.get("items", [])
    item = next(
        (row for row in items if isinstance(row, dict) and row.get("item_id") == source["item_id"]),
        None,
    )
    if item is None:
        raise ValueError(f"Required ScienceBase item not found: {source['item_id']}")
    if item.get("title") != source["expected_title"]:
        raise ValueError(f"ScienceBase item title mismatch for {source['source_id']}")
    citation = str(item.get("citation") or "")
    if source["doi"].lower() not in citation.lower():
        raise ValueError(f"ScienceBase citation does not include expected DOI for {source['source_id']}")
    if item.get("item_detail_status") != "retrieved":
        raise ValueError(f"Full item details were not retrieved for {source['source_id']}")

    files = item.get("files")
    if not isinstance(files, list):
        raise ValueError(f"ScienceBase item has no files array: {source['source_id']}")
    selected = []
    for filename in source["expected_filenames"]:
        matches = [row for row in files if isinstance(row, dict) and row.get("name") == filename]
        if len(matches) != 1:
            raise ValueError(
                f"Expected exactly one {filename!r} for {source['source_id']}; found {len(matches)}"
            )
        entry = matches[0]
        url = entry.get("url")
        declared_size = entry.get("size")
        content_type = str(entry.get("content_type") or "").lower()
        if not isinstance(url, str) or not allowed_sciencebase_url(url):
            raise ValueError(f"Refusing untrusted ScienceBase file URL for {filename}")
        if not isinstance(declared_size, int) or isinstance(declared_size, bool) or declared_size < 1:
            raise ValueError(f"ScienceBase file has invalid declared size: {filename}")
        if declared_size > MAX_FILE_BYTES:
            raise ValueError(
                f"ScienceBase file exceeds per-file safety cap ({MAX_FILE_BYTES} bytes): {filename}"
            )
        if "csv" not in content_type and not filename.lower().endswith(".csv"):
            raise ValueError(f"Non-CSV asset selected unexpectedly: {filename}")
        selected.append({
            "filename": filename,
            "url": url,
            "content_type": content_type,
            "declared_size_bytes": declared_size,
        })
    return selected


def download_csv(
    session: requests.Session,
    asset: dict[str, Any],
    *,
    max_bytes: int = MAX_FILE_BYTES,
) -> tuple[bytes, dict[str, Any]]:
    url = asset["url"]
    if not allowed_sciencebase_url(url):
        raise ValueError(f"Refusing download from non-USGS host: {url}")
    response = session.get(url, stream=True, timeout=(20, 120))
    try:
        response.raise_for_status()
        final_url = response.url
        if not allowed_sciencebase_url(final_url):
            raise ValueError(f"ScienceBase file redirected outside the USGS domain: {final_url}")
        content_length = response.headers.get("Content-Length")
        if content_length:
            declared_http_size = int(content_length)
            if declared_http_size > max_bytes:
                raise ValueError(f"HTTP content length exceeds safety cap: {asset['filename']}")
        data = bytearray()
        for chunk in response.iter_content(chunk_size=65536):
            if not chunk:
                continue
            data.extend(chunk)
            if len(data) > max_bytes:
                raise ValueError(f"Downloaded file exceeded {max_bytes} byte cap: {asset['filename']}")
        raw = bytes(data)
        if len(raw) != asset["declared_size_bytes"]:
            raise ValueError(
                f"Downloaded byte count does not match ScienceBase metadata for "
                f"{asset['filename']}: {len(raw)} != {asset['declared_size_bytes']}"
            )
        if len(raw) == 0:
            raise ValueError(f"ScienceBase returned an empty CSV: {asset['filename']}")
        return raw, {
            "url": url,
            "final_url": final_url,
            "http_status": response.status_code,
            "content_type": response.headers.get("Content-Type"),
            "content_length_header": content_length,
            "bytes_read": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
    finally:
        response.close()


def _decode_csv(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("CSV could not be decoded using supported text encodings")


def csv_schema_summary(raw: bytes) -> dict[str, Any]:
    text = _decode_csv(raw)
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    rows = list(reader)
    if not rows:
        raise ValueError("CSV is empty")
    header = [str(value).strip() for value in rows[0]]
    body = rows[1:]
    nonempty_records = [row for row in body if any(str(value).strip() for value in row)]
    width_mismatches = sum(1 for row in nonempty_records if len(row) != len(header))
    blank_header_columns = [i + 1 for i, value in enumerate(header) if not value.strip()]
    header_counts: dict[str, int] = {}
    populated = {}
    for i, raw_name in enumerate(header):
        display_name = raw_name.strip() or f"__blank_column_{i+1}"
        header_counts[display_name] = header_counts.get(display_name, 0) + 1
        populated[display_name] = sum(
            1 for row in nonempty_records if i < len(row) and str(row[i]).strip()
        )
    duplicate_headers = sorted(
        name for name, count in header_counts.items()
        if count > 1 and not name.startswith("__blank_column_")
    )
    normalized = {
        re.sub(r"[^a-z0-9]+", "", name.lower()): name
        for name in header
    }
    latitude_column = next(
        (
            normalized[key]
            for key in (
                "latitude", "lat", "latitude_dd", "latdd",
                "centerlatitude", "centrelatitude", "latitudecenter",
                "latitudecentre", "latitudenad83", "latitude_wgs84",
            )
            if key in normalized
        ),
        None,
    )
    longitude_column = next(
        (
            normalized[key]
            for key in (
                "longitude", "lon", "long", "longitude_dd", "londd",
                "centerlongitude", "centrelongitude", "longitudecenter",
                "longitudecentre", "longitudenad83", "longitude_wgs84",
            )
            if key in normalized
        ),
        None,
    )
    coordinate_summary: dict[str, Any] = {
        "latitude_column": latitude_column,
        "longitude_column": longitude_column,
        "coordinate_rows_valid": None,
        "coordinate_rows_invalid_or_missing": None,
        "extent_wgs84": None,
    }
    if latitude_column and longitude_column:
        lat_i, lon_i = header.index(latitude_column), header.index(longitude_column)
        good = []
        bad = 0
        for row in nonempty_records:
            try:
                lat, lon = float(row[lat_i]), float(row[lon_i])
                if not math.isfinite(lat) or not math.isfinite(lon) or not -90 <= lat <= 90 or not -180 <= lon <= 180:
                    bad += 1
                else:
                    good.append((lat, lon))
            except (ValueError, IndexError):
                bad += 1
        coordinate_summary = {
            "latitude_column": latitude_column,
            "longitude_column": longitude_column,
            "coordinate_rows_valid": len(good),
            "coordinate_rows_invalid_or_missing": bad,
            "extent_wgs84": (
                {
                    "west": min(lon for _, lon in good),
                    "south": min(lat for lat, _ in good),
                    "east": max(lon for _, lon in good),
                    "north": max(lat for lat, _ in good),
                }
                if good else None
            ),
        }
    return {
        "encoding": "decoded_with_utf8_sig_or_compatible_fallback",
        "delimiter": getattr(dialect, "delimiter", ","),
        "header": header,
        "record_count": len(nonempty_records),
        "empty_rows": len(body) - len(nonempty_records),
        "rows_with_field_count_mismatch": width_mismatches,
        "blank_header_column_count": len(blank_header_columns),
        "blank_header_column_positions_1_based": blank_header_columns,
        "duplicate_named_headers": duplicate_headers,
        "nonempty_values_per_column": populated,
        "coordinate_columns": coordinate_summary,
        "first_two_records_preview": [
            {header[i] if i < len(header) else f"column_{i+1}": row[i] if i < len(row) else None for i in range(len(header))}
            for row in nonempty_records[:2]
        ],
        "limitations": [
            "CSV field names and values are reported as supplied; units and measurement semantics require the source metadata and cited publication.",
            "A coordinate column or bounding box is not automatically a field-study polygon or instrument footprint.",
            "Numeric values are not converted into ANALOG-X candidate labels or project field observations.",
        ],
    }


def fetch_priority_data(
    discovery: dict[str, Any],
    output_dir: Path,
    *,
    session: requests.Session | None = None,
) -> dict[str, Any]:
    if not isinstance(discovery, dict) or not isinstance(discovery.get("items"), list):
        raise ValueError("ScienceBase discovery input must contain an items array")
    if discovery.get("search_policy", {}).get("bounded_search") is not True:
        raise ValueError("ScienceBase discovery report is not marked as bounded")
    own_session = session is None
    session = session or make_session()
    try:
        total_bytes = 0
        source_reports = []
        for source in PRIORITY_SOURCES:
            assets = select_source_files(discovery, source)
            source_dir = output_dir / source["source_id"]
            source_dir.mkdir(parents=True, exist_ok=True)
            file_reports = []
            for asset in assets:
                remaining = MAX_TOTAL_BYTES - total_bytes
                if remaining <= 0:
                    raise ValueError(f"Total download safety cap exceeded before {asset['filename']}")
                raw, download_info = download_csv(
                    session, asset, max_bytes=min(MAX_FILE_BYTES, remaining)
                )
                total_bytes += len(raw)
                out_path = source_dir / asset["filename"]
                out_path.write_bytes(raw)
                file_reports.append({
                    **asset,
                    "download": download_info,
                    "local_path": out_path.relative_to(output_dir).as_posix(),
                    "csv": csv_schema_summary(raw),
                })
            source_item = next(
                row for row in discovery.get("items", [])
                if isinstance(row, dict) and row.get("item_id") == source["item_id"]
            )
            expected = source.get("expected_records")
            observed_counts = [row["csv"]["record_count"] for row in file_reports]
            source_reports.append({
                "source_id": source["source_id"],
                "item_id": source["item_id"],
                "title": source["expected_title"],
                "doi": source["doi"],
                "official_usgs_landing_page": source.get("official_usgs_landing_page"),
                "official_license": source.get("official_license"),
                "citation": source_item.get("citation"),
                "publisher": source_item.get("publisher"),
                "publication_date": source_item.get("dates"),
                "source_summary": source_item.get("summary"),
                "source_rights_text": source_item.get("rights"),
                "source_contacts": source_item.get("contacts", []),
                "source_spatial_metadata": source_item.get("spatial"),
                "source_item_modified": source_item.get("item_modified"),
                "expected_record_count": expected,
                "observed_file_record_counts": observed_counts,
                "expected_record_count_check": (
                    "matches_expected"
                    if expected is not None and observed_counts == [expected]
                    else "not_applicable"
                    if expected is None
                    else "review_required_mismatch"
                ),
                "data_role": source["data_role"],
                "intended_use": source["intended_use"],
                "rights_note": source["rights_note"],
                "allowed_for_repository_redistribution": source["allowed_for_repository_redistribution"],
                "raw_file_repository_policy": (
                    "Eligible for repository publication under CC0 after checksum and metadata review"
                    if source["allowed_for_repository_redistribution"]
                    else "Keep in CI artifact pending source-specific redistribution/rights review"
                ),
                "files_downloaded": len(file_reports),
                "files": file_reports,
                "benchmark_labels_created": 0,
                "field_study_footprints_verified": 0,
                "analogue_verdicts_created": 0,
            })
        return {
            "schema_version": "1.0.0",
            "project": "ANALOG-X",
            "status": "priority_sciencebase_csvs_downloaded_and_schema_audited",
            "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "discovery_source": "bounded ScienceBase/TADP metadata discovery report",
            "total_files_downloaded": sum(row["files_downloaded"] for row in source_reports),
            "total_bytes_downloaded": total_bytes,
            "total_download_safety_cap_bytes": MAX_TOTAL_BYTES,
            "sources": source_reports,
            "governance": {
                "downloaded_source_files_are_external_research_data": True,
                "counted_as_analogx_physical_field_observations": False,
                "benchmark_labels_created": 0,
                "verified_field_study_footprints": 0,
                "candidate_window_intersections_performed": False,
                "rover_suitability_claims": 0,
                "rights_review_required_before_redistribution": True,
                "repository_copy_policy": "The five selected USGS release pages explicitly mark their data releases CC0 1.0 Universal; publish the exact allowlisted CSV files with source attribution and preserve each item's author-contact advisory, metadata rights field, citation and checksum.",
                "note": (
                    "The PAAD inventory is a published reference context. Colorado Plateau "
                    "flux and Las Vegas paleowetland files are external USGS source datasets. "
                    "These data can inform task-specific study design and evidence comparison, "
                    "but are not new ANALOG-X field observations, independent Moon/Mars labels "
                    "or proof of Earth-to-planet transferability."
                ),
            },
        }
    finally:
        if own_session:
            session.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--discovery-json", type=Path, default=DEFAULT_DISCOVERY)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    discovery = load_discovery(args.discovery_json)
    report = fetch_priority_data(discovery, args.output_dir)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "total_files_downloaded": report["total_files_downloaded"],
        "total_bytes_downloaded": report["total_bytes_downloaded"],
        "sources": [
            {
                "source_id": row["source_id"],
                "doi": row["doi"],
                "files_downloaded": row["files_downloaded"],
                "records": {file["filename"]: file["csv"]["record_count"] for file in row["files"]},
            }
            for row in report["sources"]
        ],
        "benchmark_labels_created": 0,
        "project_field_observations_created": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
