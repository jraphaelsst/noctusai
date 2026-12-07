"""Gap L1: the time-based conversation purge (dry_run by default) over the real social_wiring tables, on the shared mock DB.
Nothing of ours is patched: the DB / agents / buffer are the Fakes the seed and the product ship."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from app.config import SocialWiringSettings
from app.services import conversation_retention as cr
from app.services import conversation_retention_scheduler as sched
from app.services import julia_agente_service as julia
from app.services import julia_aviso_service
from app.services import julia_contatos_service as contatos
from app.services.whatsapp_connection_store import build_whatsapp_connection_store

from tests.support.julia_world import CONNECTION_ID, ENCRYPTION_KEY, ORG_ID, OTHER_ORG_ID, World

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
OLD = (NOW - timedelta(days=200)).isoformat()
RECENT = (NOW - timedelta(days=5)).isoformat()
IDLE, ACTIVE, LINKED, DERIVED = (f"55119{n}@c.us" for n in ("11110001", "11110002", "11110003", "11110004"))
TABLES = ("whatsapp_chats", "conversation_messages", "julia_contatos", "julia_interacoes", "julia_eventos")


def _seed(world: World, chat_id: str, last: str, *, cliente_id: str | None = None) -> None:
    world.seed_chat(chat_id, last_message_at=last, created_at=last, cliente_id=cliente_id)
    world.sw.table("conversation_messages").insert({
        "id": f"00000000-0000-4000-8000-{abs(hash(chat_id)) % 10**12:012d}", "org_id": ORG_ID, "session_id": chat_id,
        "chat_id": chat_id, "connection_id": CONNECTION_ID, "direction": "inbound",
        "provider_message_id": f"m-{chat_id}", "body": "texto", "authorized": True,
    }).execute()
    contato = contatos.obter_ou_criar_contato(world.sw, org_id=ORG_ID, connection_id=CONNECTION_ID, chat_id=chat_id)
    contatos.abrir_interacao(world.sw, ORG_ID, contato)


@pytest.fixture
def world() -> World:
    w = World()
    w.seed_connection()
    w.sw.set_table_data("clientes", [])
    w.sw.set_table_data("conversation_retention_events", [])
    _seed(w, IDLE, OLD)
    _seed(w, ACTIVE, RECENT)
    _seed(w, LINKED, OLD, cliente_id="00000000-0000-4000-8000-0000000000d1")
    _seed(w, DERIVED, OLD)  # no stored link, but a card exists for this phone
    w.sw.table("clientes").insert({
        "id": "00000000-0000-4000-8000-0000000000d2", "org_id": ORG_ID, "nome": "Card", "chave_canonica": "+" + DERIVED.split("@")[0], "chave_tipo": "telefone",
    }).execute()
    return w


def _snapshot(world: World) -> dict[str, list[dict]]:
    return {t: sorted(world.rows(t), key=repr) for t in TABLES}


def _chats_left(world: World) -> set[str]:
    return {r["chat_id"] for r in world.rows("whatsapp_chats")}


def _eraser(world: World):
    store = build_whatsapp_connection_store(world.admin, encryption_key=ENCRYPTION_KEY)
    return cr.make_chat_eraser(world.sw, store=store, agents_client_factory=lambda org: world.agents, buffer=world.buffer)


def _pass(world: World, mode, **kw):
    return cr.run_conversation_retention_pass(
        client=world.sw, cfg=world.cfg, mode=mode, now=NOW, eraser=_eraser(world), **kw
    )


def test_dry_run_selects_idle_unlinked_and_deletes_nothing(world):
    before = _snapshot(world)
    report = _pass(world, "dry_run")
    assert _snapshot(world) == before  # every row count (and row) unchanged
    assert (report.idle_count, report.deal_linked_excluded, report.eligible_count, report.erased_count) == (3, 2, 1, 0)


def test_dry_run_default_is_the_configured_default(world):
    assert SocialWiringSettings().retention_purge_mode == "dry_run"
    before = _snapshot(world)
    report = cr.run_conversation_retention_pass(client=world.sw, cfg=world.cfg, now=NOW, eraser=_eraser(world))
    assert report.mode.value == "dry_run" and _snapshot(world) == before


def test_dry_run_records_counts_and_opaque_refs_but_no_chat_id_or_content(world):
    _pass(world, "dry_run")
    events = world.rows("conversation_retention_events")
    run = [e for e in events if e["scope"] == "run"]
    assert len(run) == 1 and (run[0]["idle_count"], run[0]["eligible_count"], run[0]["erased_count"]) == (3, 1, 0)
    org = [e for e in events if e["scope"] == "org"]
    assert len(org) == 1 and str(org[0]["org_id"]) == ORG_ID and org[0]["kind"] == "retention_purge_simulated"
    flat = repr(events)
    assert "texto" not in flat and all(c.split("@")[0] not in flat for c in (IDLE, ACTIVE, LINKED, DERIVED))
    assert len(org[0]["chat_refs"]) == 1


def test_active_chat_is_not_selected(world):
    _pass(world, "delete")
    assert ACTIVE in _chats_left(world)


def test_deal_linked_chats_survive_even_when_idle(world):
    _pass(world, "delete")
    assert {LINKED, DERIVED} <= _chats_left(world) and IDLE not in _chats_left(world)


def test_a_chat_with_no_last_message_ages_from_its_creation(world):
    world.seed_chat("55119000000@c.us", last_message_at=None, created_at=OLD)
    report = _pass(world, "dry_run")
    assert report.eligible_count == 2


def test_delete_removes_exactly_what_the_operator_erase_removes(world):
    """Same world twice: the purge vs. the operator's `apagar_dados_do_chat` on the one eligible chat."""
    other = World()
    other.seed_connection()
    other.sw.set_table_data("clientes", [])
    _seed(other, IDLE, OLD)
    _seed(other, ACTIVE, RECENT)
    _seed(other, LINKED, OLD, cliente_id="00000000-0000-4000-8000-0000000000d1")
    _seed(other, DERIVED, OLD)
    other.sw.table("clientes").insert({
        "id": "00000000-0000-4000-8000-0000000000d2", "org_id": ORG_ID, "nome": "Card", "chave_canonica": "+" + DERIVED.split("@")[0], "chave_tipo": "telefone",
    }).execute()

    report = _pass(world, "delete")
    asyncio.run(julia.apagar_dados_do_chat(
        client=other.sw, connection=other.record(CONNECTION_ID), chat_id=IDLE, agents_client=other.agents,
        agent_key=julia.DEFAULT_AGENT_KEY, buffer=other.buffer,
    ))

    def strip(snap):  # ids of rows are fixture-random for the contato; compare the surviving chats + counts per table
        return {t: sorted(r.get("chat_id", "") for r in rows) for t, rows in snap.items()}

    assert strip(_snapshot(world)) == strip(_snapshot(other))
    assert {t: len(v) for t, v in _snapshot(world).items()} == {t: len(v) for t, v in _snapshot(other).items()}
    assert report.erased_count == 1 and IDLE not in _chats_left(world)
    assert world.agents is not None


