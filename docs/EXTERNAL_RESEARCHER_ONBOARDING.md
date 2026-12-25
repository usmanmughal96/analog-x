# External researcher onboarding — ANALOG-X

ANALOG-X is a public research prototype for task-specific Earth–Moon–Mars analog discovery and experiment planning. External researchers are invited to inspect, reproduce and critique the work. This page does not imply a formal institutional partnership, endorsement or completed external adoption.

## A sensible first contribution

1. Start with the [seven-slide project demo](https://usmanmughal96.github.io/analog-x/demo.html) and [research maturity / impact audit](RESEARCH_MATURITY_AND_IMPACT.md).
2. Choose one bounded workstream: USGS aeolian process reproduction, a selected lunar product QA check, the MEDA three-SOL derived-pressure pilot, ERA5 climate sensitivity or one Pakistan field-rehearsal protocol.
3. For the MEDA pilot, reproduce SOL 661, 1322 and 1979, preserve the PDS label units and time bounds, and inspect the two unexplained SOL 1322 pressure extremes plus the empty uncertainty column. Do not silently recode either issue.\n4. Pin the repository commit and source version. Preserve DOI, licence, retrieval date, byte count and source checksum where the data are downloadable.
5. Run the relevant test or script from the repository. Record environment, commands, warnings, exclusions and failed cases.
6. Submit a reproducible correction or comparison as a GitHub issue or pull request. Include the evidence and method; do not submit unsupported analogue labels.

## Data and contribution rules

- Preserve original source units, observation times, coordinate reference systems, quality flags and no-data values.
- Do not treat metadata, catalogue centres or browse imagery as field measurements.
- Do not infer a study footprint from a place name or point centroid.
- Do not relabel external USGS/USAP observations as ANALOG-X Pakistan field observations.
- Keep separate datasets separate until spatial/temporal support and measurement compatibility are demonstrated.
- Respect each dataset's licence and attribution. The repository MIT licence applies to project code, not third-party datasets.
- Do not submit personal, sensitive, access-controlled or unsafe field-travel information to public issues.

## Independent review status

The project has prepared 96 blinded terrain cases and 41 ATFA cases, but no external decisions have been returned. The review-invitation gate remains blocked until the project owner completes the reviewer data-handling notice with real custodian, secure contact, retention, authorised-access and compensation terms.

Do not send identifiable reviewer decisions, confidential material or personal data through public GitHub issues. Until the notice and a secure return route are complete, external researchers can provide public methodological critique and reproducible software/data corrections only.

## How to report a reproduction

Include:
- repository commit SHA and environment;
- exact data DOI, version, licence and source URL;
- input/output SHA-256 where applicable;
- command and test result;
- spatial and temporal scope;
- unresolved warnings and excluded records;
- whether the result agrees, disagrees or is inconclusive;
- the narrow claim supported by the reproduction.

A successful reproduction of a published Earth dataset is not, by itself, a validation of Earth–Mars or Earth–Moon transfer.

## Participation route

- [Open a public issue](https://github.com/usmanmughal96/analog-x/issues) for a reproducible bug, source correction or method question.
- [Propose a pull request](https://github.com/usmanmughal96/analog-x/pulls) for code, tests or documentation with a clear evidence trail.
- Review the [scientific validation gap register](SCIENTIFIC_VALIDATION_GAP_REGISTER.md) before proposing new claims.
