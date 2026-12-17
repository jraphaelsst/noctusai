"""Move documents stored outside their owner box into it (`noctus.sw.documentos_para_caixa`), in validated stages.

Owner rule 2026-12-16 (`documento_caixas`): every document tipo has ONE owner box. Before it, the funnel card's
financing tab stored the person's own papers (IR, carteira de trabalho, FGTS, certidão de casamento, comprovantes de
residência, pacto) on the DEAL (`atendimento_documentos`). This moves each such row to the person
(`cliente_documentos`): same storage object (never copied, never deleted), the deal kept as provenance, the legacy row
soft-deleted with a pointer to its destination, one `documento_movido` fact -- all in ONE transaction per document
(RPC `documento_mover_para_pessoa`, migration 435). Idempotent: a moved row is never a candidate again, and the RPC
returns the existing destination if asked twice.

Duplicates: when the person already holds the same file (same tipo AND same storage path, or same tipo, same size and
the same sha256), the legacy row is LINKED to that person row instead of copied (`duplicado`).

Staged rollout (the owner's call, 2026-12-16: "um piloto pra validar, outros 2 ou 3 pra testar, e ai só dps de
validar fan out"). Every confirmed run is a `documento_caixa_lotes` fact:
  piloto  exactly 1 person (cliente_ids=[one])                  always allowed
  teste   2 or more named people                                  needs a confirmed piloto that moved >= 1 document
  geral   todos=True                                              needs a confirmed piloto AND teste (each moved >= 1)
The owner validates the moved people's screens between stages; this enforces the order, not the validation.

Scope `imovel_codigos`: no imóvel-tipo document is stored outside the imóvel box by any current writer this slice
moves; the scope is accepted and answered explicitly (`sem_regra_de_movimento`) until the follow-up that moves the
deal-checklist uploads (processos / pre_venda) defines its source rows.
"""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Optional
from uuid import UUID, uuid4

from noctusai_lib.integrations.storage import StorageBackend
from noctusai_lib.primitives.exceptions import ValidationError_

from app.modules.card_hub.deps import BUCKET
from app.modules.card_hub.financiamento_service import TIPOS_DA_PESSOA
from app.services import documento_caixas, table_reads

logger = logging.getLogger(__name__)

LEGADO_TABLE = "atendimento_documentos"
PESSOA_TABLE = "cliente_documentos"
RPC_MOVER = "documento_mover_para_pessoa"


class EtapaNaoLiberada(ValidationError_):
    """A stage asked before the stages it depends on were confirmed."""


@dataclass
class Plano:
    etapa: Optional[str]
    linhas: list[dict] = field(default_factory=list)
    imovel: Optional[dict] = None

    @property
    def cliente_ids(self) -> list[str]:
        return sorted({ln["cliente_id"] for ln in self.linhas})

    def para_api(self, *, confirmado: bool, movidos: int = 0, lote_id: Optional[str] = None) -> dict[str, Any]:
        duplicados = sum(1 for ln in self.linhas if ln["destino"] == "duplicado")
        return {
            "confirmado": confirmado,
            "etapa": self.etapa,
            "lote_id": lote_id,
            "contagens": {
                "documentos": len(self.linhas),
                "novos": len(self.linhas) - duplicados,
                "duplicados": duplicados,
                "pessoas": len(self.cliente_ids),
                "movidos": movidos,
            },
            "cliente_ids": self.cliente_ids,
            "linhas": self.linhas,
            "imovel": self.imovel,
        }


def _etapa_pedida(cliente_ids: list[str], todos: bool) -> str:
    if todos:
        return "geral"
    return "piloto" if len(cliente_ids) == 1 else "teste"


def _etapas_confirmadas(client: Any, org_id: UUID) -> set[str]:
    rows = (
        table_reads.table(client, documento_caixas.LOTES_TABLE)
        .select("etapa,documentos_movidos").eq("org_id", str(org_id)).execute()
    ).data or []
    return {r["etapa"] for r in rows if (r.get("documentos_movidos") or 0) >= 1}


