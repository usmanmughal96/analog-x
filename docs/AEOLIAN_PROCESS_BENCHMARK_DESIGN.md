# Aeolian process benchmark design

**Design status:** source ingestion, descriptive QA and paired-location Lees Ferry dry-down diagnostic implemented; the task-specific benchmark remains unlabelled and unevaluated  
**Snapshot:** 5 December 2026

## 1. Scope: a process experiment, not a universal analog score

ANALOG-X's global GLO-90 scan asks which retained Earth windows have selected terrain descriptors resembling the active planetary reference profiles. It does not measure dune transport, sediment availability, wind thresholds, grain-size distributions or bedform migration.

The USGS releases now provide a foundation for one specific experiment family: **aeolian surface-process rehearsal**. The benchmark should ask whether an Earth site has evidence relevant to a named process experiment, such as bedform morphology and crest orientation; sediment source and grain-size characterisation; wind and moisture context associated with sediment transport; threshold friction velocity; airborne sediment flux; or repeat topographic change in dunes and sand sheets.

This is not a general “Mars-like score”, and it is not a test of all Moon/Mars environments. PAAD is a terrestrial dune-field reference inventory; it must not be treated as 45 automatic positive labels for Nili Patera or arbitrary planetary tasks.

## 2. Current evidence inventory

The global-ranking-release workflow downloads allowlisted USGS CC0 source files, checks SHA-256 and CSV schemas, runs descriptive analysis, and preserves the source payloads and reports as CI evidence. Source CSVs are retained under data/validation/sciencebase_priority_data/.

| Evidence family | Source records audited | What it can support | What it does not establish |
|---|---:|---|---|
| USGS PAAD v1 | 45 named sites; 45 valid representative centre coordinates; 12 countries | Dune type, source and composition descriptions, climate class, approximate areal coverage and published references | Verified study polygons, candidate-window intersection, planetary positive labels |
| Colorado Plateau aeolian mass flux | 751 seasonal flux rows; 81 plot metadata rows; 81/81 flux PlotIDs matched metadata | Seasonal flux evidence linked to plot metadata | Unit interpretation or direct comparability until source definitions/method are applied |
| Lees Ferry threshold / moisture / wind | 40 threshold rows (32 sandbar, 8 dunefield); 219 moisture transect rows; 1,711 wind rows | Process context across wind, moisture and threshold-related fields; threshold values can be separated by source measurement type | An interchangeable set of direct field observations; no assumed unit conversion |
| Lees Ferry dune topographic change | 24 DSM interval summaries; 61 non-empty TLS interval summaries | Repeat surface-change evidence and interval metadata | A common vertical-change unit or direct comparison before source methods and coordinate/registration details are resolved |
| Las Vegas Formation paleowetland | 22 wetland and 24 alluvial sample-info rows; 110 particle-size summaries; 46 detailed distributions; 22 wetland and 46 alluvial mineralogy rows; 69 non-empty magnetic-susceptibility and 69 non-empty geochemistry rows | Grain-size, sediment texture, mineralogy and geochemical context, with sample-ID crosswalks | A pure dune-field label: source context includes mixed aeolian and groundwater-discharge deposits |

### Existing data-quality checks\n\nThe report excludes all-empty CSV records rather than counting them as measurements. It retains `csv_row_accounting` (records retained and empty rows excluded) for every input table; the source inventory separately preserves the raw-file empty-row counts for audit.

- All 46 detailed grain-size distributions contain 51 source bins and sum to 99.95–100.04%; every row is within one percentage point of 100%.
- The sample join preserves unmatched Sample_no identifiers rather than silently dropping or guessing a match.
- The PAAD point layer preserves all valid centre coordinates and records a one-row CSV field-count anomaly in the source inventory.
- Flux_100cm and fields whose units are not verified from source documentation remain raw-column summaries. The analyzer does not invent or convert units.
- Lees Ferry theoretical threshold estimates are not described as direct field observations unless the source table explicitly identifies them as such.

Exact descriptive outputs are generated during CI and retained as workflow artifacts / published generated-data commits. See [USGS aeolian process reference analysis](USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md).

## 3. Three evidence maturity levels

### Level A — Source-backed descriptive dossier (implemented)

For every source table, preserve its release DOI, item ID, licence, file name, file checksum, CSV headers, row count, record key, coordinate reference, method, and known temporal or spatial support. Compute only source-faithful QA and summaries.

A dossier may say “751 source flux records” or “46 particle-size distributions passed the percentage-sum check”. It may also report the within-campaign paired result: 8/8 Sandbar locations had lower moisture and empirical PI-SWERL threshold from Day 1 to Day 4; the four Dunefield locations had a different day window and mixed threshold response. It may not say “12 independent study sites”, “46 independent geological samples” without sample-level reconciliation, or “field-confirmed Mars analog”.

### Level B — Spatial and measurement compatibility (not complete)

Before spatial joins or numerical comparisons, acquire and verify:

