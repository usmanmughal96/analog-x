# NASA OSDR biological evidence: lunar materials, space crops and precision health

**Repository snapshot: 16 December 2026.** ANALOG-X curates **14 directly relevant NASA OSDR study records** across two complementary research tracks: space crops / habitat systems and precision health. This module broadens the mission-sustainability layer; it does not alter the project's Earth–Moon–Mars terrain ranking.

## Executive interpretation

The strongest connection to the permanent Moon-base / Mars theme is three-part:

1. **Lunar-material crop research:** experiments involving Apollo lunar fines or lunar-regolith simulants directly study plant response to lunar material. These are the closest biological bridge to lunar surface resource and food-system questions.
2. **Spaceflight food systems:** ISS crop studies examine plant growth environments, lighting, root-zone systems and plant-associated microbiomes. They inform controlled-environment design, but ISS microgravity is not lunar or Martian partial gravity.
3. **Precision health:** rodent studies of altered gravity, radiation and isolation support mechanistic risk research. They are not human astronaut clinical outcomes or proof of a countermeasure.

The 15 records are curated study-level leads, not 14 newly analysed datasets. ANALOG-X has created an evidence registry, browser module, source entry and API inventory workflow. Until the acquisition workflow records successful per-study responses, the status remains **catalogue curated / API snapshot pending**; until science files are retrieved and harmonized, no new biological finding or meta-analysis is claimed.

## Priority evidence map

