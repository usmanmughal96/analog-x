#!/usr/bin/env python3
"""Ingest a bounded, label-aware sample of NASA MEDA derived pressure products.

Three preselected SOLs are used to validate provenance and parser behaviour.
This is not a representative Mars-climate sample or analogue validation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data/planetary/meda_pressure_pilot.json"
ARCHIVE_ROOT = "https://atmos.nmsu.edu/PDS/data/PDS4/Mars2020/mars2020_meda/data_derived_env"
SAMPLE_SOLS = (661, 1322, 1979)
MAX_CSV_BYTES = 8 * 1024 * 1024
MAX_LABEL_BYTES = 128 * 1024
DOCUMENTED_MISSING_SENTINEL = 9999999999.0
UNEXPLAINED_EXTREME_THRESHOLD = 1_000_000.0
README_URL = "https://atmos.nmsu.edu/PDS/data/PDS4/Mars2020/mars2020_meda/readme.txt"
PDS_PAGE = "https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/PERSEVERANCE/meda.html"
USER_AGENT = "ANALOG-X/1.0 (bounded NASA PDS MEDA derived-pressure research pilot)"


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def md5_bytes(payload: bytes) -> str:
    return hashlib.md5(payload).hexdigest()


def sol_bucket(sol: int) -> tuple[int, int]:
    if sol < 1:
        raise ValueError("SOL must be a positive integer")
    if sol <= 89:
        return 0, 89
    if sol <= 179:
        return 90, 179
    start = 180 + ((sol - 180) // 120) * 120
    return start, start + 119


def product_urls(sol: int) -> tuple[str, str, str]:
    start, end = sol_bucket(sol)
    directory = f"{ARCHIVE_ROOT}/sol_{start:04d}_{end:04d}/sol_{sol:04d}/"
    name = f"WE__{sol:04d}___________DER_PS__________________P01.CSV"
    return directory, directory + name, directory + name[:-4] + ".xml"


def fetch_bounded(url: str, limit: int, timeout: int = 60) -> tuple[bytes, dict[str, str]]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/csv,application/xml,text/plain,*/*"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        declared = response.headers.get("Content-Length", "")
        if declared.isdigit() and int(declared) > limit:
            raise ValueError(f"Remote object exceeds {limit} byte safety limit: {url}")
        payload = response.read(limit + 1)
        headers = {
            "last_modified": response.headers.get("Last-Modified", ""),
            "content_type": response.headers.get("Content-Type", ""),
            "content_length": declared,
        }
    if len(payload) > limit or not payload:
        raise ValueError(f"Remote object is empty or exceeds the {limit}-byte safety limit: {url}")
    return payload, headers


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def first_text(element: ET.Element | None, wanted: str) -> str | None:
    if element is None:
        return None
    for child in element.iter():
        if local_name(child.tag) == wanted and child.text and child.text.strip():
            return child.text.strip()
    return None


def normalize_field_name(value: str) -> str:
    """Match PDS label field names to CSV headers without changing the source label."""
    return re.sub(r"\\s+", "_", value.strip()).upper()


def parse_pds_label(payload: bytes) -> dict[str, Any]:
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid PDS XML label: {exc}") from exc

    fields: dict[str, str | None] = {}
    for element in root.iter():
        if local_name(element.tag) in {"Field_Delimited", "Field_Binary"}:
            name = first_text(element, "name")
            if name:
                fields[normalize_field_name(name)] = first_text(element, "unit")

    file_info: dict[str, Any] = {}
    for element in root.iter():
        if local_name(element.tag) == "File":
            file_name = first_text(element, "file_name")
            if file_name:
                size = first_text(element, "file_size")
                records = first_text(element, "records")
                file_info = {
                    "file_name": file_name,
                    "file_size": int(size) if size and size.isdigit() else None,
                    "md5_checksum": (first_text(element, "md5_checksum") or "").lower() or None,
                    "records_including_header_if_declared": int(records) if records and records.isdigit() else None,
                }
                break
    if not file_info.get("file_name"):
        raise ValueError("PDS label has no File/file_name declaration")

    observation = next((x for x in root.iter() if local_name(x.tag) == "Observation_Area"), None)
    time_coordinates = next(
        (x for x in observation.iter() if local_name(x.tag) == "Time_Coordinates"),
        None,
    ) if observation is not None else None
    time_range = {
        name: first_text(time_coordinates, name)
        for name in ("start_date_time", "stop_date_time")
    } if time_coordinates is not None else {}

    mars_obs = next((x for x in root.iter() if local_name(x.tag) == "Observation_Information"), None)
    mission = {
        name: first_text(mars_obs, name)
        for name in (
            "start_sol_number", "stop_sol_number",
            "start_local_mean_solar_time", "stop_local_mean_solar_time",
            "start_local_true_solar_time", "stop_local_true_solar_time",
            "start_solar_longitude", "stop_solar_longitude",
        )
    } if mars_obs is not None else {}

    return {
        "logical_identifier": first_text(root, "logical_identifier"),
        "version_id": first_text(root, "version_id"),
        "file": file_info,
        "field_units": fields,
        "time_range_utc": time_range,
        "mission_observation": mission,
        "field_count_in_label": len(fields),
    }


def quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q
    lower, upper = math.floor(position), math.ceil(position)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def summarize_csv(payload: bytes, field_units: dict[str, str | None]) -> dict[str, Any]:
    try:
        decoded = payload.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"MEDA CSV is not UTF-8/ASCII decodable: {exc}") from exc

    lines = [
        line for line in decoded.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if not lines:
        raise ValueError("MEDA CSV contains no header or data")
    reader = csv.DictReader(io.StringIO("\n".join(lines)))
    headers = reader.fieldnames or []
    if (
        len(headers) < 2
        or any(not name or not name.strip() for name in headers)
        or len(set(headers)) != len(headers)
    ):
        raise ValueError("MEDA CSV header is missing, malformed or has duplicate fields")

    values_by_column: dict[str, list[float]] = {name: [] for name in headers}
    missing: dict[str, int] = {name: 0 for name in headers}
    sentinels: dict[str, int] = {name: 0 for name in headers}
    categorical: dict[str, dict[str, int]] = {}
    flag_fields = [
        name for name in headers
        if any(token in name.lower() for token in ("flag", "quality", "valid"))
    ]
    extreme_rows: dict[str, list[dict[str, Any]]] = {}
    row_count = 0
    first_row: dict[str, str] | None = None
    last_row: dict[str, str] | None = None

    for row_index, row in enumerate(reader, start=2):
        if None in row:
            raise ValueError(f"MEDA CSV row {row_index} has more values than the header")
        if not any(value and value.strip() for value in row.values()):
            continue
        row_count += 1
        if first_row is None:
            first_row = {key: (value or "").strip() for key, value in row.items()}
        last_row = {key: (value or "").strip() for key, value in row.items()}

        for name in headers:
            raw = row.get(name)
            if raw is None or not raw.strip():
                missing[name] += 1
                continue
            token = raw.strip()
            try:
                number = float(token)
            except ValueError:
                number = None
            if number is not None and math.isfinite(number):
                if number == DOCUMENTED_MISSING_SENTINEL:
                    sentinels[name] += 1
                    continue
                values_by_column[name].append(number)
                # SCLK is a spacecraft-clock counter and naturally exceeds 1e6.
                # Only flag physically meaningful pressure magnitudes here.
                if name.upper() == "PRESSURE" and abs(number) >= UNEXPLAINED_EXTREME_THRESHOLD:
                    extreme_rows.setdefault(name, []).append({
                        "csv_data_row_number": row_index - 1,
                        "value": number,
                        "time_fields": {
                            field: row.get(field)
                            for field in ("SCLK", "LMST", "LTST")
                            if row.get(field)
                        },
                    })
            if name in flag_fields:
                counts = categorical.setdefault(name, {})
                counts[token] = counts.get(token, 0) + 1

    if row_count == 0:
        raise ValueError("MEDA CSV has a header but no measurement rows")

    columns: dict[str, Any] = {}
    for name in headers:
        values = values_by_column[name]
        columns[name] = {
            "unit_as_declared_in_pds_label": field_units.get(name),
            "row_count": row_count,
            "missing_values": missing[name],
            "documented_9999999999_sentinel_values": sentinels[name],
            "finite_numeric_values_excluding_documented_sentinel": len(values),
            "numeric_min_including_unexplained_extremes": min(values) if values else None,
            "numeric_max_including_unexplained_extremes": max(values) if values else None,
            "numeric_mean_including_all_finite_values": statistics.fmean(values) if values else None,
            "numeric_median": statistics.median(values) if values else None,
            "numeric_p05": quantile(values, 0.05),
            "numeric_p95": quantile(values, 0.95),
            "unexplained_extreme_values_abs_ge_1e6": len(extreme_rows.get(name, [])),
            "unexplained_extreme_examples": extreme_rows.get(name, []),
        }

    return {
        "row_count": row_count,
        "column_count": len(headers),
        "column_names": headers,
        "columns": columns,
        "time_columns": [
            name for name in headers
            if name.upper() in {"SCLK", "LMST", "LTST", "UTC", "SOLAR_LONGITUDE"}
        ],
        "first_record_time_fields": {
            field: first_row.get(field)
            for field in ("SCLK", "LMST", "LTST")
            if first_row and first_row.get(field)
        },
        "last_record_time_fields": {
            field: last_row.get(field)
            for field in ("SCLK", "LMST", "LTST")
            if last_row and last_row.get(field)
        },
        "quality_flag_fields_available": bool(flag_fields),
        "quality_flag_fields": flag_fields,
        "quality_flag_value_counts": {
            name: dict(sorted(counts.items()))
            for name, counts in categorical.items()
        },
        "missing_value_policy": (
            "The PDS README documents 9999999999 as an invalid sentinel and empty values "
            "as missing. Both are preserved separately. Other extreme values are not "
            "silently treated as sentinels or dropped."
        ),
    }


def process_sol(sol: int, raw_dir: Path) -> dict[str, Any]:
    directory, csv_url, label_url = product_urls(sol)
    label_bytes, label_headers = fetch_bounded(label_url, MAX_LABEL_BYTES)
    label = parse_pds_label(label_bytes)
    csv_bytes, csv_headers = fetch_bounded(csv_url, MAX_CSV_BYTES)
    expected_name = csv_url.rsplit("/", 1)[-1]

    if label["file"]["file_name"].casefold() != expected_name.casefold():
        raise ValueError(f"SOL {sol}: PDS label file name mismatch")
    if label["file"]["file_size"] is not None and label["file"]["file_size"] != len(csv_bytes):
        raise ValueError(f"SOL {sol}: PDS label file size mismatch")
    actual_md5 = md5_bytes(csv_bytes)
    if label["file"]["md5_checksum"] and label["file"]["md5_checksum"] != actual_md5:
        raise ValueError(f"SOL {sol}: PDS label MD5 mismatch")

    raw_dir.mkdir(parents=True, exist_ok=True)
    csv_path = raw_dir / expected_name
    label_path = raw_dir / (expected_name[:-4] + ".xml")
    csv_path.write_bytes(csv_bytes)
    label_path.write_bytes(label_bytes)

    return {
        "sol": sol,
        "processing_level": "derived",
        "sensor": "pressure",
        "directory_url": directory,
        "csv_url": csv_url,
        "label_url": label_url,
        "pds_label": label,
        "csv_file": {
            "name": expected_name,
            "bytes": len(csv_bytes),
            "sha256": sha256_bytes(csv_bytes),
            "md5": actual_md5,
            "last_modified": csv_headers.get("last_modified"),
            "content_type": csv_headers.get("content_type"),
            "ci_artifact_path": csv_path.name,
        },
        "label_file": {
            "name": label_path.name,
            "bytes": len(label_bytes),
            "sha256": sha256_bytes(label_bytes),
            "last_modified": label_headers.get("last_modified"),
            "content_type": label_headers.get("content_type"),
            "ci_artifact_path": label_path.name,
        },
        "csv_summary": summarize_csv(csv_bytes, label["field_units"]),
    }


def build_report(products: list[dict[str, Any]], generated_at: str) -> dict[str, Any]:
    total_rows = sum(item["csv_summary"]["row_count"] for item in products)
    total_bytes = sum(
        item["csv_file"]["bytes"] + item["label_file"]["bytes"]
        for item in products
    )
    pressure_summary = []
    for item in products:
        column = item["csv_summary"]["columns"].get("PRESSURE", {})
        pressure_summary.append({
            "sol": item["sol"],
            "rows": item["csv_summary"]["row_count"],
            "unit_as_declared_in_pds_label": column.get("unit_as_declared_in_pds_label"),
            "median_pa": column.get("numeric_median"),
            "p05_pa": column.get("numeric_p05"),
            "p95_pa": column.get("numeric_p95"),
            "mean_including_all_finite_pa": column.get("numeric_mean_including_all_finite_values"),
            "unexplained_extreme_values": column.get("unexplained_extreme_values_abs_ge_1e6"),
            "solar_longitude_start_deg": item["pds_label"].get("mission_observation", {}).get("start_solar_longitude"),
            "solar_longitude_stop_deg": item["pds_label"].get("mission_observation", {}).get("stop_solar_longitude"),
            "pressure_uncertainty_unit_as_declared": item["csv_summary"]["columns"].get("PRESSURE_UNCERTAINTY", {}).get("unit_as_declared_in_pds_label"),
            "pressure_uncertainty_missing_rows": item["csv_summary"]["columns"].get("PRESSURE_UNCERTAINTY", {}).get("missing_values"),
        })

    return {
        "schema_version": "1.1.0",
        "project": "ANALOG-X",
        "report_type": "bounded_meda_derived_pressure_ingestion_pilot",
        "status": "partially_processed",
        "generated_at_utc": generated_at,
        "source": {
            "provider": "NASA Planetary Data System, Atmospheres Node",
            "instrument": "Mars Environmental Dynamics Analyzer (MEDA) on Perseverance",
            "doi": "10.17189/1522849",
            "instrument_page": PDS_PAGE,
            "bundle_readme": README_URL,
            "collection": "data_derived_env",
            "archive_root": ARCHIVE_ROOT,
            "processing_level": "derived pressure products",
        },
        "sampling_design": {
            "selected_sols": list(SAMPLE_SOLS),
            "selection_rule": (
                "Three widely spaced SOL identifiers already identified in the catalogue audit "
                "were fixed before pressure values were inspected."
            ),
            "purpose": "Bounded ingestion, label, checksum, missingness and parser pilot.",
            "representative_of_mars_climate": False,
            "statistical_sample": False,
            "single_sensor": True,
        },
        "processing": {
            "product_count": len(products),
            "sensor": "pressure",
            "derived_products_preferred": True,
            "measurement_rows_decoded": total_rows,
            "downloaded_csv_and_label_bytes": total_bytes,
            "ancillary_geometry_joined": False,
            "cross_body_transfer_analysis": False,
            "quality_policy": [
                "PDS XML labels are retained and parsed for identity, declared file size/checksum, field units and observation time bounds.",
                "File size and label MD5 are checked when declared; SHA-256 is recorded for each CSV and label.",
                "Blank values remain missing; the PDS-documented 9999999999 sentinel is separately counted and excluded from numeric summaries.",
                "Other extreme finite values are flagged for source review, not silently recoded or removed.",
                "PDS field units are preserved verbatim; label field names are normalized only to match CSV header whitespace/underscores.",
                "SCLK, LMST and LTST are retained and summarized; they are not converted to UTC or joined to geometry.",
                "Quality flags are not present in these derived pressure products; absence of a flag is not interpreted as a pass.",
            ],
        },
        "pressure_summary_by_sol": pressure_summary,
        "products": products,
        "interpretation": (
            "A bounded, partially processed ingestion pilot of three NASA MEDA derived-pressure "
            "products. It demonstrates retrieval, PDS-label parsing, integrity checking and "
            "descriptive measurement accounting only. It is not a climatology, representative "
            "sample, independent validation, planetary analogue result or rover-operational assessment."
        ),
        "limitations": [
            "One sensor family and three sols cannot represent the full Mars weather record.",
            "The PDS README warns that derived columns left empty for an interval are not reliable for science use; PRESSURE_UNCERTAINTY is empty in all three products and is not replaced with calibrated values.",
            "SOL 1322 contains two pressure values of 999999999 Pa. These do not equal the documented PDS sentinel 9999999999 and are flagged as unexplained extremes; raw rows are retained and the values are not silently treated as missing.",
            "No quality flag fields are present in the derived pressure CSV; PDS notes that calibrated products may contain sensor flags, but those are not joined here.",
            "The PDS XML label declares PRESSURE_UNCERTAINTY in kelvin. This is preserved verbatim as source metadata and flagged for expert documentation review; ANALOG-X does not reinterpret or correct it.",
            "Ancillary geometry, SPICE state, rover location/orientation and UTC alignment have not been joined.",
            "Pressure does not measure regolith moisture, dust flux, sediment transport, soil bearing strength or rover trafficability.",
            "No Pakistan field observations, independent reviewer labels, Earth-Mars transfer results or mission-safety conclusions are created.",
        ],
    }


def run(output: Path = DEFAULT_OUTPUT, raw_dir: Path | None = None) -> dict[str, Any]:
    raw_dir = raw_dir or (ROOT / "outputs/meda_pressure_pilot_raw")
    products = [process_sol(sol, raw_dir) for sol in SAMPLE_SOLS]
    report = build_report(
        products,
        datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "outputs/meda_pressure_pilot_raw")
    args = parser.parse_args()
    try:
        report = run(args.output, args.raw_dir)
    except Exception as exc:
        raise SystemExit(f"MEDA pressure pilot failed closed: {exc}") from exc
    print(json.dumps({
        "status": report["status"],
        "selected_sols": report["sampling_design"]["selected_sols"],
        "products": report["processing"]["product_count"],
        "decoded_rows": report["processing"]["measurement_rows_decoded"],
        "downloaded_bytes": report["processing"]["downloaded_csv_and_label_bytes"],
        "report": str(args.output),
        "raw_directory": str(args.raw_dir),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
