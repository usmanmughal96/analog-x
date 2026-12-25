# NASA PDS Mars 2020 MEDA data intake specification

**Snapshot:** 25 December 2026  
**Evidence state in ANALOG-X:** metadata-only; no MEDA raw or calibrated science payloads have been ingested or analysed by this project.

## Source identity

- Provider: NASA Planetary Data System (PDS), Atmospheres Node
- Investigation: Mars 2020 / Perseverance
- Instrument: Mars Environmental Dynamics Analyzer (MEDA)
- Calibrated environmental collection: `urn:nasa:pds:mars2020_meda:data_calibrated_env`
- Collection version observed: **17.0**
- Parent-bundle DOI: **10.17189/1522849**
- Collection date span in the PDS catalogue snapshot: **2021-02-19T09:28:53.967Z to 2026-09-14T02:47:18.129Z**
- Bundle: [PDS MEDA online directory](https://atmos.nmsu.edu/PDS/data/PDS4/Mars2020/mars2020_meda/)
- Calibrated environmental collection inventory: [CSV inventory](https://atmos.nmsu.edu/PDS/data/PDS4/Mars2020/mars2020_meda/data_calibrated_env/collection_meda_data_calibrated_env_inventory.csv)
- [PDS collection page](https://pds.nasa.gov/ds-view/pds/viewCollection.jsp?identifier=urn%3Anasa%3Apds%3Amars2020_meda%3Adata_calibrated_env)
- [MEDA archive guidance and documentation](https://pds-atmospheres.nmsu.edu/data_and_services/atmospheres_data/PERSEVERANCE/meda.html)
- [Bundle README](https://atmos.nmsu.edu/PDS/data/PDS4/Mars2020/mars2020_meda/readme.txt)

The PDS collection is a continuing archive. The date range above is the observed collection-version snapshot, not a promise that no newer products will be released.

## Available measurements

The MEDA instrument suite includes wind, air temperature, thermal-infrared surface/atmosphere temperatures, relative humidity, pressure, radiation/dust and SkyCam imaging. Environmental sensor products are CSV files with per-product PDS4 XML labels; SkyCam products are image arrays.

The PDS README distinguishes:
- **Raw:** instrument measurements before calibration.
- **Partially processed:** intermediate engineering/health products.
- **Calibrated:** physical environmental magnitudes after applying calibration equations.
- **Derived:** higher-level products that use assumptions/models; available for selected pressure, humidity, TIRS and wind measurements.

For analysis, use derived products where available and recommended by the archive; use calibrated products otherwise. Preserve the processing level, product version, labels and source-specific invalid-value semantics. Do not merge raw, calibrated and derived columns as though they were identical measurements.

## Mandatory source-quality exclusions

The PDS MEDA README explicitly warns:
- Relative-humidity sensor data **before Sol 63** are not considered reliable for scientific analysis.
- Wind sensor data **before Sol 36** are not considered reliable for scientific analysis.
- Some derived products have empty columns for intervals that are not reliable; the calibrated data must be checked where inconsistencies are found.
- Empty columns and the sentinel value `9999999999` have product-specific meanings; they must not be silently converted to zero.
- Data files are versioned; use the highest version for a product and preserve the version decision.

These rules must become executable ingestion tests, not merely prose notes.

## Recommended first pilot

1. Retrieve and checksum the calibrated collection inventory CSV, its PDS4 collection XML, bundle README, and relevant SIS documents.
2. Parse the inventory without downloading the entire archive. Build a per-SOL manifest with product path, sensor, processing level, product version, time span, size and label reference.
3. Declare a sampling design before looking at results: seasonal/time-window strata, one or more dust-context windows, and matched non-event/control windows where the archive permits.
4. Retrieve a small, complete set of per-SOL CSV products for calibrated wind, air temperature, TIRS, pressure, humidity and RDS. For sensors with valid derived products, acquire those too and preserve the relationship to calibrated products.
5. Parse every CSV against its PDS4 XML label. Preserve original units, column descriptions, missing-value sentinels, quality flags, UTC/LMST/solar-longitude context and product version.
6. Run sensor-specific QA, data-coverage accounting, diurnal/seasonal summaries and event/control comparisons. Record failures and not-attempted rows.
7. Only then add a process-level comparison to the USGS aeolian and USAP field-reference evidence.

## Scientific questions worth testing

- How do near-surface wind speed/direction and dust/radiation indicators co-vary over the same Sol windows?
- Which local meteorological regimes and diurnal cycles are represented by the observed Mars sensor data, and which are absent from candidate Earth process datasets?
- Do candidate Earth field sites reproduce a named process behaviour (for example, sediment mobilisation under dry, windy conditions), after accounting for atmospheric and material differences?
- Which next Earth observation or field measurement would reduce uncertainty about the declared process question?

Do not compare raw Earth and Mars wind thresholds directly without accounting for air density, gravity, grain-size distribution, cohesion, pressure, atmospheric composition and the instrument/sample support. MEDA does not measure regolith strength or wheel trafficability.

## Reproduction and publication requirements

A future integration must add:
- immutable raw archive inputs or stable PDS URLs plus SHA-256 and collection/product versions;
- sensor-specific parsers and tests;
- per-SOL completeness and missing-value reports;
- source-native units and documented conversion code only;
- a dataset-level reproducibility note and DOI citation;
- source registry state upgraded from `metadata_only` only after payload retrieval and reproducible processing are complete.

No MEDA-derived result is currently part of ANALOG-X candidate ranking, ATFA score, field validation or mission safety.
