# Pakistan field and geoscience evidence register

**Purpose:** distinguish actual field measurements and field-checked studies from remote-sensing context, catalogue metadata and regional geology. This register is deliberately conservative: a published study near a candidate area is not automatically an ANALOG-X field observation.

## Current finding

The public SUPARCO evidence already processed by ANALOG-X does not provide calibrated, sample-level physical measurements at the ten candidate windows. The EMIS service contains city/location-labelled geospatial records, but it does not expose station identity, instrument, calibration, method or measurement uncertainty needed to treat those records as field ground truth. The GeoForestry and Geo-Waterways services are map products, not in-situ field measurements.

However, the wider public literature and Pakistan data portals contain several useful **regional field evidence sources**. They can strengthen context and help design a field campaign, but none currently closes the candidate-site ground-truth gap.

## Source register

| Source | Field evidence / coverage | Access and current state | Safe use in ANALOG-X |
|---|---|---|---|
| [USGS Open-File Report 75-165: Kuchakki Hamun, Chagai](https://doi.org/10.3133/ofr75165) (1975) | Several hundred dry-lake soil samples; spot-test geochemistry for nitrates, sulfates, boron, magnesium and potassium; comparative weighted-qualitative values and isohaline maps | Public report; no sample-level machine-readable table or validated GNSS sample coordinates located in this pass | Historical, site-relevant geochemical context for the Chagai playa system. Do not treat qualitative weighted values as modern calibrated concentrations or use them as candidate labels |
| [Chagai alteration mapping and field inspection](https://geologica.gov.pk/volume8/29/04/2024/mapping-of-alteration-minerals-to-find-new-porphyry-copper-gold-targets-in-chagai-belt-balochistan-using-false-color-composite-spectr-alangle-mapper-field-sampling-and-spectral-measurement-technique/2245/) (2024) | 166-band ZY1-02D hyperspectral mapping over about 8,000 km²; 23 mineralization targets; field inspections at north of Saindak, Koh-i-Sultan and Durban Chah, with Cu-Au mineralization reported | Public article page; raw spectra, sample coordinates and lab assay tables were not located | Secondary evidence that some Chagai/Koh-i-Sultan areas have field-checked mineral alteration. It is not an aeolian sediment or rover-mobility validation dataset |
| [GSP / GEOLOGICA anomaly-18 geophysical survey, Nokkundi](https://geologica.gov.pk/volume9/25/07/2024/integrated-geophysical-exploration-on-aeromagnetic-anomaly-18-for-iron-and-copper-exploration-in-the-chagai-volcano-magmatic-arc-sw-pakistan/2674/) (2024 publication; 2023 investigation) | Magnetic and induced-polarization / resistivity Wenner field methods in the Nokkundi area; report describes volcanic rocks, sediments and ironstone intercalations | Public article page; raw geophysical grids, station coordinates and field logs not located | Regional subsurface/geology context only. Not a surface trafficability or soil-strength dataset |
| [ICIMOD: Debris cover glacier melt in the Karakoram, 2018–2019](https://doi.org/10.26066/RDS.1972940) and [associated field study](https://doi.org/10.1016/j.scitotenv.2020.141119) | Eight ablation stakes per glacier across clean ice and 0.5, 1, 2, 5, 10, 20 and 40 cm debris treatments; daily readings on Ghulkin, Hinarchi and Hoper; campaigns in Sep–Oct 2018 and Jul–Aug 2019 at about 2,700–2,800 m elevation | Dataset metadata is public and CC BY 4.0; RDS requires registration and data-use agreement before raw download. The associated paper is open access under CC BY-NC-ND. It reports 12 thermistors installed, but only two returned usable records. Raw payload not yet retrieved | Highest-priority regional cryosphere field dataset for debris/ice process comparison. The paper's measurements are lower-ablation-zone experiments on three Karakoram glaciers, not Hispar candidate-site observations or whole-glacier validation |
| [Pakistan Stratigraphy dataset v4.2.1](https://doi.org/10.5281/zenodo.21363991) (2026) | 405 geological units, 205 geolocated, 550 contacts and per-field source citations | Public machine-readable JSON/CSV under CC BY 4.0 | Geological context and source discovery. It is a curated stratigraphic compilation, not a set of new field measurements or calibrated sample assays |
| [Geological Survey of Pakistan Geodata Portal](https://geodata.gsp.gov.pk/en/discover/product-catalogue) | Public catalogue of geological maps, geochemical products and survey reports; catalogue currently lists 128 products | Public metadata and selected downloads; portal distinguishes open and restricted data. Each product needs its own licence, coverage and scale check | Search route for candidate-area maps and source reports. Do not treat catalogue count or map presence as field validation |
| [Hispar glacier remote-sensing study](https://nja.pastic.gov.pk/journals/index.php/IJEEG/article/view/14084) (2021/2023 issue) | Landsat and Sentinel-2 mapping of glacier area and supraglacial lakes from 1990–2019 | Public article; satellite-derived results, not raw in-situ stake observations | Historical remote-sensing context for Hispar; keep separate from field observations |

## Evidence classification

- **Direct field measurements, regional:** ICIMOD ablation stakes on Ghulkin, Hinarchi and Hoper. The paper documents daily stake readings over eight debris treatments and 2018/2019 field campaigns; only two of 12 thermistors yielded usable records. The raw dataset is registration-gated, not downloaded, and not at Hispar.
- **Direct field sampling, historical and qualitative:** Kuchakki Hamun USGS report. Several hundred samples are reported, but modern sample-level coordinates, raw assay tables and calibration details are not available in the accessible metadata.
- **Field-inspected remote-sensing/geophysical studies:** Chagai alteration mapping and Nokkundi anomaly-18. Their published results can support geological context, but the underlying measurement files were not located.
- **Remote-sensing or compiled geology:** Hispar glacier lake/area mapping and Pakistan Stratigraphy. These are not new physical observations by ANALOG-X.
- **ANALOG-X candidate-site observations:** zero verified physical observations at the project candidate windows. The field-observation ledger remains empty.

## Next ingestion actions

1. **ICIMOD Karakoram stake data:** obtain an authorized RDS account, accept the data-use agreement, download the DOI payload, record checksums and file schemas, verify stake coordinates and glacier identities, then add only as a regional field-reference layer. Do not relabel Ghulkin/Hinarchi/Hoper measurements as Hispar observations.
2. **Kuchakki Hamun historical report:** obtain the original USGS scan and inspect all maps/tables. If map georeferencing is feasible, digitize the isohaline contours as historical qualitative polygons with map-scale and georeferencing uncertainty. Do not fabricate sample-point coordinates or convert weighted spot-test values into modern concentrations.
3. **GSP anomaly-18 and Chagai field survey:** request or locate the original station tables, magnetic/IP grids, sample coordinates, spectral libraries and assay tables. Ingest only after source-specific licence and method/CRS review.
4. **Pakistan Stratigraphy:** retrieve the CC BY 4.0 release and use it as a source-cited geological context layer, keeping its compiled units distinct from measured field samples.
5. **Direct candidate-site field campaign:** for any claim about the candidate sites themselves, collect calibrated GNSS-located observations with documented instruments, methods, dates, units, calibration, sample custody and uncertainty. A reviewer must independently adjudicate any benchmark labels.

## Non-negotiable interpretation rules

- A regional dataset is not candidate-site ground truth.
- A published field inspection is not the same as a downloadable raw measurement.
- Historical qualitative geochemistry is not equivalent to calibrated quantitative laboratory assays.
- Remote sensing, geophysical inversion, geology maps and field measurements remain separate evidence types.
- No positive/negative labels, AUC, rover suitability, bearing strength, traction or route-safety claims are created by this register.
