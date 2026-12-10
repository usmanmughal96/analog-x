# Lunar terrain uncertainty, Shackleton Atlas and Diviner review plan

**Status:** source QA and preliminary modelling exist; complete multi-resolution, clone-ensemble and thermal-model uncertainty propagation remain open.

## 1. Spatial support: nested results, not one continuous 5 m surface

The Shackleton comparison window is 29.6 × 29.6 km. The current 5 m Site04 tile is 3,200 × 3,200 pixels, or 16 × 16 km. It is a high-resolution nested tile, not a full-AOI DEM. The current SPICE script's original nine checkpoints all lie inside that Site04 tile.

The existing 80 m LOLA source work covers a 29.6 km window and supports a coarser regional terrain product. The committed JSON retains a 32 × 32 grid resampled to about 925 m for comparison, not the full 370 × 370 native 80 m height array. A native 80 m full-AOI array must be reproducibly rebuilt before using it for broader local-horizon work.

NASA/GSFC PGDA's South Pole high-resolution product lists 5 m LDEM, LOLA count, slope, total-Z RMS error, slope RMS error and 100 topography clones for multiple regions, including Site01 (Connecting ridge), Site04 (Shackleton rim), Site07 (Peak near Shackleton), Site11 (de Gerlache rim), Site20 and Site23. The product page describes clone ensembles as a means to study height, slope and illumination uncertainty. Site01/Site07 are candidate adjacent inputs, but their actual raster bounds must be audited before they are used to expand the Shackleton AOI.

## 2. Proposed lunar terrain work

1. Audit the actual GeoTIFF bounds, CRS/frame, grid spacing, nodata and valid LDEC support for Site01, Site04, Site07 and Site11. Compute exact intersection with the 29.6 km Shackleton AOI. A site name is not proof of spatial contiguity.
2. Rebuild the native 80 m 370 × 370 regional DEM and LDEC grid, retaining the full arrays or a reproducible source file. Keep it explicitly separate from the ~925 m common comparison grid.
3. Retain the 5 m Site04 calculation as the high-resolution nested sample. In the related CrewOps workstream, 5 × 5 and 7 × 7 grids increase observer density within Site04; they do not enlarge its footprint.
4. Run the official 100 Site04 clone surfaces through the same SPICE mission interval, local-horizon algorithm and sampling design. Report the empirical distribution of observer illumination, shadow duration and azimuthal horizon by clone. Treat it as sensitivity across the source-provided clone ensemble, not automatically as a probability of mission success.
5. Compare 5 m, 80 m and clone-derived results over their true shared coverage. Report differences caused by support/resolution and do not fill missing pixels silently.
6. Add horizontal registration/reference-frame sensitivity, nodata-edge behaviour, ray-step/azimuth-bin convergence and observer-grid convergence. Retain LDEC direct-return support separately from interpolated DEM validity.

The current one-RMS calculation is a deterministic opposing perturbation stress test. It is not a formal confidence interval: it does not model spatial correlation, bias, horizontal registration error or the covariance structure of the surface solution. The PGDA clone ensemble is the more promising source-supported path for a terrain ensemble, provided the clone files and their construction are treated according to the source documentation.

## 3. Actual mission-window SPICE run

The existing SPICE script accepts explicit start/end UTC timestamps, step size and pinned kernel hashes. No mission date or campaign window has been declared in the project inputs available to this work. Therefore, no output should be labelled an actual mission-window result yet.

The request template is [`mission_window_request.template.json`](../data/moon/mission_window_request.template.json). The preflight is:

```bash
python scripts/validate_lunar_mission_window_request.py --require-ready
```

It fails closed until an operator supplies the mission/campaign ID, exact UTC start/end, sampling step, source/plan reference and confirmation. After that, run the mission model using the exact declared times and preserve the input manifest and kernel hashes alongside the result. The exploratory calendar-year baseline is not a substitute for the actual mission window.

## 4. Shackleton PSR Atlas: what Coverage means and what Data Quality does not yet mean

