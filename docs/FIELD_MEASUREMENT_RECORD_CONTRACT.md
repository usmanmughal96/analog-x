# Field measurement record contract and readiness

**Status:** the measurement plan and capture contract are prepared; no ANALOG-X field observations have been collected or imported.

## What is already planned

The current equipment/method matrix contains ten measurement domains: GNSS geodesy; soil/sediment sampling; grain size; mineralogy/geochemistry; vegetation/biocrust; surface roughness/slope; moisture; air/surface temperature and meteorology; repeat/calibration; and sample/time/file provenance. The campaign plan has four candidate campaigns and twelve preplanned station slots. Those are planning records only.

## Structured data contract

- `data/field_validation/measurement_record_schema.json` defines the station/observation, measurement, instrument, sample, chain-of-custody, raw-file and independent-review record structures.
- `data/field_validation/measurement_bundle.json` is an intentionally empty container. Its creation timestamp remains null until a real bundle event is recorded. It contains no GNSS readings, instrument values, sample records or raw files.
- `scripts/validate_field_measurements.py` validates timestamps, coordinate ranges, instrument registration, calibration status, measurement units and methods, uncertainty, repeat grouping, sample permissions/custody, raw-file SHA-256 and separate reviewer provenance.
- `scripts/validate_field_observations.py` remains the existing legacy-ledger validator; the structured contract complements rather than silently overwrites the older capture workflow.

Example commands:

```bash
python scripts/validate_field_observations.py
python scripts/validate_field_measurements.py
python scripts/audit_field_measurement_readiness.py
python scripts/audit_field_measurement_readiness.py --check
```

The empty structured bundle should validate as an empty template while explicitly reporting zero observations. A valid empty template is not fieldwork.

## Record separation and quality rules

1. **Position:** WGS84 latitude/longitude, horizontal accuracy, coordinate method, reference frame/epoch, height value and vertical reference; do not treat DEM and GNSS heights as interchangeable.
2. **Instrument reading:** method/standard, timestamp, unit, measured value or an explicit non-measured status, instrument ID, calibration/field-check state and uncertainty/detection limit.
3. **Repeat design:** technical repeats, field duplicates and independent-station replicates use distinct types and repeat-group IDs. Technical repeats must not inflate the independent sample count.
4. **Sample custody:** every sample needs station/candidate link, material, depth, method, time, collector, permission reference, container/seal and append-only custody events.
5. **Raw files:** original photos, spectra and instrument exports remain unmodified. Record SHA-256 and derived-file lineage. Never replace raw data with a processed image.
6. **Expert review:** the independent reviewer, qualification, affiliation, review time, scope, conflict declaration and cited evidence are separate from the measurement. Review does not upgrade an unrelated property or establish planetary equivalence.

## Current completion state

| Area | Planning | Actual project evidence |
|---|---|---|
| GNSS survey | Method and instrument requirements documented | 0 GNSS records |
| Soil/sediment | Sampling and custody procedure documented | 0 samples |
| Grain size | Sieve/visual/image methods documented | 0 measured distributions |
| Mineralogy/spectra | VNIR/SWIR, XRF and laboratory method requirements documented | 0 raw spectra or lab results |
| Vegetation/biocrust | Plot/transect and observer fields documented | 0 observations |
| Roughness/slope | Profile and registration fields documented | 0 measured profiles |
| Moisture | Calibrated TDR/capacitance or gravimetric method planned | 0 readings |
| Temperature/weather | Air/surface separation and instrument fields planned | 0 readings |
| Calibration/repeats | Pre/post checks, 20% duplicates and 3 technical readings per instrument measurement in current campaign plan | 0 project calibration records |
| Provenance/review | UTC, SHA-256, sample custody and review fields defined | 0 field records; 0 independent field-scientist reviews |

## Go/no-go boundary

The current readiness report is `planning_complete_fieldwork_not_started`. Fieldwork is not authorised by this repository. Before collection, the project owner must obtain applicable land access, environmental/protected-area, local security/travel and sampling/export approvals; appoint a competent field lead and emergency plan; and prepare actual instrument IDs and calibration/field-check evidence. Hispar remains a professional glacier-team-only option with separate hazard controls.

Do not import institutional SUPARCO/APSCO activity descriptions as ANALOG-X field observations. Do not create coordinates, grain sizes, mineral identifications, moisture values, sample IDs or calibration certificates from remote-sensing products or templates. Only real, permission-compliant observations may enter the bundle.
