---
name: verify-notebook
description: Verify notebook changes against checks.md and report pass/fail with evidence.
---
1. Run `python scripts/check.py`; quote its output.
2. Run `git diff --stat` and confirm only planned files changed.
3. For new code cells, execute them if dependencies are available (`jupyter nbconvert --execute --to notebook --stdout <nb> >/dev/null`) and report result; if not runnable, say so explicitly.
4. Report per criterion in `checks.md`: PASS/FAIL + evidence. No "looks good".
