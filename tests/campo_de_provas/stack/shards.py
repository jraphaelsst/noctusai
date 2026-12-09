#!/usr/bin/env python3
"""Campo de provas journey groups (e2e/shards.json) -- the ONE list the CI matrix and the guard read.
  shards.py check            fail unless every journeys/*.spec.ts is in exactly one group (a new journey cannot silently drop out)
  shards.py matrix [files]   print the GitHub matrix JSON ({"include": [{"shard", "files"}]}); `files` (space separated) overrides the groups
  shards.py files N          print group N's journey paths (what Playwright is given)
"""
import json
import sys
from collections import Counter
from pathlib import Path

E2E = Path(__file__).resolve().parent.parent / "e2e"
GROUPS: dict[str, list[str]] = json.loads((E2E / "shards.json").read_text())["groups"]


def check() -> list[str]:
    on_disk = sorted(p.name for p in (E2E / "journeys").glob("*.spec.ts"))
    seen = Counter(f for fs in GROUPS.values() for f in fs)
    errs = [f"{f}: in no group" for f in on_disk if f not in seen]
    errs += [f"{f}: in {n} groups" for f, n in seen.items() if n > 1]
    errs += [f"{f}: listed but not on disk" for f in seen if f not in on_disk]
    return errs


def paths(group: str) -> list[str]:
    return [f"journeys/{f}" for f in GROUPS[group]]


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        errs = check()
        print("\n".join(errs) if errs else f"ok: {sum(len(v) for v in GROUPS.values())} journeys in {len(GROUPS)} groups")
        sys.exit(1 if errs else 0)
    if cmd == "matrix":
        if len(sys.argv) > 2 and sys.argv[2].strip():
            inc = [{"shard": "custom", "files": sys.argv[2].strip()}]
        else:
            inc = [{"shard": g, "files": " ".join(paths(g))} for g in GROUPS]
        print(json.dumps({"include": inc}))
    elif cmd == "files":
        print(" ".join(paths(sys.argv[2])))
    else:
        sys.exit(f"unknown command: {cmd}")
