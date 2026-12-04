# Harness SOP

1. **Plan** – Enter plan mode. Write `plan.md`: goal, files to touch, steps, how each step is verified. Wait for approval.
2. **Act** – Execute plan steps. Use skill `change-notebook` for notebook edits.
3. **Record** – At each milestone append to `progress.md` (date, done, next, blockers).
4. **Verify** – Run `python scripts/check.py`; criteria are in `checks.md`. For non-trivial changes, invoke the `evaluator` subagent (separate context) and address its findings.
5. **Finish** – Report output paths + verification results. The Stop hook blocks finishing if `progress.md` wasn't updated (when files changed) or checks fail.
6. **Feedback** – If a mistake repeats, add a rule under "Learned rules" in `CLAUDE.md`.
7. **Resume** – New session: "read progress.md and continue."
