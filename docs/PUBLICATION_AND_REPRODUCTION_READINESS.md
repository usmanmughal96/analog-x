# Publication and external reproduction readiness

**Status: reproducible methods package in preparation. No DOI, peer-reviewed publication or external institutional adoption is claimed.**

## Recommended first paper

**Provisional title:** *Evidence-First Earth–Moon–Mars Analogue Discovery: A Reproducible Global Terrain Search, Process-Evidence Framework and Validation-Gap Ledger.*

The first manuscript should be a **methods and data-resource paper**, not an accuracy paper. Current evidence supports a reproducible research workflow and bounded descriptive analyses. It does not support a global analogue classifier, accuracy/AUC claims, independent validation, rover safety or field-tested mission planning.

### Proposed manuscript structure

1. Research question and task-specific analogue framing.
2. Earth, Moon and Mars sources, native spatial support, coordinate systems and processing levels.
3. Global GLO-90 inventory and environmental-screen design.
4. Planetary-product QA and cross-body comparison limits.
5. Reproducible USGS aeolian process-data analyses.
6. NASA MEDA derived-pressure pilot: three SOL products, PDS labels, checksums, time support, solar-longitude coverage and quality exceptions.
7. Independent review, spatial holdouts and Pakistan field-protocol design.
8. Limitations, null/negative results and a reproducible next-step plan.

## What is ready to package

- Project code and tests, with CITATION.cff for software citation metadata.
- Source registry, source-level DOI/licence attribution and data-state boundaries.
- Reproducibility manifest, SHA-256 records and generated validation reports.
- MEDA derived-pressure pilot summary with product identifiers, label metadata, checksums, row accounting and flagged quality findings.
- USGS source-data reproduction outputs and methodological notes.
- Research maturity rubric and worldwide-impact event schema.
- Public reviewer packet methodology, with identifiable review collection still blocked until the owner completes the data-handling notice.

## Release checklist before minting a citable archive DOI

- Freeze a version tag and immutable commit SHA; do not cite a moving main branch as a release.
- Rebuild the provenance manifest from a clean checkout and pass the full CI suite.
- Include environment details, exact commands, tests, source versions, checksums, sampling rules, uncertainty and excluded cases.
- Redistribute third-party raw files only where the source licence permits; otherwise include retrieval instructions and checksums.
- Package derived outputs with schemas, units, spatial/temporal support and explicit negative or unresolved findings.
- Deposit the versioned release in a research repository such as Zenodo and record its minted DOI in CITATION.cff.
- Submit a methods/data/software manuscript only after an external researcher has independently reproduced at least one named result.

## Independent review and field-validation gate

The 96 blind terrain cases and 41 ATFA cases are prepared review instruments, not completed review. The owner-controlled reviewer data-handling notice still needs real custodian/contact, retention/deletion period, authorised-access roles and compensation terms. These must come from the project owner; automation must not invent them. Until those details and a secure return route are confirmed, no identifiable expert-review invitations or private returns should be solicited.

The Pakistan field ledger remains empty. A field protocol is not a field result; permissions, site safety/security, a trained team, calibrated instruments, raw observations and an independent comparator are required before this gate can advance.

## External adoption and worldwide-impact measurement

Record a third-party reproduction, citation, dataset reuse, reviewer decision, field campaign or operational outcome only after checking a stable public evidence URL, project release/commit, scope, event date and verification method against data/impact/impact_event_schema.json.

Website visits, clones, stars, source-dataset counts and competition recognition are not downstream research impact. Keep reported-but-unverified events separate from independently confirmed outcomes. At the 25 December 2026 audit, the public ledger contains zero independently verified downstream adoption records.

## Software citation

Use CITATION.cff for the current repository software citation. It does not yet provide a DOI; the project DOI should be added only after a versioned archive deposit has actually minted one. Cite NASA PDS MEDA, USGS and all other source datasets separately using their own citations and licences.
