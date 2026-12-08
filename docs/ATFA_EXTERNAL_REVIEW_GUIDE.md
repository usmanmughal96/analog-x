# ANALOG-X ATFA independent domain-review guide

**Packet:** `data/validation/atfa_external_review_packet.json`  
**Unit of review:** one Earth site × one named experiment/process track  
**Current state:** 41 cases, 10 environments, 9 experiment tracks, 0 external decisions.

## Who should review

Use reviewers with relevant, demonstrable experience in planetary geology, geomorphology, sedimentology, evaporites, cryosphere science, remote sensing/spectroscopy, field geology or planetary surface operations. A reviewer should only assess cases within their actual expertise. One person should not be treated as qualified across every discipline.

The project owner and contributors who designed a site's original rule should declare that relationship and should not be counted as independent confirmation of that same rule.

## What is being evaluated

Review the *specific rehearsal method or physical process*, not whole-site resemblance. For each case, assess:

- Whether the named measurement, field protocol or experiment can be rehearsed at the Earth site.
- Which physical variables transfer and which Earth-specific boundary conditions break the analogy.
- Whether the evidence supports the stated scope, or whether the correct outcome is insufficient evidence.
- What measurement would most efficiently falsify or strengthen the proposed transfer claim.

Do not infer mineralogy from RGB previews or a spectral ratio alone, infer ice from thermal stability products, or infer rover suitability from regional slope descriptors.

## Blinding and allowed decisions

The packet withholds ANALOG-X's assigned transferability classes, global candidate scores and ranks. Site names and source evidence remain visible because the judgement is site- and process-specific. Do not request the withheld class or score.

Use one judgement per reviewed case:

| Judgement | Meaning |
|---|---|
| `accept_with_scope` | The stated narrow rehearsal claim is defensible with explicit limits |
| `revise_rule` | A useful method exists, but the rule or scope needs a change |
| `reject_transfer_claim` | Available evidence contradicts the proposed transfer statement |
| `insufficient_evidence` | Current evidence does not support a defensible decision |

If a class is proposed, use `high`, `moderate`, `limited` or `not_transferable`. These are qualitative review categories, not probabilities. A `high` judgement is reserved for a narrow, directly evidenced rehearsal method and must not imply planetary environmental equivalence.

## Required return evidence

Every returned review must include the reviewer’s name, affiliation, domain qualification, UTC review date, conflict-of-interest declaration, independence attestation, confidence (1–5), rationale and at least one independent source reference per case. A source should have a DOI, stable URL, official product ID or publication identifier. Include missing evidence and proposed rule changes.

Use the packet's exact `case_id`. Do not merge cases or create a label for a whole site from a single experiment track. Return only the case reviews actually assessed; unreviewed cases should remain absent rather than be assigned a default label.

## Multi-rater returns and reporting

Use the [ATFA private multi-rater workflow](ATFA_MULTI_RATER_WORKFLOW.md) for exact packet-version fingerprints, return validation, owner-only raw archiving and de-identified agreement summaries. The raw archive can preserve multiple reviewers on the same case, including disagreement and insufficient-evidence decisions. It does not create consensus or transferability labels.

The reviewer data-handling notice must be completed before invitations are issued. No reviewer identity or identifiable return should be collected until the maintainer has supplied a private contact route and a specific retention/deletion policy.

Do not calculate accuracy, AUC or inter-rater agreement from one reviewer or repeated cases from the same site as though they were independent. Retain disagreement and report reviewer expertise, cases per reviewer, site/track grouping and missingness. Do not convert this evidence into one "expert score".

This is an independent review request, not NASA endorsement, certification or mission approval. The current status remains **41 public ATFA cases, 0 external decisions received**.
