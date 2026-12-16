"""The rest of `/api/assistant/leads`: editing a row of the table, the options of its filters, and the canais / atendentes the owner keeps
(with their apelidos, the spellings that mean the same canal or person). Same door, tier and errors as `router.py`; every step is the
existing leads service -- this file only shapes the two dimensions alike: `{id, nome, ativo, apelidos: [{id, texto}]}`.

There is no delete of a canal / atendente on purpose: switching one off keeps the history of the leads that point to it.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional
from uuid import UUID

from fastapi import BackgroundTasks, Depends
from fastapi.concurrency import run_in_threadpool
from pydantic import Field

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.access_tiers import access_tier, make_router

from app.modules.imovel_hub import atendimento_imoveis_service
from app.modules.leads.deps import get_leads_client
from app.modules.leads.relatorios.porta import DomainError, org_de, plano, so_dono, so_equipe
from app.modules.leads.routers.leads import get_person_layer_sweep
from app.modules.leads.schemas import LeadOut, LeadUpdate
from app.modules.leads.seed_data import normalize_alias
from app.modules.leads.services import atendentes_service, dimensions_service, leads_service
from app.modules.leads.services.query import iter_leads_rows
from app.modules.pre_venda.deps import ESCREVER, LER, guarda_hop1
from app.modules.pre_venda.domain import Caller

router = make_router(tier="service", guard=guarda_hop1, prefix="/api/assistant/leads", tags=["assistant-leads"])

#: a canal the owner creates by hand is one they chose: never the catalogue's "outro" bucket, which flags every lead for review
_CATEGORIA_NOVA = "direto"


class ItemNovo(StrictHttpModel):
    nome: str = Field(max_length=80)


class ItemEdicao(StrictHttpModel):
    nome: Optional[str] = Field(default=None, max_length=80)
    ativo: Optional[bool] = None


class ApelidoNovo(StrictHttpModel):
    texto: str = Field(max_length=120)
    item_id: UUID


@dataclass(frozen=True)
class Dimensao:
    """One dimension of the leads table: its service functions and the names of its columns."""

    nome: str                        # column holding the visible name
    raw: str                         # column of `leads` with the text as it was typed
    id_no_lead: str
    id_no_apelido: str
    listar: Callable[..., list[dict]]
    criar: Callable[..., dict]
    editar: Callable[..., Optional[dict]]
    apelidos: Callable[..., list[dict]]
    criar_apelido: Callable[..., dict]
    tirar_apelido: Callable[..., bool]
    ja_existe: str

    def criar_um(self, client: Any, org: UUID, nome: str) -> dict:
        extra = {"categoria": _CATEGORIA_NOVA} if self.nome == "label" else {}
        return self.criar(client, org, **{self.nome: nome}, **extra)


CANAIS = Dimensao(
    nome="label", raw="origem_raw", id_no_lead="origem_id", id_no_apelido="source_id", listar=dimensions_service.list_sources,
    criar=dimensions_service.create_source, editar=dimensions_service.update_source, apelidos=dimensions_service.list_source_aliases,
    criar_apelido=dimensions_service.create_source_alias, tirar_apelido=dimensions_service.delete_source_alias,
    ja_existe="Já existe um canal com este nome.",
)
ATENDENTES = Dimensao(
    nome="nome", raw="atendente_raw", id_no_lead="atendente_id", id_no_apelido="atendente_id", listar=atendentes_service.list_atendentes,
    criar=atendentes_service.create_atendente, editar=atendentes_service.update_atendente, apelidos=atendentes_service.list_aliases,
    criar_apelido=atendentes_service.create_alias, tirar_apelido=atendentes_service.delete_alias,
    ja_existe="Já existe um atendente com este nome.",
)


# ------------------------------------------------------------------------------------------------------------------ row edit
def _conferir_referencias(client: Any, org: UUID, patch: dict[str, Any]) -> dict:
    """The canal / atendente / corretor sent must be of THIS org: the foreign key alone would accept another org's row."""
    refs = leads_service.build_refs(client, org)
    for campo, mapa in (("origem_id", "sources_by_id"), ("atendente_id", "atendentes_by_id"), ("corretor_id", "corretores_by_id")):
        if patch.get(campo) is not None and str(patch[campo]) not in {str(k) for k in refs[mapa]}:
            raise DomainError(422, "campo_invalido", "Escolha uma opção da lista.", campo=campo)
    return refs


