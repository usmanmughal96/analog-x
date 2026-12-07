# Aeolian process benchmark design

**Design status:** source ingestion, descriptive QA and paired-location diagnostics implemented; the ANALOG-X task-specific benchmark remains unevaluated, with external field-mapped categories preserved but not treated as project labels  
**Snapshot:** 6 December 2026

## 1. Scope: a process experiment, not a universal analog score

ANALOG-X's global GLO-90 scan asks which retained Earth windows have selected terrain descriptors resembling the active planetary reference profiles. It does not measure dune transport, sediment availability, wind thresholds, grain-size distributions or bedform migration.

The USGS releases now provide a foundation for one specific experiment family: **aeolian surface-process rehearsal**. The benchmark should ask whether an Earth site has evidence relevant to a named process experiment, such as bedform morphology and crest orientation; sediment source and grain-size characterisation; wind and moisture context associated with sediment transport; threshold friction velocity; airborne sediment flux; or repeat topographic change in dunes and sand sheets.

This is not a general “Mars-like score”, and it is not a test of all Moon/Mars environments. PAAD is a terrestrial dune-field reference inventory; it must not be treated as 45 automatic positive labels for Nili Patera or arbitrary planetary tasks.

## 2. Current evidence inventory

The Lees Ferry repeated-location diagnostic now includes a within-setting Spearman rank association between endpoint changes in source-native volumetric-water and empirical PI-SWERL threshold values, plus leave-one-location-out sensitivity. This is a small-sample descriptive supplement (Sandbar n=8; Dunefield n=4), not a causal relationship, significance test or transferable process model.

The global-ranking-release workflow downloads allowlisted USGS CC0 source files, checks SHA-256 and CSV schemas, runs descriptive analysis, and preserves the source payloads and reports as CI evidence. Source CSVs are retained under data/validation/sciencebase_priority_data/.

| Evidence family | Source records audited | What it can support | What it does not establish |
|---|---:|---|---|
| USGS PAAD v1 | 45 named sites; 45 valid representative centre coordinates; 12 countries | Dune type, source and composition descriptions, climate class, approximate areal coverage and published references | Verified study polygons, candidate-window intersection, planetary positive labels |
| Colorado Plateau aeolian mass flux | 751 seasonal flux rows; 81 plot metadata rows; 81/81 flux PlotIDs matched metadata | Seasonal flux evidence linked to plot metadata | Unit interpretation or direct comparability until source definitions/method are applied |
| Lees Ferry threshold / moisture / wind | 40 threshold rows (32 sandbar, 8 dunefield); 219 moisture transect rows; 1,711 wind rows | Process context across wind, moisture and threshold-related fields; threshold values can be separated by source measurement type | An interchangeable set of direct field observations; no assumed unit conversion |
| Lees Ferry dune topographic change | 24 DSM interval summaries; 61 non-empty TLS interval summaries | Repeat surface-change evidence and interval metadata | A common vertical-change unit or direct comparison before source methods and coordinate/registration details are resolved |
| Grand Canyon source-bordering dunefields (2026 USGS releases) | 58 environmental predictor records; 24 mapped dunefields; 88 survey-interval rows; 331 land-cover polygons | Source-published environmental context, repeated topographic-change measurements and 2021 field-mapped active/inactive land-cover categories | Not independent planetary labels; 78/331 raw polygons have ring self-intersection flags; no polygon intersection or Earth–Mars transfer claim until geometry/source review |
| Las Vegas Formation paleowetland | 22 wetland and 24 alluvial sample-info rows; 110 particle-size summaries; 46 detailed distributions; 22 wetland and 46 alluvial mineralogy rows; 69 non-empty magnetic-susceptibility and 69 non-empty geochemistry rows | Grain-size, sediment texture, mineralogy and geochemical context, with sample-ID crosswalks | A pure dune-field label: source context includes mixed aeolian and groundwater-discharge deposits |

### All-days repeated-location trend extension

