"""Steward auto-drain (2026-12-12): filing-time parity of every enqueue refusal, the watch's inbox auto-drain, the
auto-cut wiring, and the per-pass telemetry. Fakes at the seams only (no module function is patched)."""
from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

import pytest

from tools.noctus.dev import merge_queue as mq
from tools.noctus.dev import release_steward as rs
from tools.noctus.dev import steward_autodrain as sad
from tools.noctus.dev import steward_feed as sf
from tools.noctus.dev import task_branch as tb

TB_SRC = Path(tb.__file__).read_text(encoding="utf-8")
OK_STATUSES = {"queued", "planned", "up_to_date"}
STEWARD = "11111111-aaaa"


# -- 1. parity: every enqueue-time refusal has a filing-time twin (or a named reason) --------------------------------
def _module_functions(tree: ast.Module) -> dict[str, ast.FunctionDef]:
    return {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}


def _reachable(fns: dict[str, ast.FunctionDef], root: str) -> list[ast.FunctionDef]:
    seen, todo, out = set(), [root], []
    while todo:
        name = todo.pop()
        if name in seen or name not in fns:
            continue
        seen.add(name)
        out.append(fns[name])
        todo.extend(c.func.id for c in ast.walk(fns[name]) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name))
    return out


def _refused_literals(funcs: list[ast.FunctionDef]) -> set[str]:
    found: set[str] = set()
    for fn in funcs:
        for node in ast.walk(fn):
            if isinstance(node, ast.Dict):
                for k, v in zip(node.keys, node.values):
                    if isinstance(k, ast.Constant) and k.value == "refused" and isinstance(v, ast.Constant):
                        found.add(v.value)
            if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Subscript)
                    and isinstance(node.targets[0].slice, ast.Constant) and node.targets[0].slice.value == "refused"
                    and isinstance(node.value, ast.Constant)):
                found.add(node.value.value)
    return found


def _enqueue_classes() -> set[str]:
    fns = _module_functions(ast.parse(TB_SRC))
    # `_slice_unscored_refusal` is `slice_score_gate.refusal` (another module): its class is that module's REFUSAL
    return _refused_literals(_reachable(fns, "_enqueue")) | {tb._slice_gate.REFUSAL}


def test_every_enqueue_refusal_has_a_filing_twin_or_a_named_reason():
    """Fails when `_enqueue` (or a module helper it calls) gains a refusal class with no entry in ENQUEUE_REFUSALS."""
    classes = _enqueue_classes()
    assert classes == set(tb.ENQUEUE_REFUSALS), (
        f"enqueue refuses with {sorted(classes - set(tb.ENQUEUE_REFUSALS))} but ENQUEUE_REFUSALS does not list them "
        f"(name its filing-time twin `filing:<item>`, or `exempt: <why>`); stale entries: "
        f"{sorted(set(tb.ENQUEUE_REFUSALS) - classes)}")
    filing_targets = set(rs.FILING_ITEMS) | {"deliverable"}
    for cls, how in tb.ENQUEUE_REFUSALS.items():
        if how.startswith(tb.FILING + ":"):
            assert how.split(":", 1)[1] in filing_targets, (cls, how, sorted(filing_targets))
        else:
            assert how.startswith("exempt: ") and len(how) > 40, (cls, how)


def test_every_filing_item_is_some_enqueue_refusals_twin():
    twins = {how.split(":", 1)[1] for how in tb.ENQUEUE_REFUSALS.values() if how.startswith(tb.FILING + ":")}
    assert set(rs.FILING_ITEMS) <= twins


def test_every_non_ok_return_of_enqueue_names_its_refusal_class():
    enq = _module_functions(ast.parse(TB_SRC))["_enqueue"]
    for node in ast.walk(enq):
        if not (isinstance(node, ast.Return) and isinstance(node.value, ast.Dict)):
            continue
        keys = {k.value: v for k, v in zip(node.value.keys, node.value.values) if isinstance(k, ast.Constant)}
        st = keys.get("status")
        if isinstance(st, ast.Constant) and st.value not in OK_STATUSES:
            assert "refused" in keys, f"_enqueue line {node.lineno}: status {st.value!r} without refused=<class>"


