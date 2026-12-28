# Public readiness for NASA Data to Discovery

This note tracks public data readiness only. It is not the Phase 1 proposal. The proposal's unpublished question, original analysis, narrative and submission PDF must remain private until submitted, consistent with the challenge's no-prior-publication rule.

## Official challenge scope

NASA Data to Discovery: Advancing Space Crops & Astronaut Health uses NASA Open Science Data Repository (OSDR) data. The two tracks are Space Crops and Precision Health. The Phase 1 proposal deadline is **23 February 2027, 23:59 UTC**; the optional midpoint review is **11 January 2027, 23:59 UTC**. The official call specifies a four-section PDF: proposed research (up to 3 pages), Phase 2 plan (up to 1 page), AI-use statement (up to 1 page), and references (unlimited). It scores significance/novelty 30%, mission relevance 20%, rigour 20%, feasibility 20%, and reproducibility/openness 10%.

**Eligibility caution:** cash awards are subject to U.S. citizenship/permanent-residency and qualifying U.S.-led entity/team conditions. A participant outside the United States should verify their exact route with the organiser before assuming cash-prize eligibility. Non-monetary recognition may be possible under the official rules. This note does not represent an eligibility determination.

## ANALOG-X preparation scope

The Space Crops track is the strongest adjacent use case because ANALOG-X already has a curated NASA OSDR biological registry, a file-inventory acquisition pipeline, checksum-verification workflows and a reproducible descriptive-analysis pattern.

A new dedicated registry tracks four additional accessions (OSD-655, OSD-780, OSD-412, OSD-745) while cross-linking existing VEG-05 records OSD-766 and OSD-767. The accompanying workflow retrieves metadata and paginated file inventories and checks every source response hash and declared file count before committing snapshots.

**Current state is metadata pending.** No outcome, nutritional effect, crop-yield benefit, microbial safety conclusion or new statistical result is claimed from these four accessions yet.

## Analysis gates before proposal finalisation

1. Confirm official metadata, file inventory counts, assay types, payload/experiment, crop species, control design, tissue, harvest and treatment identifiers.
2. Check public/visible access and licensing for every selected processed file. Preserve raw API payloads, timestamps, source URLs, byte counts and SHA-256.
3. Inspect sample IDs and join keys. VEG-04 nutrition and microbial assays can only be paired where sample, payload, harvest, treatment and tissue identifiers actually match.
4. Separate terminal harvest from repeated harvest/regrowth. Preserve flight/ground timing offsets.
5. Keep microbial culture counts separate from microbiome community composition. Plate counts are not pathogen detection or food-safety certification.
6. Treat VEG-05 tomato transcriptome/microbiome and VEG-03D/VEG-01A leafy-green studies as independent blocks. Use them for triangulation or external replication only where endpoint and protocol comparability is defensible.
7. Conduct a priori power/precision planning using actual sample structure. If power is inadequate, report effect estimates and uncertainty as exploratory; do not overfit.
8. Preserve a full reproducibility bundle. Do not upload challenge Data to third-party hosted LLMs, model APIs or inference services unless NASA explicitly authorises it. Use local deterministic methods for challenge data.

## Proposal privacy and AI disclosure

The competition prohibits previously published/distributed submissions. The actual research question, novel hypothesis, proposal narrative, planned results and final PDF therefore remain outside this public repository until submitted.

The official call requires an AI-use statement. The eventual private statement should identify tool/model, version, date, and exact uses (for example planning, editing or coding assistance). State whether hosted AI was not used to analyse or receive the challenge datasets only if that remains true. Verify citations and scientific interpretations manually.