The Shackleton entry `SP_896450_1282030` reports Coverage = 65 and Data Quality = 1. The LROC Atlas metadata PDF defines **Coverage (%)** as the percent of the PSR area with quality NAC coverage, where identifiable features can be seen. Therefore, 65 is a coverage field, not an overall quality score or a 65% probability that the PSR boundary is correct.

The same metadata table does not define the separate numeric **Data Quality** code or its allowed values. The public list contains values such as 0 and 1 as well as blank entries, but this is not a code legend. Keep the Shackleton value 1 uninterpreted and ask LROC/ASU for the authoritative definition.

The LROC companion mosaic and PGDA LOLA-derived PSR vectors have shared LOLA/horizon lineage. Their polygon IoU is a cross-product geometry consistency measure, not independent-sensor validation or an ice-detection result.

## 5. Diviner PRP: existing QA and newly inspected product metadata

The PDS product is `LRO-L-DLRE-5-PRP-V2.0` (DOI 10.17189/1520650). The RDR/Derived Products SIS (v1.21, 25 October 2023) confirms the PRP is a Level 4 result generated from thermal-model fits to first-year polar Diviner observations. It contains annual average temperature at 2 cm, annual maximum surface temperature and the modelled ice-stability depth. Its 15 data columns include triangle geometry, centre location/altitude and those three derived quantities; there is no per-triangle fit RMS or parameter covariance column in the PRP table.

The same SIS documents record-level RDR quality bitfields:
- `qca`: calibration quality.
- `qge`: geometry quality.
- `qmi`: miscellaneous quality.

It describes calibration flag states such as interpolated calibration, nearest calibration marker and constant-only calibration. Those flags belong to the underlying RDR records. They are not automatically represented in the PRP triangle rows.

The SIS also describes an RMS measured-vs-modelled radiance field for Level 3 GDR products. Those Level 3 products are cylindrical maps at 32 pixels/degree with latitude coverage −60° to +60°; they are not a Shackleton polar triangle fit-error layer. Do not reuse that field as if it were PRP thermal-fit uncertainty.

The current ANALOG-X PRP accounting remains: 6,823 AOI triangles; 2,812 valid numeric ice-depth values; 2,514 censored `-999` values (depth greater than 2.8738 m under the product criterion); 1,497 invalid/unreadable values. The 5 km block bootstrap measures finite-AOI spatial representativeness only.

## 6. Thermal-model uncertainty: what is needed before numerical propagation

A responsible uncertainty ensemble requires more than assigning generic temperature error bars. Before numerical Monte Carlo or sensitivity propagation, obtain or reconstruct, with expert approval:

1. The exact Paige et al. model implementation, equations, assumptions, parameter values and any parameter ranges/priors or covariance.
2. The first-year Diviner RDR measurements used to construct the PRP, with channel-specific `qca`, `qge` and `qmi` flags, calibration software version, detector status and observation geometry.
3. Radiometric/calibration error model and uncertainty for radiance-to-temperature conversion.
4. Fit residuals or archived parameter covariance for the polar thermal-model solution. The current PRP product does not supply these per-triangle.
5. Kaguya triangle mesh to LOLA DEM registration, frame and vertical-reference uncertainty.
6. Terrain-ensemble and mission-date illumination inputs for any new mission-window thermal simulation.

If those sources cannot be obtained, quantify only the uncertainty components that are supported and mark the other components unquantified. Do not manufacture parameter distributions, treat block-bootstrap intervals as model uncertainty, or convert the current PRP to an ice probability.

## 7. Independent review required

The package still needs two distinct specialist decisions:
- **Lunar cartography:** review AOI boundary and projection, DEM/mesh frame alignment, PGDA Site01/Site07 intersections, LROC PSR lineage, Coverage semantics and Data Quality code.
- **Diviner thermal science:** review the PRP model assumptions, product censoring, underlying RDR calibration/geometry flags, fit residuals and whether a defensible uncertainty propagation can be reconstructed.

Neither review has been received. This plan creates the evidence and questions required for that review; it does not replace it.
