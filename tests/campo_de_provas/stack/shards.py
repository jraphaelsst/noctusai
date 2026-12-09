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


SHARDS_JSON = "tests/campo_de_provas/e2e/shards.json"
# Journeys that load a support module with a dynamic import() only work when another journey of the SAME run imports it statically
# (alone: "SyntaxError: Cannot use import statement outside a module"). journey -> the module that must be statically imported by a group-mate.
NEEDS_STATIC_IMPORT = {"06-leads-regras-e-papeis.spec.ts": "support/pessoas"}


def check() -> list[str]:
    on_disk = sorted(p.name for p in (E2E / "journeys").glob("*.spec.ts"))
    seen = Counter(f for fs in GROUPS.values() for f in fs)
    errs = [f"journeys/{f} is in no group: add it to {SHARDS_JSON} (a group list; leads journeys go in group 3, sale journeys by weight)"
            for f in on_disk if f not in seen]
    errs += [f"journeys/{f} is in {n} groups: keep it in exactly one in {SHARDS_JSON}" for f, n in seen.items() if n > 1]
    errs += [f"journeys/{f} is listed in {SHARDS_JSON} but does not exist: remove it" for f in seen if f not in on_disk]
    for g, fs in GROUPS.items():
        for f, mod in NEEDS_STATIC_IMPORT.items():
            if f not in fs:
                continue
            mates = [m for m in fs if m != f and (E2E / "journeys" / m).exists()]
            if not any(f'from "../{mod}"' in (E2E / "journeys" / m).read_text() for m in mates):
                errs.append(f"journeys/{f} (group {g}) needs a group-mate that statically imports {mod} (it loads it with import()); "
                            f"move it to a group with one, in {SHARDS_JSON}")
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
