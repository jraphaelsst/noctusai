"""The diary: hers alone until she concludes, encrypted at rest, read by the named clinician only, and gone when deleted."""
from __future__ import annotations

import json
import logging
import re
from datetime import timedelta
from pathlib import Path
from typing import get_args

import pytest

from noctusai_lib.domain.client_portal import SupabasePortalStore
from noctusai_lib.security.field_crypto import AberturaFalhou
from noctusai_lib.testing.migrations import migration_path

from app.portal.catalogo import Emocao, PERGUNTAS
from app.portal.diary_sql import DIARY_TABLE, diary_migration

from .conftest import ANY_ID, MIGRATIONS, ORG_A

FULL = {
    "happened": "Discuti com minha irmã ontem.", "mind": "Lembrei do quintal.", "emotions": ["raiva", "nao-sei"], "did": "Saí para andar.",
    "question_id": "p3", "answer": "Dizer sim a tudo.", "awakened_ids": ["d2"], "extra": "Uma frase: chega.", "bring": "talvez",
}
TEXTS = [FULL[k] for k in ("happened", "mind", "did", "answer", "extra")]
ROOT = Path(__file__).resolve().parents[5]


def write(p, who: str = "ana", **over) -> dict:
    r = p.call(who, "POST", "/diary", {**FULL, **over})
    assert r.status_code == 201, r.text
    return r.json()["data"]


def concluded(p, who: str = "ana", **over) -> dict:
    r = p.call(who, "POST", f"/diary/{write(p, who, **over)['id']}/conclude", {})
    assert r.status_code == 200, r.text
    return r.json()["data"]


def kinds(p, cid: str) -> list[str]:
    return sorted(e["kind"] for e in p.store.select("portal_events", eq={"org_id": ORG_A, "client_id": cid}) if e["kind"].startswith("anotacao"))


def notices(p, cid: str) -> list[tuple]:
    return sorted((n["kind"], n["whatsapp_status"]) for n in p.store.select("portal_notices", eq={"org_id": ORG_A, "client_id": cid})
                  if n["kind"].startswith("anotacao"))


def read(p, cid: str, who: str = "monica"):
    return p.staff.get(f"/api/portal-admin/clients/{cid}/diary", headers=p.h(who))


# -- her side ----------------------------------------------------------------------------------------


def test_an_entry_in_parts_is_what_she_gets_back(p):
    p.patient("ana")
    draft = p.call("ana", "POST", "/diary", {"happened": "Começo."}).json()["data"]
    assert draft["status"] == "rascunho" and draft["mind"] is None and draft["emotions"] == [] and draft["pending"] is None
    for key, value in FULL.items():
        assert p.call("ana", "PATCH", f"/diary/{draft['id']}", {key: value}).status_code == 200
    got = p.call("ana", "GET", f"/diary/{draft['id']}").json()["data"]
    assert {k: got[k] for k in FULL} == FULL and got["question_text"] == PERGUNTAS["p3"]
    assert p.call("ana", "PATCH", f"/diary/{draft['id']}", {"mind": "  ", "bring": None}).json()["data"]["mind"] is None
    p.clock.at += timedelta(minutes=1)
    newer = write(p)
    assert [e["id"] for e in p.call("ana", "GET", "/diary").json()["data"]] == [newer["id"], draft["id"]]


@pytest.mark.parametrize("bad", [
    {"happened": "x" * 1501}, {"answer": "x" * 2001}, {"emotions": ["furia"]}, {"emotions": ["paz", "paz"]}, {"question_id": "p9"},
    {"awakened_ids": ["d9"]}, {"bring": "quem sabe"}, {"client_id": ANY_ID}, {"status": "concluida"}, {"pending": None},
])
def test_what_the_diary_refuses(p, bad):
    p.patient("ana")
    r = p.call("ana", "POST", "/diary", bad)
    assert (r.status_code, r.json()["error"]["code"]) == (422, "VALIDATION_ERROR")
    assert "xxx" not in r.text  # the refusal never repeats what she typed


def test_ac1_an_entry_of_somebody_else_is_exactly_as_absent_as_one_that_does_not_exist(p):
    p.patient("ana"), p.patient("bia")
    hers = concluded(p)
    p.call("ana", "PATCH", f"/diary/{hers['id']}", {"mind": "outra"})
    before = p.call("ana", "GET", f"/diary/{hers['id']}").json()
    for method, tail, body in [("GET", "", None), ("PATCH", "", {"mind": "x"}), ("DELETE", "", None), ("POST", "/conclude", {}), ("DELETE", "/pending", None)]:
        r, absent = p.call("bia", method, f"/diary/{hers['id']}{tail}", body), p.call("bia", method, f"/diary/{ANY_ID}{tail}", body)
        assert r.status_code == absent.status_code == 404 and r.json() == absent.json(), (method, tail)
    assert p.call("bia", "GET", "/diary").json()["data"] == []
    assert p.call("ana", "GET", f"/diary/{hers['id']}").json() == before


