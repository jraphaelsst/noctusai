"""Move documents stored outside their owner box into it (`noctus.sw.documentos_para_caixa`).

Owner rule 2026-12-16, widened 2026-12-18 (`documento_caixas`): every document tipo has ONE owner box, and only what
belongs to the deal ITSELF stays on the deal ("os documentos relativos ao imóvel também vão para o imóvel. Fica na
negociação só o que for da negociação em si"). Two moves:

  person tipos on a deal (`atendimento_documentos`)               -> the PERSON (`cliente_documentos`)
      RPC `documento_mover_para_pessoa` (migration 435)
  imóvel tipos on a deal or on a person (`cliente_documentos`)   -> the NEGOTIATION'S IMÓVEL (`imovel_documentos`)
      RPC `documento_mover_para_imovel` (migration 435)

Each is ONE transaction per document: the same storage object (never copied, never deleted), the source kept as
provenance, the source row soft-deleted with a pointer to its destination, one `documento_movido` fact. Idempotent: a
moved row is never a candidate again, and the RPC returns the existing destination if asked twice.

Which imóvel (never guessed): a deal row -> its negotiation's `imovel_codigo`; a person row -> the negotiation of the
deal it came from (`atendimento_origem_id`), else the ONE imóvel across that person's negotiations. No imóvel, several
imóveis, or a código absent from `imovel_registry` => reported under `sem_imovel` with the reason, and NOT moved.

Duplicates: when the destination box already holds the same file (same tipo AND same storage path / origin, or same
tipo, same size and the same sha256), the source row is LINKED to it instead of copied (`duplicado`).

No staged gate (owner 2026-12-18, D-003 vetoed: "não quero criar regras que dificultem o uso agora"): any scope --
people, imóveis or `todos` -- runs when confirmed. Dry run stays the default, and every confirmed run is a
`documento_caixa_lotes` fact (scope + counts), as telemetry.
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
from app.modules.card_hub.proveniencia import fontes
from app.services import documento_caixas, table_reads

logger = logging.getLogger(__name__)

LEGADO_TABLE = "atendimento_documentos"
PESSOA_TABLE = "cliente_documentos"
IMOVEL_TABLE = "imovel_documentos"
NEGOCIO_TABLE = "atendimento_negociacao"
REGISTRO_TABLE = "imovel_registry"
RPC_PESSOA = "documento_mover_para_pessoa"
RPC_IMOVEL = "documento_mover_para_imovel"

#: The imóvel-box tipos (one catalog, `fontes.CAIXA_DO_TIPO`).
TIPOS_DO_IMOVEL: frozenset[str] = frozenset(fontes.tipos_da_caixa("imovel"))

#: Why a row with an imóvel tipo was left where it is.
SEM_NEGOCIO_COM_IMOVEL = "sem_negociacao_com_imovel"
VARIOS_IMOVEIS = "varios_imoveis"
IMOVEL_NAO_CADASTRADO = "imovel_nao_cadastrado"


@dataclass
class Plano:
    todos: bool = False
    imovel_codigos_pedidos: list[str] = field(default_factory=list)
    linhas: list[dict] = field(default_factory=list)
    sem_imovel: list[dict] = field(default_factory=list)

    @property
    def cliente_ids(self) -> list[str]:
        return sorted({ln["cliente_id"] for ln in self.linhas if ln.get("cliente_id")})

    @property
    def imovel_codigos(self) -> list[str]:
        return sorted({ln["imovel_codigo"] for ln in self.linhas if ln.get("imovel_codigo")})

    def para_api(self, *, confirmado: bool, movidos: int = 0, lote_id: Optional[str] = None) -> dict[str, Any]:
        duplicados = sum(1 for ln in self.linhas if ln["destino"] == "duplicado")
        return {
            "confirmado": confirmado,
            "lote_id": lote_id,
            "contagens": {
                "documentos": len(self.linhas),
                "novos": len(self.linhas) - duplicados,
                "duplicados": duplicados,
                "pessoas": len(self.cliente_ids),
                "imoveis": len(self.imovel_codigos),
                "movidos": movidos,
                "sem_imovel": len(self.sem_imovel),
            },
            "cliente_ids": self.cliente_ids,
            "imovel_codigos": self.imovel_codigos,
            "linhas": self.linhas,
            "sem_imovel": self.sem_imovel,
        }


def _vivo(r: dict) -> bool:
    return not r.get("deleted_at") and not r.get("movido_para_documento_id") and not r.get("movido_para_imovel_documento_id")


def _legado(client: Any, org_id: UUID, atendimento_ids: Optional[list[str]]) -> list[dict]:
    """Live, unmoved deal rows whose tipo belongs to the person or the imóvel box."""
    if atendimento_ids is not None:
        rows = table_reads.in_batched_rows(client, LEGADO_TABLE, org_id, "atendimento_id", atendimento_ids)
    else:
        rows = table_reads.paged_rows(client, LEGADO_TABLE, org_id)
    tipos = set(TIPOS_DA_PESSOA) | TIPOS_DO_IMOVEL
    return [r for r in rows if r.get("tipo_documento") in tipos and _vivo(r)]


def _da_pessoa_do_imovel(client: Any, org_id: UUID, cliente_ids: Optional[list[str]]) -> list[dict]:
    """Live, unmoved person rows whose tipo belongs to the imóvel box."""
    if cliente_ids is not None:
        rows = table_reads.in_batched_rows(client, PESSOA_TABLE, org_id, "cliente_id", cliente_ids)
    else:
        rows = table_reads.in_batched_rows(client, PESSOA_TABLE, org_id, "tipo_documento", sorted(TIPOS_DO_IMOVEL))
    return [r for r in rows if r.get("tipo_documento") in TIPOS_DO_IMOVEL and _vivo(r)]


def _atendimentos(client: Any, org_id: UUID, coluna: str, valores: list[str]) -> dict[str, str]:
    """atendimento id -> cliente id."""
    rows = table_reads.in_batched_rows(client, "atendimentos", org_id, coluna, valores, select="id,cliente_id")
    return {str(r["id"]): str(r["cliente_id"]) for r in rows if r.get("cliente_id")}


def _negocios(client: Any, org_id: UUID, coluna: str, valores: list[str]) -> dict[str, Optional[str]]:
    """atendimento id -> the negotiation's imovel_codigo (None when the deal names no imóvel)."""
    rows = table_reads.in_batched_rows(client, NEGOCIO_TABLE, org_id, coluna, valores, select="atendimento_id,imovel_codigo",
                                       order_col="atendimento_id")  # keyed on atendimento_id: no `id` column
    return {str(r["atendimento_id"]): canonico(r.get("imovel_codigo")) for r in rows}


