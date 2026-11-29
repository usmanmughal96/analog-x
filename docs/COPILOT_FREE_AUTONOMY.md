# Enable the optional Copilot Free overnight agent

This repository has an opt-in GitHub Actions workflow at `.github/workflows/analogx-copilot-research.yml`. It runs GitHub Copilot CLI on GitHub-hosted runners, not on the project owner's laptop. It uses the built-in Actions `GITHUB_TOKEN`; no OpenAI/Anthropic/Gemini API key, personal access token or browser cookie is stored.

## Required one-time setup by the repository owner

1. Activate **GitHub Copilot Free** for the same GitHub account that owns `usmanmughal96/analog-x`: [Copilot plans](https://github.com/features/copilot/plans). Copilot Free includes limited AI credits/agent usage and Copilot CLI access; the free plan uses automatic model selection, not a chosen frontier model.
2. Prevent paid overage before enabling automation. Open [GitHub Billing](https://github.com/settings/billing) → **Budgets and alerts** → create/edit a **Bundled AI credits budget** with the **whole personal account** as its scope and a **$0 USD budget for additional usage**. Select **Stop usage when budget limit is reached** if GitHub displays that control for this account-level budget. This is intended to block metered overage after the included Free allowance; do **not** create a $0 **user-scoped** AI-credit budget, because that can block included credits as well as paid usage. Confirm the account-scoped $0 overage budget is active and stops additional usage before enabling the repository variable. If the UI does not offer a reliable hard-stop for additional usage, leave the AI agent disabled. When included Free credits are exhausted, the Copilot job should stop/fail until the next monthly reset—do not raise the budget or enable additional usage. Review [AI usage](https://github.com/settings/billing) periodically.
3. In this repository, open **Settings → Secrets and variables → Actions → Variables → New repository variable**. Create:
   - Name: `COPILOT_AGENT_ENABLED`
   - Value: `true`
4. Run [ANALOG-X Copilot research agent](https://github.com/usmanmughal96/analog-x/actions/workflows/analogx-copilot-research.yml) once manually to verify your Copilot Free entitlement. The same workflow then runs daily at **03:15 Pakistan time** and when its research backlog/prompt changes on `main`.

No secret/token value needs to be pasted into GitHub Actions. GitHub mints a short-lived token for the workflow. In this personally-owned repository, GitHub documents that Copilot CLI usage via `GITHUB_TOKEN` is charged against the repository owner's Copilot seat; therefore it is bounded by that account's included free usage and its budget settings.

## What it does

Each run reads the research backlog, searches public HTTPS sources, studies repository methods/data/tests, chooses one achievable task and edits reviewable project files. The model step is restricted to repository file tools and public-source fetches; it receives no shell tool, and the job runs validators plus a changed-path allowlist after the model step. If checks pass, it opens or updates one **draft pull request** for human review. It does not merge or deploy. If a task needs fieldwork, external reviewer labels, an actual mission interval or rover experiments, it records the missing evidence rather than fabricating it.

The PR allowlist excludes `data/**`, `.github/workflows/**`, secrets and deployment settings. Existing deterministic Actions validators still run after normal merges to `main`.

## Limits

- This is not ChatGPT GPT-6 and does not reuse a ChatGPT Free/Plus subscription. Copilot Free chooses an available model automatically and its quota is limited.
- It is a scheduled, finite job (one task per run), not an always-on process, not an infinite self-prompting loop and not a persistent ChatGPT conversation.
- `--max-ai-credits=3` is a **soft per-response limit**, not a global billing guarantee. The run allows at most one autopilot continuation; these are workload limits, not a substitute for the $0 overage budget. The personal-account $0 additional-usage budget is the overage control; included Free credits can still be consumed by the agent.
- GitHub may delay cron starts during busy periods. If Copilot Free is not activated, or its included allowance is exhausted, the model step fails/skips; no paid fallback is configured.
- Draft PRs require human scientific review. No model output is counted as field observation, independent expert judgement or experimental proof.

## Relevant links

- [Copilot CLI in GitHub Actions](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli-in-actions)
- [Copilot billing in GitHub Actions](https://docs.github.com/en/copilot/concepts/agents/copilot-cli/copilot-cli-in-github-actions)
- [Copilot individual AI credits](https://docs.github.com/en/copilot/concepts/billing-and-usage/individuals/billing)
- [GitHub personal billing budgets](https://docs.github.com/en/billing/how-tos/set-up-budgets)
