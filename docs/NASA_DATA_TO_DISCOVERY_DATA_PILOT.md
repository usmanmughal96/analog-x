# NASA Data to Discovery — bounded processed-table pilot

**Current phase:** metadata inventory captured; the selected processed-table download is a separate, bounded pilot. This page does not contain an unpublished Phase 1 proposal hypothesis or result.

## Inventory and selected subset

The public OSDR inventory contains four accessions:
- OSD-655 (VEG-04 mizuna nutrition and supplemental mass/water tables): 22 file references.
- OSD-780 (VEG-04 plant/hardware plate counts): 5 file references.
- OSD-412 (VEG-03D multi-species leafy-green 16S): 89 file references, mostly raw paired-end FASTQ; not downloaded in this pilot.
- OSD-745 (VEG-01A / VEG-01B / VEG-03A lettuce nutrition): 55 file references.

The first processed-table allowlist contains 25 small CSVs (target budget <=200 KB): OSD-655 dictionaries/nutrition/mass/water tables; OSD-780 dictionaries/aerobic and yeast-mould plate counts; and OSD-745 dictionaries and payload-separated anthocyanin/ORAC/phenolic/elemental tables. All selected records must be marked visible and non-restricted in the OSDR API, and downloaded bytes must exactly match declared file sizes. Every file receives a SHA-256.

## Why these studies must remain separate

OSD-655 and OSD-780 are different assays within the published VEG-04 programme. OSD-745 is a historical multi-payload lettuce programme (VEG-01A, VEG-01B and VEG-03A). OSD-412 is a separate multi-species 16S microbiome programme. No one-to-one sample join is assumed, and no assay units are pooled.

The published VEG-04 work already reports nutrition and microbial outcomes. Repeating the same single-study light/harvest result is not novel. A possible future line—subject to publication audit and sample-ID reconciliation—is a cross-payload test of nutritional endpoint reproducibility and an independent, separate microbial-hygiene module. Any model must treat payload/crop/study as a block, preserve harvest timing and flight/ground offsets, and report uncertainty and power limits. This public note does not pre-register or disclose a new proposal hypothesis.

## What the pilot does and does not do

- It verifies access, visible/non-restricted status, exact byte counts and SHA-256.
- It profiles table size, column names, missingness and numeric ranges without inferential analysis.
- It records potential shared header names only; matching column strings are not semantic join keys.
- It does not download OSD-412 FASTQ, does not infer microbial taxa, does not calculate treatment effects and does not make food-safety claims.
- It does not claim a new D2D finding. The original papers and source data must be checked for overlap before a proposal is drafted.

