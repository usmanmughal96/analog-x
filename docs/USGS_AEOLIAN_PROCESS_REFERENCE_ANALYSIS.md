# USGS aeolian process reference analysis

**Purpose:** extract descriptive, reproducible evidence from the five selected USGS CC0 releases without turning Earth reference measurements into planetary truth labels.

## Implementation

- Analyzer: `scripts/analyze_usgs_aeolian_process_data.py`
- Tests: `tests/test_usgs_aeolian_process_data.py`
- Integrated workflow: `.github/workflows/global-ranking-release.yml`
- Main-branch report publisher: `.github/workflows/publish-usgs-aeolian-analysis.yml`
- Generated report: `data/validation/usgs_aeolian_process_reference_analysis.json`
- Raw source inventory and CSVs: `data/validation/sciencebase_priority_data/`

The analyzer requires all 18 allowlisted CSVs and fails closed if a source file or required column is missing. It uses only Python's standard library.
The main-branch publisher first verifies the SHA-256 of every committed CSV against `data/validation/sciencebase_priority_data_inventory.json`, then runs the analyzer over those exact committed bytes. It publishes the report JSON through the guarded generated-data commit script. GitHub Pages is triggered again after the publisher workflow succeeds, so the interactive page receives the committed report rather than relying on a CI-only artifact.

## Analyses performed

### PAAD
- Count source records and distinct countries.
- Validate representative centre coordinates as finite WGS84 latitude/longitude pairs.
- Keep these points as source reference locations, not inferred dune-field boundaries.

### Colorado Plateau aeolian mass flux
- Count seasonal flux records and plot metadata records.
- Crosswalk `PlotID` values and report any unmatched identifiers.
- Summarize the source `Flux_100cm` column as raw numeric values. No unit is inferred or converted by ANALOG-X.

### Lees Ferry threshold, moisture, wind and topographic change
- Count threshold observations and valid NAD83 coordinate pairs.
- Stratify threshold/moisture/grain-size raw-column summaries by the source `Site` category (e.g. sandbar versus dunefield).
- Summarize moisture-transect and wind-series record counts and raw source columns.
- Retain DSM and TLS interval labels and counts without inferring topographic-change units.
- Do not conflate theoretical threshold estimates with field observations.

### Las Vegas Formation paleowetland
- Preserve sample metadata, dust-trap metadata, particle-size summary/detail, mineralogy, magnetic susceptibility and geochemistry record counts.
- Summarize sand/silt/clay percentages by source `Sample_Type`.
- Check that detailed particle-size-bin percentages sum to approximately 100% (within one percentage point).
- Summarize reported mineral percentages by sample table and, for alluvial material, by source size fraction.
- Crosswalk `Sample_no` values after trimming surrounding whitespace. Unmatched identifiers are reported explicitly rather than silently joined or discarded.

## First real-data results

The first integrated CI run of the analyzer used the downloaded USGS CSV payloads and produced these descriptive checks:

- **PAAD:** 45/45 records have valid representative WGS84 centre coordinates across 12 countries.
- **Colorado Plateau flux:** 751 seasonal flux records and 81 plot metadata records; all 81 distinct `PlotID` values in the flux table matched plot metadata.
- **Lees Ferry process observations:** 40 threshold records (32 sandbar, 8 dunefield), all 40 with valid NAD83 coordinate pairs; 219 moisture-transect records and 1,711 wind records.
- **Lees Ferry topographic change:** 24 DSM interval summaries and 61 non-empty TLS interval summaries.
- **Las Vegas Formation:** 22 wetland and 24 alluvial sample-metadata records; 110 particle-size summary rows; 46 detailed grain-size distributions; 22 wetland mineralogy records; 46 alluvial mineralogy records; 69 non-empty magnetic-susceptibility records; 69 non-empty geochemistry records.
- **Particle-size QA:** all 46 detailed distributions contain 51 size bins and sum to 99.95–100.04% (all within one percentage point of 100%).
- **LVF sediment texture:** for 22 rows labelled `Las_Vegas_Formation_Sediments`, mean sand/silt/clay fractions are 26.297% / 63.448% / 10.255%. For 24 rows labelled `Alluvium_<2mm`, the corresponding means are 89.805% / 7.612% / 2.583%.
- **Wetland mineralogy:** across 22 source samples, mean quartz, calcite and dolomite percentages are 9.828%, 38.554% and 38.397%, respectively.

