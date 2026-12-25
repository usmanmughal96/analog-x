# External Ground-Reference Data and Multi-Scale Terrain Evidence

**Evidence snapshot:** 25 December 2026  
**Purpose:** strengthen the current scientific evidence narrative using public datasets and products already available, without building new application features or inflating project validation counts.

## 1. The field-data statement needs to be precise

ANALOG-X contains **real, measured external field-study data**. The USGS integration already includes five CC0 data releases, 18 CSV files (279,351 bytes), checksummed and schema-audited. These include field measurements of aeolian flux, wind, moisture, threshold friction velocity, repeat topographic change, particle size, mineralogy, magnetic susceptibility and geochemistry.

Selected source-derived counts include:

| External field-study evidence | Records / observations in source data |
|---|---:|
| Colorado Plateau aeolian-flux measurements | 751 |
| Colorado Plateau plot metadata records | 81 |
| Lees Ferry threshold observations | 40 |
| Lees Ferry moisture-transect records | 219 |
| Lees Ferry wind records | 1,711 |
| Lees Ferry DSM change intervals | 24 |
| Lees Ferry terrestrial-laser-scanning change intervals | 61 |
| Las Vegas Formation wetland samples | 22 |
| Las Vegas alluvial samples | 24 |

The repeat-location Lees Ferry analysis also preserves temporal variation rather than flattening all samples into one average. Across eight sandbar coordinate locations, all eight had lower source-native moisture and empirical PI-SWERL threshold values at the final endpoint than at the first endpoint (Day 1 to Day 4). Across four dunefield locations (Day 0 to Day 2), three had a lower empirical threshold, but none had both moisture and empirical threshold decrease. These are small, purposively located, within-study descriptive comparisons—not causal effects, independent sites, model labels or Earth–Mars validation.

**Correct statement:** ANALOG-X already reproduces and audits public USGS field-study measurements. It has not yet collected its own physical observations at Chagai, Hamun-i-Mashkel, Koh-i-Sultan or Hispar. The project-owned Pakistan field ledger therefore remains at zero. External USGS observations must not be copied into that ledger.

Source analysis and raw CSVs:
- [Machine-readable USGS process report](../data/validation/usgs_aeolian_process_reference_analysis.json)
- [USGS aeolian methods and limitations](USGS_AEOLIAN_PROCESS_REFERENCE_ANALYSIS.md)
- [Checksummed source CSV inventory](../data/validation/sciencebase_priority_data_inventory.json)

## 2. Additional real Antarctic field datasets identified

Three further USAP Data Center datasets provide complementary measurements from the McMurdo Dry Valleys—an established cold-desert analogue research setting. Dataset metadata, DOI, variables, license and file listings were checked against the repository pages. The raw files have **not** been imported into ANALOG-X: their download controls require reCAPTCHA, and no access control was bypassed.

