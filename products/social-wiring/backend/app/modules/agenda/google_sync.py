"""Google Calendar two-way sync: push (drain the outbox) + incremental pull (syncToken).

PUSH — ``agenda_sync_pendencias`` rows are written in the same transaction as the agenda change (one per active
mirror of the calendar). ``drenar`` sends each: insert when unmapped, else patch with ``If-Match: <etag>``;
overrides patch the Google INSTANCE id; deletes are idempotent. Success upserts the mapping (new etag) and
closes the row with a compare-and-set on ``versao`` (a newer change re-enqueued meanwhile stays pending).
412 (etag) ⇒ conflict: the side with the newer ``updated`` wins and ``google_conflito`` records the decision.
Failure ⇒ backoff ``min(2^n·60s, 6h)`` ±20% jitter; after ``MAX_TENTATIVAS`` the row is ``morta`` +
``google_falhou`` (no silent drop).

PULL — per mirror (``direcao != 'enviar'``) ``events.list(syncToken)``; a 410 restarts with a full window from
now−30d. Our own push echoes are skipped by etag; remote changes go through ``AgendaService`` (so the linked
task, the intent log, reminders and the OTHER mirrors' outbox rows follow) with this mirror excluded from the
echo push.
"""
from __future__ import annotations

import logging
import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

from noctusai_lib.integrations.google_calendar import (
    CalendarSyncClient,
    EtagConflict,
    SyncTokenExpired,
)

from app.modules.agenda import google_mapa as gm
from app.modules.agenda import recorrencia as rec
from app.modules.agenda.repo import ConflitoVersao
from app.modules.agenda.service import _VINCULO_DE_ORIGEM, AgendaErro, AgendaService, Ator

logger = logging.getLogger(__name__)

MAX_TENTATIVAS = 8
LOTE_PUSH = 50
JANELA_INICIAL = timedelta(days=30)
NS_MAPA = uuid.UUID("0b8b6a50-2f63-4e0d-8a3c-4c1d7e9f2a11")
SISTEMA = Ator("sistema", None)

FabricaCliente = Callable[[dict], CalendarSyncClient]


def id_mapa(vinculo_id: str, compromisso_id: str) -> str:
    return str(uuid.uuid5(NS_MAPA, f"{vinculo_id}:{compromisso_id}"))


def backoff(tentativas: int, *, rnd: Callable[[], float] = random.random) -> timedelta:
    base = min((2 ** tentativas) * 60, 6 * 3600)
    return timedelta(seconds=base * (0.8 + 0.4 * rnd()))


