# ANALOG-X durable agent handoff

This file is the small, persistent state passed between independent agent sessions. It is operational context, not scientific evidence. Git history and CI logs remain the source of truth for commits and test outcomes.

## Current handoff record

- **State:** not started / update during a real agent run
- **Last updated (UTC):** not recorded
- **Base commit:** not recorded
- **Active task:** not recorded
- **Owner / branch / workflow run:** not recorded
- **Acceptance criteria:** not recorded
- **Observed test results:** not recorded
- **Open blockers:** independent reviewer invitations remain blocked pending completion and verification of the owner-controlled data-handling notice; reviewer decisions and project field observations remain zero until real returns are received and validated.

## Required update format

For each real run, replace the current record with:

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
- If an agent or runner failed, identify whether the failure was in the task orchestration, execution environment, repository state, source service, or model request. Do not blindly repeat a potentially billable or side-effectful step.
- Re-run deterministic, read-only checks first. Reuse an existing proposal branch only when its base SHA and ownership are clear.
- Treat a missing handoff as missing information; reconstruct from Git history and Actions logs rather than inventing state.
