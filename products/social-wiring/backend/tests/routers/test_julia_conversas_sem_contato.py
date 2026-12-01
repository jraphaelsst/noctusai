"""Julia > Conversas lists the line's REAL conversations: a `whatsapp_chats` row with no `julia_contatos` row
(Julia off / pre-go-live / staff / chats she never handled) is an item with `contato_id: null` and a stable
synthetic id `chat:<connection_id>:<chat_id>`. Same seams as test_julia_conversas (mock DB, nothing patched)."""
from __future__ import annotations


from tests.routers.test_julia_conversas import (  # noqa: F401  (fixtures + scene helpers)
    admin, member, member_conn_owner, override_settings_factory,
)
from tests.support.julia_world import CONNECTION_ID

SOLTO = "5511955554444@c.us"


def _chave(chat=SOLTO):
    return f"chat:{CONNECTION_ID}:{chat}"


def _ids(scene, query=""):
    return {i["id"] for i in scene.get(f"/api/julia/conversas{query}").json()["data"]}


class TestChatsSemContato:
    def test_a_chat_without_contato_is_listed(self, admin):
        admin.w.seed_chat(SOLTO, title="Marcos", last_message_preview="oi, tudo bem?", unread_count=2)
        r = admin.get("/api/julia/conversas")
        itens = {i["id"]: i for i in r.json()["data"]}
        assert _chave() in itens and r.json()["meta"]["total"] == 2
        i = itens[_chave()]
        assert i["contato_id"] is None and i["chat_id"] == SOLTO and i["nome"] == "Marcos"
        assert i["connection_id"] == CONNECTION_ID and i["telefone_e164"] == "+5511955554444"
        assert i["atendimento"] == "manual" and i["nao_lidas"] == 2 and i["ultima_mensagem"] == "oi, tudo bem?"
        assert i["etiquetas"] == [] and i["credito"] is None and i["arquivado"] is False

    def test_a_chat_covered_by_a_contato_is_not_duplicated(self, admin):
        admin.w.seed_chat(admin.contato["chat_id"])
        assert [i["id"] for i in admin.get("/api/julia/conversas").json()["data"]] == [admin.cid]

    def test_name_falls_back_to_the_phone(self, admin):
        admin.w.seed_chat(SOLTO, title=None)
        itens = {i["id"]: i for i in admin.get("/api/julia/conversas").json()["data"]}
        assert itens[_chave()]["nome"] == "+5511955554444"

    def test_paused_chat_is_manual_with_the_flag(self, admin):
        admin.w.seed_chat(SOLTO, agente_pausado=True)
        i = {i["id"]: i for i in admin.get("/api/julia/conversas").json()["data"]}[_chave()]
        assert i["atendimento"] == "manual" and i["agente_pausado"] is True

    def test_broadcast_and_newsletter_are_never_listed(self, admin):
        admin.w.seed_chat("status@broadcast")
        admin.w.seed_chat("120363@newsletter")
        assert _ids(admin) == {admin.cid}

    def test_archived_tab_uses_the_chat_archived_flag(self, admin):
        admin.w.seed_chat(SOLTO, archived=True)
        admin.w.seed_chat("5511900001111@c.us")
        arq = admin.get("/api/julia/conversas?aba=arquivadas").json()
        assert [i["id"] for i in arq["data"]] == [_chave()] and arq["meta"]["total"] == 1
        todas = _ids(admin)
        assert _chave() not in todas and _chave("5511900001111@c.us") in todas

    def test_contato_only_filters_exclude_it(self, admin):
        admin.w.seed_chat(SOLTO)
        for q in ("operacao=compra", "status_sw=nao_pronto", "responsavel=11111111-1111-4111-8111-111111111111", "responsavel=sem", "atendimento=julia"):
            assert _chave() not in _ids(admin, f"?{q}"), q
        assert _chave() in _ids(admin, "?atendimento=manual")

    def test_search_matches_title_and_phone(self, admin):
        admin.w.seed_chat(SOLTO, title="Marcos Lima")
        assert _chave() in _ids(admin, "?q=marcos") and _chave() in _ids(admin, "?q=955554444")
        assert _chave() not in _ids(admin, "?q=zzz")

    def test_ordered_by_last_message(self, admin):
        admin.w.seed_chat(SOLTO, last_message_at="2030-01-01T00:00:00+00:00")
        assert admin.get("/api/julia/conversas").json()["data"][0]["id"] == _chave()

    def test_minhas_is_the_connection_owner(self, admin):
        admin.w.seed_chat(SOLTO)  # connection owned by OWNER_ID; the caller is TEST_USER_ID (org owner)
        assert _chave() not in _ids(admin, "?aba=minhas")

    def test_minhas_for_the_connection_owner(self, member_conn_owner):
        member_conn_owner.w.seed_chat(SOLTO)
        assert _chave() in _ids(member_conn_owner, "?aba=minhas")

    def test_a_member_does_not_see_chats_of_connections_they_do_not_own(self, member):
        member.w.seed_chat(SOLTO)
        assert _chave() not in _ids(member)

    def test_a_member_sees_chats_of_their_connection(self, member_conn_owner):
        member_conn_owner.w.seed_chat(SOLTO)
        assert _chave() in _ids(member_conn_owner)

    def test_pagination_total_counts_them(self, admin):
        for n in range(3):
            admin.w.seed_chat(f"551190000000{n}@c.us")
        r = admin.get("/api/julia/conversas?limit=2").json()
        assert r["meta"]["total"] == 4 and len(r["data"]) == 2

    def test_kanban_todas_column_has_them_and_arquivadas_counts(self, admin):
        admin.w.seed_chat(SOLTO)
        admin.w.seed_chat("5511900002222@c.us", archived=True)
        cols = admin.get("/api/julia/conversas?view=kanban").json()["data"]["colunas"]
        assert _chave() in {i["id"] for i in cols[0]["itens"]}
        assert cols[-1]["total"] == 1


class TestChatsTableHasNoIdColumn:
    """Regression (prod 500, 2026-12-01): real `whatsapp_chats` has NO `id` column (PK = connection_id + chat_id), but the
    mock DB auto-adds an `id` on insert, so `seed_chat` hid the bug. The row is set as-is here, exactly the prod shape."""

    def test_listing_works_when_chat_rows_have_no_id(self, admin):
        row = admin.w.seed_chat(SOLTO, title="Marcos")
        admin.w.sw.set_table_data("whatsapp_chats", [{k: v for k, v in row.items() if k != "id"}])
        r = admin.get("/api/julia/conversas")
        assert r.status_code == 200
        assert _chave() in {i["id"] for i in r.json()["data"]}
