# 5–7 minute demo

1. Dashboard and Sandbox: show the erroneous total versus collected row total.
2. AI Chat: enter “The collection dashboard is showing incorrect numbers.” Review reproduced evidence, source finding, status and audit trail.
3. Approvals: use Engineer/Admin role; inspect patch diff and approve exact fingerprint. Show test result, then validate in Issue Tracker.
4. Start a fresh conversation: “We need AI to improve agent productivity.” Show the contextual requirement questions.
5. Report “The system is not allowing agents to call customers after 7 PM. Please fix this.” Show the policy evidence and refusal to bypass it.
6. Use Sandbox controlled failure-injection action and describe expected rollback/escalation boundary.
7. Explain SQLite persistence, allowlisted tools, Gemini configuration and limitations.

For conflict persistence, call `search_conflicting_requirements(issue_id, stakeholder, text)` twice with automatic then manual approval requirements; inspect both retained rows and decision flag.