@router.patch("/{lead_id}")
@access_tier("service")
async def editar_lead(
    lead_id: UUID, body: LeadUpdate, background: BackgroundTasks, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client),
    sweep: Any = Depends(get_person_layer_sweep),
) -> dict[str, Any]:
    """Edit a row of the table: only the keys sent change, `null` clears one. Same service as `PATCH /api/leads/{id}`."""
    so_equipe(caller)
    org = org_de(caller)

    def _editar() -> dict[str, Any]:
        patch = body.model_dump(mode="json", exclude_unset=True)
        if "data_entrada" in patch and patch["data_entrada"] is None:
            raise DomainError(422, "campo_invalido", "Informe a data em que o lead entrou.", campo="data_entrada")
        if leads_service.get_lead(client, org, lead_id) is None:
            raise DomainError(404, "nao_encontrado", "Lead não encontrado.")
        refs = _conferir_referencias(client, org, patch)
        if patch.get("codigo_imovel"):
            patch["codigo_imovel"] = plano(atendimento_imoveis_service.resolver_codigo_para_lead, client, org, patch["codigo_imovel"])
        row = plano(leads_service.update_lead, client, org, lead_id, patch)
        if row is None:
            raise DomainError(404, "nao_encontrado", "Lead não encontrado.")
        return LeadOut.model_validate(leads_service.resolve_lead_out(row, refs)).model_dump(mode="json")

    data = await run_in_threadpool(_editar)
    background.add_task(sweep)   # an edit changes the fields the person layer reads (name, phone): same pass as the web door
    return {"data": data}


