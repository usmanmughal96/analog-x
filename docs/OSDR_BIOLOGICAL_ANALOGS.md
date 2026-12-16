# NASA OSDR biological evidence: lunar materials, space crops and precision health

**Repository snapshot: 17 December 2026.** ANALOG-X curates **15 selected NASA OSDR study records** across space crops / habitat systems and precision health. It has complete API inventories for 15/15 studies and 2,394/2,394 file references, 20 checksummed processed tables, an OSD-750 lunar-potato descriptive reaggregation, OSD-767 / OSD-1018 summaries, and a separate OSD-772 peer-reviewed-paper synthesis. OSD-772 raw sequencing reads are not reprocessed. This broadens mission-sustainability evidence but does not alter the project's Earth–Moon–Mars terrain ranking.

## Executive interpretation

The strongest connection to the permanent Moon-base / Mars theme is three-part:

1. **Lunar-material crop research:** experiments involving Apollo lunar fines or lunar-regolith simulants directly study plant response to lunar material. These are the closest biological bridge to lunar surface resource and food-system questions.
2. **Spaceflight food systems:** ISS crop studies examine plant growth environments, lighting, root-zone systems and plant-associated microbiomes. They inform controlled-environment design, but ISS microgravity is not lunar or Martian partial gravity.
3. **Precision health:** rodent studies of altered gravity, radiation and isolation support mechanistic risk research. They are not human astronaut clinical outcomes or proof of a countermeasure.

