#!/usr/bin/env python3
"""Audit the distinction between field-method planning and actual field evidence."""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_field_measurements import validate_bundle

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "science/field_validation_protocol.json"
MATRIX = ROOT / "data/field_validation/equipment_method_matrix.json"
CAMPAIGN = ROOT / "data/field_validation/campaign_plan.json"
LEGACY_LEDGER = ROOT / "data/field_validation/observations.json"
MEASUREMENT_BUNDLE = ROOT / "data/field_validation/measurement_bundle.json"
OUTPUT = ROOT / "data/field_validation/measurement_readiness.json"


def read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Required field evidence input missing: {path.relative_to(ROOT)}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path.relative_to(ROOT)}")
    return value


def git_blob_sha1(path: Path) -> str:
    relative = path.relative_to(ROOT).as_posix()
    return subprocess.run(
        ["git", "rev-parse", f"HEAD:{relative}"],
        cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def build_readiness(
    protocol: dict[str, Any],
    matrix: dict[str, Any],
    campaign: dict[str, Any],
    legacy: dict[str, Any],
    bundle: dict[str, Any],
) -> dict[str, Any]:
    domains = matrix.get("measurement_domains", [])
    planned = campaign.get("candidate_campaigns", [])
    legacy_rows = legacy.get("observations", [])
    observations = bundle.get("observations", [])
    instruments = bundle.get("instruments", [])
    samples = bundle.get("samples", [])
    raw_files = bundle.get("raw_files", [])
    required_governance = campaign.get("governance", {}).get("no_fieldwork_without", [])
    matrix_gates = matrix.get("required_release_gates", matrix.get("gates", []))
    bundle_errors = validate_bundle(bundle)
    if bundle_errors:
        raise ValueError("Measurement bundle failed validation: " + "; ".join(bundle_errors))
    domain_counts: dict[str, int] = {}
    for observation in observations:
        for measurement in observation.get("measurements", []):
            if measurement.get("status") == "measured":
                domain = measurement.get("domain", "other")
                domain_counts[domain] = domain_counts.get(domain, 0) + 1

    if not isinstance(domains, list) or not domains:
        raise ValueError("Equipment/method matrix has no measurement domains")
    if not isinstance(planned, list):
        raise ValueError("Campaign plan candidate_campaigns must be an array")

    domain_records = [{
        "domain_id": item.get("id"),
        "name": item.get("name"),
        "priority": item.get("priority"),
        "required_field_count": len(item.get("required_fields", [])),
        "equipment_plan_present": bool(item.get("equipment")),
        "method_plan_present": bool(item.get("method")),
        "calibration_plan_present": bool(item.get("calibration_or_check")),
        "repeat_plan_present": bool(item.get("repeat_design")),
        "actual_measurement_records": domain_counts.get(item.get("id"), 0),
    } for item in domains]

    planned_stations = sum(len(item.get("station_design", [])) for item in planned)
    governance_checks = [{
        "requirement": requirement,
        "documented_in_project_field_record": False,
        "status": "not_documented",
    } for requirement in required_governance]

    actual = {
        "legacy_field_observations": len(legacy_rows),
        "structured_observations": len(observations),
        "instrument_register_records": len(instruments),
        "sample_records": len(samples),
        "raw_file_manifest_records": len(raw_files),
        "independently_reviewed_observations": sum(
            1 for item in observations if item.get("review_status") == "independently_reviewed"
        ),
        "gnss_measurements": domain_counts.get("gnss_geodesy", 0),
        "soil_sediment_samples": len(samples),
        "grain_size_measurements": domain_counts.get("grain_size", 0),
        "mineralogy_spectral_records": domain_counts.get("mineralogy_geochemistry", 0),
        "vegetation_biocrust_records": domain_counts.get("vegetation_biocrust", 0),
        "roughness_slope_records": domain_counts.get("surface_roughness_slope", 0),
        "moisture_records": domain_counts.get("moisture", 0),
        "temperature_weather_records": domain_counts.get("temperature_meteorology", 0),
        "geotechnical_mobility_measurements": domain_counts.get("geotechnical_mobility", 0),
        "calibration_records": sum(
            1 for item in instruments
            if item.get("calibration_status") in {"calibrated", "field_check_passed"}
        ),
        "repeat_measurement_records": sum(
            1 for observation in observations
            for measurement in observation.get("measurements", [])
            if measurement.get("replicate_kind") in {"technical_repeat", "field_duplicate"}
        ),
    }
    fieldwork_authorized = (
        bool(required_governance)
        and all(item["documented_in_project_field_record"] for item in governance_checks)
        and bool(instruments)
    )

    return {
        "schema_version": "1.0.0",
        "project": "ANALOG-X Field Measurement Readiness",
        "status": "planning_complete_fieldwork_not_started",
        "source_fingerprints": {
            "protocol_git_blob_sha1": git_blob_sha1(PROTOCOL),
            "equipment_matrix_git_blob_sha1": git_blob_sha1(MATRIX),
            "campaign_plan_git_blob_sha1": git_blob_sha1(CAMPAIGN),
            "legacy_ledger_git_blob_sha1": git_blob_sha1(LEGACY_LEDGER),
            "measurement_bundle_git_blob_sha1": git_blob_sha1(MEASUREMENT_BUNDLE),
        },
        "planning_state": {
            "protocol_present": True,
            "measurement_domains": domain_records,
            "measurement_domain_count": len(domains),
            "candidate_campaign_count": len(planned),
            "preplanned_station_count": planned_stations,
            "campaign_plan_status": campaign.get("status"),
            "equipment_matrix_status": matrix.get("status"),
            "protocol_validation_states": protocol.get("validation_states", []),
            "release_gate_descriptions": matrix_gates,
        },
        "field_governance": {
            "required_before_fieldwork": required_governance,
            "checks": governance_checks,
            "fieldwork_authorized": fieldwork_authorized,
            "interpretation": "No written permits, local security clearance, named field lead/emergency plan, site risk approval or instrument calibration records are supplied in this repository. This is a documentation gap, not evidence that approvals do not exist outside the project record.",
        },
        "actual_field_evidence": actual,
        "readiness": {
            "method_and_equipment_plan_complete": all(
                item["equipment_plan_present"] and item["method_plan_present"]
                and item["calibration_plan_present"] and item["repeat_plan_present"]
                for item in domain_records
            ),
            "fieldwork_authorized": fieldwork_authorized,
            "measurement_bundle_schema_present": (ROOT / "data/field_validation/measurement_record_schema.json").is_file(),
            "measurement_bundle_structural_validation_passed": not bundle_errors,
            "actual_site_observations_collected": len(legacy_rows) > 0 or len(observations) > 0,
            "instruments_registered": len(instruments) > 0,
            "calibration_records_present": actual["calibration_records"] > 0,
            "samples_collected": len(samples) > 0,
            "raw_files_with_sha256_manifested": len(raw_files) > 0,
            "independent_field_scientist_review_received": actual["independently_reviewed_observations"] > 0,
        },
        "hard_boundaries": [
            "A field equipment matrix and campaign plan are preparation, not fieldwork.",
            "A valid empty measurement bundle is a template, not a physical observation.",
            "Institutional SUPARCO/APSCO field activities are not ANALOG-X-owned field measurements.",
            "GNSS, samples, grain size, mineralogy/spectra, vegetation/biocrust, roughness/slope, moisture and temperature remain unmeasured until captured with instrument/method provenance.",
            "Do not claim independent field validation, mineral resources, water/ice abundance, planetary equivalence, landing safety or rover traversability from the current field status.",
            "Geotechnical and mobility-surrogate measurements remain unmeasured until recorded under the supplementary protocol with instrument/calibration provenance.",
        ],
        "next_actions": [
            "Obtain and archive site-specific land access, protected-area/environmental, local security and travel approvals where applicable.",
            "Assign a competent field lead and safety/emergency plan; keep Hispar restricted to a qualified glacier team with separate hazard controls.",
            "Create the instrument register with make/model/serial, calibration certificates or field-check records and UTC clock verification.",
            "Freeze the station/transect plan and protocol version before measurements.",
            "Capture GNSS coordinates and accuracy, repeat observations, calibration checks, raw files and SHA-256 records using the measurement bundle contract.",
            "Collect soil/sediment samples only with permission and complete chain of custody; distinguish field data from laboratory results.",
            "Run both field validators and obtain independent field-scientist review before any independently_reviewed status.",
            "Use the geotechnical mobility protocol only after a separate field/facility risk assessment, competent lead, instrument checks and written permission; record penetration, shear, density or controlled soil-bin trials only when actually performed.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail when the committed field-readiness report is stale.")
    args = parser.parse_args()
    report = build_readiness(
        read_json(PROTOCOL),
        read_json(MATRIX),
        read_json(CAMPAIGN),
        read_json(LEGACY_LEDGER),
        read_json(MEASUREMENT_BUNDLE),
    )
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != payload:
            raise SystemExit("Field measurement readiness is stale; run python scripts/audit_field_measurement_readiness.py")
        print(json.dumps({"status": report["status"], "readiness": report["readiness"], "actual_field_evidence": report["actual_field_evidence"]}, indent=2))
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload, encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": report["status"],
        "measurement_domains": report["planning_state"]["measurement_domain_count"],
        "planned_stations": report["planning_state"]["preplanned_station_count"],
        "actual_field_evidence": report["actual_field_evidence"],
        "readiness": report["readiness"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
