#!/usr/bin/env python3
"""Create assay-specific structural profiles for the D2D CSV pilot.

This deliberately reports data shape, missingness, numeric ranges and potential
identifier columns. It does not join samples, pool payloads or estimate effects.
"""
from __future__ import annotations

import csv
import json
import math
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/biology/osdr_challenge_download_manifest.json"
OUTPUT = ROOT / "data/biology/osdr_challenge_processed_data_profile.json"


def numeric(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        v = float(str(value).strip().replace(",", ""))
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def identifier_like(name: str) -> bool:
    key = name.strip().lower().replace(" ", "_")
    return any(token in key for token in (
        "sample", "subject", "specimen", "experiment", "payload",
        "harvest", "treatment", "organism_part", "tissue", "flight",
        "control", "plate", "replicate", "id", "barcode"
    ))


def profile_csv(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(handle, dialect=dialect)
        headers = [str(x).strip() for x in (reader.fieldnames or [])]
        rows = list(reader)
    columns = []
    for name in headers:
        values = [row.get(name) for row in rows]
        populated = [v for v in values if v is not None and str(v).strip() != ""]
        nums = [x for x in (numeric(v) for v in populated) if x is not None]
        distinct = Counter(str(v).strip() for v in populated)
        col: dict[str, Any] = {
            "name": name,
            "nonblank_count": len(populated),
            "missing_count": len(rows) - len(populated),
            "distinct_count": len(distinct),
            "identifier_like_name": identifier_like(name),
        }
        if populated and len(nums) / len(populated) >= 0.8:
            col["type"] = "numeric_like"
            col["numeric_summary"] = {
                "count": len(nums),
                "mean": round(statistics.fmean(nums), 8) if nums else None,
                "median": round(statistics.median(nums), 8) if nums else None,
                "minimum": min(nums) if nums else None,
                "maximum": max(nums) if nums else None,
            }
        else:
            col["type"] = "categorical_or_text"
            if len(distinct) <= 30:
                col["top_values"] = [
                    {"value": value, "count": count}
                    for value, count in distinct.most_common(20)
                ]
        columns.append(col)
    return {
        "format": "csv",
        "row_count": len(rows),
        "column_count": len(headers),
        "columns": columns,
        "identifier_like_columns": [c["name"] for c in columns if c["identifier_like_name"]],
    }


def build_profile() -> dict[str, Any]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("status") != "downloaded_and_sha256_verified":
        raise ValueError("D2D manifest must be downloaded_and_sha256_verified")
    files = []
    for record in manifest.get("files", []):
        path = ROOT / record["repository_path"]
        if not path.is_file():
            raise FileNotFoundError(path)
        data = path.read_bytes()
        import hashlib
        digest = hashlib.sha256(data).hexdigest()
        if digest != record["file_sha256"] or len(data) != record["downloaded_bytes"]:
            raise ValueError(f"Downloaded table checksum/size changed: {record['file_name']}")
        profile = profile_csv(path)
        files.append({
            **{k: record.get(k) for k in (
                "accession", "file_name", "payload_hint", "category", "subcategory",
                "repository_path", "file_sha256", "downloaded_bytes"
            )},
            "profile": profile,
        })
    columns_by_study: dict[str, set[str]] = {}
    for record in files:
        columns_by_study.setdefault(record["accession"], set()).update(
            c["name"].strip().lower() for c in record["profile"]["columns"]
        )
    shared_names: dict[str, list[str]] = {}
    study_ids = sorted(columns_by_study)
    for i, first in enumerate(study_ids):
        for second in study_ids[i+1:]:
            common = sorted(columns_by_study[first] & columns_by_study[second])
            if common:
                shared_names[f"{first}__{second}"] = common
    return {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "descriptive_profiles_complete_inference_not_started",
        "source_manifest": "data/biology/osdr_challenge_download_manifest.json",
        "file_count": len(files),
        "study_count": len({x["accession"] for x in files}),
        "studies": sorted({x["accession"] for x in files}),
        "files": files,
        "potential_shared_header_names": shared_names,
        "join_policy": "Matching header names are only candidate metadata keys. No sample join is performed until identifier semantics and ISA metadata are manually verified.",
        "interpretation_limits": [
            "This profile is structural/descriptive and does not estimate treatment effects or infer causality.",
            "OSD-655/OSD-780 VEG-04 datasets are published and must not be re-presented as a novel single-study result.",
            "OSD-745 payload tables remain separate; no payload-level pooling is performed.",
            "Plate counts are culturable burden under the study method, not pathogen identification or a food-safety certification.",
            "No row-level join is performed between nutrition and plate-count files.",
            "OSD-412 remains metadata-only; no raw FASTQ/16S processing is performed.",
            "No unpublished D2D proposal hypothesis or result is included in this public profile."
        ],
    }


if __name__ == "__main__":
    report = build_profile()
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "file_count": report["file_count"],
        "study_count": report["study_count"],
        "potential_shared_header_pairs": len(report["potential_shared_header_names"]),
    }, indent=2))
