# ANALOG-X research maturity and worldwide impact framework

**Audit date:** 25 December 2026  
**Purpose:** state what the project has demonstrated, what maturity it has actually reached, and what evidence would justify each stronger claim.

## Executive judgement

ANALOG-X is an **R2 — reproducible, evidence-integrated research prototype** under the project-defined rubric below. It is more than a static hackathon mock-up: it contains a reproducible global terrain search, selected Earth/Moon/Mars data processing, public Earth-process data reproductions, source-to-artifact provenance, testable workflows and field/reviewer protocols.

It is **not yet independently validated planetary-analogue decision support**, a field-tested rover planning system, or a platform with verified worldwide downstream adoption.

The project has a real international research footprint: its source and method network spans NASA/PDS, USGS, USAP-DC, Copernicus and other public Earth/planetary data services; the global terrain inventory spans worldwide land tiles; and the PAAD reference dataset contains 45 representative dune-field centres across 12 countries. Those are demonstrated data/source reach, not proof that researchers worldwide have used or benefited from ANALOG-X.

## Project-defined research maturity rubric

This rubric is an internal project management scale. It is **not** NASA Technology Readiness Level, an external certification, a peer-review rating or a universal scientific maturity standard.

| Level | Definition | Minimum evidence |
|---|---|---|
| R0 — concept | Research question and proposed approach only | Written hypothesis and scope |
| R1 — executable prototype | Software runs and can display or transform selected data | Reproducible build, source description and basic tests |
| R2 — evidence-integrated prototype | Multiple real source families, reproducible processing, provenance and explicit limitations are available | Versioned source registry, reproducible data outputs, automated contracts and documented uncertainty boundaries |
| R3 — independently evaluated research system | Independent experts and spatially/time-blocked tests evaluate scientific claims against predeclared criteria | Returned qualified reviews, blind holdouts, agreement analysis, cross-source robustness and a public evaluation report |
| R4 — field-tested decision support | Site-specific predictions or experiment choices are tested against permitted physical observations and independent reference measurements | Registered protocols, calibrated instruments, field ledger, repeat observations and blinded outcome comparisons |
| R5 — externally adopted research infrastructure | Independent groups repeatedly reuse the system and report decision or research benefits | Verifiable citations, third-party integrations, repeat field campaigns, public case studies and documented operational outcomes |

**Current overall level: R2.** Reaching R3 requires independent evaluation; more source files or more lines of code do not by themselves advance the level.

## Maturity by dimension

| Dimension | Current assessment | Evidence that exists | What prevents a stronger assessment |
|---|---|---|---|
| Data engineering and coverage | R2 | 26,475/26,475 GLO-90 land tiles processed; 5,852,396 terrain windows; multi-source planetary and Earth datasets | Coverage is not independent accuracy; some environmental enrichment and product footprints remain partial |
| Reproducibility and software contracts | R2 | Checksummed source bundles, unit/regression tests, CI, provenance graph, versioned outputs; 65 registered sources and 132 present artifact paths | Repository checks cannot independently establish scientific validity |
| Earth-process evidence | R2 | Public USGS field-study CSVs retrieved, checksummed, schema-audited and descriptively reproduced | No independent Mars-transfer benchmark labels; some external spatial joins and source semantics remain unresolved |
| Planetary data interpretation | R2 (bounded) | Selected MOLA/HiRISE/CTX, LOLA/Diviner/PSR products plus 166,248 decoded MEDA derived-pressure rows across three sols, with PDS labels and integrity checks | The MEDA sample is one sensor and three sols; uncertainty is empty, two unexplained extreme values need review, and geometry is not joined |
| Terrain-source robustness | R2 (bounded) | NASADEM 1-arc-second vs Copernicus GLO-30 terrain descriptors cross-checked for 7 of 10 Earth sites; approximate Spearman rank concordance 0.9643 for tested median/p90 slope and p90 local-relief metrics | Three sites fall outside NASADEM coverage; Copernicus DSM and NASADEM surface/elevation semantics differ; concordance is not absolute elevation accuracy or ground truth |
| Environmental robustness | R2 (bounded) | NASA POWER screen plus completed 13-centre ERA5 sensitivity comparison (13/13, 99.5%+ coverage; 8 agreements / 5 disagreements); four-site HLS acquisition inventory; three-SOL MEDA pressure pilot | ERA5/POWER are both reanalyses, not station ground truth; HLS pixels/QA remain unprocessed; no site weather-station observations or joined MEDA ancillary geometry |
| AI / JEPA / foundation models | R1 | Research architecture, registries, evaluation design and fail-closed information-gain bridge | No JEPA checkpoint/inference, calibrated predictive uncertainty, Prithvi run or spatial/temporal holdout result |
| Independent scientific validation | R0–R1 | 96 blind terrain cases and 41 ATFA cases prepared | Zero returned expert decisions; owner-controlled reviewer data notice remains incomplete |
| Pakistan field validation | R1 planning only | Four candidate research windows, equipment/method schemas and paired-site protocol | Zero project-owned physical observations; no executed or independently reviewed field campaign |
| Rover / mission operations | R0–R1 planning only | Lunar illumination and field/rover measurement specifications | No named rover envelope, route trials, traction/sinkage tests or mission-safety evidence |
| External research adoption | R1 public availability only | Public MIT-licensed software repository and shareable methods/data references | No independently verified third-party deployments, citations, field reuse or operational decisions recorded |


