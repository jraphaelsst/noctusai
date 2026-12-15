"""rev6 § 1 (server side): /eu, the dono capability, org_sem_processos, accepting from `recebida`, ascending rounds, the catalog, labels,
contract = files, imoveis for sale, the list hiding closed cases, the pt-BR 422, dry-run notices that never go out later, long negotiations,
and what an accepted case does to the property. Each defect has its red test here (live defects 1-15 of REV6 § 0)."""
from __future__ import annotations

import time

import pytest

from app.modules.processos import catalog, rotulos
from app.modules.processos.avisos import AvisoService, DryRunStaffLineSender
from app.modules.processos.identidade import papel_do_org_role, resolver_papel
from noctusai_lib.domain.real_estate import processo_venda as pack

from .conftest import (
    CORRETOR_A, CORRETOR_B, GILSON, JOSI, MARINA, ORG, OUTRA_ORG, Mundo, composicao_a_vista, composicao_financiada, proposta,
)
from .jornada import Jornada


# ---- § 1.1 /eu and § 1.2 the dono capability

def test_eu_says_who_the_server_thinks_you_are(mundo):
    d = mundo.get("/eu", GILSON).json()["data"]
    assert d == {"user_id": GILSON, "nome": "Gilson", "papel": "dono", "capacidades": []}
    assert mundo.get("/eu", MARINA).json()["data"] == {"user_id": MARINA, "nome": "Marina", "papel": "admin", "capacidades": ["minuta.aprovar"]}
    assert mundo.get("/eu", CORRETOR_A).json()["data"]["papel"] == "corretor"
    assert mundo.get("/eu", user=None, assertion=None).status_code == 401


def test_an_admin_holding_processos_dono_is_dono_and_the_capability_alone_never_lifts_a_corretor(mundo):
    mundo.repo.permissoes[(ORG, MARINA)] = {"minuta.aprovar", "processos.dono", "processos.responsavel"}
    mundo.repo.permissoes[(ORG, CORRETOR_A)] = {"processos.dono"}
    assert mundo.get("/eu", MARINA).json()["data"]["papel"] == "dono"
    assert mundo.get("/eu", CORRETOR_A).json()["data"]["papel"] == "corretor"
    # the dono-only financeiro opens for the lifted admin, stays shut for the corretor and for a plain admin
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    assert mundo.get(f"/{pid}/financeiro", MARINA).status_code == 200
    assert mundo.get(f"/{pid}/financeiro", JOSI).status_code == 403
    assert mundo.get(f"/{pid}/financeiro", CORRETOR_A).status_code == 403


def test_papel_mapping_of_org_roles():
    assert [papel_do_org_role(r) for r in ("owner", "admin", "juridico", "member", "corretor", "outro", None)] == \
        ["dono", "admin", "admin", "corretor", "corretor", None, None]
    assert resolver_papel("admin", {"processos.dono"}) == "dono" and resolver_papel("corretor", {"processos.dono"}) == "corretor"
    assert resolver_papel(None, {"processos.dono"}) is None and resolver_papel("admin", set()) == "admin"


def test_default_responsible_is_the_capability_holder_then_the_owner_and_equipe_reports_the_resolved_papel(mundo):
    pid = mundo.registrar()
    assert mundo.get(f"/{pid}").json()["data"]["agora"]["com_quem"]["user_id"] == GILSON          # nobody holds it: the org owner
    mundo.repo.permissoes[(ORG, MARINA)] = {"processos.dono"}
    pid2 = mundo.registrar(imovel_codigo="AP002")
    assert mundo.get(f"/{pid2}").json()["data"]["agora"]["com_quem"] == {"user_id": MARINA, "nome": "Marina"}   # holders first
    papeis = {e["user_id"]: e["papel"] for e in mundo.get("/equipe").json()["data"]}
    assert papeis[MARINA] == "dono" and papeis[JOSI] == "admin"
    part = {x["user_id"]: x["papel"] for x in mundo.get(f"/{pid2}/participantes").json()["data"]}
    assert part[MARINA] == "dono"
    # the proposal notice goes to the holder first
    assert any(e["chave"] == "proposta_registrada" and e["destinatario_user_id"] == MARINA for e in mundo.repo.envios)


# ---- defect 2 + § 1.4: decide straight from recebida / em_avaliacao