| Accession | Study | Track / mission use | Evidence boundary |
|---|---|---|---|
| [OSD-883](https://osdr.nasa.gov/bio/repo/data/studies/OSD-883) | Apollo 14 lunar surface fines and vegetable seedlings | Returned lunar material / plant response | Sample-specific Apollo fines; not global lunar soil or base-ready farming |
| [OSD-750](https://osdr.nasa.gov/bio/repo/data/studies/OSD-750) | Lunar regolith simulant and potato growth, nutrition, gene expression | Lunar simulant / crop response | Ground study; simulant batch and amendments are decisive |
| [OSD-856](https://osdr.nasa.gov/bio/repo/data/studies/OSD-856) | Simulated lunar soil batch #005 and lettuce explants | Lunar simulant / crop response | Tissue-culture assay; not a full crop-production environment |
| [OSD-855](https://osdr.nasa.gov/bio/repo/data/studies/OSD-855) | Apollo 17 challenge-system seed germination | Returned lunar-material pathway | Study protocol and exact material provenance must be checked |
| [OSD-772](https://osdr.nasa.gov/bio/repo/data/studies/OSD-772) | PH-04 chile peppers in space | ISS food system / microbiome | Microbiome sequencing is not a direct yield or nutrition measurement |
| [OSD-766](https://osdr.nasa.gov/bio/repo/data/studies/OSD-766) | VEG-05 tomato crop microbiome on ISS | ISS food system / microbiome | Preserve lighting, sample, and ground-control structure |
| [OSD-767](https://osdr.nasa.gov/bio/repo/data/studies/OSD-767) | Tomato transcriptome under spaceflight and light treatments | ISS crop stress / transcriptomics | Transcriptomic response is not yield or food-safety evidence |
| [OSD-773](https://osdr.nasa.gov/bio/repo/data/studies/OSD-773) | XROOTS aeroponic and hydroponic root-zone demonstration | ISS crop-system technology | Technical demonstration; microbiome assays do not establish system-wide yield |
| [OSD-895](https://osdr.nasa.gov/bio/repo/data/studies/OSD-895) | EDEN ISS Antarctic greenhouse biomass production | Isolated-habitat operations | Antarctic controlled greenhouse is an operations analogue, not planetary terrain |
| [OSD-948](https://osdr.nasa.gov/bio/repo/data/studies/OSD-948) | Suborbital Arabidopsis gene-expression transitions | Plant stress / transitions | Suborbital exposure is not a lunar/Mars surface environment |
| [OSD-971](https://osdr.nasa.gov/bio/repo/data/studies/OSD-971) | Putrescine-pathway alterations and plant spaceflight response | Plant stress / genotype | Model plant and flight experiment; not direct food-crop yield evidence |
| [OSD-1003](https://osdr.nasa.gov/bio/repo/data/studies/OSD-1003) | Artificial gravity and spaceflight-induced skeletal deterioration in male mice | Precision health / altered gravity | Mouse transcriptomics are not human clinical outcomes |
| [OSD-984](https://osdr.nasa.gov/bio/repo/data/studies/OSD-984) | Simulated GCR after hindlimb unloading and muscle metabolic proteins | Precision health / radiation + unloading | Rodent ground model; not a full deep-space radiation environment |
| [OSD-1018](https://osdr.nasa.gov/bio/repo/data/studies/OSD-1018) | Social isolation, space radiation, behaviour and motor learning in rats | Precision health / isolation + radiation | Rat behaviour is not an astronaut crew-performance result |

**Registry scope:** 14 selected studies from a much larger OSDR repository. This is a relevance-filtered subset, not a census of NASA's space-biology holdings. NASA's live OSDR catalogue can change as new studies are released.

## Why this can strengthen ANALOG-X

The original ANALOG-X science workflow asks which Earth environment can rehearse a named lunar or Martian task, what evidence supports transfer, and where the analogy fails. OSDR adds a complementary mission-sustainability workflow:

- connect surface and resource research to crop-substrate experiments;
- connect habitat operations to lighting, root-zone, plant-health and microbiome studies;
- connect long-duration mission constraints to altered-gravity, radiation and isolation models;
- preserve the distinction between terrain, biological response and human-health evidence.

This is useful to the Moon Base crosswalk's sustained operations, resources, crew factors and life-support context. It is not evidence that any Pakistan candidate is a biological analogue, and none of these studies should be blended into the terrain candidate score.

## NASA APIs and reproducible acquisition

NASA documents two relevant API paths:

**Legacy OSDR REST API**
- Study metadata: `https://osdr.nasa.gov/osdr/data/osd/meta/{OSD_STUDY_ID}`
- Study file inventory: `https://osdr.nasa.gov/osdr/data/osd/files/{OSD_STUDY_ID}/?page={PAGE}&size=25`
- Page numbering begins at zero; the documented maximum is 25 results per page.

**Newer OSDR BIOdata-API**
- [NASA API overview](https://www.nasa.gov/osdr-api/)
- [BIOdata-API documentation and examples](https://visualization.osdr.nasa.gov/biodata/api/)
- Supports structured metadata/data queries across OSDR datasets; useful for later multi-study harmonization after study-level mappings are verified.

ANALOG-X adds:
- `scripts/fetch_osdr_metadata.py` — retrieves study metadata and paginated file inventories;
- `.github/workflows/fetch-osdr-metadata.yml` — scheduled / manual acquisition workflow;
- `data/biology/osdr_api_snapshots/{accession}.json` — intended immutable response snapshots;
- `data/biology/osdr_acquisition_report.json` — per-study status, page counts, file-record totals and failures.

Each saved API response receives a SHA-256. **That checksum identifies the response bytes, not the listed data files.** This workflow intentionally does not download raw sequencing data or assert that the study files have been analysed.

NASA states that most OSDR data are publicly accessible, but astronaut-derived sequence data can be controlled access. Check access flags for every study and file. Study-specific access flags and file terms must be checked before download. See the [NASA OSDR FAQ](https://science.nasa.gov/reference/osdr-faq/) and [controlled-access guidance](https://www.nasa.gov/reference/osdr-tutorials-requesting-controlled-access-datasets/).

## Planned reproducible analysis sequence

1. Capture study metadata and exhaust the paginated file listing; retain version, retrieval time, API URL, status, response SHA-256, file IDs, sizes, access flags and source checksums where supplied.
2. Select open processed tables before large raw sequencing files. Verify licence / access, file integrity and study version.
3. Build separate harmonization tables for organisms, tissues, assays, sample groups, treatments, controls, units, growth periods, hardware and environmental telemetry.
4. Compare only compatible outcomes. Keep study as an experimental block; do not treat shared ontology terms as proof that different studies are statistically poolable.
5. Publish analysis code, exclusion ledger, per-study summaries and sensitivity checks.
6. Display derived biology results under Mission Sustainability / Biological Analogs, never as terrain features or planetary analogue truth labels.

| [OSD-1010](https://osdr.nasa.gov/bio/repo/data/studies/OSD-1010) | Human gut-on-chip epithelial / microbiome model under space-relevant heavy-ion exposure | Precision health / radiation response | In-vitro human-derived model; not an astronaut clinical outcome |

### Candidate analyses

**A. Lunar material and crop response:** compare OSD-750, OSD-856, OSD-883 and OSD-855 on crop species, substrate identity/batch, treatment fraction, amendments, controls, growth duration, germination, biomass, photosynthesis and element/nutrient outcomes. A cross-study meta-analysis is conditional on protocol and endpoint harmonization.

**B. ISS crop system design:** compare OSD-772, OSD-766, OSD-767 and OSD-773 on crop/hardware, lighting, root-zone system, sample location and microbiome / transcriptome evidence. Do not treat sequencing alone as crop yield, food quality or food safety.

**C. Isolated habitat operations:** use OSD-895 to understand crop production and operational constraints in an Antarctic greenhouse; keep hardware, power, crew, nutrient and lighting conditions explicit.

**D. Precision health:** treat OSD-1003, OSD-984, OSD-1018 and OSD-1010 as separate mechanistic research studies addressing altered gravity, radiation, muscle/skeletal response and isolation-related behaviour. They can motivate future questions, not diagnose astronaut risk or validate countermeasures.

## NASA Data to Discovery connection

NASA's [Data to Discovery: Advancing Space Crops & Astronaut Health](https://science.nasa.gov/biological-physical/data/osdr/) describes Space Crops and Precision Health tracks, with a proposal deadline of **23 February 2027** in the published challenge material. ANALOG-X's 14-study map spans both themes. This is a roadmap connection only: it does not assert that the project has applied, is selected, or meets every eligibility condition. Confirm the current rules with the organiser before planning an entry.

## Evidence state and gap register

| Item | Current state |
|---|---|
| Curated study catalogue | 15 relevant NASA OSDR accessions |
| Study-specific biological classification | Returned lunar fines, simulant, ISS crops, root-zone technology, Antarctic greenhouse, plant stress, precision health |
| Main portal integration | Biological Mission Analogs page linked from Mission Control |
| README / source registry | OSDR registered as `metadata_only` |
| API acquisition code and CI | Implemented; live snapshot completion must be confirmed by the acquisition workflow |
| API response SHA-256 snapshots | Pending successful acquisition run |
| Science files downloaded and file checksums verified | Not yet done |
| Processed data harmonized | Not yet done |
| Reproducible biological analysis / new findings | Not yet done |
| Independent biological expert review | Not yet done |
| Physical ANALOG-X field validation | Separate gate; not closed by OSDR |

**Closeout boundary:** this integration closes the software architecture / catalogue-integration gap. It does not close biological reanalysis, scientific publication, field validation, human-health validation or independent review. No NASA endorsement, new biological result or completed meta-analysis is claimed.

## Sources
- [NASA Open Science Data Repository](https://osdr.nasa.gov/bio/repo/)
- [NASA OSDR overview](https://science.nasa.gov/biological-physical/data/osdr/)
- [NASA OSDR FAQ](https://science.nasa.gov/reference/osdr-faq/)
- [NASA OSDR API overview](https://www.nasa.gov/osdr-api/)
- [OSD-750 lunar regolith simulant study](https://osdr.nasa.gov/bio/repo/data/studies/OSD-750)
- [OSD-883 Apollo 14 fines study](https://osdr.nasa.gov/bio/repo/data/studies/OSD-883)
- [PH-04 / OSD-772 payload](https://osdr.nasa.gov/bio/repo/data/payloads/PH-04)
- [VEG-05 / OSD-766 and OSD-767 studies](https://osdr.nasa.gov/bio/repo/data/payloads/VEG-05)
- [NASA's OSDR Data to Discovery challenge](https://science.nasa.gov/biological-physical/data/osdr/)


### Additional verified API and challenge references

NASA documents the legacy OSDR study metadata and file APIs, including the file endpoint's zero-based pagination and maximum page size of 25. NASA also documents the newer BIOdata-API, which exposes dataset, assay, sample and file metadata plus query interfaces for tabular outputs. ANALOG-X records both paths; the current acquisition script captures the legacy metadata and file-inventory API only. It does not yet query the BIOdata-API or fetch science files.

The NASA Data to Discovery opportunity was announced 14 December 2026. Phase 1 proposals are due 23 February 2027; the official challenge lists Space Crops and Precision Health tracks and a $380,000 total prize pool. Cash-prize eligibility is restricted to U.S. citizens / permanent residents or qualifying teams led by an eligible U.S. lead; participation and prize eligibility are separate questions and must be checked against the official rules. See [NASA's announcement](https://www.nasa.gov/directorates/stmd/prizes-challenges-crowdsourcing-program/nasa-data-to-discovery-challenge/), [challenge site](https://osdr.datatodiscoverychallenge.com/) and [competition page](https://www.drivendata.org/competitions/314/data-to-discovery-propose/).
