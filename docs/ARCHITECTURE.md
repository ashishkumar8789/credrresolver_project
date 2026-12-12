# Architecture

Streamlit is the UI; `agent.py` coordinates Gemini function calls (bounded to eight rounds) or an offline deterministic demo path. `tools.py` contains allowlisted actions. SQLite persists requests, messages, approvals, PRDs, requirements, tickets and audit records. `sandbox/` supplies the fictional collection application.

```mermaid
flowchart LR
 U[User] --> UI[Streamlit]
 UI --> A[Agent]
 A --> G[Gemini native function calling]
 A --> T[Allowlisted tools]
 T --> DB[(SQLite)]
 T --> K[JSON knowledge]
 T --> S[Sandbox]
 T -. configured .-> GH[GitHub REST API]
```

Patch workflow: report → inspect evidence → propose diff → exact hash approval → apply known safe patch → run regression check → automatic restore on failure → requester validation. No generated code is evaluated. Feature requests can be stored as versioned PRDs through the tool interface.

Database design uses simple issue-keyed tables and append-only message/audit/decision records. Authentication in the demo is a role selector; production identity must replace it.

When configured, approved tickets create GitHub issues. A passing approved repair creates a dedicated branch, commits the fixed sandbox file, and opens a pull request against the repository default branch. GitHub responses are stored in audit records; the pull request is never merged automatically.
