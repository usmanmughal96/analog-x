# Engineering patterns reviewed for ANALOG-X (29 December 2026)

This is an implementation decision record, not a claim that ANALOG-X has achieved the reliability, scale or outcomes reported by the referenced companies. The source material was reviewed on 29 December 2026.

## What maps to this repository

| # | Source pattern | ANALOG-X decision |
|---|---|---|
| 1 | Anthropic long-running harness: initializer + incremental sessions + explicit progress artifacts | Adopt. Add repository-wide \`AGENTS.md\`, a compact durable handoff, and per-run reports. Each scheduled run owns one bounded backlog item and must leave the repository clean. |
| 2 | Cursor cloud agents: execution loop, machine/environment and conversation state have separate lifecycles | Adopt. Treat GitHub Actions run state, checked-out workspace and durable handoff separately. A new run rebuilds Node/Python dependencies; it reads the handoff rather than assuming a previous process survived. |
| 3 | Cloudflare agents as distributed systems: process restarts, durable state, replay and idempotency | Adopt the safety principle, not a new Durable Object. The current Worker is a stateless, read-only evidence/model proxy; GitHub issues/branches/artifacts hold longer work. Retrying a Worker request may repeat inference cost, so clients should not blindly retry expensive requests. Any future write action requires an idempotency key and duplicate guard. |
| 4 | OpenAI Performance Factory: task states, dispatch, event wake-ups, diagnosis, adversarial review, post-change verification | Adopt in stages. Existing scheduled monitoring and CI supply detection; the PR and handoff provide task continuity. Add a separate, idempotent failure-triage automation only when alerts need a durable owner/task. Keep human approval for scientific interpretation and code merge. |
| 5 | OpenAI Pando Git backend: scale parallel branch writes/reads while remaining Git-compatible | Do not build a custom Git backend. This repository is not operating at monorepo scale. Use normal Git branches, isolated proposals and serialized scheduled runs; the existing concurrency queue is the right level of coordination. |
| 6 | GitHub Agentic Workflows: read-only agent job; validated writes in a separate permission boundary | Adopt now. Split the Copilot workflow into a read-only research job and a publisher job that alone receives \`contents:write\` and \`pull-requests:write\`. Validate the patch and retain draft-PR plus human-review gates. |
| 7 | Uber SWE Benchmark: replay real merged-PR tasks; grade correctness and cost per task | Adopt the measurement design, not an invented score. Use real ANALOG-X regressions/merged changes as future tasks; measure deterministic test pass, human acceptance, rework, regression/revert, wall time and actual model-credit/cost data. No benchmark result is claimed until runs are collected. |
| 8 | Uber Software Factory: decompose spend, quality and outcome-denominated unit cost; compare models on fixed work | Adopt metrics only. Track cost/credits per accepted change, not raw tokens or total spend alone. Compare model changes on the same frozen task set; current included-Copilot credits are not a cash-cost measurement. |
| 9 | Anthropic parallel compiler: strong oracle tests, task partitioning and limits to concurrency | Adopt. Keep deterministic validators as the oracle; parallelize independent docs, tests or source audits only. One owner per file set; avoid competing edits to the same pipeline. |
| 10 | OpenAI Codex workflow/harness engineering: repository-native instructions, plans, checklists and self-verification | Adopt. Repository instructions now name the map, scientific boundaries, test commands, handoff format and independent publisher boundary. |

## Current reviewer-workflow status

The existing 96-case blind terrain desk, 41-case ATFA packet, private multi-rater importer, return validators and agreement summaries are already implemented. Raw reviewer returns contain identifiable information and stay outside Git in the private archive. The release gate currently blocks external invitations because the notice in \`docs/REVIEWER_DATA_HANDLING_NOTICE_TEMPLATE.md\` still contains five owner-controlled placeholders: custodian, private contact route, retention/deletion period, authorised archive-access roles and compensation arrangement. These must be completed truthfully by the project owner; agents must not guess them.

The public GitHub issue template is for non-sensitive technical feedback only. It is not a secure channel for names, affiliations, conflict declarations, private case keys or raw review returns. The reviewer desk's local JSON export must be sent only through a private channel disclosed in the completed notice. No response, label or field observation is created by this document.

## Implemented in the agent harness

- Standing repository instructions in \`AGENTS.md\`.
- Durable cross-session status template in \`docs/AGENT_HANDOFF.md\`.
- A documented pattern-to-repository decision matrix in this file.
- A text-only proposal packager with path, file-count, file-size, deletion, binary and symlink checks.
- A two-job Copilot workflow: the agent can read the repository and request Copilot inference but cannot publish; a separate job validates and opens a draft PR.
- Unit tests for the proposal allowlist and patch validation.

## Not implemented (deliberately)

- No Cloudflare Durable Object or background scheduler: the Worker does not own multi-day task state.
- No custom Git server: standard Git is sufficient at this repository size.
- No auto-merge, auto-deploy, model-generated scientific labels, reviewer invitations, or private-response upload to GitHub.
- No cost-saving, benchmark-accuracy or reliability improvement claim; these need measured runs.

## Primary references

1. Anthropic, *Effective harnesses for long-running agents*, 26 Nov 2025: https://www.anthropic.com/research/effective-harnesses-for-long-running-agents
2. Cursor, *What we've learned building cloud agents*, 2 Jun 2026: https://cursor.com/blog/cloud-agent-lessons
3. Cloudflare Agents docs, *Long-running agents*, updated 27 Oct 2026: https://developers.cloudflare.com/agents/concepts/agentic-patterns/long-running-agents/
4. Cloudflare Agents docs, *File system / resume runs after a restart*: https://developers.cloudflare.com/agents/tools/filesystem/
5. OpenAI, *How OpenAI's Performance Factory keeps ChatGPT fast*, 19 Nov 2026: https://openai.com/index/how-openai-performance-factory-keeps-chatgpt-fast/
6. OpenAI, *Scaling Git at OpenAI*, 2 Nov 2026: https://openai.com/index/scaling-git-at-openai/
7. GitHub Agentic Workflows, *Safe Outputs*: https://github.github.io/gh-aw/reference/safe-outputs/
8. Uber, *Uber SWE Benchmark: Scoring Coding Agents on Our Own Merged Pull Requests*, 16 Dec 2026: https://www.uber.com/gh/en/blog/uber-swe-benchmark/
9. Uber, *Running a Software Factory Efficiently at Uber Scale*, 27 Aug 2026: https://www.uber.com/us/en/blog/efficient-software-factory/
10. Anthropic, *Building a C compiler with a team of parallel Claudes*, 5 Feb 2026: https://www.anthropic.com/research/building-c-compiler
11. OpenAI, *Iterating Development Workflows with Codex*: https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex
12. OpenAI, *Harness engineering: leveraging Codex in an agent-first world*: https://openai.com/index/harness-engineering/