@pytest.mark.parametrize("missing", ["happened", "question_id", "bring"])
def test_concluding_needs_its_three_answers(p, missing):
    cid = p.patient("ana")
    draft = write(p, **{missing: None})
    r = p.call("ana", "POST", f"/diary/{draft['id']}/conclude", {})
    assert (r.status_code, r.json()["error"]["code"], r.json()["error"]["details"]["fields"]) == (422, "ANOTACAO_INCOMPLETA", [missing])
    assert kinds(p, cid) == []


def test_concluding_ties_it_to_the_next_session_and_tells_once(p):
    cid = p.patient("ana")
    p.clients.create_session(ORG_A, cid, {"starts_at": p.clock() + timedelta(days=9), "duration_min": 50})
    soon = str(p.clients.create_session(ORG_A, cid, {"starts_at": p.clock() + timedelta(days=2), "duration_min": 50})["id"])
    entry = concluded(p)
    assert (entry["status"], entry["session_id"]) == ("concluida", soon)
    assert p.call("ana", "POST", f"/diary/{entry['id']}/conclude", {}).status_code == 200
    assert kinds(p, cid) == ["anotacao_concluida"] and notices(p, cid) == [("anotacao_concluida", "pendente")]
    assert p.call("ana", "GET", "/sessions").json()["data"]["next"]["entries_count"] == 1


# -- the clinician's side ----------------------------------------------------------------------------


def test_ac6_staff_see_only_what_was_concluded_and_only_marks_of_what_changed(p):
    cid = p.patient("ana")
    draft, entry = write(p, happened="rascunho secreto"), concluded(p)
    seen = read(p, cid)
    assert seen.headers["cache-control"] == "no-store" and "rascunho secreto" not in seen.text
    [got] = seen.json()["data"]["entries"]
    assert got["id"] == entry["id"] and got["happened"] == FULL["happened"] and "pending" not in got
    assert p.call("ana", "DELETE", f"/diary/{draft['id']}").status_code == 204  # never shown: leaves no mark
    assert p.call("ana", "DELETE", f"/diary/{entry['id']}").status_code == 204
    assert p.store.select(DIARY_TABLE, eq={"org_id": ORG_A}) == []
    data = read(p, cid).json()["data"]
    assert data == {"entries": [], "changes": [{"kind": "apagada", "entry_id": entry["id"], "occurred_at": "2026-12-21T09:00:00-03:00"}]}
    assert notices(p, cid) == [("anotacao_apagada", "pendente"), ("anotacao_concluida", "pendente")]


def test_ac20_an_edit_of_a_concluded_entry_is_hers_alone_until_she_publishes_it(p):
    cid, entry = p.patient("ana"), None
    entry = concluded(p)
    p.clock.at += timedelta(hours=1)
    before = read(p, cid).json()["data"]
    edited = p.call("ana", "PATCH", f"/diary/{entry['id']}", {"happened": "versão nova", "question_id": "p1"}).json()["data"]
    assert edited["happened"] == FULL["happened"] and edited["edited_at"] is None
    assert edited["pending"] == {**FULL, "happened": "versão nova", "question_id": "p1"}
    assert read(p, cid).json()["data"] == before  # not even a moved date
    assert kinds(p, cid).count("anotacao_editada") == 0
    [row] = p.store.select(DIARY_TABLE, eq={"org_id": ORG_A})
    assert row["pending"].startswith("enc:v1:") and "versão nova" not in json.dumps(row, default=str)
    published = p.call("ana", "POST", f"/diary/{entry['id']}/conclude", {}).json()["data"]
    assert published["happened"] == "versão nova" and published["pending"] is None and published["edited_at"] == "2026-12-21T10:00:00-03:00"
    data = read(p, cid).json()["data"]
    assert (data["entries"][0]["happened"], data["entries"][0]["question_text"]) == ("versão nova", PERGUNTAS["p1"])
    assert [c["kind"] for c in data["changes"]] == ["editada"] and ("anotacao_editada", "pendente") in notices(p, cid)


