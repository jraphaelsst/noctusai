"""Certidões the office already holds for a CPF/CNPJ — the Certidões page's
"emitir de novo?" confirmation (owner, 2026-12-24).

The lead card skips, on "Emitir todas", what is still in date or being emitted
(`card_hub.certidoes_partes_service._vigente_ou_em_andamento`). The standalone
page had no such check, so emitting twice for the same person bought every
certidão twice. The owner does NOT want a block: the office re-emits valid
certidões on purpose to renew the deadline. So the page asks first, listing
what is already held, and the operator picks "emitir só as que faltam" or
"emitir todas de novo".

The validity rule is the card's (one rule): `certidao_pcen.esta_vencida` with
the contract policy's `certidao_max_dias`, the Receita PCEN 2ª via judged by its
printed validity. A two-step TJSP pedido still waiting at the court counts as
held too: a second pedido is billed and does not make the first one arrive
sooner (`pedido_estado.pedido_em_aberto`).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional
from uuid import UUID

from noctusai_lib.integrations.documents.cpf import only_digits

from app.modules.card_hub.contrato_gerador import certidao_pcen
from app.modules.card_hub.contrato_gerador.politica import POLITICA_PADRAO
from app.modules.certidoes.pedido_estado import e_tipo_com_pedido, pedido_em_aberto
from app.modules.certidoes.registry import CONFIG_BY_TIPO

CONSULTAS = "certidao_consultas"
RESULTADOS = "certidao_resultados"

SITUACAO_VALIDA = "valida"
SITUACAO_EM_EMISSAO = "em_emissao"
SITUACAO_PEDIDO_EM_ABERTO = "pedido_em_aberto"

_LENDO = ("processando", "na_fila")
#: Bounds the read: one person's certidões across every consulta of the org.
_LIMITE_RESULTADOS = 1000


def _data(valor: Any) -> Optional[date]:
    if not valor:
        return None
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        return None


def _variantes(tipo_documento: str, documento: str) -> list[str]:
    """How the same document may sit in `certidao_consultas.documento`: the
    page stores what was typed (digits or masked), the card stores digits."""
    digitos = only_digits(documento or "")
    out = {documento.strip(), digitos}
    if tipo_documento == "cpf" and len(digitos) == 11:
        out.add(f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}")
    if tipo_documento == "cnpj" and len(digitos) == 14:
        out.add(f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/{digitos[8:12]}-{digitos[12:]}")
    return [v for v in out if v]


def situacao(row: dict, hoje: date, max_dias: int) -> Optional[dict]:
    """`{situacao, emitida_em, vence_em}` when this resultado is worth NOT
    paying for again, else None."""
    if e_tipo_com_pedido(row.get("tipo")) and pedido_em_aberto(row):
        return {"situacao": SITUACAO_PEDIDO_EM_ABERTO, "emitida_em": None, "vence_em": None,
                "pedido_data": row.get("pedido_data")}
    status = row.get("status")
    if status in _LENDO:
        return {"situacao": SITUACAO_EM_EMISSAO, "emitida_em": None, "vence_em": None}
    if status != "sucesso":
        return None
    emitida = _data(row.get("emitida_em"))
    validade = _data(row.get("validade_ate"))
    excecao = certidao_pcen.excecao_aplica(
        resultado=row.get("resultado"),
        segunda_via=certidao_pcen.e_segunda_via(row.get("api_response")),
        validade_ate=validade,
    )
    if certidao_pcen.esta_vencida(
        emitida_em=emitida, validade_ate=validade, referencia=hoje, max_dias=max_dias, excecao=excecao,
    ):
        return None
    if excecao:
        vence = validade
    elif emitida is not None:
        vence = emitida + timedelta(days=max_dias)
    else:
        # A success with no emission date cannot be aged: never call it valid.
        return None
    return {"situacao": SITUACAO_VALIDA, "emitida_em": emitida.isoformat() if emitida else None,
            "vence_em": vence.isoformat() if vence else None}


_PESO = {SITUACAO_EM_EMISSAO: 3, SITUACAO_PEDIDO_EM_ABERTO: 2, SITUACAO_VALIDA: 1}


def ja_validas(
    db: Any, org_id: UUID | str, tipo_documento: str, documento: str, tipos: list[str],
    *, hoje: Optional[date] = None,
) -> list[dict]:
    """One entry per tipo of `tipos` this document already holds (valid, being
    emitted, or a court pedido waiting), in `tipos` order."""
    if not tipos:
        return []
    variantes = _variantes(tipo_documento, documento)
    if not variantes:
        return []
    consultas = (
        db.table(CONSULTAS).select("id")
        .eq("org_id", str(org_id)).eq("tipo_documento", tipo_documento)
        .in_("documento", variantes)
        .limit(_LIMITE_RESULTADOS).execute()
    ).data or []
    ids = [c["id"] for c in consultas if c.get("id")]
    if not ids:
        return []
    rows = (
        db.table(RESULTADOS).select("*")
        .eq("org_id", str(org_id)).in_("consulta_id", ids).in_("tipo", list(tipos))
        .limit(_LIMITE_RESULTADOS).execute()
    ).data or []
    referencia = hoje or date.today()
    limite = POLITICA_PADRAO.certidao_max_dias
    melhor: dict[str, dict] = {}
    for r in rows:
        s = situacao(r, referencia, limite)
        if s is None:
            continue
        atual = melhor.get(r["tipo"])
        chave = (_PESO[s["situacao"]], s.get("vence_em") or "")
        if atual is None or chave > (_PESO[atual["situacao"]], atual.get("vence_em") or ""):
            melhor[r["tipo"]] = s
    return [
        {"tipo": t, "nome": (CONFIG_BY_TIPO.get(t) or {}).get("nome", t), **melhor[t]}
        for t in tipos if t in melhor
    ]