def test_the_production_filing_checks_accept_every_keyword_the_store_passes():
    """2026-12-12: the default was a lambda without `auto=`, so every production request() raised TypeError."""
    import inspect
    sig = inspect.signature(rs.default_filing_checks(None))
    sig.bind("slug", "feat/slug", "a" * 40, None, auto=True)


# -- 2. auto-drain ---------------------------------------------------------------------------------------------------
class World:
    def __init__(self, tmp_path: Path, *, enqueue=None, train=None, steward: bool = True) -> None:
        self.t = 1_800_000_000.0
        self.store = rs.StewardStore(tmp_path, clock=lambda: self.t, pid_alive=lambda p: True,
                                     resolve_head=lambda b: None, default_ttl_s=7200)
        if steward:
            assert self.store.claim(STEWARD, "steward", "ships", claude_pid=1)["ok"]
        self.lines: list[str] = []
        self.enqueued: list[str] = []
        self.trains: list[tuple[str, list[str]]] = []
        self._enqueue = enqueue or (lambda slug: {"status": "queued", "enqueued_sha": self.head_of(slug),
                                                  "queue_ref": f"mq/{slug}--{self.head_of(slug)[:7]}"})
        self._train = train or (lambda name, riders: {"status": "merged"})
        self.drain = sad.AutoDrain(self.store, enqueue_fn=self.enq, train_fn=self.tr, session_id=STEWARD,
                                   emit=self.lines.append, clock=lambda: self.t)

    def head_of(self, slug: str) -> str:
        return (self.store.requests().get(slug) or {}).get("head_sha") or "f" * 40

    def enq(self, slug: str) -> dict[str, Any]:
        self.enqueued.append(slug)
        return self._enqueue(slug)

    def tr(self, name: str, riders: list[str]) -> dict[str, Any]:
        self.trains.append((name, riders))
        return self._train(name, riders)

    def file(self, slug: str, head: str, **kw) -> None:
        assert self.store.request(f"req-{slug}", slug, head_sha=head, **kw)["ok"]
        self.t += 10

    def audit_rows(self) -> list[dict[str, Any]]:
        return [json.loads(x) for x in self.store.audit_path.read_text().splitlines() if '"auto_drain"' in x]


def test_batch_size_matches_the_merge_queue():
    assert sad.DEFAULT_MAX_PER_PASS == mq.DEFAULT_BATCH


def test_pass_enqueues_in_filing_order_acks_enqueued_and_records_latency(tmp_path):
    w = World(tmp_path)
    w.file("one", "1" * 40)
    w.file("two", "2" * 40)
    w.t += 300
    out = w.drain()
    assert w.enqueued == ["one", "two"] and out["status"] == "drained"
    reqs = w.store.requests()
    assert reqs["one"]["status"] == reqs["two"]["status"] == "enqueued"
    row = w.audit_rows()[-1]
    assert row["judged"] == 2 and row["enqueued"] == ["one", "two"]
    assert row["filing_to_enqueue_s"] == {"one": 320.0, "two": 310.0} and row["max_filing_to_enqueue_s"] == 320.0
    assert any(ln.startswith("AUTO-DRAIN-ENQ one -> queued") for ln in w.lines)


def test_the_enqueues_own_ack_is_used_never_a_second_ack(tmp_path):
    w = World(tmp_path)
    w.file("one", "1" * 40)

    def enqueue(slug):  # task_branch._ack_enqueued: the enqueue acks its own request
        assert w.store.ack(STEWARD, slug, "enqueued", note="queue ref mq/one--1111111")["ok"]
        return {"status": "queued", "enqueued_sha": "1" * 40, "request_ack": {"status": "acked_enqueued"}}
    w._enqueue = enqueue
    out = w.drain()
    assert [e["slug"] for e in out["enqueued"]] == ["one"] and not any("ACK-FAILED" in ln for ln in w.lines)
    assert w.store.requests()["one"]["ack_note"] == "queue ref mq/one--1111111"


def test_second_pass_is_idempotent_and_writes_no_row(tmp_path):
    w = World(tmp_path)
    w.file("one", "1" * 40)
    w.drain()
    rows = len(w.audit_rows())
    w.drain()
    assert w.enqueued == ["one"] and len(w.audit_rows()) == rows


def test_priority_notes_go_first(tmp_path):
    w = World(tmp_path)
    w.file("old", "1" * 40)
    w.file("hot", "2" * 40, notes="MQ-Priority: CI is red")
    w.drain()
    assert w.enqueued == ["hot", "old"]


