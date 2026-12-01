"""Quem recebe os avisos — CRUD over core `public.notification_owner_recipients` (migrations 118 + 125).

ONE shared recipient list for both notification audiences (owner request 2026-11-30): each person has a name, an
optional WhatsApp number (E.164, immutable — remove and re-add), an optional e-mail, and the channels they receive per
audience — ``canais_cliente`` (the client org's notices: WhatsApp and/or e-mail) and ``canais_interno`` (NoctusAI's own
notices: e-mail only, NEVER WhatsApp). The seed ``notify_owner`` and social-wiring's client notices read this list.

Every write is attributed to the admin (`alterado_por` on insert/update, the `remover_destinatario_dono` RPC for
removal); a SECURITY DEFINER trigger appends the matching `notification_owner_recipient_events` row in the same
transaction (adicionado / ativado / desativado / renomeado / email_alterado / canais_alterados / removido). Numbers and
addresses are shown to the admin and stored, but never logged.
"""
from __future__ import annotations

import os
import re
import uuid
from typing import Any, Iterable, Optional
from urllib.parse import urlparse

from noctusai_lib.domain.notification_catalog import AUDIENCE_CHANNELS, AUDIENCIA_CLIENTE, AUDIENCIA_INTERNO
from noctusai_lib.integrations.persistence.paging import iter_paged_rows
from noctusai_lib.primitives.phone import normalize_phone
from noctusai_lib.primitives.timeutil import now_utc

TABLE = "notification_owner_recipients"
KIND_TABLE = "notification_recipient_kind_canais"
KINDS_TABLE = "notification_kinds"
_FIELDS = ("id", "numero", "nome", "email", "canais_cliente", "canais_interno", "ativo", "created_at")
_COLUMNS = ", ".join(_FIELDS)
_UNIQUE_HINTS = ("duplicate key", "unique", "23505")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

OWNER_LINE_URL_ENV = "NOC_OWNER_LINE_WAHA_URL"


class InvalidNumber(ValueError):
    """The number is not a phone number we can normalize to E.164."""


class InvalidEmail(ValueError):
    """The e-mail is not an address."""


class ContactRequired(ValueError):
    """A recipient needs a WhatsApp number or an e-mail."""


class InvalidChannels(ValueError):
    """A channel the audience does not allow (WhatsApp for internal notices) or a channel with no address."""


class DuplicateNumber(ValueError):
    """The number is already a recipient."""


class DuplicateEmail(ValueError):
    """The e-mail is already a recipient."""


class ActorRequired(ValueError):
    """Every write is attributed to an admin (the DB refuses an event with no actor)."""


class RecipientNotFound(LookupError):
    """No recipient with that id."""


class KindNotFound(LookupError):
    """No such notification kind on the catalog."""


class KindNotClassified(ValueError):
    """The kind has no audience yet (its product's new image has not registered it)."""


def _public(row: dict) -> dict:
    out = {k: row.get(k) for k in _FIELDS}
    out["canais_cliente"] = list(row.get("canais_cliente") or [])
    out["canais_interno"] = list(row.get("canais_interno") or [])
    return out


def list_recipients(db: Any) -> list[dict]:
    rows = db.table(TABLE).select(_COLUMNS).order("created_at").execute().data or []
    return _with_kinds(db, [_public(r) for r in rows])


def _need_actor(user_id: Optional[str]) -> str:
    if not user_id:
        raise ActorRequired("ator_desconhecido")
    return user_id


def _email(value: Optional[str]) -> Optional[str]:
    email = (value or "").strip().lower()
    if not email:
        return None
    if len(email) > 254 or not _EMAIL_RE.match(email):
        raise InvalidEmail("email_invalido")
    return email


def _channels(audiencia: str, chosen: Optional[Iterable[str]], *, numero: Optional[str],
              email: Optional[str]) -> list[str]:
    """Dedup + validate one audience's channels against what the audience allows and the addresses the row has."""
    out: list[str] = []
    for canal in chosen or ():
        if canal not in AUDIENCE_CHANNELS[audiencia]:
            raise InvalidChannels("canal_nao_permitido")
        if (canal == "whatsapp" and not numero) or (canal == "email" and not email):
            raise InvalidChannels("canal_sem_endereco")
        if canal not in out:
            out.append(canal)
    return out


