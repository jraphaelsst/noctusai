"""The lead reports as DATED FACTS: generate (compute once, freeze), list, get, configure, reconcile.

A run is a row of ``lead_relatorios`` (kind, period, filters, who/when, the computed payload FROZEN — a database trigger refuses any
later update) plus append-only events (``lead_relatorio_eventos``: generated, delivered per channel, skipped, failed, config changed).
Scheduled runs are idempotent per (org, kind, period): a re-fired job finds the run and does nothing.

Everything here takes the ``social_wiring``-scoped client and a ``fonte`` (reads) as arguments — no module state, so a test hands it
the mock and a ``FonteSupabase`` over it.
"""
from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timezone
from typing import Any, Optional
from uuid import UUID

from noctusai_lib.domain.fact_log import FactLogConfig, SubjectColumn
from noctusai_lib.primitives.exceptions import ValidationError_

from app.modules.leads.relatorios import periodos
from app.modules.leads.relatorios.calculo import PAYLOAD_VERSAO, calcular
from app.modules.leads.relatorios.fonte import FiltrosRelatorio, FonteSupabase

KINDS = ("semanal", "mensal", "personalizado")
_MAX_PERIODO_DIAS = 800
_MAX_EMAILS = 20
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_RUN_LISTA_COLUNAS = "id, org_id, kind, periodo_inicio, periodo_fim, filtros, payload_versao, origem, gerado_por, gerado_em"
#: `lead_relatorio_eventos` is a seed APPEND-ONLY FACT LOG (`noctusai_lib.domain.fact_log`): the report lifecycle facts ARE the record
#: (generated, delivered per channel, skipped, failed, config changed). Migration 422 embeds the render of this config +
#: `EVENTOS_COLUMNS`; change them only by rendering a NEW migration (tests/modules/leads/test_relatorios_migration.py fails on drift).
#: LGPD erasure: `lead_relatorio_eventos_erase_subject(org, {"actor_id": ...}, reason)` -- the one gated delete.
EVENTOS_TABLE = "lead_relatorio_eventos"
EVENTOS_LOG = FactLogConfig(
    schema="social_wiring",
    table=EVENTOS_TABLE,
    subject=(SubjectColumn("actor_id"),),
    probe_row=(("event_type", "'config_alterada'"),),
)
EVENTOS_COLUMNS: tuple[str, ...] = (
    "run_id uuid REFERENCES social_wiring.lead_relatorios(id)",
    "event_type text NOT NULL CHECK (event_type IN ("
    "'relatorio_gerado', 'entrega_whatsapp', 'entrega_email', 'entrega_ignorada', 'entrega_falhou', 'config_alterada'))",
    "canal text CHECK (canal IS NULL OR canal IN ('whatsapp', 'email'))",
    "resultado text",
    "actor_kind text NOT NULL DEFAULT 'sistema' CHECK (actor_kind IN ('sistema', 'usuario'))",
    "actor_id uuid",
    "data jsonb NOT NULL DEFAULT '{}'::jsonb",
    "occurred_at timestamptz NOT NULL DEFAULT now()",
)
CONFIG_PADRAO: dict[str, Any] = {
    "semanal_ativo": False, "mensal_ativo": False, "entregar_whatsapp": True, "entregar_email": False, "emails": [],
}


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------------------------------------------------------------------------- events
def registrar_evento(
    client: Any, org_id: UUID, event_type: str, *, run_id: Optional[str] = None, canal: Optional[str] = None,
    resultado: Optional[str] = None, actor_id: Optional[str] = None, data: Optional[dict[str, Any]] = None,
) -> dict:
    row = {
        "id": str(uuid.uuid4()), "org_id": str(org_id), "run_id": run_id, "event_type": event_type, "canal": canal,
        "resultado": resultado, "actor_kind": "usuario" if actor_id else "sistema", "actor_id": actor_id, "data": data or {},
        "occurred_at": _agora(),
    }
    rows = list(client.table(EVENTOS_TABLE).insert(row).execute().data or [])
    return rows[0] if rows else row