def test_a_non_steward_session_drains_nothing(tmp_path):
    w = World(tmp_path, steward=False)
    w.file("one", "1" * 40)
    assert w.drain()["status"] == "not_steward" and w.enqueued == []
    assert w.store.requests()["one"]["status"] == "queued_for_steward"


def test_batch_limit_leaves_the_rest_for_the_next_pass(tmp_path):
    w = World(tmp_path)
    for i in range(6):
        w.file(f"s{i}", str(i) * 40)
    out = w.drain()
    assert w.enqueued == ["s0", "s1", "s2", "s3"] and [s["slug"] for s in out["skipped"]] == ["s4", "s5"]
    w.drain()
    assert w.enqueued[4:] == ["s4", "s5"]


def test_delivery_refusal_stops_the_pass_acks_needs_resync_and_queues_the_notice(tmp_path):
    def enqueue(slug):
        if slug == "bad":
            return {"status": "needs_resync", "refused": "deliverable", "failing": ["head_pushed_clean"],
                    "message": "feat/bad does not meet the delivery contract: the request names head 1111 but ..."}
        return {"status": "queued", "enqueued_sha": "3" * 40}
    w = World(tmp_path, enqueue=enqueue)
    w.file("bad", "1" * 40)
    w.file("later", "3" * 40)
    out = w.drain()
    assert out["status"] == "stopped" and w.enqueued == ["bad"]
    reqs = w.store.requests()
    assert reqs["bad"]["status"] == "needs_resync" and "auto-drain refused (deliverable)" in reqs["bad"]["ack_note"]
    assert reqs["later"]["status"] == "queued_for_steward"
    from tools.noctus.dev import release_notices as rn
    notes = [n for n in rn.NoticeQueue(w.store.root, w.store.clock).unsent() if n["slug"] == "bad"]
    assert notes and notes[-1]["outcome"] == "needs_resync"
    assert w.audit_rows()[-1]["refused"][0]["class"] == "deliverable"
    w.drain()   # next pass: the refused one is acked, `later` goes
    assert w.enqueued == ["bad", "later"]


def test_infrastructure_refusal_stops_without_an_ack(tmp_path):
    w = World(tmp_path, enqueue=lambda s: {"status": "blocked", "refused": "refusal_recurrence", "error": "andon"})
    w.file("one", "1" * 40)
    out = w.drain()
    assert out["status"] == "stopped" and w.store.requests()["one"]["status"] == "queued_for_steward"
    assert out["refused"][0]["notified"] is False


def test_head_refiled_while_enqueueing_is_never_acked(tmp_path):
    w = World(tmp_path)
    w.file("one", "1" * 40)

    def enqueue(slug):
        w.store.request("req-one", "one", head_sha="9" * 40)   # the branch steward re-files mid-pass
        return {"status": "queued", "enqueued_sha": "1" * 40}
    w._enqueue = enqueue
    w.drain()
    assert w.store.requests()["one"]["status"] == "queued_for_steward"
    assert any(ln.startswith("AUTO-DRAIN-HEAD-MOVED one") for ln in w.lines)


def test_split_delivery_is_one_train_then_one_enqueue(tmp_path):
    w = World(tmp_path, enqueue=lambda s: {"status": "queued", "enqueued_sha": "7" * 40})
    w.file("pair", "1" * 40, branches=["feat/a", "feat/b"])
    w.drain()
    assert w.trains == [("train-pair", ["a", "b"])] and w.enqueued == ["train-pair"]
    assert w.store.requests()["pair"]["status"] == "enqueued"


def test_train_conflict_is_the_requesters_and_stops(tmp_path):
    w = World(tmp_path, train=lambda n, r: {"status": "conflict", "message": "feat/b conflicts with feat/a"})
    w.file("pair", "1" * 40, branches=["feat/a", "feat/b"])
    assert w.drain()["status"] == "stopped" and w.enqueued == []
    assert w.store.requests()["pair"]["status"] == "needs_resync"


def test_pending_ci_and_up_to_date_are_skipped_not_refused(tmp_path):
    w = World(tmp_path, enqueue=lambda s: {"status": "pending_ci" if s == "a" else "up_to_date"})
    w.file("a", "1" * 40)
    w.file("b", "2" * 40)
    out = w.drain()
    assert out["status"] == "drained" and not out["refused"] and w.enqueued == ["a", "b"]
    assert w.store.requests()["a"]["status"] == "queued_for_steward"


