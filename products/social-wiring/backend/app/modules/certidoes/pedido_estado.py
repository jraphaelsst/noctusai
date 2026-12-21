"""The state of a certidão PEDIDO — pure rules, no IO.

A tipo whose registry entry declares `pedido` is issued in two steps: we ask
(`endpoint`), the court answers with a protocol, and the certidão comes later.
The protocol is a receipt: a row holding only it is never `sucesso`.

Status of such a row (`certidao_resultados.status`):
- `na_fila` without `pedido_numero` — requested, waiting its turn to be asked;
- `na_fila` with `pedido_numero` — asked, the sweep is fetching the PDF;
- `pendente` with `pedido_numero` — asked, the court e-mails the certidão and a
  person attaches it (`pedido_por_email`, the e-Proc);
- `pendente` — a human's: an upload slot, or a pendência to solve. NEVER
  picked up by the pipeline unless it is a pendência that has been solved.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Optional

from app.modules.certidoes.registry import (
    CONFIG_BY_TIPO,
    FUSO_SAO_PAULO,
    e_pendencia,
    msg_aguardando_email,
)

PEDIDO_COLUNAS = (
    "pedido_numero", "pedido_data", "pedido_solicitado_em", "pedido_tentativas",
    "pedido_proxima_em",
)

#: Wait before each attempt to fetch the PDF, in minutes. The office's own
#: certidões came between minutes and a few days after the pedido; ~5 days in
#: all, then the cell says so instead of asking (and paying) forever.
ESPERAS_MINUTOS: tuple[int, ...] = (
    10, 20, 40, 60, 120, 240, 480, 720, 1440, 1440, 1440, 1440,
)
MAX_TENTATIVAS_BUSCA = len(ESPERAS_MINUTOS)

#: An open pedido younger than this is reused instead of making a new one.
VALIDADE_PEDIDO = timedelta(days=30)

MSG_PEDIDO_SEM_RESPOSTA = (
    "Não houve resposta ao pedido no TJSP — ele pode ter sido feito mesmo assim. "
    "Confira o e-mail do escritório antes de pedir de novo, ou envie o PDF manualmente"
)
MSG_PEDIDO_SEM_NUMERO = (
    "O TJSP não devolveu o número do pedido — peça de novo ou envie o PDF manualmente"
)


def e_tipo_com_pedido(tipo: Optional[str]) -> bool:
    return bool((CONFIG_BY_TIPO.get(tipo or "") or {}).get("pedido"))


def preenchida(row: dict) -> bool:
    """A file or a human's word is already on the row — automation is done with it."""
    return bool(
        row.get("arquivo_url") or row.get("confirmado_por")
        or row.get("resultado_origem") == "manual"
    )


def e_pedido_por_email(tipo: Optional[str]) -> bool:
    return bool((CONFIG_BY_TIPO.get(tipo or "") or {}).get("pedido_por_email"))


def pedido_a_fazer(row: dict) -> bool:
    """Was this two-step row REQUESTED and not asked yet? `na_fila`, or parked
    on a pendência that may have been solved. An upload slot is neither."""
    return (
        e_tipo_com_pedido(row.get("tipo")) and not row.get("pedido_numero") and not preenchida(row)
        and (row.get("status") == "na_fila" or e_pendencia(row))
    )


def pedido_em_aberto(row: dict, agora: Optional[datetime] = None) -> bool:
    """Is the certidão already requested (or queued to be) on this row? Asking
    again would be a second billed pedido for the same thing. An e-mailed
    certidão nobody attached stops counting after `VALIDADE_PEDIDO`."""
    if not e_tipo_com_pedido(row.get("tipo")) or preenchida(row):
        return False
    status = row.get("status")
    return status in ("na_fila", "processando") or (
        status == "pendente" and pedido_recente(row, agora or datetime.now(timezone.utc))
    )


def pedido_atendido(pedido: dict, outro: dict) -> bool:
    """Did the certidão an e-mailed pedido asked for arrive on ANOTHER row (the
    operator attached it to the cell's older certidão)? Issued on or after the
    day of the pedido = that is it, and the pedido is no longer waited for."""
    return bool(
        e_pedido_por_email(pedido.get("tipo")) and pedido.get("pedido_numero")
        and outro.get("id") != pedido.get("id") and outro.get("tipo") == pedido.get("tipo")
        and outro.get("resultado") and outro.get("emitida_em")
        and str(outro["emitida_em"])[:10] >= str(pedido.get("pedido_data"))[:10]
    )


def e_slot_de_upload(row: dict) -> bool:
    """A two-step row automation never touched: a `pendente` cell nobody asked
    the court about, or a file/value a human put on it. It belongs to the
    operator — not cancellable, retryable or discardable as an emission."""
    if not e_tipo_com_pedido(row.get("tipo")) or row.get("pedido_numero") or row.get("pedido_solicitado_em"):
        return False
    return preenchida(row) or (row.get("status") == "pendente" and not e_pendencia(row))


def dia_local(agora: datetime) -> date:
    return agora.astimezone(FUSO_SAO_PAULO).date()


def pedido_recente(row: dict, agora: datetime) -> bool:
    if not row.get("pedido_numero"):
        return False
    try:
        feito = date.fromisoformat(str(row.get("pedido_data"))[:10])
    except ValueError:
        return False
    return dia_local(agora) - feito <= VALIDADE_PEDIDO


def proxima_busca(tentativas: int, agora: datetime) -> datetime:
    """When attempt number `tentativas + 1` may run."""
    return agora + timedelta(minutes=ESPERAS_MINUTOS[min(tentativas, MAX_TENTATIVAS_BUSCA - 1)])


def _dia_br(valor: object) -> str:
    try:
        return f"{date.fromisoformat(str(valor)[:10]):%d/%m/%Y}"
    except ValueError:
        return str(valor)


def msg_aguardando(tipo: str, numero: str, data: object) -> str:
    """The cell text while the pedido is open."""
    if e_pedido_por_email(tipo):
        return msg_aguardando_email(numero, _dia_br(data))
    return (
        f"Pedido feito no e-SAJ nº {numero} em {_dia_br(data)} — "
        "o PDF é buscado sozinho assim que o TJSP liberar"
    )


def msg_busca_esgotada(numero: str, data: object, motivo: Optional[str]) -> str:
    fim = f" (última resposta: {motivo})" if motivo else ""
    return (
        f"O TJSP não liberou o PDF do pedido nº {numero}, feito em {_dia_br(data)}, depois de "
        f"{MAX_TENTATIVAS_BUSCA} tentativas{fim}. Tente de novo para buscar outra vez, "
        "ou envie o PDF manualmente"
    )


__all__ = [
    "ESPERAS_MINUTOS",
    "MAX_TENTATIVAS_BUSCA",
    "MSG_PEDIDO_SEM_NUMERO",
    "MSG_PEDIDO_SEM_RESPOSTA",
    "PEDIDO_COLUNAS",
    "dia_local",
    "e_slot_de_upload",
    "e_pedido_por_email",
    "e_tipo_com_pedido",
    "msg_aguardando",
    "msg_busca_esgotada",
    "pedido_a_fazer",
    "pedido_atendido",
    "pedido_em_aberto",
    "pedido_recente",
    "preenchida",
    "proxima_busca",
]
