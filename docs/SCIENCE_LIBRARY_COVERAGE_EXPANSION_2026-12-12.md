# Science Library coverage expansion — 12 December 2026

## Purpose

The Space Intelligence evaluation specification contains 15 source-grounded cases. Its expected evidence is not all Markdown: some cases require structured JSON, code, API records or other data products that must continue to be read through their source-specific paths. This note records the Markdown-document portion of the source-coverage improvement and its deployment boundary.

## Corpus change

The original reproducible primary builder remains unchanged:

| Index | Source documents | Passages | Role |
|---|---:|---:|---|
| Primary Science Library | 8 | 166 | Existing source-versioned BM25 corpus |
| Supplemental Science Library | 11 | 189 | Newly indexed project methods, source protocols, review/governance and mission-workflow documents |
| Combined catalogue | **19** | **355** | Primary plus supplemental source/chunk records |

The supplemental builder is `scripts/build_science_library_supplement.py`. It indexes the project README and the field-measurement contract, lunar south-pole evidence plan, Prithvi readiness guide, Roman references, global-discovery/validation guide, Space Intelligence architecture, independent-review guide, reviewer data-handling notice, independent-label protocol and 11 December Space Intelligence implementation report.

The builder creates section-aware chunks with a maximum passage size of 1,700 characters, document-level Git blob SHA-1 provenance, evidence-class metadata, target scope and extracted related URLs. It has a deterministic `--check` mode. The generated `data/science_library/supplemental_index.json` is intentionally not committed as a large generated source artifact; the Pages workflow regenerates it and publishes it with the site.

## Evaluation-spec source-coverage audit

The 15-case evaluation specification declares **17 expected Markdown source references**. All **17 / 17** are represented in the combined 19-document catalogue, and every evaluation case has at least one expected Markdown source represented.

This is a document-presence / source-catalogue coverage check. It is **not**:

- BM25 top-`k` retrieval recall or ranking quality;
- proof that a retrieved passage supports a generated claim;
- a scored run of the 15 evaluation prompts;
- answer accuracy, scientific validity, independent reviewer agreement or AGI evidence.

The validator now fails CI when an expected Markdown source is missing from the combined primary-plus-supplemental source catalogue. JSON datasets, API responses, code and other non-Markdown sources are not mislabeled as Markdown passages; they remain subject to their own structured-data and provenance checks.

## Runtime and deployment boundary

The Pages workflow builds and packages the supplemental index, and the latest production Pages release completed successfully. The dated reviewer-status passage adds one chunk, so the published corpus contains 19 documents / 355 passages. The Cloudflare Worker source contains a backward-compatible optional fetch/merge for the supplemental index. However, the GitHub Actions Cloudflare deployment step was skipped because the required `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` repository secrets were not configured. Therefore, the static Pages artifact is confirmed published, but a new production Worker rollout and live runtime use of all 355 passages are **not** claimed.

Hosted LLM inference remains inactive. No vector index, embeddings, reranker, live LLM benchmark or model-answer evaluation was added by this change.

## Independent-review source status added

The supplemental reviewer guide now includes a dated, standalone status passage stating that the 96 blinded terrain-morphology cases and 41 ATFA site-track cases are prepared review packets only; zero external reviewer decisions, zero independent binary labels and zero adjudicated outcomes have been received. It also explains that the data-handling notice is incomplete and owner-controlled fields must be completed before identifiable invitations or returns. The same status is reflected in the notice template and independent-label protocol.

This is a source-local retrieval improvement only. It does not represent reviewer contact, consent, review completion or labels. The owner-controlled notice gate remains closed.

## Next validation gates

1. Configure Cloudflare deployment credentials through GitHub Actions secrets, then deploy and smoke-test the Worker's optional supplement fetch.
2. Run retrieval diagnostics on all 15 questions using the exact production BM25 implementation; record recall@1/3/5, expected-source rank, no-hit rate and per-target breakdown.
3. Independently inspect whether each retrieved passage actually supports the expected claim, including limitations and source revision.
4. Execute the 15-case answer benchmark only after hosted inference is intentionally enabled; score citations, tool use, unsupported claims and abstention with qualified human review.
5. Keep lexical BM25 as the baseline. Add vector search or reranking only if an evaluation demonstrates a material improvement without degrading provenance or abstention.

**Interpretation:** the 12 December work closes expected-Markdown-source presence and improves the measured raw retrieval baseline. It does not close answer evaluation, independent-science-review, field-observation or hosted-inference gates.
