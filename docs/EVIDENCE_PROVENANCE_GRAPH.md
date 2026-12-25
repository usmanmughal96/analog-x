# ANALOG-X Evidence Provenance Graph

**Status:** source-registry-to-artifact graph implemented; scientific claim relationships are deliberately out of scope for this first version.

## What the graph represents

## December 2026 external-reference update

The registry now includes the established five-release USGS aeolian field-reference bundle, **six USAP-DC McMurdo/Taylor Valley datasets** with metadata verified but raw payloads not ingested, two additional 2026 USGS aeolian metadata references, the NASA PDS MEDA calibrated-collection catalogue pipeline (metadata-only; no sensor rows decoded), and a 2 m/pixel LROC NAC Shackleton DTM product whose metadata is verified but raster remains unprocessed. The [external ground-reference register](EXTERNAL_GROUND_REFERENCE_DATA.md) records DOI, license, file listing, sampling support and the limits of each item. These external references do not create ANALOG-X Pakistan site observations or returned reviewer decisions.


`data/provenance/evidence_graph.json` contains:
- **63 source nodes** from `data/source_registry.json`
- **116 unique artifact nodes**
- **168 `declares_artifact` edges**
- Git object type and SHA-1 for each artifact path
- Descendant file counts for directory artifacts
- Source provider, evidence state, coverage, resolution, source URL, identifier and limitations

The source registry contains evidence states that remain explicit: processed, browse-only, metadata-only, reference-only, partially processed, planned, unavailable, withheld pending QA and field/reviewer maturity states.

## Relationship semantics

The only edge type is:

`source → artifact  [declares_artifact]`

It means that a source-registry record explicitly lists a repository path as one of its artifacts. It does **not** mean:
- the artifact independently validates the source,
- the artifact proves a candidate is a planetary analogue,
- two datasets are scientifically independent,
- a claim is supported or contradicted,
- the data have passed independent expert or field validation.

The current graph has **116 / 116 present artifact paths**, zero missing paths, zero claim nodes and zero inferred `supports` or `contradicts` relationships. These counts reflect repository traceability, not scientific claim validation. Those require a separately reviewed claim register with exact evidence spans and method/version provenance.

## Reproducibility

Build or verify the graph from a clean repository checkout:

```bash
python scripts/build_evidence_provenance_graph.py
python scripts/build_evidence_provenance_graph.py --check
```

When source or artifact files have changed, stage those inputs first with git add before building the graph. The builder resolves all paths against one Git index tree snapshot, so the output fingerprints the exact staged files that will be committed with it rather than the previous HEAD. Dynamic refresh workflows must stage refreshed outputs, rebuild the graph, then stage the graph itself. This avoids a stale provenance graph when a scheduled job updates a registered artifact and the graph in the same commit. File paths point to blob objects; directory paths point to tree objects and record a descendant file count. The recorded SHA-1 is a Git object identifier, not a SHA-256 checksum of the raster or scientific measurement payload.

The builder fails on:
- duplicate or missing source IDs,
- source states absent from the registry's evidence-state dictionary,
- malformed artifact paths,
- unexpected Git object types,
- broken graph edges.

## Registry consistency finding

The audit found four source records using `partially_processed` without a corresponding definition in the registry's evidence-state dictionary. The registry now defines it as a bounded, retrieved/decoded subset whose coverage and completeness remain explicitly partial. The definition does not mean the full provider source was processed. It is used for the global shortlist land-cover enrichment and the bounded SUPARCO EMIS, GeoForestry and Geo-Waterways integrations.

The USGS aeolian reference bundle also listed a retired PAAD artifact filename. Its registry now points to the checked-in `paad_reference_inventory.json` and `paad_candidate_proximity_audit.json` reports. Directory paths are normalized without discarding their declared artifact semantics.

## Future extension gate

A later claim graph should require a reviewed claim record with:
- stable claim ID and exact text,
- claim type (measurement, derived result, hypothesis, inference or operational recommendation),
- target body, process and spatial/temporal scope,
- linked evidence passages with hashes and exact sections/record IDs,
- explicit `supports`, `contradicts` or `contextualizes` decisions,
- reviewer/author provenance and review date,
- unresolved-conflict status and supersession/version history.

Do not create those edges by keyword similarity or LLM inference alone. RAG retrieval is a discovery aid, not a claim adjudicator.
