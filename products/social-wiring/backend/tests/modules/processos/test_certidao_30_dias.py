"""A certidão counts for 30 days from its issue (owner rule 2026-12-16): from day 31 on (the issue day is day 1) it is redone, in a new deal or
the SAME deal dragging on. ONE rule (`documentos_etapas.vencimento_certidao`) for every place a file comes from: the sale's own upload, the linked
card, the parties' SW leads. Expired = a warning with its dates, never a stop. Identity documents never expire. All data is synthetic."""
from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, time, timedelta, timezone

from app.modules.card_hub.contrato_gerador.dados import Certidao
from app.modules.processos.documentos_etapas import VALIDADE_CERTIDAO_DIAS, checklist, vencimento_certidao
from app.modules.processos.leads_das_partes import DocumentoSW
from tests.modules.card_hub import contrato_gerador_fixtures as fx

from .conftest import ORG, Mundo
from .test_documentos_do_card import VENDEDOR, card_com_certidoes, faltam, no_card, sem
from .test_minuta_documentos import gerar, prontidao, venda as venda_simples
from .test_partes_lead import FULANA, adicionar

EMITIDA = date(2026, 11, 1)
CERTIDAO = "certidao_cnd_federal"


def test_the_house_window_is_the_contract_gates_own_number():
    from app.modules.card_hub.contrato_gerador.politica import POLITICA_PADRAO

    assert VALIDADE_CERTIDAO_DIAS == POLITICA_PADRAO.certidao_max_dias == 30


def test_day_30_still_counts_and_day_31_is_redone():
    assert vencimento_certidao(EMITIDA, None, EMITIDA + timedelta(days=29)) is None                       # day 30 (issue day = day 1)
    assert vencimento_certidao(EMITIDA, None, EMITIDA + timedelta(days=30)) == {"emitida_em": "2026-11-01", "vencida_em": "2026-12-01"}   # day 31


def test_without_an_issue_date_the_file_ages_from_when_it_entered_the_system_in_sao_paulo():
    # 02:00 UTC on Nov 2 is still Nov 1 in São Paulo: the office's day counts
    assert vencimento_certidao(None, "2026-11-02T02:00:00+00:00", date(2026, 12, 1)) == {"emitida_em": "2026-11-01", "vencida_em": "2026-12-01"}
    assert vencimento_certidao(None, "2026-11-02T02:00:00+00:00", date(2026, 11, 30)) is None
    assert vencimento_certidao(date(2026, 11, 20), "2026-10-01T12:00:00+00:00", date(2026, 12, 1)) is None   # the issue date wins over the upload


# --------------------------------------------------------------------------- the sale's own uploads


def _mundo_em(dia: date) -> tuple[Mundo, list[datetime]]:
    agora = [datetime.combine(dia, time(15, 0), tzinfo=timezone.utc)]
    return Mundo(clock=lambda: agora[0]), agora


def _linha(mundo, pid, chave):
    return next(i for e in checklist(mundo.servico.carregar(ORG, pid), hoje=mundo.servico.hoje()) for i in e["itens"] if i["chave"] == chave)


def test_the_same_sales_certidao_crosses_30_days_and_turns_vencida_without_stopping_anything():
    mundo, agora = _mundo_em(EMITIDA)
    pid = venda_simples(mundo)                                                      # every document uploaded on Nov 1
    agora[0] += timedelta(days=29)
    mundo.gerador.hoje = mundo.servico.hoje
    assert _linha(mundo, pid, CERTIDAO)["situacao"] == "recebido"
    assert CERTIDAO not in {f["chave"] for f in prontidao(mundo, pid)["documentos_faltando"]}
    agora[0] += timedelta(days=1)                                                   # day 31 of the same sale
    linha = _linha(mundo, pid, CERTIDAO)
    assert (linha["situacao"], linha["vencida"], linha["documento_ids"]) == ("vencida", {"emitida_em": "2026-11-01", "vencida_em": "2026-12-01"}, [])
    d = prontidao(mundo, pid)
    falta = next(f for f in d["documentos_faltando"] if f["chave"] == CERTIDAO)
    assert (falta["motivo"], falta["vencida"]) == ("vencida", {"emitida_em": "2026-11-01", "vencida_em": "2026-12-01"})
    assert d["documentacao_completa"] is False
    assert _linha(mundo, pid, "identidade_vendedor")["situacao"] == "recebido"         # an identity document never expires
    assert "identidade_vendedor" not in {f["chave"] for f in d["documentos_faltando"]}
    mundo.documentar(pid)                                                             # a NEW upload of the expired certidões: they count again
    assert _linha(mundo, pid, CERTIDAO)["situacao"] == "recebido"
    assert CERTIDAO not in {f["chave"] for f in prontidao(mundo, pid)["documentos_faltando"]}