def exigir_etapa(client: Any, org_id: UUID, etapa: str) -> None:
    """Refuse a stage whose prerequisites are not confirmed (a run that moved >= 1 document)."""
    feitas = _etapas_confirmadas(client, org_id)
    faltam = {"piloto": [], "teste": ["piloto"], "geral": ["piloto", "teste"]}[etapa]
    faltando = [e for e in faltam if e not in feitas]
    if faltando:
        raise EtapaNaoLiberada(
            f"etapa '{etapa}' bloqueada: falta confirmar {', '.join(faltando)} (piloto = 1 pessoa, teste = 2 ou mais "
            "pessoas, cada um movendo pelo menos 1 documento, com validação do dono entre as etapas).",
            field="etapa",
        )


def _legado(client: Any, org_id: UUID, atendimento_ids: Optional[list[str]]) -> list[dict]:
    if atendimento_ids is not None:
        rows = table_reads.in_batched_rows(client, LEGADO_TABLE, org_id, "atendimento_id", atendimento_ids)
    else:
        rows = table_reads.paged_rows(client, LEGADO_TABLE, org_id)
    return [
        r for r in rows
        if r.get("tipo_documento") in TIPOS_DA_PESSOA and not r.get("deleted_at") and not r.get("movido_para_documento_id")
    ]


def _atendimentos(client: Any, org_id: UUID, *, cliente_ids: Optional[list[str]] = None,
                  ids: Optional[list[str]] = None) -> dict[str, str]:
    """atendimento id -> cliente id."""
    if cliente_ids is not None:
        rows = table_reads.in_batched_rows(client, "atendimentos", org_id, "cliente_id", cliente_ids, select="id,cliente_id")
    else:
        rows = table_reads.in_batched_rows(client, "atendimentos", org_id, "id", ids or [], select="id,cliente_id")
    return {str(r["id"]): str(r["cliente_id"]) for r in rows if r.get("cliente_id")}


async def _sha(storage: StorageBackend, key: str, cache: dict[str, Optional[str]]) -> Optional[str]:
    if key not in cache:
        blob = await storage.get(bucket=BUCKET, key=key)
        cache[key] = hashlib.sha256(blob.data).hexdigest() if blob is not None else None
    return cache[key]


async def _destino(storage: StorageBackend, legado: dict, da_pessoa: list[dict],
                   cache: dict[str, Optional[str]]) -> Optional[dict]:
    """The person row already holding the same file, else None."""
    mesmos = [p for p in da_pessoa if p["tipo_documento"] == legado["tipo_documento"]]
    for p in mesmos:
        if p.get("storage_path") == legado.get("storage_path") or p.get("documento_origem_id") == legado["id"]:
            return p
    for p in mesmos:
        if p.get("tamanho_bytes") == legado.get("tamanho_bytes"):
            a = await _sha(storage, legado["storage_path"], cache)
            if a is not None and a == await _sha(storage, p["storage_path"], cache):
                return p
    return None


