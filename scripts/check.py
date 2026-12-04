#!/usr/bin/env python3
"""Pass/fail verification backing checks.md. Exit 1 on any failure."""
import glob, json, re, sys

fails = []
SECRET = re.compile(r"(api[_-]?key\s*=\s*['\"]\w{8,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})", re.I)

for path in sorted(glob.glob("**/*.ipynb", recursive=True)):
    if ".ipynb_checkpoints" in path:
        continue
    try:
        nb = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        fails.append(f"[1] {path}: invalid JSON ({e})"); continue
    if nb.get("nbformat") != 4 or not isinstance(nb.get("cells"), list):
        fails.append(f"[1] {path}: not nbformat 4 with cells"); continue
    for i, c in enumerate(nb["cells"]):
        src = "".join(c.get("source", []))
        if SECRET.search(src):
            fails.append(f"[3] {path} cell {i}: possible secret")
        for o in c.get("outputs", []):
            if o.get("output_type") == "error":
                fails.append(f"[2] {path} cell {i}: error output ({o.get('ename')})")

for f in ("progress.md", "plan.md"):
    try: open(f).close()
    except OSError: fails.append(f"[4] missing {f}")

if fails:
    print("CHECKS FAILED"); [print(" -", f) for f in fails]; sys.exit(1)
print("CHECKS PASSED")
