"""Ticket storage for the Suporte organ -- Protocol + Fake + Supabase Real + factory (CLAUDE.md §1).

State and events move together through the seed `transition_log` primitive (EOA): `estado` is the state column of
`public.suporte_chamados`, every change appends an intent-named event to `public.suporte_chamado_events` in the same
transaction. The other columns (category, priority, assignee, reasons, rating) are plain columns written AFTER the
event commits; a failure there is raised (never swallowed) so the caller answers 5xx instead of a half-recorded ticket.

All tables are SERVICE-ROLE ONLY (RLS on, no policy, grants revoked): the API is the only reader; org scoping is done
by the service BEFORE any row is shown.
"""
from __future__ import annotations

import copy
import itertools
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Optional, Protocol, runtime_checkable

from noctusai_lib.domain.transition_log import (
    FakeTransitionLog,
    SupabaseTransitionLog,
    TransitionLogConfig,
)

from .lifecycle import ACTOR_KINDS, SuporteErro

logger = logging.getLogger(__name__)

TABELA_CHAMADOS = "suporte_chamados"
TABELA_MENSAGENS = "suporte_chamado_mensagens"
TABELA_CONVERSAS = "help_chat_conversas"
TABELA_CONVERSA_MSGS = "help_chat_mensagens"

#: The seed transition-log aggregate. The migration is RENDERED from this config -- re-render, never hand-edit.
CHAMADO_LOG = TransitionLogConfig(
    schema="public",
    aggregate="suporte_chamado",
    state_table=TABELA_CHAMADOS,
    state_column="estado",
    state_type="text",
    actor_kinds=ACTOR_KINDS,
)

_AGORA = lambda: datetime.now(timezone.utc).isoformat()  # noqa: E731
_COLUNAS_EXTRAS = {
    "categoria", "prioridade", "atribuido_a", "motivo_resolucao", "motivo_fechamento", "resolvido_em",
    "nota", "comentario_avaliacao", "avaliado_em",
}


@dataclass(frozen=True)
class Perfil:
    """What the API needs to know about the caller beyond the token (`public.noctus_users`)."""

    user_id: str
    org_id: str
    nome: str
    email: Optional[str]
    org_role: Optional[str]


@runtime_checkable
class SuporteStore(Protocol):
    def perfil(self, user_id: str) -> Optional[Perfil]: ...
    def criar(self, org_id: str, linha: Mapping[str, Any], *, actor_id: str, actor_kind: str, data: Mapping[str, Any]) -> dict: ...
    def obter(self, chamado_id: str) -> Optional[dict]: ...
    def listar(self, *, org_id: Optional[str] = None, autor_id: Optional[str] = None, estado: Optional[str] = None,
               produto: Optional[str] = None, categoria: Optional[str] = None, prioridade: Optional[str] = None,
               limit: int = 50, offset: int = 0) -> tuple[list[dict], int]: ...
    def transicionar(self, chamado: Mapping[str, Any], *, para: str, event_type: str, actor_id: str, actor_kind: str,
                     data: Optional[Mapping[str, Any]] = None, campos: Optional[Mapping[str, Any]] = None) -> dict: ...
    def atualizar_campos(self, chamado_id: str, campos: Mapping[str, Any]) -> dict: ...
    def adicionar_mensagem(self, chamado_id: str, *, autor_tipo: str, autor_id: Optional[str], autor_nome: Optional[str],
                           conteudo: str, interna: bool) -> dict: ...
    def mensagens(self, chamado_id: str, *, incluir_internas: bool) -> list[dict]: ...
    def eventos(self, chamado: Mapping[str, Any]) -> list[dict]: ...
    def conversa(self, conversa_id: str) -> list[dict]: ...
    def conversa_do_autor(self, conversa_id: str, *, org_id: str, user_id: str) -> bool: ...
    def ids_admins_plataforma(self) -> list[str]: ...
    def notificar(self, *, user_ids: list[str], titulo: str, mensagem: str, metadata: Mapping[str, Any], org_id: Optional[str]) -> int: ...


def _recusa(code: Optional[str], detail: Optional[str]) -> SuporteErro:
    if code == "stale_state":
        return SuporteErro(409, "estado_desatualizado", "O chamado mudou de estado enquanto você agia. Atualize a tela.")
    if code == "not_found":
        return SuporteErro(404, "chamado_nao_encontrado", "Chamado não encontrado.")
    logger.error("suporte: transition log recusou code=%s detail=%s", code, detail)
    return SuporteErro(500, "falha_ao_registrar", "Não foi possível registrar a mudança. Tente de novo.")


