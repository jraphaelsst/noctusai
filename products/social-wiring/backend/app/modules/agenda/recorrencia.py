"""RFC 5545 recurrence for agenda_compromissos — pure functions, no IO.

Storage model (migration ``agenda_tarefas``):
- a SERIES row carries ``rrule`` (one ``RRULE:`` line, no DTSTART — DTSTART is ``inicio``) and
  ``excecoes`` (EXDATE: original starts of cancelled instances, UTC);
- an OVERRIDE row carries ``serie_id`` + ``original_inicio`` (RECURRENCE-ID) and replaces that one
  instance;
- ``termina_em`` is the last instant the series can occupy (NULL = endless) — what the range query filters on.

Expansion happens in the event's own ``fuso`` so "every Monday 09:00" stays 09:00 local across DST.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dateutil.rrule import rrule, rrulestr

#: Hard cap on instances produced for one series in one window (a FREQ=MINUTELY typo must not OOM a request).
MAX_OCORRENCIAS = 1000


class RecorrenciaInvalida(ValueError):
    """The RRULE text cannot be parsed or is not allowed."""


def fuso(nome: str) -> ZoneInfo:
    try:
        return ZoneInfo(nome)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise RecorrenciaInvalida(f"fuso desconhecido: {nome!r}") from exc


def parse_dt(v: Any) -> datetime:
    if isinstance(v, datetime):
        d = v
    else:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


def iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat()


def normalizar_rrule(texto: Optional[str]) -> Optional[str]:
    """Accept 'FREQ=…' or 'RRULE:FREQ=…'; refuse DTSTART/multiple rules/sub-hourly frequencies."""
    if texto is None:
        return None
    t = texto.strip()
    if not t:
        return None
    if t.upper().startswith("RRULE:"):
        t = t[6:]
    if "\n" in t or "DTSTART" in t.upper():
        raise RecorrenciaInvalida("informe uma única regra RRULE, sem DTSTART")
    partes = dict(p.split("=", 1) for p in t.split(";") if "=" in p)
    freq = partes.get("FREQ", "").upper()
    if freq not in {"DAILY", "WEEKLY", "MONTHLY", "YEARLY"}:
        raise RecorrenciaInvalida("FREQ deve ser DAILY, WEEKLY, MONTHLY ou YEARLY")
    linha = "RRULE:" + t
    try:
        rrulestr(linha, dtstart=datetime(2026, 1, 1, tzinfo=timezone.utc))
    except (ValueError, TypeError) as exc:
        raise RecorrenciaInvalida(f"RRULE inválida: {exc}") from exc
    return linha


def _regra(rrule_txt: str, inicio: datetime, nome_fuso: str) -> rrule:
    local = inicio.astimezone(fuso(nome_fuso))
    regra = rrulestr(rrule_txt, dtstart=local)
    # dateutil refuses an UNTIL whose tz-awareness differs from DTSTART: normalize UNTIL to aware UTC.
    if getattr(regra, "_until", None) is not None and regra._until.tzinfo is None:  # noqa: SLF001
        regra = regra.replace(until=regra._until.replace(tzinfo=timezone.utc))  # noqa: SLF001
    return regra


def termina_em(row: dict) -> Optional[datetime]:
    """Last instant the row can occupy; ``None`` for an endless series."""
    inicio, fim = parse_dt(row["inicio"]), parse_dt(row["fim"])
    if not row.get("rrule"):
        return fim
    regra = _regra(row["rrule"], inicio, row.get("fuso") or "UTC")
    if regra._count is None and regra._until is None:  # noqa: SLF001
        return None
    ultimo = None
    for n, ocorr in enumerate(regra):
        ultimo = ocorr
        if n >= 100_000:
            return None
    if ultimo is None:
        return fim
    return ultimo.astimezone(timezone.utc) + (fim - inicio)


@dataclass(frozen=True)
class Ocorrencia:
    """One rendered instance: ``row`` is the source row (series or override), ``chave`` the original start."""

    row: dict
    inicio: datetime
    fim: datetime
    chave: Optional[str]  # original start ISO (UTC) for a series instance; None for a single event

    def como_dict(self) -> dict:
        d = dict(self.row)
        d["inicio"] = iso(self.inicio)
        d["fim"] = iso(self.fim)
        d["ocorrencia"] = self.chave
        d["recorrente"] = bool(self.row.get("rrule") or self.row.get("serie_id"))
        return d


def instancias(row: dict, ini: datetime, fim_janela: datetime) -> list[datetime]:
    """Original starts (UTC) of the series instances that overlap [ini, fim_janela)."""
    inicio, fim = parse_dt(row["inicio"]), parse_dt(row["fim"])
    dur = fim - inicio
    regra = _regra(row["rrule"], inicio, row.get("fuso") or "UTC")
    excl = {parse_dt(x) for x in (row.get("excecoes") or [])}
    out: list[datetime] = []
    for ocorr in regra.xafter(ini.astimezone(timezone.utc) - dur, inc=True):
        o = ocorr.astimezone(timezone.utc)
        if o >= fim_janela:
            break
        if o + dur > ini or (dur == timedelta(0) and o >= ini):
            if o not in excl:
                out.append(o)
        if len(out) >= MAX_OCORRENCIAS:
            break
    return out


def expandir(rows: Iterable[dict], ini: datetime, fim_janela: datetime) -> list[Ocorrencia]:
    """Render series, overrides and single events into the instances visible in the window."""
    rows = list(rows)
    overrides: dict[tuple[str, datetime], dict] = {}
    for r in rows:
        if r.get("serie_id"):
            overrides[(str(r["serie_id"]), parse_dt(r["original_inicio"]))] = r
    out: list[Ocorrencia] = []
    for r in rows:
        if r.get("serie_id"):
            continue
        if not r.get("rrule"):
            i, f = parse_dt(r["inicio"]), parse_dt(r["fim"])
            if i < fim_janela and f >= ini:
                out.append(Ocorrencia(r, i, f, None))
            continue
        dur = parse_dt(r["fim"]) - parse_dt(r["inicio"])
        for o in instancias(r, ini, fim_janela):
            ov = overrides.pop((str(r["id"]), o), None)
            if ov is not None:
                if ov.get("status") != "cancelado":
                    out.append(Ocorrencia(ov, parse_dt(ov["inicio"]), parse_dt(ov["fim"]), iso(o)))
            else:
                out.append(Ocorrencia(r, o, o + dur, iso(o)))
    # overrides moved INTO the window from an instance outside it
    for (_sid, orig), ov in overrides.items():
        i, f = parse_dt(ov["inicio"]), parse_dt(ov["fim"])
        if ov.get("status") != "cancelado" and i < fim_janela and f >= ini:
            out.append(Ocorrencia(ov, i, f, iso(orig)))
    out.sort(key=lambda o: (o.inicio, str(o.row.get("titulo") or "")))
    return out


def eh_instancia(row: dict, original: datetime) -> bool:
    """Is ``original`` a real (non-excluded) instance start of the series?"""
    if not row.get("rrule"):
        return False
    inicio = parse_dt(row["inicio"])
    regra = _regra(row["rrule"], inicio, row.get("fuso") or "UTC")
    alvo = original.astimezone(timezone.utc)
    for ocorr in regra.xafter(alvo - timedelta(seconds=1), inc=True):
        o = ocorr.astimezone(timezone.utc)
        return o == alvo and o not in {parse_dt(x) for x in (row.get("excecoes") or [])}
    return False


def cortar_ate(rrule_txt: str, antes_de: datetime) -> str:
    """The same rule ending strictly before ``antes_de`` (UNTIL, replaces COUNT/UNTIL)."""
    corpo = rrule_txt[6:] if rrule_txt.upper().startswith("RRULE:") else rrule_txt
    partes = [p for p in corpo.split(";") if p and not p.upper().startswith(("UNTIL=", "COUNT="))]
    ate = (antes_de - timedelta(seconds=1)).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return "RRULE:" + ";".join(partes + [f"UNTIL={ate}"])


def restante(rrule_txt: str, inicio_serie: datetime, nome_fuso: str, desde: datetime) -> str:
    """The rule for the tail starting at ``desde``: COUNT is reduced by the instances before it."""
    corpo = rrule_txt[6:] if rrule_txt.upper().startswith("RRULE:") else rrule_txt
    partes = corpo.split(";")
    count = next((p for p in partes if p.upper().startswith("COUNT=")), None)
    if count is None:
        return "RRULE:" + corpo
    regra = _regra(rrule_txt, inicio_serie, nome_fuso)
    antes = sum(1 for _ in regra.between(inicio_serie - timedelta(seconds=1), desde - timedelta(seconds=1), inc=True))
    total = int(count.split("=", 1)[1])
    resto = max(total - antes, 1)
    return "RRULE:" + ";".join(p if not p.upper().startswith("COUNT=") else f"COUNT={resto}" for p in partes)


__all__ = [
    "MAX_OCORRENCIAS",
    "Ocorrencia",
    "RecorrenciaInvalida",
    "cortar_ate",
    "eh_instancia",
    "expandir",
    "fuso",
    "instancias",
    "iso",
    "normalizar_rrule",
    "parse_dt",
    "restante",
    "termina_em",
]
