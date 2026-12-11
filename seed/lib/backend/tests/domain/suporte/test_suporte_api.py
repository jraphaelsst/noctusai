"""Suporte API: auth boundary (strict 401), org isolation (404), lifecycle, events, notices."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from noctusai_lib.domain.suporte import ESTADOS, TRANSICOES, pode_transicionar

from .conftest import COLEGA_A, EQUIPE, MEMBRO_A, ORG_A, abrir, hdr

EQ = "/api/admin/suporte/chamados"
ME = "/api/suporte/chamados"


class TestAuthBoundary:
    def test_member_routes_strict_401_without_token(self, harness):
        assert harness.client.get(ME).status_code == 401
        assert harness.client.post(ME, json={"titulo": "abc", "descricao": "x"}).status_code == 401
        assert harness.client.get(f"{ME}/00000000-0000-0000-0000-000000000000").status_code == 401

    def test_triage_routes_strict_401_without_token(self, harness):
        assert harness.client.get(EQ).status_code == 401
        assert harness.client.post(f"{EQ}/x/assumir").status_code == 401

    def test_member_token_is_403_on_platform_tier(self, harness):
        assert harness.client.get(EQ, headers=hdr("membro-a")).status_code == 403
        assert harness.client.get(EQ, headers=hdr("admin-a")).status_code == 403  # org admin is not platform admin


class TestAbrir:
    def test_ac6_opens_aberto_with_event_and_notice(self, harness):
        c = abrir(harness, pagina_atual="/leads")
        assert c["estado"] == "aberto" and c["produto"] == "core" and c["origem"] == "botao_direto"
        assert c["numero"] == 1 and "autor_email" not in c
        ev = harness.client.get(f"{ME}/{c['id']}", headers=hdr("membro-a")).json()["data"]["eventos"]
        assert [e["event_type"] for e in ev] == ["created"] and ev[0]["actor_kind"] == "membro"
        n = harness.store.notificacoes
        assert len(n) == 1 and n[0]["user_id"] == EQUIPE
        assert "nº 1" in n[0]["titulo"] and "Não consigo" not in (n[0]["titulo"] + n[0]["mensagem"])

    def test_conversation_link_sets_origin(self, harness):
        cid = "11111111-1111-1111-1111-111111111111"
        harness.store.conversa_donos[cid] = (ORG_A, MEMBRO_A)
        c = abrir(harness, conversa_id=cid)
        assert c["origem"] == "pedido_na_conversa" and c["conversa_id"] == cid

    def test_a_conversation_that_is_not_the_members_is_never_linked(self, harness):
        cid = "22222222-2222-2222-2222-222222222222"
        harness.store.conversa_donos[cid] = (ORG_A, COLEGA_A)  # a colleague's chat
        c = abrir(harness, conversa_id=cid)
        assert c["conversa_id"] is None and c["origem"] == "botao_direto"
        c2 = abrir(harness, conversa_id="33333333-3333-3333-3333-333333333333")  # never stored
        assert c2["conversa_id"] is None

    def test_validation(self, harness):
        r = harness.client.post(ME, json={"titulo": "ab", "descricao": "x"}, headers=hdr("membro-a"))
        assert r.status_code == 422
        r = harness.client.post(ME, json={"titulo": "abc", "descricao": "x", "produto": "igig"}, headers=hdr("membro-a"))
        assert r.status_code == 422  # product is the mount's, never the caller's

    def test_notice_failure_never_loses_the_ticket(self, harness):
        harness.store.falhar_notificacao = RuntimeError("bell down")
        c = abrir(harness)
        assert harness.client.get(f"{ME}/{c['id']}", headers=hdr("membro-a")).status_code == 200


class TestVisibility:
    def test_ac8_member_sees_only_own_admin_sees_org(self, harness):
        abrir(harness, "membro-a"); abrir(harness, "colega-a"); abrir(harness, "membro-b")
        meus = harness.client.get(ME, headers=hdr("membro-a")).json()
        assert meus["total"] == 1
        org = harness.client.get(f"{ME}?escopo=org", headers=hdr("admin-a")).json()
        assert org["total"] == 2
        r = harness.client.get(f"{ME}?escopo=org", headers=hdr("membro-a"))
        assert r.status_code == 403 and r.json()["detail"]["code"] == "apenas_admin_da_organizacao"

    def test_ac14_other_org_is_404_not_403(self, harness):
        c = abrir(harness, "membro-b")
        r = harness.client.get(f"{ME}/{c['id']}", headers=hdr("membro-a"))
        assert r.status_code == 404 and r.json()["detail"]["code"] == "chamado_nao_encontrado"
        assert harness.client.get(f"{ME}/{c['id']}", headers=hdr("admin-a")).status_code == 404

    def test_colleague_ticket_is_404_for_a_plain_member_and_view_only_for_the_org_admin(self, harness):
        c = abrir(harness, "colega-a")
        assert harness.client.get(f"{ME}/{c['id']}", headers=hdr("membro-a")).status_code == 404
        assert harness.client.get(f"{ME}/{c['id']}", headers=hdr("admin-a")).status_code == 200
        r = harness.client.post(f"{ME}/{c['id']}/mensagens", json={"conteudo": "oi"}, headers=hdr("admin-a"))
        assert r.status_code == 403 and r.json()["detail"]["code"] == "somente_autor"  # S5: view only
        assert harness.client.post(f"{ME}/{c['id']}/cancelar", headers=hdr("admin-a")).status_code == 403


class TestLifecycle:
    def test_ac10_illegal_transition_is_refused_and_writes_no_event(self, harness):
        c = abrir(harness)
        r = harness.client.post(f"{EQ}/{c['id']}/resolver", json={"motivo_resolucao": "orientacao_dada"}, headers=hdr("equipe"))
        assert r.status_code == 409 and r.json()["detail"]["code"] == "transicao_invalida"
        ev = harness.client.get(f"{EQ}/{c['id']}", headers=hdr("equipe")).json()["data"]["eventos"]
        assert len(ev) == 1

    def test_table_has_no_way_out_of_fechado(self):
        assert TRANSICOES["fechado"] == frozenset() and all(s in ESTADOS for t in TRANSICOES.values() for s in t)
        assert pode_transicionar("aberto", "em_atendimento") and not pode_transicionar("aberto", "resolvido")

    def test_full_path_with_events_notices_rating(self, harness):
        c = abrir(harness)
        cid = c["id"]
        r = harness.client.post(f"{EQ}/{cid}/mensagens", json={"conteudo": "Já vamos ver."}, headers=hdr("equipe"))
        assert r.status_code == 201  # replying to an `aberto` ticket assumes it first
        d = harness.client.get(f"{EQ}/{cid}", headers=hdr("equipe")).json()["data"]
        assert d["estado"] == "em_atendimento" and d["atribuido_a"] == EQUIPE
        harness.client.post(f"{EQ}/{cid}/aguardar-cliente", json={"conteudo": "Qual o navegador?"}, headers=hdr("equipe"))
        r = harness.client.post(f"{ME}/{cid}/mensagens", json={"conteudo": "Chrome."}, headers=hdr("membro-a"))
        assert r.status_code == 201
        assert harness.client.get(f"{ME}/{cid}", headers=hdr("membro-a")).json()["data"]["estado"] == "em_atendimento"
        r = harness.client.post(f"{EQ}/{cid}/resolver", json={"motivo_resolucao": "defeito_corrigido", "conteudo": "Corrigido."}, headers=hdr("equipe"))
        assert r.status_code == 200 and r.json()["data"]["estado"] == "resolvido"
        r = harness.client.post(f"{ME}/{cid}/avaliacao", json={"nota": 5, "comentario": "ótimo"}, headers=hdr("membro-a"))
        assert r.status_code == 200 and r.json()["data"]["estado"] == "fechado" and r.json()["data"]["nota"] == 5
        types = [e["event_type"] for e in harness.client.get(f"{ME}/{cid}", headers=hdr("membro-a")).json()["data"]["eventos"]]
        assert types == ["created", "chamado_assumido", "chamado_respondido_pela_equipe", "aguardando_cliente_marcado",
                         "cliente_respondeu", "chamado_resolvido", "chamado_avaliado", "chamado_fechado"]
        titulos = [n["titulo"] for n in harness.store.notificacoes if n["user_id"] == MEMBRO_A]
        assert any("respondeu seu chamado" in t for t in titulos) and any("foi resolvido" in t for t in titulos)

    def test_internal_notes_never_reach_the_member(self, harness):
        c = abrir(harness)
        harness.client.post(f"{EQ}/{c['id']}/mensagens", json={"conteudo": "cliente chato", "interna": True}, headers=hdr("equipe"))
        d = harness.client.get(f"{ME}/{c['id']}", headers=hdr("membro-a")).json()["data"]
        assert d["mensagens"] == []
        assert len(harness.client.get(f"{EQ}/{c['id']}", headers=hdr("equipe")).json()["data"]["mensagens"]) == 1

    def test_cancel_only_aberto_by_author(self, harness):
        c = abrir(harness)
        r = harness.client.post(f"{ME}/{c['id']}/cancelar", headers=hdr("membro-a"))
        assert r.status_code == 200 and r.json()["data"]["estado"] == "fechado"
        assert r.json()["data"]["motivo_resolucao"] == "cancelado_pelo_autor"
        c2 = abrir(harness)
        harness.client.post(f"{EQ}/{c2['id']}/assumir", headers=hdr("equipe"))
        assert harness.client.post(f"{ME}/{c2['id']}/cancelar", headers=hdr("membro-a")).status_code == 409

    def test_ac11_reopen_within_window_and_refused_after(self, harness):
        c = abrir(harness)
        harness.client.post(f"{EQ}/{c['id']}/assumir", headers=hdr("equipe"))
        harness.client.post(f"{EQ}/{c['id']}/resolver", json={"motivo_resolucao": "orientacao_dada"}, headers=hdr("equipe"))
        r = harness.client.post(f"{ME}/{c['id']}/reabrir", headers=hdr("membro-a"))
        assert r.status_code == 200 and r.json()["data"]["estado"] == "em_atendimento"
        harness.client.post(f"{EQ}/{c['id']}/resolver", json={"motivo_resolucao": "orientacao_dada"}, headers=hdr("equipe"))
        harness.store.atualizar_campos(c["id"], {"resolvido_em": (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()})
        r = harness.client.post(f"{ME}/{c['id']}/reabrir", headers=hdr("membro-a"))
        assert r.status_code == 409 and r.json()["detail"]["code"] == "prazo_reabertura_expirado"

    def test_rating_needs_resolution(self, harness):
        c = abrir(harness)
        r = harness.client.post(f"{ME}/{c['id']}/avaliacao", json={"nota": 4}, headers=hdr("membro-a"))
        assert r.status_code == 409 and r.json()["detail"]["code"] == "ainda_nao_resolvido"

    def test_triage_changes_are_events(self, harness):
        c = abrir(harness)
        r = harness.client.patch(f"{EQ}/{c['id']}", json={"categoria": "defeito", "prioridade": "alta"}, headers=hdr("equipe"))
        assert r.status_code == 200 and r.json()["data"]["categoria"] == "defeito" and r.json()["data"]["prioridade"] == "alta"
        types = [e["event_type"] for e in harness.client.get(f"{EQ}/{c['id']}", headers=hdr("equipe")).json()["data"]["eventos"]]
        assert types[-2:] == ["chamado_recategorizado", "prioridade_alterada"]

    def test_close_aberto_needs_a_reason(self, harness):
        c = abrir(harness)
        assert harness.client.post(f"{EQ}/{c['id']}/fechar", json={}, headers=hdr("equipe")).status_code == 422
        r = harness.client.post(f"{EQ}/{c['id']}/fechar", json={"motivo_resolucao": "duplicado"}, headers=hdr("equipe"))
        assert r.status_code == 200 and r.json()["data"]["motivo_fechamento"] == "cancelado"


class TestTriageList:
    def test_ac9_lists_all_orgs_oldest_first_with_filters_and_conversation(self, harness):
        a = abrir(harness, "membro-a"); b = abrir(harness, "membro-b", categoria="defeito")
        harness.store.conversas["cv"] = [{"papel": "user", "conteudo": "oi", "created_at": "t"}]
        r = harness.client.get(EQ, headers=hdr("equipe")).json()
        assert [x["id"] for x in r["data"]] == [a["id"], b["id"]] and r["total"] == 2
        assert [x["id"] for x in harness.client.get(f"{EQ}?categoria=defeito", headers=hdr("equipe")).json()["data"]] == [b["id"]]
        assert harness.client.get(f"{EQ}?estado=banana", headers=hdr("equipe")).status_code == 422
        assert harness.client.get(f"{EQ}/nao-existe", headers=hdr("equipe")).status_code == 404
