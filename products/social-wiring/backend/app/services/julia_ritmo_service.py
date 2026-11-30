"""Pacing of Julia's free-text WhatsApp sends to a LEAD -- the mechanism that protects our number (owner rule 2026-11-30).

Enforced by code, never by prompt, so it behaves identically whatever the model writes:

  1. A reply is split into blocks on blank lines (`split_for_whatsapp`); each block is ONE WhatsApp message.
  2. Blocks of one series are `julia_intervalo_entre_blocos_s` apart (default 4 s) -- `enviar_serie`.
  3. After a series ends, the next series to the SAME chat (connection + chat) must not START before
     `julia_intervalo_entre_series_s` (default 30 s) has passed. The mark is written at the end of the series
     (`marcar_fim_de_serie`, redis, TTL a little above the cooldown); `restante_da_serie` reads what is left. The lead turn
     does not sleep on it: it re-queues the batch for the remaining time, so the lead's extra messages pile up in the buffer
     and the model answers them together in ONE later turn.
  4. The first greeting is the exception to (3) only: it is never delayed by a mark (nothing in this module checks one for
     it), but it IS a series -- its blocks are spaced and its end writes the mark.

Staff notices (`julia_relatorio_service`) are not leads and keep the product's `whatsapp_paragraph_delay_seconds`.
Both values are plain settings with the owner's defaults, so the mechanism applies even if no org configured anything.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Iterable, Optional
from uuid import UUID

from app.services.identidade_mascara import ref as ref_log
from app.services.whatsapp_outbound import split_for_whatsapp

logger = logging.getLogger(__name__)

INTERVALO_BLOCOS_PADRAO_S = 4.0
INTERVALO_SERIES_PADRAO_S = 30.0
#: The mark outlives the cooldown a little so a clock skew between pods never reads "expired" early.
_TTL_FOLGA_S = 10


def intervalo_entre_blocos(cfg: Any) -> float:
    return max(0.0, float(getattr(cfg, "julia_intervalo_entre_blocos_s", INTERVALO_BLOCOS_PADRAO_S)))


def intervalo_entre_series(cfg: Any) -> float:
    return max(0.0, float(getattr(cfg, "julia_intervalo_entre_series_s", INTERVALO_SERIES_PADRAO_S)))


def _chave_fim_de_serie(connection_id: UUID | str, chat_id: str) -> str:
    return f"julia:serie_fim:{connection_id}:{chat_id}"


def marcar_fim_de_serie(
    r: Any, connection_id: UUID | str, chat_id: str, *, cfg: Any, agora: Callable[[], float] = time.time,
) -> None:
    """Record that a series to this chat just ended. Redis down must not break the send that already happened."""
    if r is None:
        return
    cooldown = intervalo_entre_series(cfg)
    if cooldown <= 0:
        return
    try:
        r.set(_chave_fim_de_serie(connection_id, chat_id), repr(float(agora())), ex=int(cooldown) + _TTL_FOLGA_S)
    except Exception as exc:
        logger.warning("julia: series-end mark not written conn=%s chat=%s (%s)", connection_id, ref_log(chat_id), type(exc).__name__)


def restante_da_serie(
    r: Any, connection_id: UUID | str, chat_id: str, *, cfg: Any, agora: Callable[[], float] = time.time,
) -> float:
    """Seconds still to wait before a new series may START on this chat (0 = free). An unreadable mark never blocks a lead."""
    if r is None:
        return 0.0
    cooldown = intervalo_entre_series(cfg)
    if cooldown <= 0:
        return 0.0
    try:
        bruto = r.get(_chave_fim_de_serie(connection_id, chat_id))
        if bruto is None:
            return 0.0
        if isinstance(bruto, bytes):
            bruto = bruto.decode()
        return max(0.0, cooldown - (float(agora()) - float(bruto)))
    except Exception as exc:
        logger.warning("julia: series-end mark unreadable conn=%s chat=%s (%s)", connection_id, ref_log(chat_id), type(exc).__name__)
        return 0.0


@dataclass(frozen=True)
class SerieEnviada:
    enviadas: int
    total: int
    erro: Optional[BaseException] = None


async def enviar_serie(
    partes: Iterable[str], enviar_um: Callable[[str], Awaitable[Any]], *, sleep: Callable[[float], Awaitable[Any]], cfg: Any,
    split: Optional[bool] = None,
) -> SerieEnviada:
    """THE one lead-facing send loop: split every part into blocks, send them in order, `intervalo_entre_blocos` apart.

    Stops at the first block that fails (the following ones would arrive out of context) and reports it; never raises.
    The caller owns the series-end mark (`marcar_fim_de_serie`) and writes it when `enviadas > 0`."""
    blocos = [b for parte in partes for b in split_for_whatsapp(parte, enabled=split)]
    intervalo = intervalo_entre_blocos(cfg)
    enviadas = 0
    try:
        for idx, bloco in enumerate(blocos):
            if idx and intervalo > 0:
                await sleep(intervalo)
            await enviar_um(bloco)
            enviadas += 1
    except Exception as exc:
        return SerieEnviada(enviadas, len(blocos), exc)
    return SerieEnviada(enviadas, len(blocos))
