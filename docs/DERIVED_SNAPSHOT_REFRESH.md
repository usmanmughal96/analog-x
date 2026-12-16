# Derived evidence snapshot maintenance

**Last updated:** 16 December 2026

ANALOG-X contains several machine-generated files that must match their current source inputs. A documentation or source-registry change can legitimately make those files stale; a successful application build alone does not establish that the evidence index and provenance graph are current.

## Rebuilt in scientific pull-request validation

The scientific PR workflow runs the following deterministic builders before its contract tests:

| Generated artifact | Source inputs / builder | What it represents |
|---|---|---|
| `data/science_library/index.json` | Eight approved project documents; `scripts/build_science_library.py` | Versioned BM25 primary index and source blob identifiers |
| `data/science_library/supplemental_index.json` | Twelve approved documents including README; `scripts/build_science_library_supplement.py` | Supplemental BM25 index; built separately from primary index |
| `data/ai/foundation_model_readiness.json` | Prithvi model registry, source registry, imagery index, label inventory and repository-path inventory; `scripts/build_foundation_model_readiness.py` | Input and evaluation readiness; not model inference or performance |
| `data/provenance/evidence_graph.json` | `data/source_registry.json` and Git objects; `scripts/build_evidence_provenance_graph.py` | Explicit source-registry-to-artifact declarations only |

The workflow commits refreshed generated files to the PR branch only when their contents differ. A subsequent validation pass checks the new branch head.

## Current generated snapshot

The verified PR branch currently contains:

- Primary Science Library: **8 approved documents / 171 passages**.
- Supplemental Science Library: **12 approved documents / 210 passages**.
- Combined document corpus: **20 documents / 381 passages**.
- Provenance graph: **52 source records, 87 declared artifact nodes, 123 declared-artifact edges; all 87 artifact paths present and zero missing**. Planned ERA5 output files are not declared as existing artifacts until the guarded retrieval workflow creates them.
- Prithvi readiness remains catalogue/input readiness only; checkpoints are not downloaded, no inference has run, and independent task labels / geographic holdouts remain absent.

These are integrity and retrieval inventory counts. They are not scientific quality scores or validation metrics.

## Interpretation and operating rules

1. Source registry entries remain at their actual evidence state. A planned external dataset is not promoted to processed merely because its workflow or documentation exists.
2. A provenance edge means only that the source registry declares an artifact path. It does not assert that the artifact validates a scientific claim.
3. Git object IDs identify repository bytes and paths; they do not prove source authenticity, measurement accuracy, calibration or planetary equivalence.
4. Rebuild snapshots when approved source documents, source registries or referenced data change. Do not update expected counts by guesswork; use the generated audit and exact builder output.
5. Keep independent field-review decisions, physical field observations and model-performance results separate from public reference data and desk analyses.

Relevant code: [PR scientific refresh workflow](../.github/workflows/global-ranking-release.yml), [primary index builder](../scripts/build_science_library.py), [supplemental builder](../scripts/build_science_library_supplement.py), [Prithvi readiness builder](../scripts/build_foundation_model_readiness.py), [provenance graph builder](../scripts/build_evidence_provenance_graph.py).
