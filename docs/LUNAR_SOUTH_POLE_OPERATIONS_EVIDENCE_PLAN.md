# Lunar South-Pole Operations Evidence Plan

**Scope:** ANALOG-X Shackleton Rim / Site04 evidence. This plan adds source QA and defines what is still needed for a mission-relevant operational assessment.

## Already integrated

- NASA GSFC PGDA LRO-LOLA product 78 Site04 at 5 m/pixel: elevation, LDEC return count, source slope, elevation RMS error and slope RMS error. All five original GeoTIFFs are downloaded by full-file GET, hashed and processed on one aligned 3,200 × 3,200 / 5 m grid; CI independently re-hashes and recomputes the metrics from cached raw source files.
- NASA LRO LROC WAC 100 m time-weighted and percentage-based historical illumination layers.
- The NASA PGDA Site04 product directory also publishes total elevation RMS-error and slope RMS-error GeoTIFFs and 100 elevation clones. Both uncertainty rasters are already integrated into the 5 m analysis and independently reprocessed; clone-based illumination intervals remain a separate future analysis.
- NASA Diviner PRP V2.0 model-derived temperature and water-ice stability-depth context.
- A separate 80 m LOLA polar elevation/support profile.
- **Full PGDA and LROC companion cross-checks processed:** NASA GSFC PGDA `LPSR_80S_20MPP_ADJ` contains 506,349 mapped polygons. The processor streamed all 506,349 features, retained 506,349/506,349 source `gid` values with zero duplicates, repaired 10 invalid geometries and found 1,421 positive-area intersections with the 29.6 km Shackleton window; union area is 252.119252 km² in source projected map plane. Separately, the LROC South Pole PSR Mosaic companion shapefile contains 653 polygons digitized from imagery, and three have positive-area intersections with the same AOI. LROC clipped union area is 241.984561 km²; the PGDA/LROC shared union area is 241.269717 km²; union area is 252.834096 km²; Jaccard IoU is 0.954261. All three LROC intersecting polygons overlap the PGDA union, and six PGDA clipped polygons overlap the LROC union. This is strong cross-product consistency, not independent sensor ground truth: both depend on LOLA/horizon evidence and differ in support, digitization and size filtering. The LROC Atlas feature `SP_896450_1282030` is linked to Shackleton Crater and has a centroid inside the project AOI; its centroid is not treated as a polygon boundary. The companion LROC product covers 80°S–90°S and PSRs >5 km²; its horizon support is 60–120 m from polar DTM layers. PGDA full inventory is 80°S–90°S with 20 m source grid spacing, not guaranteed 20 m boundary accuracy.

## Newly adopted uncertainty products

NASA PGDA product 78 publishes Site04 total elevation RMS-error and slope RMS-error GeoTIFFs alongside the DEM, count and slope products, as well as 100 DEM clones. The updated build now downloads and validates both uncertainty rasters against the elevation/count/slope grids, preserves their units and masks, and reports their distributions separately from terrain measurements. Clone-based illumination intervals remain a distinct future analysis; no illumination uncertainty is implied by RMS error alone.

## Formal PSR and illumination sources

1. **LROC Permanently Shadowed Regions Atlas and mosaic companion shapefile:** use the [official PSR Atlas](https://lroc.im-ldi.com/atlases/psr), the [Shackleton feature record](https://lroc.im-ldi.com/atlases/psr/SP_896450_1282030), and the [South Pole PSR Mosaic companion shapefile](https://data.lroc.im-ldi.com/lroc/view_rdr/NAC_POLE_PSR_SOUTH). The companion shapefile has been downloaded and intersected with the project AOI; its 3 intersecting polygons have 0.954261 union IoU with the PGDA PSR union. Atlas ID, centroid, area, perimeter, pixel scale, coverage and quality code are retained in the comparison. The centroid is not a boundary geometry; the data-quality code has not been semantically interpreted pending review.
   - **Distinct PGDA polygon product:** `LPSR_80S_20MPP_ADJ` is the full LOLA-derived south-polar mapped-PSR vector inventory (506,349 features). It is separate from the image-atlas record. The ANALOG-X processor uses the exact projection in the downloaded `.PRJ`, reports clipped polygon intersections and nearest boundaries, and retains sidecar SHA-256 hashes. The 20 m grid spacing does not guarantee 20 m boundary accuracy. This vector product is not an ice detection.
2. **NASA LROC WAC historical illumination:** retain current two integrated WAC products as historical screening evidence only. Do not label their 2010–2011 frequency as a 2026–2030 forecast.
3. **Mission-date illumination:** use pinned NASA/JPL [NAIF SPICE kernels](https://naif.jpl.nasa.gov/naif/data.html) for a terrain-based Sun-vector/ephemeris simulation over the planned mission interval, with explicit time system, kernel versions, lunar frame, latitude/longitude, terrain resolution, observer height and time step. Compare modeled illumination with the LROC WAC historical product as a consistency check, not as interchangeable data.
4. **LOLA uncertainty ensemble:** use the published Site04 clones or propagate the supplied height/slope RMS error through an appropriate ensemble method. Report the spread in slope and illumination statistics. A per-pixel RMS layer alone is not a probability of safety.

## Rover-scale hazard and traverse requirements

A defensible rover assessment needs more than median/P90 slope and 15 m local relief. It should include:
- NAC-derived ~1 m or better terrain where coverage is available, plus shadowed-terrain support from LOLA.
- Boulders, craters, scarps, local roughness and hazard-detection probability.
- DEM vertical/slope uncertainty and interpolation/laser-return support.
- Rover-specific slope, step, sinkage, wheel/ground clearance and tilt constraints from a specified vehicle.
- Route continuity, turning radius, energy, communication geometry, illumination/thermal exposure, and contingency/escape routes.
- Independent review by lunar terrain and mobility engineers.

No generic slope cutoff should be translated into a rover-safe label without a named rover and operational design constraints.

## Release gates

- **Lunar terrain QA:** DEM, count, slope and both uncertainty rasters have identical CRS, transform and dimensions; masks and units are verified.
- **PSR evidence:** atlas polygon/map IDs and coverage/quality fields are traced; candidate PSRs are not inferred from thresholded WAC raster alone.
- **Illumination:** mission-date calculation has a pinned ephemeris, terrain version, time window and uncertainty method.
- **Mobility:** terrain hazards and route feasibility are evaluated against a specified vehicle, not a generic rover.
- **Interpretation:** all source layers remain separate; no combined habitability, resource, landing or safety score is published without a validated model and reviewer sign-off.