@pytest.mark.parametrize("antes", ["recebida", "em_avaliacao"])
def test_accept_straight_from_recebida_and_em_avaliacao_with_the_last_round_as_default(mundo, antes):
    pid = mundo.registrar()
    if antes == "em_avaliacao":
        mundo.ok(pid, "proposta_avaliacao_iniciada")
    d = mundo.ok(pid, "proposta_aceita", {})                       # one button: no modalidade, no composicao typed
    assert d["ficha"]["estado"] == "em_andamento" and d["ficha"]["modalidade"] == "financiado"
    assert d["ficha"]["valor_proposto_centavos"] == 100_000_000


@pytest.mark.parametrize("evento,para", [("proposta_recusada", "recusada"), ("contraproposta_do_vendedor_registrada", "contraproposta"),
                                          ("contraproposta_do_comprador_registrada", "contraproposta")])
def test_refuse_and_counter_straight_from_recebida(mundo, evento, para):
    pid = mundo.registrar()
    corpo = {"motivo": "Valor baixo"} if evento == "proposta_recusada" else {"composicao": composicao_financiada(valor_proposto_centavos=110_000_000, saldo={"valor_centavos": 85_000_000, "via": "financiamento_bancario"})}
    assert mundo.ok(pid, evento, corpo)["ficha"]["estado"] == para


def test_accept_with_a_bank_outside_the_list_uses_the_proposals_terms(mundo):
    pid = mundo.registrar(composicao=composicao_financiada(banco="outro", banco_texto="Banco Regional"))
    assert mundo.ok(pid, "proposta_aceita", {})["ficha"]["estado"] == "em_andamento"


# ---- defect 5 / § 1.8: one spelling for the bank

def test_bank_has_one_spelling_and_bb_is_accepted_on_read(mundo):
    assert "banco_do_brasil" in [b["valor"] for b in mundo.get("/catalogo").json()["data"]["bancos"]]
    pid = mundo.registrar(composicao=composicao_financiada(banco="bb"))                  # legacy alias read as banco_do_brasil
    d = mundo.ok(pid, "proposta_aceita", {})
    assert d["ficha"]["proposta"]["rodadas"][0]["composicao"]["banco"] == "banco_do_brasil"
    assert "bb" not in [c for c in pack.BANCOS]


def test_catalog_serves_every_enumeration_as_valor_rotulo(mundo):
    c = mundo.get("/catalogo").json()["data"]
    for k in ("bancos", "marcos_da_entrada", "sinal_vencimentos", "formas_pagamento", "origens_financiamento", "trilhas"):
        assert c[k] and all(set(x) >= {"valor", "rotulo"} and x["rotulo"] for x in c[k]), k
    assert [m["valor"] for m in c["marcos_da_entrada"]] == list(pack.MARCOS_DA_ENTRADA)       # the UI's spelling is THIS one (defect 4)
    assert {t["valor"] for t in c["trilhas"]} == {t.chave for t in pack.TRILHAS}                 # defect 6: documentos/contrato/..., not docs/ccv
    tipos = {campo["tipo"] for t in c["trilhas"] for campo in t["campos"]}
    assert tipos <= {"valor", "data", "instante", "inteiro", "booleano", "enum", "texto"} and "referencia" not in tipos      # defect 7
    assert all("evento" not in s for t in c["trilhas"] for s in t["subetapas"])                  # no more "first edge" guess
    assert "trilhas" not in mundo.get("/catalogo", CORRETOR_A).json()["data"]                    # the corretor keeps the narrow vocabulary


# ---- § 1.7 labels

