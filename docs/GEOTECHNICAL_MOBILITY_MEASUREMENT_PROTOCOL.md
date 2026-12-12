# Geotechnical and mobility-surrogate measurement protocol

**Status:** protocol and schema preparation only. No ANALOG-X geotechnical field tests, samples, instrument registrations or mobility trials are recorded. This document does not authorize site entry, sampling, soil disturbance, or vehicle operation.

## Why this domain is needed

The existing 10-domain field plan covers GNSS, samples, grain size, mineralogy/spectra, vegetation/biocrust, surface roughness/slope, moisture, temperature, repeat/calibration and provenance. It does not explicitly measure the mechanical properties needed for even a bounded Earth-side mobility experiment: penetration resistance, shear response, bulk density, wheel sinkage, slip or drawbar response.

Regional DEMs, optical imagery, grain-size distributions and climate proxies cannot substitute for these measurements. The new `geotechnical_mobility` domain is a planning addition. It does not convert the current project into a rover-mobility assessment.

## Experimental tracks

### A. Penetration resistance

Select a named dynamic or static cone instrument suitable for the material and depth. Record device geometry, force/energy configuration, penetration depth, increments, raw force or blow counts, and the derived index with its exact method definition. Do not compare different devices or procedures as though they were identical.

### B. Shear response

Use a declared shear method only when the material, saturation/drainage condition and geometry are suitable. A vane method is not suitable for every coarse, dry or heterogeneous playa material. Record test geometry, rotation/rate or loading procedure, peak/residual definitions, replicate location and method-specific limitations.

### C. Bulk density and water state

For a permitted known-volume sample, record the exact volume, wet mass, dry mass, drying method, water-content basis, balance ID, reference checks and sample custody. Never infer density or moisture from visual appearance or an uncalibrated sensor.

### D. Controlled single-wheel or track surrogate

Run only in a prepared, controlled soil bin or authorised test lane. Record wheel/track geometry, normal load, speed, pass count, soil source and preparation, compaction, layer thickness, moisture conditioning, reset procedure and measurement instrumentation. Candidate outputs include sinkage, slip ratio and drawbar pull. Do not drive a rover or heavy vehicle across protected, fragile, unstable or culturally sensitive sites as part of this protocol.

## Replicates and uncertainty

The test design must be preregistered. Separate technical repeats, separate lanes, separate soil preparations and independent field stations. Record uncertainty for quantitative measurements, instrument calibration/field checks, sensor zero/span, repeat design, failed checks and every deviation. Preserve original exports and photographs with SHA-256 hashes.

A method-specific result must not be pooled with measurements from different instruments, test energies, wheel geometries, soil conditions or moisture bases without a documented harmonisation method.

## Required governance

Before work begins, obtain landowner or competent-authority permission, environmental/protected-area clearance where applicable, local security/travel clearance, a site-specific risk assessment, a named competent field lead, emergency communications and written permission for any soil disturbance or sample transport. A controlled laboratory/soil-bin trial needs a separate facility risk assessment and approval.

Hispar remains outside this field protocol unless a qualified glacier team separately assesses and authorises the work.

## Data contract

- Equipment/method registry: `data/field_validation/equipment_method_matrix.json`
- Core field measurement record schema: `data/field_validation/measurement_record_schema.json`
- Supplementary geotechnical trial schema: `data/field_validation/geotechnical_trial_schema.json`
- Readiness report: `data/field_validation/measurement_readiness.json`

The core measurement bundle accepts `geotechnical_mobility` as a measurement domain. Detailed test-lane setup, wheel geometry and trial configuration belong in the supplementary trial record linked by ID; do not squeeze these into generic notes.

## Interpretation limits

Earth tests can inform methods, instrument workflows and selected material-response hypotheses. They cannot reproduce lunar gravity, vacuum, electrostatic dust charging, radiation, thermal cycling or lunar regolith composition. An Earth wheel test is not a lunar traction model. No output of this protocol certifies rover traversability, landing safety, mission suitability or astronaut safety.