### NASA HLS temporal coverage — metadata inventory complete

The NASA LP DAAC / Earthdata CMR-STAC inventory now records **6,646 scene hits across four Pakistan research-window searches** and **5,691 unique HLS scene identifiers** across those searches. It covers HLSL30_2.0 and HLSS30_2.0 30 m products over 1 January 2018–24 December 2026. The four representative-coordinate buffers are not surveyed site boundaries.

| Reference window | Scene hits | Unique acquisition dates | Date coverage | Scene-level cloud below 20% |
|---|---:|---:|---|---:|
| Koh-i-Sultan / Chagai | 958 | 897 | 2018-01-08–2026-12-22 | 776 |
| Chagai small playas | 955 | 897 | 2018-01-08–2026-12-22 | 758 |
| Hamun-i-Mashkel | 1,896 | 1,629 | 2018-01-02–2026-12-22 | 1,458 |
| Hispar Glacier / Karakoram | 2,837 | 1,394 | 2018-01-01–2026-12-22 | 146 |

Per-site scene hits overlap across reference buffers; they must not be summed as 6,646 unique scenes. The selector now nominates one scene for DJF, MAM, JJA and SON within the same 2026 season-year, MGRS tile and collection at each reference window: **16 candidate slots and 16 distinct granule IDs across the four sites** (no cross-site scene reuse). Koh, Chagai small playas and Hamun-i-Mashkel each have four candidate scenes below 20% scene-level cloud; Hispar has three, with its DJF candidate at 47%. Chagai and Hamun share tile T41RMM but are kept distinct by collection (S30 versus L30) and selected granule IDs. Scene-level cloud metadata is not a pixel-level cloud/shadow/snow mask. **Zero reflectance pixels and zero QA pixels have been decoded**, no indices have been computed, and no JEPA/Prithvi inference has run. These are retrieval candidates only, not processed four-frame chips or validated surface records. See [HLS metadata methods and limitations](HLS_TEMPORAL_INVENTORY.md) and [the machine-readable inventory](../data/pakistan/hls_temporal_inventory.json).

### Bounded MEDA pressure measurements now processed

The 25 December 2026 PDS inventory audit remains metadata-only for the 11,429 calibrated-environment product LIDs. A separate, predeclared **derived pressure** pilot has now decoded **166,248 rows** from three PDS products (SOL 661, 1322 and 1979; 9,004,860 CSV/XML bytes). For each product, the pipeline preserves the PDS4 label, verifies the declared file name/size and MD5 when supplied, and records SHA-256 for both files.

The per-SOL median pressures are 728.13 Pa (SOL 661), 696.31 Pa (SOL 1322) and 685.53 Pa (SOL 1979). These are one-sol descriptive summaries, not a representative Mars climate sample or a temporal trend.

The data-quality audit identified three unresolved items that are now explicitly retained: (1) the PRESSURE_UNCERTAINTY column is empty in all 166,248 rows; (2) SOL 1322 has two 999,999,999 Pa readings that are not the PDS-documented 9,999,999,999 sentinel; and (3) the PDS label declares the uncertainty field's unit as kelvin. No readings are silently deleted or reinterpreted, and no calibrated fallback is used for empty derived columns. No quality-flag columns are present in these derived pressure files.

