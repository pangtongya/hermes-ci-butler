# 🧠 Hermes CI Butler

> **AI-powered GitHub Action that auto-fixes CI failures, reviews PRs, and triages issues.**
>
> Powered by [Hermes Agent](https://hermes-agent.nousresearch.com) — the agent that can read, write, execute, and fix.

[![GitHub Marketplace](https://img.shields.io/badge/Marketplace-Hermes%20CI%20Butler-purple?logo=github)](https://github.com/marketplace/actions/hermes-ci-butler)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-❤️-pink?logo=github-sponsors)](https://github.com/sponsors/pangtongya)

---

## ✨ What It Does

| Mode | Trigger | Action |
|------|---------|--------|
| 🔧 **Fix CI** | `check_run` / `check_suite` failure | Analyzes error logs, clones repo, fixes code, creates PR |
| 👀 **Review PR** | `pull_request` opened/synchronize | Reviews diff for bugs, security, perf issues, posts inline comments |
| 🏷️ **Triage Issue** | `issues` opened | Classifies, assesses priority, fixes bugs, responds helpfully |
| 🤖 **Auto** | Any event | Auto-detects context and picks the right task |

---

## 🚀 Quick Start

### 1. Set up Hermes Agent webhook

Hermes CI Butler needs a Hermes Agent instance with a webhook endpoint. [Set up Hermes →](https://hermes-agent.nousresearch.com/docs)

```bash
# Start Hermes with webhook server
hermes serve --webhook --port 8080

# Or use a cloud-hosted Hermes endpoint
```

### 2. Add to your workflow

```yaml
name: AI CI Butler

on:
  check_run:
    types: [completed]
  pull_request:
    types: [opened, synchronize]
  issues:
    types: [opened]

jobs:
  hermes-butler:
    runs-on: ubuntu-latest
    # Only run on failures (for CI) or PRs/issues
    if: |
      (github.event_name == 'check_run' && github.event.check_run.conclusion == 'failure') ||
      github.event_name == 'pull_request' ||
      github.event_name == 'issues'
    steps:
      - uses: pangtongya/hermes-ci-butler@v1
        with:
          hermes_endpoint: ${{ secrets.HERMES_ENDPOINT }}
          task: auto
          max_fix_attempts: 3
```

### 3. Add your Hermes endpoint secret

```bash
gh secret set HERMES_ENDPOINT --body "https://your-hermes-instance.com/webhook"
```

---

## ⚙️ Inputs

| Input | Required | Default | Description |
|-------|----------|---------|-------------|
| `hermes_endpoint` | ✅ | — | Hermes Agent webhook URL |
| `task` | ❌ | `auto` | `auto`, `fix-ci`, `review-pr`, or `triage-issue` |
| `max_fix_attempts` | ❌ | `3` | Max CI fix attempts before giving up |
| `model` | ❌ | `auto` | AI model override (e.g. `claude-sonnet-4`) |
| `github_token` | ❌ | `${{ github.token }}` | GitHub token for API calls |

## 📤 Outputs

| Output | Description |
|--------|-------------|
| `result` | Task result summary |
| `pr_url` | URL of the fix PR (CI mode) |

---

## 💰 Pricing

Hermes CI Butler is **free for public repositories**. For private repositories:

| Plan | Price | Features |
|------|-------|----------|
| 🆓 **Free** | $0/mo | Public repos, 50 runs/mo, community support |
| ⭐ **Pro** | $9/mo | Unlimited runs, private repos, priority queue |
| 🏢 **Team** | $49/mo | Everything in Pro + 5 repos, Slack integration, SLA |

**[Sponsor on GitHub →](https://github.com/sponsors/pangtongya)**

---

## 🔧 How It Works

```
GitHub Event (CI fail / PR / Issue)
        │
        ▼
┌─────────────────────┐
│  Hermes CI Butler   │
│  (Docker Action)    │
│                     │
│  1. Detect context  │
│  2. Collect data    │
│  3. Build prompt    │
└─────────┬───────────┘
          │ HTTP POST
          ▼
┌─────────────────────┐
│   Hermes Agent      │
│                     │
│  • Reads code       │
│  • Runs tests       │
│  • Fixes bugs       │
│  • Creates PRs      │
│  • Posts reviews    │
└─────────┬───────────┘
          │
          ▼
     Result → PR / Comment / Fix
```

---

## 📊 Real-World Examples

### Example 1: Auto-fix TypeScript build error

```
❌ CI fails: "Property 'user' does not exist on type 'Request'"
🤖 Hermes analyzes → finds missing type declaration → adds it → opens fix PR
✅ Build passes. PR merged in 3 minutes.
```

### Example 2: PR security review

```
📝 PR opens: adding new API endpoint
🤖 Hermes reviews → finds unvalidated user input → posts comment with fix
🔒 Security issue caught before merge.
```

### Example 3: Bug report → fix

```
🐛 Issue: "Login broken on Safari"
🤖 Hermes triages → identifies cookie SameSite issue → opens fix PR
✅ Issue auto-closed with working fix.
```

---

## 🛠️ Development

```bash
git clone https://github.com/pangtongya/hermes-ci-butler.git
cd hermes-ci-butler

# Build Docker image
docker build -t hermes-ci-butler .

# Test locally
docker run -e HERMES_ENDPOINT=http://localhost:8080/webhook \
           -e TASK=fix-ci \
           -e GITHUB_TOKEN=your_token \
           hermes-ci-butler
```

---

## 📄 License

MIT © [pangtongya](https://github.com/pangtongya)

---

## ❤️ Support

If this saves you time, consider [sponsoring](https://github.com/sponsors/pangtongya). Every ⭐ on the repo helps too!
