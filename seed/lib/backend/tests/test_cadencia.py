"""`noctusai_lib.primitives.cadencia`: anchor math + the next-business-day step."""
from __future__ import annotations

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

import pytest

from noctusai_lib.primitives.cadencia import PassoCadencia, dia_util_padrao, proximo_dia_util, proximo_toque

SP = ZoneInfo("America/Sao_Paulo")
PASSOS = (
    PassoCadencia(minutos=30, ancora="primeiro_envio"),
    PassoCadencia(horas=4, ancora="primeiro_envio"),
    PassoCadencia(dia_util_seguinte_as=time(12, 30), ancora="primeiro_envio"),
)


def _sp(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=SP)


def test_owner_example_quarta():
    primeiro = _sp(2026, 12, 9, 10, 0)  # Wednesday
    assert proximo_toque(primeiro, primeiro, 0, PASSOS) == _sp(2026, 12, 9, 10, 30)
    # touch 2 is 4 h after the FIRST message, not after touch 1 (which fired late)
    assert proximo_toque(primeiro, _sp(2026, 12, 9, 11, 15), 1, PASSOS) == _sp(2026, 12, 9, 14, 0)
    assert proximo_toque(primeiro, _sp(2026, 12, 9, 14, 0), 2, PASSOS) == _sp(2026, 12, 10, 12, 30)
    assert proximo_toque(primeiro, _sp(2026, 12, 10, 12, 30), 3, PASSOS) is None


def test_sexta_cai_na_segunda():
    primeiro = _sp(2026, 12, 11, 10, 0)  # Friday
    assert proximo_toque(primeiro, primeiro, 2, PASSOS) == _sp(2026, 12, 14, 12, 30)


def test_sabado_e_domingo_vao_para_segunda():
    for dia in (12, 13):
        primeiro = _sp(2026, 12, dia, 9, 0)
        assert proximo_toque(primeiro, primeiro, 2, PASSOS) == _sp(2026, 12, 14, 12, 30)


def test_ancora_tentativa_anterior():
    passos = (PassoCadencia(minutos=30), PassoCadencia(horas=1))
    primeiro = _sp(2026, 12, 9, 10, 0)
    assert proximo_toque(primeiro, _sp(2026, 12, 9, 10, 40), 1, passos) == _sp(2026, 12, 9, 11, 40)


def test_dia_util_pluggable_pula_feriado():
    feriado = date(2026, 12, 25)
    util = lambda d: dia_util_padrao(d) and d != feriado  # noqa: E731
    primeiro = _sp(2026, 12, 24, 10, 0)
    assert proximo_toque(primeiro, primeiro, 2, PASSOS, dia_util=util) == _sp(2026, 12, 28, 12, 30)
    assert proximo_dia_util(date(2026, 12, 24), util) == date(2026, 12, 28)


def test_instante_utc_converte_para_dia_local():
    # 01:00 UTC on Saturday = 22:00 Friday in Sao Paulo -> next business day is Monday
    primeiro = datetime(2026, 12, 12, 1, 0, tzinfo=timezone.utc)
    assert proximo_toque(primeiro, primeiro, 2, PASSOS) == _sp(2026, 12, 14, 12, 30)


def test_exige_datetime_aware_e_passo_valido():
    with pytest.raises(ValueError):
        proximo_toque(datetime(2026, 12, 9, 10, 0), _sp(2026, 12, 9, 10, 0), 0, PASSOS)
    with pytest.raises(ValueError):
        PassoCadencia()
    with pytest.raises(ValueError):
        PassoCadencia(minutos=5, dia_util_seguinte_as=time(9, 0))
    with pytest.raises(ValueError):
        PassoCadencia(minutos=5, ancora="x")  # type: ignore[arg-type]