CHANGED = {
    "happened": "a", "mind": "b", "emotions": ["paz"], "did": "c", "question_id": "p2", "answer": "d", "awakened_ids": ["d1", "d6"], "extra": "e",
    "bring": "nao",
}


def test_ac20_all_nine_fields_wait_in_the_pending_edit_together_or_one_by_one(p):
    cid = p.patient("ana")
    whole, parts = concluded(p), concluded(p)
    assert p.call("ana", "PATCH", f"/diary/{whole['id']}", CHANGED).json()["data"]["pending"] == CHANGED
    for key, value in CHANGED.items():
        got = p.call("ana", "PATCH", f"/diary/{parts['id']}", {key: value}).json()["data"]
        assert set(got["pending"]) == set(CHANGED) and got["pending"][key] == value and got[key] == FULL[key]
    assert got["pending"] == CHANGED
    seen = read(p, cid)
    assert "pending" not in seen.text and all({k: e[k] for k in FULL} == FULL for e in seen.json()["data"]["entries"])


def test_ac20_discarding_with_nothing_pending_succeeds_and_changes_nothing(p):
    p.patient("ana"), p.patient("bia")
    for entry in (write(p), concluded(p)):
        for _ in range(2):
            r = p.call("ana", "DELETE", f"/diary/{entry['id']}/pending")
            assert r.status_code == 200 and r.json()["data"] == entry
        assert p.call("bia", "DELETE", f"/diary/{entry['id']}/pending").status_code == 404


def test_ac20_a_pending_edit_can_be_thrown_away_or_undone(p):
    cid = p.patient("ana")
    entry = concluded(p)
    url = f"/diary/{entry['id']}"
    p.call("ana", "PATCH", url, {"mind": "hesitei"})
    assert p.call("ana", "DELETE", f"{url}/pending").json()["data"] == {**entry, "updated_at": entry["updated_at"]}
    p.call("ana", "PATCH", url, {"mind": "hesitei"})
    assert p.call("ana", "PATCH", url, {"mind": FULL["mind"]}).json()["data"]["pending"] is None
    p.call("ana", "PATCH", url, {"happened": ""})
    r = p.call("ana", "POST", f"{url}/conclude", {})
    assert (r.status_code, r.json()["error"]["details"]["fields"]) == (422, ["happened"])
    assert kinds(p, cid) == ["anotacao_concluida"]


@pytest.mark.parametrize("who,status,code", [
    ("socia", 403, "SOMENTE_TERAPEUTA"), ("suporte", 403, "SOMENTE_TERAPEUTA"), ("nobody", 401, None), ("ana", 401, None),
])
def test_ac14_only_the_clinician_granted_by_name_reads(p, who, status, code):
    """`socia` is an admin of the clinic without the grant; `suporte` is NoctusAI acting in the clinic's org; `ana` is a patient."""
    cid = p.patient("ana")
    concluded(p)
    r = read(p, cid, who)
    assert r.status_code == status and (code is None or r.json()["error"]["code"] == code)
    assert not any(t in r.text for t in TEXTS) and "anotacao_lida" not in kinds(p, cid)


def test_ac14_one_reading_is_one_record_written_before_the_text_is_opened(p):
    cid = p.patient("ana")
    entry = concluded(p)
    assert read(p, cid).status_code == 200
    [seen] = [e for e in p.store.select("portal_events", eq={"org_id": ORG_A, "client_id": cid}) if e["kind"] == "anotacao_lida"]
    assert seen["data"] == {"entry_ids": [entry["id"]]} and str(seen["actor"]) == p.staff_ids["monica"]
    assert read(p, ANY_ID).status_code == 404


def test_s4_no_record_no_text(p):
    cid = p.patient("ana")
    concluded(p)

    class NoWrites:
        def __init__(self, inner):
            self.inner = inner

        def select(self, *a, **k):
            return self.inner.select(*a, **k)

        def apply(self, ops):
            raise ConnectionError("history unavailable")

    p.svc.store = NoWrites(p.store)
    r = read(p, cid)
    assert r.status_code == 500 and not any(t in r.text for t in TEXTS)


# -- at rest and in the logs -------------------------------------------------------------------------


def test_ac15_the_rows_hold_only_ciphertext_and_a_swapped_one_does_not_open(p):
    p.patient("ana"), p.patient("bia")
    a, b = concluded(p, happened="da Ana"), concluded(p, "bia", happened="da Bia")
    rows = {str(r["id"]): r for r in p.store.select(DIARY_TABLE, eq={"org_id": ORG_A})}
    raw = json.dumps(list(rows.values()), default=str, ensure_ascii=False)
    assert not any(t in raw for t in (*TEXTS, "da Ana", "da Bia"))
    diary = p.wiring.diary_factory()
    for stolen, target, column in [(rows[b["id"]]["happened"], a["id"], "happened"), (rows[a["id"]]["mind"], a["id"], "did")]:
        with pytest.raises(AberturaFalhou):
            diary.present({**rows[target], column: stolen})


