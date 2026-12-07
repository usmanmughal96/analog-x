# ANALOG-X paired-site field-to-orbit validation pilot

**Status: draft protocol only. It is not independently reviewed, formally registered, permissioned, or ready to execute. No fieldwork or new observations are claimed.**

## Research question

For a named task—mapping exposed dry/damp playa and basin-margin transitions—how closely does a frozen orbital interpretation match independently surveyed field references at a Hamun-i-Mashkel study window, and how does that result compare with a conventional expert-selected comparator under the same measurement protocol?

This is deliberately narrower than asking whether a place is “Mars-like.” A result can validate only the surface boundary or measurement property actually inspected, at the locations and dates sampled.

## Paired-site design

- **Arm A:** an ANALOG-X desk-selected area, with candidate inventory, repository commit, image dates, AOI boundary and selection rule frozen before field observations.
- **Arm B:** a conventional expert-selected comparator. The selecting geomorphologist documents criteria and does not see ANALOG-X ranks or scores.
- Match the two areas before data collection on exposed basin-margin/playa context, image season, resolution and other observable covariates. Record residual differences; never rematch after seeing results.
- Minimum feasibility layout: three matched transect pairs, five stations per transect (15 planned stations per arm), at least ten surveyed boundary vertices per transect, three repeats for instrument readings and a 20% independent duplicate-observation subset.
- Randomize or counterbalance visit order where practical. Safety and access decisions always override the schedule.

The three-pair minimum makes this a descriptive feasibility pilot, not a powered confirmatory test. Estimate spatial and measurement variability from the pilot before writing a separately reviewed, powered follow-up plan.

## Primary outcome

For each transect, calculate the median absolute horizontal distance in metres between the frozen orbital boundary and the independently surveyed field-reference boundary. For each matched pair, calculate the Arm A minus Arm B difference. Report every transect value, the median paired difference, the range, GNSS accuracy, reference-boundary uncertainty, image resolution and georegistration support.

A negative difference means smaller boundary error in the ANALOG-X-selected arm for this one task; it does not mean greater planetary analog suitability.

Secondary reporting includes station-class confusion matrices (retaining uncertain and not-observed), duplicate-observer agreement, record completeness and active task time.

## Blinding and independence

The field reference team does not see the orbital boundary overlay or selection rationale. The orbital analyst freezes the map before receiving field observations. At least two independent adjudicators assess coded outputs without being shown arm labels, ranks or selection origin. Site geography may reveal identity, so every actual unblinding is recorded; the protocol does not claim full double-blinding.

## Go/no-go before any visit

Written access permission for both AOIs, protected-area and environmental review, local security/travel clearance, current weather and site-hazard review, named field lead and emergency plan, instrument identification/calibration, frozen AOIs and methods, and data-protection review are mandatory. No sampling, digging or disturbance is included. This protocol does not authorize travel or entry.

## Future record contract

The validator defines the minimum station record: experiment/arm/pair/transect/station IDs; explicit UTC observation and instrument times; WGS84 position and accuracy; observer and coordinate method; controlled surface class; original photo IDs; instrument and calibration references; uncertainty; permissions; safety observations. Optional measurements must retain instrument, units, time, method and uncertainty. Missing data and non-observations are recorded rather than inferred from satellite imagery.

The machine-readable plan is [paired_site_experiment_protocol.json](../data/field_validation/paired_site_experiment_protocol.json). The record contract and draft-state checks are exercised by [validate_paired_site_experiment.py](../scripts/validate_paired_site_experiment.py) and a dedicated CI workflow.

## Current evidence state

The committed project field ledger remains not_started with zero observations. This protocol does not populate it. The existing four-site Pakistan campaign plan remains planned_not_fieldwork. This Hamun pilot does not automatically cover Chagai, Koh-i-Sultan or Hispar; separate task and safety protocols are required, and Hispar remains a professional glacier-team-only high-hazard workstream.

## Interpretation boundaries

No field result exists yet. No causal, population-level, Mars-transfer, mineralogical, hydrological, resource, rover-mobility, landing-safety or mission-readiness claim is supported by this protocol. The report must preserve all protocol deviations, inaccessible stations, instrument failures, uncertainty and missingness.


The Field Validation Kit now exposes AX-PAIRED-HAMUN-001 capture mode. It locks the candidate to Hamun-i-Mashkel and requires arm, matched-pair, transect, controlled surface-class, separate instrument timestamp and explicit permission-decision metadata. The generic permission-notes field remains the supporting evidence reference. These checks do not grant access or approve a field visit.


The paired-mode Field Kit also asks for a primary observer code and a machine-readable permission decision separately from the supporting permission notes. Routine observation records preserve their existing free-text permission documentation. The dedicated CI workflow extracts and syntax-checks the inline Field Kit script before running protocol tests.


## Transect-boundary reference capture

The Field Validation Kit stores transect-level boundary references separately from station observations in an exported `transect_boundaries` array. Each record is keyed by experiment, arm, matched pair and transect; it includes a blind code and SHA-256 for the frozen orbital boundary, plus at least ten unique, time-stamped WGS84 field-reference vertices with coordinate accuracy and observer code. Field teams confirm that the reference line was surveyed without viewing the predicted orbital boundary.

The validator rejects fewer than ten vertices, duplicate vertex IDs, non-finite/out-of-range coordinates, missing per-vertex UTC times, absent observer codes, invalid map checksums, missing permission decisions and absent blinding confirmation. Station rows and boundary records remain separate. Unit-test vertices are synthetic fixtures only and are not project observations.


## Reproducible boundary-error analysis

After data collection and review of the frozen orbital boundary file, run `scripts/analyze_paired_site_boundaries.py` with the Field Kit JSON export, the frozen orbital-boundary GeoJSON and an analyst-declared projected CRS appropriate to the AOI. The map FeatureCollection must carry the protocol ID, freeze timestamp, map analyst code and source scene IDs. Each LineString/MultiLineString feature must declare candidate, arm, matched pair, transect, blind boundary code, image pixel size and georegistration uncertainty. The Field Kit's recorded map SHA-256 must match the supplied file.

The script computes the preregistered median point-to-boundary error for each transect and Arm A-minus-Arm B differences for complete matched pairs. It reports GNSS accuracy, image pixel size and georegistration uncertainty separately rather than inventing a combined confidence interval. Incomplete pairs remain visible. No p-value or causal inference is produced. Synthetic geometry fixtures exist only in unit tests; they are not project observations.

