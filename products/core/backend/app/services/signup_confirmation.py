"""Sign-up with proof of e-mail: nothing a caller typed becomes an account until the mailbox answers.

The rule that makes squatting harmless: **the password that ends up on the account is the one typed by
whoever holds the link**, never the one typed in the sign-up form. So:

- `start` writes a `signup_requests` row (migration 136) and mails a link. No Supabase identity, no
  organization, no profile exists yet, so there is nothing for a squatter to sign in to.
- `confirm` (link + password) creates the identity, the organization and the profile together -- the
  journey invariant (KB § PRODUCTS/core/SIGNUP-ONBOARDING-JOURNEY.md) -- and closes every other pending
  request of that address.
- Requests never replace each other: a later sign-up for the same address cannot kill the owner's link, and
  any link that reached the mailbox lets its owner in.

Both links are token-links (`noctusai_lib.api.token_link`, KB § PATTERNS/security/access-tiers.md): a UUID derived from
the row id with the server secret, stored only as a digest, so the same link can be sent again without keeping it. The
link of the e-mail confirms; `reenvio`, handed to the person who signed up, can only ask for the message again.

Never log an address or a token here: ids only.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import re
import uuid
from datetime import datetime, timedelta
from typing import Any, Callable, Optional

from fastapi import HTTPException

from app.config import settings
from app.services import email_service, org_provisioning
from app.services.lifecycle_logs import require_ok, signup_request_log
from noctusai_lib.api.token_link import TokenLinkError, TokenLinkGone
from noctusai_lib.domain.transition_log import TransitionLog
from noctusai_lib.primitives.timeutil import now_utc

logger = logging.getLogger(__name__)

TABLE = "signup_requests"
LINK_TTL = timedelta(hours=24)
#: How long an unanswered request keeps its personal data after the link expired.
RETENTION_AFTER_EXPIRY = timedelta(days=7)
RESEND_COOLDOWN_S = 60
MAX_SENDS_PER_HOUR = 5

#: Key `row_by_*` adds for `resolve_token_link(expires_field=...)`: how long a link can still be renewed.
RENEWABLE_UNTIL = "renewable_until"

_LINK_PURPOSE = "core.signup.confirm"
_RESEND_PURPOSE = "core.signup.resend"
_EMAIL_RE = re.compile(r"^[^\s@<>\"',;]+@[^\s@<>\"',;]+\.[^\s@<>\"',;]+$")
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
_SCRUBBED = {"email": None, "nome": None, "empresa": None, "password_verifier": None}

#: DI seam for tests: `(db) -> TransitionLog`.
_log_factory: Callable[[Any], TransitionLog] = signup_request_log


def set_log_factory(factory: Callable[[Any], TransitionLog]) -> Callable[[Any], TransitionLog]:
    """Install a transition-log factory; returns the previous one so a fixture can restore it."""
    global _log_factory
    previous, _log_factory = _log_factory, factory
    return previous


def refusal(status: int, code: str, detail: str, *, headers: Optional[dict] = None, **extra: Any) -> HTTPException:
    return HTTPException(status_code=status, detail={"detail": detail, "code": code, **extra}, headers=headers)


# --- inputs ---------------------------------------------------------------------------------------------


def normalize_email(raw: str) -> str:
    email = (raw or "").strip().lower()
    if len(email) > 254 or not _EMAIL_RE.match(email):
        raise refusal(400, "email_invalido", "Informe um e-mail válido, como voce@empresa.com.")
    return email


def _safe_next(raw: Optional[str]) -> Optional[str]:
    """Path-only, same rule as the SPA's `sanitizeNext`: anything else is dropped."""
    if not raw or len(raw) > 512 or not raw.startswith("/") or raw.startswith("//") or "\\" in raw:
        return None
    return None if re.search(r"[\x00-\x1f\x7f]", raw) else raw


def _safe_produto(raw: Optional[str]) -> Optional[str]:
    slug = (raw or "").strip().lower()
    return slug if _SLUG_RE.match(slug) else None


def password_verifier(email: str, password: str) -> str:
    """Peppered scrypt digest. The salt is derived from the address (keyed with the server secret), so one
    computation is enough to compare with every pending request of that address -- and the same one runs when
    there is none, so timing does not tell the two apart."""
    salt = hmac.new(settings.jwt_secret.encode(), f"signup-verifier:{email}".encode(), hashlib.sha256).digest()
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32).hex()


