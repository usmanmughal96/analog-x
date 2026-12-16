#!/usr/bin/env python3
"""Build a reproducible metadata/file-inventory snapshot for selected NASA OSDR studies.

This retrieves OSDR study metadata and file-list metadata only. It never downloads
raw omics, sequence, human or biological measurement files.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
SEED_PATH = ROOT / "data/osdr/life_support_study_seed.json"
OUTPUT_PATH = ROOT / "data/osdr/life_support_studies.json"
RAW_OUTPUT_PATH = ROOT / "data/osdr/life_support_api_raw.json.gz"
API_ROOT = "https://osdr.nasa.gov/osdr/data/osd"
PAGE_SIZE = 25
MAX_FILE_PAGES_PER_STUDY = 40
USER_AGENT = "ANALOG-X/1.0 (NASA OSDR public metadata inventory; no raw data downloads)"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _dict_values(value: Any):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from _dict_values(item)
    elif isinstance(value, list):
        for item in value:
            yield from _dict_values(item)


def extract_study_record(payload: Any, accession: str) -> dict[str, Any] | None:
    """Find the accession's study record across the documented OSDR response envelope."""
    target = accession.upper()
    if not isinstance(payload, dict):
        return None
    for envelope_key in ("study", "studies", "data", "result", "results"):
        envelope = payload.get(envelope_key)
        if isinstance(envelope, dict):
            for key, value in envelope.items():
                if str(key).upper() in {target, target.replace("-", "_")} and isinstance(value, dict):
                    return value
    for item in _dict_values(payload):
        for key, value in item.items():
            if str(key).upper() in {target, target.replace("-", "_")} and isinstance(value, dict):
                return value
    # Some API versions wrap the study record without the accession as the key.
    for item in _dict_values(payload):
        keys = {str(key).lower() for key in item}
        if {"title", "study", "accession"} & keys and any(target == str(v).upper() for v in item.values() if isinstance(v, str)):
            return item
    return None


def _file_name(item: dict[str, Any]) -> str | None:
    for key in ("fileName", "file_name", "filename", "name", "file"):
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _file_url(item: dict[str, Any]) -> str | None:
    for key in ("downloadUrl", "download_url", "fileUrl", "file_url", "url", "href", "filePath", "file_path", "path"):
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def extract_file_records(payload: Any) -> list[dict[str, Any]]:
    """Extract file metadata rows without assuming a single OSDR API envelope key."""
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in _dict_values(payload):
        name = _file_name(item)
        url = _file_url(item)
        lower_keys = {str(key).lower() for key in item}
        looks_like_file = bool(name) and (
            url is not None
            or any(token in key for key in lower_keys for token in ("size", "checksum", "md5", "category", "filetype", "extension"))
            or any(key in lower_keys for key in ("id", "fileid", "file_id", "accession"))
        )
        if not looks_like_file:
            continue
        record = {
            "file_name": name,
            "download_or_path": url,
            "file_id": item.get("id") or item.get("fileId") or item.get("file_id"),
            "size_bytes": item.get("fileSize") or item.get("file_size") or item.get("size"),
            "category": item.get("category") or item.get("fileCategory") or item.get("file_category"),
            "file_type": item.get("fileType") or item.get("file_type") or item.get("type"),
            "checksum": item.get("md5") or item.get("checksum"),
        }
        signature = str(record["file_id"] or record["download_or_path"] or record["file_name"])
        if signature not in seen:
            seen.add(signature)
            records.append(record)
    return records


def extract_total_hint(payload: Any) -> int | None:
    candidates = {"total", "totalhits", "total_hits", "totalcount", "total_count", "totalfiles", "total_files", "totalitems", "total_items"}
    if isinstance(payload, dict):
        for key, value in payload.items():
            if str(key).lower() in candidates and isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                return value
    return None


def create_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=4,
        connect=4,
        read=3,
        backoff_factor=1.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return session


def fetch_json(session: Any, url: str, *, timeout: tuple[int, int] = (20, 90)) -> tuple[Any, int, str]:
    response = session.get(url, timeout=timeout)
    status = int(getattr(response, "status_code", 200))
    text = getattr(response, "text", "")
    if status < 200 or status >= 300:
        raise RuntimeError(f"HTTP {status}: {str(text)[:1200]}")
    payload = response.json()
    if isinstance(payload, dict) and payload.get("error"):
        raise RuntimeError(str(payload.get("message") or payload.get("reason") or payload.get("error"))[:1200])
    return payload, status, getattr(response, "url", url)


