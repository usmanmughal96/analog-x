# NASA OSDR biological analogs: mission-sustainability evidence layer

**Status (16 December 2026):** official NASA OSDR catalogue records curated; API metadata/file inventory retrieval and scientific reanalysis remain pending. This page is an evidence map and research integration design, not a completed meta-analysis.

## Why this belongs in ANALOG-X

ANALOG-X asks which Earth environments can rehearse specific lunar and Martian mission tasks, what evidence supports the transfer, where the analogy breaks, and what should be measured next. Biological experiments add a complementary mission-sustainability dimension: crop growth in lunar-material treatments, controlled-environment crop production in spaceflight, plant-associated microbiomes, and isolated-habitat food production.

This evidence must remain separate from the existing terrain and environmental ranking. It is relevant to **mission experiment planning**, not to geomorphic similarity.

## Highest-priority studies

| Study | Relevance | What it can support | What it cannot establish |
|---|---|---|---|
| [OSD-883 — Apollo 14 lunar surface fines](https://osdr.nasa.gov/bio/repo/search?data_source=alsda&data_type=study&q=) | Direct returned lunar-material contact | Plant response and germination evidence with lunar material | Crop viability in unmodified lunar soil or at a lunar base |
| [OSD-750 — potato in lunar regolith simulants](https://osdr.nasa.gov/bio/repo/data/studies/OSD-750) | Strongest modern lunar simulant dataset | Growth, imaging, photosynthesis, metabolites and transcriptomics across substrate treatments | Lunar environment reproduction or a universal regolith recipe |
| [OSD-772 — PH-04 chile peppers](https://osdr.nasa.gov/bio/repo/data/studies/OSD-772) | ISS crop/habitat evidence | Plant-associated microbiota in an Advanced Plant Habitat crop experiment | Lunar/Mars gravity, regolith, radiation or crop yield generalization |
| [OSD-856 — simulated lunar soil and lettuce](https://osdr.nasa.gov/bio/repo/data/experiments/OS-944) | Earlier lunar simulant study | Complementary lettuce growth response | Direct comparability without protocol harmonization |
| [OSD-855 — Apollo 17 challenge system](https://osdr.nasa.gov/bio/repo/search?data_source=alsda&data_type=study&q=) | Returned lunar-material germination evidence | Historical cross-study protocol comparison | General lunar agricultural feasibility |

Supporting studies in the machine-readable registry include OSD-766/767 (ISS tomato microbiome and transcriptome), OSD-948 (suborbital Arabidopsis transition response), and OSD-895 (EDEN ISS Antarctic greenhouse operations).

## Evidence classes and transfer boundaries

1. **Returned lunar material:** OSD-883 and OSD-855. These are rare, sample-specific returned-material experiments. Preserve sample provenance and historical protocol differences.
2. **Lunar regolith simulants:** OSD-750 and OSD-856. Simulant composition, batch, amendment, pH, conductivity, nutrient content and control soil matter. Never collapse different simulants into one “lunar soil” treatment.
3. **Spaceflight crop systems:** OSD-772, OSD-766, OSD-767, OSD-971 and OSD-773. These inform habitat hardware, lighting, plant stress and microbiome monitoring. ISS microgravity is not lunar or Martian partial gravity.
4. **Environmental transition / isolated habitat:** OSD-948 (suborbital plant transition), OSD-971 (spaceflight plant stress), and OSD-895 (Antarctic greenhouse). These are supporting context only; none is a lunar/Mars surface analogue.

## Reproducible OSDR acquisition plan

NASA documents a public REST API:
- Study metadata: `https://osdr.nasa.gov/osdr/data/osd/meta/{accession}`
- Study files: `https://osdr.nasa.gov/osdr/data/osd/files/{accession}/?page=0&size=25`
- File API pagination has a documented maximum page size of 25.
- NASA FAQ states most OSDR data are publicly accessible; some astronaut-derived sequence data are controlled access.

For every future retrieval, retain:
- accession and version;
- UTC retrieval timestamp and endpoint;
- HTTP status and raw response checksum;
- pagination state and file identifiers;
- source-provided file checksums, byte counts and licenses;
- exact processed-file URL, downloaded byte count and local SHA-256;
- sample/assay/treatment mapping and unit dictionary;
- exclusions, missingness and analysis code version.

Do not download large raw FASTQ files by default. Begin with metadata, sample/assay tables and openly accessible processed matrices; only fetch raw sequencing data when a defined analysis requires it and storage/runtime permits.

## Planned analyses

### A. Lunar-material crop-response evidence matrix
Compare OSD-750, OSD-856, OSD-883 and OSD-855 side by side. Extract crop species, material provenance, simulant batch, treatment fractions, amendment, control, growth duration, germination, biomass/yield, photosynthetic measures, nutrient/element outcomes and assay metadata. Do not pool across studies until outcome definitions and controls are harmonized.

### B. Spaceflight crop-system evidence
Use OSD-772, OSD-766, OSD-767 and OSD-971 to map crop/hardware, lighting, environmental telemetry, plant-associated microbiome and transcriptomic evidence. Treat each study as a distinct experiment. Avoid claims that microbiome sequencing alone measures crop yield, food safety or nutritional value.

#### C. Controlled root-zone systems
Use OSD-773 as a technology demonstrator for aeroponic/hydroponic root-zone design. Separate microbiome assays from quantitative crop yield and nutrient-use outcomes. Treat microgravity as a unique operating environment, not a lunar or Mars gravity surrogate.

## D. Terrestrial isolated-habitat transfer
Use OSD-895 as a controlled-environment operations reference for greenhouse crop production in Antarctica. It can inform logistics and habitat design, not planetary surface geology.

## Integration into ANALOG-X

- Add an OSDR Biological Analogs page and a versioned registry.
- Link it from the main console and include it in the offline cache.
- Expose study metadata and file API links for reproducible inspection.
- Keep the biological evidence layer separate from terrain rankings, candidate labels and ATFA scores.
- Later connect selected, checksum-verified processed results to the Mission Rehearsal Lab as crop/habitat experiment evidence with explicit study provenance.

## Current gap register

| Gap | State |
|---|---|
| Official OSDR studies identified | Catalogue-level discovery completed for 11 studies |
| Raw API metadata captured in repository | Pending |
| Paginated file inventories captured | Pending |
| Files downloaded and SHA-256 verified | Pending |
| Study-specific outcome tables harmonized | Pending |
| Cross-study quantitative analysis | Pending |
| Expert biological review | Pending |
| Mission-planner display of derived biological findings | Not yet implemented |

**Interpretation boundary:** this integration does not close the project's physical field-validation or independent planetary analogue-label gaps. It adds a traceable biological mission-sustainability evidence stream. No NASA endorsement, new experimental result, or completed OSDR meta-analysis is claimed.

## Sources

- [NASA OSDR](https://osdr.nasa.gov/bio/repo/)
- [NASA OSDR FAQ](https://science.nasa.gov/reference/osdr-faq/)
- [NASA OSDR API overview](https://www.nasa.gov/osdr-api/)
- [OSD-750 study](https://osdr.nasa.gov/bio/repo/data/studies/OSD-750)
- [PH-04 payload / OSD-772](https://osdr.nasa.gov/bio/repo/data/payloads/PH-04)
- [VEG-05 / OSD-766 and OSD-767](https://osdr.nasa.gov/bio/repo/data/payloads/VEG-05)
- [Apollo lunar-material study listings OSD-883 and OSD-855](https://osdr.nasa.gov/bio/repo/search?data_source=alsda&data_type=study&q=)
- [NASA OSDR study listing including OSD-948 and OSD-895](https://osdr.nasa.gov/bio/repo/)
