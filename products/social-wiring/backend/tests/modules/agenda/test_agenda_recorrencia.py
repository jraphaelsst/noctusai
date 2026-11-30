from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.modules.agenda import recorrencia as rec

UTC = timezone.utc


def _serie(**kw):
    base = {"id": "s1", "inicio": "2026-12-07T12:00:00+00:00", "fim": "2026-12-07T13:00:00+00:00",
            "fuso": "America/Sao_Paulo", "rrule": "RRULE:FREQ=WEEKLY;BYDAY=MO", "excecoes": []}
    base.update(kw)
    return base


def test_normalizar_rrule_accepts_bare_and_prefixed():
    assert rec.normalizar_rrule("FREQ=DAILY;COUNT=3") == "RRULE:FREQ=DAILY;COUNT=3"
    assert rec.normalizar_rrule("RRULE:FREQ=WEEKLY") == "RRULE:FREQ=WEEKLY"
    assert rec.normalizar_rrule("  ") is None


@pytest.mark.parametrize("ruim", ["FREQ=MINUTELY", "FREQ=HOURLY", "DTSTART:20260101T000000Z\nRRULE:FREQ=DAILY", "FREQ=WEEKLY;BYDAY=XX"])
def test_normalizar_rrule_refuses(ruim):
    with pytest.raises(rec.RecorrenciaInvalida):
        rec.normalizar_rrule(ruim)


def test_weekly_expansion_in_window_keeps_local_time():
    occ = rec.expandir([_serie()], datetime(2026, 12, 1, tzinfo=UTC), datetime(2026, 12, 29, tzinfo=UTC))
    assert [o.inicio.isoformat() for o in occ] == [
        "2026-12-07T12:00:00+00:00", "2026-12-14T12:00:00+00:00", "2026-12-21T12:00:00+00:00", "2026-12-28T12:00:00+00:00"]
    assert all(o.fim - o.inicio == timedelta(hours=1) for o in occ)
    assert occ[0].chave == "2026-12-07T12:00:00+00:00"


def test_exdate_hides_instance_and_override_replaces_it():
    s = _serie(excecoes=["2026-12-14T12:00:00+00:00"])
    ov = {"id": "o1", "serie_id": "s1", "original_inicio": "2026-12-21T12:00:00+00:00", "titulo": "movido",
          "inicio": "2026-12-22T15:00:00+00:00", "fim": "2026-12-22T16:00:00+00:00", "status": "confirmado"}
    occ = rec.expandir([s, ov], datetime(2026, 12, 1, tzinfo=UTC), datetime(2026, 12, 29, tzinfo=UTC))
    inicios = [o.inicio.isoformat() for o in occ]
    assert "2026-12-14T12:00:00+00:00" not in inicios
    assert "2026-12-21T12:00:00+00:00" not in inicios
    movido = next(o for o in occ if o.row["id"] == "o1")
    assert movido.inicio.isoformat() == "2026-12-22T15:00:00+00:00" and movido.chave == "2026-12-21T12:00:00+00:00"


def test_override_moved_into_window_from_outside_is_shown():
    ov = {"id": "o1", "serie_id": "s1", "original_inicio": "2026-12-07T12:00:00+00:00",
          "inicio": "2027-01-05T12:00:00+00:00", "fim": "2027-01-05T13:00:00+00:00", "status": "confirmado"}
    occ = rec.expandir([_serie(rrule="RRULE:FREQ=WEEKLY;COUNT=1"), ov], datetime(2027, 1, 1, tzinfo=UTC), datetime(2027, 1, 10, tzinfo=UTC))
    assert [o.row["id"] for o in occ] == ["o1"]


def test_termina_em_count_until_and_endless():
    assert rec.termina_em(_serie()) is None
    assert rec.termina_em(_serie(rrule="RRULE:FREQ=WEEKLY;COUNT=3")) == datetime(2026, 12, 21, 13, tzinfo=UTC)
    assert rec.termina_em(_serie(rrule="RRULE:FREQ=DAILY;UNTIL=20261209T235959Z")) == datetime(2026, 12, 9, 13, tzinfo=UTC)
    assert rec.termina_em({"inicio": "2026-12-07T12:00:00Z", "fim": "2026-12-07T13:00:00Z"}) == datetime(2026, 12, 7, 13, tzinfo=UTC)


def test_cortar_e_restante_split_a_counted_series():
    s = _serie(rrule="RRULE:FREQ=WEEKLY;COUNT=5")
    corte = datetime(2026, 12, 21, 12, tzinfo=UTC)
    antes = rec.cortar_ate(s["rrule"], corte)
    assert "COUNT" not in antes and "UNTIL=20261221T115959Z" in antes
    assert len(rec.instancias({**s, "rrule": antes}, datetime(2026, 12, 1, tzinfo=UTC), datetime(2027, 2, 1, tzinfo=UTC))) == 2
    assert rec.restante(s["rrule"], rec.parse_dt(s["inicio"]), s["fuso"], corte) == "RRULE:FREQ=WEEKLY;COUNT=3"


def test_eh_instancia():
    s = _serie(excecoes=["2026-12-14T12:00:00+00:00"])
    assert rec.eh_instancia(s, datetime(2026, 12, 21, 12, tzinfo=UTC))
    assert not rec.eh_instancia(s, datetime(2026, 12, 14, 12, tzinfo=UTC))
    assert not rec.eh_instancia(s, datetime(2026, 12, 22, 12, tzinfo=UTC))


def test_max_ocorrencias_caps_a_huge_window():
    s = _serie(rrule="RRULE:FREQ=DAILY")
    assert len(rec.instancias(s, datetime(2026, 12, 1, tzinfo=UTC), datetime(2040, 1, 1, tzinfo=UTC))) == rec.MAX_OCORRENCIAS
