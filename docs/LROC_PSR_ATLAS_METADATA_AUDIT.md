# LROC South Pole PSR Atlas metadata audit

**Reviewed:** 29 November 2026  
**Scope:** metadata semantics and product lineage relevant to ANALOG-X's Shackleton Site04 PSR geometry comparison.

## Primary source records

- [Shackleton PSR Atlas record: SP_896450_1282030](https://lroc.im-ldi.com/atlases/psr/SP_896450_1282030)
- [LROC Permanently Shadowed Regions Atlas listing](https://lroc.im-ldi.com/atlases/psr/list)
- [LROC South Pole 10 m/pixel PSR Mosaic product description](https://data.lroc.im-ldi.com/lroc/view_rdr/NAC_POLE_PSR_SOUTH)

## Shackleton Atlas metadata as published

The Shackleton detail page publishes:

| Field | Published value |
|---|---:|
| PSR ID | SP_896450_1282030 |
| Lunar feature | Shackleton Crater |
| Centroid latitude | -89.645° |
| Centroid longitude | 128.203° |
| Area | 233.698 km² |
| Perimeter | 70.320 km |
| Pixel scale range | 20–20 m/pixel |
| Coverage (%) | 65 |
| Data Quality | 1 |

The Atlas list page exposes **Coverage (%)** and **Data Quality** as separate columns. The Atlas metadata PDF's Table 1 now resolves the Coverage definition: it is the **percent of the PSR with quality NAC coverage**, and quality coverage means image areas in which features are identifiable. Therefore the published value 65 is an image-coverage descriptor for the PSR record. It is not the percentage of the PSR in permanent shadow, percentage ice-bearing area, uncertainty, probability or an operational-coverage guarantee. The metadata table does not define the separate numeric **Data Quality** field or its allowed values. The Shackleton value 1 must therefore remain a literal catalogue field: do not interpret it as high quality, low quality, pass/fail, a probability, or a score.

The Atlas entry's centroid is metadata. A centroid falling inside an ANALOG-X AOI is a point-in-polygon check; it is not evidence that the Atlas record's full boundary intersects the AOI. Do not substitute the catalogue area or perimeter for a source polygon.

## LROC South Pole PSR Mosaic lineage

The LROC product description reports that the South Pole mosaic uses long-exposure NAC images and explains that the images undergo dark subtraction, linearization and calibration. The page also notes that the images were map-projected onto a LOLA polar digital terrain model using LOLA crossover-corrected ephemeris and were not controlled.

For the companion shapefile, the page says it is a digitization of south-pole PSRs larger than 5 km² from the images created by the cited PSR-mapping work. The page describes horizon analysis using polar DTMs at 60 m/pixel for 82°S–90°S and 120 m/pixel for 81°S–82°S. These are source-method details for the companion vector product; they are not a claim that the shapefile itself has 60 m or 120 m positional accuracy.

Keep distinct:
- the 10 m/pixel mosaic imagery;
- the companion shapefile's >5 km² selection and digitization description;
- the LOLA-based topographic/horizon inputs used in PSR delineation;
- the separate PGDA mapped-PSR vector product processed by ANALOG-X.

## Interpretation of the ANALOG-X comparison

ANALOG-X's reported PGDA/LROC union IoU of 0.954261 is a projected map-plane polygon-overlap statistic for the declared Shackleton AOI. It supports geometric consistency between the two mapped products over that window.

It is not independent-sensor validation: both mapped products use LOLA-derived topographic or horizon information in their lineage, even though the LROC mosaic also uses NAC imagery. It does not establish water ice, ice abundance, ice thickness, resource accessibility, permanent future shadow, a safe landing area or rover traversability.

## Remaining clarification

1. Obtain an authoritative LROC/ASU data dictionary or written clarification for the Atlas Data Quality code.
2. Confirm the exact definition and denominator of Coverage (%) before interpreting it quantitatively.
3. Obtain independent lunar-cartography review of the AOI, source-product lineage, coordinate conventions and polygon comparison.
4. Continue to treat mission-date illumination and rover/mission suitability as separate evidence gates.

## Recommended release wording

> ANALOG-X compared the PGDA mapped-PSR inventory with the LROC South Pole companion PSR vector product over the Shackleton study window and found strong geometric consistency (union IoU 0.954261 in the shared projected map plane). The LROC Shackleton Atlas entry publishes Coverage = 65 and Data Quality = 1; the public record pages inspected do not define the numeric Data Quality code. The comparison does not establish water ice or operational suitability.


## Metadata PDF clarification — 10 December 2026

The publisher's [PSR Atlas metadata PDF, section 3.1, Table 1](https://lroc.im-ldi.com/atlases/psr/psr.pdf#page=15) explicitly defines Coverage (%) as “Percent quality NAC coverage of PSR” and clarifies that quality NAC coverage areas have identifiable features. This resolves the meaning of the 65% field: it measures image coverage quality for the PSR polygon, not illumination frequency, ice occurrence or safety.

The same metadata table does not define the Atlas's separate Data Quality field. The page continues to publish Data Quality = 1 for Shackleton, but neither the field table nor the Shackleton record explains the code's semantics or permitted values. Do not borrow the unrelated DATA_QUALITY_ID bitmask from another LROC PDS product family. Keep this Atlas-specific code uninterpreted until LROC/ASU supplies an Atlas-specific dictionary or written clarification.

**Release state:** Coverage semantics resolved from the official Atlas metadata PDF; Data Quality code semantics remain unresolved.