# --- links ----------------------------------------------------------------------------------------------


def _token(purpose: str, row_id: str) -> str:
    """The row's 128-bit token for `purpose`: only the server can compute it, and it is the same every time."""
    mac = hmac.new(settings.jwt_secret.encode(), f"{purpose}:{row_id}".encode(), hashlib.sha256).digest()
    return str(uuid.UUID(bytes=mac[:16]))


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _by_digest(db: Any, columns: tuple[str, ...], token: str) -> Optional[dict]:
    for column in columns:
        rows = db.table(TABLE).select("*").eq(column, _digest(token)).limit(1).execute().data or []
        if rows:
            # Past this moment the sweep has emptied the row: not even renewable.
            return {**rows[0], RENEWABLE_UNTIL: _when(rows[0]["expires_at"]) + RETENTION_AFTER_EXPIRY}
    return None


def row_by_link(db: Any, token: str) -> Optional[dict]:
    """`fetch` of `resolve_token_link` for the e-mailed link."""
    return _by_digest(db, ("link_digest",), token)


def row_by_link_or_handle(db: Any, token: str) -> Optional[dict]:
    """`fetch` for the resend route: the sign-up's handle, or an (expired) link."""
    return _by_digest(db, ("resend_digest", "link_digest"), token)


def resend_handle(row: dict) -> str:
    return _token(_RESEND_PURPOSE, row["id"])


# --- reads ----------------------------------------------------------------------------------------------


def find_identity(db: Any, email: str) -> Optional[dict]:
    """`{user_id, confirmed, has_profile, metadata_keys}` of the address, or None (RPC, service role)."""
    return db.rpc("signup_identity", {"p_email": email}).execute().data or None


def _pending_rows(db: Any, email: str) -> list[dict]:
    return (db.table(TABLE).select("*").eq("email", email).eq("status", "pending")
            .order("created_at", desc=True).limit(200).execute().data or [])


def _when(value: Any) -> Optional[datetime]:
    if value is None or isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _expired(row: dict) -> bool:
    return _when(row["expires_at"]) <= now_utc()


def pending_with_password(db: Any, email: str, password: str) -> Optional[dict]:
    """The newest pending request whose signer typed exactly this password. Always pays for one digest."""
    digest = password_verifier(email, password)
    match = None
    for row in _pending_rows(db, email):
        if hmac.compare_digest(row.get("password_verifier") or "", digest) and match is None:
            match = row
    return match


# --- sending --------------------------------------------------------------------------------------------


def _deliver(db: Any, row: dict) -> dict:
    """Send the link and record what happened. `{"email_enviado", "motivo"?, "aguarde_s"}` -- the truth."""
    hour_ago = now_utc() - timedelta(hours=1)
    recent = [r for r in _pending_rows(db, row["email"]) if (_when(r.get("last_sent_at")) or hour_ago) > hour_ago]
    if sum(int(r.get("sent_count") or 0) for r in recent) >= MAX_SENDS_PER_HOUR:
        return {"email_enviado": False, "motivo": "limite", "aguarde_s": RESEND_COOLDOWN_S}

    log = _log_factory(db)
    link = f"{settings.app_base_url.rstrip('/')}/confirmar-email#token={_token(_LINK_PURPOSE, row['id'])}"
    sent = email_service.send_signup_confirmation(to=row["email"], link=link)
    if not sent:
        logger.error("signup: confirmation message not sent request_id=%s", row["id"])
        require_ok("signup_request", row["id"], log.transition(
            row["org_id"], row["id"], from_state="pending", to_state="pending",
            event_type="confirmation_send_failed", actor_kind="system"))
        return {"email_enviado": False, "motivo": "falha", "aguarde_s": 0}

    now = now_utc()
    count = int(row.get("sent_count") or 0) + 1
    db.table(TABLE).update({
        "sent_count": count, "last_sent_at": now.isoformat(), "expires_at": (now + LINK_TTL).isoformat(),
    }).eq("id", row["id"]).execute()
    require_ok("signup_request", row["id"], log.transition(
        row["org_id"], row["id"], from_state="pending", to_state="pending",
        event_type="confirmation_sent", data={"envio": count}, actor_kind="system"))
    return {"email_enviado": True, "aguarde_s": RESEND_COOLDOWN_S}