def test_an_expired_certidao_only_warns_and_the_contract_is_still_generated():
    mundo, agora = _mundo_em(fx.REFERENCIA - timedelta(days=VALIDADE_CERTIDAO_DIAS))
    pid = venda_simples(mundo)                                                       # gerador's day = REFERENCIA: uploads are 30 days old
    assert {f["motivo"] for f in prontidao(mundo, pid)["documentos_faltando"]} == {"vencida"}
    assert gerar(mundo, pid).status_code == 201


# --------------------------------------------------------------------------- the linked card and the parties' leads


def _card_emitidas(emitida):
    c = card_com_certidoes()
    return replace(c, vendedores=[replace(p, certidoes=[replace(x, emitida_em=emitida) for x in p.certidoes]) for p in c.vendedores])


def test_a_card_certidao_counts_on_day_30_and_is_vencida_on_day_31_naming_whose():
    tipo = CERTIDAO.removeprefix("certidao_")
    for idade, esperado in ((VALIDADE_CERTIDAO_DIAS - 1, None), (VALIDADE_CERTIDAO_DIAS, "vencida")):
        mundo = Mundo()
        pid = sem(mundo, CERTIDAO, card=_card_emitidas(fx.REFERENCIA - timedelta(days=idade)))
        no_card(mundo, certidoes=[f"{VENDEDOR}:{tipo}"])
        f = faltam(mundo, pid).get(CERTIDAO)
        assert (f or {}).get("motivo") == esperado
        if esperado:
            assert f["falta_de"] and f["vencida"]["vencida_em"] == (fx.REFERENCIA - timedelta(days=idade) + timedelta(days=VALIDADE_CERTIDAO_DIAS)).isoformat()
            r = mundo.get(f"/{pid}/documentos-do-atendimento").json()["data"]["linhas"]
            linha = next(x for x in r if x["chave"] == CERTIDAO)
            assert not linha["completo"] and linha["vencidas"][0]["emitida_em"] == (fx.REFERENCIA - timedelta(days=idade)).isoformat()


def test_a_card_certidao_without_issue_date_ages_from_its_files_date():
    tipo = CERTIDAO.removeprefix("certidao_")
    mundo = Mundo()
    pid = sem(mundo, CERTIDAO, card=_card_emitidas(None))
    [(_, aid)] = mundo.atendimentos.linhas
    no_card(mundo, certidoes=[f"{VENDEDOR}:{tipo}"])
    velho = (fx.REFERENCIA - timedelta(days=VALIDADE_CERTIDAO_DIAS + 5)).isoformat() + "T12:00:00+00:00"
    mundo.atendimentos.guardados[aid] = replace(mundo.atendimentos.guardados[aid], certidoes_em={f"{VENDEDOR}:{tipo}": velho})
    assert faltam(mundo, pid)[CERTIDAO]["motivo"] == "vencida"


def test_a_leads_certidao_older_than_30_days_answers_nothing():
    tipo = CERTIDAO.removeprefix("certidao_")
    mundo = Mundo()
    pid = sem(mundo, CERTIDAO)
    no_card(mundo)
    antiga = Certidao(tipo=tipo, resultado="negativa", numero=None, emitida_em=None, validade_ate=None, consulta_tipo_documento="cpf", resultado_id="res-1")
    adicionar(mundo, arquivos=[DocumentoSW("certidao", "res-1", FULANA, tipo, "Certidão", (fx.REFERENCIA - timedelta(days=40)).isoformat())],
              certidoes=[antiga])
    mundo.ok(pid, "parte_vinculada_ao_lead", {"lado": "vendedor", "cliente_id": FULANA})
    f = faltam(mundo, pid)[CERTIDAO]
    assert f["motivo"] == "vencida" and f["vencida"]["emitida_em"] == (fx.REFERENCIA - timedelta(days=40)).isoformat()
