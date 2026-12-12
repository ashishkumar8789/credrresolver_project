# Evaluation

Run `python -m pytest -q` and `python evaluations/evaluate.py`. The pytest suite checks the intentional dashboard defect, call policy, role enforcement, requirement conflict detection, and exact ticket-approval binding. The evaluation runner independently checks sandbox behavior, policy boundaries, and that 15 scenario fixtures are defined. Fixtures are not live-model results. No classification accuracy, latency or token cost is claimed without a configured live Gemini evaluation.
