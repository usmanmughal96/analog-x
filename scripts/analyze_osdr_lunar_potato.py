#!/usr/bin/env python3
"""Create a reproducible descriptive brief from selected NASA OSDR tables.

This is a transparent regrouping of an already published OSD-750 harvest table
plus sample-design accounting for OSD-767/OSD-1018. It does not run inferential
tests, normalize RNA-seq counts, pool studies, or make a lunar crop-viability claim.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/biology/osdr_processed_download_manifest.json"
PROFILE = ROOT / "data/biology/osdr_processed_data_profile.json"
OUTPUT = ROOT / "data/biology/osdr_lunar_potato_analysis.json"
POTATO_FILE = "LSDS-165_PlantGrowth_Goyer2026_Data2_TRANSFORMED.csv"
RNA_RUNSHEET = "GLDS-709_rna_seq_bulkRNASeq_v2_runsheet.csv"
BEHAVIOUR_FILE = "LSDS-185_Balance_Beam_Adkins2023_TRANSFORMED.csv"
SAMPLE_RE = re.compile(r"SAM_EXP1_HARVEST_74DAP_(ADK|LMS)_(00|15|30)_([A-F])$")

TREATMENTS = {
    "ADK": {"medium": "Adkins-series sandy soil (Earth control)", "analogue_class": "terrestrial_control"},
    "LMS": {"medium": "LMS-1E lunar mare regolith simulant", "analogue_class": "lunar_regolith_simulant"},
}
COMPOST_LABELS = {"00": 0, "15": 15, "30": 30}
METRICS = {
    "total_wet_biomass": "g",
    "total_tuber_wet_biomass": "g",
    "harvest_index": "%",
    "number_of_tubers": "count",
}


class AnalysisError(RuntimeError):
    pass


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def numeric(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip()
    if not text or text.startswith("<"):
        return None
    try:
        number = float(text.replace(",", ""))
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def describe(values: list[float]) -> dict[str, Any]:
    ordered = sorted(values)
    if not ordered:
        return {"n": 0, "mean": None, "median": None, "sample_sd": None, "minimum": None, "maximum": None}
    return {
        "n": len(ordered),
        "mean": round(statistics.fmean(ordered), 4),
        "median": round(statistics.median(ordered), 4),
        "sample_sd": round(statistics.stdev(ordered), 4) if len(ordered) > 1 else None,
        "minimum": round(ordered[0], 4),
        "maximum": round(ordered[-1], 4),
    }


def load_manifest() -> dict[str, Any]:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if data.get("status") != "downloaded_and_sha256_verified":
        raise AnalysisError("OSDR processed-data manifest is not in the verified download state")
    if data.get("selected_file_count") != 20:
        raise AnalysisError("Expected the committed 20-file curated subset")
    return data


def verified_path(manifest: dict[str, Any], accession: str, filename: str) -> tuple[Path, dict[str, Any]]:
    found = [
        row for row in manifest.get("files", [])
        if row.get("accession") == accession and row.get("file_name") == filename
    ]
    if len(found) != 1:
        raise AnalysisError(f"Expected exactly one manifest entry for {accession}/{filename}; found {len(found)}")
    record = found[0]
    path = ROOT / record["repository_path"]
    if not path.is_file():
        raise FileNotFoundError(path)
    if path.stat().st_size != record["downloaded_bytes"]:
        raise AnalysisError(f"Local byte count differs from manifest for {accession}/{filename}")
    digest = sha256(path)
    if digest != record["file_sha256"]:
        raise AnalysisError(f"Local SHA-256 differs from manifest for {accession}/{filename}")
    return path, record


def analyze_potato_harvest(path: Path, expected_sample_count: int | None = None) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, float]]] = {}
    seen_samples: set[str] = set()
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"Sample Name", *METRICS.keys()}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise AnalysisError("OSD-750 harvest table is missing expected sample or outcome columns")
        for row in reader:
            sample_id = str(row.get("Sample Name") or "").strip()
            if sample_id in seen_samples:
                raise AnalysisError(f"Duplicate harvest sample ID: {sample_id}")
            seen_samples.add(sample_id)
            match = SAMPLE_RE.fullmatch(sample_id)
            if not match:
                continue
            medium_code, compost_code, replicate = match.groups()
            key = f"{medium_code}_{compost_code}"
            record: dict[str, float] = {}
            for metric in METRICS:
                value = numeric(row.get(metric))
                if value is not None:
                    record[metric] = value
            record["__replicate_index"] = float(ord(replicate) - ord("A") + 1)
            grouped.setdefault(key, []).append(record)

    required_groups = {f"{medium}_{compost}" for medium in ("ADK", "LMS") for compost in ("00", "15", "30")}
    if set(grouped) != required_groups:
        raise AnalysisError(f"OSD-750 harvest groups differ from the published six-treatment design: {sorted(grouped)}")
    if expected_sample_count is not None and len(seen_samples) != expected_sample_count:
        raise AnalysisError(
            f"Expected {expected_sample_count} sample rows in the selected OSD-750 harvest table; got {len(seen_samples)}"
        )

    summaries: list[dict[str, Any]] = []
    for medium in ("ADK", "LMS"):
        for compost in ("00", "15", "30"):
            key = f"{medium}_{compost}"
            rows = grouped[key]
            entry: dict[str, Any] = {
                "group_id": key,
                "medium_code": medium,
                "medium": TREATMENTS[medium]["medium"],
                "analogue_class": TREATMENTS[medium]["analogue_class"],
                "vermicompost_volume_percent": COMPOST_LABELS[compost],
                "replicate_count": len(rows),
                "outcomes": {},
            }
            for metric, unit in METRICS.items():
                values = [row[metric] for row in rows if metric in row]
                entry["outcomes"][metric] = {"unit": unit, **describe(values)}
            summaries.append(entry)

    comparisons: list[dict[str, Any]] = []
    by_key = {row["group_id"]: row for row in summaries}
    for compost in ("00", "15", "30"):
        earth = by_key[f"ADK_{compost}"]["outcomes"]["total_tuber_wet_biomass"]["mean"]
        lunar = by_key[f"LMS_{compost}"]["outcomes"]["total_tuber_wet_biomass"]["mean"]
        comparisons.append({
            "vermicompost_volume_percent": COMPOST_LABELS[compost],
            "metric": "total_tuber_wet_biomass",
            "unit": "g",
            "adkins_earth_control_mean": earth,
            "lms_1e_simulant_mean": lunar,
            "absolute_difference_lms_minus_adkins": round(lunar - earth, 4) if earth is not None and lunar is not None else None,
            "lms_as_percent_of_adkins_mean": round(100 * lunar / earth, 2) if earth not in (None, 0) and lunar is not None else None,
            "interpretation": "Descriptive group-mean contrast only; no inferential test is calculated by ANALOG-X.",
        })

    return {
        "source_file": "data/biology/osdr_downloads/OSD-750/" + POTATO_FILE,
        "source_study": "OSD-750",
        "source_doi": "10.26030/w56j-2d69",
        "paper_url": "https://doi.org/10.1038/s41526-026-00668-z",
        "paper_title": "Growth and molecular responses of potato to lunar regolith simulants",
        "experiment": "Experiment 1: LMS-1E / Adkins-series soil with 0%, 15% or 30% (v/v) vermicompost; harvest at 74 days after planting.",
        "treatment_map_source": "Published methods in Handy et al. (2026), sections 'Experiment 1: Determination of optimal LRS/compost ratio' and 'Growth conditions'.",
        "row_count": len(seen_samples),
        "groups": summaries,
        "tuber_biomass_comparisons": comparisons,
        "limits": [
            "This script reproduces group-wise descriptive statistics from the 27 records in one submitted harvest table; it does not reproduce the article's ANOVA/Tukey inferential analysis.",
            "Replicate counts are unequal (3–6 per group) because not all plants emerged; report n separately for every treatment.",
            "The table is Experiment 1 (LMS-1E and Adkins soil with 0%, 15% or 30% vermicompost) and must not be confused with Experiment 2's five distinct simulants amended with 5% vermicompost.",
            "LMS-1E is a lunar mare simulant, not actual returned lunar regolith; greenhouse conditions do not reproduce lunar gravity, radiation, vacuum, dust charging or thermal cycling.",
            "Results are not evidence that unamended lunar soil can support crops; the study found strong biomass restriction in unamended LMS-1E.",
            "The output is descriptive and study-specific; no cross-study pooling, causal re-estimation or planetary crop-viability score is calculated."
        ],
    }


def summarize_iss_tomato_design(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    required = {"Sample Name", "Factor Value[Spaceflight]", "Factor Value[light regimen]", "Factor Value[Organism Part]"}
    if not rows or not required.issubset(rows[0]):
        raise AnalysisError("OSD-767 RNA-seq runsheet is missing factor columns")
    dimensions = {
        "spaceflight_status": Counter(row["Factor Value[Spaceflight]"] for row in rows),
        "light_regimen": Counter(row["Factor Value[light regimen]"] for row in rows),
        "organism_part": Counter(row["Factor Value[Organism Part]"] for row in rows),
    }
    crosswalk = Counter(
        (row["Factor Value[Spaceflight]"], row["Factor Value[light regimen]"], row["Factor Value[Organism Part]"])
        for row in rows
    )
    return {
        "source_file": "data/biology/osdr_downloads/OSD-767/" + RNA_RUNSHEET,
        "source_study": "OSD-767",
        "organism": "Solanum lycopersicum",
        "sample_record_count": len(rows),
        "unique_sample_names": len({row["Sample Name"] for row in rows}),
        "factor_counts": {name: dict(counter) for name, counter in dimensions.items()},
        "spaceflight_light_tissue_crosswalk": [
            {"spaceflight_status": a, "light_regimen": b, "organism_part": c, "sample_records": count}
            for (a, b, c), count in sorted(crosswalk.items())
        ],
        "limits": [
            "This is a sample-design crosswalk, not a gene-expression result.",
            "The two downloaded count matrices are explicitly unnormalized; no normalization, differential-expression testing, or gene ranking is performed.",
            "Spaceflight and ground-control observations are distinct sample groups; sample records are not to be treated as independent organisms without the study's experimental-unit mapping."
        ],
    }


def summarize_behavioural_file(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise AnalysisError("OSD-1018 behavioural table is empty")
    return {
        "source_file": "data/biology/osdr_downloads/OSD-1018/" + BEHAVIOUR_FILE,
        "source_study": "OSD-1018",
        "record_count": len(rows),
        "column_count": len(rows[0]),
        "limits": [
            "The selected file is a descriptive balance-beam table from a rat model.",
            "Rat motor-behaviour measures are not astronaut clinical, crew-performance or human precision-health outcomes.",
            "This step does not estimate a treatment effect."
        ],
    }


def main() -> dict[str, Any]:
    manifest = load_manifest()
    potato_path, potato_record = verified_path(manifest, "OSD-750", POTATO_FILE)
    runsheet_path, runsheet_record = verified_path(manifest, "OSD-767", RNA_RUNSHEET)
    behaviour_path, behaviour_record = verified_path(manifest, "OSD-1018", BEHAVIOUR_FILE)
    report = {
        "schema_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "descriptive_osdr_analyses_complete",
        "source_download_manifest": "data/biology/osdr_processed_download_manifest.json",
        "source_manifest_file_count": manifest["selected_file_count"],
        "source_manifest_total_bytes": manifest["total_downloaded_bytes"],
        "source_file_verification": [
            {"accession": accession, "file_name": filename, "sha256_verified": True, "file_sha256": record["file_sha256"]}
            for accession, filename, record in [
                ("OSD-750", POTATO_FILE, potato_record),
                ("OSD-767", RNA_RUNSHEET, runsheet_record),
                ("OSD-1018", BEHAVIOUR_FILE, behaviour_record),
            ]
        ],
        "lunar_potato_experiment_1": analyze_potato_harvest(potato_path, expected_sample_count=27),
        "iss_tomato_experiment_design": summarize_iss_tomato_design(runsheet_path),
        "precision_health_behavioural_data": summarize_behavioural_file(behaviour_path),
        "interpretation": [
            "ANALOG-X has reproduced descriptive group summaries from one NASA OSDR lunar-regolith-simulant potato harvest table and two study-design / behavioural data subsets.",
            "Only the published paper's own analyses can support its reported statistical significance; this script does not recalculate ANOVA, Tukey, differential expression or causal effects.",
            "The OSDR evidence layer is a mission-sustainability extension and is kept out of Earth-Moon-Mars terrain rankings and ATFA scores.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "potato_harvest_rows": report["lunar_potato_experiment_1"]["row_count"],
        "osd767_sample_records": report["iss_tomato_experiment_design"]["sample_record_count"],
        "osd1018_behaviour_records": report["precision_health_behavioural_data"]["record_count"],
        "output": OUTPUT.relative_to(ROOT).as_posix(),
    }, indent=2))
    return report


if __name__ == "__main__":
    main()