class FakeSuporteStore:
    """In-memory store for tests: the REAL lifecycle semantics via `FakeTransitionLog`; extras kept beside it."""

    def __init__(self) -> None:
        self.log = FakeTransitionLog(CHAMADO_LOG, state_defaults={"estado": "aberto"})
        self._extras: dict[str, dict] = {}
        self._numero = itertools.count(1)
        self.mensagens_: list[dict] = []
        self.perfis: dict[str, Perfil] = {}
        self.admins: list[str] = []
        self.notificacoes: list[dict] = []
        self.conversas: dict[str, list[dict]] = {}
        #: conversa_id -> (org_id, user_id) of the member who held it (the real store reads help_chat_conversas)
        self.conversa_donos: dict[str, tuple[str, str]] = {}
        self.falhar_notificacao: Optional[BaseException] = None
        self._seq_msg = itertools.count(1)

    # -- seams for tests -----------------------------------------------------------------------------------
    def add_perfil(self, perfil: Perfil) -> Perfil:
        self.perfis[perfil.user_id] = perfil
        return perfil

    def perfil(self, user_id: str) -> Optional[Perfil]:
        return self.perfis.get(str(user_id))

    def _linha(self, org_id: str, chamado_id: str) -> Optional[dict]:
        base = self.log.state_row(org_id, chamado_id)
        return None if base is None else {**base, **self._extras.get(chamado_id, {})}

    def _org_de(self, chamado_id: str) -> Optional[str]:
        for st in self.log._states.values():  # test double reading its own twin
            if st.row.get("id") == chamado_id:
                return st.org_id
        return None

    def criar(self, org_id, linha, *, actor_id, actor_kind, data) -> dict:
        row = {**linha, "numero": next(self._numero), "created_at": _AGORA(), "updated_at": _AGORA()}
        extras = {k: row.pop(k) for k in list(row) if k in _COLUNAS_EXTRAS}
        out = self.log.create(org_id, row, data=dict(data), actor_id=actor_id, actor_kind=actor_kind)
        if not out.ok:
            raise _recusa(out.code, out.detail)
        chamado_id = out.event["entity_id"]
        self._extras[chamado_id] = {"categoria": "outro", "prioridade": "normal", **extras}
        return self._linha(org_id, chamado_id)

    def obter(self, chamado_id: str) -> Optional[dict]:
        org = self._org_de(chamado_id)
        return None if org is None else self._linha(org, chamado_id)

    def listar(self, *, org_id=None, autor_id=None, estado=None, produto=None, categoria=None, prioridade=None,
               limit=50, offset=0):
        todos = [self._linha(st.org_id, st.row["id"]) for st in self.log._states.values()]
        filtros = {"org_id": org_id, "autor_id": autor_id, "estado": estado, "produto": produto,
                   "categoria": categoria, "prioridade": prioridade}
        sel = [r for r in todos if all(v is None or r.get(k) == v for k, v in filtros.items())]
        sel.sort(key=lambda r: (r["created_at"], r["numero"]))
        return copy.deepcopy(sel[offset:offset + limit]), len(sel)

    def transicionar(self, chamado, *, para, event_type, actor_id, actor_kind, data=None, campos=None) -> dict:
        out = self.log.transition(chamado["org_id"], chamado["id"], from_state=chamado["estado"], to_state=para,
                                  event_type=event_type, data=dict(data or {}), actor_id=actor_id, actor_kind=actor_kind)
        if not out.ok:
            raise _recusa(out.code, out.detail)
        if campos:
            self._extras.setdefault(chamado["id"], {}).update(campos)
        return self._linha(chamado["org_id"], chamado["id"])

    def atualizar_campos(self, chamado_id, campos) -> dict:
        self._extras.setdefault(chamado_id, {}).update(campos)
        return self.obter(chamado_id)

    def adicionar_mensagem(self, chamado_id, *, autor_tipo, autor_id, autor_nome, conteudo, interna) -> dict:
        msg = {"id": next(self._seq_msg), "chamado_id": chamado_id, "autor_tipo": autor_tipo, "autor_id": autor_id,
               "autor_nome": autor_nome, "conteudo": conteudo, "interna": interna, "created_at": _AGORA()}
        self.mensagens_.append(msg)
        return dict(msg)

    def mensagens(self, chamado_id, *, incluir_internas) -> list[dict]:
        return [dict(m) for m in self.mensagens_ if m["chamado_id"] == chamado_id and (incluir_internas or not m["interna"])]

    def eventos(self, chamado) -> list[dict]:
        return self.log.history(chamado["org_id"], chamado["id"])

    def conversa(self, conversa_id) -> list[dict]:
        return list(self.conversas.get(conversa_id, []))

    def conversa_do_autor(self, conversa_id, *, org_id, user_id) -> bool:
        return self.conversa_donos.get(str(conversa_id)) == (str(org_id), str(user_id))

    def ids_admins_plataforma(self) -> list[str]:
        return list(self.admins)

    def notificar(self, *, user_ids, titulo, mensagem, metadata, org_id) -> int:
        if self.falhar_notificacao is not None:
            raise self.falhar_notificacao
        for uid in sorted({str(u) for u in user_ids if u}):
            self.notificacoes.append({"user_id": uid, "titulo": titulo, "mensagem": mensagem, "metadata": dict(metadata),
                                      "org_id": org_id})
        return len({str(u) for u in user_ids if u})


