"""`ClientPortalService` -- who may open which client's door: invites, accounts, consent, clinicians.

* The link between a login and a client is made ONLY by claiming an invite the staff sent, and it opens NOTHING until the
  staff confirm it is really her (`aguardando_confirmacao -> ativa`): a link that reached the wrong person shows no data,
  not even a name. Client and org always come from the account row of the caller's login, never from a request.
* An invite token (256 bits) exists in clear only in the answer of `create_invite`; the table keeps its sha256. Claiming
  takes the invite (compare-and-set `pendente -> usado`) and creates the account in ONE transaction, so of two
  concurrent claims exactly one wins; the same login repeating the same invite gets the same answer.
* A login that already existed when the invite was sent, or that has a second way in, may have been prepared by somebody
  else with her address: every credential but the identity just used dies and she signs in again (`REAUTENTICAR`). A
  staff login is refused before anything is touched.
* By e-mail, only a session opened with the PASSWORD claims (`ENTRE_COM_SENHA`): an account can be created with her address
  and a password somebody else chose, and she would only confirm it by opening a link.
* Every state change writes its intent event in the same transaction. Event `data` never carries text.
"""
from __future__ import annotations

import hashlib
import logging
import re
import secrets
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Mapping, Optional, Sequence
from uuid import uuid4

from noctusai_lib.api.token_link import TokenLinkError, resolve_token_link
from noctusai_lib.domain.clients import ClientsService, dates
from noctusai_lib.domain.leads.store import as_dt

from .auth_admin import PortalAuthAdmin
from .config import ClientPortalConfig, Terms
from .errors import (
    CONTA_DE_EQUIPE, DATA_INVALIDA, EMAIL_NAO_CONFIRMADO, ENTRE_COM_SENHA, LIMITE_PILOTO, REAUTENTICAR, TEM_DADOS_NO_PORTAL, TERMO_DESATUALIZADO, aguardando_confirmacao, conflict,
    conta_ja_vinculada, conta_suspensa, convite_invalido, estado_invalido, forbidden, invalid, not_found,
    sem_vinculo, somente_terapeuta, termo_pendente,
)
from .photos import PhotoBox
from .sealer import ClientSealer
from .store import Op, PortalConflict, PortalLimit, PortalStore, assert_max, delete, insert, lock, update

logger = logging.getLogger(__name__)

PACIENTE, EQUIPE, SISTEMA = "paciente", "equipe", "sistema"
AGUARDANDO, ATIVA, SUSPENSA = "aguardando_confirmacao", "ativa", "suspensa"
_SEEN_EVERY = timedelta(hours=1)
_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")


@dataclass(frozen=True)
class PortalIdentity:
    """A validated login (nothing says yet which client it opens)."""

    user_id: str
    email: Optional[str]
    email_confirmed: bool
    created_at: Optional[datetime] = None
    #: the identity used to sign in now (`email`, `google`); None when it cannot be told
    provider: Optional[str] = None
    providers: tuple[str, ...] = ()
    #: how she signed in, as the auth provider wrote it (`password`, `oauth`, `otp`, `recovery`, ...)
    method: Optional[str] = None
    token: str = field(default="", repr=False)


@dataclass(frozen=True)
class PatientContext:
    """The ONLY source of `org_id` / `client_id` on a portal route."""

    user_id: str
    email: Optional[str]
    org_id: str
    client_id: str
    account: Mapping[str, Any]


def _parse_token(token: str) -> Optional[str]:
    return token if _TOKEN.fullmatch(token) else None


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def event(
    org_id: str, kind: str, *, client_id: Optional[str] = None, actor_kind: str, actor: Optional[str] = None,
    ref_id: Optional[str] = None, data: Optional[Mapping[str, Any]] = None, at: datetime,
) -> Op:
    """The intent event of a write, as an op of the same batch. `data`: ids, enums and dates only -- never text."""
    return insert("portal_events", {
        "org_id": org_id, "client_id": client_id, "actor_kind": actor_kind, "actor": actor, "kind": kind, "ref_id": ref_id,
        "data": dict(data or {}), "occurred_at": at.isoformat(),
    })


def notice(org_id: str, kind: str, *, client_id: Optional[str], ref_id: Optional[str] = None, whatsapp: bool = True) -> Op:
    """An outbox row, as an op of the same batch: what happened, for the staff's app to deliver (bell, and WhatsApp if asked)."""
    return insert("portal_notices", {
        "org_id": org_id, "client_id": client_id, "kind": kind, "ref_id": ref_id, "bell_status": "pendente",
        "whatsapp_status": "pendente" if whatsapp else "nao_se_aplica", "attempts": 0,
    })


