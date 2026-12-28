# Public readiness for NASA Data to Discovery

This note tracks public data readiness only. It is not the Phase 1 proposal. The proposal's unpublished question, original analysis, narrative and submission PDF must remain private until submitted, consistent with the challenge's no-prior-publication rule.

## Official challenge scope

NASA Data to Discovery: Advancing Space Crops & Astronaut Health uses NASA Open Science Data Repository (OSDR) data. The two tracks are Space Crops and Precision Health. The Phase 1 proposal deadline is **23 February 2027, 23:59 UTC**; the optional midpoint review is **11 January 2027, 23:59 UTC**. The official call specifies a four-section PDF: proposed research (up to 3 pages), Phase 2 plan (up to 1 page), AI-use statement (up to 1 page), and references (unlimited). It scores significance/novelty 30%, mission relevance 20%, rigour 20%, feasibility 20%, and reproducibility/openness 10%.

**Eligibility gate:** the official rules distinguish entry/participation from cash-prize eligibility. The competition is open to adults who are legal residents of a permitted jurisdiction within the rules' Territory and are not otherwise barred by sanctions or law. To receive a cash prize, an individual must be a U.S. citizen or permanent resident. A foreign national may be part of a qualifying U.S.-entity team only through the specified route (employee, owner with foreign ownership below 50%, contractor under written contract, or qualifying full-time student with a valid student visa), must sign the Foreign Participant Acknowledgement, and remains personally ineligible to receive prize money. A non-U.S. individual may be eligible for non-monetary recognition. This means a Pakistani-based individual should not assume either blanket exclusion or cash eligibility: check the registration flow and ask DrivenData to confirm the applicable route before submitting. Sources: [official DrivenData rules](https://www.drivendata.org/competitions/314/data-to-discovery-propose/rules/) · [NASA challenge description](https://www.nasa.gov/directorates/stmd/prizes-challenges-crowdsourcing-program/nasa-data-to-discovery-challenge/).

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
8. Preserve a full reproducibility bundle. The problem description permits LLMs and generative AI, including proprietary hosted models, with disclosure in every phase and compliance with OSDR terms, tool terms and journal policy. DrivenData's 16 December 2026 organiser reply also says hosted AI tools may be used with public OSDR data. The rules' external-data clause still uses an express-authorisation formulation, and a 23 December 2026 forum thread asks how that clause applies to data-level AI analysis. The conservative ANALOG-X plan is therefore to keep scientific data transforms deterministic and reproducible locally/CI, use hosted AI for coding/writing assistance with disclosure, and obtain written organiser clarification before making any hosted-model call a required part of the scientific analysis.

## Proposal privacy and AI disclosure

The competition prohibits previously published/distributed submissions. The actual research question, novel hypothesis, proposal narrative, planned results and final PDF therefore remain outside this public repository until submitted.

The official call requires an AI-use statement in every phase. The eventual private statement should identify each tool/model and version, date, task, whether it was used for coding/writing or data inference, and whether it received OSDR data or derived statistics. For a model used in the solution, provide its public weights, licence, local run instructions and compute requirements. Follow target-journal policy and verify every citation and scientific interpretation manually.
