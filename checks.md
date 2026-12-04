# Checks
Run `python scripts/check.py`. Every item must PASS.

| # | Criterion | Enforced by |
|---|-----------|-------------|
| 1 | Every `.ipynb` parses as JSON with `nbformat` 4 and a `cells` list | check.py |
| 2 | No notebook cell has an `error` output | check.py |
| 3 | No secrets patterns (`api_key`, `sk-`, `AKIA`) in notebook sources | check.py |
| 4 | `progress.md` and `plan.md` exist | check.py |

Add task-specific criteria below, with a script or test where possible.
