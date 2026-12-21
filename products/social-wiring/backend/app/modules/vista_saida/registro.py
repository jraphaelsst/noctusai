"""The facts of the outbound leg: the per-org switch, the captured changes and the append-only log of what people decided.

Tables (migration 429, service-role only):
  vista_saida_config     one row per org: the ONE switch. A missing row is `desligada`.
  vista_saida_mudancas   a captured change waiting to become a message (trigger on `clientes`, or a lead typed by hand). When it is
                         processed the old values are erased and `resultado` says what became of it -- including why nothing was sent.
  vista_saida_eventos    append-only facts: switch changes, divergences opened and decided, links created. Field NAMES, never values.
  vista_saida_verificacoes  append-only facts (migration 440): what each delivery really did in Vista, read back; what the daily read-only
                         comparison found there; and a person's answer about a client Vista already had. Codes and labels, never a person's data.
"""
from __future__ import annotations

import logging
import re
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
T_VERIFICACOES = "vista_saida_verificacoes"

DESLIGADA, SIMULACAO, LIGADA = "desligada", "simulacao", "ligada"
MODOS = (DESLIGADA, SIMULACAO, LIGADA)

#: A simulated message goes to its OWN destination, whose switch is always off: it is recorded and can never be released or drained,
#: so turning the real sending on later does not send what was only simulated.
DESTINO_SIMULACAO = "vista_simulacao"
OUTBOX_CFG = OutboxConfig(schema=SCHEMA)

TIPO_CLIENTE, TIPO_LEAD = "cliente", "lead"
#: how the lead got here (migration 440). A portal or the agency's site is not a door of ours: Vista receives those by itself.
PORTA_DIGITADO, PORTA_VENDA, PORTA_META, PORTA_JULIA = "digitado", "venda", "meta", "julia"
PORTAS = (PORTA_DIGITADO, PORTA_VENDA, PORTA_META, PORTA_JULIA)
#: `leads.external_source` of a lead the read-only intake copied FROM Vista (migration 441): never compared with Vista, never sent back
FONTE_VISTA = "vista"
#: what to do with the brokers of a client Vista ALREADY had. Only `manter` exists: another policy is the owner's answer to give.
MANTER_CORRETOR = "manter"
POLITICAS_CORRETOR = (MANTER_CORRETOR,)
#: what became of a captured change (the CHECK of migration 440). Everything but the first two means "nothing was queued".
RESULTADOS = (
    "enfileirada", "simulada", "sem_mudanca", "veio_do_vista", "origem_desconhecida", "campo_vazio", "valor_nao_enviavel", "sem_vinculo",
    "sem_canal", "canal_alimenta_vista", "sem_nome", "sem_contato", "registro_removido", "envio_mudou", "sem_telefone", "nasceu_no_vista",
)
#: a lead closed for one of these is taken up again when somebody fills the missing field in
INCOMPLETOS = {"sem_canal": "origem_id", "sem_nome": "cliente_nome", "sem_contato": "contato", "sem_telefone": "contato"}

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

#: `vista_saida_verificacoes`: migration 440 embeds the render of this config.
MOMENTO_ENTREGA, MOMENTO_COMPARACAO, MOMENTO_DECISAO = "entrega", "comparacao", "decisao"
CRIADO, JA_EXISTIA, FALHA, DUVIDOSO, ENCONTRADO, NAO_ENCONTRADO = "criado", "ja_existia", "falhou", "duvidoso", "encontrado", "nao_encontrado"
MESMA_PESSOA, OUTRA_PESSOA = "mesma_pessoa", "outra_pessoa"
VERIFICACAO_RESULTADOS = (CRIADO, JA_EXISTIA, FALHA, DUVIDOSO, ENCONTRADO, NAO_ENCONTRADO, MESMA_PESSOA, OUTRA_PESSOA)
CORRETOR_CONFIRMADO, CORRETOR_NAO_CONFIRMADO, CORRETOR_MANTIDO, CORRETOR_SEM_PADRAO = "confirmado", "nao_confirmado", "mantido", "sem_padrao"
VERIFICACAO_CORRETOR = (CORRETOR_CONFIRMADO, CORRETOR_NAO_CONFIRMADO, CORRETOR_MANTIDO, CORRETOR_SEM_PADRAO)
#: who put the client there, read from Vista's own source label
ORIGENS_VISTA = ("nosso", "senseys", "lais", "outro", "sem_rotulo")
VERIFICACOES_LOG = FactLogConfig(
    schema=SCHEMA, table=T_VERIFICACOES, subject=(SubjectColumn("cliente_id"), SubjectColumn("lead_id")),
    probe_row=(("momento", "'entrega'"), ("resultado", "'criado'")),
)