class GoogleSync:
    def __init__(self, svc: AgendaService, fabrica: FabricaCliente) -> None:
        self.svc = svc
        self.repo = svc.repo
        self.fabrica = fabrica

    # ── shared ───────────────────────────────────────────────────────────────
    def _agora(self) -> datetime:
        return self.svc.relogio()

    def _cliente(self, org: str, conexao: dict) -> CalendarSyncClient:
        try:
            return self.fabrica(conexao)
        except LookupError as exc:
            u = self.svc.uow(org, SISTEMA, "sistema")
            u.atualizar("agenda_google_conexoes", {"id": conexao["id"], "status": "erro", "ultimo_erro": str(exc)[:500],
                                                   "updated_at": rec.iso(self._agora())})
            u.commit()
            raise

    def _mapa(self, org: str, vinculo_id: str, *, compromisso_id: Optional[str] = None,
              google_event_id: Optional[str] = None) -> Optional[dict]:
        f: dict = {"vinculo_id": vinculo_id}
        if compromisso_id:
            f["compromisso_id"] = compromisso_id
        if google_event_id:
            f["google_event_id"] = google_event_id
        rows = self.repo.listar("agenda_compromisso_google", org, f)
        return rows[0] if rows else None

    def _gravar_mapa(self, u, org: str, vinculo_id: str, compromisso_id: str, gid: str, etag: Optional[str], versao: int) -> None:
        u.upsert("agenda_compromisso_google", {
            "id": id_mapa(vinculo_id, compromisso_id), "compromisso_id": compromisso_id, "vinculo_id": vinculo_id,
            "google_event_id": gid, "etag": etag, "versao_sincronizada": versao, "sincronizado_em": rec.iso(self._agora()),
            "updated_at": rec.iso(self._agora()),
        })

    # ── push ─────────────────────────────────────────────────────────────────
    def drenar(self, limite: int = LOTE_PUSH, org_id: Optional[str] = None) -> dict[str, int]:
        tally = {"enviadas": 0, "falhas": 0, "mortas": 0, "conflitos": 0, "ignoradas": 0}
        for p in self.repo.pendencias_vencidas(rec.iso(self._agora()), limite, org_id):
            try:
                tally[self._enviar(p)] += 1
            except Exception as exc:  # noqa: BLE001 — one row never kills the batch; recorded on the row
                tally["mortas" if self._falhou(p, exc) else "falhas"] += 1
        return tally

    def _fechar(self, p: dict, status: str = "concluida", erro: Optional[str] = None) -> None:
        u = self.svc.uow(p["org_id"], SISTEMA, "sistema")
        u.atualizar("agenda_sync_pendencias", {"id": p["id"], "status": status, "ultimo_erro": erro,
                                               "updated_at": rec.iso(self._agora())}, versao_esperada=p["versao"])
        try:
            u.commit()
        except ConflitoVersao:
            logger.info("agenda sync: pendencia %s re-enfileirada por uma alteracao mais nova — fica pendente", p["id"])

    def _falhou(self, p: dict, exc: Exception) -> bool:
        n = int(p.get("tentativas") or 0) + 1
        morta = n >= MAX_TENTATIVAS
        logger.warning("agenda sync: push %s falhou (tentativa %d): %s", p["id"], n, exc)
        u = self.svc.uow(p["org_id"], SISTEMA, "sistema")
        u.atualizar("agenda_sync_pendencias", {
            "id": p["id"], "tentativas": n, "status": "morta" if morta else "pendente", "ultimo_erro": str(exc)[:500],
            "proxima_tentativa_em": rec.iso(self._agora() + backoff(n)), "updated_at": rec.iso(self._agora()),
        }, versao_esperada=p["versao"])
        if morta:
            u.log("compromisso", p["compromisso_id"], "google_falhou", {"vinculo_id": p["vinculo_id"], "erro": str(exc)[:300]})
        try:
            u.commit()
        except ConflitoVersao:
            logger.info("agenda sync: pendencia %s substituida durante a falha", p["id"])
        return morta

    def _enviar(self, p: dict) -> str:
        org = p["org_id"]
        v = self.repo.obter("agenda_google_vinculos", org, p["vinculo_id"])
        conexao = self.repo.obter("agenda_google_conexoes", org, v["conexao_id"]) if v else None
        if not v or not v.get("ativo") or not conexao or conexao.get("status") == "revogada":
            self._fechar(p, "morta", "espelho inativo")
            return "ignoradas"
        c = self.repo.obter("agenda_compromissos", org, p["compromisso_id"])
        if c is None:
            self._fechar(p, "morta", "evento inexistente")
            return "ignoradas"
        cliente = self._cliente(org, conexao)
        cal_g = v["google_calendar_id"]
        envio = p.get("enviar_convites") or "all"
        mapa = self._mapa(org, v["id"], compromisso_id=c["id"])

        alvo_gid = mapa["google_event_id"] if mapa else None
        if c.get("serie_id") and not alvo_gid:
            serie_mapa = self._mapa(org, v["id"], compromisso_id=c["serie_id"])
            if not serie_mapa:
                raise RuntimeError("série ainda não enviada ao Google")
            alvo_gid = gm.id_instancia(serie_mapa["google_event_id"], rec.parse_dt(c["original_inicio"]),
                                       bool(c.get("dia_inteiro")), c.get("fuso") or "UTC")

        if p["operacao"] == "excluir" or c.get("excluido_em"):
            if alvo_gid:
                try:
                    cliente.delete(cal_g, alvo_gid, send_updates=envio, if_match=mapa.get("etag") if mapa else None)
                except EtagConflict:
                    cliente.delete(cal_g, alvo_gid, send_updates=envio)
            u = self.svc.uow(org, SISTEMA, "sistema")
            if mapa:
                u.excluir("agenda_compromisso_google", mapa["id"])
            u.log("compromisso", c["id"], "google_enviado", {"vinculo_id": v["id"], "operacao": "excluir"})
            u.commit()
            self._fechar(p)
            return "enviadas"

        convidados = self.repo.listar("agenda_compromisso_convidados", org, {"compromisso_id": c["id"]})
        corpo = gm.para_google(c, convidados)
        if c.get("serie_id"):
            corpo.pop("recurrence", None)
        resultado = "enviadas"
        try:
            if alvo_gid:
                resp = cliente.patch(cal_g, alvo_gid, corpo, send_updates=envio, if_match=mapa.get("etag") if mapa else None)
            else:
                resp = cliente.insert(cal_g, corpo, send_updates=envio)
        except EtagConflict:
            resp, resultado = self._resolver_conflito(p, c, v, cliente, alvo_gid, corpo, envio)
            if resp is None:
                return resultado
        u = self.svc.uow(org, SISTEMA, "sistema")
        self._gravar_mapa(u, org, v["id"], c["id"], resp["id"], resp.get("etag"), int(c.get("versao") or 1))
        u.log("compromisso", c["id"], "google_enviado", {"vinculo_id": v["id"], "google_event_id": resp["id"]})
        u.commit()
        self._fechar(p)
        return resultado

    def _resolver_conflito(self, p, c, v, cliente, gid, corpo, envio):
        remoto = cliente.get(v["google_calendar_id"], gid)
        remoto_em = gm.atualizado_em(remoto) if remoto else None
        local_em = rec.parse_dt(c.get("updated_at") or c.get("created_at"))
        if remoto is not None and remoto_em is not None and remoto_em > local_em:
            u = self.svc.uow(p["org_id"], SISTEMA, "sistema")
            u.log("compromisso", c["id"], "google_conflito", {"vinculo_id": v["id"], "vencedor": "google",
                                                             "remoto_em": rec.iso(remoto_em), "local_em": rec.iso(local_em)})
            u.commit()
            self._aplicar_remoto(p["org_id"], v, remoto, forcar=True)
            self._fechar(p)
            return None, "conflitos"
        u = self.svc.uow(p["org_id"], SISTEMA, "sistema")
        u.log("compromisso", c["id"], "google_conflito", {"vinculo_id": v["id"], "vencedor": "plataforma",
                                                         "local_em": rec.iso(local_em)})
        u.commit()
        return cliente.patch(v["google_calendar_id"], gid, corpo, send_updates=envio), "conflitos"

    # ── pull ─────────────────────────────────────────────────────────────────
    def puxar_todos(self) -> dict[str, int]:
        tally = {"vinculos": 0, "aplicados": 0, "falhas": 0}
        for v in self.repo.vinculos_ativos():
            if v.get("direcao") == "enviar":
                continue
            tally["vinculos"] += 1
            try:
                tally["aplicados"] += self.puxar(v)
            except Exception:  # noqa: BLE001 — one mirror never kills the walk; logged loud, retried next tick
                tally["falhas"] += 1
                logger.exception("agenda sync: pull do vinculo %s falhou", v.get("id"))
        return tally

    def puxar(self, v: dict) -> int:
        org = v["org_id"]
        conexao = self.repo.obter("agenda_google_conexoes", org, v["conexao_id"])
        if not conexao or conexao.get("status") == "revogada":
            return 0
        cliente = self._cliente(org, conexao)
        cal_g = v["google_calendar_id"]
        try:
            pagina = cliente.list_changes(cal_g, sync_token=v.get("sync_token") or None,
                                          time_min=None if v.get("sync_token") else self._agora() - JANELA_INICIAL)
        except SyncTokenExpired:
            pagina = cliente.list_changes(cal_g, time_min=self._agora() - JANELA_INICIAL)
        # series before their instances, so an instance always finds its series' mapping
        itens = sorted(pagina.items, key=lambda e: 1 if e.get("recurringEventId") else 0)
        aplicados = 0
        for ev in itens:
            try:
                aplicados += self._aplicar_remoto(org, v, ev)
            except AgendaErro as exc:
                logger.warning("agenda sync: item %s do vinculo %s ignorado: %s", ev.get("id"), v["id"], exc.detalhe)
        u = self.svc.uow(org, SISTEMA, "sistema")
        u.atualizar("agenda_google_vinculos", {"id": v["id"], "sync_token": pagina.next_sync_token,
                                               "ultimo_pull_em": rec.iso(self._agora()), "updated_at": rec.iso(self._agora())})
        u.commit()
        return aplicados

    def _local_de(self, org: str, v: dict, ev: dict) -> Optional[dict]:
        mapa = self._mapa(org, v["id"], google_event_id=ev["id"])
        if mapa:
            return {"mapa": mapa, "id": mapa["compromisso_id"]}
        ext = ((ev.get("extendedProperties") or {}).get("private") or {})
        if ext.get("noctus_org") == str(org) and ext.get("noctus_id"):
            if self.repo.obter("agenda_compromissos", org, ext["noctus_id"]):
                return {"mapa": None, "id": ext["noctus_id"]}
        return None

    def _aplicar_remoto(self, org: str, v: dict, ev: dict, *, forcar: bool = False) -> int:
        local = self._local_de(org, v, ev)
        mapa = local["mapa"] if local else None
        if mapa and mapa.get("etag") == ev.get("etag") and not forcar:
            return 0  # our own push echoing back
        token = _VINCULO_DE_ORIGEM.set(v["id"])
        try:
            return self._aplicar(org, v, ev, local, forcar)
        finally:
            _VINCULO_DE_ORIGEM.reset(token)

    def _aplicar(self, org, v, ev, local, forcar) -> int:
        fz = (self.repo.obter("agenda_calendarios", org, v["calendario_id"]) or {}).get("fuso") or "America/Sao_Paulo"
        cancelado = ev.get("status") == "cancelled"
        serie_gid = ev.get("recurringEventId")
        c = self.repo.obter("agenda_compromissos", org, local["id"]) if local else None

        if c is not None and not forcar and int(c.get("versao") or 1) > int((local["mapa"] or {}).get("versao_sincronizada") or 0):
            # local unpushed change vs remote change: newer side wins
            remoto_em, local_em = gm.atualizado_em(ev), rec.parse_dt(c.get("updated_at") or c.get("created_at"))
            if remoto_em is not None and local_em >= remoto_em:
                u = self.svc.uow(org, SISTEMA, "sistema")
                u.log("compromisso", c["id"], "google_conflito", {"vinculo_id": v["id"], "vencedor": "plataforma", "no": "pull"})
                u.commit()
                return 0

        if cancelado:
            if c is not None and not c.get("excluido_em"):
                self.svc.excluir_compromisso(org, SISTEMA, c["id"], escopo="este" if c.get("serie_id") else "todos",
                                             origem="google", enviar_convites="none")
            elif c is None and serie_gid:
                serie = self._local_de(org, v, {"id": serie_gid})
                orig = gm.original_da_instancia(ev, fz)
                if serie and orig is not None:
                    s = self.repo.obter("agenda_compromissos", org, serie["id"])
                    if s and not s.get("excluido_em") and rec.eh_instancia(s, orig):
                        self.svc.excluir_compromisso(org, SISTEMA, s["id"], escopo="este", ocorrencia=rec.iso(orig),
                                                     origem="google", enviar_convites="none")
            if local and local["mapa"]:
                u = self.svc.uow(org, SISTEMA, "google")
                u.excluir("agenda_compromisso_google", local["mapa"]["id"])
                u.commit()
            return 1

        dados = gm.de_google(ev, fz)
        convidados = dados.pop("convidados")
        excecoes = dados.pop("excecoes")
        if c is None and serie_gid:
            serie = self._local_de(org, v, {"id": serie_gid})
            orig = gm.original_da_instancia(ev, fz)
            if not serie or orig is None:
                return 0
            dados.pop("rrule", None)
            res = self.svc.atualizar_compromisso(org, SISTEMA, serie["id"], {**dados, "convidados": convidados}, escopo="este",
                                                 ocorrencia=rec.iso(orig), origem="google", enviar_convites="none")
        elif c is None:
            res = self.svc.criar_compromisso(org, SISTEMA, {"calendario_id": v["calendario_id"], **dados, "convidados": convidados},
                                             origem="google", enviar_convites="none")
            if excecoes:
                res = self.svc.atualizar_compromisso(org, SISTEMA, res["id"], {"excecoes": excecoes}, origem="google",
                                                     enviar_convites="none")
        else:
            if c.get("excluido_em"):
                return 0
            mudancas = {k: val for k, val in dados.items() if val != c.get(k)}
            if c.get("rrule") and excecoes != (c.get("excecoes") or []):
                mudancas["excecoes"] = excecoes
            if c.get("serie_id"):
                mudancas.pop("rrule", None)
            res = self.svc.atualizar_compromisso(org, SISTEMA, c["id"], {**mudancas, "convidados": convidados}, origem="google",
                                                 enviar_convites="none")
        u = self.svc.uow(org, SISTEMA, "google")
        self._gravar_mapa(u, org, v["id"], res["id"], ev["id"], ev.get("etag"), int(res.get("versao") or 1))
        u.log("compromisso", res["id"], "google_importado", {"vinculo_id": v["id"], "google_event_id": ev["id"]})
        u.commit()
        return 1


__all__ = ["GoogleSync", "MAX_TENTATIVAS", "backoff", "id_mapa"]