def canonico(codigo: Any) -> Optional[str]:
    """The registry's form of a código (`imovel_hub.vinculo_legal.codigos_leitura`: stripped, upper-case)."""
    texto = str(codigo or "").strip().upper()
    return texto or None


def _cadastrados(client: Any, org_id: UUID, codigos: set[str]) -> set[str]:
    rows = table_reads.in_batched_rows(client, REGISTRO_TABLE, org_id, "codigo_canonical", sorted(codigos),
                                       select="codigo_canonical", order_col="codigo_canonical")
    return {str(r["codigo_canonical"]) for r in rows}


async def _sha(storage: StorageBackend, key: str, cache: dict[str, Optional[str]]) -> Optional[str]:
    if key not in cache:
        blob = await storage.get(bucket=BUCKET, key=key)
        cache[key] = hashlib.sha256(blob.data).hexdigest() if blob is not None else None
    return cache[key]


async def _destino(storage: StorageBackend, origem: dict, na_caixa: list[dict],
                   cache: dict[str, Optional[str]]) -> Optional[dict]:
    """The box row already holding the same file, else None."""
    mesmos = [p for p in na_caixa if p["tipo_documento"] == origem["tipo_documento"]]
    for p in mesmos:
        if p.get("storage_path") == origem.get("storage_path") or p.get("documento_origem_id") == origem["id"]:
            return p
    for p in mesmos:
        if p.get("tamanho_bytes") == origem.get("tamanho_bytes"):
            a = await _sha(storage, origem["storage_path"], cache)
            if a is not None and a == await _sha(storage, p["storage_path"], cache):
                return p
    return None