def start(db: Any, *, email: str, password: str, nome: str, empresa: str, org_type: str, number_of_users: int,
          plan_price_id: Optional[str] = None, produto: Optional[str] = None, next_path: Optional[str] = None,
          invitation_id: Optional[str] = None) -> dict:
    """Record the request and mail the link. `email` is already normalized."""
    identity = find_identity(db, email)
    if identity and identity.get("confirmed") and identity.get("has_profile"):
        raise refusal(409, "conta_existente",
                      "Já existe uma conta com este e-mail. Entre com a sua senha ou use \"Esqueci minha senha\".")

    now, row_id = now_utc(), str(uuid.uuid4())
    result = db.table(TABLE).insert({
        "id": row_id, "link_digest": _digest(_token(_LINK_PURPOSE, row_id)),
        "resend_digest": _digest(_token(_RESEND_PURPOSE, row_id)), "org_id": str(uuid.uuid4()), "status": "pending", "email": email,
        "nome": nome.strip().title(), "empresa": empresa.strip(), "org_type": org_type,
        "number_of_users": number_of_users, "plan_price_id": plan_price_id,
        "produto": _safe_produto(produto), "next_path": _safe_next(next_path) if _safe_produto(produto) else None,
        "invitation_id": invitation_id, "password_verifier": password_verifier(email, password),
        "expires_at": (now + LINK_TTL).isoformat(), "created_at": now.isoformat(),
    }).execute()
    row = result.data[0]
    require_ok("signup_request", row["id"], _log_factory(db).record_created(
        row["org_id"], row["id"],
        data={"org_type": org_type, "produto": row["produto"], "com_plano": bool(plan_price_id),
              "com_convite": bool(invitation_id)}, actor_kind="system"))
    logger.info("auth: signup requested request_id=%s", row["id"])
    return {"estado": "confirmacao_pendente", "email": email, "reenvio": resend_handle(row), **_deliver(db, row)}


def resend(db: Any, row: dict) -> dict:
    """Send again, to the address on the request only."""
    _require_open(row)
    last = _when(row.get("last_sent_at"))
    wait = RESEND_COOLDOWN_S - int((now_utc() - last).total_seconds()) if last else 0
    if wait > 0:
        raise refusal(429, "aguarde", "Já enviamos um link há pouco. Aguarde para pedir outro.",
                      headers={"Retry-After": str(wait)}, aguarde_s=wait)
    return _deliver(db, row)


# --- the link -------------------------------------------------------------------------------------------


def _used(row: dict) -> bool:
    """Closed -- or emptied by a confirmation whose last step (moving the state) was cut off."""
    return row["status"] != "pending" or row["email"] is None


def link_refusal(exc: TokenLinkError) -> HTTPException:
    if isinstance(exc, TokenLinkGone):
        return refusal(410, "cadastro_expirado", "Este cadastro expirou. Crie a conta de novo.")
    return refusal(404, "link_invalido", "Este link não é válido. Confira se ele foi copiado inteiro.")


def _require_open(row: dict) -> None:
    if row["status"] == "expired":
        raise refusal(410, "cadastro_expirado", "Este cadastro expirou. Crie a conta de novo.")
    if _used(row):
        raise refusal(409, "link_usado", "Este e-mail já foi confirmado. Entre com a sua senha.")


def inspect(row: dict) -> dict:
    """What the confirmation page shows. Reading never confirms: mail scanners open links."""
    if row["status"] == "expired":
        return {"estado": "cadastro_expirado"}
    if _used(row):
        return {"estado": "usado"}
    return {"estado": "expirado" if _expired(row) else "pendente", "email": row["email"], "nome": row["nome"],
            "empresa": row["empresa"], "produto": row["produto"], "next": row["next_path"]}


def _close(db: Any, row: dict, *, to_state: str, event_type: str, **fields: Any) -> None:
    """Erase the personal data, then move the state (the table refuses a closed row that still has any)."""
    db.table(TABLE).update({**_SCRUBBED, **fields}).eq("id", row["id"]).execute()
    require_ok("signup_request", row["id"], _log_factory(db).transition(
        row["org_id"], row["id"], from_state="pending", to_state=to_state, event_type=event_type,
        actor_id=fields.get("user_id"), actor_kind="user" if fields.get("user_id") else "system"))


def _supersede_others(db: Any, email: str) -> None:
    for other in _pending_rows(db, email):
        _close(db, other, to_state="superseded", event_type="superseded")


