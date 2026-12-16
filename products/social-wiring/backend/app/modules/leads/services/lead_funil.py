"""The lead's INTENTION and its stages (owner decision 2026-12-16: one person, many leads; each lead is one contact with an intention).

A person is ONE `clientes` row (CPF, documents, certidões); buyer and seller are roles in a sale, never separate records. A LEAD is each
time the person reached us: it points to the person (`leads.cliente_id`, migration 433), keeps its origin, and carries an intention with
its own stages:

* ``comprar``: chegou -> qualificado -> visita -> proposta -> negociacao -> fechado | perdido
* ``vender``:  chegou -> perfil_coletado -> documentos -> fotos -> anunciado -> vendido | desistiu

State + history use the seed transition log (EOA block E1, `KB § PATTERNS/backend/transition-log.md`): the state column
`leads.funil` holds ``"<intencao>:<estagio>"`` (one CHECK-ed column, so an intention switch and its stage reset are ONE compare-and-set);
`leads.intencao` / `leads.estagio` are generated from it for reads and reports. Every move appends one immutable, intent-named event to
`lead_funil_events` in the same transaction (`lead_funil_transition`). A lead older than the log gets a synthetic
`imported_initial_state` (dated by `leads.created_at`) on its first move, so the dated history starts at the cutover, honestly.

Metrics enabled: leads by intention and stage per origin and period; time between stages (event diffs); conversion comprar->fechado and
vender->vendido; why/when leads were lost (`perdido`/`desistiu`); intention switches.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Callable, Optional

from noctusai_lib.domain.transition_log import TransitionLog, TransitionLogConfig, TransitionOutcome

SCHEMA = "social_wiring"
#: == the config marker of migration 433 (`test_lead_funil_migration` pins it).
LOG = TransitionLogConfig(schema=SCHEMA, aggregate="lead_funil", state_table="leads", state_column="funil")

INTENCOES: tuple[str, ...] = ("comprar", "vender")
# noc-allow: stage-list — the lead INTENTION lifecycle (owner 2026-12-16), enforced by the CHECK leads_funil_valido of migration 433; not a pipeline_stages board
ESTAGIOS: dict[str, tuple[str, ...]] = {
    "comprar": ("chegou", "qualificado", "visita", "proposta", "negociacao", "fechado", "perdido"),
    "vender": ("chegou", "perfil_coletado", "documentos", "fotos", "anunciado", "vendido", "desistiu"),
}
TERMINAIS: dict[str, tuple[str, ...]] = {"comprar": ("fechado", "perdido"), "vender": ("vendido", "desistiu")}
INICIAL = "chegou"
PADRAO = "comprar:chegou"

#: The event of reaching a stage moving FORWARD (named for the business fact, past tense). Going back is `estagio_corrigido`.
EVENTO_AO_CHEGAR: dict[tuple[str, str], str] = {
    ("comprar", "qualificado"): "lead_qualificado",
    ("comprar", "visita"): "visita_registrada",
    ("comprar", "proposta"): "proposta_do_lead_registrada",
    ("comprar", "negociacao"): "negociacao_iniciada",
    ("comprar", "fechado"): "compra_fechada",
    ("comprar", "perdido"): "lead_perdido",
    ("vender", "perfil_coletado"): "perfil_do_imovel_coletado",
    ("vender", "documentos"): "documentos_do_vendedor_recebidos",
    ("vender", "fotos"): "fotos_do_imovel_recebidas",
    ("vender", "anunciado"): "imovel_anunciado",
    ("vender", "vendido"): "imovel_vendido",
    ("vender", "desistiu"): "vendedor_desistiu",
}
EVENTO_CORRIGIDO = "estagio_corrigido"
EVENTO_INTENCAO = "intencao_alterada"

ROTULOS: dict[str, str] = {
    "comprar": "Comprar", "vender": "Vender",
    "chegou": "Chegou", "qualificado": "Qualificado", "visita": "Visita", "proposta": "Proposta", "negociacao": "Negociação",
    "fechado": "Fechado", "perdido": "Perdido", "perfil_coletado": "Perfil coletado", "documentos": "Documentos", "fotos": "Fotos",
    "anunciado": "Anunciado", "vendido": "Vendido", "desistiu": "Desistiu",
}


def valor(intencao: str, estagio: str) -> str:
    return f"{intencao}:{estagio}"


#: Every value `leads.funil` may hold (the migration's CHECK is rendered from this list).
FUNIL_VALORES: tuple[str, ...] = tuple(valor(i, e) for i in INTENCOES for e in ESTAGIOS[i])


def separar(funil: Optional[str]) -> tuple[str, str]:
    """``"vender:fotos"`` -> ``("vender", "fotos")``. A missing value is the column default."""
    intencao, _, estagio = (funil or PADRAO).partition(":")
    return intencao, estagio


def check_sql() -> str:
    """The `leads_funil_valido` CHECK body (one source: this module)."""
    return "funil IN (" + ", ".join(f"'{v}'" for v in FUNIL_VALORES) + ")"


class FunilRecusado(Exception):
    """A move the rules refuse. `codigo` is the stable API code; `atual` the stage found (for a stale screen)."""

    def __init__(self, codigo: str, atual: Optional[str] = None) -> None:
        super().__init__(codigo)
        self.codigo, self.atual = codigo, atual


@dataclass(frozen=True)
class Ator:
    id: Optional[str]
    kind: str = "user"


def _resultado(out: TransitionOutcome) -> dict[str, Any]:
    if out.status in ("ok", "replayed"):
        return dict(out.event or {})
    if out.code == "stale_state":
        raise FunilRecusado("estagio_mudou", out.current_state)
    if out.code == "not_found":
        raise FunilRecusado("lead_nao_encontrado")
    raise FunilRecusado(out.code or "recusado")


def mudar_estagio(log: TransitionLog, org_id: str, lead_id: str, *, atual: str, para: str, ator: Ator,
                  event_id: Optional[str] = None, correlation_id: Optional[str] = None,
                  data: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Move the lead to stage `para` of its CURRENT intention. `atual` is the funil the screen saw (compare-and-set: a stale
    screen gets `estagio_mudou`). Forward = the stage's own event; backward = `estagio_corrigido`."""
    intencao, estagio = separar(atual)
    etapas = ESTAGIOS.get(intencao)
    if etapas is None or estagio not in etapas:
        raise FunilRecusado("estagio_invalido", atual)
    if para not in etapas:
        raise FunilRecusado("estagio_de_outra_intencao", atual)
    if para == estagio:
        raise FunilRecusado("mesmo_estagio", atual)
    avancou = etapas.index(para) > etapas.index(estagio) or para in TERMINAIS[intencao]
    tipo = EVENTO_AO_CHEGAR[(intencao, para)] if avancou and (intencao, para) in EVENTO_AO_CHEGAR else EVENTO_CORRIGIDO
    out = log.transition(org_id, lead_id, from_state=atual, to_state=valor(intencao, para), event_type=tipo,
                         data={"intencao": intencao, "de": estagio, "para": para, **(data or {})},
                         actor_id=ator.id, actor_kind=ator.kind, event_id=event_id, correlation_id=correlation_id)
    return _resultado(out)


