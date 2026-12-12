# Decisions

- One agent and Python tools keep the assignment explainable and reduce orchestration overhead.
- SQLite and JSON avoid service dependencies and make the project easy to reset.
- Gemini's official `google-genai` SDK is imported only when a key is configured; a bounded loop handles native tool requests.
- The intentional baseline defect is a bounded dashboard query; its repair is a fixed, context-checked patch. Arbitrary model-written code is never run.
- Streamlit keeps the MVP in one process. A role selector is demonstrative, not identity security.
- GitHub writes require explicit configuration and the resulting API response is returned as-is.
