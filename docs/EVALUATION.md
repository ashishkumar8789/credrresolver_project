# Evaluation

Run `python -m pytest -q` and `python evaluations/evaluate.py`. The pytest suite checks the intentional dashboard defect, call policy, role enforcement, requirement conflict detection, and exact ticket-approval binding. The evaluation runner independently checks sandbox behavior, policy boundaries, and that 15 scenario fixtures are defined. Fixtures are not live-model results. No classification accuracy, latency or token cost is claimed without a configured live Gemini evaluation.

## Latest recorded run

- Pytest: 5 passed.
- Python compilation: passed.
- Deterministic evaluation: 4 checks passed, 0 failed; 15 scenario fixtures present.
- Live Gemini evaluation: not run; no Gemini API key was configured.
- GitHub integration: authenticated repository fetch/push succeeded. App-level issue/repair/PR writes were not exercised against the repository to avoid creating demo artifacts.
- Streamlit: AppTest rendered the dashboard and completed an offline ambiguous-bug chat; `/_stcore/health` returned HTTP 200.
