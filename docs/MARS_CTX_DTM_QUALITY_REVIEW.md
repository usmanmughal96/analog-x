# Nili Patera controlled CTX DTM quality review

**Reviewed:** 30 November 2026  
**Status:** Two co-located CTX DTM COGs were window-read and compared with observed MOLA cells; both selected products are flagged for provider-QA review. They are not accepted as absolute-elevation products by ANALOG-X.

## Why this review exists

The USGS Astrogeology controlled CTX DTM collection exposes DTM COGs, the provider's `qa_metrics.txt`, an intersection-error raster and the MOLA shot/control CSV. The USGS documentation says these DTMs are controlled to MOLA ground shots and that the QA file reports maximum, minimum, mean, median and standard deviation of final CTX–MOLA differences. USGS describes differences of a few metres as good agreement; mean, median or standard-deviation values of many tens to hundreds of metres may indicate disagreement or large-scale DTM quality issues.

Sources:
- USGS Astrogeology, [Mars ASP Generated CTX DTMs and Orthoimages](https://stac.astrogeology.usgs.gov/docs/data/mars/ctxdtms/).
- PDS Geosciences Node, [MGS MOLA MEGDRs](https://pds-geosciences.wustl.edu/missions/mgs/megdr.html).
- PDS MOLA 64 ppd topography archive and label: [MEGDR 64 ppd](https://pds-geosciences.wustl.edu/mgs/mgs-m-mola-5-megdr-l3-v1/mgsl_300x/meg064/).

The MOLA MEGDR product is a gridded topographic product derived by binning altimetry observations; the 64 pixels/degree release includes topography and observation-count maps. The PDS label further specifies that each 64 ppd topography cell is the **median observed topography** within a 0.015625° × 0.015625° area; where no observations lie within a cell, an interpolated value is supplied. ANALOG-X excludes zero-count cells, but the retained observed cells are still MOLA medians, while the CTX surface is area-averaged into those grid cells. These are different spatial summaries and must not be described as a like-for-like area-mean comparison. The label says the product uses the IAU2000 reference system and GMM3 areoid (degree/order 50), and describes topography as planetary radius minus the areoid radius. See the [MOLA topography PDS label](https://pds-geosciences.wustl.edu/mgs/mgs-m-mola-5-megdr-l3-v1/mgsl_300x/meg064/megt90n000gb.lbl).

The remote CTX COGs report an `IAU_2015:49910` source CRS and a `GEOID=mola` raster tag. The repository has not yet demonstrated that all horizontal frame and vertical reference details are fully equivalent to the MOLA MEGDR label's IAU2000/GMM3 declaration. This is a review item, not an identified cause of the observed offset.

The comparison below uses only MOLA cells with positive observation counts and valid CTX support. It is not a direct independent ground survey.

## Catalogue coverage and processed products

The complete paginated USGS collection search returned **10 DTM items intersecting the original Nili Patera MOLA AOI**, plus **3 additional items in the wider regional search**. Provider QA text was retrieved for all ten original-AOI items.

Two products with at least 50% catalogue bounding-box overlap and the smallest absolute published mean difference were read remotely using bounded GDAL `/vsicurl` COG reads. Full source rasters were not downloaded or committed.

| Product | Catalogue bbox overlap | CTX support | CTX cells valid on MOLA grid | Paired observed MOLA cells | Paired coverage of observed MOLA cells |
|---|---:|---:|---:|---:|---:|
| `B22_018039_1890_XN_09N292W__B21_017762_1891_XN_09N292W` | 57.84% | ~20.03 m posting | 398 / 1,122 (35.47%) | 255 | 44.97% |
| `G04_019740_1890_XN_09N293W__G04_019595_1890_XN_09N292W` | 97.34% | ~20.03 m posting | 843 / 1,122 (75.13%) | 431 | 76.01% |

The MOLA AOI itself has sparse observed-cell coverage. Pairing further reduces usable support, so the two products do not provide a dense 20 m verification of the region; the comparison is aggregated to the coarser MOLA 64 ppd grid.

## Provider QA findings

| Product | Provider mean CTX–MOLA difference | Provider median | Provider standard deviation | ANALOG-X screen |
|---|---:|---:|---:|---|
| B22… | +122.521 m | +123.427 m | 9.465 m | Large difference; review required |
| G04… | +124.617 m | +125.253 m | 12.785 m | Large difference; review required |

All ten original-AOI products have large absolute mean/median differences under the qualitative USGS guidance. The two selected products also exceed the project's 50 m triage flag.

**The 50 m flag is an ANALOG-X screening rule only. It is not an official USGS acceptance threshold.** It is deliberately a review flag, not an automatic deletion or a claimed product rejection. Absence of the flag is not a quality pass.

The raster-level paired comparison independently reproduces the same concern at matched MOLA-grid support:

| Product | Paired-cell count | DTM − MOLA bias | MAE | RMSE | Pearson r |
|---|---:|---:|---:|---:|---:|
| B22… | 255 | +122.377 m | 122.377 m | 122.889 m | 0.9953 |
| G04… | 431 | +126.257 m | 126.257 m | 127.307 m | 0.9892 |

High correlation here means the broad spatial patterns co-vary. It does **not** resolve the large absolute vertical offset and must not be presented as a vertical-quality pass.

The two products differ from each other by only 1.889 m mean, 6.915 m MAE and 9.296 m RMSE on 255 common observed MOLA cells. However, both products are controlled using MOLA; their agreement is not independent validation and cannot override the provider's large CTX–MOLA QA differences.

### Spatial-block bias diagnostic

The processing pipeline now divides the original 33 × 34 MOLA AOI grid into a deterministic 3 × 3 set of row/column blocks. Within each block it summarizes CTX area-mean minus positive-count MOLA-cell differences only where the original paired mask is valid. Each block reports its row/column index, paired-cell count, local paired coverage, mean bias, median difference, MAE, RMSE and within-block standard deviation. Blocks with fewer than five paired cells are retained as explicitly withheld and receive no imputed statistics.

This diagnostic is intended to determine whether the observed ~122–126 m positive difference is spatially uniform or varies across the original comparison window. A block-wise pattern may help prioritize checks of registration, product datum, control-shot distribution, local relief or epoch differences; it does not establish which factor caused the offset. The within-block standard deviation is not a measurement uncertainty, and the block bias is not a proposed correction.

The new values are surfaced in `data/mars/nili_patera_ctx_dtm_dashboard_summary.json` and the Mission Readiness Mars CTX card once the refreshed CI output is published. CI verifies that the nine blocks account for every paired cell, that reported blocks meet the five-pair minimum and that sparse blocks contain no inferred metrics.


## MOLA control records are not a withheld validation set

The B22 MOLA shot/control CSV contains 7,372 records, including 1,070 coordinate rows within the selected AOI. The G04 CSV contains 6,693 records, including 1,708 within the AOI. These are processing-control inputs supplied with the DTM products. ANALOG-X does not treat them as withheld checks or independent validation samples.

The source intersection-error rasters were summarized over the AOI, but their values are preserved in source units and have not been converted into a calibrated vertical-accuracy interval.

The 64 ppd support also mixes temporal products: the MOLA MEGDR label aggregates mapping-phase and extended-mission observations from the end of aerobraking in February 1999 through June 2001, whereas the two selected CTX DTM products are dated 18 April 2023 in the catalog. Nili Patera contains aeolian landforms, so time-separated surface change is a potential contributor that must be evaluated with the actual image footprints and repeat observations; it is not asserted as the cause of the near-constant 122–126 m offset.

## Required follow-up before absolute-elevation use

1. Resolve the common ~122–126 m positive offset from source documentation and independent specialist review. Do not subtract it automatically or silently shift the DTMs.
2. Inspect the complete PDS labels and ASP alignment metadata for each selected DTM, including vertical reference, control configuration, acquisition epochs and any product-specific corrections.
3. Check whether the offset is uniform over the AOI or spatially structured. A sample-wide mean-bias subtraction is only a diagnostic decomposition; it is not a corrected DTM.
4. Examine source MOLA shot geometry, observation counts and control-point distributions; distinguish control shots from independent withheld checks.
5. Obtain an independent altimetry or validated terrain reference, if available, and co-register with a documented error budget before reporting absolute-elevation performance.
6. Until these issues are resolved, use the CTX products only as flagged exploratory morphology/context inputs; do not use their absolute heights as accepted reference values or make rover-safety claims.

## Reproducibility

Implementation and tests:
- `scripts/discover_nili_patera_ctx_dtms.py`
- `scripts/process_nili_patera_ctx_dtms.py`
- `tests/test_nili_ctx_dtm_discovery.py`
- `tests/test_nili_ctx_dtm_processing.py`
- `.github/workflows/audit-nili-patera-ctx-dtm-coverage.yml`

The workflow records the query inventory, retrieves each provider QA text file, reads selected DTM COG windows, compares only valid cells with positive MOLA observation counts, and preserves outputs as CI artifacts. It does not commit source raster payloads.

Latest completed run: [Verify and release completed global ranking #46465256021](https://github.com/usmanmughal96/analog-x/actions/runs/46465256021). The science-test job completed successfully, including CTX discovery, processing, QA checks and artifact preservation.

**Conclusion:** A useful high-resolution Mars terrain workflow now reaches the original AOI, but the first two controlled CTX products show material provider-reported absolute-difference concerns. This closes a coverage/search gap, not the vertical-quality or rover-suitability gap.