# ------------------------------------------------------------------------------------------------------------------- options
@router.get("/opcoes")
@access_tier("service")
async def opcoes(caller: Caller = Depends(LER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    """What the filters and the forms choose from. The ones switched off come too (`ativo: false`): old leads still carry them."""
    so_equipe(caller)
    org = org_de(caller)

    def _ler() -> dict[str, Any]:
        def lista(rows: list[dict], nome: str) -> list[dict]:
            return [{"id": str(r["id"]), "label": r[nome], "ativo": r.get("ativo", True)} for r in rows]

        return {
            "canais": lista(dimensions_service.list_sources(client, org), "label"),
            "atendentes": lista(atendentes_service.list_atendentes(client, org), "nome"),
            "corretores": lista(dimensions_service.list_corretores(client, org), "nome"),
        }

    return {"data": await run_in_threadpool(_ler)}


# ------------------------------------------------------------------------------------------------- canais / atendentes (owner)
def _itens(d: Dimensao, client: Any, org: UUID) -> list[dict[str, Any]]:
    por_item: dict[str, list[dict[str, str]]] = {}
    for a in d.apelidos(client, org):
        por_item.setdefault(str(a[d.id_no_apelido]), []).append({"id": str(a["id"]), "texto": a["alias"]})
    for lista in por_item.values():
        lista.sort(key=lambda a: a["texto"].lower())
    return [
        {"id": str(r["id"]), "nome": r[d.nome], "ativo": r.get("ativo", True), "apelidos": por_item.get(str(r["id"]), [])}
        for r in d.listar(client, org)
    ]


def _item(d: Dimensao, client: Any, org: UUID, item_id: Any) -> dict[str, Any]:
    achado = next((i for i in _itens(d, client, org) if i["id"] == str(item_id)), None)
    if achado is None:
        raise DomainError(404, "nao_encontrado", "Não encontrado.")
    return achado


def _nao_reconhecidos(d: Dimensao, client: Any, org: UUID) -> list[dict[str, Any]]:
    """The texts typed in the old spreadsheet that point to nothing yet, most frequent first (spellings that only differ in case count once)."""
    grupos: dict[str, dict[str, Any]] = {}
    for r in iter_leads_rows(client, org, f"{d.raw}, {d.id_no_lead}"):
        texto = (r.get(d.raw) or "").strip()
        if texto and not r.get(d.id_no_lead):
            g = grupos.setdefault(normalize_alias(texto), {"texto": texto, "leads": 0})
            g["leads"] += 1
            g["texto"] = min(g["texto"], texto)   # one spelling stands for the group, the same one on every read
    return sorted(grupos.values(), key=lambda g: (-g["leads"], g["texto"]))


def _nome_livre(d: Dimensao, client: Any, org: UUID, nome: str, *, menos: Optional[str] = None) -> str:
    nome = " ".join(nome.split())
    if not nome:
        raise DomainError(422, "campo_invalido", "Escreva o nome.", campo="nome")
    norma = normalize_alias(nome)
    if any(normalize_alias(str(r[d.nome])) == norma and str(r["id"]) != menos for r in d.listar(client, org)):
        raise DomainError(409, "ja_existe", d.ja_existe, campo="nome")
    return nome


def _listar(d: Dimensao, client: Any, org: UUID) -> dict[str, Any]:
    return {"data": _itens(d, client, org), "nao_reconhecidos": _nao_reconhecidos(d, client, org)}


def _criar(d: Dimensao, client: Any, org: UUID, body: ItemNovo) -> dict[str, Any]:
    row = plano(d.criar_um, client, org, _nome_livre(d, client, org, body.nome))
    return {"data": _item(d, client, org, row["id"])}


def _editar_item(d: Dimensao, client: Any, org: UUID, item_id: UUID, body: ItemEdicao) -> dict[str, Any]:
    _item(d, client, org, item_id)
    patch: dict[str, Any] = {}
    if body.nome is not None:
        patch[d.nome] = _nome_livre(d, client, org, body.nome, menos=str(item_id))
    if body.ativo is not None:
        patch["ativo"] = body.ativo
    plano(d.editar, client, org, item_id, **patch)
    return {"data": _item(d, client, org, item_id)}


def _criar_apelido(d: Dimensao, client: Any, org: UUID, body: ApelidoNovo) -> dict[str, Any]:
    texto = " ".join(body.texto.split())
    if not texto:
        raise DomainError(422, "campo_invalido", "Escreva como aparece na planilha.", campo="texto")
    _item(d, client, org, body.item_id)
    norma = normalize_alias(texto)
    ligados = sum(g["leads"] for g in _nao_reconhecidos(d, client, org) if normalize_alias(g["texto"]) == norma)
    plano(d.criar_apelido, client, org, alias=texto, **{d.id_no_apelido: body.item_id})
    return {"data": _item(d, client, org, body.item_id), "leads_ligados": ligados}


def _tirar_apelido(d: Dimensao, client: Any, org: UUID, apelido_id: UUID) -> dict[str, Any]:
    """The spelling stops being recognised from now on; the leads already linked keep their canal / atendente."""
    dono = next((a for a in d.apelidos(client, org) if str(a["id"]) == str(apelido_id)), None)
    if dono is None or not d.tirar_apelido(client, org, apelido_id):
        raise DomainError(404, "nao_encontrado", "Não encontrado.")
    return {"data": _item(d, client, org, dono[d.id_no_apelido])}


@router.get("/canais")
@access_tier("service")
async def listar_canais(caller: Caller = Depends(LER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_listar, CANAIS, client, org_de(caller))


@router.post("/canais", status_code=201)
@access_tier("service")
async def criar_canal(body: ItemNovo, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_criar, CANAIS, client, org_de(caller), body)


@router.patch("/canais/{item_id}")
@access_tier("service")
async def editar_canal(item_id: UUID, body: ItemEdicao, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_editar_item, CANAIS, client, org_de(caller), item_id, body)


@router.post("/canais/apelidos", status_code=201)
@access_tier("service")
async def criar_apelido_de_canal(body: ApelidoNovo, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_criar_apelido, CANAIS, client, org_de(caller), body)


@router.delete("/canais/apelidos/{apelido_id}")
@access_tier("service")
async def tirar_apelido_de_canal(apelido_id: UUID, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_tirar_apelido, CANAIS, client, org_de(caller), apelido_id)


@router.get("/atendentes")
@access_tier("service")
async def listar_atendentes(caller: Caller = Depends(LER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_listar, ATENDENTES, client, org_de(caller))


@router.post("/atendentes", status_code=201)
@access_tier("service")
async def criar_atendente(body: ItemNovo, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_criar, ATENDENTES, client, org_de(caller), body)


@router.patch("/atendentes/{item_id}")
@access_tier("service")
async def editar_atendente(item_id: UUID, body: ItemEdicao, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_editar_item, ATENDENTES, client, org_de(caller), item_id, body)


@router.post("/atendentes/apelidos", status_code=201)
@access_tier("service")
async def criar_apelido_de_atendente(body: ApelidoNovo, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_criar_apelido, ATENDENTES, client, org_de(caller), body)


@router.delete("/atendentes/apelidos/{apelido_id}")
@access_tier("service")
async def tirar_apelido_de_atendente(apelido_id: UUID, caller: Caller = Depends(ESCREVER), client: Any = Depends(get_leads_client)) -> dict[str, Any]:
    so_dono(caller)
    return await run_in_threadpool(_tirar_apelido, ATENDENTES, client, org_de(caller), apelido_id)
