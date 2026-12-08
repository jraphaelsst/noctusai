"""The ONE intake seam (no edit to any ingestion path): every minute, for each org whose configuration is on, find leads of the configured sources
that have no case yet and appended `lead_recebido` (or `reentrada_registrada` on the person's open case). Every 15th minute it also reconciles open
cases against the people they point at (a merged person repoints, a deleted person closes the case and deletes its text rows).

No flood by construction: a lead opens a case only when BOTH `created_at` and `data_entrada` are on or after `entrada.desde` (a Meta backfill writes old
leads with today's `created_at`; `data_entrada` keeps the submission date). No `desde` / no `fontes` = no intake. Idempotent: the case id is
`uuid5(org, lead_id)`, the re-entry event id `uuid5(case, lead_id)`; a second run appends nothing.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from noctusai_lib.domain.event_store import ANY_VERSION, NewEvent

from . import catalogo as cat
from .domain import hoje_de, parse_dia, parse_dt
from .fontes import Fontes
from .repo import PreVendaRepo
from .schemas import ConfigConteudo

logger = logging.getLogger(__name__)

LOTE = 50
RECONCILIAR_A_CADA_MIN = 15


class IntakeServico:
    def __init__(self, *, store: Any, repo: PreVendaRepo, fontes: Fontes, clock: Optional[Callable[[], datetime]] = None) -> None:
        self.store, self.repo, self.fontes = store, repo, fontes
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def rodar(self, *, reconciliar: Optional[bool] = None) -> dict[str, int]:
        t = {"orgs": 0, "casos": 0, "reentradas": 0, "sem_pessoa": 0, "unificados": 0, "removidos": 0}
        agora = self.clock()
        fazer_reconciliacao = (agora.minute % RECONCILIAR_A_CADA_MIN == 0) if reconciliar is None else reconciliar
        for row in self.repo.listar_configs_vigentes():
            try:
                cfg = ConfigConteudo.model_validate(row["conteudo"])
            except Exception:  # noqa: BLE001 -- an invalid stored configuration is OFF for that org, loudly
                logger.error("pre_venda intake: configuration of org %s does not validate -- skipped", row.get("org_id"), exc_info=True)
                continue
            org, versao = str(row["org_id"]), int(row["versao"])
            if not cfg.ativo:
                continue
            t["orgs"] += 1
            if cfg.entrada.ativo and cfg.entrada.desde and cfg.entrada.fontes:
                self._entrada(org, versao, cfg, t)
            if fazer_reconciliacao:
                self._reconciliar(org, versao, t)
        return t

    # ------------------------------------------------------------------ intake

    def _entrada(self, org: str, versao: int, cfg: ConfigConteudo, t: dict[str, int]) -> None:
        desde = parse_dt(cfg.entrada.desde.isoformat() if cfg.entrada.desde else None)
        if desde is None:
            return
        roster: Optional[set[str]] = None
        for lead in self.fontes.leads_pendentes(org, desde, cfg.entrada.fontes, LOTE):
            lid = str(lead["id"])
            if self.repo.caso_do_lead(org, lid):
                continue
            cliente = self.fontes.anexar_pessoa(org, lead)
            if not cliente:
                t["sem_pessoa"] += 1
                continue
            cliente = str(cliente)
            if self._reentrada(org, versao, lid, cliente, t):
                continue
            caso_id = str(uuid.uuid5(uuid.UUID(org), lid))
            anterior = self.repo.ultimo_caso_encerrado_da_pessoa(org, cliente)
            dados = {"lead_id": lid, "cliente_id": cliente, "fonte": lead.get("origem_slug"), "imovel_codigo": lead.get("codigo_imovel"),
                     "entrou_em": str(lead.get("created_at")), "config_versao": versao}
            dia = parse_dia(lead.get("data_entrada"))
            if cfg.entrada.conferir_ate and dia is not None and dia < cfg.entrada.conferir_ate:
                dados["situacao_inicial"], dados["volta_em"] = "conferir", hoje_de(self.clock()).isoformat()      # imported: a person checks where it stands
            if roster is None:
                roster = {c["id"] for c in self.fontes.corretores(org)}
            if lead.get("corretor_id") and str(lead["corretor_id"]) in roster:                                   # the broker the lead already has
                dados["corretor_id"] = str(lead["corretor_id"])
            if anterior:
                dados["caso_anterior_id"] = str(anterior["caso_id"])
            ev = NewEvent("lead_recebido", dados, event_id=str(uuid.uuid5(uuid.UUID(caso_id), "lead_recebido")), metadata={"actor_kind": "system", "source": "intake"},
                          occurred_at=self.clock().isoformat())
            out = self.store.append(org, cat.STREAM, caso_id, [ev], expected_version=0)
            if out.status in ("ok", "replayed"):
                t["casos"] += 1
            elif out.code == "projection_failed" and self._reentrada(org, versao, lid, cliente, t):
                continue                                         # lost the race to another case of the same person: this lead is a re-entry
            else:
                logger.error("pre_venda intake: append refused org=%s lead=%s status=%s code=%s", org, lid, out.status, out.code)

    def _reentrada(self, org: str, versao: int, lead_id: str, cliente: str, t: dict[str, int]) -> bool:
        aberto = self.repo.caso_aberto_da_pessoa(org, cliente)
        if not aberto:
            return False
        caso_id = str(aberto["caso_id"])
        ev = NewEvent("reentrada_registrada", {"lead_id": lead_id, "config_versao": versao}, event_id=str(uuid.uuid5(uuid.UUID(caso_id), lead_id)),
                      metadata={"actor_kind": "system", "source": "intake"}, occurred_at=self.clock().isoformat())
        out = self.store.append(org, cat.STREAM, caso_id, [ev], expected_version=ANY_VERSION)
        if out.status in ("ok", "replayed"):
            t["reentradas"] += 1
            return True
        logger.error("pre_venda intake: re-entry refused org=%s case=%s code=%s", org, caso_id, out.code)
        return True                                              # never open a second case for the person; the next tick retries

    # ------------------------------------------------------------------ reconcile

    def _reconciliar(self, org: str, versao: int, t: dict[str, int]) -> None:
        abertos = [r for r in self.repo.casos_abertos(org) if r.get("cliente_id")]
        vivos = self.fontes.clientes_existentes(org, [str(r["cliente_id"]) for r in abertos])
        for r in abertos:
            cid = str(r["cliente_id"])
            if cid in vivos:
                continue
            caso_id = str(r["caso_id"])
            sobrevivente = self.fontes.unificado_para(org, cid)
            if sobrevivente is None:
                ev = NewEvent("pessoa_removida", {"config_versao": versao}, event_id=str(uuid.uuid5(uuid.UUID(caso_id), "pessoa_removida")),
                              metadata={"actor_kind": "system", "source": "intake"}, occurred_at=self.clock().isoformat())
                if self.store.append(org, cat.STREAM, caso_id, [ev], expected_version=ANY_VERSION).status in ("ok", "replayed"):
                    self.repo.apagar_dossie(org, caso_id)
                    t["removidos"] += 1
                continue
            outro = self.repo.caso_aberto_da_pessoa(org, sobrevivente)
            if outro and str(outro["caso_id"]) != caso_id:
                # both people had an open case: the newer one closes as `unificado`, the older keeps the person
                mais_novo, mais_velho = sorted((r, outro), key=lambda x: str(x["entrou_em"]), reverse=True)
                self._unificar(org, versao, str(mais_novo["caso_id"]), sobrevivente, encerrar=True)
                if str(mais_velho["caso_id"]) == caso_id:
                    self._unificar(org, versao, caso_id, sobrevivente, encerrar=False)
            else:
                self._unificar(org, versao, caso_id, sobrevivente, encerrar=False)
            t["unificados"] += 1

    def _unificar(self, org: str, versao: int, caso_id: str, para: str, *, encerrar: bool) -> None:
        ev = NewEvent("cliente_unificado", {"para_cliente_id": para, "encerrar": encerrar, "config_versao": versao},
                      event_id=str(uuid.uuid5(uuid.UUID(caso_id), f"unificado:{para}:{int(encerrar)}")), metadata={"actor_kind": "system", "source": "intake"},
                      occurred_at=self.clock().isoformat())
        out = self.store.append(org, cat.STREAM, caso_id, [ev], expected_version=ANY_VERSION)
        if out.status not in ("ok", "replayed"):
            logger.error("pre_venda intake: unify refused org=%s case=%s code=%s", org, caso_id, out.code)
