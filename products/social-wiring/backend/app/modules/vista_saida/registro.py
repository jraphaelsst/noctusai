"""The facts of the outbound leg: the per-org switch, the captured changes and the append-only log of what people decided.

Tables (migration 429, service-role only):
  vista_saida_config     one row per org: the ONE switch. A missing row is `desligada`.
  vista_saida_mudancas   a captured change waiting to become a message (trigger on `clientes`, or a lead typed by hand). When it is
                         processed the old values are erased and `resultado` says what became of it -- including why nothing was sent.
  vista_saida_eventos    append-only facts: switch changes, divergences opened and decided, links created. Field NAMES, never values.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Iterable, Optional
from uuid import uuid4

from noctusai_lib.domain.fact_log import FactLogConfig, SubjectColumn
from noctusai_lib.domain.outbox import OutboxConfig, build_outbox_store
from noctusai_lib.domain.outbox.store import T_MENSAGENS, OutboxStore

logger = logging.getLogger(__name__)

SCHEMA = "social_wiring"
T_CONFIG = "vista_saida_config"
T_MUDANCAS = "vista_saida_mudancas"
T_EVENTOS = "vista_saida_eventos"

DESLIGADA, SIMULACAO, LIGADA = "desligada", "simulacao", "ligada"
MODOS = (DESLIGADA, SIMULACAO, LIGADA)

#: A simulated message goes to its OWN destination, whose switch is always off: it is recorded and can never be released or drained,
#: so turning the real sending on later does not send what was only simulated.
DESTINO_SIMULACAO = "vista_simulacao"
OUTBOX_CFG = OutboxConfig(schema=SCHEMA)

TIPO_CLIENTE, TIPO_LEAD = "cliente", "lead"
#: what became of a captured change (the CHECK of migration 429). Everything but the first two means "nothing was queued".
RESULTADOS = (
    "enfileirada", "simulada", "sem_mudanca", "veio_do_vista", "origem_desconhecida", "campo_vazio", "valor_nao_enviavel", "sem_vinculo",
    "sem_canal", "canal_alimenta_vista", "sem_nome", "sem_contato", "registro_removido", "envio_mudou",
)

EV_MODO = "modo_alterado"
EV_DIVERGENCIA = "divergencia_aberta"
EV_DECISAO = "divergencia_decidida"
EV_REENVIO = "reenvio_pedido"
EV_VINCULO = "vinculo_criado"
EV_VINCULO_CONFLITO = "vinculo_em_conflito"
#: `vista_saida_eventos` is a seed APPEND-ONLY FACT LOG. Migration 429 embeds the render of this config + `EVENTOS_COLUMNS`
#: (`tests/modules/vista_saida/test_migration.py` fails on drift). Erasure: `vista_saida_eventos_erase_subject(org, {cliente_id}, reason)`.
EVENTOS_LOG = FactLogConfig(
    schema=SCHEMA, table=T_EVENTOS, subject=(SubjectColumn("cliente_id"), SubjectColumn("lead_id")),
    probe_row=(("tipo", "'modo_alterado'"),),
)
EVENTOS_COLUMNS: tuple[str, ...] = (
    "tipo text NOT NULL CHECK (tipo IN ("
    "'modo_alterado', 'divergencia_aberta', 'divergencia_decidida', 'reenvio_pedido', 'vinculo_criado', 'vinculo_em_conflito'))",
    "cliente_id uuid",
    "lead_id uuid",
    "mensagem_id uuid",
    "ator_id uuid",
    "modo_de text CHECK (modo_de IS NULL OR modo_de IN ('desligada', 'simulacao', 'ligada'))",
    "modo_para text CHECK (modo_para IS NULL OR modo_para IN ('desligada', 'simulacao', 'ligada'))",
    "escolha text CHECK (escolha IS NULL OR escolha IN ('enviar_nosso', 'manter_vista'))",
    "campos text[] NOT NULL DEFAULT '{}'",
    "ocorrido_em timestamptz NOT NULL DEFAULT now()",
)


def agora() -> str:
    return datetime.now(timezone.utc).isoformat()


# ─── the switch ──────────────────────────────────────────────────────────


def ler_config(client: Any, org_id: Any) -> dict[str, Any]:
    rows = client.table(T_CONFIG).select("modo, updated_at, updated_by").eq("org_id", str(org_id)).limit(1).execute().data or []
    return {"modo": DESLIGADA, "updated_at": None, "updated_by": None, **(rows[0] if rows else {})}


def ler_modo(client: Any, org_id: Any) -> str:
    return str(ler_config(client, org_id)["modo"])


def orgs_ativas(client: Any) -> dict[str, str]:
    """`{org_id: modo}` of every org whose switch is not `desligada` (the worker's first and usually only question)."""
    rows = client.table(T_CONFIG).select("org_id, modo").in_("modo", [SIMULACAO, LIGADA]).limit(1000).execute().data or []
    return {str(r["org_id"]): str(r["modo"]) for r in rows}


def gravar_modo(client: Any, org_id: Any, modo: str, ator_id: Optional[str]) -> str:
    """Set the switch; returns the previous state. Records the change. Never touches `vista_divergencias_config`."""
    if modo not in MODOS:
        raise ValueError(f"modo must be one of {MODOS}")
    anterior = ler_modo(client, org_id)
    if anterior == modo:
        return anterior
    client.table(T_CONFIG).upsert(
        {"org_id": str(org_id), "modo": modo, "updated_by": ator_id, "updated_at": agora()}, on_conflict="org_id").execute()
    registrar_evento(client, org_id, EV_MODO, ator_id=ator_id, modo_de=anterior, modo_para=modo)
    return anterior


# ─── facts ───────────────────────────────────────────────────────────────


def registrar_evento(
    client: Any, org_id: Any, tipo: str, *, cliente_id: Any = None, lead_id: Any = None, mensagem_id: Any = None, ator_id: Any = None,
    modo_de: Optional[str] = None, modo_para: Optional[str] = None, escolha: Optional[str] = None, campos: Iterable[str] = (),
) -> None:
    client.table(T_EVENTOS).insert({
        "id": str(uuid4()), "org_id": str(org_id), "tipo": tipo, "cliente_id": _s(cliente_id), "lead_id": _s(lead_id), "mensagem_id": _s(mensagem_id),
        "ator_id": _s(ator_id), "modo_de": modo_de, "modo_para": modo_para, "escolha": escolha, "campos": sorted(campos), "ocorrido_em": agora(),
    }).execute()


def _s(v: Any) -> Optional[str]:
    return str(v) if v else None


# ─── captured changes ────────────────────────────────────────────────────


def registrar_lead_manual(client: Any, org_id: Any, lead: dict, cliente_id: Any = None) -> None:
    """THE producer seam of a lead typed by a person (the web door and both assistant doors call it). One read when the switch is off.

    Never raises: the lead is already saved, and failing here would make the person type it again. A failure is logged as an error
    with the lead id (no name, no contact)."""
    try:
        modo = ler_modo(client, org_id)
        if modo == DESLIGADA:
            return
        client.table(T_MUDANCAS).insert({
            "id": str(uuid4()), "org_id": str(org_id), "tipo": TIPO_LEAD, "lead_id": str(lead["id"]), "cliente_id": _s(cliente_id), "modo": modo,
            "campos": [], "antes": {}, "automatico": False, "created_at": agora(),
        }).execute()
    except Exception as exc:  # noqa: BLE001 -- loud, with the id to recover it by hand
        logger.error("vista saida: lead %s (org %s) was saved but not captured for Vista: %s", lead.get("id"), org_id, type(exc).__name__, exc_info=True)


def mudancas_abertas(client: Any, *, org_id: Any = None, limite: int = 500) -> list[dict]:
    """Unprocessed captures, oldest first (cross-org for the worker)."""
    q = client.table(T_MUDANCAS).select("id, org_id, tipo, cliente_id, lead_id, modo, campos, antes, automatico, created_at")
    if org_id is not None:
        q = q.eq("org_id", str(org_id))
    return list(q.is_("processada_em", "null").order("created_at").limit(limite).execute().data or [])


def concluir_mudancas(client: Any, org_id: Any, ids: list[str], resultado: str, detalhe: Optional[dict] = None) -> None:
    """Close captures. `antes` (personal values) is erased in the same write: only names and the outcome stay."""
    if resultado not in RESULTADOS:
        raise ValueError(f"unknown resultado {resultado!r}")
    if not ids:
        return
    (client.table(T_MUDANCAS).update({"processada_em": agora(), "resultado": resultado, "antes": {}, "detalhe": detalhe or {}})
     .eq("org_id", str(org_id)).in_("id", [str(i) for i in ids]).execute())


# ─── what is still waiting (the inbound sync asks) ───────────────────────


def store_do_outbox(client: Any) -> OutboxStore:
    return build_outbox_store(OUTBOX_CFG, supabase_client=client)


def campos_esperando(client: Any, org_id: Any, store: Optional[OutboxStore] = None) -> dict[str, set[str]]:
    """`{cliente_id: {our columns}}` whose change made here has not reached Vista yet (captured, queued, held or waiting for a person).

    The inbound sync leaves these alone: it neither refills nor opens a divergence for a field that is simply on its way. A waiting
    address column holds the whole address block (an address is never half ours, half Vista's)."""
    from app.modules.leads.services.vista_clientes_sync import BLOCO_ENDERECO

    saida: dict[str, set[str]] = {}
    for m in mudancas_abertas(client, org_id=org_id):
        if m["tipo"] == TIPO_CLIENTE and m["modo"] == LIGADA:
            saida.setdefault(str(m["cliente_id"]), set()).update(m.get("campos") or [])
    linhas = (store or store_do_outbox(client)).tables.select(
        T_MENSAGENS, str(org_id), eq={"destino": "vista", "operacao": "clientes.atualizar"}, in_={"status": ["pendente", "falhou", "retido", "morta"]})
    for r in linhas:
        p = r.get("payload") or {}
        saida.setdefault(str(p.get("cliente_id")), set()).update(a["coluna"] for a in p.get("alteracoes") or [])
    for campos in saida.values():
        if campos & set(BLOCO_ENDERECO):
            campos.update(BLOCO_ENDERECO)
    return saida
