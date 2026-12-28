# NASA HLS v2.0 temporal inventory for Pakistan research windows

**Evidence state: metadata inventory plus a committed bounded pixel pilot.** The inventory itself remains catalogue metadata. The separate 16-chip HLS pixel sample, Fmask QA and quality-screened spectral-index summary are committed on `main`; the source-to-artifact provenance graph records 67 sources and 140 present artifacts with zero missing artifact paths.

## Multi-year metadata candidate slate (added 29 December 2026)

A separate fixed-support acquisition design now selects **108 site-season slots** across Koh-i-Sultan, Chagai small playas and Hamun-i-Mashkel (2018–2026 × DJF/MAM/JJA/SON). Those slots map to **83 unique HLS granules**, with 25 granules shared across the Chagai and Hamun windows because one source acquisition covers both. Each site keeps one MGRS tile and one HLS collection throughout the nine-year period; all selected slot records are below 20% scene-cloud metadata.

This remains a metadata-only plan. The 83 unique granules have not been retrieved or Fmask-decoded as part of this new design. It is distinct from the 16-chip 2026 pixel pilot below; do not describe the 108 slots as 108 independent scenes or as a completed multiyear pixel time series.

- Machine-readable scene/slot list and shared-granule map: [hls_multiyear_sampling_plan.json](../data/pakistan/hls_multiyear_sampling_plan.json)
- Selection logic and offline tests: [build_hls_temporal_sampling_plan.py](../scripts/build_hls_temporal_sampling_plan.py) · [test_hls_temporal_sampling_plan.py](../tests/test_hls_temporal_sampling_plan.py)
- Process and measurement comparability: [Temporal evidence + process transferability](TEMPORAL_EVIDENCE_AND_PROCESS_TRANSFERABILITY.md)

## Separate bounded pixel-processing pilot (retrieved 25 December 2026)

The metadata inventory and the pixel pilot are different evidence products. The inventory remains metadata-only; the separate pilot retrieved 16 unique HLS scenes, each as a 128 x 128 chip with six common reflectance bands and an Fmask raster. At 30 m pixels, each chip covers about 3.84 x 3.84 km around a representative coordinate.

| Measure | Pilot result |
|---|---:|
| Unique scene chips | 16 / 16 |
| Pakistan reference windows | 4 |
| Reflectance bands | 6 (blue, green, red, NIR, SWIR1, SWIR2) |
| Reflectance-band pixel values | 1,572,864 |
| Fmask pixels decoded | 262,144 |
| Same-site/tile/collection/season mirror substitutions | 5 (all logged) |
| JEPA / Prithvi inference | 0 |

A preliminary pixel-QA inspection finds strong site/season variation. The table reports the percentage of pixels flagged high-aerosol and the number of seasonal chips with at least 4,096 accepted pixels in one or more descriptive indices. The 4,096-pixel gate is 25% of a 128 x 128 chip; it is a conservative reporting convention for this pilot, not a validated scientific threshold.

| Reference window | DJF high aerosol | MAM | JJA | SON | Chips meeting at least one 25% index-coverage gate |
|---|---:|---:|---:|---:|---:|
| Koh-i-Sultan / Chagai | 0.0% | 0.04% | 0.0% | 0.05% | 4 / 4 |
| Chagai small playas | 0.0% | 37.14% | 17.10% | 2.23% | 4 / 4 |
| Hamun-i-Mashkel | 2.51% | 95.00% | 60.35% | 95.80% | 2 / 4 |
| Hispar Glacier | 97.32% | 86.88% | 92.91% | 90.49% | 0 / 4 |


### Quality-screened spectral-index results

The reproducible companion report computes per-scene median and interquartile ranges for NDVI, BSI, NDWI and NDSI. The table below shows the **range of per-scene medians across scenes that pass the 4,096-valid-pixel gate for that index**. It is not a pooled site statistic, an annual seasonal trend, a ranking or a site classification.

| Pakistan reference window | High-aerosol share across four scenes | Scenes with at least one index passing the gate | NDVI median range | BSI median range |
|---|---:|---:|---:|---:|
| Koh-i-Sultan / Chagai | 0.00–0.05% | 4 / 4 | 0.0545–0.0600 | 0.1515–0.1687 |
| Chagai small playas | 0.00–37.14% | 4 / 4 | 0.0464–0.0595 | 0.1365–0.1648 |
| Hamun-i-Mashkel | 2.51–95.80% | 2 / 4 | 0.0548–0.0663 | 0.1436–0.1590 |
| Hispar Glacier | 86.88–97.32% | 0 / 4 | Not interpretable | Not interpretable |

High-aerosol pixels are excluded from the primary index masks. A scene can still pass the gate even when its aerosol burden is non-zero; the eligible scenes are not automatically "clean" or free from atmospheric-correction uncertainty. NDWI and NDSI (including separate Fmask water and snow/ice subsets) are retained in the machine-readable report. All four indices are descriptive spectral proxies only; they do not identify minerals, soil chemistry, brines, subsurface ice or planetary equivalence. The 4,096-pixel gate is a reporting convention for this pilot, not an externally validated threshold.

