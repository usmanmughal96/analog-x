# Science Library retrieval audit — 12 December 2026

## Executive result

The updated Pages corpus contains **19 versioned Markdown documents and 355 passages**: the original primary index (8 documents / 166 passages) plus the supplemental index (11 documents / 189 passages). A deterministic offline audit used the evaluation specification's 15 questions and its 17 expected Markdown source references.

All 17 expected Markdown references are present in the catalogue (100% document-presence coverage). More importantly, source-local reviewer-status documentation now makes the three expected reviewer documents retrievable for `REVIEW-001`. The latest raw BM25 scorer mirror records **15 / 17 expected source references (88.2%) in the top five** and **17 / 17 (100%) in the offline top ten**.

| Ranked passage cutoff | Expected Markdown sources retrieved | Micro recall | Macro case recall | Cases with every expected Markdown source |
|---:|---:|---:|---:|---:|
| Top 1 | 7 / 17 | 41.2% | 0.4222 | 6 / 15 |
| Top 3 | 13 / 17 | 76.5% | 0.7778 | 11 / 15 |
| Top 5 | 15 / 17 | 88.2% | 0.8667 | 13 / 15 |
| Top 10 | 17 / 17 | 100% | 1.0000 | 15 / 15 |

The raw top-five source recall increased from the earlier 12 / 17 (70.6%) baseline after the reviewer guide received a dedicated, dated status passage. The Worker retrieval API itself remains capped at five results; top-ten recall is an offline diagnostic extension of the same scoring function, not a deployed API capability.

## Reviewer status and retrieval improvement

The expected documents for `REVIEW-001` now rank as follows:

| Expected source document | Raw BM25 rank |
|---|---:|
| `docs/INDEPENDENT_REVIEWER_GUIDE.md` | **1** |
| `docs/INDEPENDENT_LABEL_VALIDATION_PROTOCOL.md` | **2** |
| `docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md` | **5** |

All three expected sources are now within the five-result window. This improvement came from adding a concise, dated status passage to the reviewer guide and reinforcing the same factual state in the notice template and label-validation protocol; the BM25 scoring parameters and live Worker ranking policy were not changed.

The status text distinguishes prepared packets from returned evidence: **96 blinded terrain-morphology cases and 41 ATFA site-track cases are prepared review packets only; zero external reviewer decisions, zero independent binary labels and zero adjudicated outcomes have been received.** The reviewer data-handling notice is still incomplete. Identifiable reviewer invitations or returns remain gated until the owner-controlled custodian, private contact route, authorized archive-access roles and retention/deletion details are completed and the finished notice is supplied.

The two remaining raw top-five source misses are:

| Case | Expected source position / issue | Diagnosis |
|---|---|---|
| `MOON-DIVINER-001` | Lunar evidence-plan document ranks 6th | The source is present but remains just outside the Worker's top-five passage limit. |
| `GLOBAL-001` | README ranks 7th | The global discovery material ranks ahead of the README; the expected source appears outside the top five. |

This result does **not** imply that external review has occurred, that a reviewer was contacted, or that the review packets contain independent labels.

## Reproducibility

The audit is produced by `scripts/evaluate_science_library_retrieval.py` during the Pages workflow, after both primary and supplemental indexes are generated. It records the corpus size, evaluation specification revision, per-case expected-source ranks, top-ten passage identifiers, and recall at 1/3/5/10.

The scorer mirrors the Worker tokenizer, stop-word set, BM25 parameters (`k1=1.2`, `b=0.75`), title-term boost (1.5), exact-query bonus (2.0), target-scope filtering and deterministic chunk-ID tie-break. The audit tests check important Worker scoring constants to reduce implementation drift. Top-ten reporting intentionally extends beyond the Worker's five-result API cap.

The generated report is published in the Pages artifact at:

`data/ai/science_library_retrieval_baseline_2026-12-12.json`

## Experimental source-diversity candidate

A separate, non-deployed ranking selector scans the full BM25 ranking and keeps the highest-ranked passage from each distinct source document until five sources are selected. It does not change BM25 scores; it changes which passages occupy the five slots.

| Selector | Expected sources in top five | Micro source recall | Cases with every expected source |
|---|---:|---:|---:|
| Current raw BM25 baseline | 15 / 17 | 88.2% | 13 / 15 |
| One passage per source document | **17 / 17** | **100%** | **15 / 15** |

The selector now retrieves all three expected reviewer sources and brings the Diviner and global README sources into its five distinct-source slots. This is still an **exploratory same-spec result**, not independent validation: it is tested against the same 15 questions used to observe it and may overfit their source/query patterns. It is not enabled in the Worker and is not a production ranking change. Before considering deployment, test on independently authored held-out reviewer questions, measure evidence precision and semantic claim support, and check no-hit/abstention behaviour. Also verify that source diversity does not suppress complementary passages when one document genuinely contains the needed evidence.

The Pages JSON report stores the experimental candidate and per-case outcomes separately from the raw BM25 baseline so the two results cannot be confused.

## What this result does not say

This report does **not** measure:

- model-answer accuracy or quality (the 15-case evaluation remains unscored);
- semantic citation support or whether the cited passage entails a generated claim;
- scientific evidence strength, independent expert agreement or analog validity;
- retrieval of non-Markdown sources such as JSON data, APIs or code;
- live production Worker behaviour with the new supplemental index.

The Cloudflare Worker source supports an optional supplemental-index merge, but its production deployment remains gated on the `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` Actions secrets. The Pages bundle is published; the new 355-passage corpus must not be described as live production Worker retrieval until the Worker is actually released and smoke-tested.

## Next retrieval improvements

1. Obtain independently authored held-out questions from qualified reviewers; keep benchmark expectations fixed and do not tune only on these 15 cases.
2. Inspect whether each retrieved passage semantically supports the expected claim, including source revisions and limitations.
3. Validate the one-passage-per-source selector on the held-out set before any production ranking change; measure evidence precision, no-hit/abstention behaviour and whether complementary passages are lost.
4. Preserve a separate source-span/claim-support review stage. URL membership and BM25 rank remain insufficient for scientific validation.
5. Keep BM25 as the baseline. Add embeddings, vector search or a reranker only after a controlled held-out comparison shows measured improvement without harming provenance or abstention.

**Interpretation:** expected Markdown source presence is complete, raw top-five retrieval is improved to 88.2%, and all expected documents appear in the offline top ten. The source-diversity candidate reaches 100% top-five source recall on the same specification but is not held-out validated or deployed. None of these retrieval metrics establishes answer accuracy or scientific validation.
