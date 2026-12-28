# NASA Data to Discovery — bounded processed-table pilot

**Current phase:** metadata inventory captured; a bounded processed-table subset has been downloaded and SHA-256 verified. This page does not contain an unpublished Phase 1 proposal hypothesis or result.

## Inventory and selected subset

The public OSDR inventory contains four accessions:
- OSD-655 (VEG-04 mizuna nutrition and supplemental mass/water tables): 22 file references.
- OSD-780 (VEG-04 plant/hardware plate counts): 5 file references.
- OSD-412 (VEG-03D multi-species leafy-green 16S): 89 file references, mostly raw paired-end FASTQ; not downloaded in this pilot.
- OSD-745 (VEG-01A / VEG-01B / VEG-03A lettuce nutrition): 55 file references.

The pilot acquired 25 visible, non-restricted CSV references (72,516 bytes) from OSD-655, OSD-780 and OSD-745. Every file has a source URL, exact byte count and SHA-256. SHA-256 grouping found 16 unique content files and 9 duplicate filename references. OSD-745 retains 13 source filenames but only four unique byte contents: one dictionary and one combined nutrition table for each payload. The same combined table is referenced under four assay names; these aliases are not independent assays or replications.

## Profile corrections before inference

The initial profile counted source blank placeholder rows as data rows. The revised profiler reports physical data rows (including placeholders), nonblank sample records (used for summaries), blank placeholder row counts, missingness, nonnumeric cells and normalised unnamed/duplicate headers.

This distinction matters in the OSD-745 files: the VEG-01A source contains 50 physical data rows but only 5 nonblank samples; VEG-01B contains 58 physical data rows but only 12 nonblank samples; VEG-03A contains 12 nonblank samples. Do not use physical line counts as biological sample sizes. After content deduplication, OSD-745 has 42 nonblank rows across its four unique contents (13 dictionary rows plus 5 VEG-01A, 12 VEG-01B and 12 VEG-03A sample rows); the combined tables have 133 physical data rows. The actual profile is the current machine-readable source of truth.

## Why these studies must remain separate

OSD-655 and OSD-780 are different assays within the published VEG-04 programme. OSD-655 uses nutrition sample names and a master chemistry sheet with Experiment, Location, Treatment and Sample ID fields. OSD-780 uses separate plate-count sample names, cleaning states, tissue/organism contexts and VEG-04A/VEG-04B harvest records. An exact-looking pillow/treatment name is not enough to establish one-to-one nutrient/microbe sample identity; a join must be checked against ISA/sample protocol and assay collection records.

OSD-745 is a historical multi-payload lettuce programme. It has different crop/payload/hardware context and different elemental units across payloads. Keep payloads separate and deduplicate byte-identical combined assay exports by SHA-256 before any analysis.

OSD-412 is a separate multi-species 16S microbiome programme. Raw sequencing remains metadata-only until a concrete, adequately powered and reproducible microbiome workflow is justified.

## Candidate research direction (not a submitted proposal)

The published VEG-04 paper already reports single-study light/harvest nutrition and microbial outcomes. A repeated analysis is not novel. A potentially stronger D2D contribution is a **payload-stratified reproducibility and reliability synthesis**: quantify nutrition endpoint reproducibility across separate Veggie payload generations, while analysing plant/tissue and hardware microbial plate counts as a separate hygiene module. Any model must treat payload/crop/study as a block and report effect sizes, missingness, sample sizes, uncertainty and power limits. Do not combine these outcomes into a single food-safety score.

Whether this is sufficiently novel and statistically supportable remains to be tested against the exact papers and sample metadata. This public note does not pre-register or disclose a final proposal hypothesis.

## What the pilot does and does not do

- It verifies public file access, visibility/restriction status, byte counts and SHA-256.
- It profiles physical rows, nonblank records, blank placeholders, headers, missingness and numeric ranges.
- It identifies byte-identical content aliases and prevents them being counted as independent evidence.
- It records potential shared header names only; matching columns are not semantic join keys.
- It does not download OSD-412 FASTQ, infer taxa, calculate treatment effects or make food-safety claims.
- It does not claim a new D2D finding. Original papers and sample designs must be checked before proposal development.
