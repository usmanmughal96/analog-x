#!/usr/bin/env python3
"""Build structural/descriptive profiles for downloaded OSDR tables.

This is data-quality profiling, not inferential biological analysis. It never
pools studies or treats normalized/unnormalized assay measures as equivalent.
"""
from __future__ import annotations

import csv
import json
import math
import statistics
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/biology/osdr_processed_download_manifest.json"
OUTPUT = ROOT / "data/biology/osdr_processed_data_profile.json"


def _json_safe(value: Any) -> Any:
    """Convert common workbook cell values to stable JSON-safe values."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _numeric(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(str(value).strip().replace(",", ""))
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def profile_rows(headers: list[str], rows: list[list[Any]]) -> dict[str, Any]:
    normalized = [str(h).strip() if h is not None else f"column_{i+1}" for i, h in enumerate(headers)]
    columns: list[dict[str, Any]] = []
    for index, name in enumerate(normalized):
        values = [row[index] if index < len(row) else None for row in rows]
        nonblank = [value for value in values if value is not None and str(value).strip() != ""]
        numeric_values = [value for value in (_numeric(v) for v in nonblank) if value is not None]
        distinct = Counter(str(value) for value in nonblank)
        item: dict[str, Any] = {
            "name": name,
            "nonblank_count": len(nonblank),
            "missing_count": len(values) - len(nonblank),
            "distinct_count": len(distinct),
        }
        if nonblank and len(numeric_values) / len(nonblank) >= 0.8:
            item["type"] = "numeric_like"
            item["numeric_summary"] = {
                "count": len(numeric_values),
                "mean": round(statistics.fmean(numeric_values), 8) if numeric_values else None,
                "median": round(statistics.median(numeric_values), 8) if numeric_values else None,
                "minimum": min(numeric_values) if numeric_values else None,
                "maximum": max(numeric_values) if numeric_values else None,
            }
        else:
            item["type"] = "categorical_or_text"
            if len(distinct) <= 25:
                item["top_values"] = [{"value": k, "count": v} for k, v in distinct.most_common(15)]
        columns.append(item)
    return {
        "row_count": len(rows),
        "column_count": len(normalized),
        "columns": columns,
        "preview_rows": [
            {normalized[i]: _json_safe(row[i] if i < len(row) else None) for i in range(len(normalized))}
            for row in rows[:5]
        ],
    }


def profile_file(path: Path) -> dict[str, Any]:
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            sample = handle.read(4096)
            handle.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
            except csv.Error:
                dialect = csv.excel
            reader = csv.reader(handle, dialect)
            rows = list(reader)
        if not rows:
            return {"format": "csv", "row_count": 0, "column_count": 0, "columns": []}
        return {"format": "csv", **profile_rows(rows[0], rows[1:])}
    if path.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook
        workbook = load_workbook(path, read_only=True, data_only=True)
        sheets = []
        for worksheet in workbook.worksheets:
            iterator = worksheet.iter_rows(values_only=True)
            first = next(iterator, None)
            if first is None:
                sheets.append({"sheet": worksheet.title, "row_count": 0, "column_count": 0, "columns": []})
                continue
            records = [list(row) for row in iterator]
            sheets.append({
                "sheet": worksheet.title,
                **profile_rows(list(first), records),
            })
        workbook.close()
        return {"format": "xlsx", "sheet_count": len(sheets), "sheets": sheets}
    return {"format": path.suffix.lower(), "status": "unsupported_profile_format"}


def main() -> dict[str, Any]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    profiles = []
    for record in manifest["files"]:
        path = ROOT / record["repository_path"]
        if not path.is_file():
            raise FileNotFoundError(path)
        result = profile_file(path)
        profiles.append({
            "accession": record["accession"],
            "file_name": record["file_name"],
            "file_sha256": record["file_sha256"],
            "category": record["category"],
            "subcategory": record["subcategory"],
            "profile": result,
        })
    report = {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source_manifest": "data/biology/osdr_processed_download_manifest.json",
        "status": "descriptive_table_profiles_complete",
        "file_count": len(profiles),
        "study_count": len({row["accession"] for row in profiles}),
        "files": profiles,
        "interpretation_limits": [
            "Profiles describe file shape, missingness and marginal numeric distributions only.",
            "They do not identify treatment effects or establish causal, clinical or planetary outcomes.",
            "Different assays, treatments, organism models and units are not pooled.",
            "RNA-seq unnormalized counts are not normalized expression values or differential-expression estimates.",
            "Study-specific protocols, sample mappings, units, controls and publication status must be reviewed before inferential analysis.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "files": report["file_count"], "studies": report["study_count"]}, indent=2))
    return report


if __name__ == "__main__":
    main()
