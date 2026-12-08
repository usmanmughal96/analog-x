# Independent reviewer invitation and protocol

**Purpose:** invite a qualified external specialist to review a small, blinded subset of ANALOG-X's scientific claims. This is an invitation and review protocol; it does not imply that any external review has already occurred.

## Invitation

ANALOG-X is an evidence-first Earth–Moon–Mars analog research and field-operations platform developed for the NASA Space Apps Challenge 2026. We are seeking independent feedback from researchers or practitioners with relevant experience in planetary geology, geomorphology, remote sensing, aeolian processes, cryosphere science, GIS/geospatial analysis, or field instrumentation.

We are asking for a focused technical review, not an endorsement. The most valuable feedback is a clear judgement about what the evidence supports, what it does not support, and what observation or analysis would change the conclusion.

## Available blinded review packets

- **Terrain morphology:** 96 cases total (48 Moon-target and 48 Mars-target) sampled from the current 1,200-candidate shortlists. ANALOG-X candidate score and rank are withheld. The public case packet rounds coordinates and uses opaque identifiers. See `data/validation/independent_analog_review_packet.json`.
- **ATFA experiment transferability:** 41 site × experiment-track cases across 10 Earth environments and nine research tracks. ANALOG-X's assigned transfer class and project score are withheld. See `data/validation/atfa_external_review_packet.json`.

A reviewer may select a manageable subset (for example, 10–20 cases) that matches their expertise. It is entirely acceptable to mark cases as inconclusive or insufficient evidence.

## Independence and reviewer information

For each reviewed case, please provide:

- Reviewer name, affiliation and relevant domain qualification or experience.
- Review date and time in UTC, plus any relevant conflict-of-interest statement.
- Independent evidence references (DOIs, publications, official product identifiers or stable URLs).
- A concise rationale, confidence (1–5) and explicit limitations.
- The next observation or test that would most improve the judgement, where relevant.

Please do not request or use ANALOG-X scores, ranks or the original transferability classes before recording your independent assessment. The intent is to compare the external judgement with the project assessment only after the review is complete.

## Permitted judgements

For terrain cases: `positive`, `negative`, `inconclusive` or `insufficient_evidence`.

For ATFA cases: `accept_with_scope`, `revise_rule`, `reject_transfer_claim` or `insufficient_evidence`.

A positive judgement must be tied to the stated, target-specific morphology or process criterion. A terrain resemblance does not establish mineralogy, subsurface ice, resource access, trafficability, landing safety or overall planetary equivalence. A useful Earth field rehearsal does not imply that Earth reproduces the planetary environment.

## How results will be reported

ANALOG-X will report the number of cases reviewed, reviewer qualifications at an appropriate level, evidence coverage, disagreement and inconclusive cases. A small expert review will be described as an expert-review sample, not as universal model accuracy.

The existing spatial-group validation gate remains in force: AUC is withheld unless the preregistered held-out split contains at least five spatial groups and at least two groups supporting each class. Label quality, reviewer independence and geographic grouping must also be assessed before interpreting any metric.

**Current status:** the review packets are prepared, but no external reviewer decisions have been received yet. The physical field-observation ledger also remains empty.

## Reviewer data handling before participation

Before sending a packet or collecting an identifiable response, the project maintainer must complete the [reviewer data-handling notice](REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md). It must name the responsible custodian, a private contact route for questions/correction/withdrawal, the people allowed to access raw returns, and a specific retention/deletion period. Do not invent these details or rely on a public GitHub issue for confidential returns.

For ATFA reviews, the return schema requires an explicit acknowledgement that the completed notice was read. The 96-case terrain response schema does not yet store a structured acknowledgement. Do not solicit or import identifiable terrain-review returns until a separate private acknowledgement capture and retention step is implemented. Raw reviewer identities, conflict declarations, evidence-linked rationales and correspondence must remain outside the public repository.
