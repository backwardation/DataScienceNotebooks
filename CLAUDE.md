# DataScienceNotebooks

Jupyter notebooks (TensorFlow, deep hedging, logistic regression). Pilot workflow: **change a notebook and verify it**.

## Layout
- `*.ipynb` (root) and `DataScienceNotebooks/*.ipynb` – notebooks
- `rnn_*.zip` – saved models; never modify
- `published/` – finished outputs; read-only for Claude (deny rule)
- `plan.md` / `progress.md` / `checks.md` – harness state files (see below)
- `scripts/` – check and hook scripts; `docs/` – SOP

## Process
Follow @docs/harness-sop.md. Short version: plan in `plan.md` first (plan mode), act, update `progress.md` at each milestone, run `python scripts/check.py` before finishing.

## Rules
- Don't bloat commits with outputs: keep cell outputs unchanged unless the task is about them.
- Keep notebooks valid JSON (nbformat 4); edit with NotebookEdit, not raw text.
- Fix seeds for any stochastic cell you add.
- Don't touch `.env*`, `secrets/`, `published/`.

## On completion
Return: (1) output paths changed/created, (2) verification results (the output of `python scripts/check.py`), (3) anything skipped.

## Learned rules (add one each time a mistake repeats)
- _(none yet)_
