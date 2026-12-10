#!/usr/bin/env python3
"""Validate future ANALOG-X field measurement bundles without inventing observations."""
from __future__ import annotations

import argparse
import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "data/field_validation/measurement_bundle.json"
OUTPUT = ROOT / "data/field_validation/measurement_validation.json"
UTC_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")
SHA256_PATTERN = re.compile(r"^[a-fA-F0-9]{64}$")
CALIBRATED_STATES = {"calibrated", "field_check_passed"}
REVIEW_STATES = {"not_reviewed", "needs_revision", "independently_reviewed"}


def valid_utc(value: Any) -> bool:
    if not isinstance(value, str) or not UTC_PATTERN.fullmatch(value):
        return False
    try:
        datetime.fromisoformat(value[:-1] + "+00:00")
        return True
    except ValueError:
        return False


def finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _unique_records(records: list[dict[str, Any]], key: str, label: str, errors: list[str]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for i, record in enumerate(records):
        value = record.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{label}[{i}]: {key} is required")
            continue
        if value in result:
            errors.append(f"{label}[{i}]: duplicate {key} {value}")
        else:
            result[value] = record
    return result


def validate_bundle(bundle: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required_arrays = ("observations", "instruments", "samples", "raw_files")
    for name in required_arrays:
        if not isinstance(bundle.get(name), list):
            errors.append(f"{name} must be an array")
    if errors:
        return errors

    observations = bundle["observations"]
    instruments = bundle["instruments"]
    samples = bundle["samples"]
    raw_files = bundle["raw_files"]
    if bundle.get("schema_version") != "1.0.0":
        errors.append("schema_version must be 1.0.0")
    if bundle.get("project") != "ANALOG-X Field Measurement Bundle":
        errors.append("project identifier is invalid")
    if bundle.get("status") not in {"not_started", "field_observed_unreviewed", "independently_reviewed"}:
        errors.append("status is invalid")
    created_at = bundle.get("created_at_utc")
    empty_not_started_template = (
        bundle.get("status") == "not_started"
        and not observations
        and not instruments
        and not samples
        and not raw_files
    )
    if created_at is None:
        if not empty_not_started_template:
            errors.append("created_at_utc is required once records exist or status leaves not_started")
    elif not valid_utc(created_at):
        errors.append("created_at_utc must be an ISO 8601 UTC timestamp ending in Z")

    instrument_map = _unique_records(instruments, "instrument_id", "instruments", errors)
    sample_map = _unique_records(samples, "sample_id", "samples", errors)
    raw_map = _unique_records(raw_files, "raw_file_id", "raw_files", errors)
    _unique_records(observations, "observation_id", "observations", errors)

    for instrument_id, instrument in instrument_map.items():
        status = instrument.get("calibration_status")
        if status not in {"calibrated", "field_check_passed", "out_of_calibration", "not_calibrated", "not_applicable"}:
            errors.append(f"instrument {instrument_id}: invalid calibration_status")
        if status == "calibrated":
            if not valid_utc(instrument.get("calibration_date_utc")):
                errors.append(f"instrument {instrument_id}: calibrated instrument requires calibration_date_utc")
            if not instrument.get("calibration_reference"):
                errors.append(f"instrument {instrument_id}: calibrated instrument requires calibration_reference")
        if status == "field_check_passed" and not instrument.get("field_check_result"):
            errors.append(f"instrument {instrument_id}: field_check_passed requires field_check_result")

    for sample_id, sample in sample_map.items():
        if not valid_utc(sample.get("collection_time_utc")):
            errors.append(f"sample {sample_id}: collection_time_utc must be explicit UTC")
        if not sample.get("permission_reference"):
            errors.append(f"sample {sample_id}: permission_reference is required")
        if not isinstance(sample.get("chain_of_custody_events"), list) or not sample["chain_of_custody_events"]:
            errors.append(f"sample {sample_id}: chain_of_custody_events must be non-empty")
        else:
            for event_index, event in enumerate(sample["chain_of_custody_events"]):
                if not valid_utc(event.get("event_time_utc")):
                    errors.append(f"sample {sample_id}: chain event {event_index} requires an explicit UTC timestamp")
                for field in ("event_id", "from_person", "to_person", "action", "seal_condition"):
                    if not event.get(field):
                        errors.append(f"sample {sample_id}: chain event {event_index} missing {field}")
        for raw_id in sample.get("raw_file_ids", []):
            if raw_id not in raw_map:
                errors.append(f"sample {sample_id}: unregistered raw_file_id {raw_id}")
        if sample.get("depth_top_cm") is not None and sample.get("depth_bottom_cm") is not None:
            if sample["depth_bottom_cm"] < sample["depth_top_cm"]:
                errors.append(f"sample {sample_id}: depth_bottom_cm is less than depth_top_cm")

    for raw_id, raw in raw_map.items():
        if not SHA256_PATTERN.fullmatch(str(raw.get("sha256", ""))):
            errors.append(f"raw file {raw_id}: sha256 must be 64 hexadecimal characters")
        if not valid_utc(raw.get("captured_at_utc")):
            errors.append(f"raw file {raw_id}: captured_at_utc must be explicit UTC")
        if raw.get("is_original_unmodified") is not True:
            errors.append(f"raw file {raw_id}: original raw files must remain unmodified")

    for i, obs in enumerate(observations):
        tag = f"observations[{i}]"
        if not obs.get("station_id") or not obs.get("candidate_id"):
            errors.append(f"{tag}: station_id and candidate_id are required")
        for field in ("observed_at_utc", "measurement_time_utc"):
            if not valid_utc(obs.get(field)):
                errors.append(f"{tag}: {field} must be an ISO 8601 UTC timestamp ending in Z")
        if not isinstance(obs.get("observer_ids"), list) or not obs["observer_ids"]:
            errors.append(f"{tag}: observer_ids must be non-empty")
        if obs.get("review_status") not in REVIEW_STATES:
            errors.append(f"{tag}: invalid review_status")

        geo = obs.get("geolocation", {})
        lat, lon = geo.get("latitude_wgs84_deg"), geo.get("longitude_wgs84_deg")
        if lat is not None and (not finite_number(lat) or not -90 <= lat <= 90):
            errors.append(f"{tag}: invalid latitude_wgs84_deg")
        if lon is not None and (not finite_number(lon) or not -180 <= lon <= 180):
            errors.append(f"{tag}: invalid longitude_wgs84_deg")
        accuracy = geo.get("horizontal_accuracy_m")
        if accuracy is not None and (not finite_number(accuracy) or accuracy <= 0):
            errors.append(f"{tag}: horizontal_accuracy_m must be positive")
        if geo.get("coordinate_method") in {"multi_frequency_gnss", "rtk", "ppk", "static_gnss"}:
            linked = set(obs.get("instrument_ids") or [])
            if not linked:
                errors.append(f"{tag}: GNSS position requires a registered receiver instrument")
        for instrument_id in obs.get("instrument_ids") or []:
            if instrument_id not in instrument_map:
                errors.append(f"{tag}: unregistered instrument_id {instrument_id}")
        for sample_id in obs.get("sample_ids") or []:
            if sample_id not in sample_map:
                errors.append(f"{tag}: unregistered sample_id {sample_id}")
        for photo_id in obs.get("photo_ids") or []:
            if photo_id not in raw_map:
                errors.append(f"{tag}: photo_id {photo_id} has no raw-file manifest record")

        measurements = obs.get("measurements", [])
        if not isinstance(measurements, list):
            errors.append(f"{tag}: measurements must be an array")
            measurements = []
        seen_measurements: set[str] = set()
        for j, measurement in enumerate(measurements):
            mtag = f"{tag}.measurements[{j}]"
            mid = measurement.get("measurement_id")
            if not isinstance(mid, str) or not mid or mid in seen_measurements:
                errors.append(f"{mtag}: measurement_id is missing or duplicated within the observation")
            seen_measurements.add(mid)
            if not valid_utc(measurement.get("measured_at_utc")):
                errors.append(f"{mtag}: measured_at_utc must be explicit UTC")
            status = measurement.get("status")
            if status not in {"measured", "not_measured", "failed", "inaccessible", "not_applicable"}:
                errors.append(f"{mtag}: invalid status")
            if status == "measured":
                if measurement.get("value") is None or not measurement.get("unit"):
                    errors.append(f"{mtag}: measured record requires a value and unit")
                if not measurement.get("method_or_standard"):
                    errors.append(f"{mtag}: measured record requires method_or_standard")
                if measurement.get("measurement_type") == "quantitative_instrument":
                    instrument_id = measurement.get("instrument_id")
                    if instrument_id not in instrument_map:
                        errors.append(f"{mtag}: quantitative measurement requires a registered instrument")
                    elif instrument_map[instrument_id].get("calibration_status") not in CALIBRATED_STATES:
                        errors.append(f"{mtag}: quantitative measurement instrument is not calibrated/field-checked")
                    if not isinstance(measurement.get("uncertainty"), dict):
                        errors.append(f"{mtag}: quantitative measurement requires an uncertainty record")
                    else:
                        uncertainty = measurement["uncertainty"]
                        if not finite_number(uncertainty.get("value")) or uncertainty["value"] < 0:
                            errors.append(f"{mtag}: uncertainty.value must be finite and non-negative")
                        if not uncertainty.get("unit") or not uncertainty.get("method"):
                            errors.append(f"{mtag}: uncertainty requires unit and method")
                if measurement.get("measurement_type") == "laboratory_result" and measurement.get("sample_id") not in sample_map:
                    errors.append(f"{mtag}: laboratory_result requires a registered sample")
            elif measurement.get("value") is not None:
                errors.append(f"{mtag}: non-measured status must not contain a numeric/result value")

            replicate_kind = measurement.get("replicate_kind")
            if replicate_kind in {"technical_repeat", "field_duplicate", "independent_station"}:
                if not measurement.get("repeat_group_id") or not isinstance(measurement.get("replicate_index"), int):
                    errors.append(f"{mtag}: repeat records require repeat_group_id and integer replicate_index")
            if replicate_kind == "independent_station" and not obs.get("station_id"):
                errors.append(f"{mtag}: independent_station replicate requires station_id")

        if obs.get("review_status") == "independently_reviewed":
            review = obs.get("review")
            if not isinstance(review, dict):
                errors.append(f"{tag}: independently_reviewed requires a separate review record")
            else:
                for field in ("reviewer_id", "qualification", "affiliation", "review_time_utc", "review_scope", "evidence_refs", "conflict_of_interest", "decision"):
                    if review.get(field) in (None, "", []):
                        errors.append(f"{tag}: review missing {field}")
                if not valid_utc(review.get("review_time_utc")):
                    errors.append(f"{tag}: review.review_time_utc must be explicit UTC")

    if bundle.get("status") == "not_started" and observations:
        errors.append("status not_started is inconsistent with non-empty observations")
    if observations and bundle.get("status") == "not_started":
        errors.append("non-empty observations require field_observed_unreviewed or independently_reviewed status")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", default=str(BUNDLE))
    args = parser.parse_args()
    path = Path(args.bundle)
    if not path.is_absolute():
        path = ROOT / path
    bundle = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_bundle(bundle)
    if errors:
        print("\n".join(errors))
        return 1
    print(f"Field measurement bundle structure is valid; observations={len(bundle['observations'])}, instruments={len(bundle['instruments'])}, samples={len(bundle['samples'])}, raw_files={len(bundle['raw_files'])}.")
    if not bundle["observations"]:
        print("STATUS: not_started — schema/template validation is not fieldwork or physical validation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