def _agrupar(rows: list[dict], chave: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in rows:
        if not r.get("deleted_at"):
            out.setdefault(str(r[chave]), []).append(r)
    return out


def _ordem(r: dict) -> tuple[str, str]:
    return (str(r.get("created_at") or ""), str(r["id"]))


async def planejar(
    client: Any, storage: StorageBackend, org_id: UUID, *,
    cliente_ids: Optional[list[str]] = None, imovel_codigos: Optional[list[str]] = None, todos: bool = False,
) -> Plano:
    """READ-ONLY: every row that would move, its box, its target, whether it is a duplicate, and what stays put."""
    cliente_ids = sorted({str(UUID(str(c))) for c in (cliente_ids or [])})
    imovel_codigos = sorted({c for c in (canonico(x) for x in (imovel_codigos or [])) if c})
    if todos and (cliente_ids or imovel_codigos):
        raise ValidationError_("use `todos` OU `cliente_ids`/`imovel_codigos`, nunca os dois", field="todos")
    if not todos and not cliente_ids and not imovel_codigos:
        raise ValidationError_("informe cliente_ids, imovel_codigos ou todos=true", field="cliente_ids")
    plano = Plano(todos=todos, imovel_codigos_pedidos=imovel_codigos)

    # 1. The deals in scope (atendimento -> pessoa) and their rows.
    if todos:
        legado = _legado(client, org_id, None)
        pessoa_imovel = _da_pessoa_do_imovel(client, org_id, None)
        dono = _atendimentos(client, org_id, "id", sorted({str(r["atendimento_id"]) for r in legado}))
    else:
        dono = _atendimentos(client, org_id, "cliente_id", cliente_ids) if cliente_ids else {}
        if imovel_codigos:
            do_imovel = _negocios(client, org_id, "imovel_codigo", imovel_codigos)
            dono |= _atendimentos(client, org_id, "id", sorted(do_imovel))
        legado = _legado(client, org_id, sorted(dono))
        pessoas_no_escopo = sorted(set(cliente_ids) | set(dono.values()))
        pessoa_imovel = _da_pessoa_do_imovel(client, org_id, pessoas_no_escopo)

    # 2. Every deal of every person holding an imóvel-tipo row, and each deal's imóvel.
    pessoas_imovel = sorted({str(r["cliente_id"]) for r in pessoa_imovel})
    if pessoas_imovel:
        dono |= _atendimentos(client, org_id, "cliente_id", pessoas_imovel)
    negocio = _negocios(client, org_id, "atendimento_id", sorted(dono)) if dono else {}
    deals_da_pessoa: dict[str, set[str]] = {}
    for aid, cid in dono.items():
        deals_da_pessoa.setdefault(cid, set()).add(aid)

    def _imovel_do_deal(aid: str) -> tuple[Optional[str], Optional[str], list[str]]:
        codigo = negocio.get(aid)
        return (codigo, None, []) if codigo else (None, SEM_NEGOCIO_COM_IMOVEL, [])

    def _imovel_da_pessoa(r: dict) -> tuple[Optional[str], Optional[str], list[str]]:
        origem = r.get("atendimento_origem_id")
        if origem:
            return _imovel_do_deal(str(origem))
        codigos = sorted({negocio[a] for a in deals_da_pessoa.get(str(r["cliente_id"]), set()) if negocio.get(a)})
        if len(codigos) == 1:
            return codigos[0], None, []
        return None, (VARIOS_IMOVEIS if codigos else SEM_NEGOCIO_COM_IMOVEL), codigos

    # 3. Resolve each imóvel-tipo row to ONE imóvel, or report it.
    candidatas: list[tuple[str, dict, Optional[str], Optional[str], list[str]]] = []
    for r in sorted(legado, key=_ordem):
        if r["tipo_documento"] in TIPOS_DO_IMOVEL:
            candidatas.append((LEGADO_TABLE, r, *_imovel_do_deal(str(r["atendimento_id"]))))
    for r in sorted(pessoa_imovel, key=_ordem):
        candidatas.append((PESSOA_TABLE, r, *_imovel_da_pessoa(r)))
    cadastrados = _cadastrados(client, org_id, {c[2] for c in candidatas if c[2]})
    if imovel_codigos:  # imóvel scope: what lands in (or was ambiguous around) these imóveis, plus the named people
        pedidos, pessoas_pedidas = set(imovel_codigos), set(cliente_ids)

        def _no_escopo(c: tuple) -> bool:
            tabela, r, codigo, _motivo, candidatos = c
            cliente = str(r["cliente_id"]) if tabela == PESSOA_TABLE else dono.get(str(r["atendimento_id"]))
            return cliente in pessoas_pedidas or codigo in pedidos or bool(pedidos & set(candidatos))

        candidatas = [c for c in candidatas if _no_escopo(c)]

    na_imovel = _agrupar(
        table_reads.in_batched_rows(client, IMOVEL_TABLE, org_id, "codigo", sorted(cadastrados)) if cadastrados else [],
        "codigo",
    )
    cache: dict[str, Optional[str]] = {}
    for tabela, r, codigo, motivo, candidatos in candidatas:
        cliente = str(r["cliente_id"]) if tabela == PESSOA_TABLE else dono.get(str(r["atendimento_id"]))
        atendimento = str(r.get("atendimento_id") or r.get("atendimento_origem_id") or "") or None
        if codigo and codigo not in cadastrados:
            codigo, motivo, candidatos = None, IMOVEL_NAO_CADASTRADO, [codigo]
        if codigo is None:
            plano.sem_imovel.append({
                "documento_id": str(r["id"]), "origem_tabela": tabela, "tipo_documento": r["tipo_documento"],
                "cliente_id": cliente, "atendimento_id": atendimento, "motivo": motivo,
                "candidatos": [c for c in candidatos if c],
            })
            continue
        existente = await _destino(storage, r, na_imovel.get(codigo, []), cache)
        plano.linhas.append({
            "documento_id": str(r["id"]), "origem_tabela": tabela, "tipo_documento": r["tipo_documento"],
            "atendimento_id": atendimento, "cliente_id": cliente, "caixa": "imovel", "imovel_codigo": codigo,
            "destino": "duplicado" if existente else "novo",
            "destino_documento_id": str(existente["id"]) if existente else None,
        })

    # 4. Person tipos on a deal -> the person (people / todos scope only: an imóvel scope moves into imóveis).
    if todos or cliente_ids:
        pessoais = [r for r in legado if r["tipo_documento"] in TIPOS_DA_PESSOA
                    and (todos or dono.get(str(r["atendimento_id"])) in set(cliente_ids))]
        pessoas = sorted({dono[str(r["atendimento_id"])] for r in pessoais if str(r["atendimento_id"]) in dono})
        por_pessoa = _agrupar(table_reads.in_batched_rows(client, PESSOA_TABLE, org_id, "cliente_id", pessoas)
                              if pessoas else [], "cliente_id")
        for r in sorted(pessoais, key=_ordem):
            cliente = dono.get(str(r["atendimento_id"]))
            if cliente is None:
                logger.error("documento_caixas_mover: documento %s sem pessoa no atendimento %s; não movido",
                             r["id"], r["atendimento_id"])
                continue
            existente = await _destino(storage, r, por_pessoa.get(cliente, []), cache)
            plano.linhas.append({
                "documento_id": str(r["id"]), "origem_tabela": LEGADO_TABLE, "tipo_documento": r["tipo_documento"],
                "atendimento_id": str(r["atendimento_id"]), "cliente_id": cliente, "caixa": "pessoa",
                "imovel_codigo": None, "destino": "duplicado" if existente else "novo",
                "destino_documento_id": str(existente["id"]) if existente else None,
            })
    return plano


def _mover_rpc(client: Any, rpc: str, params: dict) -> Any:
    return client.rpc(rpc, params).execute().data


async def mover(
    client: Any, storage: StorageBackend, org_id: UUID, *,
    cliente_ids: Optional[list[str]] = None, imovel_codigos: Optional[list[str]] = None, todos: bool = False,
    confirmar: bool = False, por: Optional[UUID] = None,
    mover_um: Callable[[Any, str, dict], Any] = _mover_rpc,
) -> dict[str, Any]:
    """Dry run (default): the plan, ZERO writes. confirmar=True: one RPC per row, then the run's
    `documento_caixa_lotes` fact. `mover_um` is the DI seam for the per-document transaction."""
    plano = await planejar(client, storage, org_id, cliente_ids=cliente_ids, imovel_codigos=imovel_codigos, todos=todos)
    if not confirmar:
        return plano.para_api(confirmado=False)
    lote_id = str(uuid4())
    por_txt = str(por) if por else None
    movidos = 0
    for ln in plano.linhas:
        if ln["caixa"] == "pessoa":
            mover_um(client, RPC_PESSOA, {
                "p_org": str(org_id), "p_origem": ln["documento_id"], "p_cliente": ln["cliente_id"],
                "p_tipo": ln["tipo_documento"], "p_lote": lote_id, "p_por": por_txt,
                "p_destino_existente": ln["destino_documento_id"],
            })
        else:
            mover_um(client, RPC_IMOVEL, {
                "p_org": str(org_id), "p_origem_tabela": ln["origem_tabela"], "p_origem": ln["documento_id"],
                "p_codigo": ln["imovel_codigo"], "p_tipo": ln["tipo_documento"], "p_lote": lote_id, "p_por": por_txt,
                "p_destino_existente": ln["destino_documento_id"],
            })
        movidos += 1
    table_reads.table(client, documento_caixas.LOTES_TABLE).insert({
        "id": lote_id, "org_id": str(org_id), "todos": plano.todos,
        "cliente_ids": [] if plano.todos else plano.cliente_ids,
        "imovel_codigos": [] if plano.todos else sorted(set(plano.imovel_codigos_pedidos) | set(plano.imovel_codigos)),
        "pessoas": len(plano.cliente_ids), "documentos_movidos": movidos,
        "duplicados": sum(1 for ln in plano.linhas if ln["destino"] == "duplicado"),
        "sem_imovel": len(plano.sem_imovel), "por": por_txt,
    }).execute()
    return plano.para_api(confirmado=True, movidos=movidos, lote_id=lote_id)


__all__ = ["IMOVEL_NAO_CADASTRADO", "Plano", "canonico", "SEM_NEGOCIO_COM_IMOVEL", "TIPOS_DO_IMOVEL", "VARIOS_IMOVEIS", "mover",
           "planejar"]
