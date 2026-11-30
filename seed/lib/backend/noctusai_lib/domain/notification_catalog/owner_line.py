"""Owner line — NoctusAI's OWN channels (its WhatsApp number + the platform no-reply mailbox) deliver every owner
notification a product sends through ``notify_owner``.

Owner decisions: 2026-11-10 "warn me" leaves from the seed owner line (the platform's own number), never from a client's
line (contract: `projects/noc-whatsapp-lines/owner-line-CONTRACT.md`); 2026-11-30 notices are split by AUDIENCE
(`catalog.py`): ``interno`` (NoctusAI ops) goes by E-MAIL ONLY from the platform no-reply sender — never WhatsApp —
and every recipient chooses, per audience, the channels they receive (core ``notification_owner_recipients``
``canais_cliente`` / ``canais_interno``, edited on core's "Notificações" page; one shared list for both audiences).

Flow of ``notify_owner``: ``gate.allowed(kind)`` → ``recipients.active()`` → one delivery per (recipient, channel the
recipient chose for the kind's audience and has an address for) → each delivery paced by the seed rule (>= 10 s per
sending line, ``pacing.py``) and sent through the WhatsApp transport or the e-mail transport → ``gate.record(...)``.
It never raises (except an undeclared kind — a programming error) and EVERY outcome is recorded.

Lives outside `integrations/whatsapp/` on purpose: the transport takes an injected ``client_factory`` returning an
object with the seed WAHA client's ``send_text_sync(chat_id, text)``, so this module constructs nothing there.
Fake + Real + factory per `KB § PATTERNS/backend/seed-fake-real-adapter.md`.
"""
from __future__ import annotations

import logging
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Protocol

from noctusai_lib.primitives.phone import br_mobile_variants, is_valid_phone

from .catalog import (
    AUDIENCE_CHANNELS,
    AUDIENCIA_CLIENTE,
    NotificationGate,
    get_notification_gate,
    require_declared,
    status_for,
)
from .pacing import NotificationPacer, owner_line_key, pace_notification

logger = logging.getLogger(__name__)

RECIPIENTS_TABLE = "notification_owner_recipients"
RECIPIENTS_TTL_SECONDS = 60.0
REASON_NO_RECIPIENT = "nenhum destinatário do dono configurado"
REASON_NO_TRANSPORT = "linha_noc_nao_configurada"
REASON_NOT_INSTALLED = "linha_noc_nao_instalada"
REASON_NUMBER_MISMATCH = "linha_noc_numero_divergente"
REASON_NUMBER_UNDECLARED = "linha_noc_numero_nao_declarado"
REASON_NUMBER_UNKNOWN = "linha_noc_numero_desconhecido"
REASON_LINE_POLICY_REFUSED = "linha_noc_politica_recusada"
REASON_NO_EMAIL_TRANSPORT = "email_noc_nao_configurado"
#: The platform no-reply sender (same one the prod watchdog and the breaker alerter use). Override: NOC_PLATFORM_EMAIL_FROM.
DEFAULT_PLATFORM_FROM = "NoctusAI <noreply@noctusai.com>"
PLATFORM_FROM_ENV = "NOC_PLATFORM_EMAIL_FROM"
RESEND_KEY_ENV = "RESEND_API_KEY"
#: Per-kind channel choices of a shared recipient (core migration 125): a row overrides the audience default.
KIND_CHANNELS_TABLE = "notification_recipient_kind_canais"
VERIFY_TTL_SECONDS = 900.0


class OwnerLineNumberMismatch(RuntimeError):
    """The WAHA session's paired number is not NoctusAI's declared owner-line number (or is unknown)."""

    reason_code = REASON_NUMBER_MISMATCH


class OwnerLineNumberUnknown(RuntimeError):
    """The paired account id carries no phone digits (e.g. an ``@lid`` form) — fails closed."""

    reason_code = REASON_NUMBER_UNKNOWN


def _paired_digits(me: Optional[str]) -> Optional[str]:
    """Phone digits of a WAHA ``me.id``: ``<digits>@c.us`` | ``<digits>:<device>@c.us`` | ``<id>@lid`` (None)."""
    if not me:
        return None
    user, _, domain = me.partition("@")
    if domain.startswith("lid"):
        return None
    return user.split(":", 1)[0].lstrip("+") or None