class ClientPortalService:
    def __init__(
        self, store: PortalStore, clients: ClientsService, config: ClientPortalConfig, terms: Terms, auth: PortalAuthAdmin, *,
        photos: Optional[PhotoBox] = None, clock: Optional[Callable[[], datetime]] = None,
    ) -> None:
        """`photos=None`: this portal has no profile photo (its routes answer 404)."""
        self.photos = photos
        self.store = store
        self.clients = clients
        self.config = config
        self.terms = terms
        self.auth = auth
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def now(self) -> datetime:
        return self._clock().astimezone(timezone.utc)

    def local(self, value: Any) -> Optional[str]:
        dt = as_dt(value)
        return dt.astimezone(self.clients.config.tz).isoformat() if dt else None

    # -- the gate ------------------------------------------------------------------------------------

    def _account(self, **eq: str) -> Optional[dict]:
        rows = self.store.select("portal_accounts", eq=eq)
        return rows[0] if rows else None

    def context_for(self, who: PortalIdentity, *, consent: bool = True, pending: bool = False) -> PatientContext:
        """The caller's client, or 403: `SEM_VINCULO` (never linked, rejected or erased), `CONTA_SUSPENSA`,
        `AGUARDANDO_CONFIRMACAO` (unless `pending`), `TERMO_PENDENTE`. Read from the database on every request, so a suspension takes effect at once."""
        account = self._account(user_id=who.user_id)
        if account is None:
            raise sem_vinculo()
        if account["status"] == SUSPENSA:
            raise conta_suspensa()
        if account["status"] != ATIVA and not pending:
            raise aguardando_confirmacao()
        ctx = PatientContext(who.user_id, who.email, str(account["org_id"]), str(account["client_id"]), account)
        if consent and self.accepted_at(ctx) is None:
            raise termo_pendente()
        return ctx

    def client_row(self, org_id: str, client_id: str) -> dict:
        """The raw client row (no summaries, no schedule roll-forward: this runs on every page the client opens)."""
        row = self.clients.store.get_client(str(org_id), str(client_id))
        if row is None:
            raise not_found("Cadastro")
        return row

    def touch(self, ctx: PatientContext) -> None:
        """Refresh `last_seen_at`, at most hourly (a read must not cost a write every time)."""
        seen = as_dt(ctx.account.get("last_seen_at"))
        if seen is not None and self.now() - seen < _SEEN_EVERY:
            return
        self.store.apply([update("portal_accounts", {"org_id": ctx.org_id, "id": ctx.account["id"]},
                                 {"last_seen_at": self.now().isoformat()}, expect="any")])

    # -- invites -------------------------------------------------------------------------------------

    def _pending(self, org_id: str, client_id: str) -> Optional[dict]:
        rows = self.store.select("portal_invites", eq={"org_id": org_id, "client_id": client_id, "status": "pendente"})
        return rows[0] if rows else None

    def _revoke_ops(self, org_id: str, client_id: str, row: Mapping[str, Any], actor: Optional[str]) -> list[Op]:
        now = self.now()
        return [
            update("portal_invites", {"org_id": org_id, "id": row["id"], "status": "pendente"},
                   {"status": "revogado", "updated_at": now.isoformat()}),
            event(org_id, "convite_revogado", client_id=client_id, actor_kind=EQUIPE, actor=actor, ref_id=row["id"], at=now),
        ]

    def create_invite(self, org_id: str, client_id: str, *, actor: Optional[str]) -> tuple[str, str]:
        """`(token, expires_at)` of a fresh single-use invite; the previous pending one dies in the same transaction."""
        client_id = str(self.client_row(org_id, client_id)["id"])
        for _ in range(2):
            if self._account(org_id=org_id, client_id=client_id) is not None:
                raise conta_ja_vinculada()
            now, token, invite_id = self.now(), secrets.token_urlsafe(32), str(uuid4())
            expires = (now + timedelta(hours=self.config.invite_ttl_hours)).isoformat()
            pending = self._pending(org_id, client_id)
            ops = self._revoke_ops(org_id, client_id, pending, actor) if pending else []
            ops += [
                insert("portal_invites", {"id": invite_id, "org_id": org_id, "client_id": client_id, "token_hash": token_hash(token),
                                          "status": "pendente", "created_at": now.isoformat(), "expires_at": expires, "created_by": actor}),
                event(org_id, "convite_criado", client_id=client_id, actor_kind=EQUIPE, actor=actor, ref_id=invite_id,
                      data={"expires_at": expires}, at=now),
            ]
            try:
                self.store.apply(ops)
            except PortalConflict:
                continue  # someone else just invited / claimed: look again once
            return token, self.local(expires)
        raise estado_invalido()

    def revoke_invite(self, org_id: str, client_id: str, *, actor: Optional[str]) -> None:
        client_id = str(self.client_row(org_id, client_id)["id"])
        pending = self._pending(org_id, client_id)
        if pending is None:
            return
        try:
            self.store.apply(self._revoke_ops(org_id, client_id, pending, actor))
        except PortalConflict as exc:  # claimed or revoked meanwhile: the staff must see the new state
            raise estado_invalido() from exc

    def _open_invite(self, token: str) -> tuple[Optional[dict], Optional[dict]]:
        """`(usable, found)`: the invite if it can be used now, and the row whatever its state (for the idempotent repeat)."""
        found: dict[str, Any] = {}

        def fetch(canonical: str) -> Optional[dict]:
            rows = self.store.select("portal_invites", eq={"token_hash": token_hash(canonical)})
            if rows:
                found.update(rows[0])
            return rows[0] if rows else None

        try:
            row = resolve_token_link(token, fetch, now=self.now(), parse=_parse_token)
        except TokenLinkError:
            return None, found or None
        return (dict(row) if row["status"] == "pendente" else None), found or None

    def inspect_invite(self, token: str) -> dict:
        usable, _found = self._open_invite(token)
        if usable is None:
            raise convite_invalido()
        return {"status": "valido"}

    def claim(self, who: PortalIdentity, token: str) -> PatientContext:
        """Link the login to the invite's client, waiting for the staff's confirmation. 409 `REAUTENTICAR` = linked, but her
        old credentials died: she must sign in again."""
        if not who.email_confirmed:
            raise forbidden(EMAIL_NAO_CONFIRMADO, "Confirme seu e-mail para continuar.")
        if who.method not in ("password", "oauth"):
            raise conflict(ENTRE_COM_SENHA, "Entre com seu e-mail e sua senha para abrir o convite.")
        reset = False
        for _ in range(3):
            usable, found = self._open_invite(token)
            if found and found["status"] == "usado" and str(found.get("used_by")) == who.user_id:
                ctx = self.context_for(who, consent=False, pending=True)
                if ctx.client_id == str(found["client_id"]):
                    return ctx
            if usable is None:
                raise convite_invalido()
            org_id, client_id = str(usable["org_id"]), str(usable["client_id"])
            if self._account(client_id=client_id) is not None or self._account(user_id=who.user_id) is not None:
                raise conta_ja_vinculada()
            if self.auth.is_staff_login(who.user_id):
                raise conflict(CONTA_DE_EQUIPE, "Esta conta é de uma pessoa da equipe. Use outro e-mail.")
            if not reset:
                # BEFORE the link: an account must never exist with a credential somebody else may hold.
                reset = self._drop_foreign_credentials(who, invited_at=usable["created_at"])
            now = self.now()
            account_id = str(uuid4())
            try:
                self.store.apply([
                    update("portal_invites", {"org_id": org_id, "id": usable["id"], "status": "pendente"},
                           {"status": "usado", "used_at": now.isoformat(), "used_by": who.user_id, "updated_at": now.isoformat()}),
                    insert("portal_accounts", {"id": account_id, "org_id": org_id, "client_id": client_id, "user_id": who.user_id,
                                               "status": AGUARDANDO, "linked_at": now.isoformat()}),
                    event(org_id, "convite_usado", client_id=client_id, actor_kind=PACIENTE, actor=who.user_id, ref_id=usable["id"],
                          data={"reautenticar": reset}, at=now),
                    notice(org_id, "conta_aguardando", client_id=client_id, ref_id=account_id),
                ])
            except PortalConflict:
                continue  # lost a race: read again and answer from what is there now
            if reset:
                raise conflict(REAUTENTICAR, "Por segurança, entre de novo com o Google ou crie uma nova senha.")
            return self.context_for(who, consent=False, pending=True)
        raise convite_invalido()

    def _drop_foreign_credentials(self, who: PortalIdentity, *, invited_at: Any) -> bool:
        """True when her credentials were replaced. A login younger than the invite with a single identity is hers; its
        other sessions still end."""
        older = who.created_at is None or who.created_at < as_dt(invited_at)
        if older or who.provider is None or set(who.providers) - {who.provider}:
            self.auth.reset_credentials(who.user_id, keep_provider=who.provider)
            return True
        self.auth.sign_out(who.token, scope="others")
        return False

    # -- consent -------------------------------------------------------------------------------------

    def accepted_at(self, ctx: PatientContext) -> Optional[str]:
        rows = self.store.select("portal_consents", eq={
            "org_id": ctx.org_id, "client_id": ctx.client_id, "user_id": ctx.user_id,
            "version": self.terms.version, "text_sha256": self.terms.sha256}, order="accepted_at")
        return self.local(rows[0]["accepted_at"]) if rows else None

    def consent(self, ctx: PatientContext) -> dict:
        return {"version": self.terms.version, "title": self.terms.title, "body_md": self.terms.body_md, "accepted_at": self.accepted_at(ctx)}

    def accept_terms(self, ctx: PatientContext, version: str) -> None:
        if version != self.terms.version:
            raise conflict(TERMO_DESATUALIZADO, "O termo foi atualizado. Leia a versão atual antes de aceitar.")
        if self.accepted_at(ctx) is not None:
            return
        now, consent_id = self.now(), str(uuid4())
        self.store.apply([
            insert("portal_consents", {"id": consent_id, "org_id": ctx.org_id, "client_id": ctx.client_id, "user_id": ctx.user_id,
                                       "version": version, "text_sha256": self.terms.sha256, "accepted_at": now.isoformat()}),
            event(ctx.org_id, "termo_aceito", client_id=ctx.client_id, actor_kind=PACIENTE, actor=ctx.user_id, ref_id=consent_id,
                  data={"version": version}, at=now),
        ])

    # -- her own data --------------------------------------------------------------------------------

    def update_profile(self, ctx: PatientContext, data: Mapping[str, Any]) -> None:
        """Change the client's own registration data. The event says WHICH fields changed, never the values."""
        if data.get("birth_date") is not None and data["birth_date"] > self.clients.today():
            raise invalid("birth_date", "A data de nascimento está no futuro.", DATA_INVALIDA)
        patch = self.clients.client_patch(data)
        row = self.client_row(ctx.org_id, ctx.client_id)
        changed = {k: v for k, v in patch.items() if (dates.iso_date(row.get(k)) if k == "birth_date" else row.get(k)) != v}
        if not changed:
            return
        now = self.now()
        self.store.apply([
            update("clients", {"org_id": ctx.org_id, "id": ctx.client_id}, {**changed, "updated_at": now.isoformat()}),
            event(ctx.org_id, "perfil_alterado", client_id=ctx.client_id, actor_kind=PACIENTE, actor=ctx.user_id, ref_id=ctx.account["id"],
                  data={"campos": sorted(changed)}, at=now),
            notice(ctx.org_id, "perfil_alterado", client_id=ctx.client_id, ref_id=ctx.account["id"]),
        ])

    def photo_url(self, ctx: PatientContext) -> Optional[str]:
        if self.photos is None or not ctx.account.get("photo_path"):
            return None
        try:
            return self.photos.url(ctx.account["photo_path"])
        except Exception:  # noqa: BLE001 -- the page must open without its picture; the failure is logged, not hidden
            logger.exception("client_portal: photo url failed org=%s account=%s", ctx.org_id, ctx.account["id"])
            return None

    def set_photo(self, ctx: PatientContext, raw: Optional[bytes]) -> PatientContext:
        """Replace (or with None, remove) the photo; returns the context with the new account row. The new file is stored
        first and the old one deleted last, so the account never points at nothing."""
        if self.photos is None:
            raise not_found("Foto")
        old = ctx.account.get("photo_path")
        if raw is None and not old:
            return ctx
        path = self.photos.put(ctx.org_id, ctx.client_id, raw) if raw is not None else None
        now = self.now()
        try:
            self.store.apply([
                update("portal_accounts", {"org_id": ctx.org_id, "id": ctx.account["id"], "photo_path": old}, {"photo_path": path, "updated_at": now.isoformat()}),
                event(ctx.org_id, "foto_alterada", client_id=ctx.client_id, actor_kind=PACIENTE, actor=ctx.user_id, ref_id=ctx.account["id"],
                      data={"acao": "enviada" if path else "removida"}, at=now),
            ])
        except Exception as exc:
            self._drop_photo(ctx.org_id, path)
            if isinstance(exc, PortalConflict):
                raise estado_invalido() from exc
            raise
        self._drop_photo(ctx.org_id, old)
        return replace(ctx, account={**ctx.account, "photo_path": path})

    def _drop_photo(self, org_id: str, path: Optional[str]) -> None:
        """Nothing points at this file any more. A failure leaves an unreachable private object: logged, never raised."""
        try:
            self.photos.remove(path)
        except Exception:  # noqa: BLE001 -- see the docstring
            logger.exception("client_portal: photo object left behind org=%s path=%s", org_id, path)

    def closure_asked_at(self, account: Mapping[str, Any]) -> Optional[str]:
        asked = self.store.select("portal_events", eq={"org_id": str(account["org_id"]), "kind": "encerramento_pedido", "ref_id": str(account["id"])},
                                  order="occurred_at")
        return self.local(asked[0]["occurred_at"]) if asked else None

    def ask_closure(self, ctx: PatientContext) -> None:
        """She asks for her account to be closed and what she wrote to be erased; the staff do it. The request is open until
        they do, and asking again while it is open is the same request."""
        if self.closure_asked_at(ctx.account) is not None:
            return
        now = self.now()
        self.store.apply([
            event(ctx.org_id, "encerramento_pedido", client_id=ctx.client_id, actor_kind=PACIENTE, actor=ctx.user_id, ref_id=ctx.account["id"], at=now),
            notice(ctx.org_id, "encerramento_pedido", client_id=ctx.client_id, ref_id=ctx.account["id"]),
        ])

    # -- staff side ----------------------------------------------------------------------------------

    def _staff_account(self, org_id: str, client_id: str) -> dict:
        client_id = str(self.client_row(org_id, client_id)["id"])
        account = self._account(org_id=org_id, client_id=client_id)
        if account is None:
            raise not_found("Conta")
        return account

    def access(self, org_id: str, client_id: str) -> dict:
        client_id = str(self.client_row(org_id, client_id)["id"])
        account = self._account(org_id=org_id, client_id=client_id)
        pending = None if account else self._pending(org_id, client_id)
        if pending and as_dt(pending["expires_at"]) <= self.now():
            pending = None
        waiting = bool(account) and account["status"] == AGUARDANDO
        email = self.auth.email_of(str(account["user_id"])) if account else None
        return {
            "state": account["status"] if account else ("convidada" if pending else "sem_acesso"),
            "invite_expires_at": self.local(pending["expires_at"]) if pending else None,
            "linked_at": self.local(account["confirmed_at"]) if account and not waiting else None,
            "email": email if not waiting else None,
            "last_seen_at": self.local(account.get("last_seen_at")) if account else None,
            "claimed_email": email if waiting else None,
            "claimed_at": self.local(account["linked_at"]) if waiting else None,
            "closure_requested_at": self.closure_asked_at(account) if account else None,
        }

    def _move_account(self, org_id: str, account: Mapping[str, Any], to: str, kind: str, *, actor: Optional[str],
                      extra: Optional[Mapping[str, Any]] = None) -> None:
        now = self.now()
        ops = [
            lock(org_id),
            update("portal_accounts", {"org_id": org_id, "id": account["id"], "status": account["status"]},
                   {"status": to, "updated_at": now.isoformat(), **(extra or {})}),
            event(org_id, kind, client_id=str(account["client_id"]), actor_kind=EQUIPE, actor=actor, ref_id=account["id"], at=now),
        ]
        if to == ATIVA and not self.terms.lawyer_approved:
            ops.append(assert_max("portal_accounts", {"org_id": org_id, "status": ATIVA}, self.config.max_active_accounts))
        try:
            self.store.apply(ops)
        except PortalLimit as exc:
            raise conflict(LIMITE_PILOTO, f"O piloto permite até {self.config.max_active_accounts} contas ativas.") from exc
        except PortalConflict as exc:
            raise estado_invalido() from exc

    def confirm_access(self, org_id: str, client_id: str, *, actor: Optional[str]) -> None:
        """The staff checked, by another channel, that the login is the client's own."""
        account = self._staff_account(org_id, client_id)
        if account["status"] == ATIVA:
            return
        if account["status"] != AGUARDANDO:
            raise estado_invalido()
        self._move_account(org_id, account, ATIVA, "conta_confirmada", actor=actor,
                           extra={"confirmed_at": self.now().isoformat(), "confirmed_by": actor})

    def reject_access(self, org_id: str, client_id: str, *, actor: Optional[str]) -> None:
        """Not her: the link is removed (it never opened anything) and a new invite can be sent."""
        account = self._staff_account(org_id, client_id)
        if account["status"] != AGUARDANDO:
            raise estado_invalido()
        try:
            self.store.apply([
                delete("portal_accounts", {"org_id": org_id, "id": account["id"], "status": AGUARDANDO}),
                event(org_id, "conta_rejeitada", client_id=str(account["client_id"]), actor_kind=EQUIPE, actor=actor,
                      ref_id=account["id"], at=self.now()),
            ])
        except PortalConflict as exc:
            raise estado_invalido() from exc

    def set_suspended(self, org_id: str, client_id: str, suspended: bool, *, actor: Optional[str]) -> None:
        account = self._staff_account(org_id, client_id)
        source, target = (ATIVA, SUSPENSA) if suspended else (SUSPENSA, ATIVA)
        if account["status"] == target:
            return
        if account["status"] != source:
            raise estado_invalido()
        self._move_account(org_id, account, target, "conta_suspensa" if suspended else "conta_reativada", actor=actor)

    def erase_client(self, org_id: str, client_id: str, sealer: ClientSealer, *, actor: Optional[str]) -> None:
        """Erase what she wrote, her photo and her access; her record, sessions and money stay. Every step is safe to repeat
        and a failure is raised, so the staff press the button again until it answers."""
        client_id = str(self.client_row(org_id, client_id)["id"])
        try:
            self.store.erase_client(org_id, client_id, actor=actor)
        except PortalConflict as exc:
            raise not_found("Cadastro") from exc
        if self.photos is not None:  # after the account: from here on nobody can store another one
            self.photos.remove_all(org_id, client_id)
        sealer.shred(org_id, client_id, "erasure of the client's texts")  # what a backup still holds is unreadable

    def refuse_client_delete(self, org_id: str, client_id: str, sealer: ClientSealer, *, tables: Sequence[str] = ()) -> None:
        """The clients organ's `delete_guard`: the ordinary delete cascades over the rows but would leave her photo and her
        key behind, and nobody could erase them afterwards. `tables`: the product's own with `(org_id, client_id)`."""
        hers = {"org_id": org_id, "client_id": client_id}
        if (any(self.store.select(t, eq=hers) for t in ("portal_accounts", *tables))
                or (self.photos is not None and self.photos.any(org_id, client_id)) or sealer.has_vault(org_id, client_id)):
            raise conflict(TEM_DADOS_NO_PORTAL, "Este cadastro tem dados no portal. Use antes \"Apagar anotações e acesso\" e depois exclua.")

    # -- clinicians ----------------------------------------------------------------------------------

    def clinicians(self, org_id: str) -> list[dict]:
        return [{"user_id": str(r["user_id"]), "granted_at": self.local(r["created_at"])}
                for r in self.store.select("clinician_grants", eq={"org_id": org_id})]

    def require_clinician(self, org_id: str, user_id: Optional[str]) -> None:
        if not user_id or not self.store.select("clinician_grants", eq={"org_id": org_id, "user_id": user_id}):
            raise somente_terapeuta()

    def grant_clinician(self, org_id: str, user_id: str, *, actor: Optional[str]) -> None:
        """Every new grant rings: a reading right given in silence is one nobody would question."""
        grant_id = str(uuid4())
        try:
            self.store.apply([
                insert("clinician_grants", {"id": grant_id, "org_id": org_id, "user_id": user_id, "granted_by": actor}),
                event(org_id, "terapeuta_autorizada", actor_kind=EQUIPE, actor=actor, ref_id=user_id, at=self.now()),
                notice(org_id, "leitura_autorizada", client_id=None, ref_id=grant_id),
            ])
        except PortalConflict:
            return  # already granted

    def revoke_clinician(self, org_id: str, user_id: str, *, actor: Optional[str]) -> None:
        try:
            self.store.apply([
                delete("clinician_grants", {"org_id": org_id, "user_id": user_id}),
                event(org_id, "terapeuta_revogada", actor_kind=EQUIPE, actor=actor, ref_id=user_id, at=self.now()),
            ])
        except PortalConflict:
            return  # no such grant


__all__ = [
    "AGUARDANDO", "ATIVA", "ClientPortalService", "EQUIPE", "PACIENTE", "PatientContext", "PortalIdentity", "SISTEMA", "SUSPENSA",
    "event", "notice", "token_hash",
]