These are source-table summaries, not new interpretations of geological origin. The LVF source publication itself discusses mixed aeolian and groundwater-discharge deposits; the ANALOG-X report does not recast every sample as pure aeolian sediment. The sample crosswalk also preserves unmatched IDs rather than silently assigning them to a sample location.

## Paired-location dry-down diagnostic

A follow-on analysis was added to the same standard-library analyzer and executed by the scientific CI workflow against the downloaded USGS CSV payload. It uses the 40-row Lees Ferry threshold table and asks a narrower, testable question: **at the same published field coordinate, how did the paired moisture and empirical PI-SWERL threshold fields change between the first and last survey days available for that location?**

Pairing is by source `Site` plus the published NAD83 latitude/longitude pair, rounded only to the eight decimal places present in the source. This avoids splitting one location into multiple samples where its `Location_ID` suffix changes with the survey day (for example, `LFD1.0` and `LFD1.2`). Where a coordinate has multiple rows on one day, the analyzer takes the within-day median for each metric, then compares the earliest and latest days with both measures present. Sandbar and Dunefield results remain separate.

| Setting | Same-coordinate pairs | Moisture decreased | Empirical PI-SWERL threshold decreased | Both decreased | Median endpoint Δ moisture (raw) | Median endpoint Δ PI-SWERL (raw) |
|---|---:|---:|---:|---:|---:|---:|
| Sandbar (Day 1 → Day 4) | 8 | 8/8 | 8/8 | 8/8 | −3.95343812 | −0.46483292 |
| Dunefield (Day 0 → Day 2) | 4 | 0/4 | 3/4 | 0/4 | +2.16445216 | −0.02395744 |

The daily Sandbar medians across the eight coordinate-location medians show the same broad direction: source `Volumetric_Water` fell from 32.35256229 on Day 1 to 24.28003919 on Day 4; empirical `PI-SWERL_u*t` fell from 1.04467433 to 0.55435635. The Dunefield observations span a different interval and move differently: the four-location median moisture rose from 3.69565746 (Day 0) to 4.97665975 (Day 2), while the median empirical PI-SWERL field moved from 0.55844997 to 0.56749831. Do not compare those setting medians as if they came from the same dates or experimental interval.