SEALED = ("happened", "mind", "emotions", "did", "question_id", "question_text", "answer", "awakened_ids", "extra", "bring", "pending")


def test_ac25_what_she_ticked_is_as_unreadable_as_what_she_typed(p):
    """In a draft, in a published entry and in an edit she has not sent, on every column."""
    p.patient("ana")
    draft, entry = write(p), concluded(p)
    p.call("ana", "PATCH", f"/diary/{entry['id']}", {"emotions": ["paz"], "bring": "nao"})
    rows = {str(r["id"]): r for r in p.store.select(DIARY_TABLE, eq={"org_id": ORG_A})}
    for column in SEALED:
        assert rows[entry["id"]][column].startswith("enc:v1:"), column
    assert all(rows[draft["id"]][c].startswith("enc:v1:") for c in SEALED if c != "pending")
    got = p.call("ana", "GET", f"/diary/{entry['id']}").json()["data"]
    assert {k: got[k] for k in FULL} == FULL and got["pending"] == {**FULL, "emotions": ["paz"], "bring": "nao"}
    assert got["question_text"] == PERGUNTAS["p3"]


def test_ac25_the_size_of_a_sealed_choice_says_nothing_about_it(p):
    """Encryption keeps the length: without padding, "talvez" would differ from "sim", and each question from the others."""
    p.patient("ana")
    for q, bring, emotions, awakened in (("p1", "sim", ["paz"], []), ("p2", "talvez", ["raiva", "nao-sei", "frustracao"], ["d1"]),
                                         ("p4", "nao", ["medo"], ["d1", "d2", "d3", "d4", "d5", "d6"])):
        write(p, question_id=q, bring=bring, emotions=emotions, awakened_ids=awakened)
    rows = p.store.select(DIARY_TABLE, eq={"org_id": ORG_A})
    assert len({len(r[c]) for r in rows for c in ("question_id", "question_text", "bring", "emotions", "awakened_ids") if r[c]}) == 1
    # the biggest pick there is still fits: every feeling at once, every question
    assert max(len(json.dumps(v)) for v in (list(get_args(Emocao)), *PERGUNTAS.values())) <= 512


@pytest.mark.parametrize("column", SEALED)
def test_ac25_the_table_refuses_a_clear_value(pg_db, column):
    from noctusai_lib.testing.pglite import PgliteError

    row = {"status": "'concluida'", "concluded_at": "now()", "happened": "'enc:v1:x'", "question_id": "'enc:v1:x'", "bring": "'enc:v1:x'", column: "'sim'"}
    with pytest.raises(PgliteError, match="diary_entries_sealed"):
        pg_db.exec(f"""DO $t$ DECLARE v_c uuid := gen_random_uuid(); BEGIN
            INSERT INTO nosnolimiar.clients (id, org_id, name, status) VALUES (v_c, gen_random_uuid(), 'x', 'ativo');
            INSERT INTO nosnolimiar.{DIARY_TABLE} (org_id, client_id, {', '.join(row)}) VALUES (gen_random_uuid(), v_c, {', '.join(row.values())});
        END $t$;""")


def test_ac11_nothing_she_wrote_and_no_name_reaches_a_log_an_event_or_a_notice(p, caplog):
    caplog.set_level(logging.DEBUG)
    cid = p.patient("ana", phone="+5511999990000")
    entry = concluded(p)
    p.call("ana", "PATCH", f"/diary/{entry['id']}", {"mind": "segredo novo"})
    p.call("ana", "POST", f"/diary/{entry['id']}/conclude", {})
    p.call("ana", "PATCH", f"/diary/{entry['id']}", {"mind": "segredo novo" * 200})
    read(p, cid)
    kept = json.dumps([p.store.select(t, eq={"org_id": ORG_A}) for t in ("portal_events", "portal_notices")], default=str, ensure_ascii=False)
    for secret in (*TEXTS, "segredo novo", "Ana", p.users["ana"][1]):
        assert secret not in caplog.text and secret not in kept, secret


