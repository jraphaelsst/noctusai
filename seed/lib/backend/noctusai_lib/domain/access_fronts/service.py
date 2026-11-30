"""`AccessFrontsService` -- the org's access model (fronts, profiles, principals, mode) and THE question `check(principal, front,
nivel)`. Every write is one intent through the ledger (state + event, one transaction); reads go through the row store.

The host decides who may CALL the writes (the router gates them on org owner/admin). `check` is what `require_front` asks; under
`observar` a would-deny is let through AND recorded (`negacao_observada`) -- the evidence an admin reads before switching to
`aplicar`. Owner/admin users always pass; agents are deny-by-default in every mode.
"""
from __future__ import annotations

import logging
from typing import Any, Optional, Sequence

from .config import AccessFrontsConfig
from .decision import Decision, decide
from .errors import (
    ERR_FRENTE, ERR_PERFIL, FRENTE_INEXISTENTE, PERFIL_INEXISTENTE, AccessFrontsError, LedgerRefusal, invalid,
)
from .store import T_EVENTS, T_FRONTS, T_GRANTS, T_PRINCIPALS, T_PROFILES, AccessFrontsStore, current_modo, granted_levels
from .types import (
    LABEL_MAX, MODOS, NIVEIS, NIVEL_READ, NIVEL_WRITE, PRINCIPAL_AGENT, PRINCIPAL_KINDS, FrontSpec, Principal, is_key,
    validate_catalog,
)

logger = logging.getLogger(__name__)

MAX_EVENTS = 500


