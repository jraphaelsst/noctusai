"""Outbox vocabulary: the closed status set, the closed event set, the legal status transitions and the delivery verdict."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Optional

# -- message status (`obx_mensagens.status`) -------------------------------------------------------------------------
STATUS_RETIDO = "retido"              # the destination's switch is OFF for this (org, destino, operacao): held, never sent
STATUS_PENDENTE = "pendente"          # waiting for the drain
STATUS_ENTREGUE = "entregue"          # the destination accepted it (terminal)
STATUS_FALHOU = "falhou"              # the last attempt failed transiently; `proxima_tentativa_em` says when the next one runs
STATUS_MORTA = "morta"                # dead letter: a definitive refusal, an unknown outcome, or attempts exhausted (needs a human)
STATUS_NAO_SUPORTADO = "nao_suportado"  # the destination cannot do this operation (terminal; the consumer opens a demand)
STATUSES = (STATUS_RETIDO, STATUS_PENDENTE, STATUS_ENTREGUE, STATUS_FALHOU, STATUS_MORTA, STATUS_NAO_SUPORTADO)
INITIAL_STATUSES = (STATUS_RETIDO, STATUS_PENDENTE, STATUS_NAO_SUPORTADO)
#: statuses the drain picks up (when due)
DRAINABLE = (STATUS_PENDENTE, STATUS_FALHOU)

#: legal `de -> para` moves; anything else is refused by the RPC and the Fake alike
TRANSITIONS: Mapping[str, tuple[str, ...]] = {
    STATUS_RETIDO: (STATUS_PENDENTE,),
    STATUS_PENDENTE: (STATUS_RETIDO, STATUS_ENTREGUE, STATUS_FALHOU, STATUS_MORTA, STATUS_NAO_SUPORTADO),
    STATUS_FALHOU: (STATUS_RETIDO, STATUS_ENTREGUE, STATUS_FALHOU, STATUS_MORTA, STATUS_NAO_SUPORTADO),
    STATUS_MORTA: (STATUS_PENDENTE,),
    STATUS_ENTREGUE: (),
    STATUS_NAO_SUPORTADO: (),
}

# -- events (`obx_events.evento`, append-only) -----------------------------------------------------------------------
EVENT_ENFILEIRADA = "enfileirada"
EVENT_RETIDA = "retida"
EVENT_LIBERADA = "liberada"
EVENT_TENTATIVA = "tentativa"
EVENT_ENTREGUE = "entregue"
EVENT_FALHOU = "falhou"
EVENT_MORTA = "morta"
EVENT_NAO_SUPORTADA = "nao_suportada"
EVENT_REENFILEIRADA = "reenfileirada"
EVENT_DEMANDA_CRIADA = "demanda_criada"
EVENT_DEMANDA_FALHOU = "demanda_falhou"
EVENT_KINDS = (
    EVENT_ENFILEIRADA, EVENT_RETIDA, EVENT_LIBERADA, EVENT_TENTATIVA, EVENT_ENTREGUE, EVENT_FALHOU, EVENT_MORTA,
    EVENT_NAO_SUPORTADA, EVENT_REENFILEIRADA, EVENT_DEMANDA_CRIADA, EVENT_DEMANDA_FALHOU,
)

# -- delivery verdicts a handler returns -----------------------------------------------------------------------------
RESULTADO_ENTREGUE = "entregue"
RESULTADO_TRANSITORIO = "transitorio"      # safe to retry (throttle, timeout on an idempotent call, 5xx on a read)
RESULTADO_DEFINITIVO = "definitivo"        # retrying cannot help (validation, permission, not found, not configured)
RESULTADO_INCERTO = "incerto"              # a NON-idempotent write whose outcome is unknown: never blindly retried (canon §5)
RESULTADO_NAO_SUPORTADO = "nao_suportado"  # the destination has no way to do this
RESULTADOS = (RESULTADO_ENTREGUE, RESULTADO_TRANSITORIO, RESULTADO_DEFINITIVO, RESULTADO_INCERTO, RESULTADO_NAO_SUPORTADO)


@dataclass(frozen=True)
class DeliveryResult:
    """What a `DeliveryHandler` says about ONE attempt. `resposta` is stored on the message (the destination's ids, e.g. the
    Vista client code); `erro` must already be redacted; `retry_after_s` is the vendor's own `Retry-After` (transient only)."""

    resultado: str
    resposta: Optional[Mapping[str, Any]] = None
    erro: Optional[str] = None
    retry_after_s: Optional[float] = None

    def __post_init__(self) -> None:
        if self.resultado not in RESULTADOS:
            raise ValueError(f"DeliveryResult.resultado must be one of {RESULTADOS}, got {self.resultado!r}")

    @classmethod
    def entregue(cls, resposta: Optional[Mapping[str, Any]] = None) -> "DeliveryResult":
        return cls(RESULTADO_ENTREGUE, resposta=resposta)

    @classmethod
    def transitorio(cls, erro: str, *, retry_after_s: Optional[float] = None) -> "DeliveryResult":
        return cls(RESULTADO_TRANSITORIO, erro=erro, retry_after_s=retry_after_s)

    @classmethod
    def definitivo(cls, erro: str, resposta: Optional[Mapping[str, Any]] = None) -> "DeliveryResult":
        return cls(RESULTADO_DEFINITIVO, resposta=resposta, erro=erro)

    @classmethod
    def incerto(cls, erro: str, resposta: Optional[Mapping[str, Any]] = None) -> "DeliveryResult":
        return cls(RESULTADO_INCERTO, resposta=resposta, erro=erro)

    @classmethod
    def nao_suportado(cls, erro: str = "operação não suportada pelo destino") -> "DeliveryResult":
        return cls(RESULTADO_NAO_SUPORTADO, erro=erro)