def _taken(db: Any, column: str, value: str, *, except_id: Optional[str] = None) -> bool:
    rows = db.table(TABLE).select("id").eq(column, value).execute().data or []
    return any(str(r.get("id")) != str(except_id) for r in rows)


def add_recipient(
    db: Any, *, numero: Optional[str], nome: Optional[str], user_id: Optional[str], email: Optional[str] = None,
    canais_cliente: Optional[Iterable[str]] = None, canais_interno: Optional[Iterable[str]] = None,
) -> dict:
    user_id = _need_actor(user_id)
    canonical: Optional[str] = None
    if (numero or "").strip():
        canonical = normalize_phone(numero)
        if not canonical:
            raise InvalidNumber("numero_invalido")
    address = _email(email)
    if not canonical and not address:
        raise ContactRequired("contato_obrigatorio")
    cliente = _channels(AUDIENCIA_CLIENTE, canais_cliente, numero=canonical, email=address)
    interno = _channels(AUDIENCIA_INTERNO, canais_interno, numero=canonical, email=address)
    if canonical and _taken(db, "numero", canonical):
        raise DuplicateNumber("numero_duplicado")
    if address and _taken(db, "email", address):
        raise DuplicateEmail("email_duplicado")
    try:
        rows = db.table(TABLE).insert({
            "id": str(uuid.uuid4()), "numero": canonical, "email": address, "ativo": True,
            "canais_cliente": cliente, "canais_interno": interno,
            "alterado_em": now_utc().isoformat(), "nome": (nome or "").strip() or None, "alterado_por": user_id,
        }).execute().data or []
    except Exception as exc:  # a concurrent insert of the same number / e-mail hits a UNIQUE constraint
        text = str(exc).lower()
        if any(h in text for h in _UNIQUE_HINTS):
            raise (DuplicateEmail("email_duplicado") if "email" in text else DuplicateNumber("numero_duplicado")) from exc
        raise
    return {**_public(rows[0]), "canais_por_tipo": []}


def update_recipient(db: Any, *, recipient_id: str, patch: dict, user_id: Optional[str]) -> dict:
    """`patch` carries only the fields the caller sent (`ativo`, `nome`, `email`, `canais_cliente`, `canais_interno`);
    the number is immutable. Channels are validated against the row's addresses AFTER the patch."""
    user_id = _need_actor(user_id)
    current = db.table(TABLE).select(_COLUMNS).eq("id", recipient_id).execute().data or []
    if not current:
        raise RecipientNotFound(recipient_id)
    row = current[0]
    values: dict = {}
    if "ativo" in patch and patch["ativo"] is not None:
        values["ativo"] = bool(patch["ativo"])
    if "nome" in patch:
        values["nome"] = (patch["nome"] or "").strip() or None
    address = row.get("email")
    if "email" in patch:
        address = _email(patch["email"])
        if not address and not row.get("numero"):
            raise ContactRequired("contato_obrigatorio")
        if address and _taken(db, "email", address, except_id=recipient_id):
            raise DuplicateEmail("email_duplicado")
        values["email"] = address
    for audiencia, col in ((AUDIENCIA_CLIENTE, "canais_cliente"), (AUDIENCIA_INTERNO, "canais_interno")):
        if col in patch and patch[col] is not None:
            # only what the caller sent is validated: a stored choice whose address is missing (a row from before
            # the e-mail existed) must not block an unrelated switch — delivery skips it until the address exists
            values[col] = _channels(audiencia, patch[col], numero=row.get("numero"), email=address)
        elif "email" in patch and not address and "email" in (row.get(col) or []):
            # the e-mail was removed: its channel goes with it (one update, so the trigger records both changes)
            values[col] = [c for c in row.get(col) or [] if c != "email"]
    if not values:
        return _with_kinds(db, [_public(row)])[0]
    values["alterado_por"] = user_id
    values["alterado_em"] = now_utc().isoformat()
    rows = db.table(TABLE).update(values).eq("id", recipient_id).execute().data or []
    if not rows:
        raise RecipientNotFound(recipient_id)
    return _with_kinds(db, [_public(rows[0])])[0]