**Measurement separation:** `PI-SWERL_u*t` is the empirical source column used for the paired comparison. The theoretical Fécan, Bagnold and Shao–Lu estimate columns are explicitly excluded. No unit conversion or unit inference is performed; all deltas are reported in source-native raw units. The USGS paper describes the field campaign as measuring threshold friction velocity under different moisture conditions and reports that empirical threshold declined as sandbar sediment dried (Sankey et al., 2022, [DOI: 10.1029/2022JF006816](https://doi.org/10.1029/2022JF006816)). The ANALOG-X calculation is a descriptive re-analysis of that same campaign, not an independent replication.

**Interpretation boundary:** these 12 coordinate pairs are not 12 independent study sites, the paired endpoints are not a causal estimate, and the observation window is short. The result supports process-aware experiment design and demonstrates why surface setting and time interval must remain explicit. It creates no planetary labels, Earth–Mars process-transfer score, independent validation sample, or ANALOG-X field observations. Reproducible output is nested at `source_release_summary.lees_ferry_process.paired_location_drying_response` in `data/validation/usgs_aeolian_process_reference_analysis.json`.

## Corrected source-row accounting (5 December 2026)

The source inventory records intentionally empty comma-delimited rows in three tables. The earlier descriptive analyzer counted those rows as records. The parser now excludes all-empty rows and emits a per-table retained/empty-row accounting object in the generated JSON report. Correct populated-record counts are **61 TLS** (7 all-empty rows excluded), **69 magnetic-susceptibility** (76 excluded) and **69 geochemistry** (72 excluded). The DSM table remains 24. This changes descriptive row counts only; it does not change source bytes, checksums, sample labels or scientific interpretation.

## Scientific and governance limits

- These are external USGS terrestrial research datasets, not measurements collected at ANALOG-X's Pakistan candidate sites.
- The datasets represent different field campaigns, environments, sampling designs and temporal/spatial supports. They are not pooled into a single normalized physical model.
- Units are not guessed from column names. The source data dictionary is retained; any unit conversion requires a verified definition and a separate reviewed method.
- PAAD centre points do not establish complete field-study footprints or candidate-window intersections.
- No physical field observations, independent-review decisions, positive/negative labels, AUC-eligible cases, candidate verdicts or rover-suitability claims are created.
- The output is evidence for designing and comparing aeolian experiments; it does not establish Earth-to-Moon/Mars transferability.


### Paired endpoint-delta rank association (descriptive only)

The analyzer additionally computes, separately within each source Site category, Spearman rank correlation between the coordinate-level endpoint delta in `Volumetric_Water` and the corresponding endpoint delta in empirical `PI-SWERL_u*t`. A leave-one-coordinate-location-out range is reported to show sensitivity to individual locations. No p-value is calculated.

From the committed source-derived coordinate endpoint table:

| Setting | Coordinate locations | Spearman rho | Leave-one-location-out rho range |
|---|---:|---:|---:|
| Sandbar | 8 | 0.5238 | 0.2857 to 0.8571 |
| Dunefield | 4 | 0.8000 | 0.5000 to 1.0000 |

The Dunefield estimate is especially fragile because it contains only four coordinate locations. Both settings are small, purposively located observations within one short experiment, and nearby points may be statistically dependent. The rank association is descriptive rather than causal, has no inferential p-value, and does not establish a reusable moisture-threshold relationship or Earth–Mars transfer. The generated JSON exposes this under `summary_by_site[site].within_setting_endpoint_delta_association` after the guarded report publisher reruns with the updated analyzer.

## Reproducibility

The source-fetch workflow downloads only the exact allowlisted CC0 CSV filenames from the verified USGS ScienceBase item IDs, records SHA-256 checksums and CSV schema audits, and retains the source bytes in the repository. The main-branch publisher checks every committed source CSV against that inventory before running the descriptive analyzer. The JSON report preserves counts, numeric summaries, source-column names, sample crosswalks and governance limits; it is published on `main` through the guarded generated-data commit step and triggers a Pages redeploy.


## Source-verified Lees Ferry measurement metadata

The generated JSON now carries a dedicated measurement_metadata.lees_ferry_2021 object so a reviewer can inspect the source interpretation alongside the raw summaries. It records the study window, sampling design, official catalog bounding extent, the source coordinate-field labels and the limits of the spatial support.

For the two variables used in the paired diagnostic, the original study specifies that surface volumetric water content was measured with an SM150 sensor and calibrated against laboratory samples, while the empirical PI-SWERL threshold friction velocity was derived from instrument rotation speed with a surface-roughness correction. The threshold was identified from PM10 response, with optical-gate observations corroborating saltation. The verified units are percent by volume and m s−1, respectively. No conversion is applied to the stored values. These definitions describe the instrument and campaign conditions; they do not establish a natural-wind transport rate or a Mars-equivalent threshold.

The official USGS catalog publishes a bounding extent, not a field-survey polygon. The CSV contains 40 threshold rows across 12 repeated Site+coordinate locations. Those points support the paired-location diagnostic but do not define complete surface coverage. The report therefore does not generate a polygon, EPSG assignment, candidate-window intersection or area-based overlap from the bounding box.

Sources: [USGS data release](https://doi.org/10.5066/P91WBUYO), [USGS Science Data Catalog spatial metadata](https://data.usgs.gov/datacatalog/data/USGS%3A634d6e85d34e47431c14d371), and [Sankey et al. (2022)](https://doi.org/10.1029/2022JF006816).