| Dataset | What was actually measured | Listed data file | Evidence state |
|---|---|---|---|
| [Levy (2026), DOI 10.15784/602028](https://www.usap-dc.org/view/dataset/602028) | Soil temperature, soil moisture and electrical conductivity in Taylor, Wright and Beacon Valleys; water tracks and dry inter-track soils; 0, 10, 20 and 30 cm depth; 2-minute summer / hourly winter cadence; 18 Dec 2022–19 Jan 2025 | 3.3 MB ZIP; MD5 `cad4c27d74f8becc4d8bd6840fb31f7f` | Metadata verified; payload not ingested |
| [Levy (2023), DOI 10.15784/601703](https://www.usap-dc.org/view/dataset/601703) | Major ions in snow/ice melt, streams/rivers, water-track groundwater, ponds and lakes, measured by ion chromatography | `wt_chem.csv`, 80.8 kB; MD5 `86d44b1e6914a86410d37ca03b2def70` | Metadata verified; payload not ingested |
| [Levy (2025), DOI 10.15784/601946](https://www.usap-dc.org/view/dataset/601946) | Acid-soluble aluminium in wetland and dry inter-track soils, sampled at 0–40 cm in 2022–23; 1 M acetic-acid extraction and Aluminon photometry | `al_data_submit.csv`, 22.7 kB; MD5 `9851db5cf1bb7e9dedac034443483fc5` | Metadata verified; payload not ingested |

All three USAP records state **CC BY 4.0**. Cite and attribute the source record before any later reuse. The measured variables and sampling designs are valuable for designing cold-desert soil, moisture, salinity and geochemistry campaigns. They are not measurements of the Pakistan candidates, not planetary labels and not expert reviews of ANALOG-X.

The [USAP Antarctic Earth Sciences project record](https://www.usap-dc.org/view/project/p0010286) lists a broader research programme. ANALOG-X now has **six metadata-verified USAP records** in its inventory: three core soil/water/geochemistry references and three additional reflectance, water-activity/perchlorate and field-capacity references. All six raw payloads remain un-ingested; provider metadata and file listings are not presented as processed measurements.

## 2A. Three additional USAP-DC datasets for wet/dry cold-desert process research

The USAP-DC catalogue also exposes three further datasets from the McMurdo Dry Valleys research programme. These are registered as **metadata-verified, raw-payload-not-ingested** references. File listings and metadata are not represented as project-processed measurements.

| Dataset | Provider-reported scope | Listed payload | Evidence state |
|---|---|---|---|
| [Levy (2026), DOI 10.15784/602087](https://www.usap-dc.org/view/dataset/602087) | Drone-borne visible-to-near-infrared reflectance over wet/dry soil surfaces; 960–1700 nm spectral coverage with approximately 6 nm spacing | 52.8 MB ZIP, `2024_2025_airborne_spectra_G083.zip` | Metadata verified; raw archive not ingested |
| [Levy (2026), DOI 10.15784/602079](https://www.usap-dc.org/view/dataset/602079) | Major ions by ion chromatography, perchlorate by ion-selective electrode and water activity | 17.5 kB CSV listing | Metadata verified; raw CSV not ingested |
| [Levy (2026), DOI 10.15784/602080](https://www.usap-dc.org/view/dataset/602080) | Laboratory soil field-capacity / water-retention measurements | 1.3 kB CSV listing | Metadata verified; raw CSV not ingested |

All three catalogue records state **CC BY 4.0**. The drone spectra are potentially useful for reflectance-to-field-state research, while field capacity and water chemistry can help design moisture/salinity sampling. These are not direct mineral identifications, not measurements of Pakistan sites, and not evidence of Mars brines. Source calibration, sample IDs, location footprints, instrument details, lab methods and analytical limits must be checked before integrating the payloads.

## 2B. Two additional 2026 USGS aeolian process references

Two public USGS datasets are now recorded as metadata-only research leads:

| Dataset | Source scope | DOI / terms | Evidence state |
|---|---|---|---|
| [Topographic change, vegetation change, drift potential and resultant drift direction](https://doi.org/10.5066/P13RVYDL) | LiDAR-derived terrain/vegetation change and wind-station drift potential/direction at six monitoring sites; source campaign period and file-specific time ranges must be audited | DOI 10.5066/P13RVYDL · CC0 1.0 Universal | Metadata reference only; payload not ingested |
| [Aeolian sediment mass and horizontal sediment flux](https://doi.org/10.5066/P143XXKP) | BSNE sediment-trap mass and horizontal flux at monitored uranium-mining locations and a reference site, with source records spanning 2013–2025 | DOI 10.5066/P143XXKP · CC0 1.0 Universal | Metadata reference only; payload not ingested |

These releases can deepen process-method comparisons, but the industrial/mining context of the second release is not automatically transferable to natural dune fields or Mars. Before analysis, inspect native units, trap geometry and height, deployment interval, wind-station calibration, site footprints, CRS and source QA. Do not combine drift potential with measured mass flux as if they were the same variable.

## 2C. NASA Perseverance MEDA archive: catalogue audit complete, sensor ingestion still open

The [NASA PDS MEDA evidence pipeline](MARS_MEDA_EVIDENCE_PIPELINE.md) retrieved and audited the calibrated-environment collection inventory on 25 December 2026. The PDS catalogue snapshot was version **17.0**, with product dates 19 February 2021–14 September 2026 (the instrument page describes the stream as ongoing). The 1,142,900-byte CSV contains **11,429 unique product LIDs across 1,862 SOLs** (SOL 1–1979), with 1,861 ATS, 1,861 PS, 1,861 RHS, 265 WS wind, 1,862 ENG, 1,859 TIRS and 1,860 RDS product IDs. The inventory SHA-256 is `8bca4b1f984c38ff16cc7f75ef5d6be822cebbd9e90e45b2eb66a11cb3adc68f`; the [machine-readable snapshot](../data/planetary/meda_catalog_inventory_snapshot_2026-12-25.json) preserves the exact metadata.

**No calibrated MEDA measurement CSVs have been downloaded or decoded:** sensor-file downloads, decoded measurement rows and scientific summaries remain zero. Product IDs/SOL coverage are catalogue metadata, not observations or valid-data counts. The PDS README requires excluding humidity products before Sol 63 and wind products before Sol 36, preserving missing values and the `9999999999` sentinel, using valid derived products where available and retaining product versions/quality flags.

MEDA is a local rover-site record, not a global Mars weather network. The next step is a bounded, predeclared per-SOL measurement pilot with labels, checksums, units, sensor flags and time-level ancillary geometry.

## 3. The 925 m figure is common comparison support—not the resolution of the whole project

The current 925 m value comes from a deliberate scale-matching step: regional Earth and planetary descriptors are brought to a common support because the selected MOLA 64-pixel-per-degree Mars comparison grid is approximately 0.926 km near the equator. It is not the native scale of every input and not the maximum local detail in ANALOG-X.

| Body / product | Native or source posting | What ANALOG-X currently does with it | What remains unproven |
|---|---:|---|---|
| Earth — Copernicus GLO-30 | 30 m | Selected Earth parent areas have separate 30 m diagnostics; matched interplanetary descriptors are also reported at ~925 m | Not a global GLO-30 search; DSM is not bare-earth terrain |
| Mars — HiRISE DTEEC_017762_1890_018039_1890_A01 | 1.0114 m/pixel | Full local DTM processed; derived morphology summaries use ~10 m support; 73.34% valid coverage; 53 co-located observed MOLA cells compared | This local DTM footprint does **not** intersect the original MOLA comparison AOI; the MOLA comparison is not independent vertical truth; no rover mobility assessment |
| Mars — USGS controlled CTX DTMs | ~20.03 m posting | Two COG windows processed within the original Nili Patera MOLA AOI | Provider QA reports mean differences of about +122.5 m and +124.6 m against MOLA; they remain flagged for specialist review, not accepted as independent vertical control |
| Mars — MOLA MEGDR | ~0.926 km near equator | Regional cross-body terrain comparison | Selected original Nili Patera window has 50.53% observed-cell coverage |
| Moon — NASA/GSFC LOLA Site04 LDEM | 5 m interpolated grid; companion native product 80 m | 3,200 × 3,200 local grid with 10.24 million valid interpolated pixels and source RMS-error layers | Positive direct LOLA return support is only 9.154%; interpolated terrain coverage is not direct measurement density or safety |
| Moon — LROC NAC_DTM_ESALL_SR12 | 2 m/pixel | Product metadata and a 23.86 MB GeoTIFF listing identified for the Shackleton Rim / ESA lander area | Raster not downloaded or processed here; exact Site04 overlap, valid support, co-registration and vertical-reference agreement remain untested |

A peer-reviewed 2025 *Planetary Science Journal* paper by Hemmi et al. reports 1 m/pixel south-polar NAC shape-from-shading DTMs with stated ±1 m vertical precision for six specified ROIs. This demonstrates that meter-scale lunar topography exists in the literature; it does **not** mean ANALOG-X has processed those six datasets or that the precision transfers to its own Site04 products. The same paper discusses limitations of stereo DTM hazard detection and metre-scale smoothing. Use it as independent method literature, not as project validation.

**Practical interpretation:** the project has multi-scale local evidence (30 m Earth, ~1 m Mars HiRISE, ~20 m Mars CTX, 5 m interpolated lunar LOLA, and a catalogued 2 m lunar NAC DTM) plus a coarsened ~925 m common comparison layer. The local products are geographically bounded and have their own support, registration and data-quality limitations. They do not combine into a continuous, globally complete rover-scale surface model.

## 4. Independent-review count remains zero

External datasets and peer-reviewed publications are **not** returned decisions from the project's blinded review instruments.

- Terrain packet: 96 cases, 0 returned decisions.
- ATFA packet: 41 cases, 0 returned decisions.
- Project-owned Pakistan physical observations: 0.

The release gate is still blocked until the owner completes the required data-handling notice and real reviewers return scoped decisions. Do not manufacture reviewer identities, agreement, endorsements, labels or accuracy metrics. The published external USGS / USAP / planetary-science evidence improves context and method defensibility, but it does not close the review gate.

## 5. Evidence and wording safe for judging

Use this summary:

> ANALOG-X already integrates and reproducibly analyses five public USGS field-data releases (18 checksummed CSVs), and catalogs six metadata-verified USAP Antarctic datasets spanning soil sensors, water chemistry, soil geochemistry, drone reflectance and field capacity. All six USAP raw payloads remain un-ingested. It separates external field-study measurements from project-owned Pakistan observations, which remain uncollected. Its terrain evidence is multi-scale: 30 m Earth diagnostics, a local ~1 m HiRISE Mars DTM, ~20 m CTX DTM windows, a 5 m interpolated lunar LOLA surface and a catalogued 2 m LROC NAC product, while retaining ~925 m as the matched Earth–planetary comparison support. No independent reviewer decisions, candidate accuracy, rover traversability or safety certification are claimed.

Machine-readable companion: [external ground-reference inventory](../data/validation/external_ground_reference_inventory.json). Canonical source states remain in [source_registry.json](../data/source_registry.json) and the live reviewer gate remains in [independent-review release readiness](../data/validation/independent_review_release_readiness.json).

## References

1. Levy, J. (2026). *Active Layer Soil Temperature, Soil Moisture, and Electrical Conductivity from Water Tracks in the McMurdo Dry Valleys*. USAP-DC. [doi:10.15784/602028](https://doi.org/10.15784/602028).
2. Levy, J. (2023). *Surface Water Geochemistry from the McMurdo Dry Valleys*. USAP-DC. [doi:10.15784/601703](https://doi.org/10.15784/601703).
3. Levy, J. (2025). *Soil aluminum concentrations from Taylor Valley, Antarctica*. USAP-DC. [doi:10.15784/601946](https://doi.org/10.15784/601946).
4. Hemmi, R. et al. (2025). *LROC NAC-derived Meter-scale Topography of the Moon’s South Polar Landing Sites: Digital Terrain Models and Their Quality Assessments*. *The Planetary Science Journal*, 6, 264. [doi:10.3847/PSJ/ae10a4](https://doi.org/10.3847/PSJ/ae10a4).
5. LROC Data Node. *NAC_DTM_ESALL_SR12 — Shackleton Crater Rim Potential Landing Site for ESA Lunar Lander DTM*. [Product metadata](https://data.lroc.im-ldi.com/lroc/view_rdr_product/NAC_DTM_ESALL_SR12).
