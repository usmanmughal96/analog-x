# Public readiness for NASA Data to Discovery

This note tracks public data readiness only. It is not the Phase 1 proposal. The proposal's unpublished question, original analysis, narrative and submission PDF must remain private until submitted, consistent with the challenge's no-prior-publication rule.

## Official challenge scope

NASA Data to Discovery: Advancing Space Crops & Astronaut Health uses NASA Open Science Data Repository (OSDR) data. The two tracks are Space Crops and Precision Health. The Phase 1 proposal deadline is **23 February 2027, 23:59 UTC**; the optional midpoint review is **11 January 2027, 23:59 UTC**. The official call specifies a four-section PDF: proposed research (up to 3 pages), Phase 2 plan (up to 1 page), AI-use statement (up to 1 page), and references (unlimited). It scores significance/novelty 30%, mission relevance 20%, rigour 20%, feasibility 20%, and reproducibility/openness 10%.

**Eligibility gate:** the registration page requires a U.S. citizen/permanent resident or a citizen of a country designated under FAR 52.225-5. The current GSA designated-country lookup marks Pakistan **No**. If you are participating only as a Pakistani citizen, do not assume that an individual registration is permitted; confirm directly with DrivenData before spending more effort on a submission. The rules describe narrow foreign-national participation routes through a qualifying U.S. entity/team (for example, employee, owner, contractor or qualifying full-time student with the required acknowledgement); foreign participants cannot receive the cash prize. This is a rules-based warning, not a determination of your citizenship or personal eligibility. Sources: [DrivenData eligibility](https://www.drivendata.org/competitions/314/data-to-discovery-propose/rules/) · [GSA designated-country list](https://www.gsa.gov/sell-to-government/step-1-learn-about-government-contracting/how-to-access-contract-opportunities/help-with-mas-contracts-to-sell-government/roadmap-to-get-a-mas-contract/readiness-assessment-for-mas-offerors/look-up-trade-agreements-actdesignated-countries).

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

The official call requires an AI-use statement in every phase. The eventual private statement should identify each tool/model and version, date, task, and whether it saw OSDR data or derived statistics; cite the tool and follow the target journal policy. Do not claim that AI was not used on data if that is not true. Verify every citation and scientific interpretation manually.
