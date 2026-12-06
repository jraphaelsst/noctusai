"""AC8-AC11, AC28/29, AC31, AC35-AC37, AC43/44: creating a case, the negotiation ladder, composition rules (D22/D23/D29), competing proposals."""
from __future__ import annotations

import uuid

from .conftest import (
    CORRETOR_A, CORRETOR_B, GILSON, JOSI, MARINA, ORG, amanha, composicao_a_vista, composicao_financiada, proposta,
)


def test_ac8_register_proposal_creates_case_and_corretor_is_participant(mundo):
    r = mundo.post("", proposta(), CORRETOR_A)
    assert r.status_code == 201, r.text
    d = r.json()["data"]
    pid = d["processo_id"]
    assert d["visao"] == "status" and "ficha" not in d            # the corretor gets his own narrow view
    p = mundo.servico.carregar(ORG, pid)
    assert p.estado == "recebida" and p.fase == "proposta" and p.eh_participante(CORRETOR_A)
    assert [e.tipo for e in p.eventos] == ["proposta_registrada", "acesso_concedido"]
    # Gilson was told (dry sender records it; the ledger has the row)
    assert any(e["chave"] == "proposta_registrada" and e["destinatario_user_id"] == GILSON for e in mundo.repo.envios)
    # the buyer's name is a mutable-table body, never in the event
    assert "Maria" not in str(p.eventos[0].data)
    # the sync projection already lists the case
    assert [x["processo_id"] for x in mundo.repo.listar_indice(ORG)] == [pid]


def test_ac26_command_returns_the_refreshed_view_of_the_caller(mundo):
    pid = mundo.registrar()
    d = mundo.ok(pid, "proposta_avaliacao_iniciada")
    assert d["visao"] == "ficha" and d["ficha"]["estado"] == "em_avaliacao" and d["versao"] == d["ficha"]["versao"]
    assert d["eventos"][0]["nome"] == "proposta_avaliacao_iniciada"
    assert d["ficha"]["comprador"]["nome"] == "Maria Compradora"


def test_ac9_stale_version_409_writes_nothing(mundo):
    pid = mundo.registrar()
    antes = mundo.servico.carregar(ORG, pid).versao
    r = mundo.comando(pid, "proposta_avaliacao_iniciada", versao=antes - 1)
    assert r.status_code == 409 and r.json()["code"] == "versao_desatualizada" and r.json()["versao_atual"] == antes
    assert mundo.servico.carregar(ORG, pid).versao == antes


def test_ac10_idempotency_replay_and_reuse(mundo):
    pid = mundo.registrar()
    v = mundo.servico.carregar(ORG, pid).versao
    chave = str(uuid.uuid4())
    corpo = {"expected_version": v}
    a = mundo.post(f"/{pid}/comandos/proposta_avaliacao_iniciada", corpo, chave=chave)
    b = mundo.post(f"/{pid}/comandos/proposta_avaliacao_iniciada", corpo, chave=chave)
    assert a.status_code == 200 and b.status_code == 200 and b.headers.get("Idempotent-Replayed") == "true"
    assert b.json() == a.json()
    assert mundo.servico.carregar(ORG, pid).versao == v + 1          # ONE event, not two
    c = mundo.post(f"/{pid}/comandos/proposta_avaliacao_iniciada", {"expected_version": v, "nota": "outra"}, chave=chave)
    assert c.status_code == 422 and c.json()["code"] == "idempotency_key_reuse"
    d = mundo.post(f"/{pid}/comandos/proposta_avaliacao_iniciada", corpo, chave=None)
    assert d.status_code == 422 and d.json()["code"] == "idempotency_key_obrigatoria"


