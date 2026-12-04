#!/usr/bin/env bash
# Stop hook: block finishing unless progress.md is updated (when work changed) and checks pass.
cd "$CLAUDE_PROJECT_DIR" 2>/dev/null || exit 0
input=$(cat)
# Avoid infinite loops: if already continuing because of this hook, allow stop.
echo "$input" | grep -q '"stop_hook_active": *true' && exit 0

changed=$(git status --porcelain | grep -v -E ' (progress\.md|plan\.md)$' || true)
if [ -n "$changed" ] && ! git status --porcelain | grep -q -E ' progress\.md$'; then
  echo "Files changed but progress.md not updated. Add a milestone entry, then finish." >&2
  exit 2
fi
if ! out=$(python3 scripts/check.py 2>&1); then
  echo "$out" >&2
  echo "Fix failing checks (see checks.md) before finishing." >&2
  exit 2
fi
exit 0