This advances the project from catalogue-only MEDA awareness to a **partially processed, sensor-bounded planetary data pipeline**. It does not create climatology, Earth–Mars transfer, analogue labels, rover suitability, independent validation or Pakistan field observations. See [MEDA pressure pilot methods and results](MEDA_PRESSURE_PILOT.md) and the [machine-readable report](../data/planetary/meda_pressure_pilot.json).

## What is already demonstrated globally

The claims below are intentionally separated from downstream impact.

### Demonstrated international research and data footprint

- **Global land discovery:** a complete processing run over the enumerated 26,475 Copernicus GLO-90 land tiles and 5,852,396 terrain windows. This demonstrates global-scale terrain discovery under the stated tile inventory, not global analog accuracy.
- **Cross-body scope:** selected Earth, lunar and Martian source products are represented in the same research workspace, with native-scale and coverage differences made explicit.
- **International external process references:** the USGS PAAD source contains 45 representative dune-field centres across 12 countries. These are reference centres, not site polygons or labels.
- **Mars in-situ evidence:** the NASA PDS MEDA v17.0 calibrated-environment inventory contains 11,429 unique product LIDs across 1,862 SOLs (catalogue metadata only). Separately, a bounded derived-pressure pilot decoded 166,248 actual measurement rows across SOL 661, 1322 and 1979. The pilot is partial and does not constitute Mars climatology or Earth–Mars transfer.
- **Public science sources:** data and documentation from NASA/PDS, USGS, USAP-DC and Copernicus are linked or integrated at explicitly stated evidence levels. Third-party source licences remain attached to their own data; the repository MIT licence does not relicense these data.
- **Open research artefacts:** public code, tests, protocols, source registries, reproducibility records and a research demo are available for inspection.
- **Competition recognition:** the project is recorded as a NASA Space Apps 2026 Global Nominee. This is competition recognition, not NASA scientific endorsement or proof of research adoption.

### Worldwide impact not yet demonstrated

As of this audit, the repository's evidence ledger contains no verified record of:
- an external research group adopting ANALOG-X for a published or operational study;
- a peer-reviewed paper citing ANALOG-X results;
- an independent research team reproducing the full workflow and reporting an outcome;
- a qualified expert returning a blind terrain or ATFA judgement;
- a completed ANALOG-X Pakistan field campaign;
- a rover/UGV trial whose blind outcomes show measurable decision benefit.

Absence of a record in this project ledger is not proof that nobody has ever viewed or informally used the site. It means no auditable downstream impact has been documented. Do not convert website views, Git clones, source-dataset counts or competition status into scientific impact.

**Correct public claim:** “ANALOG-X has established a public, internationally sourced research and data footprint. Independent worldwide adoption and downstream scientific impact are now explicit measurement goals, not claimed outcomes.”

## Highest-value recommendations and current implementation state

| Workstream | Priority | Current state | Next evidence gate |
|---|---:|---|---|
| NASA Perseverance MEDA | P0 | Calibrated catalogue: 11,429 product LIDs across 1,862 SOLs, metadata only. Separate derived-pressure pilot: 3 products / 166,248 decoded rows; PDS label integrity checks passed. | Resolve two unexplained SOL 1322 extremes, obtain specialist guidance on empty uncertainty / unit declaration, then add another sensor family and join ancillary geometry by explicit time keys |
| Antarctic process measurements | P0 | Six USAP records metadata-verified; all six raw payloads remain un-ingested | Obtain raw payloads through the provider's supported access route; verify checksums and process with attribution |
| USGS aeolian reference expansion | P1 | Existing five-release bundle and bounded Grand Canyon datasets reproduced | Process additional 2026 lidar/drift and sediment-flux releases only after file schema, units and spatial scope audits |
| ERA5 climate cross-check | R2 diagnostic complete | 13/13 predeclared centres; all metrics passed 99.5% daily coverage; 8 agreements and 5 disagreements; raw response hash committed | Expand only with a larger predeclared sample or station observations; current sample is stratified and must not be extrapolated to the full population |
| HLS / JEPA temporal evidence | R1–R2 metadata + acquisition-plan stage | NASA HLS v2.0 inventory: 6,646 site-search records / 5,691 unique overall IDs; 16 distinct seasonal candidate granules (4/site, 2026) across four Pakistan windows, three sites with 4/4 under 20% scene cloud | Retrieve authorised reflectance and Fmask/QA assets; validate pixel masks, band availability and co-registration; only then create chips and geographic-temporal holdouts before JEPA/Prithvi inference |
| Alternate DEM source robustness | P1 | A separate NASADEM check and Copernicus data are present | Test a genuinely independent DEM source such as AW3D30 with matched CRS, support, void and vertical-datum checks |
| Mars / lunar mineralogy | P2 | Product registries and reference research exist | Integrate selected CRISM/M3 products only with spectral calibration, footprint, geometry and mineral-library provenance |
| Pakistan field campaign | P0 for validation | Paired Hamun protocol and schemas drafted; field ledger empty | Permission, local safety/security review, named field team, calibrated instruments and independent site comparator |
| Expert review | P0 for R3 | 96 terrain and 41 ATFA packets prepared | Complete the owner notice before any identifiable reviewer invitation; then obtain qualified, evidence-backed decisions |
| Global adoption | P1 after R3 | Open repository and onboarding pathway being established | Independent reproductions, citations, data reuse, co-authored methods and documented decision outcomes |

