"""The owner's live scenarios (sections A-E, `cenarios-live.md`): whole sales, hard and long negotiations, competition and endings, limits and
mistakes, concurrency and daily use -- each through the REAL HTTP app, driven the way the screens drive it (`passos_possiveis` -> the item's
`pede` -> the body). What needs a browser (double click, two tabs) is covered as the same Idempotency-Key replay and a stale expected_version.
Every case ends in an ASSERTED state: stage, value, number of versions, history length, who it is with."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

import pytest

from .conftest import (
    CORRETOR_A, CORRETOR_B, GILSON, JOSI, MARINA, ORG, Mundo, amanha, composicao_a_vista, composicao_financiada, proposta,
)
from .jornada import Jornada


def comp(valor: int = 100_000_000, forma: str = "financiado", **over: Any) -> dict[str, Any]:
    if forma in ("financiado", "fgts"):
        return composicao_financiada(valor_proposto_centavos=valor, saldo={"valor_centavos": valor - 25_000_000, "via": "financiamento_bancario"}, **over)
    return composicao_a_vista(valor_proposto_centavos=valor, saldo={"valor_centavos": valor - 10_000_000, "via": "escritura"}, **over)


def novo(m: Mundo, nome: str, forma: str = "financiado", imovel: str = "AP001", user: str = CORRETOR_A, valor: int = 100_000_000, **over: Any) -> Jornada:
    corpo = proposta(imovel_codigo=imovel, forma=forma, comprador_nome=nome, composicao=over.pop("composicao", comp(valor, forma)), **over)
    r = m.post("", corpo, user)
    assert r.status_code == 201, r.text
    return Jornada(m, r.json()["data"]["processo_id"], forma)


def ate(j: Jornada, trilha: str, sub: str, limite: int = 120) -> None:
    for _ in range(limite):
        if j.ficha()["trilhas"][trilha]["subetapa"]["codigo"] == sub:
            return
        assert j.um_passo_feliz() is not None, f"parou antes de {trilha}/{sub}"
    raise AssertionError(f"{trilha}/{sub} nao alcancado")


def fim(j: Jornada, *, versoes: Optional[int] = None, valor: Optional[int] = None, historico_min: int = 10) -> dict[str, Any]:
    """Every step to closed, then the asserted end state."""
    j.ate_encerrar()
    f = j.ficha()
    # only "reabrir" (dono) -- plus the property's ad "Feito", still owed: nobody marked the property off the ads in this walk (2026-12-12)
    assert f["estado"] == "encerrado" and f["fase"] == "encerrado"
    assert [i["comando"] for i in f["passos_possiveis"]] == ["processo_reaberto", "anuncio_retirado"] and f["anuncio"]["acao"] == "retirar"
    assert f["agora"]["frase"] == "Venda concluída."
    assert j.m.get(f"/{j.pid}/historico").json()["total"] >= historico_min
    if versoes is not None:
        assert len(j.m.get(f"/{j.pid}/minuta").json()["data"]["versoes"]) == versoes
    if valor is not None:
        assert f["valor_proposto_centavos"] == valor
    return f


# =========================================================================== A. whole sales

def test_01_financiada_simples_aceita_na_primeira(mundo):
    j = novo(mundo, "TESTE 01 financiada simples")
    assert mundo.ok(j.pid, "proposta_aceita", {})["ficha"]["estado"] == "em_andamento"
    f = fim(j, valor=100_000_000)
    assert {"financiamento", "registro", "sinal"} <= set(f["trilhas"]) and "escritura" not in f["trilhas"]


def test_02_a_vista_ate_encerrar(mundo):
    j = novo(mundo, "TESTE 02 a vista", "a_vista", "AP002")
    mundo.ok(j.pid, "proposta_aceita", {})
    f = fim(j, valor=100_000_000)
    assert "escritura" in f["trilhas"] and "financiamento" not in f["trilhas"]


def test_03_fgts_com_financiamento(mundo):
    j = novo(mundo, "TESTE 03 fgts", "fgts")
    mundo.ok(j.pid, "proposta_aceita", {})
    f = j.ficha()
    assert f["modalidade"] == "fgts" and "financiamento" in f["trilhas"]
    fim(j)


def test_04_banco_fora_da_lista_e_credito_aprovado_fora(mundo):
    j = novo(mundo, "TESTE 04 banco outro", composicao=comp(banco="outro", banco_texto="Banco Regional Teste", origem_financiamento="ja_aprovado_fora"))
    mundo.ok(j.pid, "proposta_aceita", {})
    assert j.ficha()["proposta"]["ultima"]["composicao"]["banco"] == "outro"
    fim(j)


def test_05_sinal_e_tres_entradas_em_marcos_diferentes(mundo):
    entradas = [{"valor_centavos": 5_000_000, "marco": "na_assinatura"}, {"valor_centavos": 5_000_000, "marco": "na_entrega_das_certidoes_dos_vendedores"},
                {"valor_centavos": 5_000_000, "marco": "data", "data": amanha(20)}]
    c = composicao_financiada(entradas=entradas, fgts_centavos=0, saldo={"valor_centavos": 80_000_000, "via": "financiamento_bancario"},
                              assinatura_financiamento_data=amanha(60), banco="itau")
    j = novo(mundo, "TESTE 05 tres entradas", composicao=c)
    f = j.ficha()
    assert [e["marco"] for e in f["proposta"]["ultima"]["composicao"]["entradas"]] == ["na_assinatura", "na_entrega_das_certidoes_dos_vendedores", "data"]
    mundo.ok(j.pid, "proposta_aceita", {})
    fim(j, valor=100_000_000)


def test_06_credito_recusado_nova_simulacao_aprovado(mundo):
    j = novo(mundo, "TESTE 06 credito recusado")
    mundo.ok(j.pid, "proposta_aceita", {})
    ate(j, "financiamento", "credito_aprovado")      # rev10: the financing opens with the credit already approved
    j.ok("credito_reprovado", trilha="financiamento")      # ... and a refusal stays possible, as a correction
    assert j.ficha()["trilhas"]["financiamento"]["subetapa"]["codigo"] == "credito_reprovado"
    j.ok("simulacao_realizada", trilha="financiamento")
    j.ok("analise_de_credito_iniciada", trilha="financiamento")
    j.ok("credito_aprovado", trilha="financiamento")
    f = fim(j)
    assert "credito_reprovado" in [e["evento"] for e in mundo.get(f"/{j.pid}/historico").json()["data"]]


def test_07_certidao_com_problema_e_exigencia_do_cartorio(mundo):
    j = novo(mundo, "TESTE 07 certidao e exigencia")
    mundo.ok(j.pid, "proposta_aceita", {})
    ate(j, "contrato", "certidoes_a_emitir")       # rev10: the certidoes belong to the contract
    j.ok("certidoes_do_contrato_emitidas", trilha="contrato")
    j.ok("certidao_positiva_do_contrato_encontrada", trilha="contrato")
    assert j.ficha()["trilhas"]["contrato"]["subetapa"]["codigo"] == "certidao_positiva_do_contrato_em_analise"
    j.ok("certidao_positiva_do_contrato_analisada", trilha="contrato")
    ate(j, "registro", "registro_protocolado")
    j.ok("registro_exigencia_registrada", trilha="registro")
    j.ok("registro_exigencia_cumprida", trilha="registro")
    fim(j)


def test_08_contrato_devolvido_tres_vezes_quatro_versoes_aprovacao_com_codigo_do_celular(mundo):
    j = novo(mundo, "TESTE 08 contrato devolvido")
    mundo.ok(j.pid, "proposta_aceita", {})
    ate(j, "contrato", "em_redacao")
    for n in range(3):
        j.enviar_arquivo_do_contrato(nome=f"contrato-v{n + 1}.pdf")
        j.ok("minuta_enviada_para_aprovacao", trilha="contrato")
        j.ok("minuta_devolvida", trilha="contrato")
        assert j.ficha()["trilhas"]["contrato"]["subetapa"]["codigo"] == "devolvido_para_ajuste"
    j.enviar_arquivo_do_contrato(nome="contrato-v4.pdf")
    j.ok("minuta_enviada_para_aprovacao", trilha="contrato")
    item = j.item("minuta_aprovada", trilha="contrato")
    assert "aal2" not in item and item["bloqueado"] is None and item["pede"][0]["padrao"] == 4         # no second-factor flag any more
    j.ok("minuta_aprovada", trilha="contrato")
    m = mundo.get(f"/{j.pid}/minuta").json()["data"]
    assert m["vigente"]["versao_n"] == 4 and [v["versao_n"] for v in m["versoes"]] == [4, 3, 2, 1]
    fim(j, versoes=4)


# =========================================================================== B. hard, long negotiations

def rodadas(m: Mundo, j: Jornada, valores: list[int], *, lados: Optional[str] = None, formas: Optional[list[str]] = None) -> None:
    """One counter per value; the sides alternate seller/buyer unless `lados` says otherwise (`v` seller, `c` buyer)."""
    for i, v in enumerate(valores):
        lado = (lados[i] if lados else "vc"[i % 2])
        forma = (formas[i] if formas else j.forma)
        evento, user = (("contraproposta_do_vendedor_registrada", GILSON) if lado == "v" else ("contraproposta_do_comprador_registrada", CORRETOR_A))
        corpo = {"composicao": comp(v, forma)}
        if formas:
            corpo["forma"] = forma
        r = m.comando(j.pid, evento, corpo, user)
        assert r.status_code == 200, f"rodada {i + 1}: {r.status_code} {r.text}"


@pytest.mark.parametrize("n,valores,lados", [
    ("09", [99_000_000, 98_500_000], None),
    ("10", [105_000_000, 96_000_000, 103_000_000, 98_000_000, 101_000_000, 99_500_000], None),
    ("11", [100_000_000 - 100_000 * i for i in range(1, 15)], None),
    ("14", [104_000_000, 103_000_000, 99_000_000], "vvc"),
], ids=["09_2_rodadas", "10_6_alternadas", "11_14_passos_pequenos", "14_mesmo_lado_duas_vezes"])
def test_negociacao_e_aceite_no_ultimo_preco(mundo, n, valores, lados):
    j = novo(mundo, f"TESTE {n} negociacao")
    rodadas(mundo, j, valores, lados=lados)
    f = j.ficha()
    assert f["proposta"]["rodada_atual"] == len(valores) + 1 and [r["rodada_n"] for r in f["proposta"]["rodadas"]] == list(range(1, len(valores) + 2))
    assert f["proposta"]["ultima"]["composicao"]["valor_proposto_centavos"] == valores[-1]
    aceita = j.ok("proposta_aceita")
    assert aceita["ficha"]["estado"] == "em_andamento" and aceita["ficha"]["valor_proposto_centavos"] == valores[-1]
    assert mundo.get(f"/{j.pid}/historico").json()["total"] >= len(valores) + 3


def test_12_vinte_rodadas_trocando_a_forma_de_pagamento(mundo):
    j = novo(mundo, "TESTE 12 muda a forma")
    valores = [100_000_000 - 50_000 * i for i in range(1, 21)]
    formas = [("financiado", "a_vista", "financiado", "a_vista")[(i // 5) % 4] for i in range(20)]
    rodadas(mundo, j, valores, formas=formas)
    f = j.ficha()
    assert f["proposta"]["rodada_atual"] == 21 and f["proposta"]["forma"] == "a_vista"
    aceita = j.ok("proposta_aceita")                                  # one button: the LAST round's terms and form
    assert aceita["ficha"]["modalidade"] == "a_vista" and "escritura" in aceita["ficha"]["trilhas"] and "financiamento" not in aceita["ficha"]["trilhas"]
    assert aceita["ficha"]["valor_proposto_centavos"] == valores[-1]


def test_13_vendedor_sobe_o_preco_comprador_volta_e_se_encontram(mundo):
    j = novo(mundo, "TESTE 13 vendedor sobe")
    rodadas(mundo, j, [108_000_000, 96_000_000, 103_000_000, 101_000_000])
    f = j.ficha()
    assert [r["composicao"]["valor_proposto_centavos"] for r in f["proposta"]["rodadas"]] == [100_000_000, 108_000_000, 96_000_000, 103_000_000, 101_000_000]
    assert [r["lado"] for r in f["proposta"]["rodadas"]] == ["comprador", "vendedor", "comprador", "vendedor", "comprador"]
    assert j.ok("proposta_aceita")["ficha"]["valor_proposto_centavos"] == 101_000_000


def test_15_doze_rodadas_e_o_comprador_desiste(mundo):
    j = novo(mundo, "TESTE 15 desiste")
    rodadas(mundo, j, [100_000_000 - 100_000 * i for i in range(1, 13)])
    d = j.ok("proposta_desistida")
    assert d["ficha"]["estado"] == "desistida" and d["ficha"]["proposta"]["rodada_atual"] == 13 and d["ficha"]["passos_possiveis"] == []
    assert mundo.comando(j.pid, "proposta_aceita", {}).status_code == 409


def test_16_dez_rodadas_e_o_vendedor_recusa(mundo):
    j = novo(mundo, "TESTE 16 recusa")
    rodadas(mundo, j, [99_000_000 - 10_000 * i for i in range(10)])
    d = j.ok("proposta_recusada")
    assert d["ficha"]["estado"] == "recusada" and d["ficha"]["cancelamento"]["motivo"]
    assert mundo.get("").json()["total"] == 0 and mundo.get("?etapa=encerrado").json()["total"] == 1


# =========================================================================== C. competition and endings

def test_17_18_19_tres_propostas_no_mesmo_imovel_a_aceita_tira_as_outras(mundo):
    a, b, c = (novo(mundo, f"TESTE {n} concorrente", user=u) for n, u in (("17", CORRETOR_A), ("18", CORRETOR_B), ("19", CORRETOR_A)))
    assert len(mundo.get(f"/{b.pid}").json()["data"]["concorrentes"]) == 2
    d = b.ok("proposta_aceita")
    assert sorted(d["recusadas_automaticamente"]) == sorted([a.pid, c.pid])
    assert [mundo.servico.carregar(ORG, x.pid).estado for x in (a, b, c)] == ["preterida", "em_andamento", "preterida"]
    assert {i["processo_id"] for i in mundo.get("").json()["data"]} == {b.pid}                    # 17 and 19 left the list by themselves
    assert mundo.get(f"/{a.pid}/status", CORRETOR_A).json()["data"]["agora"]["frase"] == "Outra proposta foi aceita para este imóvel."
    assert mundo.get(f"/{a.pid}").json()["data"]["passos_possiveis"] == []


def test_20_recusada_de_cara(mundo):
    j = novo(mundo, "TESTE 20 recusada")
    assert mundo.comando(j.pid, "proposta_recusada", {}).json()["code"] == "campo_invalido"           # the reason is asked, by name
    d = j.ok("proposta_recusada")
    assert d["ficha"]["estado"] == "recusada" and d["ficha"]["agora"]["frase"] == "Proposta recusada."


def test_21_aceita_e_cancelada_na_fase_do_contrato_com_motivo(mundo):
    j = novo(mundo, "TESTE 21 cancelada no contrato")
    mundo.ok(j.pid, "proposta_aceita", {})
    ate(j, "contrato", "em_redacao")
    assert mundo.comando(j.pid, "processo_cancelado", {"motivo": "  "}).json()["code"] == "motivo_obrigatorio"
    d = j.ok("processo_cancelado")
    assert d["ficha"]["estado"] == "cancelado" and d["ficha"]["cancelamento"]["motivo"] == "Texto de motivo"
    assert mundo.get("").json()["total"] == 0


def test_22_cancelada_tarde_no_registro_e_reaberta_pelo_dono(mundo):
    j = novo(mundo, "TESTE 22 cancelada tarde")
    mundo.ok(j.pid, "proposta_aceita", {})
    ate(j, "registro", "registro_protocolado")
    j.ok("processo_cancelado")
    assert [i["comando"] for i in j.passos(JOSI)] == []                                            # an admin cannot reopen
    assert mundo.comando(j.pid, "processo_reaberto", {"motivo": "Voltou"}, JOSI).json()["code"] == "papel_insuficiente"
    d = j.ok("processo_reaberto")
    assert d["ficha"]["estado"] == "em_andamento" and d["ficha"]["trilhas"]["registro"]["subetapa"]["codigo"] == "registro_protocolado"
    fim(j)


# =========================================================================== D. limits and mistakes

def test_23_oferta_muito_acima_da_tabela(mundo):
    j = novo(mundo, "TESTE 23 acima da tabela", valor=1_000_000_000)                               # 10x the listed price
    assert j.ficha()["valor_proposto_centavos"] == 1_000_000_000 and j.ficha()["imovel"]["valor_tabela_centavos"] == 100_000_000


def test_24_sinal_zero(mundo):
    c = composicao_financiada(sinal={"valor_centavos": 0, "vencimento": "na_assinatura"}, entradas=[], fgts_centavos=0,
                              saldo={"valor_centavos": 100_000_000, "via": "financiamento_bancario"})
    j = novo(mundo, "TESTE 24 sem sinal", composicao=c)
    assert j.ficha()["proposta"]["ultima"]["composicao"]["sinal"]["valor_centavos"] == 0
    mundo.ok(j.pid, "proposta_aceita", {})


@pytest.mark.parametrize("valor", [100, 9_999_999_999], ids=["R$1,00", "R$99.999.999,99"])
def test_25_valores_nos_extremos(mundo, valor):
    c = composicao_a_vista(valor_proposto_centavos=valor, sinal={"valor_centavos": 0, "vencimento": "na_assinatura"}, saldo={"valor_centavos": valor, "via": "escritura"})
    j = novo(mundo, "TESTE 25 extremo", "a_vista", composicao=c)
    assert j.ok("proposta_aceita")["ficha"]["valor_proposto_centavos"] == valor
    assert mundo.get("").json()["data"][0]["processo_id"] == j.pid


def test_26_nome_com_acento_apostrofe_e_observacoes_longas(mundo):
    nome = "Zélia D'Ávila Çaña-Müller " + "x" * 94                                              # exactly 120
    assert len(nome) == 120
    j = novo(mundo, nome, condicoes="Aceita a mobília. " * 100)
    f = j.ficha()
    assert f["comprador"]["nome"] == nome
    from urllib.parse import quote

    assert mundo.get(f"?q={quote(chr(68) + chr(39) + 'Ávila', safe='')}").json()["total"] == 1
    r = mundo.post("", proposta(comprador_nome=nome + "y"), CORRETOR_A)
    assert r.status_code == 422 and r.json()["campos"][0]["chave"] == "comprador_nome"
    assert mundo.post("", proposta(condicoes="y" * 2001), CORRETOR_A).status_code == 422


def test_27_validade_no_passado_e_recusada_com_mensagem_depois_corrigida(mundo):
    ontem = amanha(-1)
    r = mundo.post("", proposta(validade=ontem), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido" and r.json()["detail"] == "A validade não pode ficar no passado."
    assert mundo.get("").json()["total"] == 0
    assert mundo.post("", proposta(validade=amanha(3)), CORRETOR_A).status_code == 201


def test_28_soma_que_nao_fecha_nao_grava(mundo):
    r = mundo.post("", proposta(composicao=composicao_financiada(fgts_centavos=4_999_999)), CORRETOR_A)
    assert r.status_code == 422 and r.json()["code"] == "composicao_nao_confere" and r.json()["diferenca_centavos"] == 1
    assert mundo.get("").json()["total"] == 0 and mundo.servico.repo.listar_indice(ORG) == []


# =========================================================================== E. concurrency and daily use

def test_29_duplo_clique_em_registrar_cria_um_so_caso(mundo):
    chave = str(uuid.uuid4())
    a = mundo.post("", proposta(), CORRETOR_A, chave=chave)
    b = mundo.post("", proposta(), CORRETOR_A, chave=chave)
    assert a.status_code == 201 and b.status_code == 201 and b.headers.get("Idempotent-Replayed") == "true" and a.json() == b.json()
    assert mundo.get("").json()["total"] == 1
    assert mundo.post("", proposta(comprador_nome="Outra Pessoa"), CORRETOR_A, chave=chave).json()["code"] == "idempotency_key_reuse"


def test_30_mesma_ficha_em_duas_abas_a_velha_e_avisada_e_nada_se_perde(mundo):
    j = novo(mundo, "TESTE 30 duas abas")
    aba_velha = mundo.servico.carregar(ORG, j.pid).versao
    j.ok("proposta_avaliacao_iniciada")                                                            # tab 1 moves the case
    antes = mundo.servico.carregar(ORG, j.pid)
    r = mundo.post(f"/{j.pid}/comandos/proposta_aceita", {"expected_version": aba_velha}, GILSON)  # tab 2 still holds the old version
    assert r.status_code == 409 and r.json()["code"] == "versao_desatualizada" and r.json()["versao_atual"] == antes.versao
    assert mundo.servico.carregar(ORG, j.pid).versao == antes.versao and antes.estado == "em_avaliacao"
    assert j.ok("proposta_aceita")["ficha"]["estado"] == "em_andamento"                           # after the refresh it goes through


@pytest.mark.parametrize("mime,ok", [("application/pdf", True), ("image/jpeg", True), ("application/x-msdownload", False), ("text/html", False)])
def test_31_arquivos_pdf_e_jpg_em_tres_etapas_reabertos_e_tipo_errado_ou_grande_recusado(mundo, mime, ok):
    j = novo(mundo, "TESTE 31 arquivos")
    mundo.ok(j.pid, "proposta_aceita", {})
    meta = {"parte": "comprador", "tipo": "pessoal", "nome": "arquivo", "mime": mime, "tamanho_bytes": 20}
    if not ok:
        r = mundo.post(f"/{j.pid}/documentos/uploads", meta)
        assert r.status_code == 422 and r.json()["code"] == "tipo_arquivo_nao_aceito"
        return
    for trilha, ev in (("sinal", "sinal_comprovante"), ("documentos", "matricula"), ("financiamento", "contrato_banco")):
        dados = b"x" * 20
        r = mundo.post(f"/{j.pid}/documentos/uploads", {**meta, "trilha": trilha, "evidencia": ev})
        doc = r.json()["data"]["documento_id"]
        assert mundo.chamar("PUT", f"/{j.pid}/documentos/{doc}/conteudo", GILSON, raw=dados, headers={"Content-Type": mime}).status_code == 200
        assert mundo.post(f"/{j.pid}/documentos/{doc}/confirmar", {}).status_code == 200
        assert mundo.post(f"/{j.pid}/documentos/{doc}/acesso", {}).json()["data"]["url"]            # opened again
    assert mundo.get(f"/{j.pid}/documentos").json()["total"] == 3
    assert mundo.post(f"/{j.pid}/documentos/uploads", {**meta, "tamanho_bytes": 51 * 1024 * 1024}).status_code == 413


def test_32_dez_recados_prazo_vencido_prazo_de_hoje_e_troca_de_responsavel():
    relogio = {"agora": datetime(2026, 12, 7, 15, 0, tzinfo=timezone.utc)}
    m = Mundo(clock=lambda: relogio["agora"])
    m.repo.permissoes[(ORG, MARINA)] = {"minuta.aprovar", "processos.responsavel"}           # rev8: the org's default responsible
    j = novo(m, "TESTE 32 recados e prazos", validade=(date(2026, 12, 7) + timedelta(days=10)).isoformat())
    m.ok(j.pid, "proposta_aceita", {})
    for i in range(10):
        assert m.post(f"/{j.pid}/comandos/comentario_adicionado", {"texto": f"Recado {i + 1}", "visibilidade": "equipe"}, JOSI).status_code == 200
    assert m.get(f"/{j.pid}/comentarios").json()["total"] == 10
    corpo = lambda prazo: {"trilha": "contrato", "prazo": prazo, "texto": "Revisar o contrato"}           # rev8: only the deadline after the acceptance
    passado = m.comando(j.pid, "proxima_acao_definida", corpo("2026-12-06"))
    assert passado.status_code == 422 and passado.json()["code"] == "prazo_no_passado"             # a deadline in the past is refused
    m.ok(j.pid, "proxima_acao_definida", corpo("2026-12-07"))                                       # today
    item = [i for i in m.get("").json()["data"] if i["processo_id"] == j.pid][0]
    assert item["proxima_acao"]["prazo_situacao"] == "vence_hoje" and item["agora"]["com_quem"]["user_id"] == MARINA      # the org's responsible
    m.ok(j.pid, "proxima_acao_definida", corpo("2026-12-08"))                                       # the deadline moved
    assert m.get(f"/{j.pid}").json()["data"]["agora"]["com_quem"] == {"user_id": MARINA, "nome": "Marina"}
    relogio["agora"] += timedelta(days=3)                                                            # three days later it is LATE
    item = [i for i in m.get("").json()["data"] if i["processo_id"] == j.pid][0]
    assert item["prazo_situacao"] == "atrasado" and m.get("?filtro=atrasados").json()["total"] == 1
