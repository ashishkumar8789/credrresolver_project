# Limitations

- The assignment PDF was not available in the workspace; implementation follows the pasted brief.
- The offline agent supports a small explainable demo path. Dynamic conversational reasoning requires Gemini credentials.
- The prototype does not implement production-grade authentication, encrypted secrets management, isolated generated-code execution, background reminders, or a full PRD approval UI.
- Repair execution accepts only a built-in context-checked patch and runs a deterministic check; test output is not a full isolated pytest run. The controlled failure injection exercises rollback.
- Some requested tools are callable from the Python layer but are not all exposed to Gemini in this MVP.
- GitHub REST actions are implemented, but repair branch/commit/PR creation and authenticated issue creation were not end-to-end exercised against the repository during this setup. Live Gemini behavior also requires a configured API key.