def retrieve_study(seed: dict[str, Any], session: Any, page_size: int = PAGE_SIZE) -> tuple[dict[str, Any], dict[str, Any]]:
    accession = str(seed["accession"])
    numeric_id = int(seed["numeric_id"])
    metadata_url = f"{API_ROOT}/meta/{numeric_id}"
    file_base = f"{API_ROOT}/files/{numeric_id}/"
    raw: dict[str, Any] = {"accession": accession, "metadata": None, "file_pages": []}
    record = dict(seed)

    try:
        metadata, status, actual_url = fetch_json(session, metadata_url)
        study_record = extract_study_record(metadata, accession)
        raw["metadata"] = metadata
        raw["metadata_http_status"] = status
        record["metadata_api"] = {
            "state": "retrieved" if study_record is not None else "response_without_accession_record",
            "url": actual_url,
            "http_status": status,
            "response_sha256": sha256_bytes(canonical_json(metadata)),
            "record_keys": sorted(study_record.keys()) if study_record else [],
        }
        if study_record is None:
            record["metadata_error"] = "Metadata API returned JSON but the expected accession record was not found."
    except Exception as exc:
        record["metadata_api"] = {"state": "unavailable", "url": metadata_url, "error": f"{type(exc).__name__}: {exc}"[:1500]}
        record["metadata_error"] = record["metadata_api"]["error"]
        study_record = None

    file_records: list[dict[str, Any]] = []
    file_total_hint: int | None = None
    pagination_complete = False
    file_state = "not_attempted"
    file_error: str | None = None
    file_pages: list[dict[str, Any]] = []

    for page in range(MAX_FILE_PAGES_PER_STUDY):
        url = f"{file_base}?page={page}&size={page_size}&all_files=true"
        try:
            payload, status, actual_url = fetch_json(session, url)
            items = extract_file_records(payload)
            total_hint = extract_total_hint(payload)
            if total_hint is not None:
                file_total_hint = total_hint
            raw_page = {
                "page": page,
                "url": actual_url,
                "http_status": status,
                "response_sha256": sha256_bytes(canonical_json(payload)),
                "response": payload,
            }
            raw["file_pages"].append(raw_page)
            file_pages.append({"page": page, "returned_file_records": len(items), "http_status": status})
            before = len(file_records)
            known = {str(x.get("file_id") or x.get("download_or_path") or x.get("file_name")) for x in file_records}
            for item in items:
                signature = str(item.get("file_id") or item.get("download_or_path") or item.get("file_name"))
                if signature not in known:
                    known.add(signature)
                    file_records.append(item)
            added = len(file_records) - before
            if len(items) == 0:
                # An empty first page may mean there are no visible files or that
                # the response schema changed. Never label an unknown list as zero.
                file_state = "empty_or_unparsed_response"
                pagination_complete = page == 0 and file_total_hint == 0
                break
            if file_total_hint is not None and len(file_records) >= file_total_hint:
                file_state = "complete"
                pagination_complete = True
                break
            if len(items) < page_size:
                file_state = "complete"
                pagination_complete = True
                break
            if added == 0:
                file_state = "pagination_stalled_duplicate_page"
                break
        except Exception as exc:
            file_error = f"{type(exc).__name__}: {exc}"[:1500]
            file_state = "unavailable"
            break
    else:
        file_state = "max_pages_reached"

    if pagination_complete and file_state == "complete":
        file_state = "complete"
    elif file_state == "not_attempted":
        file_state = "unavailable"

    record["file_inventory"] = {
        "state": file_state,
        "pages_requested": len(file_pages),
        "page_size": page_size,
        "file_records_extracted": len(file_records),
        "reported_total_files": file_total_hint,
        "pagination_complete": pagination_complete,
        "page_audit": file_pages,
        "error": file_error,
        "files": file_records,
        "raw_responses_preserved": True,
    }
    record["retrieval_status"] = (
        "metadata_and_file_inventory_complete"
        if study_record is not None and file_state == "complete" and pagination_complete
        else ("metadata_retrieved_file_inventory_incomplete" if study_record is not None else "metadata_unavailable")
    )
    return record, raw


