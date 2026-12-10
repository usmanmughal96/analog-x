# ANALOG-X CrewOps: EVA science-rehearsal specification

**Release status:** first offline tabletop prototype; not certified astronaut training or flight software.  
**Scope:** rehearse science-task planning, observation records, sampling metadata, tool awareness, human–robot handoffs and debriefs in an Earth analog research context.

## Why this module exists

Planetary surface science requires crews to combine geology knowledge, observations, navigation, tools, sample documentation, communications and operational coordination. NASA's Artemis geology-training material describes field skills, science objectives, traverses, observations, camera use, cue cards, tools, logistics and data/sample handling as integrated training elements. See the NASA Artemis geology training presentation (28 May 2025): https://ntrs.nasa.gov/api/citations/20250004946

CrewOps takes that human-science workflow as its design context. It is not attempting to reproduce an astronaut training system, EVA suit simulator, mission control system or NASA procedure.

## First prototype capabilities

- Two versioned tabletop scenarios: lunar field geology and Mars aeolian-process documentation.
- Editable task selection and duration assumptions.
- Per-task roles, tools and scientific purpose.
- A time-budget check and explicit over-budget warning.
- A rehearsal task log with completion status.
- Injected information-quality and instrumentation interruptions.
- A debrief JSON export with UTC timestamp, task completion and lessons learned.
- Browser-local operation; no account or upload service.

## Research hypothesis

A structured, evidence-aware rehearsal that links a planetary science objective to task sequence, tools, station observations and data-quality decisions may improve the completeness and traceability of analog field records.

This hypothesis is not yet tested. A future evaluation should compare the completeness, error rate, time and reviewer-rated quality of field records produced with and without the CrewOps workflow. Participants should be appropriately trained; the protocol should be reviewed by human-factors and field-science specialists.

## Planned research increments

1. Validate task wording and cue cards with field geologists and planetary science educators.
2. Add suited-task and glove-use usability tests only with an appropriate training partner and approved test protocol.
3. Add a rover handoff data contract and replayable sensor observation packets.
4. Add time-tagged image, waypoint and sample identifiers linked to the existing Field Evidence Passport.
5. Test communication-delay and disconnected-operation scenarios using synthetic delays, clearly marked as simulations.
6. Evaluate crew workload using an established, approved instrument selected with human-factors researchers; do not invent a workload score.
7. Obtain institutional ethics and safety review before collecting participant performance data.

## Explicit non-goals

CrewOps does not provide medical advice, life-support procedures, EVA safety limits, suit-control instructions, real-time navigation commands, mission authorization or astronaut proficiency certification. Earth terrain metrics in ANALOG-X are not route-safety evidence. A tabletop completion percentage is not a human-performance certification.

## Source and governance

- NASA Artemis geology-training presentation, 28 May 2025: https://ntrs.nasa.gov/api/citations/20250004946
- NASA report, Preparing for Lunar Exploration: Geology and Field Training for Astronauts: https://ntrs.nasa.gov/citations/20220010492
- NASA Spacewalking Tools educational resource: https://www.nasa.gov/suits-and-rovers/spacewalking-tools/

All task durations in the scenario manifest are illustrative planning assumptions. They must be calibrated through a suitable study before being used for operational planning.

## Crew decision chronology and delayed-response rehearsal

The task log now records task completion/incompletion events with UTC timestamps and elapsed seconds from the tabletop start. The exported debrief preserves this chronology separately from the planned task durations.

Both initial scenarios include an illustrative delayed-ground-response interruption. It teaches participants to preserve unresolved questions, uncertainty and decision dependencies in the record. It is not an EVA communications protocol, authority model, flight procedure or instruction to continue real operations without ground support.

## Candidate-linked rehearsal context

CrewOps can optionally link a tabletop scenario to one of the curated ANALOG-X candidate records in `data/agents/candidate_catalog.json`. The debrief captures the candidate ID, display name, country, catalogue status, target tags, documented rehearsal tasks, evidence-status notes and catalogue generation timestamp.

The link is deliberately advisory. Candidate records are research leads, not confirmed analogs, field-access permissions, safety approvals, physical measurements or mission-authorized training locations. The task sequence is not automatically changed by the candidate selection. Participants still need a site-specific, approved field protocol before any real-world activity.


## Shackleton south-pole evidence rehearsal

The third tabletop scenario links lunar south-pole science rehearsal to evidence already processed by ANALOG-X. Four source cards and the exported debrief preserve source identifiers, spatial support and interpretation limits:

