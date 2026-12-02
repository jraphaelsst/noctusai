"""Routing corpus for skill + command listing descriptions (report-only thresholds).

The scorer is a lexical BM25 PROXY for the model's routing, not the model itself.
Thresholds are floors recorded from the measured baseline (2026-12-02: top-1 0.920,
top-3 0.948, 0/12 negative false loads on 174 positive + 12 negative prompts).
Below a floor the test WARNS (report-only); set NOC_SKILL_ROUTING_ENFORCE=1 to fail.
The structural checks (corpus names real, every entry has >=2 rows) always fail.
KB § PATTERNS/common/claude-md-router-discipline.md (Skill + command listing budget).
"""
import os
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.noctus.dev import skill_routing_eval as sre  # noqa: E402

TOP1_FLOOR = 0.90
TOP3_FLOOR = 0.93
NEG_FALSE_LOADS_MAX = 1
MIN_ROWS_PER_ENTRY = 2


def _enforce() -> bool:
    return os.environ.get("NOC_SKILL_ROUTING_ENFORCE") == "1"


def _floor(ok: bool, msg: str) -> None:
    if ok:
        return
    if _enforce():
        raise AssertionError(msg)
    warnings.warn(f"[skill-routing report-only] {msg}", stacklevel=2)


class TestRoutingCorpusStructure:
    def test_corpus_names_exist_and_every_entry_covered(self):
        entries, corpus = sre.load_entries(), sre.load_corpus()
        rep = sre.evaluate(entries, corpus)
        assert rep["unknown_expected"] == [], "corpus references a skill/command that no longer exists"
        counts: dict[str, int] = {}
        for c in corpus:
            for e in c["expected"][:1]:
                counts[e] = counts.get(e, 0) + 1
        short = {n: counts.get(n, 0) for n in entries if counts.get(n, 0) < MIN_ROWS_PER_ENTRY}
        assert not short, f"every skill/command needs >= {MIN_ROWS_PER_ENTRY} corpus rows (skill-creator): {short}"

    def test_has_negative_prompts_and_unique_ids(self):
        corpus = sre.load_corpus()
        assert sum(1 for c in corpus if not c["expected"]) >= 10
        assert len({c["id"] for c in corpus}) == len(corpus)


class TestRoutingScore:
    def test_baseline_floors_report_only(self):
        rep = sre.evaluate(sre.load_entries(), sre.load_corpus())
        print("\n" + sre.format_report(rep))
        _floor(rep["top1"] >= TOP1_FLOOR, f"top-1 {rep['top1']:.3f} < {TOP1_FLOOR}")
        _floor(rep["top3"] >= TOP3_FLOOR, f"top-3 {rep['top3']:.3f} < {TOP3_FLOOR}")
        _floor(rep["negative_false_loads"] <= NEG_FALSE_LOADS_MAX, f"negative false loads {rep['negative_false_load_ids']}")


class TestScorerRedGreen:
    ENTRIES = {
        "noc-ship": 'Use for release gates — "ship to main", "promote to prod", "redeploy".',
        "noc-hygiene": 'Use for cleanup — "hygiene scan", "dead code", "stale worktrees".',
        "noc-new-agent": 'Use when creating an agent — "new agent", "agente novo".',
    }

    def test_green_trigger_phrase_routes_to_its_entry(self):
        corpus = [{"id": "a", "prompt": "please redeploy and promote to prod", "expected": ["noc-ship"]}]
        rep = sre.evaluate(self.ENTRIES, corpus)
        assert rep["top1"] == 1.0 and rep["top3"] == 1.0

    def test_red_trimmed_description_loses_the_route(self):
        trimmed = dict(self.ENTRIES, **{"noc-ship": "Use for gates."})
        corpus = [{"id": "a", "prompt": "please redeploy and promote to prod", "expected": ["noc-ship"]}]
        rep = sre.evaluate(trimmed, corpus)
        assert rep["top1"] == 0.0 and rep["misses"][0]["got"] == "(none)"

    def test_negative_prompt_abstains(self):
        corpus = [{"id": "n", "prompt": "what is the capital of France", "expected": []}]
        assert sre.evaluate(self.ENTRIES, corpus)["negative_false_loads"] == 0

    def test_accent_and_plural_folding(self):
        assert sre.tokenize("Validações pendentes") == sre.tokenize("validacoes pendente")
