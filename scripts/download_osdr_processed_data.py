#!/usr/bin/env python3
"""Download a small, explicitly allow-listed set of public processed OSDR tables.

Only visible, non-restricted, tabular outputs from OSD-750, OSD-767 and OSD-1018
are selected. Raw FASTQ/BAM/large count files are excluded. Every downloaded
file is checked against NASA's declared byte size and SHA-256 hashed.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_DIR = ROOT / "data/biology/osdr_api_snapshots"
OUTPUT_DIR = ROOT / "data/biology/osdr_downloads"
REPORT_PATH = ROOT / "data/biology/osdr_processed_download_manifest.json"
BASE_URL = "https://osdr.nasa.gov"
MAX_FILE_SIZE = 5_000_000
MAX_TOTAL_BYTES = 15_000_000

ALLOWLIST = {
    "OSD-750": {
        "LSDS-165_Photosynthesis_Goyer2026_Data3_TRANSFORMED.csv",
        "LSDS-165_Photosynthesis_Data_S3.xlsx",
        "LSDS-165_PlantGrowth_Data_S2.xlsx",
        "LSDS-165_PlantGrowth_Goyer2026_Data2_TRANSFORMED.csv",
        "OSD-750_sup_Data_S9.xlsx",
        "LSDS-165_PlantGrowth_TableS7.csv",
        "LSDS-165_PlantGrowth_Goyer2026_TableS7_TRANSFORMED.csv",
        "OSD-750_sup_Goyer2026_Data9_TRANSFORMED.csv",
        "LSDS-165_multispectral-image-analysis_Data_S4.xlsx",
        "LSDS-165_multispectral-image-analysis_Data_S1.xlsx",
        "LSDS-165_multispectral-image-analysis_Goyer2026_Data4_TRANSFORMED.csv",
        "LSDS-165_multispectral-image-analysis_Goyer2026_Data1_TRANSFORMED.csv",
        "GLDS-667_metabolomics_Data_S8.xlsx",
        "GLDS-667_metabolomics_Data_S7.xlsx",
    },
    "OSD-767": {
        "GLDS-709_rna_seq_bulkRNASeq_v2_runsheet.csv",
        "GLDS-709_rna_seq_qc_metrics_GLbulkRNAseq.csv",
        "GLDS-709_rna_seq_RSEM_Unnormalized_Counts_GLbulkRNAseq.csv",
        "GLDS-709_rna_seq_STAR_Unnormalized_Counts_GLbulkRNAseq.csv",
    },
    "OSD-1018": {
        "LSDS-185_Balance_Beam_Adkins2023_TRANSFORMED.csv",
        "LSDS-185_Balance_Beam_Adkins2023_Submitted.xlsx",
    },
}


class DownloadError(RuntimeError):
    pass


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_file_records(accession: str) -> list[dict[str, Any]]:
    path = SNAPSHOT_DIR / f"{accession}.json"
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    if snapshot.get("files", {}).get("inventory_status") not in {"verified_file_inventory", "verified_empty_inventory"}:
        raise DownloadError(f"{accession} file inventory is not verified")
    records: list[dict[str, Any]] = []
    for page in snapshot.get("files", {}).get("pages", []):
        payload = page.get("payload") or {}
        studies = payload.get("studies") if isinstance(payload, dict) else {}
        study = studies.get(accession) if isinstance(studies, dict) else None
        if isinstance(study, dict) and isinstance(study.get("study_files"), list):
            records.extend(study["study_files"])
    if len(records) != snapshot["files"].get("declared_file_count"):
        raise DownloadError(f"{accession} file records do not match the verified API count")
    return records


def select_records() -> list[tuple[str, dict[str, Any]]]:
    selected: list[tuple[str, dict[str, Any]]] = []
    for accession, wanted in ALLOWLIST.items():
        records = load_file_records(accession)
        by_name = {str(row.get("file_name")): row for row in records}
        missing = sorted(wanted - set(by_name))
        if missing:
            raise DownloadError(f"{accession} allow-listed file records are missing: {missing}")
        for name in sorted(wanted):
            row = by_name[name]
            if row.get("restricted") not in (False, 0, "false", "False", None):
                raise DownloadError(f"Refusing restricted file {accession}/{name}")
            if row.get("visible") is not True:
                raise DownloadError(f"Refusing hidden or unverified-visible file {accession}/{name}")
            if not re.search(r"\.(csv|xlsx)$", name, re.I):
                raise DownloadError(f"Refusing non-tabular extension {name}")
            size = int(row.get("file_size") or 0)
            if size <= 0 or size > MAX_FILE_SIZE:
                raise DownloadError(f"File size outside allow-list policy for {name}: {size}")
            category = str(row.get("category") or "").strip()
            subcategory = str(row.get("subcategory") or "").strip()
            if name.startswith("GLDS-709_") and "GeneLab Processed RNA-Seq Files" not in category:
                raise DownloadError(f"Unexpected category for {name}: {category}")
            if name.startswith("LSDS-185_") and "Tabular Result Files" not in subcategory:
                raise DownloadError(f"Unexpected category for {name}: {category}/{subcategory}")
            selected.append((accession, row))
    return selected


def download_selected(session: Any | None = None) -> dict[str, Any]:
    if session is None:
        import requests
        session = requests.Session()
    selected = select_records()
    files: list[dict[str, Any]] = []
    total_bytes = 0
    retrieved = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    for accession, row in selected:
        name = str(row["file_name"])
        remote_url = str(row["remote_url"])
        url = urljoin(BASE_URL, remote_url)
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "osdr.nasa.gov":
            raise DownloadError(f"Unexpected OSDR download host for {name}: {url}")
        response = session.get(
            url,
            headers={"Accept": "*/*", "User-Agent": "ANALOG-X-OSDR-OpenScience-Client/1.0"},
            timeout=(10, 120),
        )
        response.raise_for_status()
        data = response.content
        expected = int(row["file_size"])
        if len(data) != expected:
            raise DownloadError(f"{name}: downloaded {len(data)} bytes, NASA inventory declares {expected}")
        if len(data) > MAX_FILE_SIZE or total_bytes + len(data) > MAX_TOTAL_BYTES:
            raise DownloadError(f"Download budget exceeded at {name}")
        destination = OUTPUT_DIR / accession / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        digest = sha256_bytes(data)
        total_bytes += len(data)
        files.append({
            "accession": accession,
            "file_name": name,
            "category": str(row.get("category") or "").strip(),
            "subcategory": str(row.get("subcategory") or "").strip(),
            "source_url": url,
            "remote_url": remote_url,
            "http_status": response.status_code,
            "declared_file_size_bytes": expected,
            "downloaded_bytes": len(data),
            "file_sha256": digest,
            "restricted": bool(row.get("restricted")),
            "visible": row.get("visible"),
            "repository_path": destination.relative_to(ROOT).as_posix(),
        })
    report = {
        "schema_version": "1.0.0",
        "project": "ANALOG-X curated NASA OSDR processed-table download manifest",
        "retrieved_at_utc": retrieved,
        "status": "downloaded_and_sha256_verified",
        "selected_studies": sorted(ALLOWLIST),
        "selected_file_count": len(files),
        "total_downloaded_bytes": total_bytes,
        "policy": {
            "only_allowlisted_files": True,
            "only_visible_nonrestricted_records": True,
            "tabular_formats_only": ["csv", "xlsx"],
            "maximum_single_file_bytes": MAX_FILE_SIZE,
            "maximum_total_bytes": MAX_TOTAL_BYTES,
            "raw_fastq_bam_and_large_count_archives_downloaded": False,
        },
        "rights_and_citation": {
            "repository": "NASA Open Science Data Repository",
            "source": "https://osdr.nasa.gov/bio/repo/",
            "rights_note": "Only records marked visible and not restricted in the NASA API were downloaded. Per-file terms and attribution remain authoritative; cite the OSD accession and original study authors.",
            "citation_guidance": "NASA OSDR was accessed on the recorded retrieval date. Cite each study by accession and its original publication where available.",
        },
        "interpretation_limits": [
            "A SHA-256 verifies the downloaded bytes against the captured local artifact; it does not establish scientific validity.",
            "Files from different assays or studies are not pooled by this workflow.",
            "Unnormalized RNA-seq count tables are retained as count matrices and are not interpreted as normalized expression or differential-expression results.",
            "The study publication status and model system must be considered before biological conclusions are drawn.",
        ],
        "files": files,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "selected_file_count": report["selected_file_count"],
        "total_downloaded_bytes": report["total_downloaded_bytes"],
        "manifest": REPORT_PATH.relative_to(ROOT).as_posix(),
    }, indent=2))
    return report


if __name__ == "__main__":
    try:
        download_selected()
    except Exception as exc:
        print(f"OSDR curated download failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