- **NASA GSFC PGDA LRO–LOLA Site04:** the 5 m/pixel product bundle aligns elevation, LDEC return count, source slope, elevation RMS error and slope RMS error on a 3,200 × 3,200 grid. It covers a bounded approximately 16 km Site04 area, not the full 29.6 km Shackleton study window. It is not a rover hazard or route-safety assessment.
- **NASA LROC WAC illumination:** the 100 m/pixel layer is historical illumination context from 2010–2011 observations. It is not a future mission-window forecast. A mission-specific run still requires an operator-supplied UTC interval, pinned SPICE kernels and terrain-horizon modelling.
- **NASA Diviner PRP V2.0:** the local Shackleton selection contains 6,823 triangular elements. Thermal and ice-stability values are model-derived. QA accounting distinguishes 2,812 valid numeric ice-depth values, 2,514 source-censored values (-999 means the calculated depth exceeds 2.8738 m) and 1,497 invalid or unreadable values. This is not a direct ice detection, concentration, purity, accessible-resource or reserve estimate.
- **Mapped PSR comparison:** the PGDA inventory and LROC South Pole PSR Mosaic companion product have high geometric overlap in the study window, but share LOLA / horizon dependencies and differ in support, digitization and filtering. Cross-product consistency is not independent sensor ground truth; mapped shadow is not detected water ice.

The page displays four source cards, links to local data records and source products, and copies the evidence snapshot into exported rehearsal debriefs. The panel is hidden for scenarios without an attached evidence pack. The Site04 5 m reproducibility record is included in the refreshed offline data cache.

This is a tabletop exercise only. It does not generate a mission timeline, landing-site recommendation, safe traverse, astronaut proficiency result or NASA-approved procedure. Task durations are planning assumptions. Real human-factors evaluation, task validation and operational use require qualified partners, institutional review and approved procedures.


## Mars science autonomy and delayed-ground rehearsal

The fourth CrewOps scenario is a tabletop exercise in crew science autonomy, not a flight procedure. It uses an illustrative **22-minute one-way** Earth–Mars delay setting, within NASA's public trajectory-dependent range of about 4–24 minutes. A separate blackout interruption helps the team practise preserving local observations and open questions when no immediate ground response is available. The scenario does not calculate a mission trajectory, actual link schedule, relay availability or blackout duration.

The eight tasks cover communication assumptions, science prioritisation, decision boundaries, traceable observation capture, anomaly triage, blackout rehearsal, a compact delayed science handover packet and debrief. The handover preserves source identifiers, uncertainty, alternatives and outstanding questions. The scenario deliberately avoids scoring crew proficiency or declaring mission readiness.

NASA references:

- [NASA Space Communications: 7 Things You Need to Know](https://www.nasa.gov/missions/tech-demonstration/space-communications-7-things-you-need-to-know/) — public overview of Mars light-time delay.
- [Mars Communications Disruption and Delay](https://www.nasa.gov/wp-content/uploads/2024/01/mars-communications-disruption-and-delay.pdf) — technical analysis of trajectory-dependent disruptions and delay.
- [NASA Human Research Program: Distance from Earth](https://www.nasa.gov/hrp/hazard-distance-from-earth/) — crew autonomy and self-sufficiency context.

These sources inform the rehearsal assumptions only. They do not validate a crew-training curriculum or a specific future mission plan.


## Structured delayed-ground science handover

The debrief now includes two explicit fields before export: the declared decision envelope (what the exercise brief already permits versus what must be deferred) and unresolved science questions for ground review. The exported JSON carries a structured `science_handover_packet` with task/incident chronology, communication assumptions, evidence-source manifest and unresolved questions.

The packet state is `local_draft_ready_for_ground_review` only when both decision-envelope and open-question fields contain text; otherwise it is marked `local_draft_incomplete`. In either case, `transmission_status` is always `not_transmitted`. The packet is a local tabletop artifact, not a real communications link, mission authorization, flight plan or record of astronaut performance.


## Communication delay display

When the Mars science-autonomy scenario is selected, CrewOps displays its illustrative one-way delay, the corresponding minimum round-trip signal time and NASA's public one-way delay range. The display is hidden for other scenarios. It does not add ground processing or reply time, calculate a trajectory, model relay coverage or predict an outage. The values are an exercise aid only and do not authorize a crew decision.


## Spatial observer-grid sensitivity

The local-horizon model keeps its original **3 × 3 (nine observer)** default for backwards compatibility. The command-line option `--observer-grid` now allows a deterministic 5 × 5 (25 observer) or 7 × 7 (49 observer) sensitivity run over the same cached 5 m Site04 tile:

```bash
python scripts/model_shackleton_mission_illumination.py \
  --start-utc "2027-01-01T00:00:00Z" \
  --end-utc "2027-01-08T00:00:00Z" \
  --step-minutes 30 \
  --observer-grid 5
```

The output records the grid dimensions and each observer position. The larger grids increase local-horizon sampling density, not the source DEM's spatial coverage: Site04 remains a bounded approximately 16 km subset of the broader study area. A grid run still needs an operator-supplied interval; this repository does not invent a mission date. Larger grids increase runtime and do not establish complete site-wide illumination, traverse safety, mission suitability or astronaut proficiency. Compare 3 × 3, 5 × 5 and 7 × 7 outputs as a spatial-sampling sensitivity diagnostic before describing any result as stable.