def test_ac24_the_clinic_cannot_delete_a_patient_whose_diary_is_still_there(p):
    cid = p.patient("ana")
    concluded(p)
    delete = lambda: p.staff.delete(f"/api/clients/{cid}", headers=p.h("monica"))  # noqa: E731
    refused = delete()
    assert (refused.status_code, refused.json()["error"]["code"]) == (409, "TEM_DADOS_NO_PORTAL")
    assert "Apagar anotações e acesso" in refused.json()["error"]["message"]
    assert p.staff.delete(f"/api/portal-admin/clients/{cid}/portal-data", headers=p.h("monica")).status_code == 204
    assert delete().status_code == 204


def test_ac24_an_entry_alone_is_enough(p):
    """Whatever else is gone: the guard asks the product's own table too."""
    from app.portal.staff import client_delete_guard

    cid = p.patient("ana")
    concluded(p)
    only = type("OnlyDiary", (), {"select": lambda _s, t, **k: p.store.select(t, **k) if t == DIARY_TABLE else []})()
    p.svc.store, p.svc.photos = only, None
    p.wiring.sealer.shred(ORG_A, cid, "test")  # no key left either
    with pytest.raises(Exception) as err:
        client_delete_guard(p.wiring)(ORG_A, cid)
    assert err.value.code == "TEM_DADOS_NO_PORTAL"


def test_ac16_erasing_the_patient_takes_the_diary_even_with_money_on_her_record(p):
    cid, other = p.patient("ana"), p.patient("bia")
    s = p.clients.create_session(ORG_A, cid, {"starts_at": p.clock() - timedelta(days=1), "duration_min": 50, "price_cents": 20000, "status": "realizada"})
    concluded(p), write(p), concluded(p, "bia")
    assert p.staff.delete(f"/api/portal-admin/clients/{cid}/portal-data", headers=p.h("monica")).status_code == 204
    assert [str(r["client_id"]) for r in p.store.select(DIARY_TABLE, eq={"org_id": ORG_A})] == [other]
    assert p.store.select("portal_accounts", eq={"org_id": ORG_A, "client_id": cid}) == []
    assert p.call("ana", "GET", "/diary").status_code == 403
    assert p.clients.get(ORG_A, cid) and [str(r["id"]) for r in p.clients.store.sessions_of_clients(ORG_A, [cid])] == [str(s["id"])]
    assert read(p, cid).json()["data"] == {"entries": [], "changes": []}


def test_s10_an_entry_written_while_she_is_erased_does_not_survive(p):
    """The account goes with the erasure, and every diary write needs it: the late one fails instead of being stored."""
    cid = p.patient("ana")
    who = p.users["ana"][0]
    from noctusai_lib.domain.client_portal import PortalIdentity

    ctx = p.svc.context_for(PortalIdentity(who.id, who.email, True))  # the request passed the gate...
    assert p.staff.delete(f"/api/portal-admin/clients/{cid}/portal-data", headers=p.h("monica")).status_code == 204
    from noctusai_lib.domain.client_portal import ClientPortalError

    with pytest.raises(ClientPortalError):  # ...and writes after the erasure finished
        p.wiring.diary_factory().create(ctx, {"happened": "tarde demais"})
    assert p.store.select(DIARY_TABLE, eq={"org_id": ORG_A}) == []


# -- what is generated -------------------------------------------------------------------------------


def test_the_migration_is_the_generators_output():
    assert migration_path(MIGRATIONS, "diary").read_text(encoding="utf-8") == diary_migration("nosnolimiar")


def test_the_questions_are_the_official_ones_word_for_word():
    text = (ROOT / "projects/app/entre-sessoes/guia-diario-entre-sessoes/01-produto/04-textos-oficiais.md").read_text(encoding="utf-8")
    flat = re.sub(r"\s+", " ", text)
    assert [q for q in PERGUNTAS.values() if q not in flat] == []


def test_every_text_column_is_declared_sensitive():
    from app.portal.diary_sql import SEALED_COLUMNS
    from app.portal.wiring import SENSITIVE_COLUMNS

    declared = {c["coluna"] for c in json.loads(SENSITIVE_COLUMNS.read_text())["campos"]}
    assert {f"nosnolimiar.{DIARY_TABLE}.{c}" for c in SEALED_COLUMNS} <= declared
    assert set(SEALED_COLUMNS) == set(SEALED)


def test_production_writes_through_the_functions_that_know_the_diary():
    from app.portal.wiring import portal_store

    store = portal_store(object())
    assert isinstance(store, SupabasePortalStore) and (store._rpc, store._erase_rpc) == ("entre_sessoes_apply", "entre_sessoes_erase")