def listar_eventos(client: Any, org_id: UUID, run_id: str) -> list[dict]:
    rows = list(
        client.table(EVENTOS_TABLE).select("*").eq("org_id", str(org_id)).eq("run_id", run_id).execute().data or []
    )
    rows.sort(key=lambda r: r.get("occurred_at") or "")
    return rows


# -------------------------------------------------------------------------------------------------------------------- config
def ler_config(client: Any, org_id: UUID) -> dict[str, Any]:
    rows = list(client.table("lead_relatorio_config").select("*").eq("org_id", str(org_id)).execute().data or [])
    if not rows:
        return {**CONFIG_PADRAO, "configurado": False, "atualizado_em": None}
    r = rows[0]
    return {
        **{k: r.get(k, v) for k, v in CONFIG_PADRAO.items()}, "emails": list(r.get("emails") or []), "configurado": True,
        "atualizado_em": r.get("atualizado_em"),
    }


def validar_emails(emails: list[str]) -> list[str]:
    limpos = list(dict.fromkeys(e.strip().lower() for e in emails if e and e.strip()))
    if len(limpos) > _MAX_EMAILS:
        raise ValidationError_(f"No máximo {_MAX_EMAILS} e-mails.", field="emails")
    invalidos = [e for e in limpos if not _EMAIL.match(e)]
    if invalidos:
        raise ValidationError_("E-mail inválido na lista.", field="emails")
    return limpos


def gravar_config(client: Any, org_id: UUID, user_id: Optional[str], patch: dict[str, Any]) -> dict[str, Any]:
    """Partial update (only the keys sent change). Read-then-write — the test double's ``upsert`` does not mutate."""
    atual = ler_config(client, org_id)
    novo = {k: patch[k] if k in patch else atual[k] for k in CONFIG_PADRAO}
    if "emails" in patch:
        novo["emails"] = validar_emails(list(patch["emails"] or []))
    if novo["entregar_email"] and not novo["emails"]:
        raise ValidationError_("Informe ao menos um e-mail para ligar o envio por e-mail.", field="emails")
    row = {**novo, "org_id": str(org_id), "atualizado_em": _agora(), "atualizado_por": user_id}
    existe = list(client.table("lead_relatorio_config").select("org_id").eq("org_id", str(org_id)).execute().data or [])
    if existe:
        client.table("lead_relatorio_config").update({k: v for k, v in row.items() if k != "org_id"}).eq("org_id", str(org_id)).execute()
    else:
        client.table("lead_relatorio_config").insert(row).execute()
    mudou = sorted(k for k in CONFIG_PADRAO if novo[k] != atual[k])
    # the event names WHICH switches moved and how many recipients there are — never the addresses themselves
    registrar_evento(client, org_id, "config_alterada", actor_id=user_id, data={"campos": mudou, "emails": len(novo["emails"])})
    return ler_config(client, org_id)


# ---------------------------------------------------------------------------------------------------------------------- runs
def _validar_periodo(de: date, ate: date) -> None:
    if ate < de:
        raise ValidationError_("A data final é anterior à inicial.", field="ate")
    if (ate - de).days + 1 > _MAX_PERIODO_DIAS:
        raise ValidationError_(f"Período grande demais (máximo {_MAX_PERIODO_DIAS} dias).", field="ate")


def _referencia_do_mes(fonte: FonteSupabase, org_id: UUID, de: date, ate: date) -> Optional[dict[str, Any]]:
    if not periodos.e_mes_inteiro(de, ate):
        return None
    rows = fonte.referencia(org_id, de.year, de.month)
    if not rows:
        return None
    out: dict[str, dict[str, int]] = {"leads": {}, "vendas": {}}
    for r in rows:
        out.setdefault(r["tipo"], {})[r["origem_raw"]] = out.setdefault(r["tipo"], {}).get(r["origem_raw"], 0) + int(r["quantidade"])
    return {"fonte": "planilha", **out}


