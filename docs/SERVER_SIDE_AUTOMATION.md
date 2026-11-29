# ANALOG-X server-side automation and continuity

## Purpose

ANALOG-X uses GitHub-hosted runners for bounded maintenance and evidence-integrity checks. These runs execute independently of the project owner's laptop: closing the browser, shutting down the laptop or losing the local network does not stop a GitHub Actions run already executing on GitHub infrastructure, nor remove its scheduled triggers.

This is a **scheduled maintenance system**, not one uninterrupted process and not an autonomous AI software engineer. Each run starts, performs a finite checklist and exits. The next scheduled trigger starts a new run. GitHub may delay scheduled starts during busy periods; cron times are targets, not an exact-start SLA.

## Active workflows

| Workflow | Trigger | Scope | Repository writes |
|---|---|---|---|
| `server-continuity-watch.yml` | Every two hours at minute 23 UTC; relevant pushes; pull requests; manual dispatch | JavaScript syntax, project/data contracts, field-ledger validation, source inventory validation, backend smoke test, live Vercel API/CORS, protected endpoint, published Pages routes and seven-slide demo | Read-only |
| `analogx-copilot-research.yml` | Daily at 22:15 UTC (03:15 Pakistan time); relevant backlog/prompt/workflow pushes; manual dispatch | Optional GitHub Copilot CLI run: one bounded public-source research and repository improvement task, with a per-response soft credit cap, one continuation, no shell tool, path allowlist, deterministic validation and draft PR | Disabled until the owner enables Copilot Free and sets `COPILOT_AGENT_ENABLED=true`; uses short-lived `GITHUB_TOKEN` with `copilot-requests: write`; creates draft PRs only, never merges/deploys |
| `build-provenance-manifest.yml` | Daily at 20:17 UTC (01:17 Pakistan time); relevant science/code/data pushes; manual dispatch | Deterministic science tests, field/source validation, SHA-256 reproducibility manifest and quantitative-validation readiness report | Writes only generated manifest/report files when changed |
| `audit-suparco-public-portals.yml` | Daily at 20:37 UTC (01:37 Pakistan time); audit-code/workflow pushes; manual dispatch | Bounded SUPARCO endpoint discovery and portal-access report | Updates only `data/suparco/portal_access_audit.json` when changed |
| `fetch-public-evidence.yml` | Daily at 21:05 UTC (02:05 Pakistan time); relevant script/workflow pushes; manual dispatch | NASA EPIC image metadata/context, public Sentinel-2 scene discovery and bounded Pakistan site quicklooks | Updates only the data paths named in that workflow |
| `pages.yml` | Pushes and pull requests to `main`; manual dispatch; completion of a successful provenance, SUPARCO-audit or public-Earth-observation workflow on `main` | Full application contract checks, backend smoke test/container build, live API/CORS, authenticated ephemeral API round-trip, workflow YAML and browser-script validation; deploys Pages after successful validation | Deploys the static site; does not commit application changes |

All repository data-writing workflows share the `analogx-repository-data-publish` concurrency group with queued, non-cancelling execution to avoid overlapping commits. The continuity watch is read-only.

## Credentials and access boundaries

- Workflows use the short-lived, repository-scoped `GITHUB_TOKEN` issued by GitHub Actions with only the permissions declared in each workflow. No personal access token was copied from ChatGPT or stored in the repository by this setup.
- The connected GitHub App authorization used by ChatGPT remains subject to its own connection status and permissions. This automation does not grant ChatGPT permanent repository access.
- The Pages workflow uses the existing `ANALOGX_API_BEARER_TOKEN` Actions secret only for its ephemeral production POST/GET/DELETE smoke test. It skips that test with a warning when the secret is not configured; it never writes a scientific field observation.
- Automated checks never fabricate field measurements, independent reviewer labels, mission illumination values or rover-safety conclusions.

## What happens on failure

A failing check marks that GitHub Actions run as failed and the next scheduled run tries again. The workflow does not silently promote failed checks or overwrite scientific evidence. GitHub Actions run history is the durable execution log; notifications depend on the repository/account's GitHub notification settings.

## Limits

This automation does not keep a ChatGPT conversation alive, open a new conversation when context fills, or give a model continuous access to a cloud shell. The optional Copilot CLI workflow is a separate GitHub-hosted agent using the repository owner's Copilot Free allowance; it is not GPT-6 and does not reuse a ChatGPT subscription. It performs one bounded task per run and submits a draft PR for human review. It is disabled until the owner completes the Copilot Free and zero-overage-budget setup documented in [COPILOT_FREE_AUTONOMY.md](COPILOT_FREE_AUTONOMY.md).

## Operations

- [Continuity watch runs](https://github.com/usmanmughal96/analog-x/actions/workflows/server-continuity-watch.yml)
- [Provenance/readiness runs](https://github.com/usmanmughal96/analog-x/actions/workflows/build-provenance-manifest.yml)
- [SUPARCO audit runs](https://github.com/usmanmughal96/analog-x/actions/workflows/audit-suparco-public-portals.yml)
- [GitHub Actions overview](https://github.com/usmanmughal96/analog-x/actions)