@dataclass(frozen=True)
class Mensagem:
    """One outbox message as the service and the handlers see it (a row of `obx_mensagens`)."""

    id: str
    org_id: str
    destino: str
    operacao: str
    payload: Mapping[str, Any]
    idem_key: str
    motivo: str
    autor: str
    status: str
    tentativas: int = 0
    origem_evento_ref: Optional[str] = None
    proxima_tentativa_em: Optional[str] = None
    ultimo_erro: Optional[str] = None
    resposta: Optional[Mapping[str, Any]] = None
    created_at: Optional[str] = None
    extra: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_row(cls, row: Mapping[str, Any]) -> "Mensagem":
        known = {f for f in cls.__dataclass_fields__ if f != "extra"}
        return cls(
            id=str(row["id"]), org_id=str(row["org_id"]), destino=row["destino"], operacao=row["operacao"],
            payload=dict(row.get("payload") or {}), idem_key=row["idem_key"], motivo=row["motivo"], autor=row["autor"],
            status=row["status"], tentativas=int(row.get("tentativas") or 0), origem_evento_ref=row.get("origem_evento_ref"),
            proxima_tentativa_em=_iso(row.get("proxima_tentativa_em")), ultimo_erro=row.get("ultimo_erro"),
            resposta=row.get("resposta"), created_at=_iso(row.get("created_at")),
            extra={k: v for k, v in row.items() if k not in known},
        )


def _iso(value: Any) -> Optional[str]:
    return None if value is None else str(value)


__all__ = [
    "DRAINABLE", "DeliveryResult", "EVENT_DEMANDA_CRIADA", "EVENT_DEMANDA_FALHOU", "EVENT_ENFILEIRADA", "EVENT_ENTREGUE",
    "EVENT_FALHOU", "EVENT_KINDS", "EVENT_LIBERADA", "EVENT_MORTA", "EVENT_NAO_SUPORTADA", "EVENT_REENFILEIRADA", "EVENT_RETIDA",
    "EVENT_TENTATIVA", "INITIAL_STATUSES", "Mensagem", "RESULTADOS", "RESULTADO_DEFINITIVO", "RESULTADO_ENTREGUE",
    "RESULTADO_INCERTO", "RESULTADO_NAO_SUPORTADO", "RESULTADO_TRANSITORIO", "STATUSES", "STATUS_ENTREGUE", "STATUS_FALHOU",
    "STATUS_MORTA", "STATUS_NAO_SUPORTADO", "STATUS_PENDENTE", "STATUS_RETIDO", "TRANSITIONS",
]
