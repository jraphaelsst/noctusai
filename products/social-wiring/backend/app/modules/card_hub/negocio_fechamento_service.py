"""When a deal is CLOSED, and its distrato — the service half of migration `negocio_fechamento`.

The owner's rule: a deal is closed when its purchase contract is SIGNED and its sinal is confirmed PAID — derived from two
facts, never a pipeline move. Every fact is an immutable row of `atendimento_negocio_eventos`; the closure, its reversal
and the distrato's money are computed by the migration's SQL functions IN THE SAME TRANSACTION as the fact (the contract
signature is recorded by a trigger on `atendimento_contratos`, whatever path signed it). This module only:

* validates the input and names what is wrong (400, pt-BR) before any write;
* calls the function with named arguments, the actor being the logged-in user;
* turns each refusal the SQL raises (`negocio:<codigo>`) into its named pt-BR error (`MENSAGENS`);
* shapes the metrics read (`fechamentos`).

The distrato's money (who keeps the sinal, the multa) is NEVER taken from the caller: the SQL computes it from the standing
confirmations. `negocio_estado` carries `distrato_previa` so the screen shows the server's numbers before confirming.
"""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Optional
from uuid import UUID

from noctusai_lib.primitives.exceptions import ConflictError, NotFoundError, ValidationError_
from postgrest.exceptions import APIError

from app.modules.card_hub import services as card_svc

TABLE_EVENTOS = "atendimento_negocio_eventos"
RPC_ESTADO = "negocio_estado"
RPC_CONFIRMAR = "negocio_sinal_confirmar"
RPC_ESTORNAR = "negocio_sinal_estornar"
RPC_DISTRATAR = "negocio_distratar"
RPC_FECHAMENTOS = "negocios_fechamentos"

PARTE_COMPRADOR = "comprador"
PARTE_VENDEDOR = "vendedor"
PARTES = (PARTE_COMPRADOR, PARTE_VENDEDOR)

#: Every refusal the migration's functions raise -> (kind, pt-BR message, field). kind: 400 | 404 | 409.
MENSAGENS: dict[str, tuple[int, str, Optional[str]]] = {
    "parcela_inexistente": (404, "Parcela", None),
    "parcela_nao_e_sinal": (400, "só uma parcela de sinal tem o pagamento confirmado aqui", "parcela_id"),
    "valor_invalido": (400, "o valor pago deve ser maior que zero", "valor"),
    "comprovante_inexistente": (400, "o comprovante deve ser um documento deste atendimento", "comprovante_documento_id"),
    "sinal_ja_confirmado": (409, "o pagamento deste sinal já está confirmado — estorne a confirmação antes de registrar outra",
                            None),
    "distratado": (409, "este negócio foi distratado — não aceita mais confirmações, estornos nem outro distrato", None),
    "confirmacao_inexistente": (404, "Confirmação de pagamento", None),
    "ja_estornado": (409, "esta confirmação de pagamento já foi estornada", None),
    "motivo_obrigatorio": (400, "informe o motivo do estorno", "motivo"),
    "parte_invalida": (400, "informe quem desistiu do negócio: comprador ou vendedor", "parte_desistente"),
    "nao_fechado": (409, "só um negócio fechado (contrato assinado e sinal pago) pode ser distratado", None),
}

_CODIGO = re.compile(r"negocio:([a-z_]+)")


def _traduzir(exc: APIError) -> Exception:
    """The named error for a `negocio:<codigo>` refusal; any other database error is re-raised as is (never hidden)."""
    texto = " ".join(str(x) for x in (getattr(exc, "message", None), exc) if x)
    m = _CODIGO.search(texto)
    if not m or m.group(1) not in MENSAGENS:
        return exc
    tipo, mensagem, campo = MENSAGENS[m.group(1)]
    if tipo == 404:
        return NotFoundError(mensagem, feminino=True)
    if tipo == 409:
        return ConflictError(mensagem, resource=TABLE_EVENTOS)
    return ValidationError_(mensagem, field=campo)


def _rpc(client: Any, nome: str, params: dict) -> Any:
    try:
        return client.rpc(nome, params).execute().data
    except APIError as exc:
        traduzido = _traduzir(exc)
        if traduzido is exc:
            raise
        raise traduzido from exc


def _atendimento(client: Any, org_id: UUID, cliente_id: UUID) -> str:
    return str(card_svc.resolve_atendimento_id(client, org_id, cliente_id))


def _str(v: Any) -> Optional[str]:
    return None if v is None else str(v)


def estado(client: Any, org_id: UUID, cliente_id: UUID) -> dict:
    aid = _atendimento(client, org_id, cliente_id)
    return _rpc(client, RPC_ESTADO, {"p_org": str(org_id), "p_atendimento": aid})


def _valor(valor: Any) -> Optional[str]:
    if valor is None or valor == "":
        return None
    try:
        d = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        raise ValidationError_("o valor pago deve ser um número", field="valor") from None
    if not d.is_finite() or d <= 0:
        raise ValidationError_("o valor pago deve ser maior que zero", field="valor")
    return str(d)


