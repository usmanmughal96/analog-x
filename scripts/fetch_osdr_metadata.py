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


def count_file_records(payload: dict[str, Any] | list[Any], accession: str | None = None) -> int:
    """Count official legacy API file records under studies[OSD-ID].study_files."""
    if isinstance(payload, dict):
        studies = payload.get("studies")
        if isinstance(studies, dict):
            keys = [accession] if accession else []
            keys.extend(key for key in studies if key not in keys)
            for key in keys:
                study = studies.get(key) if key is not None else None
                if isinstance(study, dict):
                    files = study.get("study_files")
                    if isinstance(files, list):
                        return len(files)
        candidates = _file_list_candidates(payload)
    else:
        candidates = _file_list_candidates(payload)
    if not candidates:
        return 0
    candidates.sort(key=lambda item: (-item[0], -item[1]))
    return int(candidates[0][1])


def extract_metadata_summary(payload: dict[str, Any] | list[Any], accession: str) -> dict[str, Any]:
    """Create a small, inspectable summary from NASA's ISA-Tab metadata response."""
    if not isinstance(payload, dict):
        return {"status": "unexpected_metadata_root", "root_type": type(payload).__name__}
    study_map = payload.get("study") or {}
    study_root = study_map.get(accession) if isinstance(study_map, dict) else None
    study_entries = study_root.get("studies", []) if isinstance(study_root, dict) else []
    if not isinstance(study_entries, list):
        study_entries = []
    summaries = []
    for entry in study_entries:
        if not isinstance(entry, dict):
            continue
        assays = entry.get("assays", [])
        assay_names = []
        embedded_file_count = 0
        for assay in assays if isinstance(assays, list) else []:
            if not isinstance(assay, dict):
                continue
            assay_names.append(assay.get("filename") or assay.get("name") or "unnamed_assay")
            data_files = assay.get("dataFiles", [])
            if isinstance(data_files, list):
                embedded_file_count += len(data_files)
        materials = entry.get("materials") or {}
        samples = materials.get("samples", []) if isinstance(materials, dict) else []
        protocols = entry.get("protocols", [])
        publications = entry.get("publications", [])
        publication_statuses = []
        for publication in publications if isinstance(publications, list) else []:
            status = publication.get("status") if isinstance(publication, dict) else None
            if isinstance(status, dict) and status.get("annotationValue"):
                publication_statuses.append(status["annotationValue"])
        summaries.append({
            "title": entry.get("title"),
            "identifier": entry.get("identifier"),
            "public_release_date": entry.get("publicReleaseDate"),
            "submission_date": entry.get("submissionDate"),
            "assay_count": len(assays) if isinstance(assays, list) else 0,
            "assay_names": assay_names,
            "sample_count": len(samples) if isinstance(samples, list) else 0,
            "protocol_count": len(protocols) if isinstance(protocols, list) else 0,
            "embedded_assay_data_file_reference_count": embedded_file_count,
            "publication_statuses": publication_statuses,
        })
    return {
        "status": "study_metadata_parsed" if summaries else "study_metadata_record_missing_or_unparsed",
        "api_hits": payload.get("hits"),
        "api_version": study_root.get("version") if isinstance(study_root, dict) else None,
        "study_entry_count": len(summaries),
        "studies": summaries,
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
    declared_file_count: int | None = None
    # Live OSDR currently serves an empty page_number=0 response despite the
    # older docs describing zero-based paging. The official example response
    # reports page_number=1; request 1-based pages and persist the exact URLs.
    first_page = 1
    page_total: int | None = None
    for page in range(first_page, first_page + MAX_PAGES):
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
        record_count = count_file_records(payload, accession)
        if isinstance(payload, dict):
            studies_map = payload.get("studies") or {}
            study_payload = studies_map.get(accession) if isinstance(studies_map, dict) else None
            if isinstance(study_payload, dict):
                raw_file_count = study_payload.get("file_count")
                if raw_file_count is not None:
                    try:
                        declared_file_count = int(raw_file_count)
                    except (TypeError, ValueError):
                        declared_file_count = None
            raw_page_total = payload.get("page_total")
            if raw_page_total is not None:
                try:
                    page_total = int(raw_page_total)
                except (TypeError, ValueError):
                    page_total = None
        pages.append({
            "page": page,
            "url": files_url,
            "http_status": response.status_code,
            "response_sha256": sha256_bytes(response.content),
            "api_page_number": payload.get("page_number") if isinstance(payload, dict) else None,
            "api_page_total": page_total,
            "file_record_count": record_count,
            "payload": payload,
        })
        total_records += record_count
        if page_total is not None and page >= first_page + page_total - 1:
            break
        if page_total is None and record_count < PAGE_SIZE:
            break
    else:
        raise AcquisitionError(
            f"{accession} file inventory reached MAX_PAGES={MAX_PAGES}; pagination was not safely exhausted"
        )
    if declared_file_count is not None and total_records != declared_file_count:
        raise AcquisitionError(
            f"{accession} file inventory count mismatch: captured {total_records}, API declares {declared_file_count}"
        )

    inventory_status = (
        "verified_file_inventory"
        if declared_file_count is not None and total_records == declared_file_count and total_records > 0
        else "verified_empty_inventory"
        if declared_file_count == 0 and total_records == 0
        else "file_api_json_captured_but_count_not_verified"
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
            "summary": extract_metadata_summary(metadata_payload, accession),
            "payload": metadata_payload,
        },
        "files": {
            "page_size": PAGE_SIZE,
            "pages_fetched": len(pages),
            "file_record_count": total_records,
            "declared_file_count": declared_file_count,
            "page_numbering": "1-based (observed from live API response; page=0 returned hits=0)",
            "page_total": page_total,
            "inventory_status": inventory_status,
            "pagination_exhausted_by_short_final_page": pages[-1]["file_record_count"] < PAGE_SIZE,
            "pages": pages,
        },
        "interpretation_limits": [
            "The response SHA-256 hashes identify exact API response bytes captured by this workflow, not the underlying science-file bytes.",
            "The file endpoint is requested with 1-based page numbering because the live API returns hits=0 at page=0 and reports page_number=1 in its official response example; the discrepancy with older parameter docs is explicitly retained for review.",
            "A declared file_count must match the sum of study_files across all returned pages before the inventory is promoted as complete.",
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
        "status": "metadata_and_file_inventory_captured" if inventory_status in {"verified_file_inventory", "verified_empty_inventory"} else "file_api_response_captured_inventory_unclassified",
        "metadata_response_sha256": snapshot["metadata"]["response_sha256"],
        "file_pages": len(pages),
        "file_records": total_records,
        "declared_file_count": declared_file_count,
        "page_total": page_total,
        "inventory_status": inventory_status,
        "file_response_roots": [type(page["payload"]).__name__ for page in pages],
        "snapshot_path": snapshot_path,
    }



def resolve_workspace_path(path: Path) -> Path:
    """Resolve a CLI path under the repository root and reject path escape."""
    candidate = path.expanduser()
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    resolved = candidate.resolve()
    if not resolved.is_relative_to(ROOT):
        raise ValueError(f"OSDR acquisition output must remain under repository root: {path}")
    return resolved

def build_report() -> int:
    global OUTPUT_DIR, REPORT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=REGISTRY)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--sleep-seconds", type=float, default=0.15)
    args = parser.parse_args()

    args.registry = resolve_workspace_path(args.registry)
    args.output_dir = resolve_workspace_path(args.output_dir)
    args.report = resolve_workspace_path(args.report)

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

    unclassified = [item["accession"] for item in results if item.get("declared_file_count") is None or item.get("file_records", 0) != item.get("declared_file_count")]
    report_status = (
        "complete"
        if not errors and not unclassified and len(results) == len(studies)
        else "incomplete_file_inventory_unclassified"
        if not errors and unclassified and len(results) == len(studies)
        else "incomplete_fail_closed"
    )
    report = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X OSDR acquisition report",
        "retrieved_at_utc": retrieved_at,
        "status": report_status,
        "study_count_in_registry": len(studies),
        "study_count_captured": len(results),
        "total_file_records_discovered": sum(item["file_records"] for item in results),
        "unclassified_file_inventory_accessions": unclassified,
        "studies": results,
        "errors": errors,
        "not_done": [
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
        "total_file_records_discovered": report["total_file_records_discovered"],
        "errors": errors,
        "report_path": REPORT.relative_to(ROOT).as_posix(),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(build_report())