The companion script `scripts/analyze_lees_ferry_longitudinal_response.py` uses every paired study day at each published coordinate location. It first aggregates same-day repeats by the median, then computes a Theil–Sen slope for moisture and the *empirical* PI-SWERL threshold at each location. Only after the per-location estimates are complete are they summarized within the source Sandbar and Dunefield settings. Theoretical threshold columns are excluded.

The pinned 40-row threshold CSV yields 12 eligible coordinate locations: eight Sandbar locations with four paired days each and four Dunefield locations with two paired days each. Sandbar has decreasing moisture and empirical-threshold trends at all eight locations. Dunefield moisture increases at all four locations, while empirical threshold decreases at three and increases at one. Median per-location slopes are:

| Source setting | Moisture slope (source % by volume / day index) | Empirical PI-SWERL threshold slope (m s-1 / day index) |
|---|---:|---:|
| Sandbar (n=8; four days/location) | -1.711684 | -0.137127 |
| Dunefield (n=4; two days/location) | +1.082226 | -0.011979 |

The two-day Dunefield observations provide only a two-point slope for each location; they do not establish a nonlinear time trajectory. Leave-one-location-out ranges are included in the JSON and preserve the sign of each setting's median slope, but they are sensitivity checks rather than confidence intervals. This single, purposively sampled, spatially clustered campaign does not establish causation, population-level inference, a transferable threshold model or Mars validation. The source CSV is SHA-256 pinned and the workflow rebuilds the report byte-for-byte.

Output: [lees_ferry_longitudinal_response.json](../data/validation/lees_ferry_longitudinal_response.json).

### Existing data-quality checks

The report excludes all-empty CSV records rather than counting them as measurements. It retains `csv_row_accounting` (records retained and empty rows excluded) for every input table; the source inventory separately preserves the raw-file empty-row counts for audit.

- All 46 detailed grain-size distributions contain 51 source bins and sum to 99.95–100.04%; every row is within one percentage point of 100%.
- The sample join preserves unmatched Sample_no identifiers rather than silently dropping or guessing a match.
- The PAAD point layer preserves all valid centre coordinates and records a one-row CSV field-count anomaly in the source inventory.
- Flux_100cm and fields whose units are not verified from source documentation remain raw-column summaries. The analyzer does not invent or convert units.
- Lees Ferry theoretical threshold estimates are not described as direct field observations unless the source table explicitly identifies them as such.

Exact descriptive outputs are generated during CI and retained as workflow artifacts / published generated-data commits. See [USGS aeolian process reference analysis](USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md).

### Grand Canyon external process reference: bounded first intake