def calcular_payload(fonte: FonteSupabase, org_id: UUID, kind: str, de: date, ate: date, filtros: FiltrosRelatorio) -> dict[str, Any]:
    """Compute the payload for a period — the ONLY place the five reads happen (current, previous, same period last year)."""
    _validar_periodo(de, ate)
    ant, ano = periodos.periodo_anterior(de, ate), periodos.mesmo_periodo_ano_anterior(de, ate)
    dims = fonte.dimensoes(org_id)
    vendas = fonte.vendas(org_id, de, ate, filtros)
    codigos = sorted({str(v["imovel_codigo"]).upper() for v in vendas if v.get("imovel_codigo")})
    classificacao = fonte.classificador.classificar(str(org_id), codigos) if codigos else {}
    return calcular(
        kind=kind, de=de, ate=ate, rotulo=periodos.rotulo(kind, de, ate), filtros=filtros.to_json(), dims=dims,
        leads=fonte.leads(org_id, de, ate, filtros), leads_anterior=fonte.leads(org_id, ant[0], ant[1], filtros),
        leads_ano_anterior=fonte.leads(org_id, ano[0], ano[1], filtros),
        vendas=vendas, vendas_anterior=fonte.vendas(org_id, ant[0], ant[1], filtros),
        vendas_ano_anterior=fonte.vendas(org_id, ano[0], ano[1], filtros), campanhas=fonte.campanhas(org_id, de, ate),
        comparativos={
            "anterior": {"de": ant[0].isoformat(), "ate": ant[1].isoformat()},
            "ano_anterior": {"de": ano[0].isoformat(), "ate": ano[1].isoformat()},
        },
        classificacao_imoveis=classificacao, referencia=_referencia_do_mes(fonte, org_id, de, ate),
    )


def buscar_agendado(client: Any, org_id: UUID, kind: str, de: date, ate: date) -> Optional[dict]:
    rows = list(
        client.table("lead_relatorios").select("*").eq("org_id", str(org_id)).eq("kind", kind)
        .eq("periodo_inicio", de.isoformat()).eq("periodo_fim", ate.isoformat()).execute().data or []
    )
    return rows[0] if rows else None


def gerar(
    client: Any, fonte: FonteSupabase, org_id: UUID, kind: str, de: date, ate: date, *,
    filtros: Optional[FiltrosRelatorio] = None, origem: str = "manual", user_id: Optional[str] = None,
) -> tuple[dict, bool]:
    """Compute and persist one run. Returns ``(run, created)``. A scheduled kind (semanal / mensal) is idempotent per (org, kind, period):
    the existing run comes back with ``created=False``. A custom report with filters is always a new run."""
    if kind not in KINDS:
        raise ValidationError_("Tipo de relatório inválido.", field="kind")
    filtros = filtros or FiltrosRelatorio()
    if kind in ("semanal", "mensal"):
        existente = buscar_agendado(client, org_id, kind, de, ate)
        if existente is not None:
            return existente, False
    payload = calcular_payload(fonte, org_id, kind, de, ate, filtros)
    row = {
        "id": str(uuid.uuid4()), "org_id": str(org_id), "kind": kind, "periodo_inicio": de.isoformat(), "periodo_fim": ate.isoformat(),
        "filtros": filtros.to_json(), "payload": payload, "payload_versao": PAYLOAD_VERSAO, "origem": origem, "gerado_por": user_id,
        "gerado_em": _agora(),
    }
    try:
        rows = list(client.table("lead_relatorios").insert(row).execute().data or [])
    except Exception:
        # a concurrent identical scheduled run won the unique index: adopt it; anything else is a real failure and propagates
        if kind in ("semanal", "mensal") and (existente := buscar_agendado(client, org_id, kind, de, ate)) is not None:
            return existente, False
        raise
    run = rows[0] if rows else row
    registrar_evento(
        client, org_id, "relatorio_gerado", run_id=run["id"], actor_id=user_id,
        data={"kind": kind, "periodo": [de.isoformat(), ate.isoformat()], "origem": origem, "leads": payload["leads"]["total"], "vendas": payload["vendas"]["vendas"]},
    )
    return run, True


