# ANALOG-X ATFA private multi-rater intake and agreement workflow

**Purpose:** preserve separate expert assessments for the 41 site × experiment-track cases without overwriting opinions, collapsing decisions into majority labels or exposing reviewer identities.

**Current evidence status:** the public ATFA packet has 41 cases and records zero external decisions. These tools are intake infrastructure only; no reviewer responses are implied.

## Before issuing any invitation

1. Complete the [reviewer data-handling notice](REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md), including the responsible maintainer, a private contact route and a specific retention/deletion policy.
2. Give each reviewer the same immutable packet revision when they assess overlapping case IDs. Preserve the exact issued packet file in a controlled location.
3. Ask reviewers to declare relevant expertise and conflicts. A reviewer should only assess the discipline they actually know; the project owner or rule author is not independent confirmation of their own rule.

Do not collect identifiable returns while the notice's owner-controlled fields remain incomplete.

## Create the exact packet-version token

For the exact packet file supplied to a reviewer, run:

~~~bash
python scripts/validate_atfa_review_return.py --packet data/validation/atfa_external_review_packet.json --print-packet-version
~~~

The command prints a token beginning with `sha256:` followed by 64 lowercase hexadecimal characters. Reviewers must copy the value printed for the exact file they received. It is calculated from the canonical packet JSON, including source-release metadata and all case definitions.

## Reviewer response requirements

A return uses schema 1.1.0 in [ATFA_REVIEW_RETURN_SCHEMA.json](ATFA_REVIEW_RETURN_SCHEMA.json). It contains one reviewer identity and only the cases that person assessed. Required fields include:

- Name, affiliation, domain qualification, UTC date-time, conflict declaration and independent-review attestation.
- A true data_handling_acknowledgement only after the reviewer has read the completed notice.
- The exact packet_version token from the prior step.
- For each case: one permitted judgement, confidence, reasoned rationale, at least one independent source, and explicit missing-evidence / rule-change fields.

An insufficient_evidence response is a valid substantive decision when its rationale and source limitations are clear. Do not create placeholder decisions for cases not assessed. A return with repeated case IDs, an unknown case, an invalid judgement, a stale packet token, or incomplete provenance is rejected.

## Validate and privately import a return

The reviewer should return their response JSON over an agreed private channel. Keep the file outside the repository and use an owner-only directory/file (POSIX: directory mode 0700, file mode 0600). For example:

~~~bash
python scripts/validate_atfa_review_return.py --packet /secure/issued/atfa-packet.json /secure/inbox/reviewer-01.json
python scripts/import_atfa_review_responses.py --packet /secure/issued/atfa-packet.json --response /secure/inbox/reviewer-01.json --dry-run
python scripts/import_atfa_review_responses.py --packet /secure/issued/atfa-packet.json --response /secure/inbox/reviewer-01.json
~~~

The default raw archive is:

    ~/.analogx-private/atfa-review-responses.json

Its contents include names, affiliations, qualifications, conflicts, evidence references and rationales. It must remain outside Git, cloud-synced folders and public attachments. The importer allows multiple different reviewers to assess the same case in the same packet revision. It rejects a second response from the same reviewer for the same case and packet version; it never overwrites an earlier judgement.

When reviewing a historical packet revision, supply the exact archived packet file with --packet. Never relabel a return from an old packet as a response to the current packet.

## Produce a de-identified descriptive summary

~~~bash
python scripts/build_atfa_review_agreement.py
python scripts/build_atfa_review_agreement.py --output /secure/reports/atfa-review-agreement.json
~~~

The report preserves single-review, unanimous and discordant cases by packet version and calculates simple pairwise exact agreement only among reviewers who assessed the same case from the same packet. It omits reviewer names, affiliations, qualifications, conflict details, evidence references, rationales and identity fingerprints. Case identifiers and packet fingerprints remain, so review the report and applicable data-handling requirements before public release.

This is descriptive agreement among an expertise-selected review sample, not population reliability, ground truth, adjudication, transferability accuracy, consensus or AUC. No decision is automatically promoted into the project's transferability classes or quantitative-validation data.

## Separation from the terrain-morphology review

The 96-case terrain packet has its own private intake and agreement workflow in [INDEPENDENT_REVIEW_MULTI_RATER_WORKFLOW.md](INDEPENDENT_REVIEW_MULTI_RATER_WORKFLOW.md). Terrain decisions and ATFA decisions evaluate different criteria and must remain in separate archives and reports.
