# Enable the optional Copilot Free overnight agent

This repository has an opt-in GitHub Actions workflow at `.github/workflows/analogx-copilot-research.yml`. It runs GitHub Copilot CLI on GitHub-hosted runners, not on the project owner's laptop. It uses the built-in Actions `GITHUB_TOKEN`; no OpenAI/Anthropic/Gemini API key, personal access token or browser cookie is stored.

## Required one-time setup by the repository owner

1. Activate **GitHub Copilot Free** for the same GitHub account that owns `usmanmughal96/analog-x`: [Copilot plans](https://github.com/features/copilot/plans). Copilot Free includes limited AI credits/agent usage and Copilot CLI access; the free plan uses automatic model selection, not a chosen frontier model.
2. Prevent any overage before enabling automation. Open [GitHub Billing](https://github.com/settings/billing) → **Budgets and alerts** → create/edit a **Bundled AI credits budget** set to **$0 USD**. Enable **Stop usage when budget limit is reached**, if available. GitHub's personal-account user-level budgets enforce a hard stop. Once the included free allowance is exhausted, agent runs should stop until the next reset rather than switch to paid usage. Also review [AI usage](https://github.com/settings/billing) periodically.
3. In this repository, open **Settings → Secrets and variables → Actions → Variables → New repository variable**. Create:
   - Name: `COPILOT_AGENT_ENABLED`
   - Value: `true`
4. Run [ANALOG-X Copilot research agent](https://github.com/usmanmughal96/analog-x/actions/workflows/analogx-copilot-research.yml) once manually to verify your Copilot Free entitlement. The same workflow then runs daily at **03:15 Pakistan time** and when its research backlog/prompt changes on `main`.

No secret/token value needs to be pasted into GitHub Actions. GitHub mints a short-lived token for the workflow. In this personally-owned repository, GitHub documents that Copilot CLI usage via `GITHUB_TOKEN` is charged against the repository owner's Copilot seat; therefore it is bounded by that account's included free usage and its budget settings.

## What it does

Each run reads the research backlog, searches public HTTPS sources, studies repository methods/data/tests, chooses one achievable task, implements a focused improvement and runs validators. If checks pass, it opens or updates one **draft pull request** for human review. It does not merge or deploy. If a task needs fieldwork, external reviewer labels, an actual mission interval or rover experiments, it records the missing evidence rather than fabricating it.

The PR allowlist excludes `data/**`, `.github/workflows/**`, secrets and deployment settings. Existing deterministic Actions validators still run after normal merges to `main`.

## Limits

- This is not ChatGPT GPT-6 and does not reuse a ChatGPT Free/Plus subscription. Copilot Free chooses an available model automatically and its quota is limited.
- It is a scheduled, finite job (one task per run), not an always-on process, not an infinite self-prompting loop and not a persistent ChatGPT conversation.
- GitHub may delay cron starts during busy periods. If Copilot Free is not activated, or its included allowance is exhausted, the model step fails/skips; no paid fallback is configured.
- Draft PRs require human scientific review. No model output is counted as field observation, independent expert judgement or experimental proof.

## Relevant links

- [Copilot CLI in GitHub Actions](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli-in-actions)
- [Copilot billing in GitHub Actions](https://docs.github.com/en/copilot/concepts/agents/copilot-cli/copilot-cli-in-github-actions)
- [Copilot individual AI credits](https://docs.github.com/en/copilot/concepts/billing-and-usage/individuals/billing)
- [GitHub personal billing budgets](https://docs.github.com/en/billing/how-tos/set-up-budgets)