def _mask(numero: str) -> str:
    return "…" + "".join(c for c in numero if c.isdigit())[-4:]


@dataclass(frozen=True)
class OwnerRecipient:
    """One person on the shared recipient list. ``numero`` (WhatsApp, E.164) and ``email`` are each optional (at least
    one is set — DB CHECK); ``canais_cliente`` / ``canais_interno`` are the channels this person chose per audience.
    The defaults mirror what migration 125 gave the rows that existed before it (client notices by WhatsApp,
    internal notices by e-mail)."""

    numero: Optional[str]  # E.164, e.g. "+5511999999999"
    nome: Optional[str] = None
    email: Optional[str] = None
    canais_cliente: tuple[str, ...] = ("whatsapp",)
    canais_interno: tuple[str, ...] = ("email",)
    #: per-kind choices ``((product, kind, canais), ...)`` — a kind listed here ignores the audience default above
    canais_por_tipo: tuple[tuple[str, str, tuple[str, ...]], ...] = ()

    def canais(self, audiencia: str, *, product: Optional[str] = None, kind: Optional[str] = None) -> tuple[str, ...]:
        """The channels this recipient gets for a notice: the per-kind choice for ``product``/``kind`` when there is
        one, else the audience default — then ∩ allowed for the audience ∩ has an address. ``interno`` never yields
        WhatsApp (``AUDIENCE_CHANNELS``), whatever the row says."""
        chosen = self.canais_cliente if audiencia == AUDIENCIA_CLIENTE else self.canais_interno
        if product is not None and kind is not None:
            chosen = next((c for p, k, c in self.canais_por_tipo if p == product and k == kind), chosen)
        allowed = AUDIENCE_CHANNELS.get(audiencia, ())
        out: list[str] = []
        for canal in chosen:
            has_address = (canal == "whatsapp" and bool(self.numero)) or (canal == "email" and bool(self.email))
            if canal in allowed and has_address and canal not in out:
                out.append(canal)
        return tuple(out)


class OwnerRecipientSource(Protocol):
    def active(self) -> list[OwnerRecipient]: ...


class OwnerLineTransport(Protocol):
    def send_text(self, numero_e164: str, texto: str) -> None: ...


class OwnerEmailTransport(Protocol):
    def send_email(self, email: str, assunto: str, texto: str) -> None: ...


@dataclass(frozen=True)
class OwnerDispatch:
    status: str
    recipients: int
    delivered: int
    reason: Optional[str]


# ── Fakes ────────────────────────────────────────────────────────────────────────────────────────────────────────
class FakeOwnerRecipientSource:
    def __init__(self, recipients: Optional[list[OwnerRecipient]] = None) -> None:
        self.recipients = list(recipients or [])

    def active(self) -> list[OwnerRecipient]:
        return list(self.recipients)


@dataclass
class FakeOwnerLineTransport:
    """Records sends; numbers in ``fail_numbers`` raise."""

    fail_numbers: set[str] = field(default_factory=set)
    sent: list[tuple[str, str]] = field(default_factory=list)

    def send_text(self, numero_e164: str, texto: str) -> None:
        if numero_e164 in self.fail_numbers:
            raise RuntimeError("fake owner line: send failed")
        self.sent.append((numero_e164, texto))


@dataclass
class FakeOwnerEmailTransport:
    """Records e-mails; addresses in ``fail_emails`` raise."""

    fail_emails: set[str] = field(default_factory=set)
    sent: list[tuple[str, str, str]] = field(default_factory=list)

    def send_email(self, email: str, assunto: str, texto: str) -> None:
        if email in self.fail_emails:
            raise RuntimeError("fake owner email: send failed")
        self.sent.append((email, assunto, texto))


