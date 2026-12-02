"""Offline routing-corpus scorer for skill + command listing descriptions.

Why: ``check_skill_listing_budget`` caps description LENGTH; nothing proved the
shortened descriptions still route the right prompt to the right skill. This is
the measuring half (shape borrowed from ECC ``evaluate-context-routing.js``:
labelled prompt -> expected entry, top-1 / top-3).

It is a deterministic LEXICAL PROXY (BM25 over name + frontmatter description),
NOT the model's routing: the real router is an LLM reading the same listing.
A miss here means "the description lost a phrase a human would key on", not
"the model will certainly misroute". No LLM, no network, stdlib only.
KB § PATTERNS/common/claude-md-router-discipline.md (Skill + command listing budget).
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[5]
CORPUS_REL = "mcp/noctusai/tests/fixtures/skill_routing/corpus.jsonl"

_STOP = frozenset(
    "a an the and or of to for in on at is are be it this that these those with from by as "
    "use when before any every i we you me my our your can do does did what how which who "
    "um uma o os as de do da dos das em no na nos nas para por com que e ou se eu voce "
    "ja nao ao aos pra pro isso essa esse esta este qual quais como quando tem vou vamos fica falta "
    "but not our there its if then so".split()
)
K1, B = 1.5, 0.75
ABSTAIN_BELOW = 4.5  # measured 2026-12-02: negatives top out at 4.28 (see the KB listing-budget section)


def _fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def tokenize(text: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+", _fold(text).lower().replace("n+1", "n1"))
    out = []
    for t in toks:
        if t in _STOP or len(t) < 2:
            continue
        if len(t) > 3 and t.endswith("s"):
            t = t[:-1]
        out.append(t)
    return out


def _description(path: Path) -> str:
    m = re.match(r"---\n(.*?)\n---", path.read_text(encoding="utf-8"), re.S)
    if not m:
        return ""
    for line in m.group(1).splitlines():
        if line.startswith("description:"):
            return line[len("description:"):].strip().strip("\"'")
    return ""


def load_entries(repo_root: Path | None = None) -> dict[str, str]:
    """name -> description for every skill (name) and command (``/name``)."""
    root = repo_root or REPO_ROOT
    entries: dict[str, str] = {}
    for p in sorted((root / ".claude" / "skills").glob("*/SKILL.md")):
        entries[p.parent.name] = _description(p)
    for p in sorted((root / ".claude" / "commands").glob("*.md")):
        entries["/" + p.stem] = _description(p)
    return entries


def load_corpus(repo_root: Path | None = None) -> list[dict[str, Any]]:
    path = (repo_root or REPO_ROOT) / CORPUS_REL
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


class Ranker:
    def __init__(self, entries: dict[str, str]):
        self.names = list(entries)
        # The listing shows name + description, so the name is a routing signal too.
        self.docs = [tokenize(n.replace("-", " ").replace("_", " ") + " " + d) for n, d in entries.items()]
        self.tf = [Counter(d) for d in self.docs]
        self.len = [len(d) for d in self.docs]
        self.avg = (sum(self.len) / len(self.len)) if self.len else 0.0
        df: Counter = Counter()
        for tf in self.tf:
            df.update(tf.keys())
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def rank(self, prompt: str) -> list[tuple[str, float]]:
        q = tokenize(prompt)
        scored = []
        for i, name in enumerate(self.names):
            s = 0.0
            for t in set(q):
                f = self.tf[i].get(t, 0)
                if f:
                    s += self.idf[t] * f * (K1 + 1) / (f + K1 * (1 - B + B * self.len[i] / (self.avg or 1)))
            scored.append((name, s))
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored


def evaluate(entries: dict[str, str], corpus: list[dict[str, Any]], abstain_below: float = ABSTAIN_BELOW) -> dict[str, Any]:
    """Score the corpus. Positives rank by raw BM25 (score > 0). ``abstain_below`` applies to the NEGATIVE
    prompts only: a top score under it means "routes to no entry" (a floor high enough to gate positives
    too costs ~5 points of top-1 at the measured baseline)."""
    ranker = Ranker(entries)
    pos = [c for c in corpus if c["expected"]]
    neg = [c for c in corpus if not c["expected"]]
    top1 = top3 = 0
    confusions: dict[str, Counter] = {}
    misses: list[dict[str, Any]] = []
    for c in pos:
        ranked = [n for n, s in ranker.rank(c["prompt"]) if s > 0]
        exp = set(c["expected"])
        if ranked[:1] and ranked[0] in exp:
            top1 += 1
        else:
            got = ranked[0] if ranked else "(none)"
            confusions.setdefault(c["expected"][0], Counter())[got] += 1
            misses.append({"id": c["id"], "prompt": c["prompt"], "expected": c["expected"], "got": got})
        if exp & set(ranked[:3]):
            top3 += 1
    wrong = [c["id"] for c in neg if (r := ranker.rank(c["prompt"]))[0][1] >= abstain_below]
    unknown = sorted({e for c in pos for e in c["expected"]} - set(entries))
    uncovered = sorted(set(entries) - {e for c in pos for e in c["expected"]})
    return {
        "positives": len(pos), "negatives": len(neg), "abstain_below": abstain_below,
        "top1": top1 / len(pos) if pos else 0.0, "top3": top3 / len(pos) if pos else 0.0,
        "negative_false_loads": len(wrong), "negative_false_load_ids": wrong,
        "confusions": {k: dict(v) for k, v in sorted(confusions.items())},
        "misses": misses, "unknown_expected": unknown, "entries_without_corpus_rows": uncovered,
    }


def format_report(rep: dict[str, Any]) -> str:
    lines = [
        f"skill routing corpus (lexical BM25 proxy, not the model): {rep['positives']} positive + {rep['negatives']} negative prompts, abstain_below={rep['abstain_below']}",
        f"  top-1 {rep['top1']:.3f}   top-3 {rep['top3']:.3f}   negative false loads {rep['negative_false_loads']}/{rep['negatives']}",
    ]
    if rep["unknown_expected"]:
        lines.append(f"  corpus names not in tree: {rep['unknown_expected']}")
    if rep["entries_without_corpus_rows"]:
        lines.append(f"  entries WITHOUT corpus rows: {rep['entries_without_corpus_rows']}")
    for exp, got in rep["confusions"].items():
        lines.append(f"  confused {exp}: " + ", ".join(f"{g} x{n}" for g, n in got.items()))
    return "\n".join(lines)