def test_agents_half_not_erased_counts_as_failed_not_erased(world):
    store = build_whatsapp_connection_store(world.admin, encryption_key=ENCRYPTION_KEY)
    eraser = cr.make_chat_eraser(world.sw, store=store, agents_client_factory=lambda org: None, buffer=world.buffer)
    report = cr.run_conversation_retention_pass(client=world.sw, cfg=world.cfg, mode="delete", now=NOW, eraser=eraser)
    assert (report.eligible_count, report.erased_count, report.failed_count) == (1, 0, 1)
    run = [e for e in world.rows("conversation_retention_events") if e["scope"] == "run"]
    assert (run[0]["erased_count"], run[0]["failed_count"]) == (0, 1)


def test_delete_records_an_executed_event(world):
    _pass(world, "delete")
    run = [e for e in world.rows("conversation_retention_events") if e["scope"] == "run"]
    assert run[0]["kind"] == "retention_purge_executed" and (run[0]["eligible_count"], run[0]["erased_count"]) == (1, 1)


def test_off_does_nothing(world):
    before = _snapshot(world)
    report = _pass(world, "off")
    assert _snapshot(world) == before and world.rows("conversation_retention_events") == [] and report.idle_count == 0


def test_a_mode_typo_raises_and_deletes_nothing(world):
    before = _snapshot(world)
    with pytest.raises(ValueError):
        _pass(world, "delet")
    assert _snapshot(world) == before


def test_the_job_never_raises_and_a_bad_mode_deletes_nothing(world, monkeypatch):
    before = _snapshot(world)
    cfg = SocialWiringSettings(retention_purge_mode="bogus")
    asyncio.run(sched.conversation_retention_job(
        run_fn=lambda: cr.run_conversation_retention_pass(client=world.sw, cfg=cfg, now=NOW, eraser=_eraser(world)),
    ))
    assert _snapshot(world) == before


def test_the_default_window_is_the_published_promise():
    assert SocialWiringSettings().conversation_retention_days == julia_aviso_service.RETENCAO_DIAS == 180


def test_the_flag_reads_the_documented_env_var(monkeypatch):
    monkeypatch.setenv("RETENTION_PURGE_MODE", "off")
    assert SocialWiringSettings().retention_purge_mode == "off"


def test_the_job_is_registered_on_the_seed_scheduler():
    sched.configure()
    from noctusai_lib.api import scheduler as seed_scheduler

    assert sched.JOB_ID in {s.job for s in seed_scheduler._job_specs.values()}


def test_other_orgs_are_counted_separately(world):
    world.seed_chat("55119777@c.us", org_id=OTHER_ORG_ID, last_message_at=OLD, created_at=OLD)
    _pass(world, "dry_run")
    orgs = {str(e["org_id"]): e for e in world.rows("conversation_retention_events") if e["scope"] == "org"}
    assert set(orgs) == {ORG_ID, OTHER_ORG_ID} and orgs[OTHER_ORG_ID]["eligible_count"] == 1
