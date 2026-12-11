"""Calendar maths of the lead reports — pure, no I/O, no clock of its own (every function takes ``hoje``/the dates).

* ``semana_anterior(hoje)``  — Monday..Sunday of the week before the one ``hoje`` falls in (the Monday job's period).
* ``mes_anterior(hoje)``     — the whole calendar month before ``hoje``'s (the day-1 job's period).
* ``periodo_anterior``       — the period right before: the previous calendar month when ``de..ate`` IS one calendar month, else the
                               window of the same length ending the day before ``de``.
* ``mesmo_periodo_ano_anterior`` — the same dates one year earlier (29 Feb -> 28 Feb).

Org time is ``America/Sao_Paulo``: "today" for a scheduled run is the calendar day THERE, never the server's UTC day
(``hoje_sp``).
"""
from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo

SP = ZoneInfo("America/Sao_Paulo")


def hoje_sp(agora: Optional[datetime] = None) -> date:
    agora = agora or datetime.now(timezone.utc)
    return agora.astimezone(SP).date()


def ultimo_dia_do_mes(ano: int, mes: int) -> date:
    return date(ano, mes, calendar.monthrange(ano, mes)[1])


def semana_anterior(hoje: date) -> tuple[date, date]:
    segunda_desta = hoje - timedelta(days=hoje.weekday())
    segunda_anterior = segunda_desta - timedelta(days=7)
    return segunda_anterior, segunda_anterior + timedelta(days=6)


def mes_anterior(hoje: date) -> tuple[date, date]:
    ultimo = hoje.replace(day=1) - timedelta(days=1)
    return ultimo.replace(day=1), ultimo


def e_mes_inteiro(de: date, ate: date) -> bool:
    return de.day == 1 and ate == ultimo_dia_do_mes(de.year, de.month)


def periodo_anterior(de: date, ate: date) -> tuple[date, date]:
    if e_mes_inteiro(de, ate):
        return mes_anterior(de)
    dias = (ate - de).days + 1
    return de - timedelta(days=dias), de - timedelta(days=1)


def _um_ano_antes(d: date) -> date:
    try:
        return d.replace(year=d.year - 1)
    except ValueError:  # 29 Feb
        return d.replace(year=d.year - 1, day=28)


def mesmo_periodo_ano_anterior(de: date, ate: date) -> tuple[date, date]:
    if e_mes_inteiro(de, ate):
        return date(de.year - 1, de.month, 1), ultimo_dia_do_mes(de.year - 1, de.month)
    return _um_ano_antes(de), _um_ano_antes(ate)


def rotulo(kind: str, de: date, ate: date) -> str:
    if kind == "mensal" or e_mes_inteiro(de, ate):
        return f"{de.month:02d}/{de.year}"
    return f"{de.strftime('%d/%m/%Y')} a {ate.strftime('%d/%m/%Y')}"


__all__ = [
    "SP", "hoje_sp", "ultimo_dia_do_mes", "semana_anterior", "mes_anterior", "e_mes_inteiro", "periodo_anterior",
    "mesmo_periodo_ano_anterior", "rotulo",
]
