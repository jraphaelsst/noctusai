"""Entering a lead by hand, and listing leads as a TABLE — shared by the web API (``POST /api/leads``) and the assistant BFF
(``/api/assistant/leads``), so both doors run the SAME steps and neither re-implements them.

* ``criar_lead_manual`` — validate the imóvel código (contract ``atendimento-partes-imoveis`` §3.6), create the lead, attach its
  person synchronously, link the imóvel. Every field the old spreadsheet row had is accepted (venda/locação, canal = ``origem_id``,
  atendente, novo/retorno = ``tipo_lead``, plano = ``anuncio_tier``, temperatura, observações); everything but the date and the
  imóvel has a sane default (``tipo_lead`` "desconhecido", the rest empty).
* ``listar_tabela`` — the leads of a month / week / free period with the table filters (the old tab, as a query), newest first.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional
from uuid import UUID

from app.modules.imovel_hub import atendimento_imoveis_service
from app.modules.leads.schemas import LeadCreate
from app.modules.leads.services import leads_service
from app.modules.leads.services.query import LeadFilters, fetch_filtered
from app.modules.leads.relatorios import periodos
from app.modules.vista_saida import registro as vista_saida


def vincular_imovel_do_lead(client: Any, org_id: UUID, row: dict) -> dict:
    """`vincular_lead` for the just-created lead — junction + interesse.

    Never raises (`vincular_lead_seguro`): the lead is already saved, and a 500 here would invite a retry that duplicates it. A
    failure is logged at error level and healed by the clientes sweep's `reconcile`.
    """
    resultado = atendimento_imoveis_service.vincular_lead_seguro(client, org_id, lead_id=row["id"], contexto="POST /api/leads")
    atendimentos = (resultado or {}).get("atendimentos") or []
    if not atendimentos:
        # The card is spawned by a DB trigger; no atendimento to report yet.
        return {"atendimento_id": None, "imoveis": []}
    atendimento_id = atendimentos[0]
    codigos = atendimento_imoveis_service.codigos_por_atendimento(client, org_id, [atendimento_id])
    return {"atendimento_id": atendimento_id, "imoveis": codigos.get(atendimento_id, [])}


def criar_lead_manual(client: Any, org_id: UUID, body: LeadCreate, *, porta: str = vista_saida.PORTA_DIGITADO) -> tuple[dict, dict]:
    """Returns ``(row, vinculo)``. ``porta`` = the door it came through (``vista_saida.PORTAS``: a sale registers its buyer without a channel).
    The caller schedules the person-layer sweep (a ``BackgroundTask`` on the web door)."""
    from app.services import clientes_service

    payload = body.model_dump(mode="json", exclude_unset=True)
    # §3.6: the código is required (schema) AND must be a known imóvel — validated BEFORE any write so an unknown one leaves
    # nothing behind.
    payload["codigo_imovel"] = atendimento_imoveis_service.resolver_codigo_para_lead(client, org_id, body.codigo_imovel or "")
    row = leads_service.create_lead(client, org_id, payload)
    vista_saida.registrar_lead(client, org_id, row, clientes_service.attach_lead_now(client, org_id, row), porta=porta)
    return row, vincular_imovel_do_lead(client, org_id, row)


def janela(visao: str, ref: date, de: Optional[date] = None, ate: Optional[date] = None) -> tuple[date, date]:
    """The table's window: the calendar ``mes`` or the Monday-to-Sunday ``semana`` containing ``ref``, or a free ``de``..``ate``."""
    if visao == "semana":
        segunda = ref - timedelta(days=ref.weekday())
        return segunda, segunda + timedelta(days=6)
    if visao == "livre" and de and ate:
        return de, ate
    return ref.replace(day=1), periodos.ultimo_dia_do_mes(ref.year, ref.month)


def listar_tabela(
    client: Any, org_id: UUID, de: date, ate: date, *, base: Optional[LeadFilters] = None, atendente_id: Optional[list[str]] = None,
    transacao: Optional[str] = None, temperatura: Optional[str] = None, imovel: Optional[list[str]] = None,
    page: int = 1, page_size: int = 50,
) -> tuple[list[dict], int, dict]:
    """``(page_rows, total, refs)``. The base filters (canal / corretor / tipo / plano / q) are pushed down like ``GET /api/leads``;
    the atendente / venda-locação / temperatura / imóvel narrowing is applied to that bounded window."""
    filtros = base or LeadFilters()
    filtros.de, filtros.ate = de, ate
    rows = fetch_filtered(client, org_id, filtros)
    if atendente_id:
        rows = [r for r in rows if str(r.get("atendente_id")) in set(atendente_id)]
    if transacao:
        rows = [r for r in rows if r.get("transacao") == transacao]
    if temperatura:
        rows = [r for r in rows if r.get("temperatura") == temperatura]
    if imovel:
        wanted = {c.strip().upper() for c in imovel if c.strip()}
        rows = [r for r in rows if str(r.get("codigo_imovel") or "").strip().upper() in wanted]
    rows.sort(key=lambda r: (str(r.get("data_entrada") or ""), str(r.get("created_at") or "")), reverse=True)
    total = len(rows)
    page, page_size = max(1, page), max(1, min(page_size, 200))
    start = (page - 1) * page_size
    return rows[start : start + page_size], total, leads_service.build_refs(client, org_id)


__all__ = ["vincular_imovel_do_lead", "criar_lead_manual", "janela", "listar_tabela"]
