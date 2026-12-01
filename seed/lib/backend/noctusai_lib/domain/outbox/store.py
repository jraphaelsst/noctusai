"""The outbox store: row reads (`OrgTableStore`) + the atomic `OutboxLedger` (Protocol + Fake + Supabase + factory).

Every write that must be atomic -- enqueue (row + event), transition (state + event under the row lock), the drain's claim
(attempt + lease + event, cross-org, SKIP LOCKED) -- goes through the ledger. The Supabase ledger calls the `obx_*` RPCs; the
Fake mirrors their rules over the Fake table so the SAME suite runs against both.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping, Optional, Protocol, Sequence, runtime_checkable

from noctusai_lib.domain._organ_common import OrgTableStore, TableSpec, UniqueKey, make_org_table_store

from .config import OutboxConfig
from .errors import IllegalTransition, MessageNotFound, StatusMismatch
from .sql import ERR_ILLEGAL, ERR_MISMATCH, ERR_NOT_FOUND, UQ_IDEM
from .types import (
    DRAINABLE, EVENT_ENFILEIRADA, EVENT_NAO_SUPORTADA, EVENT_RETIDA, EVENT_TENTATIVA, INITIAL_STATUSES, STATUS_ENTREGUE,
    STATUS_PENDENTE, STATUS_RETIDO, TRANSITIONS,
)

T_MENSAGENS = "mensagens"
T_EVENTS = "events"
#: the patch keys `transicionar` honours
PATCH_KEYS = ("tentativas", "proxima_tentativa_em", "ultimo_erro", "resposta")


def table_specs(cfg: OutboxConfig) -> dict[str, TableSpec]:
    """The logical tables with the UNIQUE guard the DDL carries (so the Fake refuses what the database refuses)."""
    p = cfg.table_prefix
    return {
        T_MENSAGENS: TableSpec(
            cfg.table(T_MENSAGENS),
            unique=(UniqueKey(UQ_IDEM.format(p=p), ("idem_key",)),),
            defaults={"payload": {}, "tentativas": 0, "origem_evento_ref": None, "proxima_tentativa_em": None, "ultimo_erro": None,
                      "resposta": None, "entregue_em": None},
        ),
        T_EVENTS: TableSpec(
            cfg.table(T_EVENTS), timestamps=("created_at",),
            defaults={"de": None, "para": None, "tentativa": 0, "autor": None, "nota": None, "detalhe": None},
        ),
    }


def _ts(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


@runtime_checkable
class OutboxLedger(Protocol):
    """The atomic writes (RPC shapes).

    - `enfileirar(org, row) -> {"criada": bool, "divergente": bool, "mensagem": row}`
    - `transicionar(org, id, row) -> {"mensagem": row}`; raises `MessageNotFound` / `StatusMismatch` / `IllegalTransition`
    - `reservar(agora, limite, lease_s, destinos) -> [row, ...]` (cross-org; each row already carries the +1 attempt)
    """

    def enfileirar(self, org_id: str, row: Mapping[str, Any]) -> dict: ...

    def transicionar(self, org_id: str, mensagem_id: str, row: Mapping[str, Any]) -> dict: ...

    def reservar(self, agora: datetime, limite: int, lease_s: int, destinos: Optional[Sequence[str]] = None) -> list[dict]: ...


class FakeOutboxLedger:
    """In-memory ledger over the Fake tables: same refusals, same events, same idempotence as the `obx_*` RPCs."""

    def __init__(self, tables: OrgTableStore) -> None:
        self._t = tables
        self._orgs: list[str] = []  # the claim is cross-org; the Fake table is org-scoped, so remember who has rows

    def _event(self, org_id: str, msg: Mapping[str, Any], evento: str, *, de: Optional[str], para: Optional[str], autor: Any = None,
               nota: Any = None, detalhe: Any = None) -> None:
        self._t.insert(T_EVENTS, org_id, [{
            "mensagem_id": msg["id"], "evento": evento, "de": de, "para": para, "tentativa": int(msg.get("tentativas") or 0),
            "autor": autor or None, "nota": nota, "detalhe": detalhe or None,
        }])

    def enfileirar(self, org_id: str, row: Mapping[str, Any]) -> dict:
        org_id = str(org_id)
        status = row.get("status")
        if status not in INITIAL_STATUSES:
            raise IllegalTransition(ERR_ILLEGAL)
        idem = str(row["idem_key"]).strip()
        payload = dict(row.get("payload") or {})
        found = self._t.select(T_MENSAGENS, org_id, eq={"idem_key": idem}, limit=1)
        if found:
            m = found[0]
            divergente = m["destino"] != row["destino"] or m["operacao"] != row["operacao"] or dict(m["payload"]) != payload
            return {"criada": False, "divergente": divergente, "mensagem": m}
        m = self._t.insert(T_MENSAGENS, org_id, [{
            "destino": row["destino"], "operacao": row["operacao"], "payload": payload, "idem_key": idem,
            "motivo": str(row["motivo"]).strip(), "autor": str(row["autor"]).strip(), "origem_evento_ref": row.get("origem_evento_ref") or None,
            "status": status, "ultimo_erro": row.get("ultimo_erro"),
        }])[0]
        if org_id not in self._orgs:
            self._orgs.append(org_id)
        self._event(org_id, m, EVENT_ENFILEIRADA, de=None, para=status, autor=m["autor"], nota=m["motivo"],
                    detalhe={"origem_evento_ref": m["origem_evento_ref"]} if m["origem_evento_ref"] else None)
        if status != STATUS_PENDENTE:
            self._event(org_id, m, EVENT_RETIDA if status == STATUS_RETIDO else EVENT_NAO_SUPORTADA, de=None, para=status,
                        autor=m["autor"], nota=m.get("ultimo_erro"))
        return {"criada": True, "divergente": False, "mensagem": m}

    def transicionar(self, org_id: str, mensagem_id: str, row: Mapping[str, Any]) -> dict:
        org_id = str(org_id)
        m = self._t.get(T_MENSAGENS, org_id, str(mensagem_id))
        if m is None:
            raise MessageNotFound(ERR_NOT_FOUND)
        de, para = row.get("de"), row.get("para") or None
        if m["status"] != de or ("tentativa_esperada" in row and int(m["tentativas"]) != int(row["tentativa_esperada"])):
            raise StatusMismatch(ERR_MISMATCH)
        if para is not None and para not in TRANSITIONS.get(de, ()):
            raise IllegalTransition(ERR_ILLEGAL)
        patch: dict[str, Any] = {k: row[k] for k in PATCH_KEYS if k in row}
        if para is not None:
            patch["status"] = para
            if para == STATUS_ENTREGUE:
                patch["entregue_em"] = datetime.now(timezone.utc).isoformat()
        m = self._t.update(T_MENSAGENS, org_id, m["id"], patch) or m
        self._event(org_id, m, row["evento"], de=de, para=para, autor=row.get("autor"), nota=row.get("nota"), detalhe=row.get("detalhe"))
        return {"mensagem": m}

    def reservar(self, agora: datetime, limite: int, lease_s: int, destinos: Optional[Sequence[str]] = None) -> list[dict]:
        agora = _ts(agora)
        due: list[dict] = []
        for org in self._orgs:
            for m in self._t.select(T_MENSAGENS, org, in_={"status": list(DRAINABLE)}):
                when = m.get("proxima_tentativa_em")
                if (when is None or _ts(when) <= agora) and (destinos is None or m["destino"] in destinos):
                    due.append(m)
        due.sort(key=lambda m: (_ts(m.get("proxima_tentativa_em") or m["created_at"]), _ts(m["created_at"])))
        out = []
        for m in due[: max(limite, 0)]:
            lease = (agora + timedelta(seconds=max(lease_s, 30))).isoformat()
            m = self._t.update(T_MENSAGENS, m["org_id"], m["id"], {"tentativas": int(m["tentativas"]) + 1, "proxima_tentativa_em": lease})
            self._event(m["org_id"], m, EVENT_TENTATIVA, de=m["status"], para=None)
            out.append(m)
        return out


class SupabaseOutboxLedger:
    """The Real ledger: the `obx_*` RPCs over a SERVICE-ROLE client (schema-pinned, like the other organs)."""

    def __init__(self, client: Any, cfg: OutboxConfig) -> None:
        self._client, self._cfg = client, cfg

    def _rpc(self, name: str, params: dict) -> Any:
        try:
            data = self._client.rpc(self._cfg.table(name), params).execute().data
        except Exception as exc:  # noqa: BLE001 - narrowed below: only the RPCs' own refusals are translated, the rest re-raises
            text = str(exc)
            if ERR_NOT_FOUND in text:
                raise MessageNotFound(ERR_NOT_FOUND) from exc
            if ERR_MISMATCH in text:
                raise StatusMismatch(ERR_MISMATCH) from exc
            if ERR_ILLEGAL in text:
                raise IllegalTransition(ERR_ILLEGAL) from exc
            raise
        return data

    @staticmethod
    def _one(data: Any) -> dict:
        if isinstance(data, list):
            data = data[0] if data else {}
        return dict(data or {})

    def enfileirar(self, org_id: str, row: Mapping[str, Any]) -> dict:
        return self._one(self._rpc("enfileirar", {"p_org": str(org_id), "p_row": dict(row)}))

    def transicionar(self, org_id: str, mensagem_id: str, row: Mapping[str, Any]) -> dict:
        return self._one(self._rpc("transicionar", {"p_org": str(org_id), "p_id": str(mensagem_id), "p_row": dict(row)}))

    def reservar(self, agora: datetime, limite: int, lease_s: int, destinos: Optional[Sequence[str]] = None) -> list[dict]:
        data = self._rpc("reservar", {"p_agora": _ts(agora).isoformat(), "p_limite": int(limite), "p_lease_s": int(lease_s),
                                      "p_destinos": list(destinos) if destinos is not None else None})
        if isinstance(data, list) and len(data) == 1 and isinstance(data[0], list):  # a JSONB scalar wrapped by the driver
            data = data[0]
        return [dict(r) for r in (data or [])]


@dataclass(frozen=True)
class OutboxStore:
    tables: OrgTableStore
    ledger: OutboxLedger


def build_outbox_store(cfg: OutboxConfig, *, use_fake: bool = False, supabase_client: Any = None) -> OutboxStore:
    """The Fake store (`use_fake=True`) or the Supabase one. A missing client is a loud error, never a silent Fake."""
    tables = make_org_table_store(table_specs(cfg), use_fake=use_fake, supabase_client=supabase_client)
    if use_fake:
        return OutboxStore(tables, FakeOutboxLedger(tables))
    return OutboxStore(tables, SupabaseOutboxLedger(supabase_client, cfg))


__all__ = [
    "FakeOutboxLedger", "OutboxLedger", "OutboxStore", "PATCH_KEYS", "SupabaseOutboxLedger", "T_EVENTS", "T_MENSAGENS",
    "build_outbox_store", "table_specs",
]