def test_plan_is_read_only(tmp_path):
    w = World(tmp_path)
    w.file("one", "1" * 40)
    p = w.drain.plan()
    assert p == {**p, "status": "planned", "is_steward": True, "would_judge": ["one"]} and w.enqueued == []


# -- 3. the watch wiring (auto-drain + auto-cut in the same tick) ----------------------------------------------------
def test_build_feed_wires_autodrain_and_autocut_into_the_watch(tmp_path):
    feed = sf.build_feed(str(tmp_path), interval=60, client=object(), registry=sf.HandedRuns(tmp_path / "r.ndjson"))
    assert isinstance(feed.autocut_fn, sf.BackgroundAutoCut)
    assert isinstance(feed.autodrain_fn, sf.BackgroundCli) and feed.autodrain_fn.args == list(sf.AUTODRAIN_ARGS)
    assert feed.reconcile_fn is not None and feed.inbox_pending_fn is not None


def test_watch_live_builds_its_feed_through_build_feed():
    src = Path(mq.__file__).read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "watch_live")
    calls = {getattr(c.func, "attr", "") for c in ast.walk(fn) if isinstance(c, ast.Call)}
    assert "build_feed" in calls and "StewardFeed" not in calls


def test_tick_runs_autodrain_then_autocut_and_survives_failures(tmp_path):
    order: list[str] = []
    out: list[str] = []

    def drain() -> None:
        order.append("drain")
        raise RuntimeError("boom")
    feed = sf.StewardFeed(sf.HandedRuns(tmp_path / "r.ndjson"), None, enqueue_fn=lambda s, r: {}, landed_fn=lambda s: {},
                          heartbeat_fn=lambda: {"ok": True}, superseded_fn=lambda s: None,
                          autodrain_fn=drain, autocut_fn=lambda: order.append("cut"), emit=out.append)
    feed.tick()
    assert order == ["drain", "cut"] and any(ln.startswith("AUTO-DRAIN-ERROR RuntimeError") for ln in out)


def test_idle_exit_waits_while_the_inbox_holds_work(tmp_path):
    pending = [True]
    feed = sf.StewardFeed(sf.HandedRuns(tmp_path / "r.ndjson"), None, enqueue_fn=lambda s, r: {}, landed_fn=lambda s: {},
                          heartbeat_fn=lambda: {"ok": True}, superseded_fn=lambda s: None,
                          inbox_pending_fn=lambda: pending[0], emit=lambda _l: None)
    assert feed.idle() is False
    pending[0] = False
    assert feed.idle() is True


def test_background_autodrain_spawns_the_cli_pass_and_prints_its_lines(tmp_path):
    spawned: list[list[str]] = []
    out: list[str] = []

    class Proc:
        def poll(self):
            return 0

    def spawn(argv, log):
        spawned.append(argv)
        log.write_text("AUTO-DRAIN-ENQ one -> queued 111111111\n{\"ok\": true}\n")
        return Proc()
    bg = sf.BackgroundCli(str(tmp_path), list(sf.AUTODRAIN_ARGS), "AUTO-DRAIN", gap_s=60, spawn=spawn,
                          clock=lambda: 0.0, emit=out.append, log=tmp_path / "d.log")
    bg()
    assert spawned[0][-3:] == ["--steward-feed", "autodrain", "--feed-confirm"]
    bg()
    assert out == ["AUTO-DRAIN-ENQ one -> queued 111111111"]


def test_autodrain_cli_is_steward_gated_at_the_hook():
    g = rs.classify_bash("python mcp/noctusai/cli.py --steward-feed autodrain --feed-confirm")
    assert g is not None
    assert rs.classify_bash("python mcp/noctusai/cli.py --steward-feed autodrain") is None


@pytest.mark.parametrize("cls", sorted(c for c, how in tb.ENQUEUE_REFUSALS.items() if how.startswith(tb.FILING + ":")))
def test_every_filing_class_the_drain_meets_notifies_the_requester(cls):
    # a FILING class reaching the drain means the filing let it through: it is the delivery's to fix, never a silent stop
    assert cls in sad.DELIVERY_REFUSALS or cls == "slice_scores_unreadable"
