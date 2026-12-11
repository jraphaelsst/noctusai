"""Follow-up cadence: when is the next touch due? (pure, no IO)

The owner's rule (2026-12): after the FIRST outbound message there are at most N follow-ups while
nobody replies; each step is anchored either to the FIRST message ("4 h after the first") or to the
PREVIOUS touch ("30 min after the last"), and a step may land on "the next business day at HH:MM".
Cancelling on a reply / opt-out is the caller's job (the queue's stale-guard); this module only
answers "given what was already sent, when is the next one?".

    passos = (
        PassoCadencia(minutos=30, ancora="primeiro_envio"),
        PassoCadencia(horas=4, ancora="primeiro_envio"),
        PassoCadencia(dia_util_seguinte_as=time(12, 30), ancora="primeiro_envio"),
    )
    proximo_toque(primeiro, ultimo, toques_feitos=0, passos=passos)  # primeiro + 30 min
    proximo_toque(primeiro, ultimo, toques_feitos=3, passos=passos)  # None: the cadence is over

Business days are pluggable (`dia_util`): the default is Monday-Friday only.
NOC-REMEDIATE[cadencia-feriados-br]: national/municipal holidays are not modelled (no BR holiday
calendar exists in the seed yet); pass a `dia_util` callable that knows them -- 2026-12-11.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Callable, Literal, Optional, Sequence
from zoneinfo import ZoneInfo

Ancora = Literal["primeiro_envio", "tentativa_anterior"]
ANCORAS: tuple[str, ...] = ("primeiro_envio", "tentativa_anterior")
FUSO_PADRAO = "America/Sao_Paulo"

DiaUtil = Callable[[date], bool]


def dia_util_padrao(dia: date) -> bool:
    """Monday-Friday. Holidays are NOT known here (see the NOC-REMEDIATE marker in the module docstring)."""
    return dia.weekday() < 5


@dataclass(frozen=True)
class PassoCadencia:
    """One follow-up step: an offset (`minutos` + `horas` + `dias`) OR `dia_util_seguinte_as` (the first
    business day strictly after the anchor's calendar day, at that wall-clock time), from `ancora`."""

    ancora: Ancora = "tentativa_anterior"
    minutos: int = 0
    horas: int = 0
    dias: int = 0
    dia_util_seguinte_as: Optional[time] = None

    def __post_init__(self) -> None:
        if self.ancora not in ANCORAS:
            raise ValueError(f"ancora inválida: {self.ancora!r}")
        if min(self.minutos, self.horas, self.dias) < 0:
            raise ValueError("o deslocamento do passo não pode ser negativo")
        tem_offset = bool(self.minutos or self.horas or self.dias)
        if self.dia_util_seguinte_as is not None:
            if tem_offset:
                raise ValueError("um passo é um deslocamento OU 'dia útil seguinte às HH:MM', nunca os dois")
            if self.dia_util_seguinte_as.tzinfo is not None:
                raise ValueError("dia_util_seguinte_as é um horário local (sem fuso)")
        elif not tem_offset:
            raise ValueError("um passo precisa de um deslocamento ou de dia_util_seguinte_as")

    @property
    def deslocamento(self) -> timedelta:
        return timedelta(minutes=self.minutos, hours=self.horas, days=self.dias)


def _exigir_aware(nome: str, valor: datetime) -> None:
    if valor.tzinfo is None or valor.utcoffset() is None:
        raise ValueError(f"{nome} precisa ter fuso (datetime aware)")


def proximo_dia_util(dia: date, dia_util: DiaUtil = dia_util_padrao, *, limite: int = 60) -> date:
    """The first business day strictly after `dia`. `limite` bounds a `dia_util` that never says yes (raises)."""
    for adiante in range(1, limite + 1):
        candidato = dia + timedelta(days=adiante)
        if dia_util(candidato):
            return candidato
    raise ValueError(f"dia_util não aceitou nenhum dia nos próximos {limite} dias")


def proximo_toque(
    primeiro_envio: datetime,
    ultimo_envio: datetime,
    toques_feitos: int,
    passos: Sequence[PassoCadencia],
    tz: str = FUSO_PADRAO,
    dia_util: DiaUtil = dia_util_padrao,
) -> Optional[datetime]:
    """When touch number `toques_feitos + 1` is due, or None when the cadence is exhausted.

    `primeiro_envio` = the first outbound of the cycle; `ultimo_envio` = the last outbound (the previous
    touch, or the first when none went yet); `toques_feitos` = follow-ups already sent (0..len(passos)).
    The result is timezone-aware (in `tz`)."""
    _exigir_aware("primeiro_envio", primeiro_envio)
    _exigir_aware("ultimo_envio", ultimo_envio)
    if toques_feitos < 0:
        raise ValueError("toques_feitos não pode ser negativo")
    if toques_feitos >= len(passos):
        return None
    passo = passos[toques_feitos]
    zona = ZoneInfo(tz)
    base = (primeiro_envio if passo.ancora == "primeiro_envio" else ultimo_envio).astimezone(zona)
    if passo.dia_util_seguinte_as is not None:
        dia = proximo_dia_util(base.date(), dia_util)
        return datetime.combine(dia, passo.dia_util_seguinte_as, tzinfo=zona)
    return (base + passo.deslocamento).astimezone(zona)


__all__ = [
    "ANCORAS", "Ancora", "DiaUtil", "FUSO_PADRAO", "PassoCadencia", "dia_util_padrao", "proximo_dia_util", "proximo_toque",
]
