# ANALOG-X agent harness implementation report

**Report date:** 2026-12-29  
**State:** draft PR open; human review required  
**Pull request:** https://github.com/usmanmughal96/analog-x/pull/170  
**Branch:** \`agent/agent-harness-security-handoff-20261229\`  
**Base commit:** \`f541bdfec7cd45f259bdb8937d120c32ad1b023b\`  
**Code/tested head when checks were inspected:** \`8ea553daa972cf5bb3499de003c3b7c3f9ce589f\`

This is an engineering status report. It does not represent external scientific review, an agency endorsement, a validated planetary analogue, or mission certification.

## Research question

Which of the ten long-running-agent, cloud-agent, distributed-systems, coding-agent benchmark and software-factory practices improve ANALOG-X without overengineering a research prototype or weakening scientific and privacy controls?

## Findings from the ten references

1. **Anthropic — long-running harness.** Persist a concise handoff and progress report in the repository; each session reconstructs state from files and Git history rather than assuming the previous process survives.
2. **Cursor — cloud agent lifecycles.** Keep task/conversation state separate from the VM/workspace and the agent loop. A restarted runner should rebuild dependencies and resume from the handoff.
3. **Cloudflare — distributed agents.** Process memory is not durable state. Keep the current ANALOG-X Worker stateless and read-only; retries of model requests may repeat cost. Any future mutation needs an idempotency key and duplicate guard.
4. **OpenAI — Performance Factory.** Turn an alert into a bounded, traceable task with reproducible context, owner/reviewer and post-change checks. Reuse existing monitoring; defer a fully automated incident-orchestration service until there is a measured need.
5. **OpenAI — Pando Git backend.** Keep ordinary Git. ANALOG-X does not have the parallel repository scale that justifies a custom Git storage system.
6. **GitHub — Agentic Workflows.** Keep model/research execution read-only, validate proposed outputs, and move write operations into a separate job with narrow permissions and auditability.
7. **Uber — SWE benchmark.** Evaluate coding agents against real repository tasks and tests, with human acceptance, regression/rework and cost per accepted outcome. Do not assign an unsupported agent-performance score.
8. **Uber — Software Factory.** Track credits/cost relative to accepted changes and regressions, not raw token volume. Compare models on a fixed task set; bundled credits are not equivalent to a measured cash cost.
9. **Anthropic — parallel compiler experiment.** Parallelize only independent work with non-overlapping file ownership. Keep deterministic test oracles and cap concurrency; more workers do not solve a serial bottleneck.
10. **OpenAI — Codex workflow/harness practice.** Put the repository map, task boundaries, check commands, evidence rules and handoff format in versioned repository instructions so a new agent can self-check.

## Changes in PR #170

- Added root \`AGENTS.md\` with repository map, session start sequence, scientific/privacy rules, bounded-task ownership, retry/idempotency advice and verification commands.
- Added \`docs/AGENT_HANDOFF.md\` and \`docs/agent_reports/latest.md\` as durable cross-session state and run-report records.
- Added \`docs/AGENT_ENGINEERING_PATTERNS_2026-12-29.md\` with the decisions above and the source references.
- Added \`scripts/package_agent_proposal.py\`: a standard-library-only text patch packager. It restricts paths to the project allowlist, limits file count and size, rejects binary/symlink/delete/rename changes and revalidates patches before publishing. It protects itself and its tests from autonomous modifications.
- Added \`tests/test_agent_proposal.py\` for allowlist, patch, deletion and packaging behaviour.
- Refactored \`.github/workflows/analogx-copilot-research.yml\` into a read-only research job and a separate publisher job. Only the publisher has repository/PR write permission; it does not call a model or execute the proposal. It opens a draft PR only. No auto-merge or auto-deploy.
- Updated \`.github/agents/analogx-overnight.md\` to read the handoff, inspect in-flight work, stay within one bounded task, and record actual results.
- Updated \`.github/workflows/pages.yml\` to run the new package-boundary tests.
- Added \`if: github.event_name != 'pull_request'\` to the authenticated production field-record round-trip step. PR code must not receive the production \`ANALOGX_API_BEARER_TOKEN\`; the normal read-only API health and CORS checks remain in PR validation.

## Existing reviewer system — reused, not duplicated

The repository already has a local-first 96-case blind terrain review desk, a separate 41-case ATFA review instrument, private multi-rater response import, agreement summaries, label provenance checks and an explicit release gate. These are review instruments, not received expert decisions.

The reviewer invitation gate remains blocked because the notice template has five owner-controlled fields that the agent cannot guess: custodian, secure contact route, retention/deletion period, authorised archive-access roles, and actual compensation/reimbursement arrangement. No identifiable reviewer has been solicited by this work. Raw reviewer returns remain outside Git. ATFA decisions and terrain labels remain distinct from physical field observations.

## Pull-request verification observed

The following GitHub Actions runs completed successfully for the tested code head:

- Pages app/science validation: https://github.com/usmanmughal96/analog-x/actions/runs/52384605635
  - \`python -m unittest tests.test_agent_proposal -v\`: passed.
  - GitHub Actions workflow YAML syntax validation: passed.
  - Independent-review release-gate audit: passed.
  - Live API health/catalogue/science-manifest/CORS checks: passed.
  - Production authenticated write/read/delete step: skipped because the run was a pull request; this is intentional so the production bearer secret is not exposed to PR code.
- Server-side continuity watch: https://github.com/usmanmughal96/analog-x/actions/runs/52384605623 — passed, including API/site health.
- Science Library retrieval/content audit: https://github.com/usmanmughal96/analog-x/actions/runs/52384605591 — passed.

These are software/CI checks only. They do not count reviewer responses, labels, physical observations, or scientific ground truth. The Vercel preview-deployment rate-limit message observed on an earlier branch head is separate from these passing repository/API validation runs.

## Deliberately not built

- No Cloudflare Durable Object or multi-day task queue: the current Worker does not own durable multi-session task state.
- No custom Git backend: standard Git and isolated branches are sufficient.
- No public intake for reviewer identities or raw returns; the owner privacy notice is incomplete.
- No autonomous merges, deployments, scientific labels, field observations, mission commands or reviewer invitations.
- No claimed benchmark gain, cost saving, accuracy improvement or reliability improvement; those require measured runs.

## Source references

- Anthropic, *Effective harnesses for long-running agents*: https://www.anthropic.com/research/effective-harnesses-for-long-running-agents
- Cursor, *What we've learned building cloud agents*: https://cursor.com/blog/cloud-agent-lessons
- Cloudflare Agents, *Long-running agents*: https://developers.cloudflare.com/agents/concepts/agentic-patterns/long-running-agents/
- Cloudflare Agents, *Filesystem*: https://developers.cloudflare.com/agents/tools/filesystem/
- OpenAI, *How OpenAI's Performance Factory keeps ChatGPT fast*: https://openai.com/index/how-openai-performance-factory-keeps-chatgpt-fast/
- OpenAI, *Scaling Git at OpenAI*: https://openai.com/index/scaling-git-at-openai/
- GitHub Agentic Workflows, *Safe Outputs*: https://github.github.io/gh-aw/reference/safe-outputs/
- Uber, *Uber SWE Benchmark*: https://www.uber.com/gh/en/blog/uber-swe-benchmark/
- Uber, *Running a Software Factory Efficiently at Uber Scale*: https://www.uber.com/us/en/blog/efficient-software-factory/
- Anthropic, *Building a C compiler with a team of parallel Claudes*: https://www.anthropic.com/research/building-c-compiler
- OpenAI Cookbook, *Iterating Development Workflows with Codex*: https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex

## Next actions

1. Human review and merge decision for PR #170.
2. Owner completion and verification of all five reviewer notice fields before any identifiable reviewer invitations.
3. After a few actual accepted agent PRs, create a fixed regression task set and record cost/credits, test outcomes, human acceptance, rework and regressions before comparing agents or models.