def _um_de(coluna: str, valores: Iterable[str]) -> str:
    return f"{coluna} IN ({', '.join(repr(v) for v in valores)})"


VERIFICACOES_COLUMNS: tuple[str, ...] = (
    f"momento text NOT NULL CHECK ({_um_de('momento', (MOMENTO_ENTREGA, MOMENTO_COMPARACAO, MOMENTO_DECISAO))})",
    f"resultado text NOT NULL CHECK ({_um_de('resultado', VERIFICACAO_RESULTADOS)})",
    f"corretor text CHECK (corretor IS NULL OR {_um_de('corretor', VERIFICACAO_CORRETOR)})",
    "motivo text",
    "cliente_id uuid",
    "lead_id uuid",
    "mensagem_id uuid",
    "ator_id uuid",
    "vista_codigo text",
    f"origem_vista text CHECK (origem_vista IS NULL OR {_um_de('origem_vista', ORIGENS_VISTA)})",
    "veiculo_vista text",
    "corretores_vista text[] NOT NULL DEFAULT '{}'",
    "imovel_nosso text",
    "imovel_vista text",
    "chegou_em timestamptz",
    "vista_em timestamptz",
    "vista_data date",
    "minutos_diferenca integer",
    "rota_prevista text",
    "campos_previstos text[] NOT NULL DEFAULT '{}'",
    "corretor_previsto text",
    "ocorrido_em timestamptz NOT NULL DEFAULT now()",
)
VERIFICACOES_CONSTRAINTS: tuple[str, ...] = (
    "CONSTRAINT vista_saida_verificacoes_alvo CHECK (momento <> 'comparacao' OR lead_id IS NOT NULL)",
    # a reason is a code of ours: free text could carry what Vista said about a person
    "CONSTRAINT vista_saida_verificacoes_motivo CHECK (motivo IS NULL OR motivo ~ '^[a-z_]{1,60}$')",
)


def agora() -> str:
    return datetime.now(timezone.utc).isoformat()


# ─── the switch ──────────────────────────────────────────────────────────


def ler_config(client: Any, org_id: Any) -> dict[str, Any]:
    rows = (client.table(T_CONFIG).select("modo, modo_desde, corretor_padrao_vista, corretor_existente, updated_at, updated_by")
            .eq("org_id", str(org_id)).limit(1).execute().data or [])
    return {"modo": DESLIGADA, "modo_desde": None, "corretor_padrao_vista": None, "corretor_existente": MANTER_CORRETOR, "updated_at": None,
            "updated_by": None, **(rows[0] if rows else {})}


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
    quando = agora()
    client.table(T_CONFIG).upsert(
        {"org_id": str(org_id), "modo": modo, "modo_desde": quando, "updated_by": ator_id, "updated_at": quando}, on_conflict="org_id").execute()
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
    """A lead a person typed on the web or in the assistant."""
    registrar_lead(client, org_id, lead, cliente_id, porta=PORTA_DIGITADO)


