# ANALOG-X — Judge Quick Start

**Evidence snapshot:** terrain/data release 16 December 2026; OSD-772 published-paper synthesis 17 December 2026 · **NASA Space Apps status:** Global Nominee  
**Challenge:** [Identify Earth Locations that Analog the Permanent Moon Base Locations and Mars](https://www.spaceappschallenge.org/2026/challenges/permanent-moon-base-locations-and-mars/)

## The project in one sentence

ANALOG-X turns open Earth, Moon and Mars data into task-specific research rehearsals: it searches and screens candidate Earth environments, links them to named experiments, and shows what can transfer, what cannot, and what must be measured next.

## The 90-second review route

1. **[Seven-slide demo](https://usmanmughal96.github.io/analog-x/demo.html)** — one concise journey from global discovery to candidate sites, science method, data traceability and validation status.
2. **[Live platform](https://usmanmughal96.github.io/analog-x/)** — inspect the discovery, field-planning, ATFA and review workspaces.
3. **[Primary awards closeout audit](PRIMARY_AWARDS_CLOSEOUT_AUDIT_2026-12-16.md)** — complete closed / partial / open evidence ledger for Best Use of Science and Best Use of Data.
4. **[Methodology](METHODOLOGY.md)** and [source registry](../data/source_registry.json) — how Earth and planetary evidence is handled and where source data remain metadata-only or browse-only.

## What is delivered

| Evidence stage | Current result |
|---|---:|
| Copernicus GLO-90 land inventory | **26,475 / 26,475 tiles**, 24 / 24 shards |
| Global terrain search | **5,852,396 windows** evaluated |
| Target shortlists | **1,200 Moon + 1,200 Mars** |
| Land-cover context | **2,391 / 2,400** retained windows (99.625%) |
| Staged environmental screen | **62** surface leads → **57** coarse NASA POWER proxy passes |
| USGS Earth-process references | **18 CSVs** from five CC0 releases; **45 PAAD centres** across 12 countries |
| Source provenance | **53 source records → 109 / 109 present artifact paths → 145 declared links** |
| Mission-planning pathways | **10 Earth environments · 41 experiments · 9 tracks** |
| NASA OSDR mission sustainability | **15 studies / 2,394 verified file references**; 20 processed files plus OSD-772 published-paper synthesis |

The 57 climate-proxy passes are research leads for further study, not 57 independently validated analogues. The land-cover exclusions are heuristic screening outcomes, not false labels or model error. The 65 unresolved rows remain visible. The full environmental-screen artifact is dated 2 December 2026; the 16 December repository updates did not create a new land-cover rescreen. A separate 13-centre ERA5 sensitivity workflow is implemented for all five POWER exclusions plus eight passing controls. Its output remains pending until 13/13 daily series pass 99.5% coverage; ERA5 is ~25 km reanalysis, not local ground truth or analogue validation. See [ERA5 cross-check method](ERA5_CLIMATE_CROSSCHECK.md).

## Four Pakistan research leads

| Site | What can be rehearsed | Next measurement |
|---|---|---|
| **Chagai small salt playas** | Evaporite / playa facies mapping and satellite-to-ground spectral sampling | GNSS-linked facies, VNIR/SWIR spectra, grain size, XRD/XRF and wet/dry repeat observations |
| **Hamun-i-Mashkel** | Closed-basin, ephemeral-water and wet/dry sediment processes | GNSS elevation transects, sediment facies, field moisture and repeat observations |
| **Koh-i-Sultan** | Volcanic landform and alteration mapping | Authorised outcrop records, rock spectra, petrography and lab chemistry |
| **Hispar Glacier** | Cryosphere and ice/debris remote-sensing methods | GNSS-controlled terminus/debris observations, debris-thickness transects and repeat imagery |

These are candidate research environments with desk-based satellite and terrain context. They are not physically validated planetary analogues, surveyed field boundaries or authorised field campaigns. No external organisation's field activity is counted as an ANALOG-X observation.

## Best Use of Science

The project has a multi-stage method rather than one global similarity score:

- global terrain discovery and separate Moon / Mars shortlists;
- land-cover and coarse climate screening with unresolved data retained;
- planetary terrain / thermal-product QA with coverage, resolution and observation/model distinctions;
- reproducible USGS Lees Ferry and Grand Canyon process checks within their original Earth-study scope;
- 41 experiment pathways with explicit transfer conditions, failure boundaries and next measurements.

The two terrain metric families disagree and top-25 membership is weight-sensitive. NASA POWER uses a 0.5° × 0.625° grid, much coarser than the 5.55 km candidate windows. The cross-body terrain comparison is approximately 925 m support and does not assess rover-scale hazards or safety.

## Best Use of Data

The evidence trail brings together Copernicus, Sentinel-2, NASA POWER, LOLA, MOLA, Diviner, NASA Earthdata CMR and USGS reference datasets. The repository evidence graph contains 53 source records, 109 present artifact paths and 145 declared source-to-artifact links. Those links express repository provenance, not inferred proof of scientific claims.

The current Science Library contains **20 documents / 388 passages**. Its 15-case retrieval diagnostic has raw BM25 source recall of 7/17 at rank 1, 12/17 at rank 3, 16/17 at rank 5 and 17/17 at rank 10. An experimental source-diversity selector reached 17/17 at top five on the same set, but it is not deployed or held-out validated. Retrieval recall is not answer accuracy.

### NASA OSDR extension

The separate [Biological Mission Analogs module](https://usmanmughal96.github.io/analog-x/biological-analogs.html) curates 15 selected NASA OSDR studies; 2,394/2,394 API file references verified; 1,012 study-sample records and 23 assay records: Apollo returned lunar fines, lunar-regolith simulants, ISS crop / microbiome / root-zone systems, the EDEN ISS Antarctic greenhouse, plant-stress experiments, and precision-health studies including a human-derived gut-on-chip radiation model.

This is a mission-sustainability and biological experiment layer, not geomorphic analogue evidence. It is excluded from terrain ranking, candidate labels and ATFA scores. The selected 20-file subset (11,888,783 bytes) is SHA-256 verified and descriptively profiled: OSD-750 has a 27-row potato harvest reaggregation; OSD-767 has a 36-record flight/ground × light × tissue design crosswalk; OSD-1018 has an 80-row rat behaviour-table profile. Separately, the OSD-772 PH-04 paper reports 26 edible ISS peppers after 137 days, fruit microbial counts below detection to 111 CFU/g on one pepper, and a 14-member possible core microbiome representing 4.5% of the community. Its paper reports higher alpha diversity in root-associated/rhizosphere and substrate compartments than in above-ground tissues, while Bray–Curtis PCoA groupings explain less than half of observed similarity. ANALOG-X summarizes this article only; it does not process the 218 raw FASTQ files (8,109,574,514 bytes) were not reprocessed. No simultaneous ground control was run, and the substrate was arcillite rather than regolith. See [OSDR methods and limitations](OSDR_BIOLOGICAL_ANALOGS.md), the [machine-readable registry](../data/biology/osdr_study_registry.json), and the [reproducible analysis and published-paper summary](../data/biology/osdr_lunar_potato_analysis.json).

NASA's separate [Data to Discovery challenge](https://osdr.datatodiscoverychallenge.com/) lists Space Crops and Precision Health tracks and a 23 February 2027 proposal deadline. This is a future research pathway, not a claim that ANALOG-X has applied or been selected; check current eligibility rules before participating.

## Validation gaps — explicit, not hidden

- **Independent terrain review:** 96 blind cases prepared (48 Moon, 48 Mars); **0 returned external decisions**.
- **Independent ATFA review:** 41 site-track cases prepared; **0 returned reviews**.
- **Physical field evidence:** **0 project-specific observations**, 0 registered field instruments and 0 raw field-file records in the ANALOG-X field ledger.
- **Release gate:** reviewer invitations are blocked because the owner-controlled data-handling notice is incomplete. The notice requires actual values for custodian, private contact, retention, authorised access and compensation.
- **Accuracy claims:** no AUC, precision/recall or independent analogue-accuracy claim is allowed without qualified returned labels and the spatial-holdout gate.

A CI pass verifies software and data contracts, not field validity. External reviewer judgements, owner governance details, site permissions, calibrated instruments and measured observations cannot be fabricated or completed by repository code.

## AI, quantum and mission boundaries

JEPA is a research design only; no ANALOG-X JEPA model has been trained or inferred. QAOA uses local synthetic instances; no QPU execution, speedup or quantum advantage is claimed. Hosted LLM / GeoAI inference is not enabled. CrewOps is a tabletop rehearsal, not astronaut certification. Analog Scouts produces provisional annotations, not consensus labels. No NASA, ESA or SUPARCO endorsement is implied.

## Official judging lens

The 2026 NASA Space Apps rubric evaluates **Impact, Creativity, Validity, Relevance and Presentation**. The primary category case is the traceable global search and staged science method (Best Use of Science), plus multi-source integration and source-to-artifact traceability (Best Use of Data). The evidence boundaries above explain exactly what has and has not been validated.

Official references: [Challenge brief](https://www.spaceappschallenge.org/2026/challenges/permanent-moon-base-locations-and-mars/) · [Project Submission Guide](https://www.spaceappschallenge.org/resources/project-submission-guide/) · [Judging & Awards Guide](https://www.spaceappschallenge.org/resources/judging-awards-guide/).

---

This is a reviewer navigation aid. It does not alter the official NASA Space Apps submission or represent a post-deadline resubmission.