def test_every_code_of_the_pack_has_an_explicit_accented_label():
    estados = set(pack.PROCESSO.states) | {s for t in pack.TRILHAS for s in t.machine.states}
    eventos = pack.todos_os_eventos() | {"comentario_publicado", "proxima_acao_removida", "processo_reaberto", "financeiro_atualizado"}
    guardas = {g for m in (pack.PROCESSO, *(t.machine for t in pack.TRILHAS)) for e in m.edges for g in e.guards}
    campos = {c.nome for t in pack.TRILHAS for c in t.campos}
    opcoes = {o for t in pack.TRILHAS for c in t.campos for o in c.opcoes} | set(pack.MODALIDADES) | set(catalog.ORIGENS_FINANCIAMENTO) | set(catalog.QUEM_PEDIU)
    opcoes |= set(pack.SINAL_VENCIMENTOS) | set(pack.MARCOS_DA_ENTRADA)
    faltam = {"estado": sorted(estados - set(rotulos.ESTADOS)), "evento": sorted(eventos - set(rotulos.EVENTOS) - {"imported_initial_state"} - set()),
              "guarda": sorted(guardas - set(rotulos.GUARDAS) - set(rotulos.FALTA)), "campo": sorted(campos - set(rotulos.CAMPOS)),
              "opcao": sorted(opcoes - set(rotulos.OPCOES))}
    assert not any(faltam.values()), f"codigos sem rotulo explicito: {faltam}"
    proibidas = ("trilha", "frente", "subetapa", "minuta", "modalidade", "aal2", "v1")
    textos = [r for r, _ in rotulos.ESTADOS.values()] + [a for _, a in rotulos.ESTADOS.values()] + list(rotulos.EVENTOS.values()) + list(rotulos.CAMPOS.values())
    ruins = [t for t in textos if any(p in t.lower() for p in proibidas)]
    assert not ruins, f"vocabulario proibido na tela: {ruins}"
    assert all(" " in r or r[:1].isupper() for r in rotulos.EVENTOS.values())


# ---- defect 8 / § 1.9: rounds ascending

def test_rodadas_are_ascending_and_ultima_is_the_highest(mundo):
    pid = mundo.registrar()
    for i in range(3):
        ev = "contraproposta_do_vendedor_registrada" if i % 2 == 0 else "contraproposta_do_comprador_registrada"
        mundo.ok(pid, ev, {"composicao": composicao_financiada(valor_proposto_centavos=100_000_000 + i, saldo={"valor_centavos": 75_000_000 + i, "via": "financiamento_bancario"})})
    f = mundo.get(f"/{pid}").json()["data"]["proposta"]
    assert [r["rodada_n"] for r in f["rodadas"]] == [1, 2, 3, 4] and f["ultima"]["rodada_n"] == 4 and f["rodada_atual"] == 4
    assert [r["rodada_n"] for r in mundo.get(f"/{pid}/propostas").json()["data"]] == [1, 2, 3, 4]
    assert [r["rodada_n"] for r in mundo.get(f"/{pid}/status", CORRETOR_A).json()["data"]["propostas"]] == [1, 2, 3, 4]


# ---- defect 9 / § 1.10: the contract is FILES

def _doc_confirmado(mundo, pid, nome="contrato.pdf"):
    return Jornada(mundo, pid).enviar_arquivo_do_contrato(nome=nome)


