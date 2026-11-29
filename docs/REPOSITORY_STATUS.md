# Repository and Deployment Status

## Public project
- Repository: https://github.com/usmanmughal96/analog-x
- Application: https://usmanmughal96.github.io/analog-x/
- Demo: https://usmanmughal96.github.io/analog-x/demo.html

## Frontend
The root index.html is the dark Evidence Operations console inspired by the supplied mission-control UI reference. It contains:
- Pakistan study-area map with Koh-i-Sultan and Hispar markers
- NASA GIBS contextual imagery
- NASA POWER climate panels for both Pakistan sites
- Sentinel-2 scene metadata and true-colour preview panels
- NASA EPIC global Earth image
- terrain profile cards for Nili Patera, Koh-i-Sultan, Hispar and Shackleton Rim; Earth/Mars and lunar data are shown at a common coarse ~925 m support, with native 80 m lunar support noted separately
- evidence readiness / pipeline status
- institutional source and provenance register, with a NASA/partner resource integration matrix
- explicit NASA challenge/objective coverage panel
- dynamic NASA CMR collection and MODIS/MERRA-2 granule discovery summary
- site-specific USGS geological context for Koh-i-Sultan, distinguishing andesite from basalt
- downloadable field-validation card JSON, including available terrain descriptors

The UI avoids fake spacecraft telemetry. It shows actual evidence and its status.

## Verified datasets and generated assets
- NASA POWER: 8/8 configured site snapshots, all seven requested parameters present, no errors in the current index.
- Planetary Computer Sentinel-2 L2A: scene metadata discovered for Koh-i-Sultan and Hispar.
- Sentinel-2 preview assets:
  - data/pakistan/quicklooks/koh_i_sultan.png
  - data/pakistan/quicklooks/hispar_glacier.png
- NASA EPIC full-disc image:
  - data/nasa/epic_latest.png
- NASA Earthdata CMR catalogue:
  - data/nasa/earthdata_cmr_catalog.json
  - 4 collections discovered (MOD11A2, MYD11A2, MCD12Q1, MERRA-2 M2T1NXAER)
  - 10 MOD11A2 granule metadata records per Pakistan study AOI
  - 1 distinct global MERRA-2 October 2026 granule record; not an AOI-specific measurement
- Copernicus DEM / MOLA terrain output:
  - data/terrain/terrain_comparison.json
  - data/terrain/koh_i_sultan_copdem_hillshade.png
  - data/terrain/hispar_glacier_copdem_hillshade.png
  - data/terrain/nili_patera_mola_hillshade.png

The terrain pipeline processes Copernicus DEM GLO-30 DSM windows at approximately 925 m support and MOLA MEGDR 64 ppd topography/counts around the original Nili Patera regional window. Earth windows have 100% valid cells. The original Nili Patera MOLA window has 50.53% observed-cell coverage (567/1,122) and 87 complete 3×3 neighborhoods. A separate University of Arizona HiRISE 1.01 m/pixel moving-dune DTM has now been fully processed at ~10 m descriptor support and paired with 53 observed MOLA 64 ppd cells on its own footprint; see `data/mars/nili_patera_hirise_local.json`. This local footprint does not intersect the original regional MOLA comparison AOI. The lunar LOLA GDR window is 29.6 km × 29.6 km at native 80 m and is aggregated to 925 m for comparison; 89,996/90,000 native cells have positive returns. The app flags the Mars coverage limitation and distinguishes the interpolated lunar LDEM from its observation-count support.

## Automated data pipeline reliability
- NASA POWER, Pakistan/EPIC evidence and terrain workflows share the same GitHub Actions concurrency group.
- Each repository data workflow rebases before pushing to avoid interrupted push races.
- NASA POWER stale per-site snapshots are removed when candidate records are removed or renamed.
- Raw MOLA data are cached in GitHub Actions and are not committed to the public repository.

## External sources not fully integrated
- EvK2CNR glacier and glacial-lake inventory work is acknowledged and linked; vector geometry is not redistributed here.
- NDMA 2026 Atlas products are linked as institutional evidence; a redistributable geospatial layer was not fetched.
- SUPARCO DisasterWatch, NatCat and Space4Climate remain official portal/workflow references; public bulk-data endpoints and reuse licences were not verified.
- NASA LRO LOLA PDS GDR 80 m: integrated for Shackleton Rim using the MIT Imbrium mirror. Native 80 m DEM/count pair plus coarse ~925 m terrain profile are stored in `data/moon/shackleton_lola_80m.json`. The separate NASA PGDA Site04 5 m elevation, counts, slope and two RMS-error rasters are now all full-file downloaded, locally read and SHA-256 verified; reproducible reports are `data/moon/lola_5m_reproducibility.json` and `data/moon/lola_access_diagnostic.json`. The original remote byte-range transport is unreliable, but the full-file acquisition path works.
- Lunar polar evidence: NASA Diviner PRP V2.0 is processed for 6,823 Shackleton-window triangles from the historical 2010–2011 mapping interval; its temperature and ice-stability-depth fields remain model-derived, not in-situ resource measurements. A dedicated QA build checks full temperature coverage and preserves valid, censored (`-999`) and invalid depth categories separately. The source processor now publishes a deterministic 5 km occupied-block bootstrap (36 occupied blocks, 1,000 resamples, fixed seed) for finite-AOI spatial representativeness; all seven accounting/QA checks pass. The annual-average 2 cm median is 103.786 K (95% spatial interval 84.587–115.491 K) and annual-maximum surface median is 238.568 K (221.660–251.021 K). The valid depth median is 0.13019 m (0.07539–0.19377 m). Those intervals are spatial-sampling intervals only, not thermal-model parameter, instrument or terrain-registration uncertainty. LROC WAC 100 m historical illumination-frequency layers cover 15 February 2010–5 February 2011. The full NASA PGDA `LPSR_80S_20MPP_ADJ` inventory is processed: 506,349 polygons read; 506,349/506,349 source IDs present and unique; 10 geometry repairs; 1,421 positive-area intersections with the 29.6 km Shackleton window; 252.119252 km² unioned overlap in source projected map-plane area. This supersedes the earlier >1 km² subset result (5/1,531; 245.159114 km²). The product covers 80°S–90°S only; 20 m source grid spacing is not boundary accuracy. Source DBF IDs/names are retained. A mission-window NAIF SPICE/local-horizon pipeline is implemented and checksum-pins the DE440 lunar frame kernels, but it requires an explicit operator-supplied mission interval before a site-specific forecast is generated. Neither mapped PSRs nor sampled illumination prove water ice, access or rover safety.
- NASA CMR MODIS/MERRA-2 granules are discovery-only; protected science files are not downloaded or decoded.
- CSA RADARSAT-1/RCM, direct ESA CDSE APIs, ESA Open Science Catalogue and JAXA G-Portal are access/reference only, not data integrations.

## Secret handling
The current project integrations do not require the api.nasa.gov key. A key pasted into a chat should be rotated before any future use. The public repository contains only a placeholder environment template and ignores populated .env files. Never put API credentials into frontend code.