async def planejar(
    client: Any, storage: StorageBackend, org_id: UUID, *,
    cliente_ids: Optional[list[str]] = None, imovel_codigos: Optional[list[str]] = None, todos: bool = False,
) -> Plano:
    """READ-ONLY: every row that would move, its target and whether it is a duplicate."""
    cliente_ids = sorted({str(UUID(str(c))) for c in (cliente_ids or [])})
    imovel_codigos = sorted({c.strip() for c in (imovel_codigos or []) if c and c.strip()})
    if todos and (cliente_ids or imovel_codigos):
        raise ValidationError_("use `todos` OU `cliente_ids`/`imovel_codigos`, nunca os dois", field="todos")
    if not todos and not cliente_ids and not imovel_codigos:
        raise ValidationError_("informe cliente_ids, imovel_codigos ou todos=true", field="cliente_ids")
    plano = Plano(etapa=_etapa_pedida(cliente_ids, todos) if (cliente_ids or todos) else None)
    if imovel_codigos:
        plano.imovel = {
            "imovel_codigos": imovel_codigos,
            "status": "sem_regra_de_movimento",
            "motivo": "nenhum documento de tipo do imóvel é guardado fora da caixa do imóvel pelos escritores desta "
                      "etapa; a regra chega com a migração dos uploads do checklist de venda (processos/pré-venda).",
        }
    if not (cliente_ids or todos):
        return plano

    if todos:
        legado = _legado(client, org_id, None)
        dono = _atendimentos(client, org_id, ids=sorted({str(r["atendimento_id"]) for r in legado}))
    else:
        dono = _atendimentos(client, org_id, cliente_ids=cliente_ids)
        legado = _legado(client, org_id, sorted(dono))
    pessoas = sorted({dono[str(r["atendimento_id"])] for r in legado if str(r["atendimento_id"]) in dono})
    da_pessoa_rows = table_reads.in_batched_rows(client, PESSOA_TABLE, org_id, "cliente_id", pessoas)
    por_pessoa: dict[str, list[dict]] = {}
    for p in da_pessoa_rows:
        if not p.get("deleted_at"):
            por_pessoa.setdefault(str(p["cliente_id"]), []).append(p)
    cache: dict[str, Optional[str]] = {}
    for r in sorted(legado, key=lambda x: (str(x.get("created_at") or ""), str(x["id"]))):
        cliente = dono.get(str(r["atendimento_id"]))
        if cliente is None:
            logger.error("documento_caixas_mover: documento %s sem pessoa no atendimento %s; não movido",
                         r["id"], r["atendimento_id"])
            continue
        existente = await _destino(storage, r, por_pessoa.get(cliente, []), cache)
        plano.linhas.append({
            "documento_id": str(r["id"]),
            "tipo_documento": r["tipo_documento"],
            "atendimento_id": str(r["atendimento_id"]),
            "cliente_id": cliente,
            "caixa": "pessoa",
            "destino": "duplicado" if existente else "novo",
            "destino_documento_id": str(existente["id"]) if existente else None,
        })
    return plano


def _mover_rpc(client: Any, params: dict) -> Any:
    return client.rpc(RPC_MOVER, params).execute().data


async def mover(
    client: Any, storage: StorageBackend, org_id: UUID, *,
    cliente_ids: Optional[list[str]] = None, imovel_codigos: Optional[list[str]] = None, todos: bool = False,
    confirmar: bool = False, por: Optional[UUID] = None,
    mover_um: Callable[[Any, dict], Any] = _mover_rpc,
) -> dict[str, Any]:
    """Dry run (default): the plan, ZERO writes. confirmar=True: the stage gate, then one RPC per row, then the
    run's `documento_caixa_lotes` fact. `mover_um` is the DI seam for the per-document transaction."""
    plano = await planejar(client, storage, org_id, cliente_ids=cliente_ids, imovel_codigos=imovel_codigos, todos=todos)
    if not confirmar or plano.etapa is None:
        return plano.para_api(confirmado=False)
    exigir_etapa(client, org_id, plano.etapa)
    lote_id = str(uuid4())
    movidos = 0
    for ln in plano.linhas:
        mover_um(client, {
            "p_org": str(org_id), "p_origem": ln["documento_id"], "p_cliente": ln["cliente_id"],
            "p_tipo": ln["tipo_documento"], "p_lote": lote_id, "p_por": str(por) if por else None,
            "p_destino_existente": ln["destino_documento_id"],
        })
        movidos += 1
    table_reads.table(client, documento_caixas.LOTES_TABLE).insert({
        "id": lote_id, "org_id": str(org_id), "etapa": plano.etapa,
        "cliente_ids": plano.cliente_ids if plano.etapa != "geral" else [],
        "pessoas": len(plano.cliente_ids), "documentos_movidos": movidos,
        "duplicados": sum(1 for ln in plano.linhas if ln["destino"] == "duplicado"),
        "por": str(por) if por else None,
    }).execute()
    return plano.para_api(confirmado=True, movidos=movidos, lote_id=lote_id)


__all__ = ["EtapaNaoLiberada", "Plano", "exigir_etapa", "mover", "planejar"]