High-aerosol pixels are excluded from the primary NDVI, NDWI, NDSI and BSI summaries in the companion analysis. Low valid-pixel scenes remain represented but are explicitly marked insufficient for descriptive screening. Snow/ice and water remain separate masks; they are not silently treated as bare land.

This is not a representative multi-year time series: it is one frame per season for one season-year, with five logged mirror substitutions. The chips are coordinate-centred rather than surveyed field polygons. NDVI, NDWI, NDSI and BSI are spectral indices only; they do not establish mineralogy, soil chemistry, brine, subsurface ice or planetary analogy. No analogue score is changed by these indices.

The workflow stages the NPZ, manifest, spectral summary and registry in Git's index before rebuilding the evidence-provenance graph. This ordering matters because the graph builder fingerprints the index; generated files left unstaged would otherwise appear as missing artifacts. The 28 December 2026 run passed all HLS retrieval, QA, spectral-index, provenance and readiness steps; the three pixel outputs were uploaded as a bounded CI artifact and committed to `main`.

## Why HLS

NASA Harmonized Landsat Sentinel-2 (HLS) v2.0 provides stackable 30 m L30 (Landsat 8/9) and S30 (Sentinel-2) surface-reflectance products. NASA exposes the collections through CMR and CMR-STAC for scripted spatiotemporal discovery. The pipeline tries CMR-STAC first using 50 items per page and at most 60 pages per site; if the provider is unavailable or a response exceeds the 20 MB safety cap, it falls back to the documented CMR granule-search REST endpoint with collection entry IDs HLSL30_2.0 and HLSS30_2.0, using 500 records per page and the same bounded pagination policy. See the NASA HLS data access page at https://hls.gsfc.nasa.gov/data-access-and-tools/ and the NASA CMR-STAC discovery guide at https://nasa-openscapes.github.io/earthdata-cloud-cookbook/external/data_discovery_cmr-stac_api.html. The current LP DAAC collection identifiers are HLSL30_2.0 and HLSS30_2.0.

## Search design

The workflow queries HLSL30_2.0 and HLSS30_2.0 for four Pakistan research-window reference coordinates: Koh-i-Sultan / Chagai, Chagai small playas near Nok Kundi, Hamun-i-Mashkel playa, and Hispar Glacier / Karakoram.

It uses a small 0.05-degree buffer around each published reference coordinate, not a surveyed site polygon. The query window is 1 January 2018 through 24 December 2026. Each record keeps the CMR item/granule identifier, acquisition date, collection, platform where supplied, tile identifier if available, scene-level cloud-cover property, item URL and available asset keys. The report records whether STAC or the CMR REST fallback supplied each site's catalogue result.

## Quality and interpretation boundaries

- Scene-level cloud cover is only a quick metadata indicator; it is not a pixel-level cloud/shadow mask. Use the HLS QA/Fmask band before computing indices.
- HLS v2.0 Fmask bits: bit 0 reserved; bit 1 cloud; bit 2 cloud/shadow adjacency; bit 3 cloud shadow; bit 4 snow/ice; bit 5 water; bits 6–7 aerosol level (`00` climatology, `10` low, `01` medium, `11` high). Decode each flag independently because QA bits can overlap after resampling.
- L30 and S30 use the HLS harmonization workflow but remain separate source collections and platforms. Preserve acquisition date, platform, tile and processing metadata.
- The inventory script does not download reflectance or QA/Fmask rasters and calculates no spectral indices. The separate bounded chip pilot described above is the only pixel-processing product currently associated with this four-window HLS effort.
- The four search buffers are around reference coordinates, not field boundaries. They do not prove ground condition, ownership, access or field safety.
- HLS product access may require Earthdata Login credentials. This workflow only searches public CMR-STAC metadata and does not bypass authentication or download protected assets.

## Four-season acquisition candidate sets

The inventory now derives a **metadata-only four-season candidate set** for each reference window. It groups scene records by season-year, MGRS tile and HLS collection; December is assigned to the following DJF season-year so the winter group spans December–February. Within each group it selects the lowest scene-level cloud-cover record for DJF, MAM, JJA and SON, then ranks groups by the number of seasons below the 20% scene-cloud threshold, four-season coverage, the most recent complete season-year, and mean scene-level cloud cover.

The resulting four scene IDs per site are **retrieval candidates only**. A candidate set can be seasonally complete while one season still has high scene-level cloud metadata. This is intentionally reported as a partial/cloud-limited candidate set rather than silently accepted. Scene-level cloud is not a pixel-level Fmask/QA result, and the selected records are not yet image chips.

