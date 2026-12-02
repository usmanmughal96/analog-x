# SUPARCO Public Portal Audit — ANALOG-X

**Audit date:** 29 November 2026  
**Scope:** The five portal URLs supplied by the project owner, cross-checked against SUPARCO's current public Space4Climate / SACCS gateway.

## Finding

SUPARCO's current public Space4Climate pages expose useful national satellite-monitoring reports. The strongest direct relevance to this project is its **2013–2025 Hunza Basin glacier assessment**, which includes Hispar Glacier, and its dated glacial-lake status bulletins. The glacier page also documents real field activities: ice-core collection, debris-cover surveys, Biafo ground-penetrating radar (GPR), and in-situ glacier fieldwork.

All five user-supplied `saccs.sgs-suparco.gov.pk` portal pages were successfully retrieved by a bounded HTTP crawl (HTTP 200), as were the five current Space4Climate theme pages and latest-updates page (11/11 tested pages accessible). The ordinary web reader did not parse some legacy app pages, but the automated crawler successfully fetched their HTML and discovered their public client-side API/service routes. The live EMIS WMS/WFS/WCS endpoints were then queried, and the complete atmospheric WFS collection was retrieved. No complete raw GeoForestry, Geo-Waterways or Coastal raster/vector data layer was downloaded in this intake, and no reuse licence was verified.

## Ground monitoring capability and the SMOG bulletin's validation data

SUPARCO's [Environment programme page](https://www.suparco.gov.pk/products-services/environment/) documents an Ambient Air Monitoring Mobile Laboratory capable of measuring CO2, CO, SOx, NOx, ground-level O3, black carbon, gaseous mercury, TSP, PM10 and PM5. It also lists an Environmental Chemistry Laboratory with ICP-MS, GC-MS, ion chromatography, CHNS-O and other analytical instruments. This confirms institutional capability for ground-based environmental measurements. It does **not** make the 2,363 EMIS WFS records field readings: their schema still lacks a station/instrument ID, method, calibration, QA and uncertainty to prove that provenance.