def confirmar_sinal(
    client: Any, org_id: UUID, cliente_id: UUID, *, parcela_id: UUID, valor: Any, pago_em: Optional[date],
    comprovante_documento_id: Optional[UUID], usuario_id: Any,
) -> dict:
    """Record that a sinal parcela was paid. Amount and date default (in the SQL) to the parcela's value and today."""
    valor_txt = _valor(valor)
    if pago_em is not None and pago_em > date.today():
        raise ValidationError_("a data do pagamento não pode estar no futuro", field="pago_em")
    aid = _atendimento(client, org_id, cliente_id)
    return _rpc(client, RPC_CONFIRMAR, {
        "p_org": str(org_id), "p_atendimento": aid, "p_parcela": str(parcela_id), "p_valor": valor_txt,
        "p_pago_em": pago_em.isoformat() if pago_em else None, "p_comprovante": _str(comprovante_documento_id),
        "p_por": _str(usuario_id),
    })


def estornar_sinal(
    client: Any, org_id: UUID, cliente_id: UUID, evento_id: UUID, *, motivo: Optional[str], usuario_id: Any,
) -> dict:
    """Revert ONE confirmation by a new estorno fact (the confirmation itself is never edited). A closed deal that no
    longer meets the rule gets a `negocio_fechamento_revertido` in the same transaction."""
    motivo = (motivo or "").strip()
    if not motivo:
        raise ValidationError_("informe o motivo do estorno", field="motivo")
    aid = _atendimento(client, org_id, cliente_id)
    return _rpc(client, RPC_ESTORNAR, {
        "p_org": str(org_id), "p_atendimento": aid, "p_evento": str(evento_id), "p_motivo": motivo,
        "p_por": _str(usuario_id),
    })


def distratar(
    client: Any, org_id: UUID, cliente_id: UUID, *, parte_desistente: Optional[str], motivo: Optional[str], usuario_id: Any,
) -> dict:
    """Cancel a CLOSED deal. Only who gave up travels; the money is the SQL's: comprador -> loses the sinal (retained),
    vendedor -> returns it and pays a multa equal to it."""
    parte = (parte_desistente or "").strip().lower()
    if parte not in PARTES:
        raise ValidationError_(MENSAGENS["parte_invalida"][1], field="parte_desistente")
    aid = _atendimento(client, org_id, cliente_id)
    return _rpc(client, RPC_DISTRATAR, {
        "p_org": str(org_id), "p_atendimento": aid, "p_parte": parte, "p_motivo": (motivo or "").strip() or None,
        "p_por": _str(usuario_id),
    })


def parcela_tem_pagamento(client: Any, org_id: UUID, parcela_id: UUID) -> bool:
    """A payment fact (confirmation or estorno) names this parcela — it must not vanish from under that history."""
    rows = (
        card_svc._t(client, TABLE_EVENTOS).select("id").eq("org_id", str(org_id)).eq("parcela_id", str(parcela_id))
        .limit(1).execute().data
    )
    return bool(rows)


def fechamentos(client: Any, org_id: UUID, *, de: Optional[date] = None, ate: Optional[date] = None) -> dict:
    """The metrics panel: closures and distratos that happened in [de, ate] (inclusive), one row per event, plus totals
    counted PER DEAL (a deal reverted and closed again in the period is one deal; its value is its latest closure's)."""
    if de and ate and ate < de:
        raise ValidationError_("o fim do período deve ser igual ou posterior ao início", field="ate")
    linhas = _rpc(client, RPC_FECHAMENTOS, {
        "p_org": str(org_id), "p_de": de.isoformat() if de else None, "p_ate": ate.isoformat() if ate else None,
    }) or []
    fech = [r for r in linhas if r.get("evento") == "fechamento"]
    dist = [r for r in linhas if r.get("evento") == "distrato"]
    ultimo: dict[str, dict] = {}
    for r in fech:  # rows come ordered by date: the last one per deal wins
        ultimo[str(r["atendimento_id"])] = r
    valor = sum((Decimal(str(r.get("valor") or 0)) for r in ultimo.values()), Decimal(0))
    return {
        "periodo": {"de": de.isoformat() if de else None, "ate": ate.isoformat() if ate else None},
        "fechamentos": fech,
        "distratos": dist,
        "totais": {
            "negocios_fechados": len(ultimo),
            "fechados_atualmente": sum(1 for r in ultimo.values() if r.get("fechado_atual")),
            "distratos": len({str(r["atendimento_id"]) for r in dist}),
            "valor_fechado": float(valor) if valor != valor.to_integral() else int(valor),
        },
    }


__all__ = [
    "MENSAGENS", "PARTES", "RPC_CONFIRMAR", "RPC_DISTRATAR", "RPC_ESTADO", "RPC_ESTORNAR", "RPC_FECHAMENTOS",
    "TABLE_EVENTOS", "confirmar_sinal", "distratar", "estado", "estornar_sinal", "fechamentos", "parcela_tem_pagamento",
]