def listar(client: Any, org_id: UUID, *, kind: Optional[str] = None, limit: int = 20, offset: int = 0) -> tuple[list[dict], int]:
    """Runs newest first, WITHOUT the payload (a list row is a header; the payload comes with ``obter``)."""
    q = client.table("lead_relatorios").select(_RUN_LISTA_COLUNAS, count="exact").eq("org_id", str(org_id))
    if kind:
        q = q.eq("kind", kind)
    resp = q.order("gerado_em", desc=True).range(offset, offset + limit - 1).execute()
    # the select already omits the payload; dropping it here too keeps the list contract independent of the projection
    return [{k: v for k, v in r.items() if k != "payload"} for r in (resp.data or [])], int(resp.count or 0)


def obter(client: Any, org_id: UUID, run_id: str) -> Optional[dict]:
    rows = list(client.table("lead_relatorios").select("*").eq("org_id", str(org_id)).eq("id", run_id).execute().data or [])
    if not rows:
        return None
    run = rows[0]
    run["eventos"] = listar_eventos(client, org_id, run_id)
    return run


# -------------------------------------------------------------------------------------------------------------- reconciliation
def reconciliar(fonte: FonteSupabase, org_id: UUID, meses: list[tuple[int, int]]) -> dict[str, Any]:
    """Computed monthly closing vs the hand-made tabs, month by month and canal by canal.

    For each (year, month): LEADS = the leads of the month per canal vs the ``leads`` reference figures; VENDAS = the sales closed in
    the month per canal vs the ``vendas`` reference figures. A reference row is matched by canal id when its label resolved to one,
    else by its raw label. ``diferenca`` = computed - reference (so a positive number means the database counts MORE)."""
    dims = fonte.dimensoes(org_id)
    nome = {cid: d["label"] for cid, d in dims["canais"].items()}
    linhas: list[dict[str, Any]] = []
    for ano, mes in meses:
        de, ate = date(ano, mes, 1), periodos.ultimo_dia_do_mes(ano, mes)
        calc = {
            "leads": _contar(fonte.leads(org_id, de, ate, FiltrosRelatorio())),
            "vendas": _contar(fonte.vendas(org_id, de, ate, FiltrosRelatorio())),
        }
        ref: dict[str, dict[str, int]] = {"leads": {}, "vendas": {}}
        for r in fonte.referencia(org_id, ano, mes):
            chave = str(r["origem_id"]) if r.get("origem_id") else f"raw:{r['origem_raw']}"
            ref[r["tipo"]][chave] = ref[r["tipo"]].get(chave, 0) + int(r["quantidade"])
        for tipo in ("leads", "vendas"):
            for chave in sorted(set(calc[tipo]) | set(ref[tipo])):
                c, f = calc[tipo].get(chave, 0), ref[tipo].get(chave)
                linhas.append(
                    {
                        "ano": ano, "mes": mes, "tipo": tipo,
                        "canal": nome.get(chave, chave[4:] if chave.startswith("raw:") else ("Sem canal" if chave == "None" else chave)),
                        "referencia": f, "calculado": c, "diferenca": None if f is None else c - f,
                    }
                )
    medidos = [l for l in linhas if l["referencia"] is not None]
    return {
        "linhas": linhas,
        "resumo": {
            "linhas_com_referencia": len(medidos), "iguais": sum(1 for l in medidos if l["diferenca"] == 0),
            "diferentes": sum(1 for l in medidos if l["diferenca"] != 0), "sem_referencia": len(linhas) - len(medidos),
        },
    }


def _contar(rows: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for r in rows:
        chave = str(r.get("origem_id"))
        out[chave] = out.get(chave, 0) + 1
    return out


__all__ = [
    "KINDS", "CONFIG_PADRAO", "registrar_evento", "listar_eventos", "ler_config", "gravar_config", "validar_emails",
    "calcular_payload", "buscar_agendado", "gerar", "listar", "obter", "reconciliar",
]