# ── Real ─────────────────────────────────────────────────────────────────────────────────────────────────────────
class SupabaseOwnerRecipientSource:
    """Enabled rows of core ``public.notification_owner_recipients`` (ordered), cached 60 s."""

    def __init__(
        self,
        core_client_factory: Callable[[], Any],
        *,
        ttl_seconds: float = RECIPIENTS_TTL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._core = core_client_factory
        self._ttl = ttl_seconds
        self._clock = clock
        self._cache: Optional[tuple[float, list[OwnerRecipient]]] = None
        self._lock = threading.Lock()

    def active(self) -> list[OwnerRecipient]:
        now = self._clock()
        with self._lock:
            if self._cache is not None and now - self._cache[0] < self._ttl:
                return list(self._cache[1])
        core = self._core()
        rows = (
            core.table(RECIPIENTS_TABLE).select("id, numero, nome, email, canais_cliente, canais_interno")
            .eq("ativo", True).order("created_at").execute().data or []
        )
        por_tipo = self._kind_channels(core) if rows else {}
        found = [_recipient_from_row(r, por_tipo.get(str(r.get("id")), ())) for r in rows]
        with self._lock:
            self._cache = (now, found)
        return list(found)

    @staticmethod
    def _kind_channels(core: Any) -> dict[str, tuple[tuple[str, str, tuple[str, ...]], ...]]:
        """recipient id → its per-kind choices. Unreadable (e.g. a new image before migration 125) ⇒ logged ERROR and
        every recipient falls back to the audience defaults — a notice is never dropped for want of this table."""
        from noctusai_lib.integrations.persistence.paging import iter_paged_rows

        out: dict[str, list[tuple[str, str, tuple[str, ...]]]] = {}
        try:
            for r in iter_paged_rows(
                lambda a, b: core.table(KIND_CHANNELS_TABLE).select("id, recipient_id, product, kind, canais")
                .order("id").range(a, b).execute().data,
                label=KIND_CHANNELS_TABLE,
            ):
                out.setdefault(str(r["recipient_id"]), []).append(
                    (str(r["product"]), str(r["kind"]), tuple(r.get("canais") or ())))
        except Exception:  # noqa: BLE001 — loud; the audience defaults still deliver
            logger.error("owner line: per-kind channel choices unreadable — audience defaults apply", exc_info=True)
            return {}
        return {k: tuple(v) for k, v in out.items()}


def _phone_keys(raw: Optional[str]) -> set[str]:
    from noctusai_lib.primitives.phone import br_mobile_variants

    return set(br_mobile_variants(raw)) if raw else set()


def merge_shared_recipients(
    roster: list[dict], shared: list[OwnerRecipient], *, audiencia: str, product: Optional[str] = None,
    kind: Optional[str] = None,
) -> list[dict]:
    """Apply the shared recipient list (core) to a product's own per-org roster for one send (rows shaped
    ``{"id", "whatsapp_number", "email", ...}``). Pure; returns NEW dicts, never mutates.

    * A roster row that IS a shared recipient (same WhatsApp number, 9th-digit variants included, or same e-mail) gets
      exactly the channels that person chose for this kind (``product``/``kind``) or, with no per-kind choice, for
      ``audiencia`` — e.g. the owner on One's roster with ``canais_cliente=["whatsapp"]`` stops receiving One's notices
      by e-mail. The shared list fills an address the roster row lacks (a roster row with only the e-mail still reaches
      the WhatsApp the person registered), and a person on two roster rows is delivered once.
    * Shared recipients NOT on the roster (e.g. a colleague added on core's page) are appended with ``id=None`` and
      only their chosen channels — but ONLY when the roster already holds at least one shared recipient (the anchor):
      the shared list is the platform's people, and this keeps them on the orgs they already serve, never on another
      client's notices.
      NOC-REMEDIATE[notif-recipient-org-scope]: an explicit org scope per shared recipient replaces the anchor when a
      second client org needs its own people — 2026-11-30.
    """
    def chosen(s: OwnerRecipient) -> tuple[str, ...]:
        return s.canais(audiencia, product=product, kind=kind)

    def addresses(row: dict, s: OwnerRecipient) -> dict:
        canais = chosen(s)
        return {"whatsapp_number": (row.get("whatsapp_number") or s.numero) if "whatsapp" in canais else None,
                "email": (row.get("email") or s.email) if "email" in canais else None, "compartilhado": True}

    out: list[dict] = []
    matched: set[int] = set()
    for row in roster:
        keys = _phone_keys(row.get("whatsapp_number"))
        email = (row.get("email") or "").strip().casefold()
        hit = next((i for i, s in enumerate(shared)
                    if (keys and keys & _phone_keys(s.numero)) or (email and email == (s.email or "").casefold())),
                   None)
        if hit is None:
            out.append(dict(row))
            continue
        if hit in matched:  # the same person on a second roster row: already delivered through the first
            continue
        matched.add(hit)
        out.append({**row, **addresses(row, shared[hit])})
    if matched:
        for i, s in enumerate(shared):
            if i not in matched and chosen(s):
                out.append({"id": None, "name": s.nome, **addresses({}, s)})
    return [r for r in out if r.get("whatsapp_number") or r.get("email")]


def _recipient_from_row(
    r: dict, canais_por_tipo: tuple[tuple[str, str, tuple[str, ...]], ...] = (),
) -> OwnerRecipient:
    extra: dict[str, Any] = {"canais_por_tipo": canais_por_tipo}
    for col in ("canais_cliente", "canais_interno"):
        if col in r:  # a column absent from the row keeps the dataclass default; NULL/[] means "none"
            extra[col] = tuple(r.get(col) or ())
    return OwnerRecipient(numero=(str(r["numero"]) if r.get("numero") else None), nome=r.get("nome"),
                          email=(r.get("email") or None), **extra)


class ResendOwnerEmailTransport:
    """The platform no-reply mailbox through the seed e-mail family (``integrations.email``: ``ResendConfig`` +
    ``make_email_sender`` — the same sender the Supabase breaker alerter uses). Sync on purpose: ``notify_owner`` runs on
    worker threads; called from a thread that runs an event loop, the send runs on a private thread instead.
    ``sender_factory`` is the vendor-boundary seam (``make_email_sender``-shaped)."""

    reason_code = "email_noc_falhou"

    def __init__(self, api_key: str, *, from_header: str = DEFAULT_PLATFORM_FROM,
                 sender_factory: Optional[Callable[[Any], Any]] = None) -> None:
        from noctusai_lib.integrations.email import make_email_sender
        from noctusai_lib.integrations.email.resend_adapter import ResendConfig

        if not api_key:
            raise ValueError("owner e-mail: Resend api key is empty")
        name, _, addr = from_header.partition("<")
        config = ResendConfig(api_key=api_key, from_email=(addr.rstrip(">") or name).strip(),
                              from_name=name.strip() if addr else "")
        self._sender = (sender_factory or make_email_sender)(config)

    def send_email(self, email: str, assunto: str, texto: str) -> None:
        import asyncio

        from noctusai_lib.integrations.email import OutgoingEmail

        if "@" not in (email or ""):
            raise ValueError("owner e-mail: recipient address is not an e-mail")
        message = OutgoingEmail(to=[email], subject=assunto, text=texto)
        try:
            asyncio.get_running_loop()
        except RuntimeError:  # the normal case: a worker thread with no loop
            asyncio.run(self._sender.send(message))
            return
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(asyncio.run, self._sender.send(message)).result()


def make_owner_email_transport(
    environ: Optional[dict[str, str]] = None, *, sender_factory: Optional[Callable[[Any], Any]] = None,
) -> tuple[Optional[OwnerEmailTransport], Optional[str]]:
    """(transport, why-missing). Real Resend transport when ``RESEND_API_KEY`` is set; else ``(None, reason)`` — the
    e-mail deliveries then record ``failed``/``email_noc_nao_configurado`` loudly, never a silent Fake."""
    env = environ if environ is not None else os.environ
    key = (env.get(RESEND_KEY_ENV) or "").strip()
    if not key:
        logger.error("owner e-mail: %s is not set — internal notices (e-mail only) will record failed", RESEND_KEY_ENV)
        return None, REASON_NO_EMAIL_TRANSPORT
    sender = (env.get(PLATFORM_FROM_ENV) or "").strip() or DEFAULT_PLATFORM_FROM
    return ResendOwnerEmailTransport(key, from_header=sender, sender_factory=sender_factory), None


class WahaOwnerLineTransport:
    """Sends through an injected WAHA client (``client_factory()`` → object with ``send_text_to_phone_sync(phone,
    text)``, which resolves BR 9th-digit variants via check-exists with a send-retry fallback).

    Only NoctusAI's own number may send: on first use ``me_fetch()`` (the session's paired account id/number) is
    compared with ``expected_numero``; a mismatch or unknown account raises ``OwnerLineNumberMismatch``. A match
    is cached for 15 minutes and dropped after any send failure."""

    def __init__(self, client_factory: Callable[[], Any], *, expected_numero: str,
                 me_fetch: Callable[[], Optional[str]], ttl_seconds: float = VERIFY_TTL_SECONDS,
                 clock: Callable[[], float] = time.monotonic) -> None:
        expected = set(br_mobile_variants(expected_numero))
        if not expected:
            raise ValueError("owner line: expected_numero is not a valid phone")
        self._factory = client_factory
        self._expected = expected
        self._me_fetch = me_fetch
        self._ttl = ttl_seconds
        self._clock = clock
        self._verified_at: Optional[float] = None

    def _verify(self) -> None:
        if self._verified_at is not None and self._clock() - self._verified_at < self._ttl:
            return
        self._verified_at = None
        me = self._me_fetch()
        digits = _paired_digits(me)
        if me and digits is None:
            logger.error("seed.owner_line.numero_desconhecido: the session's paired id has no phone digits")
            raise OwnerLineNumberUnknown(REASON_NUMBER_UNKNOWN)
        # WhatsApp may pair a BR mobile without the 9th digit: match by the seed's variant set.
        paired = set(br_mobile_variants("+" + digits)) if digits else set()
        if not paired & self._expected:
            raise OwnerLineNumberMismatch(REASON_NUMBER_MISMATCH)
        self._verified_at = self._clock()

    def send_text(self, numero_e164: str, texto: str) -> None:
        if not is_valid_phone(numero_e164):
            raise ValueError("owner line: recipient number is not a valid phone")
        self._verify()
        try:
            self._factory().send_text_to_phone_sync(numero_e164, texto)
        except Exception:
            self._verified_at = None  # a failure may mean a re-pair: re-verify on the next send
            raise


@dataclass
class OwnerLine:
    recipients: OwnerRecipientSource
    transport: Optional[OwnerLineTransport]
    installed: bool = True
    transport_reason: Optional[str] = None  # why ``transport`` is None (default: not configured)
    email_transport: Optional[OwnerEmailTransport] = None
    email_reason: Optional[str] = None  # why ``email_transport`` is None (default: not configured)


class _UnreadableRecipientSource:
    """Production stand-in when the recipients cannot be read: ``active()`` raises, so ``notify_owner`` records
    ``failed`` loudly instead of a misleading ``no_recipient``."""

    def __init__(self, why: str) -> None:
        self._why = why

    def active(self) -> list[OwnerRecipient]:
        raise RuntimeError(self._why)


def make_owner_line(
    core_client_factory: Optional[Callable[[], Any]],
    waha_factory: Optional[Callable[[], Any]],
    *,
    expected_numero: Optional[str] = None,
    me_fetch: Optional[Callable[[], Optional[str]]] = None,
) -> OwnerLine:
    """Real recipients+transport when configured; otherwise the missing piece is absent (transport-less ⇒ the
    send records ``failed`` loudly, never a silent Fake)."""
    if core_client_factory is None:
        logger.error("owner line: no core client — recipients unreadable, sends will record failed")
        recipients: OwnerRecipientSource = _UnreadableRecipientSource("sem cliente core")
    else:
        recipients = SupabaseOwnerRecipientSource(core_client_factory)
    transport: Optional[OwnerLineTransport] = None
    reason: Optional[str] = None
    if waha_factory is not None:
        if not expected_numero or me_fetch is None or not br_mobile_variants(expected_numero):
            logger.error("owner line: WAHA is set but the line's number is not declared (NOC_OWNER_LINE_EXPECTED_NUMBER)"
                         " — no transport, sends will record failed")
            reason = REASON_NUMBER_UNDECLARED
        else:
            transport = WahaOwnerLineTransport(waha_factory, expected_numero=expected_numero, me_fetch=me_fetch)
    return OwnerLine(recipients=recipients, transport=transport, transport_reason=reason)


def register_owner_line_policy(
    base_url: str, session: str, expected_numero: Optional[str]
) -> Optional[str]:
    """Declare the owner line's OWN WAHA line as send-enabled, TIGHTEN-ONLY. Returns None when nothing refuses it (it registers only with URL ∧ number), else the
    refusal reason (logged ERROR, never raised): the caller installs no transport.

    Only when BOTH the URL and the expected number are set (no number ⇒ no transport anyway; the paired-number check in
    ``WahaOwnerLineTransport`` is what stops a misset URL from sending as a client's line). Registration goes through
    ``register_line_policy``, which refuses to loosen a read-only/personal/disabled line, and the RESOLVED policy is
    re-read afterwards: a stricter policy anywhere (generated read-only set, address alias, registry) wins."""
    if not (base_url or "").strip() or not (expected_numero or "").strip():
        return None  # nothing registered: the host stays no_line_policy (make_owner_line records the missing number)
    from noctusai_lib.integrations.whatsapp.line_policy import (
        LinePolicy,
        LinePolicyError,
        SEND_ENABLED,
        register_line_policy,
        resolve_line_policy,
    )

    try:
        register_line_policy(base_url, LinePolicy(SEND_ENABLED, False, False, False), session=session or None)
        resolved = resolve_line_policy(base_url, session or None)
    except LinePolicyError as exc:
        logger.error("owner line: its WAHA line is covered by a stricter policy (%s) — transport refused", exc)
        return REASON_LINE_POLICY_REFUSED
    if not resolved.send_enabled:
        logger.error("owner line: its WAHA line resolves to a send-disabled policy — transport refused")
        return REASON_LINE_POLICY_REFUSED
    return None


# ── process-wide line (installed by the seed framework, like the gate) ───────────────────────────────────────────
_line: Optional[OwnerLine] = None


def configure_owner_line(
    *, recipients: Optional[OwnerRecipientSource] = None, transport: Optional[OwnerLineTransport] = None,
    transport_reason: Optional[str] = None, email_transport: Optional[OwnerEmailTransport] = None,
    email_reason: Optional[str] = None,
) -> None:
    """Install the process-wide owner line. ``recipients``, ``transport`` and ``email_transport`` all ``None`` clears it."""
    global _line
    _line = None if recipients is None and transport is None and email_transport is None else OwnerLine(
        recipients=recipients if recipients is not None else FakeOwnerRecipientSource(), transport=transport,
        transport_reason=transport_reason, email_transport=email_transport, email_reason=email_reason,
    )


def get_owner_line() -> OwnerLine:
    """The installed line, or an empty one (no recipients, no transport) when none was installed."""
    return _line if _line is not None else OwnerLine(
        recipients=FakeOwnerRecipientSource(), transport=None, installed=False,
    )


# ── the send ─────────────────────────────────────────────────────────────────────────────────────────────────────
def notify_owner(
    product: str,
    kind: str,
    texto: str,
    *,
    assunto: Optional[str] = None,
    org_id: Any = None,
    gate: Optional[NotificationGate] = None,
    recipients: Optional[OwnerRecipientSource] = None,
    transport: Optional[OwnerLineTransport] = None,
    email_transport: Optional[OwnerEmailTransport] = None,
    pacer: Optional[NotificationPacer] = None,
) -> OwnerDispatch:
    """Deliver ``texto`` to every active recipient, on the channels each chose for the kind's audience, from NoctusAI's
    own line (WhatsApp) / no-reply mailbox (e-mail; subject ``assunto`` or ``[NoctusAI] <titulo>``). Never raises (bar
    an undeclared kind). The ledger's ``recipients`` counts DELIVERIES (one per recipient × channel)."""
    declared = require_declared(product, kind)  # programming error, raised on purpose
    gate = gate or get_notification_gate(product)
    line = get_owner_line()
    not_installed = (not line.installed and recipients is None and transport is None and email_transport is None)
    recipients = recipients if recipients is not None else line.recipients
    transport_reason = line.transport_reason if transport is None else None
    transport = transport if transport is not None else line.transport
    email_reason = line.email_reason if email_transport is None else None
    email_transport = email_transport if email_transport is not None else line.email_transport
    assunto = assunto or f"[NoctusAI] {declared.titulo}"

    def _done(status: str, n: int, ok: int, reason: Optional[str]) -> OwnerDispatch:
        try:
            gate.record(kind, org_id=org_id, status=status, recipients=n, delivered=ok, reason=reason)
        except Exception:  # noqa: BLE001 — the ledger never breaks the caller
            logger.error("owner line: ledger record failed product=%s kind=%s", product, kind, exc_info=True)
        return OwnerDispatch(status=status, recipients=n, delivered=ok, reason=(reason[:300] if reason else None))

    try:
        if not gate.allowed(kind):
            return _done("suppressed", 0, 0, "desligado pelo dono")
        if not_installed:
            logger.error("seed.owner_line.nao_instalada product=%s kind=%s", product, kind)
            return _done("failed", 0, 0, REASON_NOT_INSTALLED)
        active = recipients.active()
    except Exception as exc:  # noqa: BLE001 — recorded as failed, never raised
        logger.error("owner line: could not read switch/recipients product=%s kind=%s", product, kind,
                     exc_info=True)
        return _done("failed", 0, 0, f"leitura falhou: {type(exc).__name__}")
    entregas = [(r, canal) for r in active for canal in r.canais(declared.audiencia, product=product, kind=kind)]
    if not entregas:
        return _done("no_recipient", 0, 0, REASON_NO_RECIPIENT)

    delivered, errors, missing = 0, [], []  # missing = a channel with no transport installed (configuration)
    for r, canal in entregas:
        if canal == "whatsapp" and transport is None:
            logger.error("seed.owner_line.nao_configurada product=%s kind=%s", product, kind)
            missing.append(transport_reason or REASON_NO_TRANSPORT)
            continue
        if canal == "email" and email_transport is None:
            logger.error("seed.owner_line.email_nao_configurado product=%s kind=%s", product, kind)
            missing.append(email_reason or REASON_NO_EMAIL_TRANSPORT)
            continue
        pace_notification(owner_line_key(canal), pacer=pacer)
        try:
            if canal == "whatsapp":
                transport.send_text(r.numero, texto)  # type: ignore[union-attr,arg-type]
            else:
                email_transport.send_email(r.email, assunto, texto)  # type: ignore[union-attr,arg-type]
            delivered += 1
        except Exception as exc:  # noqa: BLE001 — counted; the reason names the class, never text/numbers/addresses
            code = getattr(exc, "reason_code", None) or type(exc).__name__
            errors.append(code)
            # class name + masked recipient only: vendor exceptions carry the full number in their message
            alvo = _mask(r.numero or "") if canal == "whatsapp" else "e-mail"
            logger.error("owner line: send failed product=%s kind=%s canal=%s err=%s to=%s", product, kind, canal,
                         code, alvo)
    n = len(entregas)
    status = status_for(recipients=n, delivered=delivered, failed=n - delivered)
    codes = sorted(set(errors + missing))
    if status == "sent":
        reason = None
    elif not errors and len(codes) == 1 and delivered == 0:
        reason = codes[0]  # nothing could be attempted, one configuration cause: name it bare
    else:
        reason = f"{n - delivered} de {n} falharam: {', '.join(codes)}"
    return _done(status, n, delivered, reason)


__all__ = [
    "DEFAULT_PLATFORM_FROM",
    "KIND_CHANNELS_TABLE",
    "FakeOwnerEmailTransport",
    "FakeOwnerLineTransport",
    "FakeOwnerRecipientSource",
    "OwnerDispatch",
    "OwnerLine",
    "OwnerLineNumberMismatch",
    "OwnerLineNumberUnknown",
    "OwnerEmailTransport",
    "OwnerLineTransport",
    "OwnerRecipient",
    "OwnerRecipientSource",
    "ResendOwnerEmailTransport",
    "SupabaseOwnerRecipientSource",
    "WahaOwnerLineTransport",
    "configure_owner_line",
    "get_owner_line",
    "make_owner_email_transport",
    "make_owner_line",
    "merge_shared_recipients",
    "notify_owner",
]
