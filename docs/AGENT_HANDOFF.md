# ANALOG-X durable agent handoff

This file is the small, persistent state passed between independent agent sessions. It is operational context, not scientific evidence. Git history and CI logs remain the source of truth for commits and test outcomes.

## Current handoff record

- **State:** draft-PR-open / human-review
- **Last updated (UTC date):** 2026-12-29 (exact update time not recorded)
- **Base commit:** \`f541bdfec7cd45f259bdb8937d120c32ad1b023b\`
- **Active task:** Apply selected agent-harness, durable handoff, idempotency, bounded parallelism, self-verification and least-privilege patterns to ANALOG-X.
- **Owner / branch / PR:** Repository owner review required; branch \`agent/agent-harness-security-handoff-20261229\`; draft PR https://github.com/usmanmughal96/analog-x/pull/170
- **Latest code/tested head at report time:** \`8ea553daa972cf5bb3499de003c3b7c3f9ce589f\`
- **Acceptance criteria:** Research/model job has read-only repository content permission; a separate non-model publisher job alone gets PR/content write permission; patches are text-only, path-allowlisted and bounded; project validators and packager tests pass; PR CI never receives the production API bearer token; no auto-merge, auto-deploy, synthetic reviewer labels or field observations.
- **Observed test results at report time:** Pull-request Pages workflow, server-side continuity watch and Science Library retrieval audit all passed for the tested head. Pages validation confirmed agent proposal package tests, workflow YAML parsing and the independent-review release gate. API health/catalogue/manifest/CORS checks passed. The authenticated production write/read/delete step was skipped on the pull-request event, keeping the production bearer token out of PR execution.
- **Open blockers:** PR #170 remains draft and requires human review. Five owner-controlled fields in the reviewer data-handling notice remain incomplete; external reviewer invitations remain blocked. No external reviewer decisions, independent binary labels or ANALOG-X project field observations are recorded. Do not invent or infer any of these.
- **Next action:** Review PR #170 and merge only after the owner is satisfied with the workflow permission boundary and tests. Separately, the project owner must complete and verify the five privacy notice fields before inviting identifiable external reviewers.

## Required update format for later runs

For each new run, update this record with:

1. **State:** queued, running, blocked, proposal-ready, draft-PR-open, human-review, merged, verified, or failed.
2. **Identity:** UTC timestamp, GitHub run URL/ID, base commit SHA, branch, and draft PR URL if one exists.
3. **Task:** one bounded backlog item and the reason it was selected.
4. **Changes:** exact paths changed and why; never summarize uncommitted or unverified work as done.
5. **Verification:** exact commands, pass/fail result, and links to logs/artifacts. Distinguish tests run before packaging from pull-request CI.
6. **Evidence state:** source URLs/IDs, product versions, units, spatial/temporal support, and what is not established.
7. **Blockers:** missing data, human decisions, privacy approvals, failed tools, or unresolved review comments.
8. **Next action:** one concrete action that can be taken by the next session without guessing.

## Session recovery procedure

- Read this handoff, the latest run report and the last eight commits.
- Inspect open pull requests and in-progress workflow runs before selecting new work.
- If an agent or runner failed, identify whether the failure was in task orchestration, execution environment, repository state, source service, or model request. Do not blindly repeat a potentially billable or side-effectful step.
- Re-run deterministic, read-only checks first. Reuse an existing proposal branch only when its base SHA and ownership are clear.
- Treat a missing handoff as missing information; reconstruct from Git history and Actions logs rather than inventing state.
