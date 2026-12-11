#!/usr/bin/env python3
"""Check Roman OEM/ECSV parser compatibility using version-pinned CC0 excerpts.

This is a format/parser fixture only. Roman values are never used as lunar,
Martian, spacecraft-operation or field-instrument physical inputs.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "roman"
REPORT = ROOT / "data" / "mission_knowledge" / "roman_parser_compatibility.json"
COMMIT = "14a9b0c98b0da723d0f2e4c6277956183c1fdd06"
RELEASE = "1.6.0"


def parse_oem_excerpt(path: Path) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or not lines[0].startswith("CCSDS_OEM_VERS"):
        raise ValueError("OEM excerpt is missing CCSDS_OEM_VERS")
    if "META_START" not in lines or "META_STOP" not in lines:
        raise ValueError("OEM excerpt is missing META_START/META_STOP")
    start, stop = lines.index("META_START"), lines.index("META_STOP")
    metadata: dict[str, str] = {}
    for line in lines[start + 1:stop]:
        if "=" in line:
            key, value = line.split("=", 1)
            metadata[key.strip()] = value.strip()
    if not {"OBJECT_NAME", "OBJECT_ID", "CENTER_NAME", "REF_FRAME", "TIME_SYSTEM",
            "START_TIME", "STOP_TIME", "INTERPOLATION"}.issubset(metadata):
        raise ValueError("OEM metadata excerpt is missing required CCSDS fields")
    state_rows = [line.split() for line in lines[stop + 1:] if line.strip() and not line.lstrip().startswith("COMMENT")]
    if not state_rows:
        raise ValueError("OEM excerpt has no state-vector rows")
    for row in state_rows:
        if len(row) != 7:
            raise ValueError(f"OEM state row must have epoch + 6 components, got {len(row)}")
        values = [float(value) for value in row[1:]]
        if not all(math.isfinite(value) for value in values):
            raise ValueError("OEM state-vector row contains non-finite numeric values")
    return {
        "format": "CCSDS OEM 2.0",
        "metadata_fields": sorted(metadata),
        "object_name": metadata["OBJECT_NAME"],
        "center_name": metadata["CENTER_NAME"],
        "reference_frame": metadata["REF_FRAME"],
        "time_system": metadata["TIME_SYSTEM"],
        "state_vector_rows_checked": len(state_rows),
        "state_vector_components_per_row": 6,
        "reference_only": True,
    }


def parse_ecsv_excerpt(path: Path, expected_columns: int) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "# %ECSV 1.0":
        raise ValueError(f"{path.name} is not an ECSV 1.0 excerpt")
    metadata_rows = []
    for line in lines:
        match = re.match(r"^#\s*-\s*\{name:\s*(.*?),\s*unit:\s*([^,}]*),", line)
        if match:
            raw_unit = match.group(2).strip()
            unit = raw_unit.strip(chr(39)).strip(chr(34))
            metadata_rows.append((match.group(1).strip(), unit))
    data_start = next((i for i, line in enumerate(lines) if line and not line.startswith("#")), None)
    if data_start is None:
        raise ValueError(f"{path.name} has no CSV header")
    reader = csv.DictReader(lines[data_start:])
    columns = reader.fieldnames or []
    rows = list(reader)
    if len(columns) != expected_columns or len(metadata_rows) != expected_columns:
        raise ValueError(f"{path.name} expected {expected_columns} header/metadata columns")
    if [name for name, _ in metadata_rows] != columns:
        raise ValueError(f"{path.name} datatype metadata order does not match its CSV header")
    for row in rows:
        if None in row or any(value is None or value == "" for value in row.values()):
            raise ValueError(f"{path.name} contains a missing or overflow CSV field")
        for value in row.values():
            if not math.isfinite(float(value)):
                raise ValueError(f"{path.name} contains a non-finite numeric value")
    return {
        "format": "ECSV 1.0 / CSV",
        "column_count": len(columns),
        "columns": columns,
        "units_by_column": {name: unit for name, unit in metadata_rows},
        "data_rows_checked": len(rows),
        "reference_only": True,
    }


def build_report() -> dict[str, Any]:
    oem = parse_oem_excerpt(FIXTURES / "RST_103026.oem.excerpt.txt")
    slew = parse_ecsv_excerpt(FIXTURES / "SlewSettle.ecsv.excerpt.txt", 2)
    qe = parse_ecsv_excerpt(FIXTURES / "WFI_Quantum_efficiency.ecsv.excerpt.txt", 19)
    return {
        "schema_version": "1.0.0",
        "status": "parser_compatibility_passed_reference_only",
        "upstream": {
            "repository": "https://github.com/RomanSpaceTelescope/roman-technical-information",
            "release_version": RELEASE,
            "commit": COMMIT,
            "declared_license": "CC0-1.0",
        },
        "fixture_scope": "Small representative text excerpts from three upstream files; not full-data QA, instrument validation or a live ephemeris.",
        "formats": {
            "ccsds_oem": oem,
            "ecsv_slew_settle": slew,
            "ecsv_wfi_quantum_efficiency": qe,
        },
        "reuse_boundaries": [
            "Roman OEM centre/frame/epoch are Roman Earth-orbit metadata, not lunar or Mars ephemeris inputs.",
            "Roman slew/settle times are format and scheduling-algorithm fixtures; numeric constants are not rover or lander movement times.",
            "Roman WFI QE values are detector-specific and do not calibrate ANALOG-X field spectrometers.",
            "All records remain reference_only; no Roman numerical values enter the planetary science or field measurement evidence layers.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = build_report()
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not REPORT.is_file() or REPORT.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Roman parser compatibility report is missing or stale")
        print("Roman OEM/ECSV parser fixtures pass; all records remain reference_only.")
    else:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(rendered, encoding="utf-8")
        print(f"Wrote {REPORT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
