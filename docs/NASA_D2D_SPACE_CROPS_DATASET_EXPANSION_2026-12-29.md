# NASA Data to Discovery — Space Crops dataset expansion
**Evidence snapshot:** 29 December 2026  
**Purpose:** public data-source register for future analysis planning. No unpublished proposal hypothesis or new biological result is disclosed here.

## Existing core project data

The project already tracks OSD-655, OSD-780, OSD-412 and OSD-745, with four study inventories captured and checksum-verified (171 file references total). A bounded processed-table subset from OSD-655, OSD-745 and OSD-780 has 25 file references, 16 unique content hashes and 9 duplicate aliases. These are descriptive profiles, not inferential sample sizes. OSD-766 and OSD-767 are already tracked as related VEG-05 tomato studies.

OSD-750 is the strongest modern lunar-regolith anchor already in the wider ANALOG-X library. The open-access paper (19 November 2026) describes potato grown in five lunar regolith simulants plus an Earth control, with growth, nutrient, transcriptomic and metabolomic measurements. The results are already published; a D2D submission must go beyond reproducing the paper.

## Additional NASA OSDR datasets surfaced

| Accession | What it contributes | Priority | Availability and limitations |
|---|---|---|---|
| **OSD-883** | Plant seedlings contacted with actual Apollo 14 lunar surface fines; four crop species; germination/growth and elemental uptake. | High for lunar-material contrast | Historical 1971 study, short 14–21 day seedling phase. Public record points to an ISA archive and historical report PDF; do not assume a machine-readable sample table exists. |
| **OSD-856** | Lettuce explant response to simulated lunar soil batch #005. | Medium / method-only | Tissue culture, not whole-plant edible production. The catalogue explicitly warns about the agar mineral background and small tissue mass. |
| **OSD-895** | EDEN ISS Antarctic greenhouse productivity: 26 crops, approximately 268 kg edible biomass over the 2018 season on a 12.5 m² cultivation area. | High as operational comparator | Terrestrial controlled-environment analogue, not an ISS or lunar experiment. New 2026 OSDR release exposes metadata and a paper PDF; structured-table extraction must be checked against the 2020 publication. |
| **OSD-772** | ISS PH-04 chile-pepper plant/compartment microbiome via 16S sequencing. | Medium / future microbial extension | Raw sequence and metadata need local ingestion and pipeline reproduction. Microbiome composition is not a pathogen test or food-safety certification. |
| **OSD-773** | ISS XROOTS aeroponic/hydroponic system; 16S/ITS microbiome across root, water, wick and system components. | High / future microbial extension | NASA catalogue lists five resources. Need metadata harmonisation and raw-file processing; no yield or nutrient-delivery conclusion follows from amplicon data alone. |

Official records and publication references:
- OSD-750: https://osdr.nasa.gov/bio/repo/data/studies/OSD-750 · dataset DOI https://doi.org/10.26030/w56j-2d69 · paper DOI https://doi.org/10.1038/s41526-026-00668-z
- OSD-883: https://osdr.nasa.gov/bio/repo/data/studies/OSD-883 · NASA data catalogue https://data.nasa.gov/dataset/analysis-of-vegetable-seedlings-grown-in-contact-with-apollo-14-lunar-surface-fines · DOI https://doi.org/10.26030/92bg-5451
- OSD-856: https://osdr.nasa.gov/bio/repo/data/studies/OSD-856 · Data.gov record https://catalog.data.gov/dataset/effect-of-varying-amounts-of-simulated-lunar-soil-batch-005-upon-growth-of-lettuce-explant · DOI https://doi.org/10.26030/mzxb-gk82
- OSD-895: https://osdr.nasa.gov/bio/repo/data/studies/OSD-895 · DOI https://doi.org/10.26030/8556-mr78 · paper https://doi.org/10.3389/fpls.2020.00656
- OSD-772: https://osdr.nasa.gov/bio/repo/data/studies/OSD-772 · DOI https://doi.org/10.26030/mjvk-v435 · paper https://doi.org/10.1038/s41598-025-20440-9
- OSD-773: https://osdr.nasa.gov/bio/repo/data/studies/OSD-773 · DOI https://doi.org/10.26030/y0ng-8r17 · NASA investigation https://science.nasa.gov/biological-physical/investigations/xroots/

## Recommended analysis sequence

1. **Start with OSD-750** as the primary modern lunar-regolith experiment. Reproduce the published result only as a QA baseline; then preregister a new analysis focused on within-simulant variation, measured nutrient availability, plant-tissue elemental uptake and edible yield. The published paper's own experimental units and missing downstream assays must be preserved.
2. **Use OSD-883 as a historical real-lunar-material contrast**, not as a direct replicate of modern simulant experiments. Extract only variables available in the historical report, use two independent extractors, resolve disagreements to the source page, and report missingness/uncertainty.
3. **Keep OSD-856 as a method-specific sensitivity check**; never pool explant outcomes with mature plant yields.
4. **Use OSD-895 only as an operational productivity benchmark** after manually validating crop-level biomass, cycle duration, cultivated area and harvest accounting against the publication.
5. **Treat OSD-772 and OSD-773 as a later microbial-reliability extension**. Process raw reads with version-locked open tools; preserve sample compartment, crop species, payload, harvest, sequencing run and controls. Avoid a single composite food-safety score.

## Analysis guardrails

- No pooling of raw assay values across species, payloads, tissues, harvests or assay platforms.
- Estimate study-specific contrasts first; consider hierarchical meta-analysis only where a comparable outcome and control are genuinely shared.
- Treat the experimental pot/plant or independently sampled biological unit as the unit of replication, not rows, file references, reads or duplicate hashes.
- Track missing downstream assays as structural missingness. In OSD-750, the most severely stunted NUW-LHT-5M treatment did not produce harvestable leaf tissue for some assays; do not impute this as random missingness.
- Use a two-axis or multi-objective output (edible biomass, nutritional composition, microbial indicators, resource demand) rather than hiding trade-offs in one weighted “food readiness” score.
- Preserve raw source, DOI, license, checksum, protocol, transformation script, environment lockfile and output hash for every ingested file.
