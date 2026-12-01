"""Google connections (org account + one per user) and mirrors (app calendar ⇄ Google calendar).

A connection = (org_id, escopo org|usuario, user_id, google_email, credencial_chave). The OAuth bundle lives
encrypted in ``social_wiring.credentials`` under ``credencial_chave`` — ``google_calendar`` for the org (the
same key the existing booking adapter reads, so connecting once serves both) and
``google_calendar:usuario:<user_id>`` per user. Mirrors (``agenda_google_vinculos``) map which app calendar
syncs with which Google calendar, in which direction, with which ``sendUpdates`` default and syncToken.

The consent itself reuses the existing ``/api/calendar/oauth/callback`` (one registered redirect URI): the
signed state's marca carries ``agenda.<escopo>.<user_id>`` and the callback hands off to ``concluir_conexao``.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Any, Callable, Optional

from noctusai_lib.integrations.credential_resolvers import CALENDAR_PROVIDER, CredentialStoreCalendarResolver
from noctusai_lib.integrations.google_calendar import CalendarSyncClient, make_calendar_sync_client

from app.modules.agenda import recorrencia as rec
from app.modules.agenda.repo import novo_id
from app.modules.agenda.service import AgendaErro, AgendaService, Ator, id_sync

MARCA_PREFIXO = "agenda."
LIMITE_ENVIO_INICIAL = 500


def credencial_chave(escopo: str, user_id: Optional[str]) -> str:
    return CALENDAR_PROVIDER if escopo == "org" else f"{CALENDAR_PROVIDER}:usuario:{user_id}"


def marca_de(escopo: str, user_id: Optional[str]) -> str:
    return f"{MARCA_PREFIXO}{escopo}.{user_id or ''}"


def ler_marca(marca: str) -> tuple[str, Optional[str]]:
    _, escopo, uid = marca.split(".", 2)
    if escopo not in ("org", "usuario"):
        raise AgendaErro(400, "estado OAuth da agenda inválido")
    return escopo, (uid or None)


def fabrica_cliente(store: Any, *, client_id: str, client_secret: str) -> Callable[[dict], CalendarSyncClient]:
    """Production factory: a connection row → the seed Google sync client over its own credential key."""

    def _criar(conexao: dict) -> CalendarSyncClient:
        resolver = CredentialStoreCalendarResolver(store, client_id=client_id, client_secret=client_secret,
                                                   provider=conexao["credencial_chave"])
        return make_calendar_sync_client(resolver, tenant_id=str(conexao["org_id"]))

    return _criar


class Conexoes:
    def __init__(self, svc: AgendaService, store: Any = None, fabrica: Optional[Callable[[dict], CalendarSyncClient]] = None) -> None:
        self.svc, self.repo, self.store, self.fabrica = svc, svc.repo, store, fabrica

    def _pode(self, conexao: dict, ator: Ator, eh_admin: bool) -> bool:
        if conexao["escopo"] == "org":
            return eh_admin
        return ator.user_id is not None and str(conexao.get("user_id")) == str(ator.user_id)

    def _conexao(self, org: str, ator: Ator, cid: str, eh_admin: bool, *, escrever: bool = True) -> dict:
        c = self.repo.obter("agenda_google_conexoes", org, cid)
        if c is None:
            raise AgendaErro(404, "conexão não encontrada")
        visivel = c["escopo"] == "org" or self._pode(c, ator, eh_admin)
        if not visivel:
            raise AgendaErro(404, "conexão não encontrada")
        if escrever and not self._pode(c, ator, eh_admin):
            raise AgendaErro(403, "somente um administrador gerencia a conexão da organização")
        return c

    # ── connect ──────────────────────────────────────────────────────────────
    def concluir_conexao(self, org: str, marca: str, tokens: dict, scopes: list[str], email: Optional[str]) -> str:
        """Called by the OAuth callback (state already verified). Stores the bundle, upserts the connection."""
        escopo, uid = ler_marca(marca)
        if escopo == "usuario" and not uid:
            raise AgendaErro(400, "estado OAuth da agenda sem usuário")
        chave = credencial_chave(escopo, uid)
        self.store.put(str(org), chave, tokens, metadata={"channel_id": None, "channel_title": email, "scopes": scopes})
        return self._registrar(org, escopo, uid, email, chave, Ator("usuario", uid) if uid else Ator("sistema", None))

    def _registrar(self, org: str, escopo: str, uid: Optional[str], email: Optional[str], chave: str, ator: Ator) -> str:
        existentes = self.repo.listar("agenda_google_conexoes", org, {"escopo": escopo, "user_id": uid})
        agora = rec.iso(self.svc.relogio())
        u = self.svc.uow(org, ator)
        if existentes:
            cid = existentes[0]["id"]
            u.atualizar("agenda_google_conexoes", {"id": cid, "google_email": email, "credencial_chave": chave, "status": "ativa",
                                                   "ultimo_erro": None, "conectada_em": agora, "desconectada_em": None, "updated_at": agora})
        else:
            cid = novo_id()
            u.inserir("agenda_google_conexoes", {"id": cid, "escopo": escopo, "user_id": uid, "google_email": email,
                                                 "credencial_chave": chave, "status": "ativa", "conectada_em": agora})
        u.log("conexao", cid, "google_conectado", {"escopo": escopo, "google_email": email})
        u.commit()
        return cid

    def adotar_org(self, org: str, ator: Ator) -> dict:
        """Register the org credential already stored by /api/calendar/oauth (connected before the agenda existed)."""
        cred = self.store.get(str(org), CALENDAR_PROVIDER) if self.store else None
        if cred is None:
            raise AgendaErro(404, "nenhuma conta Google conectada à organização")
        meta = getattr(cred, "metadata", None) or {}
        tokens = getattr(cred, "tokens", None) or {}
        email = tokens.get("account_email") if isinstance(tokens, dict) else None
        cid = self._registrar(org, "org", None, email or meta.get("channel_title"), CALENDAR_PROVIDER, ator)
        return self.repo.obter("agenda_google_conexoes", org, cid)

    def listar(self, org: str, ator: Ator, eh_admin: bool) -> list[dict]:
        out = []
        for c in self.repo.listar("agenda_google_conexoes", org, ordem="created_at"):
            if c["escopo"] == "org" or self._pode(c, ator, eh_admin):
                c["vinculos"] = self.repo.listar("agenda_google_vinculos", org, {"conexao_id": c["id"], "ativo": True})
                c["pode_gerenciar"] = self._pode(c, ator, eh_admin)
                out.append(c)
        return out

    def calendarios_google(self, org: str, ator: Ator, cid: str, eh_admin: bool) -> list[dict]:
        c = self._conexao(org, ator, cid, eh_admin)
        cliente = self.fabrica(c)
        return [{"id": g["id"], "nome": g.get("summary"), "principal": bool(g.get("primary")),
                 "cor": g.get("backgroundColor"), "papel": g.get("accessRole")} for g in cliente.list_calendars()]

    def desconectar(self, org: str, ator: Ator, cid: str, eh_admin: bool) -> None:
        c = self._conexao(org, ator, cid, eh_admin)
        agora = rec.iso(self.svc.relogio())
        u = self.svc.uow(org, ator)
        u.atualizar("agenda_google_conexoes", {"id": cid, "status": "revogada", "desconectada_em": agora, "updated_at": agora})
        for v in self.repo.listar("agenda_google_vinculos", org, {"conexao_id": cid, "ativo": True}):
            u.atualizar("agenda_google_vinculos", {"id": v["id"], "ativo": False, "updated_at": agora})
            u.log("vinculo", v["id"], "vinculo_removido", {"por": "desconexao"})
        u.log("conexao", cid, "google_desconectado", {"escopo": c["escopo"]})
        u.commit()
        if self.store is not None:
            self.store.delete(str(org), c["credencial_chave"])

    # ── mirrors ──────────────────────────────────────────────────────────────
    def criar_vinculo(self, org: str, ator: Ator, eh_admin: bool, *, conexao_id: str, calendario_id: str,
                      google_calendar_id: str, google_calendar_nome: Optional[str], direcao: str, enviar_convites: str) -> dict:
        c = self._conexao(org, ator, conexao_id, eh_admin)
        if c.get("status") != "ativa":
            raise AgendaErro(409, "conexão inativa — reconecte a conta Google")
        cal = self.svc._calendario(org, ator, calendario_id)  # noqa: SLF001 — ownership check of the same service
        if cal["dono_tipo"] == "org" and c["escopo"] == "org" and not eh_admin:
            raise AgendaErro(403, "somente um administrador espelha a agenda da organização")
        existentes = self.repo.listar("agenda_google_vinculos", org, {"conexao_id": conexao_id, "google_calendar_id": google_calendar_id})
        agora = self.svc.relogio()
        u = self.svc.uow(org, ator)
        if existentes:
            vid = existentes[0]["id"]
            u.atualizar("agenda_google_vinculos", {"id": vid, "calendario_id": calendario_id, "direcao": direcao, "ativo": True,
                                                   "enviar_convites": enviar_convites, "google_calendar_nome": google_calendar_nome,
                                                   "updated_at": rec.iso(agora)})
        else:
            vid = novo_id()
            u.inserir("agenda_google_vinculos", {"id": vid, "conexao_id": conexao_id, "calendario_id": calendario_id,
                                                 "google_calendar_id": google_calendar_id, "google_calendar_nome": google_calendar_nome,
                                                 "direcao": direcao, "enviar_convites": enviar_convites, "ativo": True})
        u.log("vinculo", vid, "vinculo_criado", {"calendario_id": calendario_id, "google_calendar_id": google_calendar_id,
                                                 "direcao": direcao})
        if direcao != "receber":
            # initial push: what is still ahead (or recent); never re-invites guests on the initial copy
            desde = agora - timedelta(days=30)
            vivos = [r for r in self.repo.listar("agenda_compromissos", org, {"calendario_id": calendario_id})
                     if r.get("termina_em") is None or rec.parse_dt(r["termina_em"]) >= desde]
            vivos.sort(key=lambda r: (0 if not r.get("serie_id") else 1, r["inicio"]))
            for r in vivos[:LIMITE_ENVIO_INICIAL]:
                u.upsert("agenda_sync_pendencias", {
                    "id": id_sync(vid, r["id"]), "vinculo_id": vid, "compromisso_id": r["id"], "operacao": "enviar",
                    "versao": r.get("versao", 1), "enviar_convites": "none", "status": "pendente", "tentativas": 0,
                    "proxima_tentativa_em": rec.iso(agora), "updated_at": rec.iso(agora),
                })
        u.commit()
        return self.repo.obter("agenda_google_vinculos", org, vid)

    def _vinculo(self, org: str, ator: Ator, vid: str, eh_admin: bool) -> dict:
        v = self.repo.obter("agenda_google_vinculos", org, vid)
        if v is None:
            raise AgendaErro(404, "espelhamento não encontrado")
        self._conexao(org, ator, v["conexao_id"], eh_admin)
        return v

    def atualizar_vinculo(self, org: str, ator: Ator, vid: str, eh_admin: bool, mudancas: dict) -> dict:
        self._vinculo(org, ator, vid, eh_admin)
        u = self.svc.uow(org, ator)
        u.atualizar("agenda_google_vinculos", {"id": vid, **mudancas, "updated_at": rec.iso(self.svc.relogio())})
        u.log("vinculo", vid, "vinculo_alterado", {"campos": sorted(mudancas)})
        u.commit()
        return self.repo.obter("agenda_google_vinculos", org, vid)

    def remover_vinculo(self, org: str, ator: Ator, vid: str, eh_admin: bool) -> None:
        self._vinculo(org, ator, vid, eh_admin)
        u = self.svc.uow(org, ator)
        u.atualizar("agenda_google_vinculos", {"id": vid, "ativo": False, "updated_at": rec.iso(self.svc.relogio())})
        u.log("vinculo", vid, "vinculo_removido")
        u.commit()

    def vinculo_para_sync(self, org: str, ator: Ator, vid: str, eh_admin: bool) -> dict:
        return self._vinculo(org, ator, vid, eh_admin)


__all__ = ["Conexoes", "MARCA_PREFIXO", "credencial_chave", "fabrica_cliente", "ler_marca", "marca_de"]