### Implementation order

1. The MEDA catalogue audit and first derived-pressure pilot are complete. Resolve the two unexplained SOL 1322 pressure values and the empty uncertainty field / kelvin label declaration with PDS specialist guidance. Then add one calibrated sensor family at a time, apply humidity-before-SOL-63 and wind-before-SOL-36 exclusions, preserve flags/units/missing sentinels, and join ancillary geometry using exact time keys. Do not download the full 10 GB collection indiscriminately or mix raw/calibrated/derived levels.
2. ERA5 sensitivity result is published (13/13, 8 agreements / 5 disagreements). Retain its stratified-sample limitation; do not rerank candidates without a predeclared validation design.
3. Retrieve USAP data only through the provider's authorised download mechanism. Do not bypass CAPTCHA or access controls. Start with the small field-capacity and water-chemistry tables, then the larger drone-spectra archive.
4. Convert the completed HLS metadata inventory into a seasonally balanced, QA-masked 30 m reflectance stack using authorised access, then freeze a geographic-temporal holdout before any JEPA/Prithvi model run.
5. Run one permitted paired field experiment and independent review before making analogue accuracy or rover-operational claims.
6. Release a citable methods/data package (with correct per-source licences and DOI where an appropriate repository is available), then invite external researchers to reproduce a bounded result.

## Worldwide impact measurement

Use the following auditable metrics. Every positive metric needs a link, date, scope and verification method. New records must follow [impact_event_schema.json](../data/impact/impact_event_schema.json); the current event ledger is empty. Keep reported-but-unverified contributions distinct from independently confirmed events, and do not put private reviewer identities or confidential material in the public ledger.

| Impact indicator | What counts | Evidence required |
|---|---|---|
| Independent research users | Distinct external researchers who report a substantive use | Public case study, institutional confirmation or attributable contribution |
| External reproductions | A third party reproduces a named result from a pinned release | Independent script/output, version, source hashes and comparison report |
| Citations | Scholarly or formal reports cite a release or method | DOI/paper/report citation; track separately from website traffic |
| Dataset reuse | A third party reuses project-produced derived data | Attribution, purpose, output and licence compatibility |
| Independent reviews | Qualified external decisions with disclosed scope | Signed/attributable review record under the approved notice |
| Field outcomes | Completed independent or partnered field campaigns | Registered protocol, raw files, calibration, uncertainty, review and outcome |
| Operational utility | The system changes or improves a real decision | Predeclared comparison, baseline method, blind outcome and measured benefit |

Do not collapse these into one vanity score. Report numerator, denominator, date and scope. Publish negative and null outcomes as well as positive reuse.

## Release language

Use “global research footprint” for international data sources and global discovery scope. Use “worldwide impact” only when downstream use is verified. Use “validated” only for the exact target, task, data split, reviewer scope and acceptance criterion that passed. Keep external source measurements separate from ANALOG-X-owned Pakistan field observations.

## Public links

- [Live platform](https://usmanmughal96.github.io/analog-x/)
- [Research Impact and Maturity dashboard](https://usmanmughal96.github.io/analog-x/research-impact.html)
- [NASA MEDA evidence pipeline](MARS_MEDA_EVIDENCE_PIPELINE.md)
- [Scientific Validation Gap Register](SCIENTIFIC_VALIDATION_GAP_REGISTER.md)
- [Independent Reviewer Guide](INDEPENDENT_REVIEWER_GUIDE.md)
- [External researcher onboarding](EXTERNAL_RESEARCHER_ONBOARDING.md)