def test_contract_versions_come_from_confirmed_files_newest_first_and_the_approval_gate_is_unchanged(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    j = Jornada(mundo, pid)
    assert mundo.get(f"/{pid}/minuta").json()["data"] == {"estado": "em_redacao", "vigente": None, "versoes": []}
    v1 = j.enviar_arquivo_do_contrato(nome="contrato-v1.pdf")
    v2 = j.enviar_arquivo_do_contrato(nome="contrato-v2.pdf")
    assert (v1["versao_n"], v2["versao_n"]) == (1, 2) and v2["criada_em"]
    m = mundo.get(f"/{pid}/minuta").json()["data"]
    assert [(v["versao_n"], v["nome"], v["estado"]) for v in m["versoes"]] == [(2, "contrato-v2.pdf", "rascunho"), (1, "contrato-v1.pdf", "rascunho")]
    assert all(v["criada_em"] and v["documento_id"] and v["redigida_por"]["nome"] == "Gilson" for v in m["versoes"])
    mundo.ok(pid, "minuta_enviada_para_aprovacao", {"trilha": "contrato"})
    aprovar = lambda user, **kw: mundo.comando(pid, "minuta_aprovada", {"trilha": "contrato", "versao_n": 2}, user, **kw)
    assert aprovar(JOSI).json()["code"] == "papel_insuficiente"                                   # capability gate untouched: a non-approver is refused
    assert aprovar(MARINA).status_code == 200                                                     # an approver approves with no second factor
    m = mundo.get(f"/{pid}/minuta").json()["data"]
    assert m["vigente"]["versao_n"] == 2 and [v["estado"] for v in m["versoes"]] == ["vigente", "substituida"]


def test_contract_version_rules(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    j = Jornada(mundo, pid)
    mundo.documentar(pid)
    v = mundo.servico.carregar(ORG, pid).versao
    corpo = {"documento_id": "9" * 8 + "-1111-4111-8111-" + "2" * 12, "expected_version": v}
    assert mundo.post(f"/{pid}/minuta/versoes", corpo).json()["code"] == "documento_nao_encontrado"
    r = mundo.post(f"/{pid}/documentos/uploads", {"parte": "venda", "tipo": "contrato", "nome": "c.pdf", "mime": "application/pdf", "tamanho_bytes": 10})
    doc = r.json()["data"]["documento_id"]
    v = mundo.servico.carregar(ORG, pid).versao
    assert mundo.post(f"/{pid}/minuta/versoes", {"documento_id": doc, "expected_version": v}).json()["code"] == "upload_nao_confirmado"
    v1 = j.enviar_arquivo_do_contrato()
    ultimo = mundo.get(f"/{pid}/minuta").json()["data"]["versoes"][0]["documento_id"]
    v = mundo.servico.carregar(ORG, pid).versao
    assert mundo.post(f"/{pid}/minuta/versoes", {"documento_id": ultimo, "expected_version": v}).json()["code"] == "versao_ja_registrada"   # no double version
    assert mundo.post(f"/{pid}/minuta/versoes", {"documento_id": ultimo, "expected_version": v - 1}).status_code == 409                      # stale tab
    assert mundo.post(f"/{pid}/minuta/versoes", {"documento_id": ultimo}).json()["code"] == "expected_version_obrigatorio"
    assert mundo.post(f"/{pid}/minuta/versoes", {"documento_id": ultimo, "expected_version": v, "x": 1}).status_code == 422
    assert mundo.post(f"/{pid}/minuta/versoes", {"documento_id": ultimo, "expected_version": v}, CORRETOR_A).status_code == 403
    assert mundo.post(f"/{pid}/minuta/versoes", {"documento_id": ultimo, "expected_version": v}, chave=None).json()["code"] == "idempotency_key_obrigatoria"
    assert v1["versao_n"] == 1


def test_contract_version_is_idempotent_by_key(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    mundo.documentar(pid)
    dados = b"%PDF-1.4 x"
    doc = mundo.post(f"/{pid}/documentos/uploads", {"parte": "venda", "tipo": "contrato", "nome": "c.pdf", "mime": "application/pdf", "tamanho_bytes": len(dados)}).json()["data"]["documento_id"]
    mundo.chamar("PUT", f"/{pid}/documentos/{doc}/conteudo", GILSON, raw=dados, headers={"Content-Type": "application/pdf"})
    mundo.post(f"/{pid}/documentos/{doc}/confirmar", {})
    v = mundo.servico.carregar(ORG, pid).versao
    k = "5f0e7b3a-2c4d-4e6f-8a1b-3c5d7e9f0a1b"
    a = mundo.post(f"/{pid}/minuta/versoes", {"documento_id": doc, "expected_version": v}, chave=k)
    b = mundo.post(f"/{pid}/minuta/versoes", {"documento_id": doc, "expected_version": v}, chave=k)
    assert a.status_code == 201 and b.status_code == 201 and b.headers.get("Idempotent-Replayed") == "true" and b.json() == a.json()
    assert len(mundo.get(f"/{pid}/minuta").json()["data"]["versoes"]) == 1


# ---- § 1.11 / 1.12 / 1.13

def test_imoveis_search_offers_only_properties_for_sale(mundo):
    mundo.imoveis.append({"org_id": ORG, "codigo": "AP003", "titulo": "Apartamento para alugar", "bairro": "Centro", "valor_tabela_centavos": 0, "corretor_principal": None})
    mundo.imoveis.append({"org_id": ORG, "codigo": "AP004", "titulo": "Apartamento sem preco", "bairro": "Centro", "valor_tabela_centavos": None, "corretor_principal": None})
    codigos = [i["codigo"] for i in mundo.get("/imoveis?q=ap").json()["data"]]
    assert sorted(codigos) == ["AP001", "AP002"]


def test_imoveis_blank_q_lists_the_first_properties_for_sale_in_a_stable_order(mundo):
    mundo.imoveis.append({"org_id": ORG, "codigo": "AP000", "titulo": "Casa para alugar", "bairro": "Centro", "valor_tabela_centavos": 0, "corretor_principal": None})
    mundo.imoveis.append({"org_id": OUTRA_ORG, "codigo": "ZZ001", "titulo": "Outra org", "bairro": "Centro", "valor_tabela_centavos": 50_000_000, "corretor_principal": None})
    for url in ("/imoveis", "/imoveis?q=", "/imoveis?q=%20%20"):
        r = mundo.get(url)
        assert r.status_code == 200, url
        assert [i["codigo"] for i in r.json()["data"]] == ["AP001", "AP002"]          # rentals out, other org out, ordered by code


def test_imoveis_blank_q_respects_the_limit(mundo):
    for n in range(30):
        mundo.imoveis.append({"org_id": ORG, "codigo": f"BB{n:03d}", "titulo": f"Casa {n}", "bairro": "Centro", "valor_tabela_centavos": 10_000_000, "corretor_principal": None})
    assert len(mundo.get("/imoveis").json()["data"]) == 20
    assert len(mundo.get("/imoveis?limit=3").json()["data"]) == 3
    assert [i["codigo"] for i in mundo.get("/imoveis?q=bb02").json()["data"]] == [f"BB02{n}" for n in range(10)]  # a term still narrows


def test_list_hides_closed_cases_by_default_and_etapa_encerrado_lists_them(mundo):
    aberto = mundo.registrar()
    recusado = mundo.registrar(imovel_codigo="AP002")
    mundo.ok(recusado, "proposta_recusada", {"motivo": "Sem acordo"})
    ids = lambda r: {i["processo_id"] for i in r.json()["data"]}
    assert ids(mundo.get("")) == {aberto}
    todos = mundo.get("?etapa=encerrado")
    assert ids(todos) == {recusado} and todos.json()["meta"]["contadores"]["encerrados"] == 1
    assert mundo.get("").json()["meta"]["contadores"]["todos"] == len(ids(mundo.get("")))
    assert all(i["agora"]["frase"] for i in mundo.get("").json()["data"])                       # every row says where the case is
    assert "com_quem" in mundo.get("").json()["data"][0]["agora"]
    assert mundo.get("", CORRETOR_A).json()["data"][0]["agora"]["com_quem"] is None              # the corretor's row never names a person


def test_422_is_ptbr_with_a_field_list(mundo):
    r = mundo.post("", {**proposta(), "composicao": {"valor_proposto_centavos": "x"}}, CORRETOR_A)
    j = r.json()
    assert r.status_code == 422 and j["code"] == "campo_invalido" and isinstance(j["detail"], str) and j["campos"]
    assert all(set(c) == {"chave", "mensagem"} and c["mensagem"].endswith(".") for c in j["campos"])
    assert "composicao.valor_proposto_centavos" in {c["chave"] for c in j["campos"]}
    # defect 1: the UI's invented field is refused by NAME, in words
    r = mundo.post("", {**proposta(), "composicao": {**composicao_financiada(), "valor_tabela_centavos": 1}}, CORRETOR_A)
    assert r.status_code == 422 and {"chave": "composicao.valor_tabela_centavos", "mensagem": "Campo não reconhecido."} in r.json()["campos"]
    assert mundo.post("", None, CORRETOR_A, raw=b"{").json()["code"] == "campo_invalido"


# ---- notices born in dry-run are final

def test_dry_run_notices_are_born_simulado_never_pendente_so_a_later_switch_cannot_send_them():
    m = Mundo()
    m.avisos = AvisoService(m.repo, m.identidade, DryRunStaffLineSender())
    m.servico.avisos = m.avisos
    m.registrar()
    estados = {e["status"] for e in m.repo.envios}
    assert estados == {"simulado"} and m.repo.listar_pendentes(50) == []
    # ... and with the real sender the same notice IS pending (the mode decides at enqueue time)
    real = Mundo()
    real.registrar()
    assert {e["status"] for e in real.repo.envios} == {"pendente"}


# ---- long negotiations: no hidden limit, no slow read

def test_25_rounds_alternating_sides_are_accepted_and_reads_stay_fast(mundo):
    pid = mundo.registrar()
    for i in range(25):
        ev = "contraproposta_do_vendedor_registrada" if i % 2 == 0 else "contraproposta_do_comprador_registrada"
        valor = 100_000_000 - (i * 10_000)
        mundo.ok(pid, ev, {"composicao": composicao_financiada(valor_proposto_centavos=valor, saldo={"valor_centavos": valor - 25_000_000, "via": "financiamento_bancario"})})
    t0 = time.perf_counter()
    f = mundo.get(f"/{pid}").json()["data"]
    assert time.perf_counter() - t0 < 1.0
    assert f["proposta"]["rodada_atual"] == 26 and len(f["proposta"]["rodadas"]) == 26
    assert mundo.ok(pid, "proposta_aceita", {})["ficha"]["estado"] == "em_andamento"
    assert mundo.get(f"/{pid}/historico").json()["total"] >= 27


# ---- what an accepted case does to the property

def test_an_accepted_case_retires_the_other_open_proposals_and_blocks_a_second_acceptance_until_it_is_cancelled(mundo):
    a, b, c = mundo.registrar(), mundo.registrar(CORRETOR_B), mundo.registrar(CORRETOR_A)
    mundo.ok(b, "proposta_aceita", {})
    assert mundo.servico.carregar(ORG, a).estado == "preterida" and mundo.servico.carregar(ORG, c).estado == "preterida"
    novo = mundo.registrar()                                                    # a NEW proposal on a taken property can be registered...
    r = mundo.comando(novo, "proposta_aceita", {})                              # ...but not accepted while the other case stands
    assert r.status_code == 409 and r.json()["code"] == "imovel_ja_com_proposta_aceita"
    mundo.ok(b, "processo_cancelado", {"motivo": "Comprador desistiu da compra"})
    assert mundo.ok(novo, "proposta_aceita", {})["ficha"]["estado"] == "em_andamento"          # cancelling frees it


def test_a_cancelled_sale_cannot_be_reopened_while_another_sale_holds_the_property(mundo):
    """Found by the campo de provas (run 48000484802): reopening a cancelled sale succeeded while another sale of the SAME property was accepted,
    leaving two sales of one property in progress. Reopening takes the property back, so it has the same guard as accepting."""
    a = mundo.registrar()
    mundo.ok(a, "proposta_aceita", {})
    mundo.ok(a, "processo_cancelado", {"motivo": "Comprador sem credito"})
    b = mundo.registrar(CORRETOR_B)                                                                 # a NEW proposal (the old ones were retired)
    mundo.ok(b, "proposta_aceita", {})                                                              # cancelling freed it: B holds it now
    r = mundo.comando(a, "processo_reaberto", {"motivo": "Comprador voltou a comprar"})
    assert r.status_code == 409 and r.json()["code"] == "imovel_ja_com_proposta_aceita"
    assert mundo.servico.carregar(ORG, a).estado == "cancelado"
    mundo.ok(b, "processo_cancelado", {"motivo": "Desistiu tambem"})
    assert mundo.ok(a, "processo_reaberto", {"motivo": "Comprador voltou a comprar"})["ficha"]["estado"] == "em_andamento"    # free again: reopens


def test_a_closed_sale_keeps_the_property_taken(mundo):
    pid = mundo.registrar()
    mundo.ok(pid, "proposta_aceita", {})
    Jornada(mundo, pid).ate_encerrar()
    assert mundo.servico.carregar(ORG, pid).estado == "encerrado"
    novo = mundo.registrar()
    assert mundo.comando(novo, "proposta_aceita", {}).json()["code"] == "imovel_ja_com_proposta_aceita"


# ---- the Supabase twin does what the Fake does (the Fake hid the drift)

def test_supabase_repo_parity_for_what_rev6_added():
    from .test_seguranca import RecClient
    from app.modules.processos.repo import SupabaseProcessoRepo

    c = RecClient({"imoveis_catalogo": [], "processo_permissoes": [{"user_id": MARINA, "permissao": "processos.dono"}, {"user_id": MARINA, "permissao": "minuta.aprovar"},
                                                         {"user_id": JOSI, "permissao": "minuta.aprovar"}]})
    repo = SupabaseProcessoRepo(c)
    repo.buscar_imoveis(ORG, "ap", 5)
    assert [a for a, _ in c.chamadas("imoveis_catalogo", "gt")] == [("valor_venda", 0)]          # only for sale, like the Fake
    assert repo.listar_permissoes(ORG) == {MARINA: frozenset({"processos.dono", "minuta.aprovar"}), JOSI: frozenset({"minuta.aprovar"})}
    assert ("org_id", ORG) in [a for a, _ in c.chamadas("processo_permissoes", "eq")]


def test_migration_widens_the_checks_by_lookup_and_is_rerunnable():
    from pathlib import Path

    from noctusai_lib.testing.migrations import migration_sql

    sql = migration_sql(Path(__file__).resolve().parents[3], "processo_rev6_dono_e_contrato")
    codigo = "\n".join(l for l in sql.splitlines() if not l.strip().startswith("--"))
    assert "'processos.dono'" in codigo and "'contrato'" in codigo and "'minuta.aprovar'" in codigo and "'certidao'" in codigo
    assert "pg_constraint" in codigo and "pg_get_constraintdef" in codigo                 # the CHECK names are looked up, never guessed
    assert codigo.count("NOT VALID") == 2 and codigo.count("VALIDATE CONSTRAINT") == 2 and "lock_timeout" in codigo
    assert "user_id" not in codigo.replace("processo_permissoes", "")                      # no user id, name or e-mail in a migration


def test_occupancy_reads_the_stream_not_the_index_terminal_flag(mundo):
    """A given-up proposal never occupies the property (judged from the stream's STATE), and since rev7 L15 the index flags it terminal too."""
    a, b = mundo.registrar(), mundo.registrar(CORRETOR_B)
    mundo.ok(a, "proposta_desistida", {"motivo": "Comprador desistiu da proposta"})
    assert [r["terminal"] for r in mundo.repo.listar_indice(ORG, imovel_codigo="AP001") if r["processo_id"] == a] == [True]
    assert mundo.ok(b, "proposta_aceita", {})["ficha"]["estado"] == "em_andamento"


def test_supabase_occupancy_query_is_org_and_property_scoped_without_a_terminal_filter():
    from .test_seguranca import RecClient
    from app.modules.processos.repo import SupabaseProcessoRepo

    c = RecClient({"processo_indice": []})
    SupabaseProcessoRepo(c).listar_indice(ORG, imovel_codigo="AP001")
    eqs = [a for a, _ in c.chamadas("processo_indice", "eq")]
    assert ("org_id", ORG) in eqs and ("imovel_codigo", "AP001") in eqs and all(a[0] != "terminal" for a in eqs)


# ---- review fixes: confirmar, one principal, accept first on recebida

def test_recebida_principal_is_accept_for_staff_and_avaliacao_stays_secondary_after_the_counters(mundo):
    pid = mundo.registrar()
    itens = mundo.get(f"/{pid}", GILSON).json()["data"]["passos_possiveis"]
    cmds = [i["comando"] for i in itens]
    assert [i["comando"] for i in itens if i["tipo"] == "principal"] == ["proposta_aceita"]
    assert cmds[0] == "proposta_aceita" and cmds.index("proposta_avaliacao_iniciada") > cmds.index("contraproposta_do_comprador_registrada")
    assert next(i for i in itens if i["comando"] == "proposta_avaliacao_iniciada")["tipo"] == "secundario"


def test_confirmar_is_set_for_accept_close_and_every_danger_item_and_null_elsewhere(mundo):
    pid = mundo.registrar()
    itens = mundo.get(f"/{pid}", GILSON).json()["data"]["passos_possiveis"]
    aceita = next(i for i in itens if i["comando"] == "proposta_aceita")
    assert aceita["confirmar"] == "Aceitar a proposta de R$ 1.000.000,00? As outras propostas deste imóvel serão dispensadas."
    for i in itens:
        assert (i["confirmar"] is not None) == (i["comando"] == "proposta_aceita" or i["tipo"] == "perigo"), i["comando"]
    mundo.ok(pid, "proposta_aceita", {})
    jor = Jornada(mundo, pid)
    itens = jor.passos(GILSON)
    assert all((i["confirmar"] is not None) == (i["tipo"] == "perigo" or i["comando"] == "processo_encerrado") for i in itens)
    assert next(i for i in itens if i["comando"] == "processo_encerrado")["confirmar"]


def test_at_most_one_principal_and_the_blocked_contract_step_stays_blocked(mundo):
    from app.modules.processos.passos import SEM_VERSAO

    pid = mundo.registrar()
    mundo.ok(pid, "proposta_aceita", {})
    mundo.abrir_contrato(pid)
    itens = Jornada(mundo, pid).passos(GILSON)
    assert next(i for i in itens if i["comando"] == "minuta_enviada_para_aprovacao")["bloqueado"] == SEM_VERSAO      # the UI says "Enviar contrato"
    assert sum(1 for i in itens if i["tipo"] == "principal") <= 1
    jor = Jornada(mundo, pid)
    for _ in range(60):
        assert sum(1 for i in jor.passos(GILSON) if i["tipo"] == "principal") <= 1
        if jor.um_passo_feliz() in (None, "processo_encerrado"):
            break


# ---- rev8: the financing origin is optional (nothing reads it); validated when sent, refused without financing

def _registrar(mundo, comp):
    return mundo.post("", proposta(imovel_codigo="AP001", forma="financiado", comprador_nome="TESTE origem", composicao=comp), CORRETOR_A)


def _sem_origem(**over):
    c = composicao_financiada(**over)
    c.pop("origem_financiamento", None)
    return c


def test_origem_financiamento_is_optional_for_a_financed_proposal(mundo):
    r = _registrar(mundo, _sem_origem())
    assert r.status_code == 201, r.text
    pid = r.json()["data"]["processo_id"]
    comp = mundo.get(f"/{pid}", GILSON).json()["data"]["proposta"]["ultima"]["composicao"]
    assert comp["banco"] == "caixa" and "origem_financiamento" not in comp


def test_origem_financiamento_when_sent_is_validated_against_the_catalogue_and_kept(mundo):
    ruim = _registrar(mundo, composicao_financiada(origem_financiamento="qualquer_coisa"))
    assert ruim.status_code == 422 and ruim.json()["code"] == "campo_invalido"
    bom = _registrar(mundo, composicao_financiada(origem_financiamento="ja_aprovado_fora"))
    assert bom.status_code == 201, bom.text
    pid = bom.json()["data"]["processo_id"]
    assert mundo.get(f"/{pid}", GILSON).json()["data"]["proposta"]["ultima"]["composicao"]["origem_financiamento"] == "ja_aprovado_fora"


def test_origem_financiamento_is_still_refused_without_financing(mundo):
    r = mundo.post("", proposta(imovel_codigo="AP001", forma="a_vista", comprador_nome="TESTE origem a vista",
                                composicao=composicao_a_vista(origem_financiamento="ja_aprovado_fora")), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido"


class _OutroGravaNoMeio:
    """The event store the service sees: just before it appends an acceptance, ANOTHER writer commits one on the same property -- exactly
    what two requests in the same instant do (the service READ `ocupado` as free, then appends to a different stream)."""

    def __init__(self, real, uma_vez):
        self._real, self._uma_vez = real, uma_vez

    def append(self, org, stream_type, stream_id, events, **kw):
        if self._uma_vez and events[0].event_type == "proposta_aceita":
            gancho, self._uma_vez = self._uma_vez, None
            gancho()
        return self._real.append(org, stream_type, stream_id, events, **kw)

    def __getattr__(self, nome):
        return getattr(self._real, nome)


def test_two_acceptances_in_the_same_instant_leave_exactly_one_sale_on_the_property(mundo):
    """Found by the campo de provas (journey 13): both requests read the property as free and both accepted (two sales, one property). The
    index the append runs inside (migration 408, unique per org + property while a sale occupies it) refuses the loser; the service says 409."""
    from noctusai_lib.domain.event_store import NewEvent

    from app.modules.processos.service import STREAM

    a, b = mundo.registrar(), mundo.registrar(CORRETOR_B)
    aceite_de_a = NewEvent("proposta_aceita", {"de": "recebida", "para": "em_andamento", "modalidade": "financiado", "composicao": composicao_financiada(),
                                               "trilhas": {}, "proxima_acao": None})
    mundo.servico.store = _OutroGravaNoMeio(mundo.es, lambda: mundo.es.append(ORG, STREAM, a, [aceite_de_a], expected_version=mundo.servico.carregar(ORG, a).versao))
    r = mundo.comando(b, "proposta_aceita", {})
    assert r.status_code == 409 and r.json()["code"] == "imovel_ja_com_proposta_aceita", r.text
    assert mundo.servico.carregar(ORG, b).estado != "em_andamento"
    assert sum(1 for q in (a, b) if mundo.es.tables["processo_indice"][q]["ocupa_imovel"]) == 1
