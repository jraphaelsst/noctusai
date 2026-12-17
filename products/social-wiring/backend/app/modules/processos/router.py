"""`/api/assistant/processos` -- the processo_venda command/read API the assistant BFF drives (contract § 5). Tier `service`.

Every route sits behind the two-hop door (`deps.require_assistant_bff`): the platform token (hop 1, router-level guard) and the signed
user assertion (hop 2, per route, with the scope the route needs). Order of refusals (contract § 7): token 401 -> assertion 401 ->
scope/issuer 403 -> role / participation 403 -> idempotency -> body validation 422 -> state 409. Never a 404/422 where a 401/403 applies.

Deferred for the MVP, each answering a typed 501 `nao_implementado` to staff (and 403 to a corretor): documents, minuta text/versions,
pasta export, daily digest. NOC-REMEDIATE markers below name the destination.
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Optional

from fastapi import BackgroundTasks, Depends, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from noctusai_lib.api.access_tiers import access_tier, make_router

from . import catalog
from . import schemas
from .deps import ESCREVER, LER, get_cadastro_imovel, get_documentos, get_extracao, get_gerador_minuta, get_minuta, get_parceiras, get_partes, get_servico, guarda_hop1
from .leads_das_partes import PartesDaVenda
from .documentos import DocumentoServico
from .minuta import MinutaServico
from .extracao import ExtracaoServico
from .minuta_gerada import GeradorMinuta
from .domain import Caller
from .errors import DomainError, forbidden, invalid, lista_422
from .imoveis_manuais import CadastroImovel
from .parceiras import Parceiras
from .service import ProcessoServico, Resultado, chave_efetiva, corpo_hash

router = make_router(tier="service", guard=guarda_hop1, prefix="/api/assistant/processos", tags=["assistant-processos"])


# --------------------------------------------------------------------------- helpers


def _chave(request: Request, caller: Caller) -> str:
    """The caller's EFFECTIVE idempotency key (see `service.chave_efetiva`); the raw header must be a uuid."""
    raw = request.headers.get("Idempotency-Key")
    try:
        return chave_efetiva(caller.org_id, caller.user_id, str(uuid.UUID(str(raw))))
    except (ValueError, TypeError):
        raise invalid("idempotency_key_obrigatoria") from None


async def _corpo(request: Request) -> dict[str, Any]:
    raw = await request.body()
    if not raw.strip():
        return {}
    try:
        corpo = json.loads(raw)
    except ValueError:
        raise lista_422([{"loc": ["body"], "msg": "JSON inválido", "type": "json_invalid"}]) from None
    if not isinstance(corpo, dict):
        raise lista_422([{"loc": ["body"], "msg": "Esperado um objeto JSON", "type": "dict_type"}])
    return corpo


async def _responder(svc: ProcessoServico, res: Resultado) -> JSONResponse:
    return JSONResponse({"data": res.data}, status_code=res.status, headers={"Idempotent-Replayed": "true"} if res.replayed else None)


def _staff(caller: Caller) -> None:
    if not caller.is_staff:
        raise forbidden("papel_insuficiente", exige="staff")


# --------------------------------------------------------------------------- catalogs, pickers, notice preferences (literal paths first)