The latest [27 November 2026 SMOG bulletin](https://space4climate.gov.pk/smog-bulletin/) gives an even clearer example of the distinction. SUPARCO acknowledges the Punjab EPA/EPCCD for providing hourly PM2.5 values from reference-grade air-quality stations, which were used to calibrate and validate the bulletin's ground-level PM2.5 estimate. But the published PM2.5 layer is explicitly a **statistical model estimate**, not a direct station reading. Its data-quality section also identifies satellite AOD, satellite NO2 and meteorological/model inputs; AOD and NO2 are column observations, not surface concentration measurements. The bulletin does not publish the underlying hourly EPA station rows, station identifiers or a download of the reference series.

Therefore the public sources now support these separate statuses: (1) SUPARCO ground-monitoring capability documented; (2) reference-grade EPA hourly PM2.5 data acknowledged as validation input; (3) the 2,363 EMIS portal rows remain measurement-origin-unverified; and (4) no raw EPA/SUPARCO hourly station series has been imported into ANALOG-X's physical field ledger.

## Five portals

| Supplied portal | Current official public page | What is visible | Raw field data obtained? |
|---|---|---|---|
| [EMIS](https://saccs.sgs-suparco.gov.pk/emis/) | [Environment](https://space4climate.gov.pk/environment/) | Satellite pollutants/GHG/aerosols, meteorology, smog bulletins; live WMS/WFS/WCS services and a 2,363-feature atmospheric point series | Portal atmospheric records retrieved; station/instrument provenance is unverified, so not certified in-situ field data |
| [GeoForestry](https://saccs.sgs-suparco.gov.pk/geoforestry/) | [Forestry](https://space4climate.gov.pk/forestry/) | National/district forest mapping, disturbance, biomass, fire and multi-epoch change; separate SUPARCO forestry study documents field carbon sampling | Field sampling is documented (trees/shrubs/herbs/litter), but no raw plot measurements or coordinates were retrieved from the public portal |
| [Glacier](https://saccs.sgs-suparco.gov.pk/glacier/) | [Glaciers](https://space4climate.gov.pk/glaciers/) | Glacier change, velocity, lake/GLOF monitoring, snow and debris mapping; dated Hunza and lake reports | Field activities are documented, but no raw field tables, GNSS, core or GPR records were exposed |
| [Geo-Waterways](https://saccs.sgs-suparco.gov.pk/geo-waterways/) | [Waterways](https://space4climate.gov.pk/waterways/) | River migration, bank erosion, deposition, floodplain encroachment, embankment and exposed-settlement map layers | Decoded small MVT samples for embankments and Larkana exposed-settlement polygons; no complete national layer, gauge series, flood-depth measurements or field bank transects |
| [Coastal](https://saccs.sgs-suparco.gov.pk/coastal/) | [Coastal Dynamics](https://space4climate.gov.pk/coastal-dynamics/) | Shoreline erosion/accretion, mangroves, SST, chlorophyll-a, salinity, subsidence and coastal hazard summaries | Public page states shoreline rates, but no underlying tide-gauge series, GNSS benchmarks, field samples, transect geometries or machine-readable shoreline change records were retrieved |

## Coastal Dynamics public summary — rates are published, raw transects not available

SUPARCO's [Coastal Dynamics page](https://space4climate.gov.pk/coastal-dynamics/) describes a 1,001 km coastline and a coastal-change overview for **1999–2020**. The page reports the following summary values:

| Area | Public-page statement |
|---|---:|
| Kahr Creek, Mango Darya and Sir Creek (Indus Delta) | Retreat up to 100.98 m/year; average 25.82 m/year |
| Central Indus Delta creeks | Average erosion about 19.17 m/year |
| Pasni (Makran Coast) | Retreat up to 82.02 m/year |
| Kalmat Khor, Gwadar and Jiwani | Local accretion despite mild average erosion |

These values are transcribed from the public thematic page. It does not expose the underlying per-transect start/end points, line geometries, shoreline extraction algorithm, positional accuracy, interval per transect, uncertainty or independent validation. They are published portal summary values, not raw field observations.

The same page describes:
- satellite altimetry, tide-gauge data and hydrodynamic models for sea-level-rise assessment;
- InSAR and high-precision GNSS for land-subsidence monitoring;
- satellite plus in-situ observations for SST, chlorophyll-a and salinity;
- satellite ocean-colour/SST/turbidity products for harmful algal bloom monitoring.

This describes a monitoring approach and claimed measurement capability. The supplied public page does not provide the underlying tide-gauge rows, GNSS station time series, water samples, instrument logs or field transects. [The coastal product summary is registered in the structured inventory](../data/suparco/public_product_inventory.json); no numeric field observation was created from the published rates.

The official [Glaciers thematic page](https://space4climate.gov.pk/glaciers/) similarly describes optical/radar extent mapping, mass-balance assessment, satellite feature-tracking velocity, supraglacial lake/GLOF mapping, snow/melt and debris-cover analysis. It is evidence of monitoring scope, not a public download of glacier-specific mass-balance series, velocity vectors, GPR traces or ice-core records.

## Satellite-derived products now catalogued

### Hunza Basin / Hispar

SUPARCO's [29 June 2026 report](https://space4climate.gov.pk/glacier-retreat-in-hunza-basin/) analyses Landsat, Sentinel-2, PRSS and SPOT-6/7 imagery from 2013–2025. It reports a 13,535 km² Hunza Basin with 1,556 glaciers covering 3,130.84 km² (23.1%); Hispar is reported at about 389.11 km². The report lists Khurdopin terminus displacement of 239–425 m, Shisper advance of about 498 m, Passu retreat of about 815 m and significant advance at Muchuhar. Basin area classes are reported as 2.82 km² retreat, 8.12 km² surge and 3,119.9 km² with no significant areal change.

These are **satellite-derived assessments**, not a surveyed glacier inventory or field-validated mass-balance dataset.

### Potentially dangerous glacial lakes

SUPARCO published the following satellite monitoring snapshots:

| Imagery date | Reported PDGL locations | Unfrozen | Frozen / other |
|---|---:|---:|---:|
| 5 June 2026 | 130 | 24 | 106 frozen |
| 16 June 2026 | 131 | 40 | Previous report: 24 unfrozen |
| 5 August 2026 | 115 | 105 | Previous report: 40 unfrozen; 105 per-lake area records reported |

The changing denominator (130, 131, 115) must be reconciled before a lake-count trend is calculated. Per-lake areas and image dates are reported, but the text accessible during this audit does not expose coordinates for each lake ID; therefore no spatial join has been invented.

Sources: [5 June report](https://space4climate.gov.pk/latest-updates/) · [16 June update](https://space4climate.gov.pk/glof-status-update/) · [5 August update](https://space4climate.gov.pk/glof-monitoring-status-05-august-2026/).

### Forestry and wildfire

Published satellite case summaries include 3,326.4 ha estimated affected across 27 locations at Kotli Sattian (image comparison 9–29 May 2026), and 3,176.7 ha across 38 locations in central Azad Kashmir over the same image dates. The forestry page also reports approximately 1.725 million additional trees at Garhi Chandan (2013–2025), forest tree cover at Bisala declining from 8.515 ha to 0.131 ha (2001–2025), and Karachi mangrove cover declining from 31.5 ha to 10.5 ha (2001–2025).

Sources: [Forestry](https://space4climate.gov.pk/forestry/) · [Kotli Sattian fire](https://space4climate.gov.pk/massive-forest-fire-event-in-kotli-sattian-punjab/) · [Central AJK fire](https://space4climate.gov.pk/massive-forest-fire-event-across-central-azad-kashmir/).

### Waterways

The public [Waterways page](https://space4climate.gov.pk/waterways/) reports nearly 4.5 km lateral Indus channel migration (1990–2025), approximately 2,000 ha of left-bank erosion and 1,600 ha of opposite-bank deposition. These are summary remote-sensing estimates, not surveyed cross-sections, sediment samples or gauge discharge records.

### Coastal

SUPARCO highlights satellite comparisons for Sonmiani Bay erosion since 1990, Arabian Sea shoreline change during 2010–2025 and erosion in the Indus Delta creek systems since 1990. The accessible highlights do not provide reproducible shoreline vectors or field/tide-gauge series. Source: [Coastal Dynamics](https://space4climate.gov.pk/coastal-dynamics/) and [highlights](https://space4climate.gov.pk/highlights/).

### Environment

The [27 November 2026 smog bulletin](https://space4climate.gov.pk/smog-bulletin/) reports 41 districts assessed, mean AOD 0.49, tropospheric NO₂ column 37 µmol/m² and a satellite/model PM₂.₅ estimate of 122 µg/m³ with reported error around 35 µg/m³. It says hourly Punjab EPA reference-grade station PM₂.₅ contributes to calibration/validation, but does not publish those raw station values. The PM₂.₅ is an **estimate, not a station measurement**, and atmospheric city monitoring cannot validate playa mineralogy or rover terrain.

### Published lake-area observation rows

The SUPARCO [11 May 2026 glacial-lake status page](https://space4climate.gov.pk/status-of-glacial-lakes-in-pakistan/) publishes 12 individual satellite-image observation rows. Each row records district, province, image observation date, 2026 lake area, 2025 maximum area and status (for example frozen/cloudy, max extent, or exceeded max). These are now transcribed into `dated_lake_area_observations.imagery_observation_rows` in the JSON inventory and rendered in the evidence workspace.

| District | Observation date | 2026 area (km²) | 2025 maximum (km²) | Status |
|---|---|---:|---:|---|
| Astore | 6 May 2026 | 0.08 | 0.10 | Frozen / Cloudy |
| Diamer | 6 May 2026 | 0.11 | 0.22 | Frozen / Cloudy |
| Ghizer | 29 April 2026 | 0.99 | 1.34 | Frozen / Cloudy |
| Ghizer | 21 April 2026 | 0.33 | 1.01 | Frozen / Cloudy |
| Ghizer | 21 April 2026 | 0.17 | 0.22 | Frozen / Cloudy |
| Gilgit | 21 April 2026 | 0.03 | 0.06 | Frozen / Cloudy |
| Gilgit | 6 May 2026 | 0.04 | 0.05 | Frozen / Cloudy |
| Kharmang | 6 May 2026 | 0.14 | 0.42 | Frozen / Cloudy |
| Shigar | 6 May 2026 | 0.01 | 0.01 | Max Extent |
| Chitral | 2 May 2026 | 0.21 | 0.14 | Exceeded Max |
| Swat | 4 May 2026 | 0.31 | 0.61 | Frozen / Cloudy |
| Upper Dir | 4 May 2026 | 0.05 | 0.19 | Frozen / Cloudy |

The imagery dates are the observation dates, not the report publication date. The public table does not expose unique lake identifiers or per-lake coordinates, so the rows are not spatially joined to ANALOG-X sites. Lake surface area is not water depth, volume, discharge or dam stability.

## Machine-readable EMIS data retrieved from the live portal

A bounded read-only WFS pull retrieved the complete `emis:atmospheric_data` collection: **2,363 point features**, **17 location labels**, one row per label per calendar month across **139 months**, from **2015-01-18 through 2026-07-25**. The 17 labels include the literal `Pakistan` as well as named cities. The data contain 2,363 unique location-month pairs with no duplicate location-month keys. Dates use the 18th of the month in 2,224 rows and the 25th in 139 rows.

The returned CRS is EPSG:4326. The coordinate envelope is 62.3225–75.6371°E and 24.8607–35.9208°N. The published schema contains `reading_date`, `city`, point geometry and pollutant / meteorological fields: AOD, NO₂, CH₄, CO₂, SO₂, O₃, CO, PM₂.₅, precipitation, temperature, humidity, wind speed and wind direction. Source nulls are retained; per-variable missing counts and numeric range summaries are in the machine-readable report.

**Retrieved artifacts**:
- [Complete GeoJSON (2,363 features)](../data/suparco/api_responses/emis_atmospheric_data_2363.geojson)
- [CSV export](../data/suparco/api_responses/emis_atmospheric_data_2363.csv)
- [WFS schema](../data/suparco/api_responses/emis_wfs_describe_emis_atmospheric_data.xsd)
- [API ingestion / QA report](../data/suparco/api_ingest_report.json)

The three-record initial sample showed Lahore (74.3436°E, 31.5497°N), Karachi (67.0011°E, 24.8607°N) and Quetta (66.9750°E, 30.1798°N), all dated 18 January 2018. These are point features carrying date, location and atmospheric variables. But the schema has **no station ID, sensor/instrument, measurement method, calibration, QA flag or uncertainty**. The measurement origin therefore cannot be verified from the accessible service metadata. This collection is classified as **SUPARCO atmospheric portal data with unverified measurement origin**—not certified EPA reference-station data and not ANALOG-X geological field observations.

The EMIS WMS capabilities advertise **1,713 layers**, and WFS lists three feature types. WCS capabilities were also retrieved. The WMS catalogue includes time-indexed atmospheric products (AOD, CH₄, CO₂, NO₂, O₃, PM₂.₅, SO₂, temperature, humidity, precipitation and wind). Capabilities are metadata, not processed raster values; no bulk WMS/WCS raster extraction was done. The `emis:pak_neibours` WFS layer is polygon reference geometry. The advertised wind-direction feature layer returned HTTP 400 for both schema and feature requests, so it is not counted as a usable extracted layer. The glacier/lake basin JSON routes each returned 10 basin names only, not glacier/lake geometries. Three guessed boundary/forest-statistics routes and the example Lahore GeoTIFF path returned HTTP 404.

The WFS atmospheric source is registered as `partially_processed`: the full response and schema were acquired, paged and checked, but measurement provenance, scientific interpretation and reuse licensing are not complete. No values were promoted into the ANALOG-X physical field-observation ledger.

### EMIS export-quality audit (2 December 2026)

The reproducible audit now parses the full CSV and original WFS XSD rather than relying on a few sample rows. It confirms:
- 2,363 unique location-month records; no duplicate location-month keys, invalid date strings or invalid coordinates.
- 17 fixed point coordinates (16 named city labels plus the national Pakistan aggregate), each with 139 months. Named-city series use day 18; the national aggregate uses day 25. These dates are monthly labels, not proof of an instrument's exact observation time.
- The XSD has 19 elements, but geometry is not present in the CSV export. No station/instrument ID, method, units, calibration, QA flag or uncertainty fields are declared.
- Missingness is substantial and field-dependent: CH4 51.5%, SO2 40.8%, CO 34.5%, O3 32.2%, NO2 31.0%, PM2.5 28.9%, AOD 26.7%, CO2 30.2%; humidity, temperature, precipitation, and wind speed each have under 1% missingness in this export.
- Negative SO2 and SO2 surface-column values and unusual maxima are preserved as review flags, not silently clipped, because units and valid ranges are absent.

The nearest fixed portal coordinates remain far from the four ANALOG-X field leads: about 352 km from Hamun-i-Mashkel, 386 km from Chagai, 421 km from Koh-i-Sultan and 86 km from Hispar. These are distances to city-label coordinates, **not** identified monitoring stations or direct site observations. The quality report classifies the dataset as regional atmospheric context only and disallows import into the physical field ledger.

The machine-readable audit is [data/suparco/emis_quality_audit.json](../data/suparco/emis_quality_audit.json). The SUPARCO evidence workspace displays column completeness alongside schema/provenance limits.

## Geo-Waterways tile endpoint — public vector data retrieved, field observations still absent

The public Geo-Waterways client bundle defines its vector API base as same-origin `/vector-api`. The working read-only tile route is:

`/vector-api/api/v1/waterways/tiles/{layer}/{z}/{x}/{y}.pbf`

This is distinct from the external `api-aks.suparco.gov.pk` URL used for satellite basemap imagery. The earlier host-root and `/geo-waterways` guesses were incorrect; the actual vector API now returns Mapbox Vector Tile responses.

### Decoded embankment map tiles

| Sample | Tile | Features | Geometry types | Distinct feature names |
|---|---:|---:|---|---:|
| World overview tile | z0/x0/y0 | 248 | 214 LineString; 34 MultiLineString | 198 |
| Indus corridor | z8/x176/y107 | 161 | 147 LineString; 14 MultiLineString | 98 |
| Indus corridor | z9/x353/y215 | 87 | 79 LineString; 8 MultiLineString | 57 |

The layer is named `embankments`, with properties `fid`, `id`, `name` and a geometry-encoded field `geom_3857`. Examples of returned map labels include Chenab Flood Bund, Pindi Bhatian Flood Protection Bund, Thatta Mahla Bund, Rohari Flood Bund, Sukkur Larkana Bund and named loop/link/defence bunds. These are mapped infrastructure features—not a current-condition inspection. The tile does not disclose the asset survey date, construction/maintenance status, positional accuracy, map scale, completeness or field verification method. A feature label must not be treated as proof that a bund is intact, maintained or operational.

Artifacts: [world overview PBF](../data/suparco/api_responses/waterways_embankments_vector_tile_world_overview.pbf) · [Indus z8 PBF](../data/suparco/api_responses/waterways_embankments_indus_z8.pbf) · [Indus z9 PBF](../data/suparco/api_responses/waterways_embankments_indus_z9.pbf).

### Exposed-settlement map samples

The `exposed_settlement` layer returned **5 MultiPolygon features** from the z8 Larkana tile and **3 MultiPolygon features** from the z9 tile. District labels in the returned tile attributes include Larkana, Khairpur, Shikarpur, Sukkur and Naushahro Feroze. Available fields include `district`, `province`, `id`, `fid`, `geom_3857` and `area_sqkm`.

**Important data-quality warning:** the `area_sqkm` values returned for these district-scale polygons are in the millions, which is implausible if the field is literally square kilometres. Its unit, scale or semantics are unresolved. The values are preserved only in the original PBF artifacts and are not reported as areas, used in calculations or joined to another dataset. The tile does not expose the exposure-classification method, reference date, hazard scenario, population/asset meaning or independent validation. These are mapped polygons, not surveyed households or independently measured exposure.

Artifacts: [Larkana z8 PBF](../data/suparco/api_responses/waterways_exposed_settlement_larkana_z8.pbf) · [Larkana z9 PBF](../data/suparco/api_responses/waterways_exposed_settlement_larkana_z9.pbf).

### Flood layers and candidate-area interpretation

Single Chagai/Washuk tile requests for `exposed_settlement`, `flood_2025` and `embankments` at z7 returned valid empty vector tiles. This means **no features intersected those sampled tiles at that zoom**; it does not establish that Chagai or Washuk are hazard-free, nor does it rule out features in other tiles or layers.

The Guddu `flood_2025` and Swat `flood_2022` requests returned Mapbox Vector Tile content, but each response was approximately 5.86 MB and exceeded the collector's 5 MiB bounded-download cap. Those flood features were not saved or decoded. A z10 Swat sample returned an empty tile. No flood polygon count or flood-depth estimate is claimed from these requests.

The guessed `Lahore_1985-2015.tif` URL returned HTTP 404. No georeferenced Waterways GeoTIFF was acquired through that guessed path.

**Interpretation boundary:** this intake has obtained a small number of useful public map-tile samples, not complete Waterways vector layers and not raw field observations. No gauge stage/flow time series, measured flood depth, current-meter discharge, GNSS riverbank transect, bank-erosion repeat survey or field asset-condition log was imported into ANALOG-X. These map tiles cannot close the physical field-validation or analog transferability gates.

The Waterways application's server-side “clear cache” route is not called: it is a state-changing operation and is not needed for read-only data acquisition.

## GeoForestry machine-readable statistics and map services

The legacy GeoForestry application exposes app-prefixed public JSON routes. A read-only GET of `/geoforestry/api/stats/forest-coverage` returned a national summary (the response had null province and district filters) with these values:

| Portal field | Returned value |
|---|---:|
| Forest coverage 2019 | 2,765,065.01 ha |
| Forest coverage 2025 | 2,791,880.28 ha |
| Arithmetic difference, 2025 minus 2019 | +26,815.27 ha (+0.97% of 2019) |
| Reported afforestation area | 251,853.88 ha |
| Reported deforestation area | 225,038.62 ha |
| Reported stable forest area | 2,540,026.40 ha |

The difference between the returned 2025 and 2019 coverage fields is an arithmetic comparison of those API values, not an independently validated estimate. The difference is close to the API's afforestation-minus-deforestation figures, but small rounding/definition differences remain; no reconciliation is invented. The JSON also returns eight forest-type area categories (Sub Tropical Chir Pine, Moist Temperate, Sub Tropical Broad Leaved, Dry Temperate, Mangroves/Sub Tropical Broad Leaved, Sub Alpine, Alpine Meadows, Alpine Scrub). Their returned area sum does not exactly equal the 2025 coverage total, so the two are preserved separately.

The app's `/geoforestry/api/stats/top-districts?metric=cover_2025&limit=10` route returned this top-10 area table (ha):

| Rank | District | Province | Reported 2025 cover |
|---:|---|---|---:|
| 1 | Diamer | Gilgit Baltistan | 148,906.52 |
| 2 | Kohistan | Khyber Pakhtunkhwa | 148,150.11 |
| 3 | South Waziristan | Khyber Pakhtunkhwa | 128,026.56 |
| 4 | Upper Dir | Khyber Pakhtunkhwa | 113,027.27 |
| 5 | Rawalpindi | Punjab | 107,461.78 |
| 6 | Mansehra | Khyber Pakhtunkhwa | 98,252.16 |
| 7 | Swat | Khyber Pakhtunkhwa | 91,435.41 |
| 8 | Thatta | Sindh | 80,317.96 |
| 9 | Sujawal | Sindh | 76,737.93 |
| 10 | Neelum | AJK | 76,632.08 |

The same app-prefixed GeoForestry API was queried with `province=Balochistan` and returned province-specific 2019/2025 coverage, afforestation, deforestation, stable-area and species-class fields. The province-filtered top-10 2025 ranking routes also returned ten districts for both **Balochistan** and **Sindh**. The Balochistan top ten start with Ziarat (54,515.84 ha), Musakhel (28,881.49 ha), Kalat (25,987.90 ha), Awaran (22,008.59 ha) and Quetta (17,809.78 ha). Sindh's top two are Thatta (80,317.96 ha) and Sujawal (76,737.93 ha). These are published portal rankings, not field-plot measurements.

The province-filtered national-statistics route also returned a Balochistan summary: coverage_2019 238,322.35 ha; coverage_2025 243,162.14 ha; reported afforestation 5,157.61 ha; reported deforestation 317.81 ha; reported stable forest 238,004.53 ha. The arithmetic difference between the two coverage fields is +4,839.79 ha. The API also returned a Balochistan top-10 2025 forest-cover table (Ziarat first at 54,515.84 ha; Musakhel 28,881.49 ha; Kalat 25,987.90 ha; Awaran 22,008.59 ha; Quetta 17,809.78 ha) and a Sindh top-10 list (Thatta 80,317.96 ha; Sujawal 76,737.93 ha at the top). These are portal-derived mapped statistics, not plot measurements. All rows are preserved in the provincial JSON artifacts linked by the inventory.

The same GeoForestry application returned actual administrative district geometries for **Chagai** and **Washuk** when queried with the district parameter. Chagai returned one MultiPolygon (3,740 vertices; WGS84 envelope 60.8842–65.5133°E, 27.8845–29.8559°N) plus one district label point. Washuk returned one MultiPolygon (2,797 vertices; WGS84 envelope 62.7749–66.0301°E, 26.8933–28.7117°N) plus one label point. These are now archived as GeoJSON-like JSON feature collections and can support broad campaign geography. The label points are cartographic labels, not measured station coordinates. No candidate playa, Hamun-i-Mashkel survey polygon, GNSS point or access corridor is inferred from the district outlines.

These are SUPARCO's portal-derived summary values; the response does not provide forest plot measurements, per-pixel raster values, classification algorithm/version, validation split, error matrix or uncertainties. They are not field observations at the project's desert/volcanic analog sites.

A single request to the GeoForestry 2025 forest-cover vector tile endpoint returned one 12,896-byte Mapbox Vector Tile (z=0/x=0/y=0); a single biomass-raster tile endpoint returned one valid 256×256 PNG. These are only low-zoom tile samples, not a complete national vector or raster download. Both are catalogued as portal map outputs, not raw field measurements. The district-boundary route requires a district parameter; Balochistan/Washuk/Chagai queries are being checked separately.

Artifacts: [national forest stats JSON](../data/suparco/api_responses/geoforestry_forest_coverage_stats.json) · [top-10 district JSON](../data/suparco/api_responses/geoforestry_top_districts_2025.json) · [vector tile sample](../data/suparco/api_responses/geoforestry_forest_cover_2025_vector_tile.pbf) · [biomass raster tile sample](../data/suparco/api_responses/geoforestry_raster_biomass_2025_tile.png).

## Identified glacial-lake area time series — separate 84-lake inventory

SUPARCO's [20 May 2026 status report](https://space4climate.gov.pk/glacial-lakes-status-20th-may-2026/) says it was monitoring **84 total glacial lakes**, of which **15 were unfrozen** (18%). It publishes 15 identified lake IDs, districts, statuses, up to three satellite-image area measurements (6, 13 and 18 May 2026) and each lake's July 2025 maximum extent. Those 15 IDs and available area values are now transcribed into `may_20_2026_identified_lake_time_series` in the structured inventory. Missing values represented by a dash on the original page are stored as null, not imputed.

The 20 May 84-lake inventory is a distinct reporting cohort from the later PDGL bulletins that report 130, 131 and 115 locations. Do not merge the counts or infer one continuous population trend without reconciling source IDs and inventory definitions. The May 20 table has district/province and lake IDs but no per-lake coordinates in the accessible text; no spatial join has been invented. Surface area is not water depth, volume, discharge or moraine-dam stability.

Source: [Glacial Lakes Status 20th May 2026](https://space4climate.gov.pk/glacial-lakes-status-20th-may-2026/). The separate [11 May 2026 table](https://space4climate.gov.pk/status-of-glacial-lakes-in-pakistan/) also identifies an 84-lake monitoring programme and publishes 12 selected district-area rows.

## Field-work evidence found — but raw observations still missing

The [SUPARCO glacier gallery](https://space4climate.gov.pk/glaciers/) captions document:
- SUPARCO and the Institute of Tibetan Plateau Research collecting Karakoram ice cores;
- debris-cover field surveys at Barpu and Hoper glaciers;
- GPR ice-depth work at Biafo Glacier;
- a team heading to the Biafo accumulation area for in-situ data.

These captions establish that field campaigns are documented. The public page does not expose the underlying core/GPR readings, station IDs and coordinates, UTC measurement times, instrument serials/calibration, method/units, uncertainty, original survey logs or sample custody. A photograph caption is not a numeric observation record.

### Early APSCO project-scope presentation (2017)

A separate APSCO presentation at the 10th GEOSS Asia-Pacific Symposium (Hanoi, 18–20 September 2017) lists the “Forest Carbon Stock Assessment using Geospatial Technologies” project as a SUPARCO-led **Feasibility Study**. It describes baseline field measurements for above-ground forest carbon stock, a statistical algorithm using spectral and structural forest properties, and multispectral, L-band SAR and hyperspectral satellite inputs. It identifies selected dry-temperate Hindu Kush–Himalayan study areas in Swat, “Manshera” (the spelling in the slide) and Rawalpindi.

Source: [APSCO presentation hosted in the VNSC symposium repository](https://vnsc.org.vn/geoss-ap10/data/4%20Country%20Reports%2018.9/15.%20APSCO%20Presentation.pdf). This is early scope evidence, not a final georeferenced plot inventory. The later APSCO 2021 completion summary confirms field measurements over Pakistan study areas but does not establish that the 2017 districts correspond one-to-one to the final 2021 plot footprints. No raw field rows or coordinates are available from this presentation.

### APSCO's final report corroborates the SUPARCO field campaign

APSCO's 2021 Highlights records the **Forest Carbon Stock Assessment Using Geospatial Technologies** project as successfully completed under SUPARCO leadership after a Final Acceptance Review and workshop held 1–4 November 2021. It states that the project used field measurements over Pakistan study areas and that the final workshop presented the project report, above-ground carbon assessment algorithms and thematic maps with accuracy assessment. The same report's deliverable-review images include a fieldwork caption describing **DBH measurement of each tree in the plot**, and a slide labelled “Estimation of Forest Carbon Stock using Field Data” with regression diagnostics.

Source: [APSCO Highlights 2021, pages 26–29](https://www.apsco.int/upload/file/20220309/2022030916354818482.pdf). This provides independent institutional corroboration that SUPARCO's programme actually collected field measurements and produced field-based modelling outputs. It still does not expose the underlying numeric plot table, plot IDs/coordinates, raw sample files, per-record calibration or machine-readable uncertainty. The screenshots and project summary are not imported as raw observations. No SUPARCO/APSCO field value has been inserted into the ANALOG-X physical field ledger.

### SUPARCO forestry field-sampling study

SUPARCO's official [Forestry products page](https://suparco.gov.pk/products-services/forestry/) describes a Forest Carbon Stock Assessment using Geospatial Technologies project carried out with APSCO/member-state collaboration. It states that Gaofen optical and ALOS-2 PALSAR-2 imagery from 2019–2020 was processed and that field samples were collected for above-ground carbon estimation in **trees, shrubs, herbs and litter** in a Himalayan coniferous-forest study area. The page says a regression model was built from vegetation indices and texture features and reports overall accuracy greater than 80%.

This is stronger evidence of a real SUPARCO field-sampling methodology than a field photograph alone. However, the publicly accessible page does not expose the sample/plot table, GNSS coordinates, plot IDs, species/diameter/biomass measurements, field protocol, lab values, calibration, validation split, residuals or uncertainty. Therefore the stated accuracy is recorded as a claim in the institutional summary, not independently reproduced. No forestry sample has been imported into ANALOG-X's field ledger.

## Integration and evidence gate

The structured summary inventory is [`data/suparco/public_product_inventory.json`](../data/suparco/public_product_inventory.json), rendered in the [SUPARCO Evidence workspace](../suparco-evidence.html). The source registry keeps SUPARCO at `reference_only`: these are published summaries, not downloaded/decoded source raster/vector files.

The ANALOG-X physical ledger `data/field_validation/observations.json` remains `status: not_started`, with **zero** observations. No measurement is inserted as an ANALOG-X field observation unless it has a station/sample identifier, coordinates and accuracy, UTC time, method/instrument, calibration, units, repeat measurements and uncertainty, and original evidence. This specifically prevents satellite-derived glacier change, GPR/ice-core photos without readings, and modelled PM₂.₅ from being mislabelled as project field data.

## What is needed for full raw-data ingestion

For a direct portal import, the portal must expose a CSV/GeoJSON/shapefile/GeoPackage, WMS/WFS/ArcGIS FeatureServer, COG/GeoTIFF, STAC or API response with:
1. stable source IDs and schema/field definitions;
2. coordinates/geometry and CRS;
3. acquisition/measurement UTC time (not only article publication date);
4. units, nodata and quality flags;
5. sensor/instrument, processing version, calibration and uncertainty;
6. source lineage and reuse/licensing terms.

For actual field observations, retain instrument exports and sample/field sheets with GNSS positions, timestamps, calibration, repeated readings, uncertainty and chain-of-custody where applicable.

**Bottom line:** SUPARCO adds meaningful, dated Earth-observation evidence—particularly for Hispar/Hunza and glacier-hazard context. The public content reviewed does not provide the raw site-level field records required to close ANALOG-X's physical field-validation gate. Independent expert review, vehicle-specific rover testing and a mission-specific lunar illumination run are separate open gates.


## Interpreting the ANALOG-X field-observation count

The value `0` in the ANALOG-X field ledger is project-specific: no auditable physical observations collected at the four ANALOG-X candidate sites have been imported into `data/field_validation/observations.json`. It is not a claim that Pakistan has no field research. The inventory separately documents five SUPARCO/APSCO activity types: ice-core collection, debris-cover field survey, Biafo GPR ice-depth work, in-situ Biafo glacier data collection and above-ground forest-carbon plot sampling. Publicly reviewed pages and reports corroborate those activities, but do not expose the raw, georeferenced, timestamped and calibrated measurements needed to append them to this project's ledger. Keep institutional fieldwork documentation, remote-sensing observations and ANALOG-X site measurements as separate evidence classes.
