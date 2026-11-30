"""The access-fronts store: row reads (`OrgTableStore`) + the atomic `AccessFrontsLedger` (Protocol + Fake + Supabase).

Every write is an INTENT (`cadastrar_frente`, `conceder_frente`, ...) that changes a state row AND appends its event in ONE
transaction -- that is the ledger. The Supabase ledger calls one RPC per intent (`af_<intent>`) and `af_decidir`; the Fake mirrors
them over the Fake tables so the SAME suite runs against both. Reads go through the plain row store (service role).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional, Protocol, runtime_checkable

from noctusai_lib.domain._organ_common import OrgTableStore, TableSpec, UniqueKey, make_org_table_store

from .config import AccessFrontsConfig
from .decision import decide
from .errors import ERR_FRENTE, ERR_INVALIDO, ERR_PERFIL, LEDGER_ERRORS, LedgerRefusal
from .sql import INTENTS, UQ
from .types import LABEL_MAX, MODO_PADRAO, MODOS, NIVEIS, PRINCIPAL_ID_MAX, PRINCIPAL_KINDS, is_key

T_FRONTS, T_PROFILES, T_GRANTS, T_PRINCIPALS, T_CONFIG, T_EVENTS = (
    "fronts", "profiles", "profile_fronts", "principals", "config", "events",
)

_EVENT_COLUMNS = ("front_key", "profile_key", "principal_kind", "principal_id", "nivel", "modo_de", "modo_para", "label", "ativo",
                  "actor_kind", "actor_id", "note")


def table_specs(cfg: AccessFrontsConfig) -> dict[str, TableSpec]:
    """The logical tables with the UNIQUE guards the DDL carries (so the Fake refuses what the database refuses)."""
    p = cfg.table_prefix

    def uq(table: str) -> tuple[UniqueKey, ...]:
        name, cols = UQ[table]
        return (UniqueKey(name.format(p=p), cols or ("org_id",)),)

    return {
        T_FRONTS: TableSpec(cfg.table(T_FRONTS), unique=uq(T_FRONTS), defaults={"ativo": True}),
        T_PROFILES: TableSpec(cfg.table(T_PROFILES), unique=uq(T_PROFILES)),
        T_GRANTS: TableSpec(cfg.table(T_GRANTS), unique=uq(T_GRANTS)),
        T_PRINCIPALS: TableSpec(cfg.table(T_PRINCIPALS), unique=uq(T_PRINCIPALS)),
        T_CONFIG: TableSpec(cfg.table(T_CONFIG), unique=uq(T_CONFIG), defaults={"modo": MODO_PADRAO}),
        T_EVENTS: TableSpec(cfg.table(T_EVENTS), timestamps=("created_at",), defaults={c: None for c in _EVENT_COLUMNS}),
    }


@runtime_checkable
class AccessFrontsLedger(Protocol):
    """`record(org, intent, row)` -> `{"changed": bool, "event": str | None}` (raises `LedgerRefusal`);
    `decide(...)` -> the decision row (`permitido`, `motivo`, `modo`, `nivel_concedido`, `negacao_observada`)."""

    def record(self, org_id: str, intent: str, row: Mapping[str, Any]) -> dict: ...

    def decide(self, org_id: str, kind: str, principal_id: Optional[str], front: str, nivel: str, is_admin: bool) -> dict: ...


def _key_ok(value: Any) -> bool:
    return is_key(value)


def _label(value: Any) -> Optional[str]:
    text = value.strip() if isinstance(value, str) else ""
    return text or None


def _pid(value: Any) -> Optional[str]:
    text = value.strip() if isinstance(value, str) else ""
    return text if 1 <= len(text) <= PRINCIPAL_ID_MAX else None


def granted_levels(tables: OrgTableStore, org_id: str, kind: str, principal_id: Optional[str]) -> dict[str, str]:
    """`{front_key: nivel}` the principal's profile grants on ACTIVE (or not-yet-registered) fronts -- 3 reads, the same join
    `af_decidir` makes. Feeds the pure `decide` for a whole catalog at once (`/me`) without one RPC per front."""
    pid = principal_id.strip() if isinstance(principal_id, str) else ""
    if kind not in PRINCIPAL_KINDS or not pid:
        return {}
    bound = tables.select(T_PRINCIPALS, org_id, eq={"principal_kind": kind, "principal_id": pid}, limit=1)
    if not bound:
        return {}
    inactive = {r["key"] for r in tables.select(T_FRONTS, org_id, eq={"ativo": False})}
    grants = tables.select(T_GRANTS, org_id, eq={"profile_key": bound[0]["profile_key"]})
    return {g["front_key"]: g["nivel"] for g in grants if g["front_key"] not in inactive}


def current_modo(tables: OrgTableStore, org_id: str) -> str:
    rows = tables.select(T_CONFIG, org_id, limit=1)
    return rows[0]["modo"] if rows else MODO_PADRAO


class FakeAccessFrontsLedger:
    """In-memory ledger over the Fake tables: the same refusals, state rows, events and no-ops as the RPCs."""

    def __init__(self, tables: OrgTableStore) -> None:
        self._t = tables

    # -- helpers -----------------------------------------------------------------------------------------------------
    def _one(self, table: str, org_id: str, **eq: Any) -> Optional[dict]:
        rows = self._t.select(table, org_id, eq=eq, limit=1)
        return rows[0] if rows else None

    def _event(self, org_id: str, event: str, row: Mapping[str, Any], **cols: Any) -> None:
        self._t.insert(T_EVENTS, org_id, [{
            "event": event, **cols,
            "actor_kind": row.get("actor_kind") or None, "actor_id": row.get("actor_id") or None, "note": row.get("note"),
        }])

    @staticmethod
    def _refuse(code: str) -> LedgerRefusal:
        return LedgerRefusal(code)

    def _need_profile(self, org_id: str, key: str) -> None:
        if self._one(T_PROFILES, org_id, key=key) is None:
            raise self._refuse(ERR_PERFIL)

    @staticmethod
    def _changed(event: Optional[str]) -> dict:
        return {"changed": event is not None, "event": event}

    # -- the write ---------------------------------------------------------------------------------------------------
    def record(self, org_id: str, intent: str, row: Mapping[str, Any]) -> dict:
        if intent not in INTENTS:
            raise ValueError(f"unknown access-fronts intent {intent!r}")
        return getattr(self, f"_{intent}")(str(org_id), row)

    def _cadastrar_frente(self, org: str, row: Mapping[str, Any]) -> dict:
        key, label, ativo = row.get("key"), _label(row.get("label")), row.get("ativo")
        if not _key_ok(key):
            raise self._refuse(ERR_INVALIDO)
        old = self._one(T_FRONTS, org, key=key)
        if old is None:
            if label is None or len(label) > LABEL_MAX:
                raise self._refuse(ERR_INVALIDO)
            ativo = True if ativo is None else bool(ativo)
            self._t.insert(T_FRONTS, org, [{"key": key, "label": label, "ativo": ativo}])
            self._event(org, "frente_cadastrada", row, front_key=key, label=label, ativo=ativo)
            return self._changed("frente_cadastrada")
        label = label or old["label"]
        ativo = old["ativo"] if ativo is None else bool(ativo)
        if len(label) > LABEL_MAX:
            raise self._refuse(ERR_INVALIDO)
        if label == old["label"] and ativo == old["ativo"]:
            return self._changed(None)
        self._t.update(T_FRONTS, org, old["id"], {"label": label, "ativo": ativo})
        self._event(org, "frente_atualizada", row, front_key=key, label=label, ativo=ativo)
        return self._changed("frente_atualizada")

    def _criar_perfil(self, org: str, row: Mapping[str, Any]) -> dict:
        key, label = row.get("key"), _label(row.get("label"))
        if not _key_ok(key) or label is None or len(label) > LABEL_MAX:
            raise self._refuse(ERR_INVALIDO)
        old = self._one(T_PROFILES, org, key=key)
        if old is None:
            self._t.insert(T_PROFILES, org, [{"key": key, "label": label}])
            self._event(org, "perfil_criado", row, profile_key=key, label=label)
            return self._changed("perfil_criado")
        if old["label"] == label:
            return self._changed(None)
        self._t.update(T_PROFILES, org, old["id"], {"label": label})
        self._event(org, "perfil_atualizado", row, profile_key=key, label=label)
        return self._changed("perfil_atualizado")

    def _conceder_frente(self, org: str, row: Mapping[str, Any]) -> dict:
        profile, front, nivel = row.get("profile_key"), row.get("front_key"), row.get("nivel")
        if not _key_ok(profile) or not _key_ok(front) or nivel not in NIVEIS:
            raise self._refuse(ERR_INVALIDO)
        self._need_profile(org, profile)
        if self._one(T_FRONTS, org, key=front) is None:
            raise self._refuse(ERR_FRENTE)
        old = self._one(T_GRANTS, org, profile_key=profile, front_key=front)
        if old is not None and old["nivel"] == nivel:
            return self._changed(None)
        if old is not None:
            self._t.update(T_GRANTS, org, old["id"], {"nivel": nivel})
        else:
            self._t.insert(T_GRANTS, org, [{"profile_key": profile, "front_key": front, "nivel": nivel}])
        self._event(org, "frente_concedida", row, profile_key=profile, front_key=front, nivel=nivel)
        return self._changed("frente_concedida")

    def _revogar_frente(self, org: str, row: Mapping[str, Any]) -> dict:
        profile, front = row.get("profile_key"), row.get("front_key")
        if not _key_ok(profile) or not _key_ok(front):
            raise self._refuse(ERR_INVALIDO)
        old = self._one(T_GRANTS, org, profile_key=profile, front_key=front)
        if old is None:
            return self._changed(None)
        self._t.delete(T_GRANTS, org, old["id"])
        self._event(org, "frente_revogada", row, profile_key=profile, front_key=front, nivel=old["nivel"])
        return self._changed("frente_revogada")

    def _principal(self, row: Mapping[str, Any]) -> tuple[str, str]:
        kind, pid = row.get("principal_kind"), _pid(row.get("principal_id"))
        if kind not in PRINCIPAL_KINDS or pid is None:
            raise self._refuse(ERR_INVALIDO)
        return kind, pid

    def _vincular_principal(self, org: str, row: Mapping[str, Any]) -> dict:
        kind, pid = self._principal(row)
        profile = row.get("profile_key")
        if not _key_ok(profile):
            raise self._refuse(ERR_INVALIDO)
        self._need_profile(org, profile)
        old = self._one(T_PRINCIPALS, org, principal_kind=kind, principal_id=pid)
        if old is not None and old["profile_key"] == profile:
            return self._changed(None)
        if old is not None:
            self._t.update(T_PRINCIPALS, org, old["id"], {"profile_key": profile})
        else:
            self._t.insert(T_PRINCIPALS, org, [{"principal_kind": kind, "principal_id": pid, "profile_key": profile}])
        self._event(org, "principal_vinculado", row, principal_kind=kind, principal_id=pid, profile_key=profile)
        return self._changed("principal_vinculado")

    def _desvincular_principal(self, org: str, row: Mapping[str, Any]) -> dict:
        kind, pid = self._principal(row)
        old = self._one(T_PRINCIPALS, org, principal_kind=kind, principal_id=pid)
        if old is None:
            return self._changed(None)
        self._t.delete(T_PRINCIPALS, org, old["id"])
        self._event(org, "principal_desvinculado", row, principal_kind=kind, principal_id=pid, profile_key=old["profile_key"])
        return self._changed("principal_desvinculado")

    def _alterar_modo(self, org: str, row: Mapping[str, Any]) -> dict:
        modo = row.get("modo")
        if modo not in MODOS:
            raise self._refuse(ERR_INVALIDO)
        old = self._one(T_CONFIG, org)
        de = old["modo"] if old else MODO_PADRAO
        if de == modo:
            return self._changed(None)
        if old is None:
            self._t.insert(T_CONFIG, org, [{"modo": modo}])
        else:
            self._t.update(T_CONFIG, org, old["id"], {"modo": modo})
        self._event(org, "modo_alterado", row, modo_de=de, modo_para=modo)
        return self._changed("modo_alterado")

    def _registrar_negacao(self, org: str, row: Mapping[str, Any]) -> dict:
        front, nivel = row.get("front_key"), row.get("nivel")
        kind, pid = self._principal(row)
        if not _key_ok(front) or nivel not in NIVEIS:
            raise self._refuse(ERR_INVALIDO)
        self._event(org, "negacao_observada", row, front_key=front, nivel=nivel, principal_kind=kind, principal_id=pid)
        return self._changed("negacao_observada")

    # -- the decision ------------------------------------------------------------------------------------------------
    def decide(self, org_id: str, kind: str, principal_id: Optional[str], front: str, nivel: str, is_admin: bool) -> dict:
        org = str(org_id)
        if nivel not in NIVEIS:
            raise self._refuse(ERR_INVALIDO)
        modo = current_modo(self._t, org)
        pid = principal_id.strip() if isinstance(principal_id, str) else None
        concedido = granted_levels(self._t, org, kind, pid).get(front)
        d = decide(modo=modo, kind=kind, principal_id=pid, is_admin=bool(is_admin), concedido=concedido, nivel=nivel)
        return {"permitido": d.permitido, "motivo": d.motivo, "modo": d.modo, "nivel_concedido": d.nivel_concedido,
                "negacao_observada": d.negacao_observada}


class SupabaseAccessFrontsLedger:
    """The Real ledger: one RPC per intent + `af_decidir`, over a SERVICE-ROLE client (schema-pinned, like the other organs)."""

    def __init__(self, client: Any, cfg: AccessFrontsConfig) -> None:
        self._client, self._cfg = client, cfg

    def _call(self, name: str, params: dict) -> dict:
        try:
            data = self._client.rpc(name, params).execute().data
        except Exception as exc:  # noqa: BLE001 - narrowed below: only the RPC's own refusals are translated, the rest re-raises
            text = str(exc)
            for code in LEDGER_ERRORS:
                if code in text:
                    raise LedgerRefusal(code) from exc
            raise
        if isinstance(data, list):
            data = data[0] if data else {}
        return dict(data or {})

    def record(self, org_id: str, intent: str, row: Mapping[str, Any]) -> dict:
        if intent not in INTENTS:
            raise ValueError(f"unknown access-fronts intent {intent!r}")
        return self._call(self._cfg.table(intent), {"p_org": str(org_id), "p_row": dict(row)})

    def decide(self, org_id: str, kind: str, principal_id: Optional[str], front: str, nivel: str, is_admin: bool) -> dict:
        return self._call(self._cfg.table("decidir"), {
            "p_org": str(org_id), "p_kind": kind, "p_id": principal_id, "p_front": front, "p_nivel": nivel,
            "p_is_admin": bool(is_admin),
        })


@dataclass(frozen=True)
class AccessFrontsStore:
    tables: OrgTableStore
    ledger: AccessFrontsLedger


def build_access_fronts_store(cfg: AccessFrontsConfig, *, use_fake: bool = False, supabase_client: Any = None) -> AccessFrontsStore:
    """The Fake store (`use_fake=True`) or the Supabase one. A missing client is a loud error, never a silent Fake."""
    tables = make_org_table_store(table_specs(cfg), use_fake=use_fake, supabase_client=supabase_client)
    if use_fake:
        return AccessFrontsStore(tables, FakeAccessFrontsLedger(tables))
    return AccessFrontsStore(tables, SupabaseAccessFrontsLedger(supabase_client, cfg))


__all__ = [
    "AccessFrontsLedger", "AccessFrontsStore", "FakeAccessFrontsLedger", "SupabaseAccessFrontsLedger", "T_CONFIG", "T_EVENTS",
    "T_FRONTS", "T_GRANTS", "T_PRINCIPALS", "T_PROFILES", "build_access_fronts_store", "current_modo", "granted_levels",
    "table_specs",
]
