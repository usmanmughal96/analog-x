# ANALOG-X — Judge Quick Start

**Snapshot:** 16 December 2026 · **Status:** NASA Space Apps 2026 Global Nominee  
**Challenge:** [Identify Earth Locations that Analog the Permanent Moon Base Locations and Mars](https://www.spaceappschallenge.org/2026/challenges/permanent-moon-base-locations-and-mars/)

## The project in one sentence

ANALOG-X is an evidence-first Earth–Moon–Mars research and mission-rehearsal platform: it discovers and screens candidate Earth environments, links them to specific planetary science experiments, and makes the evidence gaps and analogy failure conditions visible rather than hiding them in a single similarity score.

## What to inspect first

1. **[Seven-slide demo](https://usmanmughal96.github.io/analog-x/demo.html)** — the fastest end-to-end overview. It is exactly seven slides.
2. **[Live platform](https://usmanmughal96.github.io/analog-x/)** — interactive evidence, candidate discovery, mission rehearsal and field-planning workspaces.
3. **[Challenge submission brief](CHALLENGE_SUBMISSION_BRIEF.md)** — concise statement of the research question, sites, datasets, methods, deliverables and limitations.
4. **[Methodology](METHODOLOGY.md)** — how Earth and planetary terrain are compared, which data are measured or metadata-only, and why results are not universal analogue probabilities.
5. **[Evidence snapshot in README](../README.md#evidence-snapshot--16-december-2026)** — machine-readable reports and current quantitative checks.

## How it answers the challenge

- **Planetary reference environments:** NASA Lunar Reconnaissance Orbiter LOLA and Diviner products support the Shackleton Rim terrain/thermal context; Mars MOLA and selected HiRISE/CTX products support Nili Patera and regional Mars reference work. Product coverage, QA and fitness-for-use are reported separately.
- **Earth discovery:** the Copernicus GLO-90 pipeline processed **26,475 / 26,475 land tiles** and evaluated **5,852,396 terrain windows**. It produces separate 1,200-candidate Moon and Mars terrain shortlists. This is a global terrain-screening inventory, not proof that the highest-ranked windows are valid analogues.
- **Environmental screening:** the committed land-cover enrichment processed **2,391 / 2,400** retained windows. Among the assessed windows, most fail the current exposed-surface screen. The exclusions are heuristic screening results, not false-analogue labels; climate proxies do not establish local field conditions.
- **Experiment-level use:** ten curated Earth environments and 41 site-specific experiment pathways connect geological, aeolian, cryosphere, terrain, spectral and human/robotic research tasks to the measurements needed next.
- **Pakistan field-rehearsal pathway:** Chagai, Hamun-i-Mashkel, Koh-i-Sultan and Hispar Glacier are candidate research environments with satellite and regional terrain context. They are not presented as physically validated planetary analogues.
- **From map to test:** the platform links discovery to task-specific protocols, a field evidence kit, mission-rehearsal scenarios and reproducible outputs.

## What makes the method different

The central question is not simply “which place looks most like Mars?” It is: **which experiment could be rehearsed at this Earth site, what evidence supports the comparison, where does the analogy break, and what should be measured next?**

ANALOG-X keeps terrain, climate, imagery, geology, thermal context and mission operations separate when their units, dates, resolutions or physical meanings are not comparable. It reports source provenance, observation support, data-quality caveats and unresolved evidence instead of presenting an unvalidated universal similarity percentage.

## Scientific boundaries — read these before interpreting rankings

- **No field validation is claimed.** The ANALOG-X physical field-observation ledger contains zero project-specific site measurements. The Pakistan candidates remain desk-evidence research leads.
- **No independent expert labels have been received.** The 96-case blinded terrain review packet and 41 ATFA site-track cases are prepared review materials; they contain zero returned external decisions. No AUC or validated analogue-accuracy claim is published.
- **Ranking integrity is not scientific accuracy.** Both 1,200-row target shortlists pass structural and ordering checks, but sensitivity analyses show that top-25 membership varies with feature weighting. The rankings are exploratory terrain screens.
- **Scale matters.** The cross-body terrain comparison is approximately 925 m support and cannot resolve rover-scale hazards, trafficability or site safety.
- **Metadata is not a measurement.** PDS/CMR catalogue records and MODIS browse images are distinguished from decoded science arrays. Diviner values are model-derived historical context, not in-situ temperatures or proof of accessible ice.
- **AI and quantum claims are bounded.** JEPA research architecture and a fail-closed QUBO bridge exist, but no ANALOG-X JEPA model has been trained or inferred. QAOA studies use finite synthetic cases; no QPU execution, speedup or quantum advantage is claimed. Hosted LLM/GeoAI inference is not enabled.
- **No NASA endorsement is implied.** ANALOG-X is an independent participant project, not NASA flight software, a landing-site certification or mission-safety system.

## Reproducibility and transparency

The repository publishes source registries, provenance manifests, processing scripts, validation reports, unit tests and workflow results. The [AI-use disclosure](AI_DISCLOSURE.md) explains the use of ChatGPT during ideation, code assistance, writing and presentation preparation, and distinguishes offline deterministic functions from optional hosted inference, which is not deployed.

## Judging alignment

The official 2026 NASA Space Apps rubric evaluates **Impact, Creativity, Validity, Relevance and Presentation**. The challenge brief specifically asks teams to explain both the similarities and the limits of Earth analogies, combine relevant Earth/Moon/Mars data, and connect findings to exploration tasks. This project is designed around those requirements; the evidence boundaries above describe what is delivered versus what still needs field or independent review.

Official references: [2026 challenge brief](https://www.spaceappschallenge.org/2026/challenges/permanent-moon-base-locations-and-mars/) · [Project Submission Guide](https://www.spaceappschallenge.org/resources/project-submission-guide/) · [Judging & Awards Guide](https://www.spaceappschallenge.org/resources/judging-awards-guide/).

---

This is a repository navigation aid for reviewers. It does not alter the official NASA Space Apps submission or represent a post-deadline resubmission.