class SupabaseSuporteStore:
    """Real store over PostgREST. `client_fn` returns a SERVICE-ROLE client bound to `public` (a product's `get_core_client()`)."""

    def __init__(self, client_fn: Callable[[], Any]) -> None:
        self._client_fn = client_fn

    def _db(self) -> Any:
        return self._client_fn()

    def _log(self) -> SupabaseTransitionLog:
        return SupabaseTransitionLog(self._db(), CHAMADO_LOG)

    def perfil(self, user_id: str) -> Optional[Perfil]:
        rows = self._db().table("noctus_users").select("id,org_id,nome,email,org_role").eq("id", str(user_id)).limit(1).execute().data or []
        if not rows:
            return None
        r = rows[0]
        return Perfil(user_id=str(r["id"]), org_id=str(r["org_id"]), nome=r.get("nome") or "", email=r.get("email"),
                      org_role=r.get("org_role"))

    def criar(self, org_id, linha, *, actor_id, actor_kind, data) -> dict:
        out = self._log().create(org_id, dict(linha), data=dict(data), actor_id=actor_id, actor_kind=actor_kind)
        if not out.ok:
            raise _recusa(out.code, out.detail)
        return self.obter(out.event["entity_id"])  # type: ignore[return-value]

    def obter(self, chamado_id: str) -> Optional[dict]:
        rows = self._db().table(TABELA_CHAMADOS).select("*").eq("id", str(chamado_id)).limit(1).execute().data or []
        return rows[0] if rows else None

    def listar(self, *, org_id=None, autor_id=None, estado=None, produto=None, categoria=None, prioridade=None,
               limit=50, offset=0):
        q = self._db().table(TABELA_CHAMADOS).select("*", count="exact")
        for col, val in (("org_id", org_id), ("autor_id", autor_id), ("estado", estado), ("produto", produto),
                         ("categoria", categoria), ("prioridade", prioridade)):
            if val is not None:
                q = q.eq(col, str(val))
        res = q.order("created_at").order("numero").range(offset, offset + limit - 1).execute()
        return list(res.data or []), int(res.count or 0)

    def transicionar(self, chamado, *, para, event_type, actor_id, actor_kind, data=None, campos=None) -> dict:
        out = self._log().transition(chamado["org_id"], chamado["id"], from_state=chamado["estado"], to_state=para,
                                     event_type=event_type, data=dict(data or {}), actor_id=actor_id, actor_kind=actor_kind)
        if not out.ok:
            raise _recusa(out.code, out.detail)
        if campos:
            return self.atualizar_campos(chamado["id"], campos)
        return self.obter(chamado["id"])  # type: ignore[return-value]

    def atualizar_campos(self, chamado_id, campos) -> dict:
        desconhecidas = set(campos) - _COLUNAS_EXTRAS
        if desconhecidas:
            raise ValueError(f"colunas fora da lista: {sorted(desconhecidas)}")
        self._db().table(TABELA_CHAMADOS).update(dict(campos)).eq("id", str(chamado_id)).execute()
        return self.obter(chamado_id)  # type: ignore[return-value]

    def adicionar_mensagem(self, chamado_id, *, autor_tipo, autor_id, autor_nome, conteudo, interna) -> dict:
        row = {"chamado_id": str(chamado_id), "autor_tipo": autor_tipo, "autor_id": autor_id, "autor_nome": autor_nome,
               "conteudo": conteudo, "interna": interna}
        return (self._db().table(TABELA_MENSAGENS).insert(row).execute().data or [row])[0]

    def mensagens(self, chamado_id, *, incluir_internas) -> list[dict]:
        q = self._db().table(TABELA_MENSAGENS).select("*").eq("chamado_id", str(chamado_id))
        if not incluir_internas:
            q = q.eq("interna", False)
        return list(q.order("created_at").order("id").execute().data or [])

    def eventos(self, chamado) -> list[dict]:
        return self._log().history(chamado["org_id"], chamado["id"])

    def conversa(self, conversa_id) -> list[dict]:
        rows = (self._db().table(TABELA_CONVERSA_MSGS).select("papel,conteudo,created_at,pagina_atual")
                .eq("conversa_id", str(conversa_id)).order("created_at").order("id").execute().data or [])
        return list(rows)

    def conversa_do_autor(self, conversa_id, *, org_id, user_id) -> bool:
        rows = (self._db().table(TABELA_CONVERSAS).select("id").eq("id", str(conversa_id)).eq("org_id", str(org_id))
                .eq("user_id", str(user_id)).limit(1).execute().data or [])
        return bool(rows)

    def ids_admins_plataforma(self) -> list[str]:
        from noctusai_lib.domain.scheduler_runs.ledger import platform_admin_ids

        return platform_admin_ids(self._db())

    def notificar(self, *, user_ids, titulo, mensagem, metadata, org_id) -> int:
        from noctusai_lib.domain.notifications import write_in_app

        return write_in_app(self._db(), user_ids=user_ids, kind="suporte_chamado", title=titulo, message=mensagem,
                            metadata=dict(metadata), org_id=org_id)


def make_suporte_store(*, client_fn: Optional[Callable[[], Any]] = None, kind: str = "supabase") -> SuporteStore:
    if kind == "fake":
        return FakeSuporteStore()
    if client_fn is None:
        raise ValueError("make_suporte_store(kind='supabase') needs client_fn (a service-role public-schema client)")
    return SupabaseSuporteStore(client_fn)