# ── per-kind choices (recipient × kind × channel; migration 125) ─────────────────────────────────────────────────
def _with_kinds(db: Any, items: list[dict]) -> list[dict]:
    """Attach each recipient's per-kind choices as ``canais_por_tipo: [{product, kind, canais}]``."""
    if not items:
        return items
    by_rid: dict[str, list[dict]] = {}
    for r in iter_paged_rows(
        lambda a, b: db.table(KIND_TABLE).select("id, recipient_id, product, kind, canais").order("id")
        .range(a, b).execute().data,
        label=KIND_TABLE,
    ):
        by_rid.setdefault(str(r["recipient_id"]), []).append(
            {"product": r["product"], "kind": r["kind"], "canais": list(r.get("canais") or [])})
    for item in items:
        item["canais_por_tipo"] = sorted(by_rid.get(str(item["id"]), []), key=lambda c: (c["product"], c["kind"]))
    return items


def _kind_audience(db: Any, product: str, kind: str) -> str:
    rows = (db.table(KINDS_TABLE).select("audiencia").eq("product", product).eq("kind", kind).execute().data or [])
    if not rows:
        raise KindNotFound(f"{product}/{kind}")
    audiencia = rows[0].get("audiencia")
    if audiencia not in (AUDIENCIA_CLIENTE, AUDIENCIA_INTERNO):
        raise KindNotClassified(f"{product}/{kind}")  # the product's new image has not registered the audience yet
    return audiencia


def _recipient_row(db: Any, recipient_id: str) -> dict:
    rows = db.table(TABLE).select(_COLUMNS).eq("id", recipient_id).execute().data or []
    if not rows:
        raise RecipientNotFound(recipient_id)
    return rows[0]


def set_kind_channels(
    db: Any, *, recipient_id: str, product: str, kind: str, canais: Iterable[str], user_id: Optional[str],
) -> dict:
    """For ONE kind, this person receives exactly ``canais`` (overrides the audience default). Returns the recipient."""
    user_id = _need_actor(user_id)
    row = _recipient_row(db, recipient_id)
    checked = _channels(_kind_audience(db, product, kind), canais, numero=row.get("numero"), email=row.get("email"))
    db.table(KIND_TABLE).upsert(
        {"recipient_id": recipient_id, "product": product, "kind": kind, "canais": checked,
         "alterado_por": user_id, "alterado_em": now_utc().isoformat()},
        on_conflict="recipient_id,product,kind",
    ).execute()
    return _with_kinds(db, [_public(row)])[0]


def clear_kind_channels(db: Any, *, recipient_id: str, product: str, kind: str, user_id: Optional[str]) -> dict:
    """Back to the audience default for this person × kind (one RPC = one transaction, actor recorded)."""
    user_id = _need_actor(user_id)
    row = _recipient_row(db, recipient_id)
    db.rpc("restaurar_canais_tipo_destinatario",
           {"p_recipient": recipient_id, "p_product": product, "p_kind": kind, "p_ator": user_id}).execute()
    return _with_kinds(db, [_public(row)])[0]


def delete_recipient(db: Any, *, recipient_id: str, user_id: Optional[str]) -> None:
    """One RPC = one transaction: DELETE ... RETURNING with the actor passed to the event trigger."""
    user_id = _need_actor(user_id)
    deleted = db.rpc("remover_destinatario_dono", {"p_id": recipient_id, "p_ator": user_id}).execute().data
    if not deleted:
        raise RecipientNotFound(recipient_id)


def owner_line_status() -> dict:
    """Is the NoctusAI line configured here? Derived from env only — never a call to the instance."""
    url = (os.environ.get(OWNER_LINE_URL_ENV) or "").strip()
    if not url:
        return {"configurada": False, "instancia": None}
    host = urlparse(url if "://" in url else f"//{url}").netloc
    return {"configurada": True, "instancia": host or None}


__all__ = [
    "ActorRequired", "ContactRequired", "DuplicateEmail", "DuplicateNumber", "InvalidChannels", "InvalidEmail",
    "KindNotClassified", "KindNotFound", "clear_kind_channels", "set_kind_channels",
    "InvalidNumber", "RecipientNotFound", "add_recipient", "delete_recipient", "list_recipients", "owner_line_status",
    "update_recipient",
]
