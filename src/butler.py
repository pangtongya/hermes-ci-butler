#!/usr/bin/env python3
"""
Hermes CI Butler — AI-powered GitHub Action

Auto-detects context (CI failure, PR, issue) and dispatches to Hermes Agent
for intelligent resolution.
"""

import os
import sys
import json
import subprocess
import time
from pathlib import Path

import httpx


def github_output(key: str, value: str):
    """Set GitHub Actions output."""
    output_file = os.environ.get("GITHUB_OUTPUT", "")
    if output_file:
        with open(output_file, "a") as f:
            f.write(f"{key}={value}\n")
    print(f"  📤 OUTPUT {key}={value}")


def github_summary(markdown: str):
    """Write to GitHub step summary."""
    summary_file = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if summary_file:
        with open(summary_file, "a") as f:
            f.write(markdown + "\n")


def run(cmd: str, cwd: str = None) -> tuple[int, str, str]:
    """Run a shell command, return (code, stdout, stderr)."""
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd, timeout=120)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"


def get_gh_token() -> str:
    """Get GitHub token from env or gh CLI."""
    token = os.environ.get("GITHUB_TOKEN", "")
    if token:
        return token
    code, out, _ = run("gh auth token")
    if code == 0 and out:
        return out
    print("::error::No GitHub token found")
    sys.exit(1)