def _identity_for(db: Any, row: dict, password: str) -> tuple[str, bool]:
    """`(user_id, already_had_an_account)`. After this, the link's holder can sign in -- and only them."""
    identity = find_identity(db, row["email"])
    if identity is None:
        created = db.auth.admin.create_user({"email": row["email"], "password": password, "email_confirm": True})
        if not created.user:
            raise RuntimeError("auth provider returned no user")
        user_id = str(created.user.id)
    else:
        user_id = str(identity["user_id"])
        ours = str(row.get("user_id") or "") == user_id  # an earlier try of this same link got this far
        if identity["confirmed"] and not ours:
            if identity["has_profile"]:
                _supersede_others(db, row["email"])
                raise refusal(409, "conta_existente", "Já existe uma conta com este e-mail. Entre com a sua senha.")
            return user_id, True  # known to another product only: their password stays theirs
        # Unconfirmed: whoever made it never proved the address. Replace the password and drop every claim
        # planted in the metadata (Supabase's own public sign-up accepts any), THEN confirm -- one call.
        db.auth.admin.update_user_by_id(user_id, {
            "password": password, "email_confirm": True,
            "user_metadata": {key: None for key in identity.get("metadata_keys") or []},
        })
    db.table(TABLE).update({"user_id": user_id}).eq("id", row["id"]).execute()
    return user_id, False


def confirm(db: Any, row: dict, *, password: str, nome: Optional[str] = None, empresa: Optional[str] = None) -> dict:
    """Prove the address: identity + organization + profile + metadata, then close the request.

    Safe to repeat after a failure halfway: the organization id is reserved on the row and every step checks
    what is already there."""
    _require_open(row)
    if _expired(row):
        raise refusal(410, "link_expirado", "Este link expirou. Peça um novo para continuar.")

    nome = (nome or "").strip().title() or row["nome"]
    empresa = (empresa or "").strip() or row["empresa"]
    email = row["email"]
    user_id, had_account = _identity_for(db, row, password)

    org_rows = db.table("organizations").select("id, nome").eq("id", row["org_id"]).execute().data or []
    org = org_rows[0] if org_rows else org_provisioning.create_owned_org(
        db, owner_id=user_id, nome=empresa, slug_base=empresa, org_type=row["org_type"], category="normal",
        number_of_users=row["number_of_users"], id=row["org_id"])
    if not db.table("noctus_users").select("id").eq("id", user_id).execute().data:
        db.table("noctus_users").insert({
            "id": user_id, "email": email, "nome": nome, "org_id": org["id"], "role": "user", "org_role": "owner",
        }).execute()
    db.auth.admin.update_user_by_id(user_id, {"user_metadata": {"org_id": org["id"]}})

    _close(db, row, to_state="confirmed", event_type="confirmed", user_id=user_id,
           confirmed_at=now_utc().isoformat())
    _supersede_others(db, email)
    logger.info("auth: signup confirmed user_id=%s org_id=%s", user_id, org["id"])

    data = {"user_id": user_id, "org_id": org["id"], "org_nome": org["nome"], "nome": nome, "email": email,
            "conta_existente": had_account, "produto": row["produto"], "next": row["next_path"]}
    invite = _pending_invitation(db, row.get("invitation_id"))
    if invite:
        data["next_step"] = {"action": "accept_invite", "token": invite["token"]}
    elif row.get("plan_price_id"):
        data["next_step"] = {"action": "subscribe", "plan_price_id": row["plan_price_id"]}
    return data


def _pending_invitation(db: Any, invitation_id: Optional[str]) -> Optional[dict]:
    if not invitation_id:
        return None
    rows = db.table("invitations").select("id, token, status").eq("id", invitation_id).execute().data or []
    return rows[0] if rows and rows[0]["status"] == "pending" else None


def sweep_abandoned(db: Any, now: Optional[datetime] = None) -> int:
    """Empty the requests nobody answered (LGPD: an address typed by a stranger is not ours to keep)."""
    cutoff = ((now or now_utc()) - RETENTION_AFTER_EXPIRY).isoformat()
    rows = db.table(TABLE).select("*").eq("status", "pending").lt("expires_at", cutoff).limit(500).execute().data or []
    for row in rows:
        _close(db, row, to_state="expired", event_type="expired")
    return len(rows)
