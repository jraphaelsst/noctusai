"""The notification-dispatch store: row reads (`OrgTableStore`) + the atomic `NotificationLedger` (Protocol + Fake + Supabase).

Every write that changes state is a ledger call: the Supabase ledger calls the organ's RPCs (one transaction each); the Fake
mirrors them over the Fake tables (same refusals, same events, same idempotence) so ONE suite runs against both.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Mapping, Optional, Protocol, Sequence, runtime_checkable

from noctusai_lib.domain._organ_common import OrgTableStore, TableSpec, UniqueKey, make_org_table_store

from .config import NotificationDispatchConfig
from .errors import InvalidState, LeaseLost, NotificationNotFound
from .sql import ERR_ESTADO, ERR_LEASE, ERR_NAO_ENCONTRADA, UQ_CONFIG_ORG, UQ_IDEM, UQ_PREF_PRINCIPAL
from .types import (
    CANAIS, EV_AGENDADA, EV_CONFIG, EV_EM_ENVIO, EV_PREFERENCIAS, FUSO_PADRAO, MODO_PADRAO, STATUS_AGENDADA, STATUS_ENVIANDO,
)

T_NOTIFICACOES = "notificacoes"
T_PREFERENCIAS = "preferencias"
T_CONFIG = "config"
T_EVENTS = "events"
_PREF_FIELDS = ("canais", "whatsapp_e164", "email", "silencio_inicio", "silencio_fim", "fuso", "tipos_desligados", "ativo")
_PATCHABLE = ("agendada_para", "canais", "canais_entregues", "tentativas", "ultimo_erro", "contexto")


def table_specs(cfg: NotificationDispatchConfig) -> dict[str, TableSpec]:
    """The logical tables with the UNIQUE guards the DDL carries (so the Fake refuses what the database refuses)."""
    p = cfg.table_prefix
    return {
        T_NOTIFICACOES: TableSpec(
            cfg.table(T_NOTIFICACOES), unique=(UniqueKey(UQ_IDEM.format(p=p), ("idem_key",)),),
            defaults={"status": STATUS_AGENDADA, "tentativas": 0, "canais_entregues": [], "contexto": {}, "worker_id": None,
                      "lease_ate": None, "ultimo_erro": None, "ref_kind": None, "ref_id": None},
        ),
        T_PREFERENCIAS: TableSpec(
            cfg.table(T_PREFERENCIAS), unique=(UniqueKey(UQ_PREF_PRINCIPAL.format(p=p), ("principal_kind", "principal_id")),),
            defaults={"canais": list(CANAIS), "whatsapp_e164": None, "email": None, "silencio_inicio": None,
                      "silencio_fim": None, "fuso": FUSO_PADRAO, "tipos_desligados": [], "ativo": True},
        ),
        T_CONFIG: TableSpec(
            cfg.table(T_CONFIG), unique=(UniqueKey(UQ_CONFIG_ORG.format(p=p), ()),),
            defaults={"modo": MODO_PADRAO, "tipos": {}},
        ),
        T_EVENTS: TableSpec(
            cfg.table(T_EVENTS), timestamps=("created_at",),
            defaults={"notificacao_id": None, "canal": None, "de_status": None, "para_status": None, "motivo": None,
                      "actor_kind": None, "actor_id": None, "remetente": None, "detalhe": {}},
        ),
    }


@runtime_checkable
class NotificationLedger(Protocol):
    """The atomic writes (RPC shapes). Raise `InvalidState` / `NotificationNotFound` / `LeaseLost`."""

    def agendar(self, org_id: str, row: Mapping[str, Any]) -> dict: ...

    def transicionar(self, org_id: str, notificacao_id: str, *, de: Sequence[str], para: str,
                     patch: Mapping[str, Any], eventos: Sequence[Mapping[str, Any]]) -> dict: ...

    def reivindicar(self, worker_id: str, limite: int, lease_s: int) -> dict: ...

    def salvar_preferencias(self, org_id: str, row: Mapping[str, Any]) -> dict: ...

    def salvar_config(self, org_id: str, row: Mapping[str, Any]) -> dict: ...


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _parse(value: Any) -> Optional[datetime]:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


class FakeNotificationLedger:
    """In-memory ledger over the Fake tables, mirroring the RPCs. `clock` is the database's `now()`."""

    def __init__(self, tables: OrgTableStore, *, clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> None:
        self._t = tables
        self._clock = clock
        self._orgs: set[str] = set()
        self._lock = threading.Lock()

    def _event(self, org_id: str, **fields: Any) -> dict:
        return self._t.insert(T_EVENTS, org_id, [fields])[0]

    def agendar(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org = str(org_id)
            self._orgs.add(org)
            found = self._t.select(T_NOTIFICACOES, org, eq={"idem_key": row["idem_key"]})
            if found:
                return {"changed": False, "row": found[0]}
            saved = self._t.insert(T_NOTIFICACOES, org, [{
                "tipo": row["tipo"], "principal_kind": row["principal_kind"], "principal_id": row["principal_id"],
                "ref_kind": row.get("ref_kind"), "ref_id": row.get("ref_id"), "agendada_para": row["agendada_para"],
                "canais": list(row["canais"]), "idem_key": row["idem_key"], "contexto": dict(row.get("contexto") or {}),
            }])[0]
            self._event(org, notificacao_id=saved["id"], evento=EV_AGENDADA, para_status=saved["status"],
                        actor_kind=row.get("actor_kind"), actor_id=row.get("actor_id"), remetente=row.get("remetente"),
                        detalhe={"agendada_para": saved["agendada_para"], "canais": list(saved["canais"])})
            return {"changed": True, "row": saved}

    def transicionar(self, org_id, notificacao_id, *, de, para, patch, eventos) -> dict:
        if not eventos:
            raise ValueError("ntf_evento_obrigatorio")
        with self._lock:
            org = str(org_id)
            row = self._t.get(T_NOTIFICACOES, org, str(notificacao_id))
            if row is None:
                raise NotificationNotFound(ERR_NAO_ENCONTRADA)
            if row["status"] not in de:
                raise InvalidState(ERR_ESTADO)
            if row["status"] == STATUS_ENVIANDO and "worker_id" in patch and row.get("worker_id") != patch["worker_id"]:
                raise LeaseLost(ERR_LEASE)
            upd: dict[str, Any] = {"status": para, "worker_id": None, "lease_ate": None}
            for k in _PATCHABLE:
                if k in patch:
                    upd[k] = list(patch[k]) if k in ("canais", "canais_entregues") else patch[k]
            novo = self._t.update(T_NOTIFICACOES, org, str(notificacao_id), upd)
            for ev in eventos:
                self._event(org, notificacao_id=str(notificacao_id), evento=ev["evento"], canal=ev.get("canal"),
                            de_status=row["status"], para_status=para, motivo=ev.get("motivo"),
                            actor_kind=ev.get("actor_kind"), actor_id=ev.get("actor_id"), remetente=ev.get("remetente"),
                            detalhe=dict(ev.get("detalhe") or {}))
            return {"row": novo}

    def reivindicar(self, worker_id: str, limite: int, lease_s: int) -> dict:
        with self._lock:
            now = self._clock()
            due: list[dict] = []
            for org in sorted(self._orgs):
                for r in self._t.select(T_NOTIFICACOES, org):
                    when = _parse(r["agendada_para"])
                    lease = _parse(r.get("lease_ate"))
                    if (r["status"] == STATUS_AGENDADA and when <= now) or (
                            r["status"] == STATUS_ENVIANDO and lease is not None and lease < now):
                        due.append(r)
            due.sort(key=lambda r: _parse(r["agendada_para"]))
            itens = []
            for r in due[: max(1, min(int(limite or 20), 100))]:
                novo = self._t.update(T_NOTIFICACOES, r["org_id"], r["id"], {
                    "status": STATUS_ENVIANDO, "worker_id": worker_id,
                    "lease_ate": _iso(now + timedelta(seconds=max(30, int(lease_s or 300)))),
                    "tentativas": int(r.get("tentativas") or 0) + 1,
                })
                self._event(r["org_id"], notificacao_id=r["id"], evento=EV_EM_ENVIO, de_status=r["status"],
                            para_status=STATUS_ENVIANDO, actor_kind="system", actor_id=worker_id,
                            detalhe={"tentativa": novo["tentativas"]})
                itens.append(novo)
            futuras = [
                _parse(r["agendada_para"]) for org in self._orgs for r in self._t.select(T_NOTIFICACOES, org)
                if r["status"] == STATUS_AGENDADA and _parse(r["agendada_para"]) > now
            ]
            return {"itens": itens, "proxima": _iso(min(futuras)) if futuras else None}

    def salvar_preferencias(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org = str(org_id)
            key = {"principal_kind": row["principal_kind"], "principal_id": row["principal_id"]}
            found = self._t.select(T_PREFERENCIAS, org, eq=key)
            values = {
                "canais": list(row.get("canais") or []), "whatsapp_e164": row.get("whatsapp_e164") or None,
                "email": row.get("email") or None, "silencio_inicio": row.get("silencio_inicio") or None,
                "silencio_fim": row.get("silencio_fim") or None, "fuso": row.get("fuso") or FUSO_PADRAO,
                "tipos_desligados": list(row.get("tipos_desligados") or []),
                "ativo": True if row.get("ativo") is None else bool(row.get("ativo")),
            }
            if found:
                antes = found[0]
                campos = sorted(k for k in _PREF_FIELDS if antes.get(k) != values[k])
                saved = self._t.update(T_PREFERENCIAS, org, antes["id"], values)
            else:
                campos = sorted(_PREF_FIELDS)
                saved = self._t.insert(T_PREFERENCIAS, org, [{**key, **values}])[0]
            if campos:
                self._event(org, evento=EV_PREFERENCIAS, actor_kind=row.get("actor_kind"), actor_id=row.get("actor_id"),
                            detalhe={**key, "campos": campos, "criada": not found})
            return {"changed": bool(campos), "row": saved}

    def salvar_config(self, org_id: str, row: Mapping[str, Any]) -> dict:
        with self._lock:
            org = str(org_id)
            found = self._t.select(T_CONFIG, org)
            values = {"modo": row["modo"], "tipos": dict(row.get("tipos") or {})}
            antes = found[0] if found else None
            if antes is not None:
                saved = self._t.update(T_CONFIG, org, antes["id"], values)
            else:
                saved = self._t.insert(T_CONFIG, org, [values])[0]
            changed = antes is None or antes["modo"] != values["modo"] or dict(antes.get("tipos") or {}) != values["tipos"]
            if changed:
                self._event(org, evento=EV_CONFIG, actor_kind=row.get("actor_kind"), actor_id=row.get("actor_id"),
                            detalhe={"modo_de": antes["modo"] if antes else MODO_PADRAO, "modo_para": values["modo"],
                                     "tipos_de": dict(antes.get("tipos") or {}) if antes else {},
                                     "tipos_para": values["tipos"]})
            return {"changed": changed, "row": saved}


class SupabaseNotificationLedger:
    """The Real ledger: the organ's RPCs over a SERVICE-ROLE client pinned to the product schema."""

    def __init__(self, client: Any, cfg: NotificationDispatchConfig) -> None:
        self._client, self._cfg = client, cfg

    def _rpc(self, name: str, params: dict) -> dict:
        try:
            data = self._client.rpc(self._cfg.table(name), params).execute().data
        except Exception as exc:  # noqa: BLE001 - only the RPCs' own refusals are translated; the rest re-raises
            text = str(exc)
            if ERR_LEASE in text:
                raise LeaseLost(ERR_LEASE) from exc
            if ERR_ESTADO in text:
                raise InvalidState(ERR_ESTADO) from exc
            if ERR_NAO_ENCONTRADA in text:
                raise NotificationNotFound(ERR_NAO_ENCONTRADA) from exc
            raise
        if isinstance(data, list):
            data = data[0] if data else {}
        return dict(data or {})

    def agendar(self, org_id, row) -> dict:
        return self._rpc("agendar", {"p_org": str(org_id), "p_row": dict(row)})

    def transicionar(self, org_id, notificacao_id, *, de, para, patch, eventos) -> dict:
        return self._rpc("transicionar", {"p_org": str(org_id), "p_id": str(notificacao_id), "p_de": list(de), "p_para": para,
                                          "p_patch": dict(patch), "p_eventos": [dict(e) for e in eventos]})

    def reivindicar(self, worker_id, limite, lease_s) -> dict:
        return self._rpc("reivindicar", {"p_worker": worker_id, "p_limite": int(limite), "p_lease_s": int(lease_s)})

    def salvar_preferencias(self, org_id, row) -> dict:
        return self._rpc("salvar_preferencias", {"p_org": str(org_id), "p_row": dict(row)})

    def salvar_config(self, org_id, row) -> dict:
        return self._rpc("salvar_config", {"p_org": str(org_id), "p_row": dict(row)})


@dataclass(frozen=True)
class NotificationStore:
    tables: OrgTableStore
    ledger: NotificationLedger


def build_notification_store(
    cfg: NotificationDispatchConfig, *, use_fake: bool = False, supabase_client: Any = None,
    clock: Optional[Callable[[], datetime]] = None,
) -> NotificationStore:
    """The Fake store (`use_fake=True`) or the Supabase one. A missing client is a loud error, never a silent Fake."""
    tables = make_org_table_store(table_specs(cfg), use_fake=use_fake, supabase_client=supabase_client)
    if use_fake:
        return NotificationStore(tables, FakeNotificationLedger(tables, **({"clock": clock} if clock else {})))
    return NotificationStore(tables, SupabaseNotificationLedger(supabase_client, cfg))


__all__ = [
    "FakeNotificationLedger", "NotificationLedger", "NotificationStore", "SupabaseNotificationLedger", "T_CONFIG", "T_EVENTS",
    "T_NOTIFICACOES", "T_PREFERENCIAS", "build_notification_store", "table_specs",
]