@router.get("/eu")
@access_tier("service")
async def get_eu(caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    """Who the SERVER says this user is in this module: `{user_id, nome, papel, capacidades}` (rev6 § 1.1)."""
    return {"data": await run_in_threadpool(svc.eu, caller)}


@router.get("/catalogo")
@access_tier("service")
async def get_catalogo(caller: Caller = Depends(LER)) -> dict[str, Any]:
    return {"data": catalog.catalogo(completo=caller.is_staff)}


@router.get("/configuracao")
@access_tier("service")
async def get_configuracao(caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    """rev8: the two org settings the module requires (default + post-sale responsible) and whether each is valid. A deploy check reads `data.validos`."""
    return {"data": await run_in_threadpool(svc.ler_configuracao, caller)}


@router.put("/configuracao")
@access_tier("service")
async def put_configuracao(request: Request, caller: Caller = Depends(ESCREVER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    """OWNER ONLY: the "Configurações" screen sets the default responsible, the post-sale responsible and who approves the contract
    (`versao_base` from GET; 409 `versao_desatualizada` on a stale one)."""
    return {"data": await run_in_threadpool(svc.definir_configuracao, caller, await _corpo(request))}


@router.get("/imoveis")
@access_tier("service")
async def get_imoveis(q: str = Query("", max_length=80), limit: int = Query(20, ge=1, le=20), caller: Caller = Depends(LER),
                      svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.imoveis, caller, q, limit)}


@router.post("/imoveis/manuais", status_code=201)
@access_tier("service")
async def post_imovel_manual(request: Request, caller: Caller = Depends(ESCREVER), svc: ProcessoServico = Depends(get_servico),
                             cadastro: CadastroImovel = Depends(get_cadastro_imovel)) -> dict[str, Any]:
    """The partner sale's property is not in the list: register it by hand (the existing manual captação) and answer the picker's row, so
    the screen can select it. Anyone who can register a proposal may (a corretor too)."""
    try:
        valores = schemas.ImovelCadastroIn.model_validate(await _corpo(request)).model_dump(mode="json", exclude_unset=True)
    except ValidationError as exc:
        raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
    codigo = await run_in_threadpool(cadastro.registrar, caller.org_id, valores, usuario_id=caller.user_id)
    imovel = await run_in_threadpool(svc.repo.ler_imovel, caller.org_id, codigo)
    if imovel is None:
        raise DomainError(503, "servico_indisponivel")
    return {"data": imovel}


@router.get("/parceiras")
@access_tier("service")
async def get_parceiras_lista(caller: Caller = Depends(LER), parceiras: Parceiras = Depends(get_parceiras)) -> dict[str, Any]:
    """The org's partner agencies (`[{id, nome}]` by name): the select of "Imóvel de parceiro" in the property registration."""
    itens = await run_in_threadpool(parceiras.listar, caller.org_id)
    return {"data": itens, "total": len(itens)}


@router.post("/parceiras")
@access_tier("service")
async def post_parceira(request: Request, caller: Caller = Depends(ESCREVER), parceiras: Parceiras = Depends(get_parceiras)) -> JSONResponse:
    """Adds a partner agency from the property registration (the name is enough). The same name -- ignoring case, accents and `&` -- answers
    the partner that already exists (200, `criada: false`) so the screen just selects it; a new one is 201. Anyone who can register a proposal may."""
    try:
        corpo = schemas.ParceiraIn.model_validate(await _corpo(request))
    except ValidationError as exc:
        raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
    feita = await run_in_threadpool(parceiras.cadastrar, caller.org_id, corpo.nome, usuario_id=caller.user_id)
    return JSONResponse({"data": feita}, status_code=201 if feita["criada"] else 200)


@router.get("/equipe")
@access_tier("service")
async def get_equipe(caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    itens = await run_in_threadpool(svc.equipe, caller)
    return {"data": itens, "total": len(itens)}


@router.get("/avisos/preferencias")
@access_tier("service")
async def get_preferencias(caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.ler_preferencias, caller)}


@router.put("/avisos/preferencias")
@access_tier("service")
async def put_preferencias(request: Request, caller: Caller = Depends(ESCREVER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.gravar_preferencias, caller, await _corpo(request))}


# NOC-REMEDIATE[resumo-diario]: the daily digest time/switch (owner only) + its scheduled send ride the notification organ -- 2026-12-19.
@router.get("/avisos/resumo-diario")
@access_tier("service")
async def get_resumo_diario(caller: Caller = Depends(LER)) -> JSONResponse:
    return _adiado(caller, "resumo-diario", dono=True)


@router.put("/avisos/resumo-diario")
@access_tier("service")
async def put_resumo_diario(caller: Caller = Depends(ESCREVER)) -> JSONResponse:
    return _adiado(caller, "resumo-diario", dono=True)


# --------------------------------------------------------------------------- financeiro (OWNER ONLY, D30/D36/D37)


@router.get("/financeiro/aliquota")
@access_tier("service")
async def get_aliquota(caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.ler_aliquota, caller)}


@router.put("/financeiro/aliquota")
@access_tier("service")
async def put_aliquota(request: Request, caller: Caller = Depends(ESCREVER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.definir_aliquota, caller, await _corpo(request))}


# --------------------------------------------------------------------------- list / create / reads


@router.get("/metricas")
@access_tier("service")
async def get_metricas(periodo: Optional[str] = Query(None, max_length=10), caller: Caller = Depends(LER),
                       svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    """rev8: the sales dashboard (staff only), straight from the event log. Declared before `/{pid}`: a literal path first."""
    return (await run_in_threadpool(svc.metricas, caller, periodo))


@router.get("")
@router.get("/")
@access_tier("service")
async def get_lista(filtro: str = Query("todos", max_length=20), etapa: Optional[str] = Query(None, max_length=40), q: Optional[str] = Query(None, max_length=200),
                    limit: int = Query(30, ge=1, le=100), cursor: Optional[str] = Query(None, max_length=200),
                    corretor: Optional[str] = Query(None, max_length=40), situacao: Optional[str] = Query(None, max_length=20),
                    status: Optional[str] = Query(None, max_length=400), pessoa: Optional[str] = Query(None, max_length=40),
                    caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    return await run_in_threadpool(lambda: svc.lista(caller, filtro=filtro, etapa=etapa, q=q, limite=limit, cursor=cursor, corretor=corretor,
                                                     situacao=situacao, status=status, pessoa=pessoa))


@router.post("")
@router.post("/")
@access_tier("service")
async def post_criar(request: Request, caller: Caller = Depends(ESCREVER), svc: ProcessoServico = Depends(get_servico)) -> JSONResponse:
    chave = _chave(request, caller)
    corpo = await _corpo(request)
    res = await run_in_threadpool(svc.criar, caller, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id))
    return await _responder(svc, res)


@router.get("/{pid}")
@access_tier("service")
async def get_ficha(pid: str, caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.ler_ficha, caller, pid)}


@router.get("/{pid}/status")
@access_tier("service")
async def get_status(pid: str, caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.ler_status, caller, pid)}


@router.get("/{pid}/historico")
@access_tier("service")
async def get_historico(pid: str, trilha: Optional[str] = Query(None, max_length=40), caller: Caller = Depends(LER),
                        svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    itens = await run_in_threadpool(svc.ler_historico, caller, pid, trilha)
    return {"data": itens, "total": len(itens)}


@router.get("/{pid}/comentarios")
@access_tier("service")
async def get_comentarios(pid: str, trilha: Optional[str] = Query(None, max_length=40), visibilidade: Optional[str] = Query(None, max_length=10),
                          caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    itens = await run_in_threadpool(svc.ler_comentarios, caller, pid, trilha, visibilidade)
    return {"data": itens, "total": len(itens)}


@router.get("/{pid}/propostas")
@access_tier("service")
async def get_propostas(pid: str, caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    itens = await run_in_threadpool(svc.ler_propostas, caller, pid)
    return {"data": itens, "total": len(itens)}


@router.get("/{pid}/participantes")
@access_tier("service")
async def get_participantes(pid: str, caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    itens = await run_in_threadpool(svc.ler_participantes, caller, pid)
    return {"data": itens, "total": len(itens)}


@router.post("/{pid}/visto")
@access_tier("service")
async def post_visto(pid: str, request: Request, caller: Caller = Depends(ESCREVER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    from .schemas import VistoIn

    corpo = await _corpo(request)
    exige = await run_in_threadpool(svc.exige_acesso, caller, pid)   # 403/404 before validation
    try:
        ate = VistoIn.model_validate(corpo).ate_versao
    except ValidationError as exc:
        raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
    del exige
    return {"data": await run_in_threadpool(svc.visto, caller, pid, ate)}


@router.get("/{pid}/financeiro")
@access_tier("service")
async def get_financeiro(pid: str, caller: Caller = Depends(LER), svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(svc.ler_financeiro, caller, pid)}


@router.put("/{pid}/financeiro")
@access_tier("service")
async def put_financeiro(pid: str, request: Request, caller: Caller = Depends(ESCREVER), svc: ProcessoServico = Depends(get_servico)) -> JSONResponse:
    chave = _chave(request, caller)
    corpo = await _corpo(request)
    res = await run_in_threadpool(svc.gravar_financeiro, caller, pid, corpo, chave, corpo_hash("PUT", request.url.path, corpo, caller.user_id))
    return await _responder(svc, res)


@router.get("/{pid}/financeiro/historico")
@access_tier("service")
async def get_financeiro_historico(pid: str, limit: int = Query(50, ge=1, le=200), caller: Caller = Depends(LER),
                                   svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    itens = await run_in_threadpool(svc.historico_financeiro, caller, pid, limit)
    return {"data": itens, "total": len(itens)}


# --------------------------------------------------------------------------- commands


@router.post("/{pid}/comandos/{evento}")
@access_tier("service")
async def post_comando(pid: str, evento: str, request: Request, caller: Caller = Depends(ESCREVER),
                       svc: ProcessoServico = Depends(get_servico)) -> JSONResponse:
    chave = _chave(request, caller)
    corpo = await _corpo(request)
    res = await run_in_threadpool(svc.comando, caller, pid, evento, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id))
    return await _responder(svc, res)


# --------------------------------------------------------------------------- documents (staff only; contract 5.9)


@router.get("/{pid}/documentos")
@access_tier("service")
async def get_documentos_lista(pid: str, trilha: Optional[str] = Query(None, max_length=40), evidencia: Optional[str] = Query(None, max_length=40),
                               caller: Caller = Depends(LER), docs: DocumentoServico = Depends(get_documentos)) -> dict[str, Any]:
    itens = await run_in_threadpool(docs.listar, caller, pid, trilha, evidencia)
    return {"data": itens, "total": len(itens)}


@router.get("/{pid}/documentos/coleta")
@access_tier("service")
async def get_documentos_coleta(pid: str, caller: Caller = Depends(LER), docs: DocumentoServico = Depends(get_documentos)) -> dict[str, Any]:
    """What the upload form needs to say who should have collected a document: the broker roster, this case's broker on it, the channels."""
    return {"data": await run_in_threadpool(docs.coleta, caller, pid)}


@router.post("/{pid}/documentos/uploads")
@access_tier("service")
async def post_documento_uploads(pid: str, request: Request, caller: Caller = Depends(ESCREVER), docs: DocumentoServico = Depends(get_documentos),
                                 svc: ProcessoServico = Depends(get_servico)) -> JSONResponse:
    chave = _chave(request, caller)
    corpo = await _corpo(request)
    res = await run_in_threadpool(docs.iniciar, caller, pid, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id))
    return await _responder(svc, res)


@router.post("/{pid}/documentos/marcas")
@access_tier("service")
async def post_documento_marca(pid: str, request: Request, caller: Caller = Depends(ESCREVER), docs: DocumentoServico = Depends(get_documentos)) -> dict[str, Any]:
    chave = _chave(request, caller)
    return {"data": await run_in_threadpool(docs.marcar, caller, pid, await _corpo(request), chave)}


@router.put("/{pid}/documentos/{doc}/conteudo")
@access_tier("service")
async def put_documento_conteudo(pid: str, doc: str, request: Request, caller: Caller = Depends(ESCREVER),
                                 docs: DocumentoServico = Depends(get_documentos)) -> dict[str, Any]:
    dados = await request.body()
    return {"data": await run_in_threadpool(docs.conteudo, caller, pid, doc, dados, request.headers.get("content-type"))}


@router.post("/{pid}/documentos/{doc}/confirmar")
@access_tier("service")
async def post_documento_confirmar(pid: str, doc: str, request: Request, tarefas: BackgroundTasks, caller: Caller = Depends(ESCREVER),
                                   docs: DocumentoServico = Depends(get_documentos),
                                   ext: ExtracaoServico = Depends(get_extracao)) -> dict[str, Any]:
    """Confirming a document of an extractable category also starts its reading (in the background, after the answer)."""
    chave = _chave(request, caller)
    data = await run_in_threadpool(docs.confirmar, caller, pid, doc, chave)
    job = await run_in_threadpool(ext.solicitar, caller, pid, doc)
    if job is not None:
        tarefas.add_task(ext.executar, job)
    return {"data": {**data, "extracao": "em_andamento" if job is not None else None}}


@router.get("/{pid}/documentos/{doc}/extracao")
@access_tier("service")
async def get_documento_extracao(pid: str, doc: str, caller: Caller = Depends(LER), ext: ExtracaoServico = Depends(get_extracao)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(ext.ler, caller, pid, doc)}


@router.post("/{pid}/documentos/{doc}/extracao")
@access_tier("service")
async def post_documento_extracao(pid: str, doc: str, request: Request, tarefas: BackgroundTasks, caller: Caller = Depends(ESCREVER),
                                  ext: ExtracaoServico = Depends(get_extracao)) -> JSONResponse:
    """Read the document again (a failed or doubtful reading). A new extraction; the previous one stays recorded."""
    _chave(request, caller)
    job = await run_in_threadpool(ext.solicitar, caller, pid, doc, nova=True)
    tarefas.add_task(ext.executar, job)
    return JSONResponse({"data": {"documento_id": doc, "extracao_id": job["extracao_id"], "situacao": "em_andamento"}}, status_code=202,
                        background=tarefas)


@router.get("/{pid}/partes/dados")
@access_tier("service")
async def get_dados_das_partes(pid: str, caller: Caller = Depends(LER), ext: ExtracaoServico = Depends(get_extracao)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(ext.dados_das_partes, caller, pid)}


@router.get("/{pid}/partes/leads")
@access_tier("service")
async def get_partes_leads(pid: str, caller: Caller = Depends(LER), partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """Each party of the sale and the Social Wiring person (lead) it is linked to, masked (staff only)."""
    return {"data": await run_in_threadpool(partes.vinculos, caller, pid)}


@router.get("/{pid}/partes/leads/busca")
@access_tier("service")
async def get_partes_leads_busca(pid: str, q: Optional[str] = Query(default=None, max_length=120), caller: Caller = Depends(LER),
                                 partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """The dropdown of people of the org matching a name, phone, e-mail, CPF or RG; masked (staff only)."""
    return {"data": await run_in_threadpool(partes.buscar, caller, pid, q)}


@router.post("/{pid}/partes/leads/cadastro", status_code=201)
@access_tier("service")
async def post_partes_leads_cadastro(pid: str, request: Request, caller: Caller = Depends(ESCREVER), partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """Nobody found: create the person IN Social Wiring (a manual lead about the sale's property) and answer it, masked, to be linked."""
    corpo = await _corpo(request)
    return {"data": await run_in_threadpool(partes.cadastrar, caller, pid, corpo)}


@router.get("/{pid}/partes/envolvidos")
@access_tier("service")
async def get_partes_envolvidos(pid: str, caller: Caller = Depends(LER), partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """Everyone of the sale and their role (parties with spouse / procuradores / representantes, anuentes, intervenientes), the
    qualification warnings and the spouses seen in other sales (a suggestion); masked (staff only)."""
    return {"data": await run_in_threadpool(partes.envolvidos, caller, pid)}


@router.get("/{pid}/partes/empresas/busca")
@access_tier("service")
async def get_partes_empresas_busca(pid: str, q: Optional[str] = Query(default=None, max_length=120), caller: Caller = Depends(LER),
                                    partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """The dropdown of companies of the org matching a razão social, nome fantasia or CNPJ (staff only)."""
    return {"data": await run_in_threadpool(partes.buscar_empresas, caller, pid, q)}


@router.post("/{pid}/partes/empresas/cadastro", status_code=201)
@access_tier("service")
async def post_partes_empresas_cadastro(pid: str, request: Request, caller: Caller = Depends(ESCREVER),
                                        partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """No company found: create it IN Social Wiring by its CNPJ (validated) and razão social, answered to be linked (staff only)."""
    corpo = await _corpo(request)
    return {"data": await run_in_threadpool(partes.cadastrar_empresa, caller, pid, corpo)}


@router.get("/{pid}/partes/leads/certidoes-soltas")
@access_tier("service")
async def get_certidoes_soltas(pid: str, caller: Caller = Depends(LER), partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """Certidão consultas attached to nobody whose CPF/CNPJ or name matches a linked person: offered, never attached by itself (staff)."""
    return {"data": await run_in_threadpool(partes.certidoes_soltas, caller, pid)}


@router.post("/{pid}/partes/leads/certidoes-soltas/{consulta_id}/vincular")
@access_tier("service")
async def post_vincular_certidao_solta(pid: str, consulta_id: str, request: Request, caller: Caller = Depends(ESCREVER),
                                       partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """The team confirms whose an offered consulta is: attached through SW's own link (staff)."""
    corpo = await _corpo(request)
    return {"data": await run_in_threadpool(partes.vincular_certidao, caller, pid, consulta_id, corpo)}


@router.get("/{pid}/documentos-dos-leads")
@access_tier("service")
async def get_documentos_dos_leads(pid: str, caller: Caller = Depends(LER), partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """The checklist rows the files SW holds for the linked people answer, with the files (staff only)."""
    return {"data": await run_in_threadpool(partes.documentos, caller, pid)}


@router.post("/{pid}/documentos-dos-leads/{origem}/{doc}/acesso")
@access_tier("service")
async def post_documento_do_lead_acesso(pid: str, origem: str, doc: str, caller: Caller = Depends(ESCREVER),
                                        partes: PartesDaVenda = Depends(get_partes)) -> dict[str, Any]:
    """A short-lived link to one file of a person linked to this sale (the access logged like on SW's own screens)."""
    achado = await run_in_threadpool(partes.documento, caller, pid, origem, doc)
    try:
        return {"data": await partes.leads.acesso(caller.org_id, achado, caller.user_id)}
    except LookupError:
        raise DomainError(404, "documento_do_lead_nao_encontrado") from None


@router.post("/{pid}/partes/{parte}/dados")
@access_tier("service")
async def post_dados_da_parte(pid: str, parte: str, request: Request, caller: Caller = Depends(ESCREVER),
                              ext: ExtracaoServico = Depends(get_extracao), svc: ProcessoServico = Depends(get_servico)) -> JSONResponse:
    chave = _chave(request, caller)
    corpo = await _corpo(request)
    res = await run_in_threadpool(ext.confirmar, caller, pid, parte, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id))
    return await _responder(svc, res)


@router.post("/{pid}/documentos/{doc}/acesso")
@access_tier("service")
async def post_documento_acesso(pid: str, doc: str, caller: Caller = Depends(ESCREVER), docs: DocumentoServico = Depends(get_documentos)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(docs.acesso, caller, pid, doc)}


# --------------------------------------------------------------------------- minuta (staff only; D25/D33)


@router.get("/{pid}/minuta")
@access_tier("service")
async def get_minuta_atual(pid: str, caller: Caller = Depends(LER), m: MinutaServico = Depends(get_minuta)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(m.atual, caller, pid)}


@router.get("/{pid}/minuta/versoes")
@access_tier("service")
async def get_minuta_versoes(pid: str, caller: Caller = Depends(LER), m: MinutaServico = Depends(get_minuta)) -> dict[str, Any]:
    itens = await run_in_threadpool(m.versoes, caller, pid)
    return {"data": itens, "total": len(itens)}


@router.get("/{pid}/minuta/comparar")
@access_tier("service")
async def get_minuta_comparar(pid: str, de: int = Query(..., ge=1), para: int = Query(..., ge=1), caller: Caller = Depends(LER),
                              m: MinutaServico = Depends(get_minuta)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(m.comparar, caller, pid, de, para)}


@router.get("/{pid}/minuta/versoes/{n}")
@access_tier("service")
async def get_minuta_versao(pid: str, n: int, caller: Caller = Depends(LER), m: MinutaServico = Depends(get_minuta)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(m.versao, caller, pid, n)}


@router.post("/{pid}/minuta/versoes")
@access_tier("service")
async def post_minuta_versao(pid: str, request: Request, caller: Caller = Depends(ESCREVER), m: MinutaServico = Depends(get_minuta),
                             svc: ProcessoServico = Depends(get_servico)) -> JSONResponse:
    chave = _chave(request, caller)
    corpo = await _corpo(request)
    res = await run_in_threadpool(m.criar_versao, caller, pid, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id))
    return await _responder(svc, res)


@router.get("/{pid}/atendimentos")
@access_tier("service")
async def get_atendimentos(pid: str, q: Optional[str] = Query(default=None, max_length=120), caller: Caller = Depends(LER),
                           svc: ProcessoServico = Depends(get_servico)) -> dict[str, Any]:
    """The card_hub atendimento this sale is linked to, and the ones the team may pick (staff only)."""
    return {"data": await run_in_threadpool(svc.atendimentos_da_venda, caller, pid, q)}


@router.get("/{pid}/documentos-do-atendimento")
@access_tier("service")
async def get_documentos_do_atendimento(pid: str, caller: Caller = Depends(LER), g: GeradorMinuta = Depends(get_gerador_minuta)) -> dict[str, Any]:
    """The checklist rows the linked atendimento already answers (staff only). Apart from the case read, which must stay fast."""
    return {"data": await run_in_threadpool(g.documentos_do_atendimento, caller, pid)}


@router.get("/{pid}/minuta/prontidao")
@access_tier("service")
async def get_minuta_prontidao(pid: str, caller: Caller = Depends(LER), g: GeradorMinuta = Depends(get_gerador_minuta)) -> dict[str, Any]:
    return {"data": await run_in_threadpool(g.prontidao, caller, pid)}


@router.post("/{pid}/minuta/gerar")
@access_tier("service")
async def post_minuta_gerar(pid: str, request: Request, caller: Caller = Depends(ESCREVER), g: GeradorMinuta = Depends(get_gerador_minuta),
                            svc: ProcessoServico = Depends(get_servico)) -> JSONResponse:
    chave = _chave(request, caller)
    corpo = await _corpo(request)
    res = await run_in_threadpool(g.gerar, caller, pid, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id))
    return await _responder(svc, res)


@router.post("/{pid}/minuta/comandos/minuta_redigida")
@access_tier("service")
async def post_minuta_redigida(pid: str, request: Request, caller: Caller = Depends(ESCREVER), m: MinutaServico = Depends(get_minuta),
                               svc: ProcessoServico = Depends(get_servico)) -> JSONResponse:
    chave = _chave(request, caller)
    corpo = await _corpo(request)
    res = await run_in_threadpool(m.redigir, caller, pid, corpo, chave, corpo_hash("POST", request.url.path, corpo, caller.user_id))
    return await _responder(svc, res)


# --------------------------------------------------------------------------- deferred (typed 501)

_DESTINOS = {
    "documentos": "NOC-REMEDIATE[processo-documento-remocao]: DELETE a pedido (D20) + ligar documento existente a etapa (contract 5.9) -- 2026-12-19",
    "minuta": "NOC-REMEDIATE[processo-minuta-apontamentos]: apontamentos + pdf da versao + envio as partes (contract 5.8) -- 2026-12-19; versions/compare/approval are live",
    "pasta": "NOC-REMEDIATE[processo-pasta-zip]: .zip export of an encerrado case, AAL2 (contract 5.9) -- 2026-12-19",
    "resumo-diario": "NOC-REMEDIATE[resumo-diario]: owner's daily digest (contract 5.12) -- 2026-12-19",
}


def _adiado(caller: Caller, recurso: str, *, dono: bool = False) -> JSONResponse:
    if (dono and not caller.is_dono) or (not dono and not caller.is_staff):
        raise forbidden("papel_insuficiente", exige="dono" if dono else "staff")
    return JSONResponse({"detail": "Recurso ainda não disponível.", "code": "nao_implementado", "recurso": recurso}, status_code=501)


@router.get("/{pid}/minuta/apontamentos")
@router.get("/{pid}/pasta/{x}")
@access_tier("service")
async def get_adiado(request: Request, pid: str, caller: Caller = Depends(LER)) -> JSONResponse:
    path = request.url.path
    return _adiado(caller, "minuta" if "/minuta" in path else ("pasta" if "/pasta" in path else "documentos"))


@router.post("/{pid}/documentos/{doc}/vincular")
@router.post("/{pid}/minuta/versoes/{n}/pdf")
@router.post("/{pid}/minuta/comandos/{evento}")
@router.post("/{pid}/pasta/exportar")
@router.post("/{pid}/pasta/{x}/acesso")
@router.delete("/{pid}/documentos/{doc}")
@access_tier("service")
async def escrever_adiado(request: Request, pid: str, caller: Caller = Depends(ESCREVER)) -> JSONResponse:
    path = request.url.path
    return _adiado(caller, "minuta" if "/minuta" in path else ("pasta" if "/pasta" in path else "documentos"))
