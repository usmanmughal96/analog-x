#!/usr/bin/env python3
"""Audit the public NASA PDS4 MEDA calibrated collection inventory.

This is a metadata/catalogue audit. It does not download calibrated sensor
measurements, decode engineering flags, or make Mars climatology claims.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "data/planetary/meda_catalog_inventory.json"
PDS_PAGE = "https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/PERSEVERANCE/meda.html"
ARCHIVE_ROOT = "https://atmos.nmsu.edu/PDS/data/PDS4/Mars2020/mars2020_meda/data_calibrated_env"
INVENTORY_URL = ARCHIVE_ROOT + "/collection_meda_data_calibrated_env_inventory.csv"
COLLECTION_XML_URL = ARCHIVE_ROOT + "/collection_meda_data_calibrated_env.xml"
DOI = "10.17189/1522849"
# Catalogue snapshot verified from the PDS collection page on 25 Dec 2026.
# This is a dated catalogue assertion, not a live version parser.
PDS_COLLECTION_VERSION = "17.0"
PDS_CATALOGUE_SNAPSHOT_DATE = "2026-12-25"
PDS_COLLECTION_START_UTC = "2021-02-19T09:28:53.967Z"
PDS_COLLECTION_STOP_UTC = "2026-09-14T02:47:18.129Z"
SENSOR_QUALITY_RULES = {
    "relative_humidity": {"exclude_sol_before": 63, "reason": "PDS README says humidity sensor data before Sol 63 are not reliable for scientific analysis."},
    "wind": {"exclude_sol_before": 36, "reason": "PDS README says wind sensor data before Sol 36 are not reliable for scientific analysis."},
    "missing_values": ["Preserve empty fields as missing; never coerce them to zero.", "Preserve the documented 9999999999 invalid sentinel and apply product-specific rules."],
    "processing_levels": "Use recommended derived products where available and valid; otherwise use calibrated products. Do not conflate raw, partially processed, calibrated and derived levels.",
    "product_versions": "Use the highest version of each PDS product and record the selected version.",
}
MAX_INDEX_BYTES = 5 * 1024 * 1024

URN_RE = re.compile(
    r"urn:nasa:pds:mars2020_meda:data_calibrated_env:([A-Za-z0-9_.-]+)",
    re.IGNORECASE,
)
SOL_RE = re.compile(r"__([0-9]{4})(?=_|$)")
SENSOR_PATTERNS = {
    "air_temperature": re.compile(r"cal_ats", re.IGNORECASE),
    "pressure": re.compile(r"cal_ps", re.IGNORECASE),
    "relative_humidity": re.compile(r"cal_rhs", re.IGNORECASE),
    "wind": re.compile(r"cal_(?:wind|ws(?:1|2)?)", re.IGNORECASE),\n    "engineering": re.compile(r"cal_eng", re.IGNORECASE),
    "thermal_infrared": re.compile(r"cal_tirs", re.IGNORECASE),
    "radiation_and_dust": re.compile(r"cal_rds", re.IGNORECASE),
}


def fetch_bytes(url: str, timeout: int = 45) -> tuple[bytes, dict[str, str]]:
    """Fetch a bounded public index with a descriptive user agent."""
    request = Request(
        url,
        headers={
            "User-Agent": "ANALOG-X/1.0 (public NASA PDS catalogue audit)",
            "Accept": "text/csv,application/xml,text/plain,*/*",
        },
    )
    with urlopen(request, timeout=timeout) as response:
        data = response.read(MAX_INDEX_BYTES + 1)
        headers = {
            "last_modified": response.headers.get("Last-Modified", ""),
            "content_type": response.headers.get("Content-Type", ""),
            "content_length": response.headers.get("Content-Length", ""),
        }
    if len(data) > MAX_INDEX_BYTES:
        raise ValueError(f"Index exceeds the {MAX_INDEX_BYTES}-byte safety limit")
    if not data:
        raise ValueError("PDS collection inventory is empty")
    return data, headers


def select_spread(values: list[int], limit: int = 4) -> list[int]:
    """Choose deterministic, spread-out SOL examples without claiming a sample."""
    if not values or limit < 1:
        return []
    if len(values) <= limit:
        return list(values)
    indexes = [round(i * (len(values) - 1) / (limit - 1)) for i in range(limit)]
    return list(dict.fromkeys(values[index] for index in indexes))


def parse_inventory(raw: bytes) -> dict:
    """Extract unique calibrated-product LIDs and SOL/sensor coverage.

    The parser searches every CSV cell for a PDS LID, so it tolerates minor
    changes to column names and quoted inventory formatting. It does not
    interpret product measurements or turn inventory records into samples.
    """
    text = raw.decode("utf-8-sig", errors="strict")
    reader = csv.reader(io.StringIO(text))
    row_count = 0
    header: list[str] = []
    lids: set[str] = set()
    rows_with_lid = 0

    for row in reader:
        if not row or not any(cell.strip() for cell in row):
            continue
        row_count += 1
        if not header and any("lid" in cell.lower() or "member_status" in cell.lower() for cell in row):
            header = [cell.strip() for cell in row]
        matches: list[str] = []
        for cell in row:
            matches.extend(match.group(1) for match in URN_RE.finditer(cell))
        if matches:
            rows_with_lid += 1
            lids.update(value.strip().rstrip(":") for value in matches if value.strip())

    if not lids:
        raise ValueError("No calibrated MEDA PDS LIDs found in collection inventory")

    product_rows = []
    sol_values: set[int] = set()
    sensor_counts = {name: 0 for name in SENSOR_PATTERNS}
    unclassified = 0
    for lid in sorted(lids):
        sol_match = SOL_RE.search(lid)
        sol = int(sol_match.group(1)) if sol_match else None
        if sol is not None:
            sol_values.add(sol)
        matched_sensor = None
        for sensor, pattern in SENSOR_PATTERNS.items():
            if pattern.search(lid):
                matched_sensor = sensor
                sensor_counts[sensor] += 1
                break
        if matched_sensor is None:
            unclassified += 1
        product_rows.append({"lid": lid, "sol": sol, "sensor": matched_sensor})

    ordered_sols = sorted(sol_values)
    sample_sols = select_spread(ordered_sols, limit=4)
    examples = []
    for sol in sample_sols:
        products = [row for row in product_rows if row["sol"] == sol]
        examples.append({
            "sol": sol,
            "product_count": len(products),
            "sensors_present": sorted({row["sensor"] for row in products if row["sensor"]}),
        })

    return {
        "inventory_csv_rows": row_count,
        "rows_with_product_lid": rows_with_lid,
        "unique_product_lids": len(lids),
        "inventory_columns": header,
        "distinct_sol_count": len(ordered_sols),
        "sol_range": {
            "minimum": ordered_sols[0] if ordered_sols else None,
            "maximum": ordered_sols[-1] if ordered_sols else None,
        },
        "sensor_product_counts": sensor_counts,
        "unclassified_product_count": unclassified,
        "stratified_sol_examples": examples,
        "product_lid_examples": product_rows[:12],
    }


def build_report(raw: bytes, headers: dict[str, str]) -> dict:
    parsed = parse_inventory(raw)
    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X",
        "status": "metadata_only",
        "source": {
            "title": "Mars Environmental Dynamics Analyzer (MEDA) calibrated environmental products",
            "provider": "NASA Planetary Data System, Atmospheres Node",
            "instrument_platform": "MEDA on NASA Perseverance / Mars 2020 rover",
            "doi": DOI,
            "catalogue_page": PDS_PAGE,
            "archive_root": ARCHIVE_ROOT,
            "collection_inventory_url": INVENTORY_URL,
            "collection_xml_url": COLLECTION_XML_URL,
            "coverage_start": "2021-02-19",
            "coverage_end": "ongoing as stated by PDS instrument page",
            "collection_metadata_snapshot": {
                "observed_on": PDS_CATALOGUE_SNAPSHOT_DATE,
                "collection_version": PDS_COLLECTION_VERSION,
                "versioned_collection_start_utc": PDS_COLLECTION_START_UTC,
                "versioned_collection_stop_utc": PDS_COLLECTION_STOP_UTC,
                "note": "The PDS collection page displayed version 17.0 and this time span on the snapshot date; the instrument page describes the mission data stream as ongoing.",
            },
            "documented_variables": [
                "air temperature", "surface temperature", "pressure",
                "relative humidity", "wind", "solar and infrared radiation",
                "dust-related measurements",
            ],
            "product_level": "calibrated environmental products; sensor flags and individual detector records must be retained",
            "full_calibrated_collection_size_listed_by_pds": "10 GB",
        },
        "sensor_quality_rules": SENSOR_QUALITY_RULES,
        "retrieval": {
            "inventory_downloaded": True,
            "inventory_bytes": len(raw),
            "inventory_sha256": hashlib.sha256(raw).hexdigest(),
            "inventory_last_modified": headers.get("last_modified") or None,
            "inventory_content_type": headers.get("content_type") or None,
            **parsed,
        },
        "science_payload": {
            "calibrated_sensor_measurement_files_downloaded": 0,
            "measurement_rows_decoded": 0,
            "spice_or_ancillary_geometry_joined": False,
            "scientific_summaries_generated": False,
            "interpretation": (
                "Only the collection inventory is retrieved and parsed. No calibrated MEDA "
                "measurement table has been downloaded or decoded by this audit."
            ),
        },
        "follow_up": {
            "recommended_next_step": (
                "Select a predeclared, size-bounded set of calibrated per-SOL sensor products; "
                "download their PDS labels and data files; verify checksums and units; preserve "
                "sensor quality flags; enforce the pre-Sol-36 wind and pre-Sol-63 humidity exclusions; "
                "then join ancillary geometry only through documented keys."
            ),
            "sol_examples_are": "inventory coverage examples, not a statistically designed Mars climate sample",
            "avoid": [
                "treating MEDA as global Mars meteorology",
                "conflating calibrated and derived products",
                "discarding detector-level flags",
                "using wind products before Sol 36 or humidity products before Sol 63 for science",
                "converting empty fields or the 9999999999 sentinel to zero",
                "joining records on SOL alone where time-level keys are available",
                "claiming Earth-Mars process transfer from catalogue coverage",
            ],
        },
        "limitations": [
            "MEDA is a local rover environment record at the Perseverance site, not a global Mars weather network.",
            "The collection inventory contains product identifiers, not the measurement values themselves.",
            "Sensor calibration, detector flags, local time, solar longitude and ancillary geometry must be checked before analysis.",
            "Earth process datasets have different measurement supports and cannot be merged as if they were co-located Mars observations.",
            "The source remains metadata_only until science payload files are actually downloaded, checksummed, decoded and analysed.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument("--check", action="store_true", help="Fail if the committed catalogue audit is stale.")
    args = parser.parse_args()
    if args.timeout < 5 or args.timeout > 180:
        parser.error("--timeout must be between 5 and 180 seconds")

    raw, headers = fetch_bytes(INVENTORY_URL, timeout=args.timeout)
    report = build_report(raw, headers)
    serialized = json.dumps(report, ensure_ascii=False, indent=2) + "\n"

    if args.check:
        if not args.output.is_file():
            print(f"Missing audit output: {args.output}", file=sys.stderr)
            return 1
        current = args.output.read_text(encoding="utf-8")
        if current != serialized:
            print("MEDA catalogue audit is stale; rerun without --check.", file=sys.stderr)
            return 1
        print(json.dumps(report["retrieval"], ensure_ascii=False, indent=2))
        return 0

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(serialized, encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "inventory_sha256": report["retrieval"]["inventory_sha256"],
        "unique_product_lids": report["retrieval"]["unique_product_lids"],
        "distinct_sol_count": report["retrieval"]["distinct_sol_count"],
        "sensor_product_counts": report["retrieval"]["sensor_product_counts"],
        "measurement_rows_decoded": report["science_payload"]["measurement_rows_decoded"],
        "output": str(args.output.relative_to(ROOT)) if args.output.is_relative_to(ROOT) else str(args.output),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