class AccessFrontsService:
    def __init__(self, store: AccessFrontsStore, cfg: AccessFrontsConfig, *, catalog: Sequence[FrontSpec] = ()) -> None:
        self.store, self._cfg = store, cfg
        self.catalog: tuple[FrontSpec, ...] = validate_catalog(catalog)

    # -- validation --------------------------------------------------------------------------------------------------
    @staticmethod
    def _key(field: str, value: Any) -> str:
        if not is_key(value):
            raise invalid(field, "Use letras minúsculas, números e _ (até 40 caracteres, começando por letra).")
        return value

    @staticmethod
    def _label(value: Any) -> str:
        text = value.strip() if isinstance(value, str) else ""
        if not text or len(text) > LABEL_MAX:
            raise invalid("label", f"Informe um nome de 1 a {LABEL_MAX} caracteres.")
        return text

    @staticmethod
    def _nivel(value: Any) -> str:
        if value not in NIVEIS:
            raise invalid("nivel", "O nível deve ser 'read' ou 'write'.")
        return value

    @staticmethod
    def _principal(p: Principal) -> Principal:
        if p.kind not in PRINCIPAL_KINDS or not isinstance(p.id, str) or not p.id.strip():
            raise invalid("principal", "Principal inválido: informe 'user' ou 'agent' e o identificador.")
        return p

    @staticmethod
    def _actor(actor: Optional[Principal]) -> dict:
        return {"actor_kind": actor.kind, "actor_id": actor.id} if actor is not None else {}

    def _record(self, org_id: str, intent: str, row: dict, actor: Optional[Principal]) -> dict:
        try:
            return self.store.ledger.record(org_id, intent, {**row, **self._actor(actor)})
        except LedgerRefusal as exc:
            if exc.code == ERR_PERFIL:
                raise AccessFrontsError(PERFIL_INEXISTENTE, "Perfil não encontrado.", 404, field="profile_key") from exc
            if exc.code == ERR_FRENTE:
                raise AccessFrontsError(FRENTE_INEXISTENTE, "Frente não encontrada.", 404, field="front_key") from exc
            raise invalid("payload", "Dados inválidos para o controle de frentes.") from exc

    # -- catalog -----------------------------------------------------------------------------------------------------
    def seed_catalog(self, org_id: str, *, actor: Optional[Principal] = None) -> list[dict]:
        """Write the catalog fronts the org does not have yet (idempotent; an admin's label / ativo edits are kept)."""
        have = {r["key"] for r in self.store.tables.select(T_FRONTS, org_id)}
        for spec in self.catalog:
            if spec.key not in have:
                self._record(org_id, "cadastrar_frente", {"key": spec.key, "label": spec.label}, actor)
        return self.list_fronts(org_id)

    def list_fronts(self, org_id: str) -> list[dict]:
        return self.store.tables.select(T_FRONTS, org_id, order=[("key", False)])

    def update_front(self, org_id: str, key: str, *, label: Optional[str] = None, ativo: Optional[bool] = None,
                     actor: Optional[Principal] = None) -> dict:
        self._key("key", key)
        row: dict = {"key": key}
        if label is not None:
            row["label"] = self._label(label)
        if ativo is not None:
            row["ativo"] = bool(ativo)
        if not any(f.get("key") == key for f in self.list_fronts(org_id)):
            spec = next((s for s in self.catalog if s.key == key), None)
            if spec is None:
                raise AccessFrontsError(FRENTE_INEXISTENTE, "Frente não encontrada.", 404, field="key")
            row.setdefault("label", spec.label)
        self._record(org_id, "cadastrar_frente", row, actor)
        return next(f for f in self.list_fronts(org_id) if f["key"] == key)

    # -- profiles ----------------------------------------------------------------------------------------------------
    def create_profile(self, org_id: str, key: str, label: str, *, actor: Optional[Principal] = None) -> dict:
        self._record(org_id, "criar_perfil", {"key": self._key("key", key), "label": self._label(label)}, actor)
        return next(p for p in self.list_profiles(org_id) if p["key"] == key)

    def list_profiles(self, org_id: str) -> list[dict]:
        grants = self.store.tables.select(T_GRANTS, org_id, order=[("front_key", False)])
        return [
            {"key": p["key"], "label": p["label"],
             "frentes": [{"front_key": g["front_key"], "nivel": g["nivel"]} for g in grants if g["profile_key"] == p["key"]]}
            for p in self.store.tables.select(T_PROFILES, org_id, order=[("key", False)])
        ]

    def grant(self, org_id: str, profile_key: str, front_key: str, nivel: str, *, actor: Optional[Principal] = None) -> dict:
        self._key("profile_key", profile_key)
        self._key("front_key", front_key)
        self._nivel(nivel)
        if any(s.key == front_key for s in self.catalog):
            self.seed_catalog(org_id, actor=actor)  # a catalog front can be granted before anyone opened the admin screen
        return self._record(org_id, "conceder_frente", {"profile_key": profile_key, "front_key": front_key, "nivel": nivel}, actor)

    def revoke(self, org_id: str, profile_key: str, front_key: str, *, actor: Optional[Principal] = None) -> dict:
        row = {"profile_key": self._key("profile_key", profile_key), "front_key": self._key("front_key", front_key)}
        return self._record(org_id, "revogar_frente", row, actor)

    # -- principals --------------------------------------------------------------------------------------------------
    def link_principal(self, org_id: str, principal: Principal, profile_key: str, *, actor: Optional[Principal] = None) -> dict:
        p = self._principal(principal)
        row = {"principal_kind": p.kind, "principal_id": p.id.strip(), "profile_key": self._key("profile_key", profile_key)}
        return self._record(org_id, "vincular_principal", row, actor)

    def unlink_principal(self, org_id: str, principal: Principal, *, actor: Optional[Principal] = None) -> dict:
        p = self._principal(principal)
        return self._record(org_id, "desvincular_principal", {"principal_kind": p.kind, "principal_id": p.id.strip()}, actor)

    def list_principals(self, org_id: str) -> list[dict]:
        return [
            {"principal_kind": r["principal_kind"], "principal_id": r["principal_id"], "profile_key": r["profile_key"],
             "updated_at": r.get("updated_at")}
            for r in self.store.tables.select(T_PRINCIPALS, org_id, order=[("principal_kind", False), ("principal_id", False)])
        ]

    # -- mode --------------------------------------------------------------------------------------------------------
    def get_modo(self, org_id: str) -> str:
        return current_modo(self.store.tables, org_id)

    def set_modo(self, org_id: str, modo: str, *, actor: Optional[Principal] = None) -> str:
        if modo not in MODOS:
            raise invalid("modo", "Modo deve ser 'desligado', 'observar' ou 'aplicar'.")
        self._record(org_id, "alterar_modo", {"modo": modo}, actor)
        return self.get_modo(org_id)

    def events(self, org_id: str, *, limit: int = MAX_EVENTS, offset: int = 0) -> list[dict]:
        """The access model's history, oldest first."""
        return self.store.tables.select(T_EVENTS, org_id, order=[("created_at", False)], limit=min(limit, MAX_EVENTS), offset=offset)

    # -- the question ------------------------------------------------------------------------------------------------
    def decide(self, org_id: str, principal: Optional[Principal], front: str, nivel: str) -> Decision:
        """The decision only (no side effect). An absent principal is refused (`sem_principal`)."""
        self._nivel(nivel)
        kind, pid, admin = (principal.kind, principal.id, principal.is_admin) if principal is not None else ("user", None, False)
        if kind == PRINCIPAL_AGENT:
            admin = False
        row = self.store.ledger.decide(org_id, kind, pid, front, nivel, admin)
        return Decision(bool(row.get("permitido")), str(row.get("motivo")), str(row.get("modo")), row.get("nivel_concedido"),
                        bool(row.get("negacao_observada")))

    def check(self, org_id: str, principal: Optional[Principal], front: str, nivel: str) -> Decision:
        """`decide` + the `observar` evidence: a let-through would-deny is recorded as `negacao_observada`."""
        decision = self.decide(org_id, principal, front, nivel)
        if decision.negacao_observada and principal is not None:
            logger.info("access_fronts.would_deny org=%s front=%s nivel=%s principal=%s:%s",
                        org_id, front, nivel, principal.kind, principal.id)
            try:
                self.store.ledger.record(org_id, "registrar_negacao", {
                    "front_key": front, "nivel": nivel, "principal_kind": principal.kind, "principal_id": principal.id,
                })
            except Exception:  # noqa: BLE001 - telemetry of a request we ALLOW: losing it must not fail the request; logged loud
                logger.warning("access_fronts.would_deny not recorded org=%s front=%s", org_id, front, exc_info=True)
        return decision

    def me(self, org_id: str, principal: Optional[Principal]) -> dict:
        """`{modo, frentes:[{key,label,nivel}], is_admin}` -- the fronts the principal may open (the nav filter).

        A fixed number of reads (mode, fronts, binding, grants) fed to the pure `decide` per front -- never one RPC per front.
        Under `observar` everything a user is let through is listed; nothing is recorded here (a nav render is not an access)."""
        rows = {r["key"]: r for r in self.list_fronts(org_id)}
        catalog_keys = [s.key for s in self.catalog]
        ordered = catalog_keys + sorted(k for k in rows if k not in set(catalog_keys))
        labels = {s.key: s.label for s in self.catalog}
        modo = current_modo(self.store.tables, org_id)
        kind, pid = (principal.kind, principal.id) if principal is not None else ("user", None)
        is_admin = bool(principal is not None and kind != PRINCIPAL_AGENT and principal.is_admin)
        granted = granted_levels(self.store.tables, org_id, kind, pid)
        frentes = []
        for key in ordered:
            row = rows.get(key)
            if row is not None and not row.get("ativo", True):
                continue
            for nivel in (NIVEL_WRITE, NIVEL_READ):
                if decide(modo=modo, kind=kind, principal_id=pid, is_admin=is_admin, concedido=granted.get(key), nivel=nivel).permitido:
                    frentes.append({"key": key, "label": row["label"] if row is not None else labels[key], "nivel": nivel})
                    break
        return {"modo": modo, "frentes": frentes, "is_admin": is_admin}


__all__ = ["AccessFrontsService", "MAX_EVENTS"]
