# Science Library retrieval audit — 12 December 2026

## Executive result

The published Pages corpus contains 19 versioned Markdown documents and 353 passages: the original primary index (8 documents / 166 passages) plus the supplemental index (11 documents / 187 passages). A deterministic offline audit used the evaluation specification's 15 questions and its 17 expected Markdown source references.

All 17 expected Markdown references are present in the catalogue (100% document-presence coverage). However, presence is not retrieval. With the current BM25 ranking logic mirrored from `agent-worker/index.js`, only **12 of 17 expected source references (70.6%)** appear among the top five passages.

| Ranked passage cutoff | Expected Markdown sources retrieved | Micro recall | Cases with every expected Markdown source retrieved |
|---:|---:|---:|---:|
| Top 1 | 6 / 17 | 35.3% | 6 / 15 |
| Top 3 | 11 / 17 | 64.7% | 11 / 15 |
| Top 5 | 12 / 17 | 70.6% | 12 / 15 |
| Top 10 | 14 / 17 | 82.4% | 14 / 15 |

Macro-average case recall is 0.40, 0.7333, 0.80 and 0.9333 at the respective cutoffs. The @10 result is an offline extension of the same scoring function for diagnosis: the Worker tool itself is capped at five results.

## Cases that need retrieval work

| Case | Expected source position / issue | Diagnosis |
|---|---|---|
| MOON-DIVINER-001 | Lunar evidence-plan document ranks 6th | The source is present, but the current top-five passage window excludes it. |
| GLOBAL-001 | README ranks 7th | The global discovery guide ranks ahead of the README; the expected README source is present just outside top five. |
| REVIEW-001 | All three expected reviewer documents are absent from the top ten (and from the inspected top twenty) | General validation-gap and sprint documents dominate the query. Reviewer-specific source material is not surfaced by the current lexical query. |

The other 12 cases retrieve all their expected Markdown documents in the top five. This does not establish that the returned passage semantically supports the answer; it measures source-document presence within the ranked passage list only.

## Reproducibility

The audit is produced by `scripts/evaluate_science_library_retrieval.py` during the Pages workflow, after both primary and supplemental indexes are generated. It records the corpus size, evaluation specification revision, per-case expected-source ranks, top-ten passage identifiers, and recall at 1/3/5/10.

The scorer mirrors the Worker tokenizer, stop-word set, BM25 parameters (`k1=1.2`, `b=0.75`), title-term boost (1.5), exact-query bonus (2.0), target-scope filtering and deterministic chunk-ID tie-break. The audit tests check important Worker scoring constants to reduce implementation drift. Top-ten reporting intentionally extends beyond the Worker's five-result API cap.

The generated report is published in the Pages artifact at:

`data/ai/science_library_retrieval_baseline_2026-12-12.json`

## Exploratory source-diversity candidate

A non-deployed ranking selector was tested against the same 15-case specification: scan the full BM25 ranking and keep the highest-ranked passage from each distinct source document until five sources are selected. It does not change the BM25 scores; it changes which passages occupy the five slots.

| Selector | Expected sources in top five | Micro source recall | Cases with every expected source |
|---|---:|---:|---:|
| Current raw BM25 baseline | 12 / 17 | 70.6% | 12 / 15 |
| One passage per source document | **14 / 17** | **82.4%** | **14 / 15** |

The candidate brings the expected lunar evidence-plan source into the five-result set for `MOON-DIVINER-001` and brings the README into the five-result set for `GLOBAL-001`. It still retrieves **0 / 3** expected sources for `REVIEW-001`; the reviewer-specific documents remain below the candidate's selected five.

This is an encouraging but **exploratory same-spec result**, not an independent validation. The source selector was inspected on the same 15 cases used to report the baseline, and it could overfit their query/source pattern. It is not enabled in the Worker and is not represented as a production improvement. Before deployment, test on independently authored held-out reviewer questions, measure evidence precision and semantic claim support, and check no-hit/abstention behaviour. Also verify that source diversity does not suppress multiple complementary passages when one document genuinely contains the needed evidence.

The Pages JSON report stores the experimental candidate and per-case outcomes separately from the deployed BM25 baseline, so the two results cannot be confused.

## What this result does not say

This report does **not** measure:

- model-answer accuracy or quality (the 15-case evaluation remains unscored);
- semantic citation support or whether the cited passage entails a particular claim;
- scientific evidence strength, independent expert agreement or analog validity;
- retrieval of non-Markdown sources such as JSON data, APIs or code;
- live production Worker behavior with the new supplemental index.

The Cloudflare Worker source supports an optional supplemental-index merge, but its production deployment remains gated on the `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` Actions secrets. The Pages bundle is published; the new 353-passage runtime path must not be described as deployed until the Worker is actually released and smoke-tested.

## Next retrieval improvements

1. Inspect and revise the REVIEW-001 expected-source mapping and query terms with a domain reviewer; do not change benchmark expectations merely to improve a score.
2. Evaluate source-aware diversification so multiple passages from one broad gap-register document do not crowd out reviewer-specific material.
3. Test lightweight query normalization and domain synonym expansion (for example, blind/blinded and reviewer/reviewers) against a held-out question set. Do not tune exclusively on these 15 cases.
4. Preserve a separate source-span/claim-support review stage. URL membership and BM25 rank remain insufficient for scientific validation.
5. Keep BM25 as the baseline. Add embeddings, vector search or a reranker only after a controlled comparison shows measured improvement on held-out questions without harming abstention and provenance.

**Interpretation:** the index now has complete expected-Markdown source presence, but retrieval remains imperfect. This is a measurable baseline for the next RAG iteration—not a claim of validated scientific intelligence.
