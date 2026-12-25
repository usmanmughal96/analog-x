# NASA HLS v2.0 temporal inventory for Pakistan research windows

**Current evidence state: metadata-only acquisition discovery.** No reflectance imagery or QA raster has been processed by this inventory.

## Why HLS

NASA Harmonized Landsat Sentinel-2 (HLS) v2.0 provides stackable 30 m L30 (Landsat 8/9) and S30 (Sentinel-2) surface-reflectance products. NASA exposes the collections through CMR and CMR-STAC for scripted spatiotemporal discovery. The pipeline tries CMR-STAC first using 50 items per page and at most 60 pages per site; if the provider is unavailable or a response exceeds the 20 MB safety cap, it falls back to the documented CMR granule-search REST endpoint with collection entry IDs HLSL30_2.0 and HLSS30_2.0, using 500 records per page and the same bounded pagination policy. See the NASA HLS data access page at https://hls.gsfc.nasa.gov/data-access-and-tools/ and the NASA CMR-STAC discovery guide at https://nasa-openscapes.github.io/earthdata-cloud-cookbook/external/data_discovery_cmr-stac_api.html. The current LP DAAC collection identifiers are HLSL30_2.0 and HLSS30_2.0.

## Search design

The workflow queries HLSL30_2.0 and HLSS30_2.0 for four Pakistan research-window reference coordinates: Koh-i-Sultan / Chagai, Chagai small playas near Nok Kundi, Hamun-i-Mashkel playa, and Hispar Glacier / Karakoram.

It uses a small 0.05-degree buffer around each published reference coordinate, not a surveyed site polygon. The query window is 1 January 2018 through 24 December 2026. Each record keeps the CMR item/granule identifier, acquisition date, collection, platform where supplied, tile identifier if available, scene-level cloud-cover property, item URL and available asset keys. The report records whether STAC or the CMR REST fallback supplied each site's catalogue result.

## Quality and interpretation boundaries

- Scene-level cloud cover is only a quick metadata indicator; it is not a pixel-level cloud/shadow mask. Use the HLS QA/Fmask band before computing indices.
- L30 and S30 use the HLS harmonization workflow but remain separate source collections and platforms. Preserve acquisition date, platform, tile and processing metadata.
- The inventory does not download reflectance, QA/Fmask, elevation or ancillary rasters; it calculates no NDSI, NDVI, BSI, mineral index or spectral signature.
- The four search buffers are around reference coordinates, not field boundaries. They do not prove ground condition, ownership, access or field safety.
- HLS product access may require Earthdata Login credentials. This workflow only searches public CMR-STAC metadata and does not bypass authentication or download protected assets.

## Four-season acquisition candidate sets

The inventory now derives a **metadata-only four-season candidate set** for each reference window. It groups scene records by season-year, MGRS tile and HLS collection; December is assigned to the following DJF season-year so the winter group spans December–February. Within each group it selects the lowest scene-level cloud-cover record for DJF, MAM, JJA and SON, then ranks groups by the number of seasons below the 20% scene-cloud threshold, four-season coverage and mean scene-level cloud cover.

The resulting four scene IDs per site are **retrieval candidates only**. A candidate set can be seasonally complete while one season still has high scene-level cloud metadata. This is intentionally reported as a partial/cloud-limited candidate set rather than silently accepted. Scene-level cloud is not a pixel-level Fmask/QA result, and the selected records are not yet image chips.

The 30 m bands and Fmask/QA must still be retrieved through authorised Earthdata access, co-registered on a consistent tile/grid, and inspected for cloud, shadow, snow, missing pixels, processing version and sensor differences. Only then can these be called a four-frame temporal stack or considered as model inputs. The HLS inventory does not currently run JEPA or Prithvi.

## Next processing gate

Select a seasonally balanced and sensor-balanced subset of acquisitions. Then retrieve cloud-optimised bands through an authorised Earthdata workflow, mask clouds/shadows/snow/invalid pixels with HLS QA/Fmask, harmonize to a fixed 30 m grid, preserve all missingness and produce chips with acquisition/processing provenance. Freeze a geographic-temporal holdout before any JEPA or Prithvi model training/inference. A random pixel split is not a valid spatial-temporal generalization test.

## Citation\n\nJu, J. et al. (2025). *The Harmonized Landsat and Sentinel-2 Version 2.0 Surface Reflectance Dataset.* Remote Sensing of Environment, 324, 114723. https://doi.org/10.1016/j.rse.2025.114723. See NASA's HLS [documents and citation guidance](https://hls.gsfc.nasa.gov/documents/).\n\n## Reproduction

Run the HLS temporal-inventory unit tests, then run the discovery script from the repository root. The generated report is data/pakistan/hls_temporal_inventory.json. The source remains registered as metadata_only until raster payloads are actually acquired and processed.