def detect_context() -> dict:
    """Detect what triggered this action and collect relevant context."""
    event_name = os.environ.get("GITHUB_EVENT_NAME", "unknown")
    event_path = os.environ.get("GITHUB_EVENT_PATH", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    sha = os.environ.get("GITHUB_SHA", "")
    ref = os.environ.get("GITHUB_REF", "")

    context = {
        "event": event_name,
        "repo": repo,
        "sha": sha,
        "ref": ref,
    }

    # Load full event payload
    if event_path and Path(event_path).exists():
        context["event_payload"] = json.loads(Path(event_path).read_text())

    token = get_gh_token()
    owner, repo_name = repo.split("/") if "/" in repo else ("", repo)

    if event_name == "check_run" or event_name == "check_suite":
        # CI failure — collect error logs
        context["type"] = "ci_failure"
        # Get failed job logs via GitHub API
        check_run_id = None
        payload = context.get("event_payload", {})
        if "check_run" in payload:
            check_run_id = payload["check_run"]["id"]

        if check_run_id and owner:
            code, out, _ = run(
                f"gh api repos/{owner}/{repo_name}/check-runs/{check_run_id} --jq '.output | {title: .title, summary: .summary, text: .text}'",
            )
            if code == 0:
                context["ci_details"] = out

    elif event_name == "pull_request":
        context["type"] = "pr_review"
        payload = context.get("event_payload", {})
        pr_number = payload.get("pull_request", {}).get("number", payload.get("number", ""))
        if pr_number and owner:
            # Get PR diff
            code, diff, _ = run(
                f"gh api repos/{owner}/{repo_name}/pulls/{pr_number} --jq '.diff_url' -H 'Accept: application/vnd.github.diff'",
            )
            # Use diff URL
            headers = {"Authorization": f"token {token}", "Accept": "application/vnd.github.diff"}
            try:
                r = httpx.get(
                    f"https://api.github.com/repos/{owner}/{repo_name}/pulls/{pr_number}",
                    headers=headers,
                    timeout=30,
                )
                context["pr_diff"] = r.text[:20000]  # Cap at 20KB
            except Exception:
                pass
            context["pr_number"] = pr_number

    elif event_name == "issues":
        context["type"] = "issue_triage"
        payload = context.get("event_payload", {})
        issue = payload.get("issue", {})
        context["issue_title"] = issue.get("title", "")
        context["issue_body"] = issue.get("body", "")[:5000]
        context["issue_number"] = issue.get("number", "")

    return context


def call_hermes(endpoint: str, context: dict, task: str, model: str, max_attempts: int) -> dict:
    """Call Hermes Agent webhook with context."""
    prompt = build_prompt(context, task)

    payload = {
        "context": context,
        "prompt": prompt,
        "task": task,
        "max_attempts": max_attempts,
        "model": model if model != "auto" else None,
    }

    print(f"\n🚀 Sending to Hermes at {endpoint}...")
    print(f"   Task: {task}")
    print(f"   Context type: {context.get('type', 'unknown')}")

    try:
        client = httpx.Client(timeout=300)
        r = client.post(endpoint, json=payload)
        r.raise_for_status()
        result = r.json()
        print(f"   ✅ Hermes response received ({len(json.dumps(result))} chars)")
        return result
    except httpx.HTTPStatusError as e:
        print(f"::error::Hermes API error: {e.response.status_code} — {e.response.text[:500]}")
        return {"error": str(e), "status": e.response.status_code}
    except Exception as e:
        print(f"::error::Hermes call failed: {e}")
        return {"error": str(e)}


def build_prompt(context: dict, task: str) -> str:
    """Build an intelligent prompt for Hermes based on context."""
    ctx_type = context.get("type", "unknown")
    repo = context.get("repo", "unknown")

    if task == "auto":
        task = {"ci_failure": "fix-ci", "pr_review": "review-pr", "issue_triage": "triage-issue"}.get(ctx_type, "analyze")

    base = f"You are running inside a GitHub Actions workflow for repo `{repo}`.\n\n"

    if task == "fix-ci":
        ci_details = context.get("ci_details", "No CI details available")
        return (
            base
            + f"## Task: Fix CI Failure\n\n"
            + f"The CI pipeline has FAILED. Analyze the error and fix the code.\n\n"
            + f"### CI Error Details:\n```\n{ci_details}\n```\n\n"
            + "Instructions:\n"
            + "1. Clone the repo and checkout the failing branch/commit\n"
            + "2. Read the failing files and understand the error\n"
            + "3. Make the minimal fix needed\n"
            + "4. Commit and push to a new branch `hermes-fix/ci-<short-desc>`\n"
            + "5. Create a PR with a clear description of the fix\n"
            + "6. Output the PR URL as your final response\n\n"
            + f"Repo: https://github.com/{repo}\n"
            + f"SHA: {context.get('sha', '')}\n"
        )

    elif task == "review-pr":
        diff = context.get("pr_diff", "No diff available")
        pr_number = context.get("pr_number", "")
        return (
            base
            + f"## Task: Review Pull Request #{pr_number}\n\n"
            + "Review the following PR diff. Provide:\n"
            + "1. Summary of changes\n"
            + "2. Potential bugs or issues\n"
            + "3. Security concerns\n"
            + "4. Performance implications\n"
            + "5. Suggestions for improvement\n\n"
            + f"### PR Diff:\n```diff\n{diff[:15000]}\n```\n\n"
            + "Post your review as a PR comment using the GitHub API."
        )

    elif task == "triage-issue":
        title = context.get("issue_title", "")
        body = context.get("issue_body", "")
        return (
            base
            + f"## Task: Triage Issue\n\n"
            + f"Title: {title}\n"
            + f"Body:\n```\n{body[:3000]}\n```\n\n"
            + "Analyze the issue and:\n"
            + "1. Classify it (bug/feature/question/docs)\n"
            + "2. Assess severity and priority\n"
            + "3. If it's a bug you can fix, fix it and create a PR\n"
            + "4. Post a helpful response on the issue"
        )

    return base + f"Analyze this context: {json.dumps(context)[:5000]}"


def main():
    endpoint = os.environ.get("HERMES_ENDPOINT", "")
    task = os.environ.get("TASK", "auto")
    max_attempts = int(os.environ.get("MAX_ATTEMPTS", "3"))
    model = os.environ.get("MODEL", "auto")

    if not endpoint:
        print("::error::HERMES_ENDPOINT is required")
        sys.exit(1)

    print("🔍 Detecting context...")
    context = detect_context()

    print(f"\n📋 Context detected:")
    print(f"   Type: {context.get('type', 'unknown')}")
    print(f"   Event: {context.get('event', 'unknown')}")
    print(f"   Repo: {context.get('repo', 'unknown')}")

    # Call Hermes
    result = call_hermes(endpoint, context, task, model, max_attempts)

    # Output results
    if "error" in result:
        error_msg = result["error"]
        github_output("result", f"error: {error_msg}")
        github_summary(f"## ❌ Hermes CI Butler Failed\n\n```\n{error_msg}\n```")
        print(f"\n❌ Failed: {error_msg}")
        sys.exit(1)

    # Success
    result_text = result.get("result", result.get("message", json.dumps(result)[:500]))
    pr_url = result.get("pr_url", "")

    github_output("result", result_text[:500])
    if pr_url:
        github_output("pr_url", pr_url)

    github_summary(
        f"## ✅ Hermes CI Butler — {task}\n\n"
        f"**Result:** {result_text[:1000]}\n\n"
        + (f"**Fix PR:** {pr_url}\n" if pr_url else "")
    )

    print(f"\n✅ Result: {result_text[:300]}")
    if pr_url:
        print(f"🔗 Fix PR: {pr_url}")


if __name__ == "__main__":
    main()