The bounded pilot has retrieved 30 m bands and Fmask/QA from the Planetary Computer mirror on a consistent per-chip grid. Its QA summary remains uneven across sites, and it is not a representative long-term sequence. A four-frame Prithvi-compatible model input still requires a verified temporal/spatial contract, the pinned model preprocessing and evaluation gates; no JEPA or Prithvi inference has run.

## Current four-site seasonal candidate result (25 December 2026)

The committed inventory contains **16 seasonal candidate slots and 16 distinct HLS granule IDs** for season-year 2026. Each site has four selected dates from one MGRS tile and one collection. The table reports the selected scene-level cloud-cover property; it is not the pixel-level cloud fraction after applying Fmask.

| Reference window | MGRS tile | Collection | DJF | MAM | JJA | SON | Under 20% |
|---|---|---|---|---|---|---|---:|
| Koh-i-Sultan / Chagai | T41RMN | HLSL30_2.0 | 22 Dec 2025 · 0% | 4 Mar 2026 · 0% | 8 Jun 2026 · 0% | 4 Sep 2026 · 0% | 4/4 |
| Chagai small playas | T41RMM | HLSS30_2.0 | 2 Dec 2025 · 0% | 21 May 2026 · 0% | 2 Jun 2026 · 0% | 3 Sep 2026 · 0% | 4/4 |
| Hamun-i-Mashkel | T41RMM | HLSL30_2.0 | 7 Dec 2025 · 0% | 28 Mar 2026 · 0% | 1 Jun 2026 · 0% | 4 Sep 2026 · 0% | 4/4 |
| Hispar Glacier | T43SEV | HLSS30_2.0 | 12 Dec 2025 · 47% | 29 May 2026 · 19% | 25 Jun 2026 · 0% | 17 Nov 2026 · 0% | 3/4 |

The 16 selected granule IDs are unique across the four sites: there are zero duplicate site slots and zero site pairs reusing selected granules. Chagai small playas and Hamun-i-Mashkel share MGRS tile T41RMM but use different collections (Sentinel-2 S30 versus Landsat L30), so their granules are different. The Hispar DJF scene is retained for completeness but flagged as cloud-limited; it should not be treated as a clean winter frame without pixel-level QA review.

The selected scene IDs, dates, tile/collection keys, asset-key inventories and item URLs are recorded in `data/pakistan/hls_temporal_inventory.json`. This is an acquisition plan only: **no reflectance raster or Fmask pixel was downloaded or decoded**. Do not call these selections a four-frame chip stack or Prithvi input.

## Planetary Computer mirror availability and fallback policy

The NASA CMR inventory is the authoritative discovery record, while the bounded chip pilot retrieves COG assets from the Microsoft Planetary Computer mirror of HLS v2.0. Those catalogues can have different ingestion coverage: a valid NASA CMR granule may not yet be indexed in the mirror.

The processor first requests the 16 predeclared CMR scene IDs. If a requested scene is absent from the mirror, it may select an alternative only from the **same site, MGRS tile, HLS collection and season**. It prefers the same season-year, then lower scene-level cloud metadata, then the nearest acquisition date. It does not silently cross a tile, sensor collection or season.

Every substitution is recorded in the chip manifest with the requested scene ID, selected scene ID, selected date, fallback reason and number of alternatives checked. The source inventory is not rewritten: it remains the original CMR metadata record. If no eligible same-season mirror item is available, the processing job fails closed rather than fabricating a chip or quietly reducing the sample size.

This is an operational asset-availability fallback, not a scientific re-ranking. Scene-level cloud remains metadata only; pixel-level Fmask QA is still required for every retrieved chip. The processor resolves all CLI input/output paths before hashing and writing; the manifest stores repository-relative artifact paths, and the workflow archives the NPZ chip sample plus manifest under a unique run ID before committing verified outputs.

## Next processing gate

Select a seasonally balanced and sensor-balanced subset of acquisitions. Then retrieve cloud-optimised bands through an authorised Earthdata workflow, mask clouds/shadows/snow/invalid pixels with HLS QA/Fmask, harmonize to a fixed 30 m grid, preserve all missingness and produce chips with acquisition/processing provenance. Freeze a geographic-temporal holdout before any JEPA or Prithvi model training/inference. A random pixel split is not a valid spatial-temporal generalization test.

## Citation\n\nJu, J. et al. (2025). *The Harmonized Landsat and Sentinel-2 Version 2.0 Surface Reflectance Dataset.* Remote Sensing of Environment, 324, 114723. https://doi.org/10.1016/j.rse.2025.114723. See NASA's HLS [documents and citation guidance](https://hls.gsfc.nasa.gov/documents/).\n\n## Reproduction

Run the HLS temporal-inventory unit tests, then run the discovery script from the repository root. The generated report is data/pakistan/hls_temporal_inventory.json. The source remains registered as metadata_only until raster payloads are actually acquired and processed.
