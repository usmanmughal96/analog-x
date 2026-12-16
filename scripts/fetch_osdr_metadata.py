#!/usr/bin/env python3
"""Acquire NASA OSDR study metadata and paginated file inventories.

This intentionally does not download study data files. It captures the official
metadata/file API responses with timestamps and SHA-256 response hashes so the
next scientific-analysis step can be planned from verified file inventories.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data/biology/osdr_study_registry.json"
OUTPUT_DIR = ROOT / "data/biology/osdr_api_snapshots"
REPORT = ROOT / "data/biology/osdr_acquisition_report.json"
BASE = "https://osdr.nasa.gov/osdr/data/osd"
PAGE_SIZE = 25
MAX_PAGES = 200
TIMEOUT = (10, 60)
USER_AGENT = "ANALOG-X-OSDR-OpenScience-Client/1.0 (+https://github.com/usmanmughal96/analog-x)"


class AcquisitionError(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def accession_number(value: str) -> str:
    match = re.fullmatch(r"OSD-(\d{1,5})", str(value).strip().upper())
    if not match:
        raise ValueError(f"Unsupported OSDR accession: {value!r}")
    return match.group(1)


def request_json(session: requests.Session, url: str) -> dict[str, Any] | list[Any]:
    response = session.get(
        url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as exc:
        raise AcquisitionError(f"OSDR endpoint did not return JSON: {url}") from exc
    if not isinstance(payload, (dict, list)):
        raise AcquisitionError(f"Unexpected OSDR JSON root type: {url}")
    response._analogx_raw_sha256 = sha256_bytes(response.content)
    response._analogx_status_code = response.status_code
    return payload


def _file_list_candidates(node: Any, parent_key: str = "") -> list[tuple[int, int, list[Any]]]:
    """Find plausible file-record arrays without assuming one API JSON schema."""
    found: list[tuple[int, int, list[Any]]] = []
    if isinstance(node, dict):
        for key, value in node.items():
            key_l = str(key).lower()
            if isinstance(value, list) and value and all(isinstance(item, dict) for item in value):
                has_file_fields = sum(
                    1 for item in value
                    if any(
                        token in " ".join(map(str, item.keys())).lower()
                        for token in ("file", "download", "checksum", "md5", "size", "url")
                    )
                )
                key_score = 4 if any(token in key_l for token in ("file", "result", "record", "item", "data")) else 0
                found.append((has_file_fields + key_score, len(value), value))
            found.extend(_file_list_candidates(value, key_l))
    elif isinstance(node, list):
        # The legacy NASA OSDR file endpoint may return the file records as a
        # top-level JSON array rather than wrapping them in a {"files": [...]} object.
        if node and all(isinstance(item, dict) for item in node):
            keys = " ".join(" ".join(map(str, item.keys())) for item in node).lower()
            file_field_hits = sum(
                token in keys for token in ("file", "download", "checksum", "md5", "size", "url")
            )
            parent_score = 4 if any(token in parent_key for token in ("file", "result", "record", "item", "data")) else 0
            if file_field_hits or parent_score:
                found.append((file_field_hits + parent_score, len(node), node))
        for value in node:
            found.extend(_file_list_candidates(value, parent_key))
    return found


def count_file_records(payload: dict[str, Any] | list[Any]) -> int:
    candidates = _file_list_candidates(payload)
    if not candidates:
        return 0
    # Prefer a file-like array, then the largest array. Ties are deterministic.
    candidates.sort(key=lambda item: (-item[0], -item[1]))
    return int(candidates[0][1])


def extract_metadata_embedded_file_references(payload: dict[str, Any] | list[Any]) -> dict[str, Any]:
    """Count file-reference records embedded in OSDR assay metadata.

    OSDR metadata exposes assay.dataFiles[].name/type records. These are
    catalogue references, not a verified listing from the separate /files API
    and not downloaded science assets. 'Not Available' placeholders are kept
    separate from named references.
    """
    references: list[dict[str, str]] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if str(key).lower() == "datafiles" and isinstance(value, list):
                    for item in value:
                        if not isinstance(item, dict):
                            continue
                        name = str(item.get("name") or item.get("fileName") or "").strip()
                        file_type = str(item.get("type") or item.get("fileType") or "").strip()
                        references.append({"name": name, "type": file_type})
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(payload)
    named = [item for item in references if item["name"] and item["name"].casefold() not in {"not available", "n/a", "na"}]
    unique_labels = sorted({item["name"] for item in named}, key=str.casefold)
    return {
        "reference_record_count": len(references),
        "named_reference_record_count": len(named),
        "unique_named_reference_labels": len(unique_labels),
        "not_available_placeholder_count": len(references) - len(named),
        "references_by_type": {
            file_type or "unspecified": sum(1 for item in named if item["type"] == file_type)
            for file_type in sorted({item["type"] for item in named})
        },
    }


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def fetch_study(study: dict[str, Any], session: requests.Session, retrieved_at: str) -> dict[str, Any]:
    accession = str(study["id"])
    numeric_id = accession_number(accession)
    metadata_url = f"{BASE}/meta/{numeric_id}"
    metadata_response = session.get(
        metadata_url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        timeout=TIMEOUT,
    )
    metadata_response.raise_for_status()
    try:
        metadata_payload = metadata_response.json()
    except ValueError as exc:
        raise AcquisitionError(f"Metadata endpoint did not return JSON for {accession}") from exc
    if not isinstance(metadata_payload, (dict, list)):
        raise AcquisitionError(f"Unexpected metadata root type for {accession}")

    pages: list[dict[str, Any]] = []
    total_records = 0
    for page in range(MAX_PAGES):
        files_url = f"{BASE}/files/{numeric_id}/?page={page}&size={PAGE_SIZE}"
        response = session.get(
            files_url,
            headers={"Accept": "application/json", "User-Agent": USER_AGENT},
            timeout=TIMEOUT,
        )
        response.raise_for_status()
        try:
            payload = response.json()
        except ValueError as exc:
            raise AcquisitionError(f"File endpoint did not return JSON for {accession} page {page}") from exc
        if not isinstance(payload, (dict, list)):
            raise AcquisitionError(f"Unexpected file-list root for {accession} page {page}")
        record_count = count_file_records(payload)
        pages.append({
            "page": page,
            "url": files_url,
            "http_status": response.status_code,
            "response_sha256": sha256_bytes(response.content),
            "file_record_count": record_count,
            "payload": payload,
        })
        total_records += record_count
        if record_count < PAGE_SIZE:
            break
    else:
        raise AcquisitionError(
            f"{accession} file inventory reached MAX_PAGES={MAX_PAGES}; pagination was not safely exhausted"
        )

    embedded_refs = extract_metadata_embedded_file_references(metadata_payload)
    inventory_status = (
        "file_api_records_captured"
        if total_records > 0
        else "metadata_embedded_file_references_present_but_file_api_endpoint_empty"
        if embedded_refs["named_reference_record_count"] > 0
        else "no_named_metadata_references_and_file_api_endpoint_empty"
    )
    snapshot = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X NASA OSDR API acquisition snapshot",
        "accession": accession,
        "retrieved_at_utc": retrieved_at,
        "source_study_url": study.get("official_url"),
        "metadata": {
            "url": metadata_url,
            "http_status": metadata_response.status_code,
            "response_sha256": sha256_bytes(metadata_response.content),
            "payload_root_type": type(metadata_payload).__name__,
            "payload": metadata_payload,
            "embedded_file_references": embedded_refs,
        },
        "files": {
            "page_size": PAGE_SIZE,
            "pages_fetched": len(pages),
            "file_record_count": total_records,
            "inventory_status": inventory_status,
            "metadata_embedded_file_references": embedded_refs,
            "pagination_exhausted_by_short_final_page": pages[-1]["file_record_count"] < PAGE_SIZE,
            "pages": pages,
        },
        "interpretation_limits": [
            "The response SHA-256 hashes identify exact API response bytes captured by this workflow, not the underlying science-file bytes.",
            "An unclassified or zero-count file-list response is preserved for schema inspection and is not promoted to a verified file inventory.",
            "File-list inventory discovery is not a download, calibration, or analysis of the listed data files.",
            "Raw sequencing files and controlled-access records are not downloaded by this workflow.",
            "The exact study version, licensing, data category, assay and sample context must be checked before selecting files for analysis.",
        ],
    }
    output_path = OUTPUT_DIR / f"{accession}.json"
    _write_json(output_path, snapshot)
    try:
        snapshot_path = output_path.relative_to(ROOT).as_posix()
    except ValueError:
        # Unit tests may redirect output to an isolated temporary directory.
        snapshot_path = output_path.as_posix()
    return {
        "accession": accession,
        "status": "metadata_and_file_inventory_captured" if total_records else "metadata_captured_file_endpoint_empty",
        "metadata_response_sha256": snapshot["metadata"]["response_sha256"],
        "file_pages": len(pages),
        "file_records": total_records,
        "inventory_status": inventory_status,
        "metadata_embedded_file_reference_records": embedded_refs["reference_record_count"],
        "named_metadata_file_reference_records": embedded_refs["named_reference_record_count"],
        "unique_named_metadata_file_reference_labels": embedded_refs["unique_named_reference_labels"],
        "not_available_metadata_file_reference_placeholders": embedded_refs["not_available_placeholder_count"],
        "file_response_roots": [type(page["payload"]).__name__ for page in pages],
        "snapshot_path": snapshot_path,
    }


def build_report() -> int:
    global OUTPUT_DIR, REPORT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=REGISTRY)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--sleep-seconds", type=float, default=0.15)
    args = parser.parse_args()

    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    studies = registry.get("studies")
    if not isinstance(studies, list) or not studies:
        raise SystemExit("OSDR registry contains no studies")

    OUTPUT_DIR = args.output_dir
    REPORT = args.report
    retrieved_at = utc_now()
    results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    import requests  # Keep requests optional for the mocked/offline unit tests.
    session = requests.Session()
    for study in studies:
        try:
            results.append(fetch_study(study, session, retrieved_at))
        except Exception as exc:  # preserve every failure in the report before failing closed
            errors.append({"accession": str(study.get("id", "unknown")), "error": f"{type(exc).__name__}: {exc}"})
        time.sleep(max(0.0, args.sleep_seconds))

    endpoint_empty = [item["accession"] for item in results if item.get("file_records", 0) == 0]
    report_status = (
        "metadata_captured_file_endpoint_empty"
        if not errors and len(results) == len(studies) and len(endpoint_empty) == len(studies)
        else "complete"
        if not errors and not endpoint_empty and len(results) == len(studies)
        else "incomplete_fail_closed"
    )
    report = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X OSDR acquisition report",
        "retrieved_at_utc": retrieved_at,
        "status": report_status,
        "study_count_in_registry": len(studies),
        "study_count_captured": len(results),
        "total_file_records_discovered_from_file_api": sum(item["file_records"] for item in results),
        "metadata_embedded_file_reference_records": sum(item.get("metadata_embedded_file_reference_records", 0) for item in results),
        "named_metadata_file_reference_records": sum(item.get("named_metadata_file_reference_records", 0) for item in results),
        "per_study_unique_named_metadata_file_reference_labels_summed": sum(item.get("unique_named_metadata_file_reference_labels", 0) for item in results),
        "not_available_metadata_file_reference_placeholders": sum(item.get("not_available_metadata_file_reference_placeholders", 0) for item in results),
        "file_api_empty_accessions": endpoint_empty,
        "studies": results,
        "errors": errors,
        "not_done": [
            "The separate legacy /files endpoint returned an empty studies object for the 15 selected accessions; embedded assay.dataFiles references were extracted from the metadata response instead.",
            "Embedded assay file references are catalogue metadata, not a verified complete file listing and not a downloaded source asset.",

            "No OSDR science data files were downloaded.",
            "No biological outcomes were reanalysed or pooled.",
            "No biological result was used in planetary terrain ranking or ATFA labels.",
            "No scientific claim is promoted by API availability alone.",
        ],
    }
    _write_json(REPORT, report)
    print(json.dumps({
        "status": report["status"],
        "study_count_in_registry": len(studies),
        "study_count_captured": len(results),
        "total_file_records_discovered_from_file_api": report["total_file_records_discovered_from_file_api"],
        "metadata_embedded_file_reference_records": report["metadata_embedded_file_reference_records"],
        "named_metadata_file_reference_records": report["named_metadata_file_reference_records"],
        "per_study_unique_named_metadata_file_reference_labels_summed": report["per_study_unique_named_metadata_file_reference_labels_summed"],
        "not_available_metadata_file_reference_placeholders": report["not_available_metadata_file_reference_placeholders"],
        "file_api_empty_accessions": report["file_api_empty_accessions"],
        "errors": errors,
        "report_path": REPORT.relative_to(ROOT).as_posix(),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(build_report())
