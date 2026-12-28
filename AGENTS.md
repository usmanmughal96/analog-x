# ANALOG-X repository instructions for coding agents

## Start here on every fresh session

1. Run \`git status --short\` and \`git log -8 --oneline\`.
2. Read this file, \`docs/AGENT_HANDOFF.md\`, \`docs/AGENT_RESEARCH_BACKLOG.md\`, and the most recent \`docs/agent_reports/latest.md\` when it exists.
3. Read the relevant methodology, limitations, evidence-gap register, source registry, implementation and tests before changing anything.
4. Identify an existing open PR or workflow run that may already own the task. Do not duplicate in-flight work.
5. Write a brief plan with one bounded objective, affected paths, acceptance criteria, and tests before editing.

## Repository map

- \`README.md\`, root \`*.html\`, \`assets/\`: public site and browser experience.
- \`science/\`, \`data/\`, \`outputs/\`: science code, source data, and derived evidence. Treat \`data/\` as controlled evidence, not scratch space.
- \`backend/\`: FastAPI/API implementation and deployment adapters.
- \`agent-worker/\`: stateless Cloudflare Workers AI evidence-orchestration API. It is not a durable research-task queue.
- \`scripts/\`, \`tests/\`: validators, reproducible builders, importers and contract tests.
- \`.github/workflows/\`: scheduled acquisition, CI, monitoring and deployment automation.
- \`docs/\`: methods, research backlog, decision records and handoffs.

## Scientific and privacy boundaries

- Never fabricate or infer physical field observations, GNSS records, instrument readings, calibration, uncertainty, expert decisions, positive/negative truth labels, rover trials or mission inputs.
- Similarity, catalogue metadata, browse imagery, model output and literature review are not independent validation.
- Keep Moon and Mars evidence separate; preserve data resolution, coverage, spatial support, time window, units and source-family dependence.
- Keep ANALOG-X observations separate from institutional SUPARCO/APSCO activities.
- Do not commit reviewer identities, raw returns, private case keys, consent records or personal data. Reviewer responses stay in an owner-controlled private archive.
- The reviewer invitation gate is blocked until the project owner completes and verifies the five fields in \`docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md\`. Do not guess those fields or solicit identifiable reviews.

## Engineering and security rules

- Prefer deterministic scripts and tests over model-generated interpretation for measurable decisions.
- Keep one bounded work item per agent run. Parallelize only independent tasks with non-overlapping file ownership; do not have agents concurrently edit the same scientific pipeline or generated outputs.
- Use a dedicated branch per proposal. Never force-push, merge, deploy, change secrets, or change repository settings from an autonomous research run.
- Agent research is read-only with respect to GitHub writes. A separate publisher job may open a draft PR from a validated, allowlisted patch. Human review is required before merge.
- Keep tokens out of agent prompts, logs, artifacts and model-visible environments. Never print or inspect credentials.
- Retries must be safe: read-only lookups may be repeated; any future mutation must have an idempotency key or an explicit duplicate guard. Do not add external side effects to the stateless Worker.

## Verification commands

Use the narrowest relevant tests first, then the applicable project checks:

\`\`\`bash
node scripts/validate_project.mjs
python scripts/validate_field_observations.py
python scripts/validate_evidence_inventory.py
python -m unittest tests.test_field_observation_timestamps
python -m unittest tests.test_suparco_portal_audit
python -m unittest tests.test_agent_proposal
python -m py_compile scripts/*.py science/*.py
node --test agent-worker/tests/orchestration.test.mjs
\`\`\`

For backend changes, also run \`python backend/smoke_test.py\` with the test environment described in \`.github/workflows/server-continuity-watch.yml\`. Do not claim a check passed unless its result was observed.

## Required handoff before a session ends

Update \`docs/AGENT_HANDOFF.md\` and \`docs/agent_reports/latest.md\` with the actual UTC time, base commit, task state, files changed, commands and outcomes, links to evidence, unresolved blockers and the next bounded action. Mark unknown as unknown. Do not mark a phase complete because files exist or a workflow was merely configured.
