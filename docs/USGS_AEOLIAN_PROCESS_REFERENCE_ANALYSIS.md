# USGS aeolian process reference analysis

**Purpose:** extract descriptive, reproducible evidence from the five selected USGS CC0 releases without turning Earth reference measurements into planetary truth labels.

## Implementation

- Analyzer: `scripts/analyze_usgs_aeolian_process_data.py`
- Tests: `tests/test_usgs_aeolian_process_data.py`
- Integrated workflow: `.github/workflows/global-ranking-release.yml`
- Generated report: `data/validation/usgs_aeolian_process_reference_analysis.json`
- Raw source inventory and CSVs: `data/validation/sciencebase_priority_data/`

The analyzer requires all 18 allowlisted CSVs and fails closed if a source file or required column is missing. It uses only Python's standard library.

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

## Scientific and governance limits

- These are external USGS terrestrial research datasets, not measurements collected at ANALOG-X's Pakistan candidate sites.
- The datasets represent different field campaigns, environments, sampling designs and temporal/spatial supports. They are not pooled into a single normalized physical model.
- Units are not guessed from column names. The source data dictionary is retained; any unit conversion requires a verified definition and a separate reviewed method.
- PAAD centre points do not establish complete field-study footprints or candidate-window intersections.
- No physical field observations, independent-review decisions, positive/negative labels, AUC-eligible cases, candidate verdicts or rover-suitability claims are created.
- The output is evidence for designing and comparing aeolian experiments; it does not establish Earth-to-Moon/Mars transferability.

## Reproducibility

The workflow downloads only the exact allowlisted CC0 CSV filenames from the verified USGS ScienceBase item IDs, records SHA-256 checksums and CSV schema audits, then runs the descriptive analyzer over those downloaded bytes. The JSON report preserves counts, numeric summaries, source-column names, sample crosswalks and governance limits. The original CSVs and report are retained as a CI artifact and published on `main` by the guarded generated-data commit step.
