# Field equipment and measurement plan

**Status:** equipment and method planning only. The ANALOG-X physical observation ledger remains empty. This document does not authorize travel, site entry, sampling or instrument use.

## Field governance

No fieldwork starts until landowner/competent-authority permission, protected-area and environmental approvals, local security/travel clearance, site-specific risk assessment, a named field lead, emergency communications and instrument field checks are approved. Hispar is a high-hazard glacier setting and remains restricted to an appropriately qualified professional glacier team and a separate expedition safety plan.

The plan is intentionally method-first. A value is entered only when the instrument and method were actually used. Otherwise record `not_measured` or `not_collected`. Direct observations, instrument measurements, interpretations and external laboratory results remain separate.

## Measurement coverage

| Domain | Primary method/equipment | Minimum QA record |
|---|---|---|
| GNSS | Multi-frequency GNSS; RTK/PPK or static occupation where appropriate | Datum/epoch, fix type, reported horizontal/vertical accuracy, antenna height, occupation time, correction source and check-point residual |
| Soil/sediment | Permitted, preregistered sample design; clean tools, labelled containers and custody log | Station/sample ID, depth interval, method, mass, collector, time, container/seal and custody events |
| Grain size | Grain-size comparator; sieve stack and calibrated balance where sample collection is permitted | Method/standard, aperture sizes, dry mass, fraction masses, mass recovery, sorting/roundness method |
| Mineralogy/geochemistry | XRD/Raman/FTIR for phases; XRF for elemental screening; portable VNIR/SWIR for reflectance | Standards, calibration, raw spectra, instrument geometry, detection limits, lab method/version |
| Vegetation/biocrust | Fixed quadrat/transect, geotagged nadir imagery, qualified observer | Plot area, cover by class, season, scale/color target, observer qualification and image checksum |
| Roughness/slope | Clinometer, profile gauge/pin meter, close-range photogrammetry or TLS when justified | Baseline, aspect, profile spacing, roughness definition/window, control points and registration residual |
| Moisture | Calibrated TDR/capacitance sensor or permitted gravimetric method | Depth, soil texture/salinity context, calibration curve, temperature correction, units and uncertainty |
| Temperature/weather | Contact temperature sensor, IR radiometer, shielded air/RH logger and optional anemometer | Air vs surface distinction, emissivity, spot geometry, sensor height, calibration and UTC time |
| Repeat/calibration | Pre/post-session checks, reference standards and UTC clock check | Protocol version, 20% duplicate fraction, three readings per instrument measurement, calibration event and failed checks |
| Geotechnical mobility | Declared cone penetration / shear method; known-volume density method; controlled single-wheel/track soil-bin fixture only | Device geometry/energy, depth, force or blow counts, soil condition, moisture, wheel geometry, normal load, speed, sinkage, slip, drawbar response, uncertainty and replicates; no rover-safety extrapolation |
| Provenance | UTC clock, original camera files, labels/seals and SHA-256 | Station/observation/instrument/sample IDs, raw-file checksum, photo IDs, permissions, protocol version and custody |

The machine-readable requirements are in [`equipment_method_matrix.json`](../data/field_validation/equipment_method_matrix.json). The new [`Geotechnical and Mobility Measurement Protocol`](GEOTECHNICAL_MOBILITY_MEASUREMENT_PROTOCOL.md) defines the separate, permission-gated Earth mobility-surrogate workflow and [`geotechnical_trial_schema.json`](../data/field_validation/geotechnical_trial_schema.json) captures its wheel/soil-bin setup and measurements. The strict core observation schema now accepts `geotechnical_mobility`; the supplementary trial schema retains method-specific setup without treating it as lunar performance. The strict structured capture format, empty bundle and readiness report are documented in [`Field Measurement Record Contract`](FIELD_MEASUREMENT_RECORD_CONTRACT.md). The matrix describes suitable instrument classes, not a purchased equipment list or a claim that any instrument has been calibrated.

## Existing experiment design

The paired-site protocol already defines a 20% duplicate-observation fraction and three repeat readings per instrument reading. Those settings are retained. Do not change them after seeing results without a timestamped protocol amendment. Technical repeats, field duplicates and independent sites must remain distinct in analysis.

## Candidate-specific priorities

**Chagai small playas:** GNSS boundary/station positions, crust continuity and sediment transitions, authorised grain-size sampling, surface and air temperature, RH/wind and optional conductivity only with an appropriate instrument and permitted method.

**Hamun-i-Mashkel:** basin-margin/playa/channel transects, station-scale vegetation/biocrust cover, surface condition and moisture with a calibrated method, grain-size distributions, and weather observations. Do not interpret one visit as seasonal hydrology.

**Koh-i-Sultan:** expert-led outcrop mapping, lithology and contact descriptions, scale-bearing photographs, structure and clast observations. Mineral claims need independent spectroscopy/lab work; no sampling without permission.

**Hispar Glacier:** remote observations from a professionally assessed safe location only unless a qualified glacier team authorises a separate expedition. Do not enter crevasse fields or unstable ice as part of this project.

## Calibration, repeats and provenance

For every quantitative instrument record make/model/serial, calibration certificate or field-check protocol, date, units, precision, detection limit, known offsets, pre/post-check results and operator. Record instrument batch time separately from station time in ISO 8601 UTC ending in `Z`. Keep original exports and images read-only, hash them with SHA-256 and record transformations as new derived files.

No observation is upgraded to `independently_reviewed` without reviewer identity, review date and defined scope. The field capture kit remains browser-local; export, validate, review and commit through a controlled repository change.

## What this work does not establish

Field observations can validate only the stated Earth-site properties and process measurements. They do not establish lunar/Martian equivalence, ice or brine abundance, mineral reserves, rover traction, landing safety or mission suitability. GNSS position accuracy, image georegistration, instrument uncertainty and sample representativeness must be reported separately.