1. PAAD dune-field polygons or source-published study extents, not a buffer invented around a centre point.
2. **Lees Ferry spatial support is now better specified, but not polygon-resolved.** The USGS Science Data Catalog publishes a longitude/latitude bounding extent (west −111.605023, south 36.85446746, east −111.5971766, north 36.86146798) and the threshold CSV contains repeated NAD83-labelled measurement coordinates. The 40 rows represent 12 unique Site+coordinate locations, not 40 independent sites or full surface coverage. The catalog extent is a bounding box, not a surveyed sandbar/dunefield polygon; this report does not assign an EPSG code to the coordinate columns. Obtain actual survey footprints before polygon intersection or area-based claims. See the [USGS catalog record](https://data.usgs.gov/datacatalog/data/USGS%3A634d6e85d34e47431c14d371) and [USGS data release](https://doi.org/10.5066/P91WBUYO).
3. Colorado Plateau survey geometries and the coordinate reference / datum for each file. For UTM coordinates, determine the correct zone, hemisphere, datum and units from authoritative metadata.
4. **Lees Ferry measurement semantics are now source-verified for the paired variables.** The publication describes Volumetric_Water as surface volumetric water content measured coincident with PI-SWERL using an SM150 sensor and calibrated against laboratory samples; report it as percent by volume. PI-SWERL_u*t is an empirical threshold friction velocity derived from PI-SWERL rotation speed with a surface-roughness correction; the threshold is identified from PM10 response, with optical-gate sensors corroborating saltation. Its unit is m s−1. Keep the values source-native and do not treat them as natural-wind transport rates or Mars thresholds. See [Sankey et al. (2022)](https://doi.org/10.1029/2022JF006816).
5. Instrument, measurement method, acquisition time, sampling interval, replicate structure and uncertainty for every other process variable.
4. Whether each value is a direct measurement, derived estimate, model output or categorical literature description.
5. Spatial and temporal support for Earth process records and planetary target measurements. A point sample, 5 km ROI, 5.55 km candidate window and gridded global context cannot be mixed as equivalent observations.

Until these are resolved, no automatic polygon intersections, unit conversions or site-level matched values should be produced.

### Level C — Independent task-specific benchmark (not yet possible)

A benchmark case becomes eligible only after an aeolian geomorphologist or process specialist pre-registers the target experiment and reviews the evidence. A PAAD listing alone is not a positive label.

For each target experiment, the reviewer must identify the planetary target body and specific region or landform; the physical process and observable outcome; minimum evidence required for an Earth rehearsal site; critical non-transferable factors (atmosphere, gravity, grain size, sediment availability, moisture, wind stress, surface cohesion and spatial scale); acceptable positive and difficult negative/look-alike examples; and why each case is positive, negative or indeterminate, with published evidence and reviewer identity.

The benchmark output must distinguish “process analogue for this experiment” from “planetary surface match” and “operationally safe field location”.

## 4. Suggested case schema

| Field | Requirement |
|---|---|
| case_id | Stable unique identifier |
| target_body, target_feature | Moon or Mars and exact feature / region; no generic body-only label |
| experiment_id | Named process experiment and pre-registered criterion version |
| earth_reference_site_id | PAAD or source-survey site identifier |
| geometry_ref, geometry_status | Source-backed geometry reference and status: verified polygon / survey footprint / representative point only / unresolved |
| target_variable, value, unit | Source-native variable, raw value and verified unit; no inferred unit |
| measurement_type | Direct observation / derived estimate / model / literature attribute |
| sampling_interval, time, season | Temporal support and timestamp/interval as published |
| instrument_method | Instrument, calibration and measurement procedure |
| source_release, source_file, source_record_key | Reproducible source provenance |
| coordinate_crs, support_geometry | CRS and physical support of the value |
| uncertainty | Source uncertainty or explicit “not reported” |
| spatial_group | Predeclared site/region group for leakage-resistant validation |
| reviewer, decision, decision_rationale | Independent reviewer, positive/negative/indeterminate decision and reasoning |
| evidence_uri | DOI, publication, source record or archived evidence reference |

No field should be backfilled from a model score. Unknown values remain null with a reason.

## 5. Analysis and validation protocol

1. **Pre-register one process task.** Start with Mars aeolian sediment mobility / dune-process rehearsal at a named target. Keep other Mars targets and lunar tasks out of this first experiment.
2. **Resolve source semantics.** Read source dictionaries and cited methods before interpreting units, threshold calculations or instrument outputs.
3. **Harmonise only defensible variables.** A future harmonised dataset could include grain-size distribution, sand composition/source, wind regime, moisture, threshold friction velocity, mass flux and repeat dune topography. Every transformation must retain the raw source column and conversion code.
4. **Define positive and hard-negative examples independently.** A positive requires a process-specific expert decision and evidence. A hard negative should look superficially plausible (for example, flat arid terrain) but fail a declared process requirement such as sediment supply, bedform regime or measured transport context.
5. **Keep groups intact.** All samples, dates, transects and neighbouring windows from one study site or connected field campaign must stay in the same spatial group and the same train/test side. They are not independent examples.
6. **Use a spatially held-out evaluation.** The existing independent-label evaluator withholds AUC unless the test set has at least five spatial groups and at least two groups supporting each class. This is a minimum software gate, not a guarantee of statistical power or representativeness. Report per-site results, group-bootstrap uncertainty and class balance.
7. **Report failures and abstentions.** Missing geometry, missing process measurements, incompatible units, inadequate coverage and ambiguous source interpretation must produce “not evaluated”, not zero and not a negative label.

Do not use random Earth cells as negatives by default. A randomly selected desert or playa may itself be a useful process analogue; absence from a catalogue is not evidence of a negative.

## 6. Earth–Mars transfer boundaries

Even a well-characterised terrestrial dune site does not reproduce Martian aeolian mechanics automatically. Mars has a different atmospheric density and composition and lower gravity; grain-size distributions, surface cohesion, saltation initiation, wind-stress thresholds and sediment availability influence whether transport is comparable. A valid rehearsal claim should identify which **measurement method** transfers (for example, sensor deployment, survey design or repeat-topography workflow) and which **physical process outcome** still needs scaling or modelling.

For a first release, ANALOG-X should prioritise transfer of measurement protocol and evidence capture, not claim dynamic similarity from matching desert climate or terrain shape.

## 7. Immediate work packages

| Priority | Work package | Exit evidence |
|---|---|---|
| P0 | Preserve the existing 18-file USGS ingestion, checksums, schema audit, source-table QA, paired-location Lees Ferry dry-down diagnostic and fail-closed tests | Scientific CI pass and generated JSON artifact (completed on PR #53) |
| P0 | Obtain source-backed field extents / survey footprints for PAAD and Colorado Plateau records; preserve Lees Ferry's catalog bounding extent and 12 repeated point locations without upgrading them to polygons | Cited geometry, CRS, spatial support and curator/source confirmation |
| P0 | Resolve remaining flux / topographic-change unit and measurement definitions; Lees Ferry paired-variable definitions and units are now source-verified | Reviewed variable dictionary with source citations; raw columns preserved |
| P1 | Co-register Earth process footprints with an explicitly selected Mars aeolian target ROI and its own DEM / geomorphology data | Reproducible geometry/coverage report; no inferred labels |
| P1 | Ask an independent aeolian geomorphology reviewer to pre-register task criteria and classify reference cases | Reviewer-attributed case ledger with evidence links |
| P2 | Run spatially blocked evaluation only when both classes and enough independent study groups exist | Per-target metrics, confidence interval, holdout manifest and failure analysis |

## 8. Current claim boundary

As of 5 December 2026, ANALOG-X has imported and audited USGS terrestrial reference data, built descriptive process summaries, and computed a paired-location dry-down diagnostic from the Lees Ferry threshold table. It has **not** completed PAAD footprint acquisition, Earth–Mars process harmonisation, independent expert decisions, a labelled aeolian benchmark, ROC-AUC evaluation or Pakistan field measurements from this project. The correct claim is “external aeolian process evidence assembled and QA-audited, with one within-campaign process diagnostic”, not “aeolian analogs validated”.

## Sources

All five source releases below are identified as CC0 1.0 Universal on their official USGS landing pages. The USGS source inventory preserves the authors' request to contact data owners where stated for intended-use and interpretation assistance.

- USGS, [PAAD: The Planetary Aeolian Analog Database](https://doi.org/10.5066/P9IFVZEX), CC0 1.0.
- USGS, [Aeolian mass flux data for the Colorado Plateau](https://doi.org/10.5066/P9ZQNFMZ), CC0 1.0. The USGS describes the records as seasonal cumulative horizontal mass flux measured using passive-aspirated BSNE sediment traps.
- USGS, [Threshold friction velocities and related moisture, grain-size, topographic and wind data from Lees Ferry](https://doi.org/10.5066/P91WBUYO), CC0 1.0. The release includes observed and theoretical threshold-friction-velocity values; preserve this distinction.
- USGS, [Aerial imagery / DSM and terrestrial-lidar topographic change data for the Lees Ferry aeolian dune field](https://doi.org/10.5066/P9UW0LR4), CC0 1.0.
- USGS, [Supporting data for aeolian sediments in paleowetland deposits of the Las Vegas Formation](https://doi.org/10.5066/P96578BP), CC0 1.0. This is mixed paleowetland/alluvial context, not a pure aeolian-site label.
- Full USGS ScienceBase source inventory, file checksums and source-record notes: data/validation/sciencebase_priority_data_inventory.json.
- ANALOG-X source analysis: [USGS aeolian process reference analysis](USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md).
- ANALOG-X label governance: [Independent label validation protocol](INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md) and data/validation/independent_analog_label_validation.json.
