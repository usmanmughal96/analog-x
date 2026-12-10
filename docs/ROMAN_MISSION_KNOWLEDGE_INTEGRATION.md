# Roman Mission Knowledge Integration

**Status:** pinned external engineering-reference catalogue implemented. No Roman payload is copied into the operational science layer, and no Roman numerical parameter is used as a lunar/Mars physical input.

## Source snapshot

The upstream [Roman Technical Information repository](https://github.com/RomanSpaceTelescope/roman-technical-information) is pinned to commit [`14a9b0c98b0da723d0f2e4c6277956183c1fdd06`](https://github.com/RomanSpaceTelescope/roman-technical-information/commit/14a9b0c98b0da723d0f2e4c6277956183c1fdd06), release `1.6.0`, whose upstream `LICENSE.md` declares CC0 1.0 Universal. The catalogue contains 22 selected source entries, from a 123-file repository tree: Observatory, Wide Field Instrument and Coronagraph technical information.

The machine-readable catalogue is [`data/mission_knowledge/roman_technical_reference.json`](../data/mission_knowledge/roman_technical_reference.json). It records commit-pinned source URLs, formats, purposes, possible ANALOG-X engineering uses, evidence state and non-use limits.

## What is useful to ANALOG-X

| Roman source family | Useful capability pattern in ANALOG-X | Boundary |
|---|---|---|
| Mission/observatory YAML | Versioned mission, spacecraft and instrument capability registry | Roman-specific values are not lunar/Mars mission constants |
| OEM ephemerides | CCSDS OEM parser fixtures, UTC/frame provenance and scenario handling | The supplied files are Roman launch scenarios, daily step, Earth J2000; not an operational lunar/Mars ephemeris |
| Roll angles, Sun/SASS vectors and visibility | Pointing constraints, solar-exclusion geometry, field-of-regard examples | Selected declinations/assumptions; not a live target-visibility API |
| Slew/settle tables | Scheduling model that charges task transitions and instrument setup time | Numerical values are not reusable for a rover, lander or another spacecraft |
| WFI detector performance | Example of instrument QA, detector serial mapping, temperature/test-condition provenance and persistence/noise/QE metadata | Roman WFI detector results do not calibrate ANALOG-X field instruments |
| WFI imaging/spectroscopy response | Filter, effective-area, PSF, sensitivity, dispersion and background metadata | Do not assume equivalence with Sentinel-2/HLS or field VNIR/SWIR sensors |
| Coronagraph detector/filters/observing modes | Structured instrument-mode registry examples | Coronagraph observing geometry is not surface illumination or landing geometry |

### Strongest integration opportunities

1. **Mission knowledge layer.** Make the selected Roman tables queryable by the Evidence Library, with a source hash and exact upstream revision attached. This tests how ANALOG-X will ingest technical manuals, telemetry formats and engineering tables for other missions later.
2. **Operations planner schema.** Use Roman slew/settle and roll/visibility tables as test fixtures for a generic planner schema: action, time cost, pointing/attitude constraints, power/thermal constraints, instrument mode, calibration state and source revision. Do not reuse Roman timings as Moon/Mars numbers.
3. **Ephemeris and time parser.** Add validation fixtures for CCSDS OEM headers, time systems, reference frames, interpolation step and source-scenario labels. Real lunar illumination still uses NAIF SPICE kernels and lunar terrain data; Roman OEM files are only parser fixtures.
4. **Instrument QA patterns.** Use the WFI performance tables to demonstrate how sensor response, persistence, noise, temperature and calibration context should remain attached to observations. Actual Analog-X instruments still require their own calibration certificates and response curves.
5. **Agent tools.** The Space Intelligence Council can call a read-only `search_mission_knowledge` tool for Roman references when the question concerns observatory operations or instrument engineering. The tool must label this as cross-mission engineering context and must reject use as a planetary surface evidence source.

## Why this must remain separate from planetary evidence

Roman is an astronomical observatory at Sun-Earth L2. Its orbit, roll, slew and detector characteristics do not directly describe lunar surface illumination, Martian terrain, Earth site geology, field GNSS accuracy or Diviner calibration. The catalogue therefore assigns all entries the evidence state `reference_only` and declares no scientific claim support.

The upstream Observatory README describes the OEM examples as four launch scenarios, daily step size and Earth J2000 coordinates; it also notes that these files do not significantly affect target visibility and may be useful for other studies such as parallax. The WFI performance README says its detector measurements were obtained under specific 95 K laboratory and 89.5 K TVAC2 conditions. Preserve those conditions when discussing or using those values.

## Reproducibility and refresh

- The catalogue is pinned to an exact Git commit and upstream release version.
- Links use the pinned commit, not `main`.
- Before refresh, compare the new upstream tag/commit, README update histories, field schema, license and numerical changes.
- A refreshed catalogue must be reviewed and regenerated; do not silently move to latest or update the current pin in a live mission analysis.
- The Roman catalogue is metadata/reference only; no PyYAML/Astropy dependency or upstream repository is installed in the production API or Worker.

## Sources

- [Roman Technical Information repository](https://github.com/RomanSpaceTelescope/roman-technical-information)
- [Pinned upstream commit](https://github.com/RomanSpaceTelescope/roman-technical-information/commit/14a9b0c98b0da723d0f2e4c6277956183c1fdd06)
- [Pinned README](https://github.com/RomanSpaceTelescope/roman-technical-information/blob/14a9b0c98b0da723d0f2e4c6277956183c1fdd06/README.md)
- [Pinned license](https://github.com/RomanSpaceTelescope/roman-technical-information/blob/14a9b0c98b0da723d0f2e4c6277956183c1fdd06/LICENSE.md)
- [Pinned Observatory data index](https://github.com/RomanSpaceTelescope/roman-technical-information/tree/14a9b0c98b0da723d0f2e4c6277956183c1fdd06/roman_technical_information/data/Observatory)
- [Pinned WFI performance index](https://github.com/RomanSpaceTelescope/roman-technical-information/tree/14a9b0c98b0da723d0f2e4c6277956183c1fdd06/roman_technical_information/data/WideFieldInstrument/FPSPerformance)
