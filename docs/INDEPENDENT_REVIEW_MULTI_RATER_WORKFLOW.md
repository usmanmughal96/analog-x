# ANALOG-X independent multi-rater review workflow

**Status:** intake and descriptive agreement tooling implemented; no external review decisions have been received or imported.

## Why a separate response archive exists

The 96-case terrain packet can be completed by more than one independent reviewer. A single candidate may legitimately receive positive, negative, inconclusive or insufficient-evidence decisions from different reviewers. Those responses must not overwrite one another, be collapsed into a majority label, or be discarded because the candidate already has a binary label.

The browser reviewer desk and private importer require an explicit acknowledgement of the completed data-handling notice. The public template at [REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md](REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md) is intentionally incomplete; the project owner must fill its custodian, contact, retention and access fields before any identifiable review is solicited or imported.

The existing independent_analog_labels.json file remains the evaluation input: at most one explicitly adjudicated binary label per target/candidate. The new intake path is separate. It preserves every reviewer-level decision in a private archive and produces descriptive agreement summaries only. It never writes independent_analog_labels.json, creates gold labels, or calculates AUC.

## Privacy boundary

The response archive contains reviewer names, affiliations, qualifications, conflict-of-interest declarations, evidence references and rationales. It is written by default to:

    ~/.analogx-private/independent-review-responses.json

On POSIX systems the importer creates a new private directory with mode 0700 and writes the archive with mode 0600. It refuses to read a key, packet or archive if the file or its containing directory is accessible to group/others; it does not silently chmod an existing directory or file. For the default directory, create/secure it with `chmod 700 ~/.analogx-private` and set each private file to `chmod 600`. Keep this archive, the owner-private case key and original response packets outside Git, cloud-sync folders and public issue/PR attachments. Reviewers should be told how their identity and responses will be stored and reported before they participate.

The public agreement report omits names, affiliations, qualifications, conflict-of-interest declarations, evidence references, rationales, reviewer identity fingerprints, candidate IDs, scores and spatial groups. It contains opaque review case codes, response counts and target-level summaries. Review its contents and local data-governance requirements before publishing it.

## Import multiple reviewer packets

Generate the opaque packet and owner-private key using the procedure in INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md. The builder stores a per-case SHA-256 fingerprint of the reviewer-visible case definition in the private key, excluding the response block. It refuses key paths inside the repository. When an existing key is replaced, the previous key is preserved as a content-addressed, owner-only backup; keep every backup with the matching returned packet version. Each reviewer should receive the same packet revision when assessing overlapping case codes. The browser UI fingerprints the full reviewer-visible packet definition: a saved draft from an older packet is retained separately for export, and an imported response is rejected unless it matches the current packet definition. The UI never merges old decisions onto changed case metadata. The importer calculates a source-packet fingerprint from the reviewer-visible case definitions while excluding the response fields that reviewers fill in. Different reviewers completing the same packet therefore share one revision fingerprint. A packet update produces a distinct version; the report never compares decisions across versions. Reviewers must work independently and must not see ANALOG-X scores or other reviewers' decisions.

After receiving a response packet through an agreed private channel, import it locally:

    python scripts/import_independent_review_responses.py --packet "$HOME/.analogx-private/reviewer-01-response.json" --key "$HOME/analogx-private/independent-review-case-key.json" --dry-run

Remove --dry-run to append the response to the private archive. Repeat with each returned packet. Multiple different reviewers may review the same opaque case code within the same packet version. The same reviewer cannot overwrite their own archived decision for that version; a new packet revision is archived as a separate review unit, not as agreement or disagreement with the earlier version. The duplicate-response guard fingerprints normalized reviewer name and affiliation inside the private archive; owner-side identity verification is still required.

Positive and negative decisions require at least one independent evidence reference. All completed decisions require reviewer qualification, affiliation, a conflict-of-interest declaration (including “None declared” where appropriate), explicit `data_handling_acknowledgement: true`, an explicit UTC timestamp, confidence, rationale and independence attestation. The acknowledgement is required by both the browser export and private importer; it must only be set after the reviewer receives and reads a completed notice. Inconclusive and insufficient-evidence decisions are retained; an insufficient-evidence response must explain the limitation. Unanswered case placeholders are skipped. A partially completed response without a decision is rejected.

## Build a de-identified agreement summary

    python scripts/build_independent_review_agreement.py
    python scripts/build_independent_review_agreement.py --output /secure/reports/independent-review-agreement.json

The report counts reviewers and decisions, identifies version-specific cases with multiple reviews, preserves unanimous and discordant outcomes, and calculates simple pairwise exact agreement only among responses sharing the same opaque case code and source-packet fingerprint. It is a descriptive process measure, not inter-rater reliability for a representative population, ground truth, label accuracy, model accuracy, consensus labels, AUC or planetary analog validation. Sparse or expertise-selected reviewer samples must not be generalized.

The report is de-identified but still contains opaque case codes and target counts. Review its contents and local data-governance requirements before publishing it. The source response archive is never a public project artifact.

## From review decisions to evaluation labels

Do not automatically convert a majority vote, unanimous response or agreement percentage into a gold label. Preserve every individual decision and its evidence. Any future evaluation label must be created through a separately documented adjudication step that identifies the exact criterion version, evidence, reviewer disagreement, adjudicator qualification, conflicts, decision rationale and spatial group. Only explicitly resolved positive/negative cases may be considered for the existing spatially blocked evaluator. Inconclusive, insufficient-evidence and unresolved disagreements remain outside the binary label file.

The existing scripts/import_independent_review_labels.py remains a single-final-label importer and rejects a second binary label for the same candidate. Do not use it to collect raw multi-rater responses. It is not an adjudicator and should be run only after a decision has been resolved under a separately documented review process.

## Synthetic test coverage

tests/test_independent_review_multirater.py uses synthetic fixtures only to test the software contract: multiple reviewers on one case, disagreement preservation, non-binary retention, duplicate-reviewer rejection, evidence requirements, timestamp checks and privacy-safe reporting. The fixtures are not reviewer data and are not committed as labels.

## ATFA review archive is separate

The 41 site × experiment-track ATFA packet has its own [private multi-rater intake and agreement workflow](ATFA_MULTI_RATER_WORKFLOW.md). Do not mix ATFA site/process judgements with the 96-case Moon/Mars terrain-morphology archive; they evaluate different criteria and use different return schemas.
