# Independent-review release gate

**Current status:** invitations blocked pending completion of owner-controlled data-handling notice fields.

## What this gate separates

The repository contains two review instruments:
- Blind terrain-morphology packet: 96 cases (48 Moon, 48 Mars), currently prepared as a sampling instrument.
- ATFA site × experiment packet: 41 cases, currently awaiting external decisions.

The packet count is not a reviewer count. The current ATFA packet reports zero reviews received. The independent binary-label template contains zero labels. The ANALOG-X project field-observation ledger contains zero physical observations.

The privacy notice template still has five owner-controlled fields unresolved:
1. Data custodian / responsible maintainer.
2. Private contact route for questions, correction or withdrawal.
3. Retention period and deletion trigger.
4. Roles authorized to access the private archive.
5. Compensation/reimbursement arrangement, including an explicit “none” only if confirmed.

The project must not guess these values or distribute the unfinished notice. The software can verify that the fields were filled, but it cannot verify the real-world truth of a contact route, retention arrangement, institutional ethics review or the owner's authorisation. A human owner must check those.

## Reproducibility

Run:

```bash
python scripts/audit_independent_review_release_gate.py
python scripts/audit_independent_review_release_gate.py --check
```

The builder reads the notice, blind terrain packet, ATFA packet, independent label file and physical observation ledger, and writes `data/validation/independent_review_release_readiness.json`.

The current expected state is:

| Gate | Current result |
|---|---|
| Blind terrain cases | 96 prepared |
| ATFA site × experiment cases | 41 prepared |
| Owner notice complete | No |
| External invitations allowed | No |
| External ATFA decisions received | 0 |
| Independent binary labels | 0 |
| Project physical field observations | 0 |
| AUC/accuracy claim allowed | No |
| Project field-validation claim allowed | No |

## Why the gate matters

A sampling instrument is not an independent review. A returned review is not a binary label. A binary label requires the protocol's source, reviewer, independence, confidence, timestamp and spatial-group fields. A field validation claim requires separately collected, georeferenced, instrumented observations with calibration, units, uncertainty, permissions and review.

The release gate intentionally does not change packet statuses, import reviewer records, generate labels or edit the field ledger. It blocks public invitations while the notice is incomplete and preserves the distinction between:
- review-instrument readiness,
- permission to invite reviewers,
- received external decisions,
- independently adjudicated labels,
- physical field validation.

## Safe next action

The project owner must complete and verify the five notice fields, determine any required institutional/ethics obligations, and provide the finished notice through an appropriate private channel. Only then should reviewers be invited. Raw returns must remain in the owner-controlled private archive; never commit reviewer identities, case keys or raw responses to this repository.

Even when notice completion enables invitations, no scientific performance or field-validation claim becomes permissible automatically. Those require actual external decisions, adjudicated labels or physical observations under their separate evidence protocols.

## Scientific claim gates

The audit does not unlock ROC-AUC or accuracy from a non-empty label file. It reuses the deterministic 20% SHA-256 spatial-group holdout in `scripts/validate_analog_labels.py` and checks Moon and Mars separately. Each target must have at least five held-out spatial groups, both classes in the held-out split, and positive and negative labels represented in at least two held-out groups each. Label records must also pass the independent provenance/schema contract. The current inventory has zero labels and both target gates fail.

A non-empty observation ledger is also insufficient for a field-validation claim. The legacy ledger and structured measurement bundle must contain matching observation IDs; the bundle and each record must be marked `independently_reviewed`; each record must carry an independent reviewer object with an `accepted_with_scope` decision, valid GNSS location, UTC timestamps, measured values linked to registered calibrated/field-checked instruments, and original raw-file records with SHA-256 hashes. Any resulting statement is scoped to the recorded measurements and does not establish planetary analogy, ranking accuracy, rover safety or mission readiness.