def mudar_intencao(log: TransitionLog, org_id: str, lead_id: str, *, atual: str, para_intencao: str, ator: Ator,
                   event_id: Optional[str] = None) -> dict[str, Any]:
    """Switch the lead's intention (a buyer who turns out to be selling, or the reverse): the lead restarts at `chegou` of the new
    intention, in ONE event `intencao_alterada` that keeps the stage it left."""
    if para_intencao not in INTENCOES:
        raise FunilRecusado("intencao_invalida", atual)
    intencao, estagio = separar(atual)
    if intencao == para_intencao:
        raise FunilRecusado("mesma_intencao", atual)
    out = log.transition(org_id, lead_id, from_state=atual, to_state=valor(para_intencao, INICIAL), event_type=EVENTO_INTENCAO,
                         data={"de_intencao": intencao, "de_estagio": estagio, "para_intencao": para_intencao},
                         actor_id=ator.id, actor_kind=ator.kind, event_id=event_id)
    return _resultado(out)


def registrar_venda_fechada(log: TransitionLog, org_id: str, *, venda_ref: str, ler_funil: Callable[[str], Optional[str]],
                            lead_comprador_id: Optional[str], lead_vendedor_id: Optional[str], ator: Ator) -> dict[str, str]:
    """A sale closed: the buyer's lead goes to `comprar:fechado`, the seller's lead (when the imóvel came from one) to
    `vender:vendido`. Idempotent per `venda_ref` (each event id derives from it, so a retry replays). Each lead is its own
    transaction (two entities); a lead already there is reported `ja_estava`, a lead of the other intention `intencao_incompativel`.
    Returns {lead_id: "ok" | "ja_estava" | "intencao_incompativel" | "nao_encontrado"}. The processos wiring calls this later."""
    out: dict[str, str] = {}
    base = uuid.uuid5(uuid.NAMESPACE_URL, f"noctus:sw:venda:{venda_ref}")
    for lead_id, intencao, alvo in ((lead_comprador_id, "comprar", "fechado"), (lead_vendedor_id, "vender", "vendido")):
        if not lead_id:
            continue
        atual = ler_funil(lead_id)
        if atual is None:
            out[lead_id] = "nao_encontrado"
            continue
        i, e = separar(atual)
        if i != intencao:
            out[lead_id] = "intencao_incompativel"
            continue
        if e == alvo:
            out[lead_id] = "ja_estava"
            continue
        mudar_estagio(log, org_id, lead_id, atual=atual, para=alvo, ator=ator, event_id=str(uuid.uuid5(base, lead_id)),
                      correlation_id=str(base), data={"venda_ref": venda_ref})
        out[lead_id] = "ok"
    return out


def historico(log: TransitionLog, org_id: str, lead_id: str) -> list[dict[str, Any]]:
    """The lead's dated history, oldest first: {em, evento, intencao, estagio, de_intencao, de_estagio, ator_kind}."""
    linhas: list[dict[str, Any]] = []
    for ev in log.history(org_id, lead_id):
        para_i, para_e = separar(ev.get("to_state"))
        de_i, de_e = separar(ev.get("from_state")) if ev.get("from_state") else (None, None)
        linhas.append({
            "em": ev.get("occurred_at"), "evento": ev.get("event_type"), "intencao": para_i, "estagio": para_e,
            "de_intencao": de_i, "de_estagio": de_e, "ator_kind": ev.get("actor_kind"),
        })
    return linhas


__all__ = [
    "Ator", "ESTAGIOS", "EVENTO_AO_CHEGAR", "EVENTO_CORRIGIDO", "EVENTO_INTENCAO", "FUNIL_VALORES", "FunilRecusado", "INICIAL",
    "INTENCOES", "LOG", "PADRAO", "ROTULOS", "TERMINAIS", "check_sql", "historico", "mudar_estagio", "mudar_intencao",
    "registrar_venda_fechada", "separar", "valor",
]