A separate bounded intake now audits two recent USGS releases: the 58-site environmental predictor table (DOI [10.5066/P14VEMDV](https://doi.org/10.5066/P14VEMDV)) and the 24-dunefield imagery/topography/landscape-change release (DOI [10.5066/P133VS88](https://doi.org/10.5066/P133VS88)). The intake downloaded five allowlisted source files (12,239,211 bytes in the first successful run), checked declared byte counts and SHA-256, validated source item identity and CC0 rights, and preserved the resulting source payloads and audit as a GitHub Actions artifact. The 449 MB raster archive is intentionally excluded.

The tabular QA checks 88 survey-interval rows across 24 sites and reproduces the publication's 2013–2021 mean total and net topographic-change summaries for active and inactive sand. The source XML explicitly defines T3 as 2013–2021. In the raw T3 table, 23 sites have both active and inactive total-change values: active Ztot is higher at 22/23 sites, with a median paired difference of 3.752 mm yr−1. The median active/inactive ratio is 4.664 across 21 pairs with a positive inactive denominator; two zero-denominator pairs are excluded from that ratio, not from the 23-site comparison. For Znet, active values are more negative at 20/23 paired sites, with a median paired difference (active minus inactive) of −1.781 mm yr−1. These are descriptive paired summaries, not inferential tests. Interpret Ztot as total vertical surface change (deposition plus erosion), not direct aeolian mass flux: runoff and other geomorphic agents can also contribute, particularly in mapped inactive cover. The report also computes paired active/inactive comparisons within the same site and survey interval, so the descriptive contrast cannot be driven by unmatched site sets. This is a source-reproduction diagnostic, not a new inferential test and not a Mars transferability result. It must not be presented as an independently labelled analogue benchmark.

The 2021 land-cover archive contains 331 polygons. Its projection is read from the source .prj as NAD83(2011) / Arizona Central (EPSG:6404; metres). The issue ledger now identifies all 78 raw ring self-intersections by zero-based source feature index, one-based shapefile record number, `SiteNo`, `Class`, `Zone` and full validity reason. Invalids are concentrated at sites 2 (12), 4 (11), 6 (11), 7 (8), and 1 and 5 (7 each). The audit also lists all 23 cross-class overlap pairs above 0.1 m² after in-memory `make_valid`, including both record numbers, classes, zone and diagnostic overlap area; these pairs occur at sites 1 (3), 3 (7) and 5 (13). The shapefile contains no persistent feature-ID field, so record numbers are release-specific row-order references rather than stable identifiers. The CSV sidecar row-order comparison is recorded and passes for this intake. In-memory `make_valid` output is used only for diagnostic overlap/area checks; source geometries are not rewritten. Polygon-level intersection and area-based ranking remain blocked pending source-author review. The generated `data/validation/grand_canyon_aeolian_benchmark_report.json` now uses schema version `1.4.0`: it adds `invalid_feature_ledger`, `cross_class_overlap_pair_ledger`, grouped geometry issue counts, the CSV sidecar row-order check, and `landcover_classification_semantics_audit`. The semantics audit records that the shapefile `InactiveSand` domain says vegetation/biocrust cover is 20% or more, while the tabular `Dune_Inact_Cover` definition says greater than 20% plus no visible aeolian-transport indicators. The peer-reviewed study's mapping method is multi-criterion. Active sand was mapped from reflective, unvegetated/non-biocrusted dune morphology and/or field evidence of recent transport (wind ripples, lee sand shadows or observed transport), with vegetation below 20%. Inactive sand was mapped over dominant sand substrate when one or more cues applied: vegetation/biocrust cover above 20%; dune morphology without recent aeolian-transport indicators; or sand surrounding active patches within a defined dunefield. A cover threshold alone is therefore not the full field-mapping rule ([Caster et al., 2026](https://doi.org/10.1029/2025JF009087)). `Dune_Inact_Cover` is the percentage of the whole dunefield mapped as inactive using the shapefile classes, not the polygon's vegetation/biocrust cover. The 24 site-level values range from 0% to 79.48%, median 41.61%, with none exactly 20%; this site-level metric cannot resolve whether a polygon at exactly 20% cover belongs to either class. Separately, all 24 raw `Dune_Inact_Cover` values reproduce the paper's Table 1 `Inactive sand cover (%)` values within one-decimal publication precision: maximum absolute difference 0.05 percentage points. This is a direct source-field-to-paper summary reproduction, not a polygon-level cover validation. A separate River KM check compares the USGS `KM` field with Table 1's integer River KM values. Both define downstream distance from Glen Canyon Dam, and the source FGDC reports 0.1 km resolution. Twenty-two of 24 sites are within 0.55 km of the published integer values; Site 13 differs by 0.6 km and Site 16 by 1.8 km. Sites 12 and 13 share source `KM` 220.4 km even though Table 1 lists 220 and 221 km. The comparison is retained as a discrepancy ledger rather than a correction: the exact measurement support or reason for the differences is not established. Preserve source-published labels and do not reclassify the exact-20% boundary without source-author clarification or authoritative polygon-level cover observations.

The 58-site environmental table and 24-site topographic/land-cover dataset are separate source products. Their identifiers are not crosswalked by assumption. The source metadata defines two different river-chainage fields: the environmental table's `TENTH_MILE` is in river miles from the USGS Colorado River at Lees Ferry gage 09380000; the topographic table's `KM` is in kilometers downstream from Glen Canyon Dam. Their raw values and zero points are not directly joinable. A USGS 2024 Colorado River mileage-system release explicitly places Glen Canyon Dam at RM −15.85 in the standard system where Lees Ferry is RM 0 ([DOI 10.5066/P9L1XEZO](https://doi.org/10.5066/P9L1XEZO)). The audit therefore implements the source-backed normalization `Lees_Ferry_RM = KM_from_Glen_Canyon_Dam / 1.609344 − 15.85`, while retaining the original values, units, metadata ranges and the conversion citation. Across the 24 topographic sites, nearest-reference chainage separations are 0.027–6.233 river miles (median 1.013); the second-nearest-minus-nearest margin is 0.007–14.877 miles (median 0.400). Only 19 distinct environmental references are nearest to the 24 topographic records; four reference chainages are reused across multiple topographic sites, affecting nine records. Two topographic records share the same source-recorded `KM` value (220.4 km). The report records each site's nearest and second-nearest references, their margin, and reference reuse. This is a **one-dimensional chainage-proximity and ambiguity diagnostic**, not a confirmed site crosswalk: the report keeps `direct_raw_numeric_join_permitted=false`, `site_identity_crosswalk_created=false` and zero confirmed matches. The topographic `KM` resolution is 0.1 km (0.0621 miles); the environmental FGDC record provides no `TENTH_MILE` `attrmres`. Two topographic records (Site_No 3 and 8) have nearest-versus-second-nearest margins at or below one converted `KM` reporting increment. These are resolution-scale ambiguity flags only. They are not positional-error estimates or confidence intervals, and the reported margins do not quantify physical positional accuracy. Before equating `DunefieldI` and `Site_No`, verify that the two products use compatible river-centerline/chainage conventions and independently validate candidate sites using source coordinates or mapped study footprints. The source inventory, checksums, normalized proximity audit and report are retained as CI evidence rather than copying unreviewed raw geometry into Git history.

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

As of 6 December 2026, ANALOG-X has imported and audited USGS terrestrial reference data, built descriptive process summaries, computed a paired-location dry-down diagnostic from the Lees Ferry threshold table, and reproduced published summary statistics from a new 24-site Grand Canyon aeolian dataset. That 2026 source contains external field-mapped ActiveSand/InactiveSand categories, but ANALOG-X has not yet completed a spatially blocked evaluation of those categories, PAAD footprint acquisition, Earth–Mars process harmonisation, independent expert decisions, ROC-AUC evaluation or Pakistan field measurements from this project. The correct claim is “external aeolian process evidence assembled and source results reproduced”, not “Earth–Mars analogs validated”.

## 9. 2026 Grand Canyon Dune Atlas benchmark candidate

A new source-grounded Earth-process benchmark is now in the intake pipeline. It is stronger than representative-point metadata because it combines field-mapped land-cover classes, actual polygon geometry, site-level environmental attributes and multi-period topographic-change measurements.

### Source releases

- USGS, [Environmental data at source-bordering aeolian dunefields in the Grand Canyon Dune Atlas](https://doi.org/10.5066/P14VEMDV), 58 dune fields and 17 environmental attributes.
- USGS, [Imagery, topography and landscape change for 24 Colorado River-sourced aeolian dunefields](https://doi.org/10.5066/P133VS88), including 2021 land-cover polygons and tabular topographic-change results.
- Peer-reviewed study: [Caster et al. (2026), Fluvially Sourced Sediment Supply and Climate Modulate Morphodynamics and State Transitions in Bistable Aeolian Dunefields](https://doi.org/10.1029/2025JF009087).

### Intake and reproducibility findings

The bounded intake verifies the exact ScienceBase item IDs, titles, DOI citations, CC0 statements, file names, source byte counts, HTTPS USGS hosts and SHA-256 digests. The 449 MB raster archive is excluded from this first pass; the smaller environmental CSV, metadata XML, tabular ZIP and shapefile ZIP are preserved as a CI artifact for review. The workflow is configured to persist the machine-readable audit at data/validation/grand_canyon_aeolian_benchmark_report.json on main; the raw payloads remain external/CI-artifact data rather than being added to Git history.

- The environmental table has 58 rows, 17 columns, 58 unique Dune Atlas IDs and names, and no missing values.
- The topographic-change table has 88 rows across 24 sites: T1 has 16 sites (1984–2002); T2, T3 and T4 each have 24 sites (2002–2013, 2013–2021 and 2002–2021 respectively).
- The 2021 land-cover shapefile has 331 features across 24 site IDs, five classes and three geomorphic zones. Its .prj identifies EPSG:6404, NAD83(2011) / Arizona Central, with metre axes. The 331-row CSV attribute sidecar matches the shapefile attributes exactly.
- The published class definitions distinguish ActiveSand (less than 20% vegetation/biocrust with visible aeolian indicators) and InactiveSand (20% or more vegetation/biocrust). These are external Earth-study classes, not ANALOG-X labels.

### Published-result reproduction

For T3 (2013–2021), the downloaded table reproduces the paper's published mean values within rounding tolerance:

| Metric | Recomputed from source table | Published |
|---|---:|---:|
| Whole-dunefield Ztot | 4.8225 mm yr−1 | 4.8 mm yr−1 |
| Active-sand Ztot | 6.558 mm yr−1 | 6.56 mm yr−1 |
| Inactive-sand Ztot | 1.506 mm yr−1 | 1.51 mm yr−1 |
| Active-sand Znet | −1.9847 mm yr−1 | −1.98 mm yr−1 |
| Inactive-sand Znet | 0.0463 mm yr−1 | 0.05 mm yr−1 |

This reproduces the study's finding that active sand had over four times the mean total elevation change of inactive sand in the 2013–2021 interval. It is a successful reproduction of a published Earth study, not evidence of Mars transferability.

A separate within-site comparison uses only sites with both active and inactive values in the same T3 interval. **23 of 24 sites** have complete pairs for both Ztot and Znet. Active-sand Ztot exceeds inactive-sand Ztot at **22 of 23 paired sites**; the median active/inactive values are 4.776 and 0.726 mm yr−1, with a median within-site difference of 3.752 mm yr−1 and median ratio of 4.664. For Znet, active values are lower than inactive values at 20 of 23 paired sites (median −1.589 versus 0.000 mm yr−1; median paired difference −1.781 mm yr−1). These are descriptive paired summaries, not a significance test or causal attribution. Ztot is total vertical surface change (deposition plus erosion), not direct aeolian mass flux; runoff and other geomorphic agents can contribute, particularly within mapped inactive cover.

### Geometry and classification cautions

The raw shapefile has 253 valid and 78 invalid features under Shapely validity checks; all 78 invalid features are flagged for ring self-intersections. An in-memory make_valid diagnostic changes total area by approximately 5.7×10−10 m², but no repaired geometry is saved. A pairwise overlay diagnostic finds 23 same-site/same-zone cross-class overlaps above 0.1 m² (53.15 m² summed pairwise area; maximum 11.19 m²). Source-author review is required before polygon-area or candidate-window intersection work.

The shapefile class domain describes InactiveSand as 20% or more vegetation/biocrust, while the tabular Dune_Inact_Cover definition says greater than 20% and no visible aeolian indicators. Preserve the published categories and do not reclassify the exact 20% boundary without clarification. The 58-table DunefieldI identifiers and 24-site Site_No identifiers are not assumed to share a namespace; no crosswalk has been created.

### Permitted use and next gates

Use this as an external, field-mapped Earth aeolian-process reference for testing whether active/inactive surface indicators correspond to measured topographic change. Do not use it as a direct Moon/Mars analogue label set, a rover-safety dataset or proof of cross-planet transferability. The Earth-specific vegetation and biocrust controls are not transferable as Mars surface variables.

Before integrating it into a candidate-ranking model:
1. Obtain source-author review of the 78 geometry validity flags and the small class-boundary overlaps.
2. Establish any 58-to-24 site crosswalk only from authoritative spatial or tabular keys.
3. Pre-register a site/region-blocked evaluation using the 24 site groups; do not randomly split polygon rows.
4. Keep the paper's published summary reproduction separate from any new model evaluation.
5. Do not report ROC-AUC until the target task, independent labels, spatial holdout and class balance are defensible.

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
