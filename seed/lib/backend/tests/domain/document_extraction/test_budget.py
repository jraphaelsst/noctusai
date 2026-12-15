"""The per-org monthly extraction budget: thresholds, once-per-month notices, the limit that only notifies (paid reads go on at and
above 100 %), fail-closed on an unknown meter, and the one-meter rule (spend comes from the ledger reader, never counted here). Synthetic ids only."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from noctusai_lib.domain.document_extraction import (
    InMemoryAlertStore,
    InMemoryConfigStore,
    InMemorySpendReader,
    LIMIARES,
    ORCAMENTO_PADRAO_BRL,
    OrcamentoExtracao,
    RecordingNotifier,
    mensagem_alerta,
)

ORG = "00000000-0000-0000-0000-0000000000a1"


class _Mundo:
    def __init__(self, entregue: bool = True):
        self.config = InMemoryConfigStore()
        self.spend = InMemorySpendReader()
        self.alerts = InMemoryAlertStore()
        self.notifier = RecordingNotifier(entregue)
        self.agora = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
        self.relogio = 0.0
        self.orcamento = OrcamentoExtracao(
            config=self.config, spend=self.spend, alerts=self.alerts, notifier=self.notifier,
            now=lambda: self.agora, clock=lambda: self.relogio,
        )

    def passar(self, segundos: float) -> None:
        self.relogio += segundos


@pytest.mark.asyncio
async def test_default_limit_is_200_brl_and_under_80_percent_nothing_is_said():
    m = _Mundo()
    m.spend.gasto[ORG] = 100.0
    v = await m.orcamento.verificar(ORG)
    assert v.orcamento_brl == ORCAMENTO_PADRAO_BRL == 200.0
    assert v.permitido and v.limiar is None and v.motivo is None
    assert m.notifier.enviados == []


@pytest.mark.asyncio
@pytest.mark.parametrize("gasto,limiar", [(160.0, 80), (180.0, 90), (190.0, 95)])
async def test_each_threshold_notifies_once_and_still_allows_paid_reads(gasto, limiar):
    m = _Mundo()
    m.spend.gasto[ORG] = gasto
    v = await m.orcamento.verificar(ORG)
    assert v.permitido and v.limiar == limiar
    assert [(o, l) for o, l, *_ in m.notifier.enviados] == [(ORG, limiar)]
    m.passar(60)
    await m.orcamento.verificar(ORG)
    await m.orcamento.verificar(ORG, fresco=True)
    assert len(m.notifier.enviados) == 1, "once per threshold per month"


@pytest.mark.asyncio
@pytest.mark.parametrize("gasto", [200.0, 200.01, 950.0])
async def test_at_and_above_the_limit_paid_reads_go_on_and_the_owner_is_told_once_in_the_month(gasto):
    m = _Mundo()
    m.spend.gasto[ORG] = gasto
    v = await m.orcamento.verificar(ORG)
    assert v.permitido and v.motivo is None and v.limiar == 100
    assert [l for _, l, *_ in m.notifier.enviados] == [100]
    m.spend.gasto[ORG] = gasto + 500.0
    m.agora = datetime(2026, 12, 31, 23, 0, tzinfo=timezone.utc)
    assert (await m.orcamento.verificar(ORG, fresco=True)).permitido
    assert len(m.notifier.enviados) == 1, "no second 100 % notice in the same month"


@pytest.mark.asyncio
async def test_a_jump_over_several_thresholds_sends_one_message_and_marks_the_lower_ones():
    m = _Mundo()
    m.spend.gasto[ORG] = 192.0  # 96 %: crosses 80, 90 and 95 at once
    await m.orcamento.verificar(ORG)
    assert [l for _, l, *_ in m.notifier.enviados] == [95]
    m.spend.gasto[ORG] = 200.0
    await m.orcamento.verificar(ORG, fresco=True)
    assert [l for _, l, *_ in m.notifier.enviados] == [95, 100], "80 and 90 were marked, they do not fire later"


@pytest.mark.asyncio
async def test_progressive_crossing_notifies_each_threshold_in_order():
    m = _Mundo()
    for gasto in (160.0, 180.0, 190.0, 200.0):
        m.spend.gasto[ORG] = gasto
        await m.orcamento.verificar(ORG, fresco=True)
    assert [l for _, l, *_ in m.notifier.enviados] == list(LIMIARES)


@pytest.mark.asyncio
async def test_a_notice_that_could_not_be_delivered_is_retried_next_run():
    m = _Mundo(entregue=False)
    m.spend.gasto[ORG] = 170.0
    await m.orcamento.verificar(ORG)
    assert m.alerts.claims == {}, "the claim is given back when delivery failed"
    m.notifier.entregue = True
    await m.orcamento.verificar(ORG, fresco=True)
    assert [l for _, l, *_ in m.notifier.enviados] == [80, 80]
    assert len(m.alerts.claims) == 1


@pytest.mark.asyncio
async def test_a_new_month_starts_the_meter_and_the_notices_over():
    m = _Mundo()
    m.spend.gasto[ORG] = 200.0
    await m.orcamento.verificar(ORG)
    m.agora = datetime(2027, 1, 2, 9, 0, tzinfo=timezone.utc)
    m.spend.gasto[ORG] = 10.0  # the ledger window is the new month
    v = await m.orcamento.verificar(ORG)
    assert v.permitido
    m.spend.gasto[ORG] = 170.0
    await m.orcamento.verificar(ORG, fresco=True)
    assert [l for _, l, *_ in m.notifier.enviados] == [100, 80]


@pytest.mark.asyncio
async def test_raising_the_limit_takes_effect_on_the_next_verdict():
    m = _Mundo()
    m.spend.gasto[ORG] = 200.0
    assert (await m.orcamento.verificar(ORG)).limiar == 100
    await m.orcamento.definir(ORG, 400.0, por="00000000-0000-0000-0000-0000000000b1")
    v = await m.orcamento.verificar(ORG)
    assert v.permitido and v.orcamento_brl == 400.0 and v.limiar is None
    assert m.config.por[ORG] == "00000000-0000-0000-0000-0000000000b1"


@pytest.mark.asyncio
@pytest.mark.parametrize("valor", [0, -5, 1_000_001])
async def test_the_limit_must_be_positive_and_bounded(valor):
    m = _Mundo()
    with pytest.raises(ValueError):
        await m.orcamento.definir(ORG, valor)


@pytest.mark.asyncio
async def test_spend_is_read_once_per_cache_window_not_once_per_run():
    m = _Mundo()
    m.spend.gasto[ORG] = 10.0
    for _ in range(5):
        await m.orcamento.verificar(ORG)
    assert m.spend.reads == 1
    m.passar(31)
    await m.orcamento.verificar(ORG)
    assert m.spend.reads == 2


@pytest.mark.asyncio
async def test_an_unreadable_meter_refuses_paid_reads_loudly_never_silently_open(caplog):
    m = _Mundo()
    m.spend.fail_with = RuntimeError("ledger down")
    with caplog.at_level("ERROR"):
        v = await m.orcamento.verificar(ORG)
    assert not v.permitido and v.motivo == "orcamento_indisponivel"
    assert any("meter unreadable" in r.message for r in caplog.records)


@pytest.mark.asyncio
async def test_an_unreadable_meter_reuses_the_last_verdict_while_it_is_fresh():
    m = _Mundo()
    m.spend.gasto[ORG] = 50.0
    assert (await m.orcamento.verificar(ORG)).permitido
    m.spend.fail_with = RuntimeError("blip")
    m.passar(60)
    v = await m.orcamento.verificar(ORG, fresco=True)
    assert v.permitido, "a short blip rides out on the last verdict"
    m.passar(901)
    v = await m.orcamento.verificar(ORG, fresco=True)
    assert not v.permitido and v.motivo == "orcamento_indisponivel"


@pytest.mark.asyncio
async def test_estado_is_what_a_screen_needs():
    m = _Mundo()
    m.spend.gasto[ORG] = 150.0
    e = await m.orcamento.estado(ORG)
    assert e["orcamento_mensal_brl"] == 200.0 and e["padrao"] is True
    assert e["gasto_mes_brl"] == 150.0 and e["uso_percentual"] == 75.0
    assert e["leitura_paga_permitida"] is True and e["limiares"] == [80, 90, 95, 100]
    await m.orcamento.definir(ORG, 300.0)
    assert (await m.orcamento.estado(ORG))["padrao"] is False
    m.spend.gasto[ORG] = 450.0
    e = await m.orcamento.estado(ORG)
    assert e["limiar_atual"] == 100 and e["uso_percentual"] == 150.0 and e["leitura_paga_permitida"] is True


def test_the_limit_message_says_it_was_passed_and_that_reading_goes_on():
    texto = mensagem_alerta(100, 1250.5, 200.0)
    assert "passou de 100%" in texto and "(R$ 1.250,50 de R$ 200,00). " in texto
    assert "continua" in texto and "paus" not in texto


@pytest.mark.parametrize("limiar", [80, 90, 95])
def test_the_earlier_messages_carry_the_figures_and_announce_no_pause(limiar):
    texto = mensagem_alerta(limiar, 160.0, 200.0)
    assert f"{limiar}%" in texto and texto.endswith("(R$ 160,00 de R$ 200,00).")
    assert "paus" not in texto