def registrar_lead(client: Any, org_id: Any, lead: dict, cliente_id: Any = None, *, porta: str, chegou_em: Any = None) -> None:
    """THE producer seam of a new lead: every door of `PORTAS` calls it right after saving. One read when the switch is off.

    `chegou_em` = when the person really sent it, when the door knows (a Meta form fetched late): a lead from before the switch was turned
    on is not captured. Never raises: the lead is already saved, and failing here would make a person type it again or a webhook repeat
    itself. A failure is logged as an error with the lead id (no name, no contact)."""
    try:
        if porta not in PORTAS:
            raise ValueError(f"porta must be one of {PORTAS}")
        cfg = ler_config(client, org_id)
        if cfg["modo"] == DESLIGADA or _antes(chegou_em or lead.get("created_at"), cfg["modo_desde"]):
            return
        client.table(T_MUDANCAS).insert({
            "id": str(uuid4()), "org_id": str(org_id), "tipo": TIPO_LEAD, "lead_id": str(lead["id"]), "cliente_id": _s(cliente_id), "modo": cfg["modo"],
            "campos": [], "antes": {}, "automatico": porta in (PORTA_META, PORTA_JULIA), "porta": porta, "created_at": agora(),
        }).execute()
    except Exception as exc:  # noqa: BLE001 -- loud, with the id to recover it by hand
        logger.error("vista saida: lead %s (org %s) was saved but not captured for Vista: %s", lead.get("id"), org_id, type(exc).__name__, exc_info=True)


def lead_completado(client: Any, org_id: Any, lead_id: Any, campos: Iterable[str]) -> None:
    """A lead was edited. If its capture had been closed because `campos` was missing, it is taken up again, in the same state of the switch
    it was captured in: a lead from before the switch (no capture) or only simulated never becomes a sending. Never raises (see above)."""
    motivos = sorted(m for m, c in INCOMPLETOS.items() if c in set(campos))
    if not motivos:
        return
    try:
        cfg = ler_config(client, org_id)
        if cfg["modo"] == DESLIGADA:
            return
        for m in (client.table(T_MUDANCAS).select("id, modo, created_at").eq("org_id", str(org_id)).eq("lead_id", str(lead_id)).eq("tipo", TIPO_LEAD)
                  .in_("resultado", motivos).limit(1).execute().data or []):
            if m["modo"] == cfg["modo"] and not _antes(m["created_at"], cfg["modo_desde"]):
                (client.table(T_MUDANCAS).update({"processada_em": None, "resultado": None, "detalhe": {}, "reaberta_em": agora()})
                 .eq("org_id", str(org_id)).eq("id", str(m["id"])).execute())
    except Exception as exc:  # noqa: BLE001 -- the edit is saved; loud, with the id
        logger.error("vista saida: lead %s (org %s) was completed but not taken up again: %s", lead_id, org_id, type(exc).__name__, exc_info=True)


def instante(v: Any) -> Optional[datetime]:
    """A timestamp of ours or Meta's (`...+0000`) as an aware datetime, or None."""
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", str(v or "").replace("Z", "+00:00")))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _antes(quando: Any, corte: Any) -> bool:
    q, c = instante(quando), instante(corte)
    return bool(q and c and q < c)


# ─── what happened in Vista, read back ───────────────────────────────────


def registrar_verificacao(client: Any, org_id: Any, momento: str, resultado: str, **campos: Any) -> None:
    client.table(T_VERIFICACOES).insert({
        "id": str(uuid4()), "org_id": str(org_id), "momento": momento, "resultado": resultado, "ocorrido_em": agora(),
        **{k: v for k, v in campos.items() if v is not None},
    }).execute()


def mudancas_abertas(client: Any, *, org_id: Any = None, limite: int = 500) -> list[dict]:
    """Unprocessed captures, oldest first (cross-org for the worker)."""
    q = client.table(T_MUDANCAS).select("id, org_id, tipo, cliente_id, lead_id, modo, campos, antes, automatico, porta, created_at")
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