def test_ac28_strict_bodies(mundo):
    pid = mundo.registrar()
    r = mundo.comando(pid, "proposta_avaliacao_iniciada", {"nota_errada": "x"})
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido" and r.json()["campos"] == [{"chave": "nota_errada", "mensagem": "Campo não reconhecido."}]
    r = mundo.post(f"/{pid}/comandos/proposta_avaliacao_iniciada", {})
    assert r.status_code == 422 and r.json()["code"] == "expected_version_obrigatorio"
    r = mundo.post("", proposta(extra="x"), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido" and r.json()["campos"][0]["chave"] == "extra"


def test_ac29_unknown_event_404_and_wrong_state_409(mundo):
    pid = mundo.registrar()
    r = mundo.comando(pid, "evento_que_nao_existe")
    assert r.status_code == 404 and r.json()["code"] == "comando_desconhecido"
    r = mundo.comando(pid, "proposta_avaliada")                       # recebida -> avaliada is not an edge
    assert r.status_code == 409 and r.json()["code"] == "transicao_invalida"
    r = mundo.comando(pid, "registro_concluido")                      # no tracks yet
    assert r.status_code == 422 or r.status_code == 409


def test_ac11_accept_opens_parallel_tracks_and_corretor_cannot_accept(mundo):
    pid = mundo.registrar()
    mundo.ok(pid, "proposta_avaliacao_iniciada")
    mundo.ok(pid, "proposta_avaliada")
    r = mundo.comando(pid, "proposta_aceita", {"modalidade": "financiado", "composicao": composicao_financiada()}, CORRETOR_A)
    assert r.status_code == 403
    d = mundo.ok(pid, "proposta_aceita", {"modalidade": "financiado", "composicao": composicao_financiada()})
    assert d["ficha"]["fase"] == "em_andamento"
    assert set(d["ficha"]["trilhas"]) == {"sinal", "documentos", "contrato", "financiamento", "registro", "encerramento"}
    d2 = mundo.processo_em_andamento("a_vista", imovel_codigo="AP002", forma="a_vista", composicao=composicao_a_vista())
    f = mundo.servico.ficha(mundo.servico and __import__("app.modules.processos.domain", fromlist=["Caller"]).Caller(GILSON, ORG, "dono"), mundo.servico.carregar(ORG, d2))
    assert "escritura" in f["trilhas"] and "financiamento" not in f["trilhas"]


def test_ac31_admin_registers_on_behalf_and_corretor_cannot(mundo):
    r = mundo.post("", proposta(corretor_user_id=CORRETOR_B), JOSI)
    assert r.status_code == 201
    pid = r.json()["data"]["processo_id"]
    assert mundo.servico.carregar(ORG, pid).eh_participante(CORRETOR_B)
    assert mundo.get(f"/{pid}/status", CORRETOR_B).status_code == 200
    r = mundo.post("", proposta(corretor_user_id=CORRETOR_B), CORRETOR_A)
    assert r.status_code == 403
    r = mundo.post("", proposta(corretor_user_id=MARINA), JOSI)            # not a corretor-role user
    assert r.status_code == 422 and r.json()["code"] == "participante_invalido"


# ---- D23 / D29: composition

def test_ac36_d23_sum_check_422(mundo):
    comp = composicao_financiada(fgts_centavos=4_000_000)               # 1.000.000 short of the proposed value
    r = mundo.post("", proposta(composicao=comp), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "composicao_nao_confere"
    assert r.json()["esperado"] == 100_000_000 and r.json()["soma"] == 99_000_000 and r.json()["diferenca_centavos"] == 1_000_000
    pos = mundo.post("", proposta(composicao=composicao_financiada(fgts_centavos=6_000_000)), CORRETOR_A)
    assert pos.json()["code"] == "composicao_nao_confere" and pos.json()["diferenca_centavos"] == -1_000_000


def test_ac36_financed_needs_bank_and_origin_and_cash_forbids_them(mundo):
    sem_banco = composicao_financiada()
    del sem_banco["banco"]
    r = mundo.post("", proposta(composicao=sem_banco), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido" and r.json()["chave"] == "banco"
    r = mundo.post("", proposta(forma="a_vista", composicao=composicao_a_vista(banco="caixa")), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido"
    assert mundo.post("", proposta(forma="a_vista", composicao=composicao_a_vista()), CORRETOR_A).status_code == 201
    r = mundo.post("", proposta(composicao=composicao_financiada(banco="outro")), CORRETOR_A)     # `outro` needs banco_texto
    assert r.status_code == 422
    assert mundo.post("", proposta(composicao=composicao_financiada(banco="c6")), CORRETOR_A).status_code == 201   # D29: c6 in the enum


def test_ac38_money_must_be_integer_cents_and_formats_validated(mundo):
    r = mundo.post("", proposta(composicao=composicao_financiada(valor_proposto_centavos=1000000.5)), CORRETOR_A)
    assert r.status_code == 422
    r = mundo.post("", proposta(composicao=composicao_financiada(fgts_centavos="5000000")), CORRETOR_A)
    assert r.status_code == 422
    assert mundo.post("", proposta(comprador_telefone="11999998888"), CORRETOR_A).json()["code"] == "telefone_invalido"
    assert mundo.post("", proposta(comprador_documento="11111111111"), CORRETOR_A).json()["code"] == "documento_invalido"
    ok = mundo.post("", proposta(comprador_telefone="+5511999998888", comprador_documento="529.982.247-25"), CORRETOR_A)
    assert ok.status_code == 201
    pid = ok.json()["data"]["processo_id"]
    # PII never in an event payload
    for e in mundo.servico.carregar(ORG, pid).eventos:
        assert "52998224725" not in str(e.data) and "5511999998888" not in str(e.data)
    r = mundo.post("", proposta(validade="2020-01-01"), CORRETOR_A)
    assert r.status_code == 422


def test_ac44_d29_entrada_apos_financiamento_422(mundo):
    comp = composicao_financiada(entradas=[{"valor_centavos": 15_000_000, "marco": "data", "data": amanha(60)}],
                                 assinatura_financiamento_data=amanha(30))
    r = mundo.post("", proposta(composicao=comp), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "entrada_apos_financiamento" and r.json()["entrada_indice"] == 0
    antes = composicao_financiada(entradas=[{"valor_centavos": 15_000_000, "marco": "data", "data": amanha(20)}], assinatura_financiamento_data=amanha(30))
    assert mundo.post("", proposta(composicao=antes), CORRETOR_A).status_code == 201
    # milestone entradas are by definition at or before the financing signing
    marcos = composicao_financiada(entradas=[
        {"valor_centavos": 5_000_000, "marco": "na_assinatura"}, {"valor_centavos": 5_000_000, "marco": "na_entrega_das_certidoes_dos_vendedores"},
        {"valor_centavos": 5_000_000, "marco": "na_assinatura_do_contrato_de_financiamento"}])
    assert mundo.post("", proposta(composicao=marcos), CORRETOR_A).status_code == 201


def test_ac44_data_is_required_exactly_when_the_marco_or_vencimento_is_data(mundo):
    c1 = composicao_financiada(entradas=[{"valor_centavos": 15_000_000, "marco": "data"}])
    assert mundo.post("", proposta(composicao=c1), CORRETOR_A).json()["code"] == "campo_invalido"
    c2 = composicao_financiada(entradas=[{"valor_centavos": 15_000_000, "marco": "na_assinatura", "data": amanha(5)}])
    assert mundo.post("", proposta(composicao=c2), CORRETOR_A).json()["code"] == "campo_invalido"
    c3 = composicao_financiada(sinal={"valor_centavos": 5_000_000, "vencimento": "data"})
    assert mundo.post("", proposta(composicao=c3), CORRETOR_A).json()["code"] == "campo_invalido"
    c4 = composicao_financiada(sinal={"valor_centavos": 5_000_000, "vencimento": "data", "data": amanha(3)})
    assert mundo.post("", proposta(composicao=c4), CORRETOR_A).status_code == 201


# ---- D22: the ladder

def test_ac35_ac43_proposal_versions_unbounded_and_values_hidden_to_status_only_for_others(mundo):
    pid = mundo.registrar()
    mundo.ok(pid, "proposta_avaliacao_iniciada")
    mundo.ok(pid, "proposta_avaliada")
    for i in range(7):                                                  # 6+ back-and-forths happen: no maximum
        ev = "contraproposta_do_vendedor_registrada" if i % 2 == 0 else "contraproposta_do_comprador_registrada"
        valor = 100_000_000 - (i + 1) * 500_000
        comp = composicao_financiada(valor_proposto_centavos=valor, fgts_centavos=5_000_000 - (i + 1) * 500_000)
        d = mundo.ok(pid, ev, {"composicao": comp})
    rodadas = d["ficha"]["proposta"]["rodadas"]
    assert [r["rodada_n"] for r in rodadas] == [1, 2, 3, 4, 5, 6, 7, 8]        # ASCENDING (rev6 § 1.9), nothing deleted
    assert rodadas[0]["resposta"] == "contraproposta" and rodadas[-1]["resposta"] is None
    assert rodadas[-1]["lado"] == "vendedor" and rodadas[-2]["lado"] == "comprador"
    assert d["ficha"]["proposta"]["ultima"]["rodada_n"] == 8
    r = mundo.get(f"/{pid}/propostas")
    assert r.json()["total"] == 8
    # D35: the corretor of THIS process sees the versions with their values on his Status
    st = mundo.get(f"/{pid}/status", CORRETOR_A).json()["data"]
    assert [p["rodada_n"] for p in st["propostas"]][-1] == 8 and st["propostas"][-1]["valor_proposto_centavos"] == 96_500_000



def test_ac35_expirada_and_renovada_append_a_new_round(mundo):
    pid = mundo.registrar()
    d = mundo.ok(pid, "proposta_expirada")
    assert d["ficha"]["estado"] == "expirada" and d["ficha"]["proposta"]["rodadas"][0]["resposta"] == "expirada"
    d = mundo.ok(pid, "proposta_renovada", {"nova_validade": amanha(15)})
    assert d["ficha"]["estado"] == "recebida" and len(d["ficha"]["proposta"]["rodadas"]) == 2
    assert mundo.comando(pid, "proposta_renovada", {"nova_validade": "2020-01-01"}).status_code in (409, 422)


def test_proposta_devolvida_e_reenviada_pelo_corretor(mundo):
    pid = mundo.registrar()
    mundo.ok(pid, "proposta_avaliacao_iniciada")
    d = mundo.ok(pid, "proposta_devolvida_ao_corretor", {"motivo": "Faltou a entrada"})
    assert d["ficha"]["estado"] == "devolvida_ao_corretor"
    assert mundo.servico.repo.ler_textos(ORG, [mundo.servico.carregar(ORG, pid).eventos[-1].data["motivo_texto_id"]])
    r = mundo.comando(pid, "proposta_reenviada", {}, CORRETOR_A)
    assert r.status_code == 200 and r.json()["data"]["status"]["etapa_didatica"]["rotulo"] == "Proposta"
    assert mundo.comando(pid, "proposta_reenviada", {}, CORRETOR_B).status_code == 403


# ---- D22: competing proposals

def test_ac37_d22_accepting_one_recuses_the_competitors_and_double_accept_is_409(mundo):
    a = mundo.registrar(CORRETOR_A)
    b = mundo.registrar(CORRETOR_B)
    c = mundo.registrar(CORRETOR_A, imovel_codigo="AP002")              # another imovel: untouched
    fa = mundo.get(f"/{a}").json()["data"]
    assert [x["processo_id"] for x in fa["concorrentes"]] == [b]
    d = mundo.aceitar(a)
    assert d["recusadas_automaticamente"] == [b]
    pb = mundo.servico.carregar(ORG, b)
    assert pb.estado == "preterida" and pb.fase == "cancelado" and pb.cancelamento["motivo_codigo"] == "outra_proposta_aceita"
    assert mundo.servico.carregar(ORG, c).estado == "recebida"
    # B's corretor is told (the sender is a fake: ledger row, no WhatsApp)
    assert any(e["chave"] == "etapa_mudou" and e["destinatario_user_id"] == CORRETOR_B for e in mundo.repo.envios)
    # a second accept on the same imovel
    d3 = mundo.registrar(CORRETOR_B)
    mundo.ok(d3, "proposta_avaliacao_iniciada")
    mundo.ok(d3, "proposta_avaliada")
    r = mundo.comando(d3, "proposta_aceita", {"modalidade": "financiado", "composicao": composicao_financiada()})
    assert r.status_code == 409 and r.json()["code"] == "imovel_ja_com_proposta_aceita"
    # replaying the accept does not recuse twice
    ev_antes = len(mundo.servico.carregar(ORG, b).eventos)
    mundo.servico._preterir(__import__("app.modules.processos.domain", fromlist=["Caller"]).Caller(GILSON, ORG, "dono"), a,
                            mundo.servico.carregar(ORG, a).eventos[-1].seq and str(uuid.uuid5(uuid.UUID("00000000-0000-4000-8000-000000000000"), "x")))
    assert len(mundo.servico.carregar(ORG, b).eventos) == ev_antes


def test_the_closed_proposal_refuses_commands(mundo):
    pid = mundo.registrar()
    mundo.ok(pid, "proposta_avaliacao_iniciada")
    d = mundo.ok(pid, "proposta_recusada", {"motivo": "Valor baixo"})
    assert d["ficha"]["fase"] == "cancelado"
    r = mundo.comando(pid, "proposta_avaliada")
    assert r.status_code == 409 and r.json()["code"] == "processo_cancelado"
    assert mundo.comando(pid, "comentario_adicionado", {"texto": "ok", "visibilidade": "equipe"}).status_code == 200