def build_catalog(seed: dict[str, Any], session: Any, retrieved_at_utc: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    if seed.get("project") != "ANALOG-X OSDR life-support and space-crops evidence catalogue":
        raise ValueError("Unexpected OSDR seed project identifier")
    studies = seed.get("studies")
    if not isinstance(studies, list) or not studies:
        raise ValueError("OSDR study seed must contain a non-empty study list")
    accessions = [str(item.get("accession", "")).upper() for item in studies]
    if len(accessions) != len(set(accessions)) or any(not value.startswith("OSD-") for value in accessions):
        raise ValueError("OSDR study accessions must be unique OSDR identifiers")

    records: list[dict[str, Any]] = []
    raw_records: list[dict[str, Any]] = []
    for study in studies:
        record, raw = retrieve_study(study, session)
        records.append(record)
        raw_records.append(raw)

    metadata_ok = sum(row.get("metadata_api", {}).get("state") == "retrieved" for row in records)
    inventory_ok = sum(row.get("file_inventory", {}).get("state") == "complete" and row.get("file_inventory", {}).get("pagination_complete") for row in records)
    status = "complete_metadata_inventory" if metadata_ok == len(studies) and inventory_ok == len(studies) else (
        "partial_metadata_inventory" if metadata_ok or inventory_ok else "unavailable"
    )
    generated = retrieved_at_utc or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    catalog = {
        "schema_version": "1.0.0",
        "project": seed["project"],
        "catalogue_state": status,
        "generated_at_utc": generated,
        "study_count": len(records),
        "metadata_success_count": metadata_ok,
        "file_inventory_complete_count": inventory_ok,
        "raw_archive": {
            "path": "data/osdr/life_support_api_raw.json.gz",
            "sha256": None,
            "contains": "Original OSDR metadata responses and paginated file-inventory JSON responses; no raw science files.",
        },
        "provenance": seed.get("provenance", {}),
        "interpretation_contract": seed.get("interpretation_contract", {}),
        "studies": records,
        "limitations": [
            "This is a metadata and file-inventory catalogue, not a scientific reanalysis of the underlying omics, crop, microbial or physiological data.",
            "The first-party OSDR API is the authority for current study versions and files; verify the study page and file-level licence before reuse.",
            "No raw sequencing or biological measurement files are downloaded by this workflow.",
            "OSD-750 uses lunar regolith simulant in a ground study, not lunar regolith on the Moon.",
            "OSD-772 and OSD-773 are ISS spaceflight studies; the flight environment and crop-system scope do not directly represent a lunar or Mars surface habitat.",
            "OSD-895 is an Antarctic Earth-based space-analogue greenhouse; Earth gravity, atmosphere and radiation differ from the Moon and Mars.",
            "OSD-948 is a suborbital, short-duration plant-response study; it does not establish long-duration plant adaptation.",
            "This biological evidence layer does not change terrain candidate rankings or prove a planetary site is suitable for agriculture.",
        ],
    }
    raw_bundle = {
        "schema_version": "1.0.0",
        "provider": "NASA Open Science Data Repository",
        "retrieved_at_utc": generated,
        "records": raw_records,
    }
    return catalog, raw_bundle


def write_outputs(catalog: dict[str, Any], raw_bundle: dict[str, Any], output: Path, raw_output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    raw_output.parent.mkdir(parents=True, exist_ok=True)
    raw_bytes = canonical_json(raw_bundle)
    with raw_output.open("wb") as target:
        with gzip.GzipFile(fileobj=target, mode="wb", filename="", mtime=0) as stream:
            stream.write(raw_bytes)
    catalog["raw_archive"]["sha256"] = sha256_bytes(raw_output.read_bytes())
    output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, default=SEED_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    parser.add_argument("--raw-output", type=Path, default=RAW_OUTPUT_PATH)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    if not args.seed.is_file():
        raise SystemExit(f"OSDR seed not found: {args.seed}")
    seed = json.loads(args.seed.read_text(encoding="utf-8"))
    catalog, raw_bundle = build_catalog(seed, create_session())
    write_outputs(catalog, raw_bundle, args.output, args.raw_output)
    summary = {
        "catalogue_state": catalog["catalogue_state"],
        "study_count": catalog["study_count"],
        "metadata_success_count": catalog["metadata_success_count"],
        "file_inventory_complete_count": catalog["file_inventory_complete_count"],
        "studies": [
            {
                "accession": row["accession"],
                "metadata_state": row.get("metadata_api", {}).get("state"),
                "file_inventory_state": row.get("file_inventory", {}).get("state"),
                "files": row.get("file_inventory", {}).get("file_records_extracted"),
                "reported_total_files": row.get("file_inventory", {}).get("reported_total_files"),
                "file_error": row.get("file_inventory", {}).get("error"),
            }
            for row in catalog["studies"]
        ],
        "output": str(args.output),
        "raw_output": str(args.raw_output),
        "raw_sha256": catalog["raw_archive"]["sha256"],
    }
    print(json.dumps(summary, indent=2))
    if args.require_complete and catalog["catalogue_state"] != "complete_metadata_inventory":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
