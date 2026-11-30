"""/api/agenda — Agenda (calendar) + Tarefas (tasks) + Google connections.

Every route is ``tier:org``: the org comes from the session (``get_current_user_org``, the router guard),
personal calendars / lists / connections are visible to their owner only, the org Google connection and the
org calendars/lists are managed by an org admin.
NOC-REMEDIATE[agenda-require-front]: gate with ``require_front('agenda', nivel)`` once the access_fronts organ
(ADR one-agentic-ops) ships — 2026-11-30.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Callable, Optional

from fastapi import Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import RedirectResponse
from noctusai_lib.api.access_tiers import make_router

from app.dependencies import coerce_org_uuid, get_current_user_org
from app.modules.agenda import schemas as s
from app.modules.agenda.conexoes import Conexoes, marca_de
from app.modules.agenda.deps import (
    ator_de,
    get_admin_check,
    get_agenda_service,
    get_credential_store,
    get_sync_client_factory,
)
from app.modules.agenda.google_sync import GoogleSync
from app.modules.agenda.recorrencia import iso, parse_dt
from app.modules.agenda.repo import ConflitoVersao, NaoEncontrado
from app.modules.agenda.service import AgendaErro, AgendaService
from app.routers._oauth_state import bind_browser, get_oauth_state_store, issue_oauth_state

router = make_router(tier="org", guard=get_current_user_org, prefix="/api/agenda", tags=["agenda"])


def _org(auth: Any) -> str:
    return str(coerce_org_uuid(auth[2]))


def _rodar(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except AgendaErro as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detalhe) from exc  # detail-safe: AgendaErro text is domain-authored pt-BR, never an exception message
    except ConflitoVersao as exc:
        raise HTTPException(status_code=409, detail="o item foi alterado por outra pessoa — recarregue e tente de novo") from exc
    except NaoEncontrado as exc:
        raise HTTPException(status_code=404, detail="item não encontrado") from exc


def _sem_nulos(m: Any, *excluir: str) -> dict:
    return {k: v for k, v in m.model_dump(exclude_unset=True, mode="json").items() if k not in excluir}


# ── calendars ────────────────────────────────────────────────────────────────
@router.get("/calendarios")
def listar_calendarios(auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service)):
    return {"itens": _rodar(lambda: svc.listar_calendarios(_org(auth), ator_de(auth)))}


@router.post("/calendarios", status_code=201)
def criar_calendario(body: s.CalendarioCriar, request: Request, auth: tuple = Depends(get_current_user_org),
                     svc: AgendaService = Depends(get_agenda_service), eh_admin: Callable = Depends(get_admin_check)):
    if body.escopo == "org" and not eh_admin(auth, request):
        raise HTTPException(status_code=403, detail="somente um administrador cria agendas da organização")
    return _rodar(lambda: svc.criar_calendario(_org(auth), ator_de(auth), body.model_dump(mode="json")))


@router.patch("/calendarios/{calendario_id}")
def atualizar_calendario(calendario_id: str, body: s.CalendarioAtualizar, request: Request,
                         auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service),
                         eh_admin: Callable = Depends(get_admin_check)):
    def run():
        org, ator = _org(auth), ator_de(auth)
        cal = svc._calendario(org, ator, calendario_id)  # noqa: SLF001
        mud = _sem_nulos(body, "versao")
        if cal["dono_tipo"] == "org" and not eh_admin(auth, request):
            raise AgendaErro(403, "somente um administrador altera agendas da organização")
        return svc.atualizar_calendario(org, ator, calendario_id, mud, body.versao)
    return _rodar(run)


@router.delete("/calendarios/{calendario_id}", status_code=204)
def arquivar_calendario(calendario_id: str, request: Request, auth: tuple = Depends(get_current_user_org),
                        svc: AgendaService = Depends(get_agenda_service), eh_admin: Callable = Depends(get_admin_check)):
    def run():
        org, ator = _org(auth), ator_de(auth)
        cal = svc._calendario(org, ator, calendario_id)  # noqa: SLF001
        if cal["dono_tipo"] == "org" and not eh_admin(auth, request):
            raise AgendaErro(403, "somente um administrador arquiva agendas da organização")
        svc.arquivar_calendario(org, ator, calendario_id)
    _rodar(run)


# ── events ───────────────────────────────────────────────────────────────────
@router.get("/compromissos")
def janela(inicio: datetime = Query(...), fim: datetime = Query(...), calendario_id: Optional[list[str]] = Query(default=None),
           auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service)):
    return _rodar(lambda: svc.janela(_org(auth), ator_de(auth), parse_dt(inicio), parse_dt(fim), calendario_id))


@router.post("/compromissos", status_code=201)
def criar_compromisso(body: s.CompromissoCriar, auth: tuple = Depends(get_current_user_org),
                      svc: AgendaService = Depends(get_agenda_service)):
    dados = body.model_dump(mode="json", exclude={"notificar_convidados"})
    if dados.get("fuso") is None:
        dados.pop("fuso")
    return _rodar(lambda: svc.criar_compromisso(_org(auth), ator_de(auth), dados, enviar_convites=body.notificar_convidados))


@router.get("/compromissos/{compromisso_id}")
def obter_compromisso(compromisso_id: str, auth: tuple = Depends(get_current_user_org),
                      svc: AgendaService = Depends(get_agenda_service)):
    return _rodar(lambda: svc.obter_compromisso(_org(auth), ator_de(auth), compromisso_id))


@router.patch("/compromissos/{compromisso_id}")
def atualizar_compromisso(compromisso_id: str, body: s.CompromissoAtualizar, auth: tuple = Depends(get_current_user_org),
                          svc: AgendaService = Depends(get_agenda_service)):
    mud = _sem_nulos(body, "escopo", "ocorrencia", "versao", "notificar_convidados")
    return _rodar(lambda: svc.atualizar_compromisso(
        _org(auth), ator_de(auth), compromisso_id, mud, escopo=body.escopo,
        ocorrencia=iso(body.ocorrencia) if body.ocorrencia else None, versao=body.versao,
        enviar_convites=body.notificar_convidados))


@router.post("/compromissos/{compromisso_id}/mover")
def mover_compromisso(compromisso_id: str, body: s.Mover, auth: tuple = Depends(get_current_user_org),
                      svc: AgendaService = Depends(get_agenda_service)):
    mud = _sem_nulos(body, "escopo", "ocorrencia", "versao", "notificar_convidados")
    if not ({"inicio", "fim", "calendario_id"} & set(mud)):
        raise HTTPException(status_code=422, detail="informe inicio, fim ou calendario_id")

    def run():
        org, ator = _org(auth), ator_de(auth)
        if "inicio" in mud and "fim" not in mud:
            # a move keeps the duration of what is being moved
            c = svc.obter_compromisso(org, ator, compromisso_id)
            mud["fim"] = iso(parse_dt(mud["inicio"]) + (parse_dt(c["fim"]) - parse_dt(c["inicio"])))
        return svc.atualizar_compromisso(org, ator, compromisso_id, mud, escopo=body.escopo,
                                         ocorrencia=iso(body.ocorrencia) if body.ocorrencia else None, versao=body.versao,
                                         enviar_convites=body.notificar_convidados)
    return _rodar(run)


@router.delete("/compromissos/{compromisso_id}", status_code=204)
def excluir_compromisso(compromisso_id: str, escopo: str = Query(default="todos", pattern="^(todos|este|seguintes)$"),
                        ocorrencia: Optional[datetime] = Query(default=None),
                        notificar_convidados: Optional[str] = Query(default=None, pattern="^(all|externalOnly|none)$"),
                        auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service)):
    _rodar(lambda: svc.excluir_compromisso(_org(auth), ator_de(auth), compromisso_id, escopo=escopo,  # type: ignore[arg-type]
                                           ocorrencia=iso(ocorrencia) if ocorrencia else None,
                                           enviar_convites=notificar_convidados))


@router.post("/compromissos/{compromisso_id}/rsvp")
def rsvp(compromisso_id: str, body: s.Rsvp, auth: tuple = Depends(get_current_user_org),
         svc: AgendaService = Depends(get_agenda_service)):
    return _rodar(lambda: svc.responder_rsvp(_org(auth), ator_de(auth), compromisso_id, body.resposta, body.email))


# ── task lists ───────────────────────────────────────────────────────────────
@router.get("/listas")
def listar_listas(auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service)):
    return {"itens": _rodar(lambda: svc.listar_listas(_org(auth), ator_de(auth)))}


@router.post("/listas", status_code=201)
def criar_lista(body: s.ListaCriar, request: Request, auth: tuple = Depends(get_current_user_org),
                svc: AgendaService = Depends(get_agenda_service), eh_admin: Callable = Depends(get_admin_check)):
    if body.escopo == "org" and not eh_admin(auth, request):
        raise HTTPException(status_code=403, detail="somente um administrador cria listas da organização")
    return _rodar(lambda: svc.criar_lista(_org(auth), ator_de(auth), body.nome, body.escopo))


@router.patch("/listas/{lista_id}")
def atualizar_lista(lista_id: str, body: s.ListaAtualizar, auth: tuple = Depends(get_current_user_org),
                    svc: AgendaService = Depends(get_agenda_service)):
    return _rodar(lambda: svc.atualizar_lista(_org(auth), ator_de(auth), lista_id, _sem_nulos(body)))


@router.delete("/listas/{lista_id}", status_code=204)
def arquivar_lista(lista_id: str, auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service)):
    _rodar(lambda: svc.arquivar_lista(_org(auth), ator_de(auth), lista_id))


@router.get("/listas/{lista_id}/tarefas")
def tarefas_da_lista(lista_id: str, incluir_concluidas: bool = Query(default=False), auth: tuple = Depends(get_current_user_org),
                     svc: AgendaService = Depends(get_agenda_service)):
    return {"itens": _rodar(lambda: svc.listar_tarefas(_org(auth), ator_de(auth), lista_id, incluir_concluidas))}


# ── tasks (literal /tarefas/por-dia BEFORE /tarefas/{id}) ────────────────────
@router.get("/tarefas/por-dia")
def tarefas_por_dia(de: date = Query(...), ate: date = Query(...), incluir_concluidas: bool = Query(default=True),
                    auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service)):
    return _rodar(lambda: svc.tarefas_por_dia(_org(auth), ator_de(auth), de, ate, incluir_concluidas))


@router.post("/tarefas", status_code=201)
def criar_tarefa(body: s.TarefaCriar, auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service)):
    return _rodar(lambda: svc.criar_tarefa(_org(auth), ator_de(auth), body.model_dump(mode="json")))


@router.get("/tarefas/{tarefa_id}")
def obter_tarefa(tarefa_id: str, auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service)):
    return _rodar(lambda: svc.obter_tarefa(_org(auth), ator_de(auth), tarefa_id))


@router.patch("/tarefas/{tarefa_id}")
def atualizar_tarefa(tarefa_id: str, body: s.TarefaAtualizar, auth: tuple = Depends(get_current_user_org),
                     svc: AgendaService = Depends(get_agenda_service)):
    return _rodar(lambda: svc.atualizar_tarefa(_org(auth), ator_de(auth), tarefa_id, _sem_nulos(body, "versao"), body.versao))


@router.delete("/tarefas/{tarefa_id}", status_code=204)
def excluir_tarefa(tarefa_id: str, auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service)):
    _rodar(lambda: svc.excluir_tarefa(_org(auth), ator_de(auth), tarefa_id))


@router.post("/tarefas/{tarefa_id}/concluir")
def concluir_tarefa(tarefa_id: str, body: s.Concluir, auth: tuple = Depends(get_current_user_org),
                    svc: AgendaService = Depends(get_agenda_service)):
    return _rodar(lambda: svc.concluir_tarefa(_org(auth), ator_de(auth), tarefa_id, body.concluida))


@router.post("/tarefas/{tarefa_id}/reordenar")
def reordenar_tarefa(tarefa_id: str, body: s.Reordenar, auth: tuple = Depends(get_current_user_org),
                     svc: AgendaService = Depends(get_agenda_service)):
    kw: dict = {"depois_de": body.depois_de, "lista_id": body.lista_id}
    if body.mudar_pai:
        kw["pai_id"] = body.pai_id
    return _rodar(lambda: svc.reordenar_tarefa(_org(auth), ator_de(auth), tarefa_id, **kw))


# ── Google connections (literal paths BEFORE {id}) ───────────────────────────
@router.post("/google/conectar")
def conectar_google(body: s.Conectar, request: Request, response: Response, auth: tuple = Depends(get_current_user_org),
                    eh_admin: Callable = Depends(get_admin_check), states: Any = Depends(get_oauth_state_store)):
    from app.config import settings
    from app.routers.calendar_router import OAUTH_PROVIDER, build_consent_url

    if body.escopo == "org" and not eh_admin(auth, request):
        raise HTTPException(status_code=403, detail="somente um administrador conecta a conta Google da organização")
    if not settings.google_oauth_client_id or not settings.google_oauth_client_secret:
        raise HTTPException(status_code=503, detail="GOOGLE_OAUTH_CLIENT_ID / GOOGLE_OAUTH_CLIENT_SECRET não configurados.")
    ator = ator_de(auth)
    marca = marca_de(body.escopo, ator.user_id if body.escopo == "usuario" else None)
    # Browser-bound single-use state (the same flow as /api/calendar/oauth/start): the marca rides in the stored
    # context, and the shared callback consumes it only with this browser's nonce cookie.
    issued = issue_oauth_state(
        states, provider=OAUTH_PROVIDER, org_id=coerce_org_uuid(auth[2]), user_id=str(ator.user_id),
        redirect_uri=settings.google_oauth_redirect_uri, marca_id=marca,
    )
    bind_browser(response, OAUTH_PROVIDER, issued)
    url, scopes, _fonte = build_consent_url(issued.state)
    return {"auth_url": url, "escopos": scopes}


@router.post("/google/conexoes/adotar-org", status_code=201)
def adotar_conexao_org(request: Request, auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service),
                       store: Any = Depends(get_credential_store), eh_admin: Callable = Depends(get_admin_check)):
    if not eh_admin(auth, request):
        raise HTTPException(status_code=403, detail="somente um administrador gerencia a conta Google da organização")
    return _rodar(lambda: Conexoes(svc, store).adotar_org(_org(auth), ator_de(auth)))


@router.get("/google/conexoes")
def listar_conexoes(request: Request, auth: tuple = Depends(get_current_user_org), svc: AgendaService = Depends(get_agenda_service),
                    eh_admin: Callable = Depends(get_admin_check)):
    return {"itens": _rodar(lambda: Conexoes(svc).listar(_org(auth), ator_de(auth), eh_admin(auth, request)))}


@router.get("/google/conexoes/{conexao_id}/calendarios")
def calendarios_google(conexao_id: str, request: Request, auth: tuple = Depends(get_current_user_org),
                       svc: AgendaService = Depends(get_agenda_service), fabrica: Any = Depends(get_sync_client_factory),
                       eh_admin: Callable = Depends(get_admin_check)):
    def run():
        try:
            return {"itens": Conexoes(svc, fabrica=fabrica).calendarios_google(_org(auth), ator_de(auth), conexao_id, eh_admin(auth, request))}
        except LookupError as exc:
            raise AgendaErro(409, "credencial Google ausente — reconecte a conta") from exc
    return _rodar(run)


@router.delete("/google/conexoes/{conexao_id}", status_code=204)
def desconectar(conexao_id: str, request: Request, auth: tuple = Depends(get_current_user_org),
                svc: AgendaService = Depends(get_agenda_service), store: Any = Depends(get_credential_store),
                eh_admin: Callable = Depends(get_admin_check)):
    _rodar(lambda: Conexoes(svc, store).desconectar(_org(auth), ator_de(auth), conexao_id, eh_admin(auth, request)))


@router.post("/google/vinculos", status_code=201)
def criar_vinculo(body: s.VinculoCriar, request: Request, auth: tuple = Depends(get_current_user_org),
                  svc: AgendaService = Depends(get_agenda_service), eh_admin: Callable = Depends(get_admin_check)):
    return _rodar(lambda: Conexoes(svc).criar_vinculo(_org(auth), ator_de(auth), eh_admin(auth, request), **body.model_dump(mode="json")))


@router.patch("/google/vinculos/{vinculo_id}")
def atualizar_vinculo(vinculo_id: str, body: s.VinculoAtualizar, request: Request, auth: tuple = Depends(get_current_user_org),
                      svc: AgendaService = Depends(get_agenda_service), eh_admin: Callable = Depends(get_admin_check)):
    return _rodar(lambda: Conexoes(svc).atualizar_vinculo(_org(auth), ator_de(auth), vinculo_id, eh_admin(auth, request), _sem_nulos(body)))


@router.delete("/google/vinculos/{vinculo_id}", status_code=204)
def remover_vinculo(vinculo_id: str, request: Request, auth: tuple = Depends(get_current_user_org),
                    svc: AgendaService = Depends(get_agenda_service), eh_admin: Callable = Depends(get_admin_check)):
    _rodar(lambda: Conexoes(svc).remover_vinculo(_org(auth), ator_de(auth), vinculo_id, eh_admin(auth, request)))


@router.post("/google/vinculos/{vinculo_id}/sincronizar")
def sincronizar_vinculo(vinculo_id: str, request: Request, auth: tuple = Depends(get_current_user_org),
                        svc: AgendaService = Depends(get_agenda_service), fabrica: Any = Depends(get_sync_client_factory),
                        eh_admin: Callable = Depends(get_admin_check)):
    def run():
        v = Conexoes(svc).vinculo_para_sync(_org(auth), ator_de(auth), vinculo_id, eh_admin(auth, request))
        sync = GoogleSync(svc, fabrica)
        try:
            recebidos = sync.puxar(v) if v.get("direcao") != "enviar" and v.get("ativo") else 0
        except LookupError as exc:
            raise AgendaErro(409, "credencial Google ausente — reconecte a conta") from exc
        return {"recebidos": recebidos, "envio": sync.drenar(org_id=_org(auth))}
    return _rodar(run)


# ── OAuth callback hand-off (called by /api/calendar/oauth/callback, state already verified) ────
def concluir_conexao_google(org_id: Any, marca: str, tokens: dict, scopes: list[str], email: Optional[str], store: Any,
                            svc: Optional[AgendaService] = None):
    from app.config import settings

    svc = svc or get_agenda_service()
    try:
        Conexoes(svc, store).concluir_conexao(str(org_id), marca, tokens, scopes, email)
    except AgendaErro as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detalhe) from exc  # detail-safe: AgendaErro text is domain-authored pt-BR, never an exception message
    if settings.frontend_base_url:
        return RedirectResponse(settings.frontend_base_url.rstrip("/") + "/agenda?google=conectado", status_code=status.HTTP_302_FOUND)
    return {"ok": True, "account_email": email}


__all__ = ["concluir_conexao_google", "router"]