The 15 records are curated study-level leads, not 15 newly analysed datasets. The acquisition workflow captured metadata and file inventories for **15/15 studies and 2,394/2,394 file references**, reconciling every accession against NASA's declared file_count. The normalized summary records **1,012 study-sample records and 23 assay records** (study-level metadata counts, not unique organisms or directly comparable experimental units). API responses retain UTC timestamps and response SHA-256 values. A selected 20-file subset is downloaded and descriptively profiled; OSD-772 is summarized from its peer-reviewed paper only. No cross-study inferential meta-analysis is claimed.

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
| [OSD-1010](https://osdr.nasa.gov/bio/repo/data/studies/OSD-1010) | Human gut-on-chip epithelial / microbiome model under space-relevant heavy-ion exposure | Precision health / radiation response | In-vitro human-derived model; not an astronaut clinical outcome |
**Registry scope:** 15 selected studies from a much larger OSDR repository. This is a relevance-filtered subset, not a census of NASA's space-biology holdings. NASA's live OSDR catalogue can change as new studies are released.

### Verified OSDR inventory snapshot — 16 December 2026

| Accession | Assays | Sample records | API file references |
|---|---:|---:|---:|
| OSD-750 | 5 | 173 | 63 |
| OSD-766 | 2 | 142 | 571 |
| OSD-767 | 1 | 36 | 638 |
| OSD-772 | 1 | 109 | 221 |
| OSD-773 | 2 | 156 | 315 |
| OSD-855 | 1 | 16 | 4 |
| OSD-856 | 1 | 12 | 2 |
| OSD-883 | 3 | 24 | 2 |
| OSD-895 | 1 | 19 | 2 |
| OSD-948 | 1 | 95 | 192 |
| OSD-971 | 1 | 72 | 147 |
| OSD-984 | 1 | 28 | 57 |
| OSD-1003 | 1 | 29 | 62 |
| OSD-1010 | 1 | 21 | 114 |
| OSD-1018 | 1 | 80 | 4 |
| **Total** | **23** | **1,012** | **2,394** |

All 15 inventories reconciled exactly to NASA's declared file_count. The captured API records flagged **zero restricted and zero hidden files** in this selected set. These are API file references, not 2,394 downloaded science files or 1,012 unique biological subjects. Separately, the curated subset contains 20 actual downloaded science files across three accessions, with SHA-256 and byte-count verification recorded in the download manifest. The normalized summary is stored at [osdr_study_metadata_summary.json](../data/biology/osdr_study_metadata_summary.json); raw study responses and per-page response hashes are preserved in [osdr_api_snapshots](../data/biology/osdr_api_snapshots/).

The allow-listed download workflow selects a small set of visible, non-restricted tables from OSD-750 (lunar-regolith potato growth, photosynthesis, multispectral and metabolomics data), OSD-767 (ISS tomato RNA-seq run/QC/count tables) and OSD-1018 (published balance-beam behaviour data). It excludes restricted or hidden records and large raw FASTQ/BAM files. Downloaded files are checked against NASA's declared byte size and receive their own file-level SHA-256 hashes.

## Why this can strengthen ANALOG-X

The original ANALOG-X science workflow asks which Earth environment can rehearse a named lunar or Martian task, what evidence supports transfer, and where the analogy fails. OSDR adds a complementary mission-sustainability workflow:

- connect surface and resource research to crop-substrate experiments;
- connect habitat operations to lighting, root-zone, plant-health and microbiome studies;
- connect long-duration mission constraints to altered-gravity, radiation and isolation models;
- preserve the distinction between terrain, biological response and human-health evidence.

This is useful to the Moon Base crosswalk's sustained operations, resources, crew factors and life-support context. It is not evidence that any Pakistan candidate is a biological analogue, and none of these studies should be blended into the terrain candidate score.


### Downloaded files and reproducible study-level summaries

The committed [download manifest](../data/biology/osdr_processed_download_manifest.json) records **20 selected files / 11,888,783 bytes**. Each entry stores its NASA source URL, access/category flags, declared and downloaded byte counts, repository path, and file SHA-256. The [profile report](../data/biology/osdr_processed_data_profile.json) provides per-file row/column counts, types, missingness, and numeric/categorical summaries. Selection is limited to visible, non-restricted processed tables:
- OSD-750: 14 files covering potato growth, photosynthesis, multispectral imaging and metabolite tables.
- OSD-767: four files covering the tomato RNA-seq runsheet, QC metrics and two unnormalized count matrices.
- OSD-1018: two balance-beam behaviour table exports.

Large raw FASTQ/BAM files and controlled-access records were not downloaded. The two OSD-767 count matrices each have 33,562 rows and 37 columns; they are **unnormalized counts**, not expression estimates or differential-expression results.

#### OSD-750: lunar mare simulant potato harvest (Experiment 1)

ANALOG-X adds the reproducible [OSD-750 descriptive analysis](../data/biology/osdr_lunar_potato_analysis.json). Its input is the SHA-256-verified 'LSDS-165_PlantGrowth_Goyer2026_Data2_TRANSFORMED.csv' file. The script parses 27 74-days-after-planting harvest rows into six published treatment groups: Adkins-series Earth control and LMS-1E lunar mare regolith simulant, each with 0%, 15% and 30% (v/v) vermicompost. The unequal sample sizes (3–6) reflect plant emergence, not a balanced experiment.

| Medium | Vermicompost | n | Mean tuber wet mass (g) | Mean total wet mass (g) | Mean harvest index (%) |
|---|---:|---:|---:|---:|---:|
| Adkins-series soil control | 0% | 6 | 6.833 | 26.667 | 31.674 |
| Adkins-series soil control | 15% | 5 | 8.480 | 26.240 | 37.482 |
| Adkins-series soil control | 30% | 4 | 9.000 | 24.925 | 40.324 |
| LMS-1E lunar mare simulant | 0% | 4 | 1.975 | 9.325 | 22.369 |
| LMS-1E lunar mare simulant | 15% | 3 | 6.100 | 17.467 | 37.297 |
| LMS-1E lunar mare simulant | 30% | 5 | 11.560 | 26.560 | 47.303 |

These are **ANALOG-X descriptive sample means**, not new significance tests. At matched compost fractions, the LMS-1E sample mean for tuber wet mass is 28.9%, 71.9% and 128.4% of the Adkins-control mean at 0%, 15% and 30%, respectively. The 30% group has a higher sample mean in the submitted table, but its n=5 versus n=4 and this reaggregation alone cannot establish a statistically significant difference or a general crop response.

The peer-reviewed 2026 paper reports that unamended LMS-1E strongly restricted biomass and root development, while 70% LMS-1E / 30% vermicompost improved biomass and was comparable to Adkins soil on most phenotypes. Experiment 2 found that the response also varied across simulant types, with NUW-LHT-5M showing the strongest growth impairment; transcriptomic and metabolomic stress signatures were simulant-specific. The authors also report elevated Cu, Zn and Al in tubers from some simulant treatments, requiring further food-safety monitoring. These are the **paper's reported inferential results**, not conclusions generated by ANALOG-X. See [Handy et al. (2026), Growth and molecular responses of potato to lunar regolith simulants](https://doi.org/10.1038/s41526-026-00668-z).


#### OSD-772: PH-04 ISS chile peppers — published-paper summary

The OSD-772 inventory contains **109 sample records and 221 file references**. It includes **218 raw FASTQ files** (8,109,574,514 bytes); one 27,904-byte checksum text file, one 2,072,050-byte MultiQC quality-control ZIP and one 217,090-byte study-metadata ZIP (8,111,891,558 bytes across the full inventory). The MultiQC archive is a quality-control report, not a processed taxonomic-abundance table. ANALOG-X does **not** download or reprocess the raw reads in this release; the results below are summarized from the peer-reviewed article.

Khodadad et al. report that the PH-04 Advanced Plant Habitat grew *Capsicum annuum* cv. NuMex Española Improved on the ISS for **137 days**, producing **26 edible peppers** harvested on days 109 and 137. In the tested fruit samples, bacterial/fungal counts ranged from below detection to **111 CFU/g fresh weight** on one pepper, and the foodborne pathogens screened by the study were not detected. The paper identifies **13 named genera plus one unidentified group** as possible core-microbiome members; together they represented **4.5%** of the total community, while more than 95% was unique to a sample type or shared across only some components. It reports higher Shannon alpha diversity in below-surface root-associated/rhizosphere and substrate compartments than in above-surface leaf and fruit tissues (rhizosphere range 1.6–2.1). Bray–Curtis / PCoA comparisons show that quadrant, tissue type or sample location explained less than half of observed similarity; separate Adonis comparisons were statistically significant (p = 0.001). This supports compartment-aware sampling; significance does not imply a large effect or predictive power.

**Transfer to lunar/Mars missions:** this supports compartment-aware sampling and food-safety monitoring design for closed-loop crop habitats. It does not establish crop yield or safety on the Moon/Mars. The study had **no simultaneous ground control**, used sterilized arcillite with controlled-release fertilizer (not regolith), and cannot isolate a causal microgravity effect. The ANALOG-X data file records this as a **published-paper synthesis**, not an independent raw-read analysis.

Primary sources: [NASA OSDR OSD-772](https://osdr.nasa.gov/bio/repo/data/studies/OSD-772) · [PH-04 payload record](https://osdr.nasa.gov/bio/repo/data/payloads/PH-04) · [Khodadad et al. (2026), Scientific Reports](https://pmc.ncbi.nlm.nih.gov/articles/PMC13096386/) · [DOI](https://doi.org/10.1038/s41598-025-20440-9).

#### OSD-767 and OSD-1018: cross-study design accounting

The OSD-767 runsheet contributes **36 sample records** for Solanum lycopersicum, with explicit spaceflight/ground-control, red-rich/blue-rich light-regimen, and plant-leaf/root factors. ANALOG-X publishes a factor crosswalk only; it does not normalize or reanalyse the unnormalized RNA-seq matrices.

The OSD-1018 balance-beam export contains **80 behaviour records**. These are from a rat model and are not astronaut clinical outcomes or human crew-performance validation. No treatment-effect analysis is produced.

**Reproducibility boundary:** the JSON output records the exact input manifest and SHA-256 values, group sizes, per-treatment descriptive summaries, and interpretation limits. The analysis uses each study as its own block; no results are pooled across crops, organisms, assay technologies or mission environments. No biological result is fed into the terrain rankings or ATFA labels.

## NASA APIs and reproducible acquisition

NASA documents two relevant API paths. The acquisition script currently uses the legacy study metadata and file-list endpoints; the BIOdata-API is documented as a future, separate adapter so that its dataset/assay/sample semantics can be handled explicitly:

**Legacy OSDR REST API**
- Study metadata: `https://osdr.nasa.gov/osdr/data/osd/meta/{OSD_STUDY_ID}`
- Study file inventory: `https://osdr.nasa.gov/osdr/data/osd/files/{OSD_STUDY_ID}/?page={PAGE}&size=25`
- The documented page size is capped at 25. The live API returned an empty inventory for page=0; successful responses reported page_number=1, so ANALOG-X uses observed 1-based page requests and follows page_total. The discrepancy with older zero-based wording is retained as an integration caveat.
- Each study's studies[OSD-ID].study_files array is reconciled with its declared file_count. An inventory is verified only when the counts match exactly.

**Newer OSDR BIOdata-API**
- [NASA API overview](https://www.nasa.gov/osdr-api/)
- [BIOdata-API documentation and examples](https://visualization.osdr.nasa.gov/biodata/api/)
- Supports structured metadata/data queries across OSDR datasets; useful for later multi-study harmonization after study-level mappings are verified.

ANALOG-X adds:
- `scripts/fetch_osdr_metadata.py` — retrieves study metadata and paginated file inventories;
- `.github/workflows/fetch-osdr-metadata.yml` — scheduled / manual acquisition workflow;
- `data/biology/osdr_api_snapshots/{accession}.json` — raw per-study API response snapshots with response SHA-256;
- `data/biology/osdr_acquisition_report.json` — per-study status, page counts, file-record totals and failures;
- `scripts/download_osdr_processed_data.py` and `scripts/profile_osdr_processed_data.py` — allow-listed processed table download and descriptive profile;
- `scripts/analyze_osdr_lunar_potato.py` — study-specific OSD-750 harvest reaggregation plus OSD-767 / OSD-1018 design summaries;
- `data/biology/osdr_lunar_potato_analysis.json` — reproducible output for the descriptive analysis.

Each saved API response receives a SHA-256. **That checksum identifies the response bytes, not the listed data files.** This workflow intentionally does not download raw sequencing data or assert that the study files have been analysed.

NASA states that most OSDR data are publicly accessible, but some records—especially astronaut-derived sequence data—can be controlled access. Each selected file is checked for NASA API restricted and visible flags. NASA's public OSDR open-data listing states that there are no restrictions on use for the listed open dataset, while NASA general data guidance still advises checking per-file notices and attribution. See the [NASA OSDR FAQ](https://science.nasa.gov/reference/osdr-faq/), [OSDR Terms and Conditions](https://science.nasa.gov/reference/osdr-help-terms-and-conditions/), and [NASA Science Data Licenses](https://science.data.nasa.gov/about/license).

## Planned reproducible analysis sequence

1. Capture study metadata and exhaust the paginated file listing; retain version, retrieval time, API URL, status, response SHA-256, file IDs, sizes, access flags and source checksums where supplied.
2. Select open processed tables before large raw sequencing files. Verify licence / access, file integrity and study version.
3. Build separate harmonization tables for organisms, tissues, assays, sample groups, treatments, controls, units, growth periods, hardware and environmental telemetry.
4. Compare only compatible outcomes. Keep study as an experimental block; do not treat shared ontology terms as proof that different studies are statistically poolable.
5. Publish analysis code, exclusion ledger, per-study summaries and sensitivity checks.
6. Display derived biology results under Mission Sustainability / Biological Analogs, never as terrain features or planetary analogue truth labels.

### Candidate analyses

**A. Lunar material and crop response:** compare OSD-750, OSD-856, OSD-883 and OSD-855 on crop species, substrate identity/batch, treatment fraction, amendments, controls, growth duration, germination, biomass, photosynthesis and element/nutrient outcomes. A cross-study meta-analysis is conditional on protocol and endpoint harmonization.

**B. ISS crop system design:** compare OSD-772, OSD-766, OSD-767 and OSD-773 on crop/hardware, lighting, root-zone system, sample location and microbiome / transcriptome evidence. Do not treat sequencing alone as crop yield, food quality or food safety.

**C. Isolated habitat operations:** use OSD-895 to understand crop production and operational constraints in an Antarctic greenhouse; keep hardware, power, crew, nutrient and lighting conditions explicit.

**D. Precision health:** treat OSD-1003, OSD-984, OSD-1018 and OSD-1010 as separate mechanistic research studies addressing altered gravity, radiation, muscle/skeletal response and isolation-related behaviour. They can motivate future questions, not diagnose astronaut risk or validate countermeasures.

## NASA Data to Discovery connection

NASA announced [Data to Discovery: Advancing Space Crops & Astronaut Health](https://www.nasa.gov/directorates/stmd/prizes-challenges-crowdsourcing-program/nasa-data-to-discovery-challenge/) on 14 December 2026. The official challenge lists Space Crops and Precision Health tracks, a **23 February 2027** Phase 1 proposal deadline, and a **$380,000** total prize pool. The competition states cash-prize eligibility restrictions for U.S. citizens/permanent residents or teams led by an eligible U.S. lead; participation and prize eligibility are separate questions. ANALOG-X's 15-study map is a research-roadmap connection only: it does not assert an application, selection or eligibility. Confirm the current rules with the organiser.

## Evidence state and gap register

| Item | Current state |
|---|---|
| Curated study catalogue | 15 relevant NASA OSDR accessions |
| Study-specific biological classification | Returned lunar fines, simulant, ISS crops, root-zone technology, Antarctic greenhouse, plant stress, precision health |
| Main portal integration | Biological Mission Analogs page linked from Mission Control |
| README / source registry | OSDR registered as `partially_processed`; selected processed-table analyses plus a separately labelled OSD-772 published-paper synthesis are documented |
| API acquisition code and CI | **Complete**; 15/15 studies and 2,394 file references reconciled exactly |
| API response SHA-256 snapshots | **Complete**; study metadata and paginated file-list response hashes stored per accession/page |
| Curated processed tables downloaded and file checksums verified | **20 files / 11,888,783 bytes** from OSD-750, OSD-767 and OSD-1018; every file byte count and SHA-256 verified |
| Study-specific descriptive analysis | OSD-750 harvest reaggregation (27 rows / six groups), OSD-767 sample-design and OSD-1018 behaviour summaries complete; OSD-772 results are paper-derived only |
| Cross-study quantitative harmonization or meta-analysis | Not done; assay/outcome differences are retained, not pooled |
| Inferential biological reanalysis beyond published results | Not done; no new p-values, differential expression or causal estimates produced |
| Independent biological expert review | Not yet done |
| Physical ANALOG-X field validation | Separate gate; not closed by OSDR |

**Closeout boundary:** the OSDR catalogue and API-inventory gap is closed for the 15 selected accessions; 20 processed files are checksummed and descriptively profiled; OSD-750 has a reproducible 27-row descriptive reaggregation; OSD-772 has a peer-reviewed-paper synthesis with its raw-read and ground-control limits disclosed. The integration does not establish crop viability in actual lunar regolith, create new OSD-772 raw-sequence analyses, produce cross-study inferential biology or meta-analysis, close physical field validation, or replace independent biological review. No NASA endorsement is claimed.

## Sources
- [NASA Open Science Data Repository](https://osdr.nasa.gov/bio/repo/)
- [NASA OSDR overview](https://science.nasa.gov/biological-physical/data/osdr/)
- [NASA OSDR FAQ](https://science.nasa.gov/reference/osdr-faq/)
- [NASA OSDR API overview](https://www.nasa.gov/osdr-api/)
- [OSD-750 lunar regolith simulant study](https://osdr.nasa.gov/bio/repo/data/studies/OSD-750)
- [Handy et al. (2026), open-access potato / lunar simulant paper](https://doi.org/10.1038/s41526-026-00668-z)
- [OSD-883 Apollo 14 fines study](https://osdr.nasa.gov/bio/repo/data/studies/OSD-883)
- [PH-04 / OSD-772 payload](https://osdr.nasa.gov/bio/repo/data/payloads/PH-04)
- [VEG-05 / OSD-766 and OSD-767 studies](https://osdr.nasa.gov/bio/repo/data/payloads/VEG-05)
- [NASA's OSDR Data to Discovery challenge](https://science.nasa.gov/biological-physical/data/osdr/)
