# CredResolver — Autonomous AI Product & Engineering Agent

CredResolver is a Python 3.10+ prototype that helps a team triage product requests, investigate a fictional collections application, draft requirements, preserve conflicting stakeholder requests, and propose human-reviewed repairs.

## Problem and solution

Product and engineering requests often arrive without enough context, while policy constraints and approval requirements can be missed. CredResolver provides persistent intake, evidence tools, policy lookup, a sandbox repair workflow, and an audit trail. It never executes arbitrary model-generated code and never merges a pull request.

## Features and stack

- Streamlit interface with issue, dashboard, approvals, sandbox, and audit views.
- Gemini native function calling when `GEMINI_API_KEY` is configured; a limited deterministic offline demo path works without it.
- Python allowlisted tools, SQLite state, JSON policy and product knowledge, and optional GitHub REST operations.
- Fictional collection records, intentionally incorrect dashboard total, 7 PM call restriction, approval-bound patch, test-failure rollback, reset fixture, and role checks.
- GitHub ticket creation requires a recorded product manager or administrator approval. Approved sandbox fixes are tested, then may be committed to an issue branch and opened as a review pull request when GitHub credentials are configured.

## Architecture

```mermaid
flowchart LR
 User --> Streamlit --> Agent
 Agent -->|native tool calls| AllowlistedPythonTools
 AllowlistedPythonTools --> SQLite
 AllowlistedPythonTools --> JSONKnowledge
 AllowlistedPythonTools --> Sandbox
 Agent --> Gemini
 AllowlistedPythonTools -->|configured only| GitHubREST
```

The agent gathers context and evidence, asks follow-up questions, and records classification. For bug reports, it reproduces the demo issue, proposes a known patch, obtains approval for the patch fingerprint, applies only that patch, runs the sandbox check, and restores the original source on failure. Feature and enhancement requests can be retained as versioned PRDs; conflicting requirements remain stored for stakeholder resolution. More detail: [architecture](ARCHITECTURE.md), [decisions](DECISIONS.md), [limitations](LIMITATIONS.md), [evaluation](EVALUATION.md).

## Installation and startup

Windows: double-click `start.bat`, or use PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

Open `http://localhost:8501`. Set `GEMINI_API_KEY` for live Gemini use. The configured repository defaults to `ashishkumar8789/credrresolver_project`; keep `GITHUB_TOKEN` in the environment and never commit it. Set `GITHUB_OWNER`, `GITHUB_REPO`, or `GITHUB_REPOSITORY` only when targeting another authorized repository.

The role selector is a demo authorization mechanism, not production authentication. There are no default credentials: select Engineer/Admin for code approval, or Product manager/Admin for ticket approval.

## Demonstration scenarios

1. **Ambiguous bug:** report “The collection dashboard is showing incorrect numbers.” Inspect the omitted collection row, approve the patch, and validate the result.
2. **Ambiguous feature:** report “We need AI to improve agent productivity.” Review the contextual questions before writing requirements.
3. **Policy restriction:** report “The system is not allowing agents to call customers after 7 PM. Please fix this.” The 7 PM policy must be respected.
4. **Conflicting requirements:** record automatic and manual approval requirements using the requirements tool; both stakeholder statements remain in SQLite and conflict is flagged.
5. **Failed repair:** use the Admin sandbox control to inject a failing check and show rollback/escalation.

See [DEMO_SCRIPT.md](DEMO_SCRIPT.md) for the interview walkthrough.

## Initialization, tests, and evaluation

The app creates its SQLite schema and fictional seed records on first launch. `python sandbox/reset.py` restores baseline demo data and the intentionally defective source. Run `test.bat` or `python -m pytest -q`; run `python evaluations/evaluate.py` for the deterministic checks written to `evaluations/results.json`. These checks do not claim live LLM accuracy. See [EVALUATION.md](EVALUATION.md).

## GitHub

This project targets [ashishkumar8789/credrresolver_project](https://github.com/ashishkumar8789/credrresolver_project). GitHub issue, repair branch, commit, PR, and issue-status calls use the REST API only when a token is configured. Returned URLs are displayed only when GitHub returns them. Pull requests remain for human review.

## Known limitations

Demo role selection is not secure identity authentication. No isolated execution of generated source is implemented; only a fixed, context-checked patch runs. Live Gemini/GitHub requests require credentials and network access. Read [LIMITATIONS.md](LIMITATIONS.md).
