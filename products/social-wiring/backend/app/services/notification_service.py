"""Notification fan-out — dispatch alerts across email + WhatsApp.

Two entry points share one channel fan-out core (:meth:`_dispatch`):

- ``notify_upload`` — triggered at the tail of
  ``upload_service.run_upload_job`` once a job reaches
  ``status='published'``. Recipients are the subset of the org's roster
  named in the job's ``notify_recipients[]`` array.
- ``notify_new_lead`` — triggered by the Meta leadgen webhook receiver
  right after it upserts a lead row. Recipients are EVERY active row on
  the org's roster (there's no per-lead opt-in subset like uploads have).

Both paths filter recipients on ``is_active=true`` on the recipient row,
then dispatch per active channel (email + WhatsApp) and log every
attempt to ``notification_log``.

Channel selection is per-recipient: a recipient with both ``email`` +
``whatsapp_number`` gets BOTH channels fired; one with just email gets
just email. The ``CHECK (email IS NOT NULL OR whatsapp_number IS NOT NULL)``
constraint on the recipients table guarantees at least one channel is
viable, but per-message channel-availability (e.g. WAHA disconnected)
is captured per-log-row.
"""
from __future__ import annotations

import asyncio
import html as _html
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable
from uuid import UUID

from noctusai_lib.domain.notification_catalog import (
    AUDIENCIA_CLIENTE,
    AUDIENCIA_INTERNO,
    get_notification_gate,
    get_owner_line,
    merge_shared_recipients,
    notify_owner,
    org_line_key,
    pace_notification_async,
    require_declared,
    status_for,
)
from noctusai_lib.integrations.whatsapp import (
    chat_id_for_phone,
    get_whatsapp_client,
)

from app.services.notification_kinds import PRODUCT as _CATALOG_PRODUCT

from app.services.email_service import (
    EmailNotConfigured,
    EmailService,
    EmailServiceError,
)

logger = logging.getLogger(__name__)

_NOTIFICATION_LOG = "notification_log"
_RECIPIENTS = "notification_recipients"
_SCHEMA = "social_wiring"


class NotificationServiceError(Exception):
    """Raised when fan-out cannot proceed (bad job_id, missing tables).
    Per-recipient/channel failures are NOT raised — they're logged to
    ``notification_log`` so the dashboard can surface the partial failure
    pattern without one bad address tanking the whole dispatch."""


@dataclass
class DispatchOutcome:
    """What :meth:`NotificationService.notify_upload` returns to the
    upload pipeline. Counts let the caller decide whether to flip the
    job row to ``status='notified'`` (any success) or leave at
    ``status='published'`` (all failures or no recipients selected)."""

    attempted: int = 0
    succeeded: int = 0
    failed: int = 0
    recipients: int = 0  # how many recipient ROWS were addressed


class _GmailEmailSender:
    """Adapts a seed `GmailClient` to `EmailService`'s send signature.

    Exists so `_send_email_logged` stays transport-agnostic: it already knows
    how to call `send_email(to=, subject=, html_body=, text_body=)` and how to
    turn an `EmailServiceError` into a `failed` log row. Wrapping here means
    swapping SMTP → Gmail changed the TRANSPORT and nothing about the
    per-recipient error containment that surrounds it.

    Gmail failures are re-raised as `EmailServiceError` for exactly that
    reason — a 403 (missing scope) or 429 (quota) must land in
    `notification_log` with its message, not escape as an unhandled type the
    caller has no branch for.
    """

    def __init__(self, gmail: Any, *, sender_label: str | None = None) -> None:
        self._gmail = gmail
        #: The mailbox mail is sent FROM. Gmail derives the actual `From:`
        #: header from the authenticated account, so this is for logging and
        #: diagnostics only — it is never used to forge a sender.
        self.sender_label = sender_label

    async def send_email(
        self, *, to: str, subject: str, html_body: str, text_body: str
    ) -> None:
        try:
            await self._gmail.send_message(
                to=to, subject=subject, body_text=text_body, body_html=html_body
            )
        except Exception as exc:  # noqa: BLE001
            raise EmailServiceError(
                f"gmail send failed (from={self.sender_label or '?'}): {exc}"
            ) from exc


class NotificationService:
    """Per-request collaborator. Constructed from the service-role
    Supabase admin client (writes go through service-role because the
    background worker has no JWT context — same rationale as
    ``UploadService._update_status``).

    Email + WhatsApp clients are constructed lazily per dispatch call
    so a missing-config in one channel doesn't disable the other.
    """

    def __init__(
        self,
        *,
        admin_supabase,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        line_resolver: "Callable[[UUID], Any] | None" = None,
        email_service_factory: "Callable[..., EmailService] | None" = None,
        whatsapp_client_factory: "Callable[..., Any] | None" = None,
        gmail_sender_factory: "Callable[..., Any] | None" = None,
        shared_recipients: "Callable[[], list] | None" = None,
        notify_owner_fn: "Callable[..., Any] | None" = None,
    ):
        self._admin = admin_supabase
        self._smtp_host = smtp_host
        self._smtp_port = smtp_port
        self._smtp_user = smtp_user
        self._smtp_password = smtp_password
        # DI seam for the org's WhatsApp line (``julia_linha.linha_da_org`` by default): the ONLY WAHA credential
        # source -- there is no env sender (julia-line CONTRACT A2).
        self._line_resolver = line_resolver
        # DI seam for the SMTP wrapper. Defaults to the real ``EmailService``
        # class; tests inject a fake factory through the kwarg instead of
        # ``patch("...notification_service.EmailService")``. Per
        # ``KB § PATTERNS/di-test-seam.md`` (Class-C — service-factory DI).
        self._email_service_factory: "Callable[..., EmailService]" = (
            email_service_factory or EmailService
        )
        # DI seam for the WAHA client. Deliberately left NOT captured with
        # an eager ``or get_whatsapp_client`` default here — the existing
        # ``notify_upload`` test suite patches the module-level
        # ``get_whatsapp_client`` symbol (``patch("...notification_service
        # .get_whatsapp_client")``), which only takes effect on a NAME
        # LOOKED UP AT CALL TIME, not a reference captured at construction.
        # ``_build_whatsapp_client`` resolves the default lazily so both
        # seams stay live: pass a factory explicitly (new ``notify_new_lead``
        # tests) or rely on the patchable module global (existing tests).
        self._whatsapp_client_factory: "Callable[..., Any] | None" = (
            whatsapp_client_factory
        )
        # DI seam for the Gmail transport. Signature is
        # ``(org_id=, marca_id=) -> sender | None`` so a test can assert
        # WHICH marca's mailbox was asked for — the per-marca routing is
        # the point of this feature, and a factory that ignored marca_id
        # would pass a naive test while sending every marca's mail from one
        # mailbox.
        self._gmail_sender_factory: "Callable[..., Any] | None" = (
            gmail_sender_factory
        )
        # DI seams for the platform's shared recipient list (core `notification_owner_recipients`, read through the
        # seed owner line) and for the seed `notify_owner` that delivers internal (NoctusAI) kinds. Owner rule
        # 2026-11-30: a client notice follows each shared person's `canais_cliente`; an internal one never touches
        # this org's roster or line -- e-mail from the platform no-reply sender only.
        self._shared_recipients: "Callable[[], list]" = (
            shared_recipients or (lambda: get_owner_line().recipients.active())
        )
        self._notify_owner: "Callable[..., Any]" = notify_owner_fn or notify_owner

    async def notify_upload(self, *, job_id: UUID) -> DispatchOutcome:
        """Fan-out alerts for a published upload job.

        Returns a :class:`DispatchOutcome` with per-channel counts. Never
        raises for per-recipient failures — those become log rows. Raises
        :class:`NotificationServiceError` only when the job can't be
        loaded or recipients can't be resolved (catastrophic, not
        per-message).
        """
        job = self._fetch_job(job_id)
        if job is None:
            raise NotificationServiceError(
                f"upload_jobs row not found for job_id={job_id}"
            )

        recipient_ids = [str(r) for r in (job.get("notify_recipients") or [])]
        if not recipient_ids:
            # Honest no-op: the job opted out of notifications. Don't
            # log empty rows; just return.
            return DispatchOutcome()

        org_id = UUID(job["org_id"])
        recipients = self._fetch_recipients(
            org_id=org_id,
            recipient_ids=recipient_ids,
        )
        message = self._build_upload_message(job)
        return await self._dispatch(
            kind="upload",
            org_id=org_id,
            recipients=recipients,
            message=message,
            upload_job_id=job_id,
        )

    async def notify_new_lead(
        self, *, org_id: UUID, lead: dict[str, Any], marca_id: Any = None
    ) -> DispatchOutcome:
        """Fan-out an alert for a freshly-upserted Meta lead.

        Called by the Meta leadgen webhook receiver right after it
        upserts the lead row — ``lead`` is the row dict the caller
        already holds (this method never re-queries Meta or Postgres for
        it). Expected keys mirror the ``meta_ads_leads`` row shape (see
        ``app/modules/meta_ads/services/leads_sync_service.py``):
        ``full_name``, ``phone``, ``email``, ``form_name``,
        ``campaign_name``, ``created_time`` (ISO-8601 string) — all
        individually optional, matching the nullable columns upstream.

        Recipients: EVERY active row in ``notification_recipients`` for
        the org. Unlike ``notify_upload``, there is no per-lead subset
        selection to resolve (``upload_jobs.notify_recipients[]`` has no
        lead-side equivalent) — the org's always-on recipient roster is
        the sensible org-level stand-in. If a per-recipient "notify me on
        leads but not uploads" toggle is ever needed, that's a new
        ``notify_on`` column on ``notification_recipients``, not
        something this method should invent silently.

        Never raises for per-recipient failures (same contract as
        ``notify_upload``) — a slow SMTP server or a down WAHA session
        must not surface as an exception here, since the webhook receiver
        calling this must not turn that into a non-2xx to Meta.
        """
        recipients, tier = self.resolve_lead_recipients(
            org_id=org_id, marca_id=marca_id
        )
        if not recipients:
            # 🔴 NOT a quiet no-op. A lead just arrived and there is nobody
            # to tell — which is a CONFIGURATION gap, not a non-event, and it
            # is invisible from every other angle: the lead lands correctly in
            # the CRM, no error is raised, and the absence of a WhatsApp
            # message looks identical to "no leads today".
            #
            # Observed in production 2026-08-04: two real leads arrived and
            # neither alerted anyone, because `notification_recipients` was
            # empty. Nothing in the logs said so. WARNING, not INFO, because
            # the operator is silently losing the alerting they asked for.
            logger.warning(
                "notify_new_lead: lead %s arrived for org %s (client=%s, tier=%s) "
                "but NO active notification recipient is configured — nobody was "
                "alerted. Add one under Configuração → Configurações "
                "(notifications); a client-scoped recipient covers just that "
                "client, an org-wide one covers everything unattributed.",
                lead.get("id"), org_id, marca_id or "—", tier,
            )
            return await self._no_recipient(kind="lead", org_id=org_id)

        message = self._build_lead_message(lead)
        return await self._dispatch(
            kind="lead",
            org_id=org_id,
            recipients=recipients,
            message=message,
            # Selects the SENDING mailbox, mirroring the tier that selected
            # the recipients — so One's leads are sent from One's Gmail to
            # One's people, and João's from João's.
            marca_id=marca_id,
        )

    async def notify_field_conflict(
        self, *, org_id: UUID, conflito: dict[str, Any], cliente_nome: str
    ) -> DispatchOutcome:
        """Fan-out an admin-adjudication alert for a `cliente_campo_conflitos`
        row (migration 138) — an extracted value disagreeing with what a
        human already typed.

        🔴 REUSES `_dispatch` exactly like `notify_upload` / `notify_new_lead`
        — no second WhatsApp path. A recipient with a `whatsapp_number`
        already gets one via `_dispatch`'s existing per-channel fan-out; this
        method only composes WHAT is said, never how it is sent.

        Recipients: the org-wide tier (`_fetch_recipients_scoped(marca_id=
        None)`) — a field conflict on a `clientes` row has no
        `social_wiring.clients` (a DIFFERENT table — the org's own
        sub-tenant) to scope to the way a lead does, so every admin
        notification uses the same fallback tier `notify_new_lead` falls
        back to when a lead is unattributed.

        WHY THE MESSAGE CARRIES BOTH VALUES, NOT A LINK ALONE
        -------------------------------------------------------
        Owner directive: "Both solution will provide the admins with the
        typed data, and the extracted from docs data, so admins can compare
        both". `_build_conflict_message` renders `valor_anterior` (typed /
        prior) beside `valor_proposto` (extracted) plus `origem_proposto` —
        the deed-facing comparison — directly in the WhatsApp text and the
        email body, not merely a link to go look.

        🔴 WHY THE MESSAGE LINKS BACK RATHER THAN ACCEPTING A REPLY
        --------------------------------------------------------------
        WhatsApp is a text channel with no interactive buttons in this
        integration (`noctusai_lib.integrations.whatsapp` sends/receives
        plain text). A "reply SIM to approve" scheme would authorise the
        decision against the SENDER'S PHONE NUMBER, which is not the same
        thing as an authenticated admin session — anyone who can send from,
        spoof, or later reuse that number could adjudicate. So the message
        is a NOTIFICATION only: it links to
        `{frontend_base_url}/clientes/conflitos/{conflito_id}`, and the
        actual accept/reject action happens ONLY through
        `identidade_extracao_service.resolver_conflito`, called by an
        authenticated request that has already passed `get_current_user_org`
        — the SAME authorisation boundary every other write in this product
        goes through. No new auth mechanism, no deep-link token, no
        phone-number trust. `resolver_conflito` is naturally idempotent
        (refuses a non-`'pendente'` row) so a same-conflict decision
        attempted from two tabs / two admins is first-decision-wins by
        construction, not by any race-handling this method adds.
        NOC-REMEDIATE[cliente-conflito-frontend]: the notifications panel +
        approve/deny buttons this links to is frontend-engineer scope, not
        built in this pass. — 2026-09-18
        """
        recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
        if not recipients:
            logger.warning(
                "notify_field_conflict: conflito %s (org=%s) opened but NO "
                "active notification recipient is configured — nobody was "
                "alerted. Add one under Configuração → Configurações "
                "(notifications).",
                conflito.get("id"), org_id,
            )
            return await self._no_recipient(kind="conflito", org_id=org_id)

        message = self._build_conflict_message(conflito, cliente_nome=cliente_nome)
        return await self._dispatch(
            kind="conflito", org_id=org_id, recipients=recipients, message=message
        )

    def _build_conflict_message(
        self, conflito: dict[str, Any], *, cliente_nome: str
    ) -> dict[str, str]:
        """Compose the side-by-side comparison the owner's directive
        requires — same subject/html/text shape as the other composers.
        `origem_proposto` and `fonte_tabela` tell the admin WHERE the
        extracted value came from, so they can judge without leaving the
        message."""
        from app.config import settings

        campo = conflito.get("campo", "")
        anterior = conflito.get("valor_anterior") or "(vazio)"
        proposto = conflito.get("valor_proposto") or "(vazio)"
        origem_proposto = conflito.get("origem_proposto") or "desconhecida"
        confianca = conflito.get("confianca_proposta") or "desconhecida"
        link = (
            f"{settings.frontend_base_url.rstrip('/')}"
            f"/clientes/conflitos/{conflito.get('id')}"
            if settings.frontend_base_url else ""
        )

        subject = f"[Social Wiring] Divergência em {campo} — {cliente_nome}"
        text_lines = [
            f"⚖️ Divergência de dado extraído: {cliente_nome}",
            f"Campo: {campo}",
            f"📝 Valor atual (digitado/confirmado): {anterior}",
            f"📄 Valor extraído (fonte: {origem_proposto}, confiança: {confianca}): {proposto}",
        ]
        if link:
            text_lines.append(f"👉 Decidir: {link}")
        text_lines.extend(["", "Enviado pelo Social Wiring."])
        text = "\n".join(text_lines)

        link_html = (
            f"<p style='margin:16px 0 0'><a href='{link}' "
            f"style='display:inline-block;padding:10px 16px;background:#2563eb;"
            f"color:#fff;text-decoration:none;border-radius:6px'>Comparar e decidir"
            f"</a></p>" if link else ""
        )
        html = (
            "<div style='font-family:sans-serif;max-width:560px'>"
            "<h2 style='margin:0 0 8px'>⚖️ Divergência de dado extraído</h2>"
            f"<h3 style='margin:0 0 12px;font-weight:500'>{cliente_nome} — {campo}</h3>"
            f"<p style='margin:0 0 4px'>📝 Valor atual: <b>{anterior}</b></p>"
            f"<p style='margin:0 0 4px'>📄 Valor extraído "
            f"(fonte: {origem_proposto}, confiança: {confianca}): <b>{proposto}</b></p>"
            f"{link_html}"
            "<p style='color:#888;font-size:12px;margin:24px 0 0'>"
            "Enviado pelo Social Wiring.</p>"
            "</div>"
        )
        return {"subject": subject, "html": html, "text": text}

    async def notify_imovel_field_conflict(
        self, *, org_id: UUID, conflito: dict[str, Any], codigo: str
    ) -> DispatchOutcome:
        """The imóvel twin of `notify_field_conflict` (migration 154, owner
        decision D1): a matrícula / guia de IPTU / CND reading disagreed with
        a value already on `imovel_dados`. Same recipients tier, same
        `_dispatch`, same notification-only posture (the decision happens
        only through `campos_extraidos_service.resolver`, behind auth) —
        only the wording and the link differ."""
        recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
        if not recipients:
            logger.warning(
                "notify_imovel_field_conflict: conflito %s (org=%s, imovel=%s) "
                "opened but NO active notification recipient is configured — "
                "nobody was alerted.",
                conflito.get("id"), org_id, codigo,
            )
            return await self._no_recipient(kind="conflito_imovel", org_id=org_id)
        message = self._build_imovel_conflict_message(conflito, codigo=codigo)
        return await self._dispatch(
            kind="conflito_imovel", org_id=org_id, recipients=recipients, message=message
        )

    def _build_imovel_conflict_message(
        self, conflito: dict[str, Any], *, codigo: str
    ) -> dict[str, str]:
        from app.config import settings

        def _txt(valor: Any) -> str:
            if valor in (None, "", [], {}):
                return "(vazio)"
            if isinstance(valor, dict):
                return ", ".join(f"{k}={v}" for k, v in valor.items() if v not in (None, ""))
            return str(valor)

        campo = conflito.get("campo", "")
        anterior = _txt(conflito.get("valor_anterior"))
        proposto = _txt(conflito.get("valor_proposto"))
        origem = conflito.get("origem_proposto") or "desconhecida"
        link = (
            f"{settings.frontend_base_url.rstrip('/')}/imoveis/{codigo}"
            f"?conflito={conflito.get('id')}"
            if settings.frontend_base_url else ""
        )
        subject = f"[Social Wiring] Divergência em {campo} — imóvel {codigo}"
        linhas = [
            f"⚖️ Divergência de dado extraído: imóvel {codigo}",
            f"Campo: {campo}",
            f"📝 Valor atual: {anterior}",
            f"📄 Valor extraído (fonte: {origem}): {proposto}",
        ]
        if link:
            linhas.append(f"👉 Decidir: {link}")
        linhas.extend(["", "Enviado pelo Social Wiring."])
        link_html = (
            f"<p style='margin:16px 0 0'><a href='{link}'>Comparar e decidir</a></p>"
            if link else ""
        )
        html = (
            "<div style='font-family:sans-serif;max-width:560px'>"
            "<h2 style='margin:0 0 8px'>⚖️ Divergência de dado extraído</h2>"
            f"<h3 style='margin:0 0 12px;font-weight:500'>Imóvel {codigo} — {campo}</h3>"
            f"<p style='margin:0 0 4px'>📝 Valor atual: <b>{anterior}</b></p>"
            f"<p style='margin:0 0 4px'>📄 Valor extraído (fonte: {origem}): <b>{proposto}</b></p>"
            f"{link_html}"
            "<p style='color:#888;font-size:12px;margin:24px 0 0'>Enviado pelo Social Wiring.</p>"
            "</div>"
        )
        return {"subject": subject, "html": html, "text": "\n".join(linhas)}

    async def notify_empresa_field_conflict(
        self, *, org_id: UUID, conflito: dict[str, Any], empresa_nome: str
    ) -> DispatchOutcome:
        """The empresa twin of `notify_field_conflict` / `notify_imovel_
        field_conflict` (migration 167, P0c contract §H6/§C6): a Serasa
        Crednet / Cartão CNPJ reading disagreed with a value already on
        `empresas`. Same recipients tier, same `_dispatch`, same
        notification-only posture — the decision happens only through an
        authenticated `empresa_campo_conflitos` accept/reject route, not
        this message. Only the wording and the link differ."""
        recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
        if not recipients:
            logger.warning(
                "notify_empresa_field_conflict: conflito %s (org=%s) opened "
                "but NO active notification recipient is configured — "
                "nobody was alerted.",
                conflito.get("id"), org_id,
            )
            return await self._no_recipient(kind="conflito_empresa", org_id=org_id)
        message = self._build_empresa_conflict_message(conflito, empresa_nome=empresa_nome)
        return await self._dispatch(
            kind="conflito_empresa", org_id=org_id, recipients=recipients, message=message
        )

    def _build_empresa_conflict_message(
        self, conflito: dict[str, Any], *, empresa_nome: str
    ) -> dict[str, str]:
        from app.config import settings

        def _txt(valor: Any) -> str:
            if valor in (None, "", [], {}):
                return "(vazio)"
            return str(valor)

        campo = conflito.get("campo", "")
        anterior = _txt(conflito.get("valor_anterior"))
        proposto = _txt(conflito.get("valor_proposto"))
        origem = conflito.get("origem_proposto") or "desconhecida"
        empresa_id = conflito.get("empresa_id")
        link = (
            f"{settings.frontend_base_url.rstrip('/')}/empresas/{empresa_id}"
            f"?conflito={conflito.get('id')}"
            if settings.frontend_base_url else ""
        )
        subject = f"[Social Wiring] Divergência em {campo} — {empresa_nome}"
        linhas = [
            f"⚖️ Divergência de dado extraído: {empresa_nome}",
            f"Campo: {campo}",
            f"📝 Valor atual: {anterior}",
            f"📄 Valor extraído (fonte: {origem}): {proposto}",
        ]
        if link:
            linhas.append(f"👉 Decidir: {link}")
        linhas.extend(["", "Enviado pelo Social Wiring."])
        link_html = (
            f"<p style='margin:16px 0 0'><a href='{link}'>Comparar e decidir</a></p>"
            if link else ""
        )
        html = (
            "<div style='font-family:sans-serif;max-width:560px'>"
            "<h2 style='margin:0 0 8px'>⚖️ Divergência de dado extraído</h2>"
            f"<h3 style='margin:0 0 12px;font-weight:500'>{empresa_nome} — {campo}</h3>"
            f"<p style='margin:0 0 4px'>📝 Valor atual: <b>{anterior}</b></p>"
            f"<p style='margin:0 0 4px'>📄 Valor extraído (fonte: {origem}): <b>{proposto}</b></p>"
            f"{link_html}"
            "<p style='color:#888;font-size:12px;margin:24px 0 0'>Enviado pelo Social Wiring.</p>"
            "</div>"
        )
        return {"subject": subject, "html": html, "text": "\n".join(linhas)}

    # ─── Reusable fan-out core ──────────────────────────────────────────
    async def notify_imoveis_delistados(
        self, *, org_id: UUID, codigos: list[str], exclusivos: list[str], pausados: list[str] | None = None,
        execucao_id: Any = None,
    ) -> DispatchOutcome:
        """Owner warning: this sync run marked properties as gone from Vista (owner, 2026-11-09: "warn me" means
        WhatsApp). ONE message per run covers both the registry delisting and the "pause + warn" notices
        (`imovel_ref_avisos.registrar_sumiram`): paused codes are named with the action they wait for. Nothing was
        deleted — the text says so. Org-wide roster (the owner's line lives there)."""
        if not codigos:
            return DispatchOutcome()
        recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
        if not recipients:
            logger.warning("notify_imoveis_delistados: %d imóvel(is) left Vista (org=%s) but NO active notification "
                           "recipient is configured — nobody was warned.", len(codigos), org_id)
            return await self._no_recipient(kind="imoveis_delistados", org_id=org_id)
        return await self._dispatch(
            kind="imoveis_delistados", org_id=org_id, recipients=recipients,
            message=self._build_delistados_message(codigos, exclusivos, pausados or []),
        )

    @staticmethod
    def _lista_codigos(codigos: list[str], limite: int = 30) -> str:
        mostrar = codigos[:limite]
        resto = len(codigos) - len(mostrar)
        return ", ".join(mostrar) + (f" … e mais {resto}." if resto else ".")

    @staticmethod
    def _html_linhas(linhas: list[str]) -> str:
        return "<div style='font-family:sans-serif;max-width:560px'>" + "".join(
            f"<p style='margin:0 0 8px'>{_html.escape(l)}</p>" for l in linhas) + "</div>"

    @classmethod
    def _build_delistados_message(cls, codigos: list[str], exclusivos: list[str], pausados: list[str] | None = None,
                                  ) -> dict[str, str]:
        n = len(codigos)
        pausados = pausados or []
        linhas = [f"🏠 {n} imóve{'l saiu' if n == 1 else 'is saíram'} do Vista nesta sincronização."]
        if exclusivos:
            linhas.append(f"⭐ Exclusivos: {', '.join(exclusivos)} — saem da vitrine de exclusividades.")
        linhas.append("Códigos: " + cls._lista_codigos(codigos))
        if pausados:
            linhas.append(f"⏸️ Pausados no site até você decidir ({len(pausados)}): " + cls._lista_codigos(pausados)
                          + " Em Imóveis › Avisos: restaurar ou confirmar que saíram.")
        linhas.append("Nada foi apagado: todos os dados ficam guardados.")
        return {"subject": f"{n} imóve{'l saiu' if n == 1 else 'is saíram'} do Vista", "html": cls._html_linhas(linhas),
                "text": "\n".join(linhas)}

    async def notify_imoveis_novos_vista(self, *, org_id: UUID, codigos: list[str]) -> DispatchOutcome:
        """Owner notice: refs Vista has that we did not — created on our side and recorded (`ref_nova_no_vista`)."""
        if not codigos:
            return DispatchOutcome()
        recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
        if not recipients:
            logger.warning("notify_imoveis_novos_vista: %d new ref(s) in Vista (org=%s) but NO active notification "
                           "recipient is configured — nobody was warned.", len(codigos), org_id)
            return await self._no_recipient(kind="imoveis_novos_vista", org_id=org_id)
        n = len(codigos)
        linhas = [f"🆕 {n} imóve{'l novo' if n == 1 else 'is novos'} no Vista, já criado{'s' if n != 1 else ''} do nosso lado.",
                  "Códigos: " + self._lista_codigos(codigos)]
        return await self._dispatch(
            kind="imoveis_novos_vista", org_id=org_id, recipients=recipients,
            message={"subject": f"{n} imóve{'l novo' if n == 1 else 'is novos'} no Vista",
                     "html": self._html_linhas(linhas), "text": "\n".join(linhas)},
        )

    async def notify_imoveis_listar_vazio(self, *, org_id: UUID, texto: str) -> DispatchOutcome:
        """Owner warning (WhatsApp leg of the daily 'Vista não está listando' notice; the caller dedupes to 1/24h)."""
        recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
        if not recipients:
            logger.warning("notify_imoveis_listar_vazio: Vista listar is empty (org=%s) but NO active notification "
                           "recipient is configured — nobody was warned.", org_id)
            return await self._no_recipient(kind="imoveis_vista_listar_vazio", org_id=org_id)
        html = f"<div style='font-family:sans-serif;max-width:560px'><p>{_html.escape(texto)}</p></div>"
        return await self._dispatch(
            kind="imoveis_vista_listar_vazio", org_id=org_id, recipients=recipients,
            message={"subject": "Vista não está listando imóveis", "html": html, "text": f"⚠️ {texto}"},
        )

    async def notify_imoveis_sync_falhou(
        self, *, org_id: UUID, status: str, motivo: str | None,
    ) -> DispatchOutcome:
        """Owner warning: a Vista imóveis sync run ended not-ok (failed, refused by the removal circuit breaker,
        incomplete). Org-wide roster."""
        recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
        if not recipients:
            logger.warning("notify_imoveis_sync_falhou: sync ended %s (org=%s) but NO active notification recipient "
                           "is configured — nobody was warned.", status, org_id)
            return await self._no_recipient(kind="imoveis_sync_falhou", org_id=org_id)
        texto = (f"⚠️ A sincronização de imóveis com o Vista terminou com status '{status}'."
                 + (f"\nMotivo: {motivo}" if motivo else "")
                 + "\nA lista de imóveis pode estar desatualizada até a próxima execução (a cada 2h).")
        html = "<div style='font-family:sans-serif;max-width:560px'>" + "".join(
            f"<p style='margin:0 0 8px'>{_html.escape(l)}</p>" for l in texto.split("\n")) + "</div>"
        return await self._dispatch(
            kind="imoveis_sync_falhou", org_id=org_id, recipients=recipients,
            message={"subject": f"Sincronização de imóveis: {status}", "html": html, "text": texto},
        )

    async def notify_video_youtube_vista_falhou(self, *, org_id: UUID, codigo: str, youtube_url: str, detalhe: str) -> DispatchOutcome:
        """Owner warning: an imóvel's YouTube link is saved in Social Wiring but Vista refused it for good
        (`imovel_video_youtube_service`). `detalhe` is already sanitized (no key). Org-wide roster."""
        recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
        if not recipients:
            logger.warning("notify_video_youtube_vista_falhou: %s (org=%s) refused by Vista but NO active notification "
                           "recipient is configured — nobody was warned.", codigo, org_id)
            return await self._no_recipient(kind="video_youtube_vista_falhou", org_id=org_id)
        texto = (f"O vídeo do YouTube do imóvel {codigo} ficou salvo no NoctusAI, mas não chegou ao Vista."
                 f"\nVídeo: {youtube_url}\nMotivo: {detalhe}"
                 "\nCorrija no Vista e use \"Reenviar ao Vista\" na página do imóvel.")
        html = "<div style='font-family:sans-serif;max-width:560px'>" + "".join(
            f"<p style='margin:0 0 8px'>{_html.escape(l)}</p>" for l in texto.split("\n")) + "</div>"
        return await self._dispatch(
            kind="video_youtube_vista_falhou", org_id=org_id, recipients=recipients,
            message={"subject": f"Vídeo do imóvel {codigo} não chegou ao Vista", "html": html, "text": texto},
        )

    #: The Vídeos Prontos outcomes (`notification_kinds` declares each one; `julia_videos_prontos_service` sends them).
    VIDEO_PRONTO_KINDS: frozenset[str] = frozenset({
        "video_pronto_concluido", "video_pronto_parcial", "video_pronto_falhou", "video_pronto_sem_videos",
        "video_pronto_incompleto", "video_pronto_ja_publicado", "video_pronto_corrigido",
        # the line watchdog (julia_linha_vigia): a dead line it could not bring back -- same org-wide roster + channels
        "julia_linha_nao_religou",
    })

    async def notify_video_pronto(self, *, org_id: UUID, kind: str, assunto: str, texto: str) -> DispatchOutcome:
        """Owner notice for one Vídeos Prontos submission outcome (the group intake of Julia). Org-wide roster; the
        caller composes the pt-BR text (code, YouTube links, reason). An unknown kind is a programming error."""
        if kind not in self.VIDEO_PRONTO_KINDS:
            raise NotificationServiceError(f"notify_video_pronto: unknown kind {kind!r}")
        recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
        if not recipients:
            logger.warning("notify_video_pronto: %s for org=%s but NO active notification recipient is configured — "
                           "nobody was warned.", kind, org_id)
            return await self._no_recipient(kind=kind, org_id=org_id)
        html = "<div style='font-family:sans-serif;max-width:560px'>" + "".join(
            f"<p style='margin:0 0 8px'>{_html.escape(linha)}</p>" for linha in texto.split("\n")) + "</div>"
        return await self._dispatch(
            kind=kind, org_id=org_id, recipients=recipients,
            message={"subject": assunto, "html": html, "text": texto},
        )

    async def _no_recipient(self, *, kind: str, org_id: UUID) -> DispatchOutcome:
        """Record on core's send ledger that a notification had nobody to reach (the caller already logged it), so
        the owner's Notificações page shows the gap instead of an innocent-looking silence."""
        gate = get_notification_gate(_CATALOG_PRODUCT)
        await asyncio.to_thread(
            gate.record, kind, org_id=org_id, status="no_recipient", reason="nenhum destinatário ativo",
        )
        return DispatchOutcome()

    async def _notify_interno(self, *, kind: str, org_id: UUID, message: dict[str, str]) -> DispatchOutcome:
        """An internal kind goes through the seed `notify_owner` (switch, shared list, e-mail only, ledger)."""
        d = await asyncio.to_thread(
            self._notify_owner, _CATALOG_PRODUCT, kind, message["text"], assunto=message["subject"], org_id=org_id,
        )
        return DispatchOutcome(attempted=d.recipients, succeeded=d.delivered, failed=d.recipients - d.delivered,
                               recipients=d.recipients)

    async def _with_shared(self, kind: str, recipients: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """The roster after the shared list's channel choices (seed `merge_shared_recipients`). A read failure keeps
        the roster as-is and says so -- a notice is never dropped because the shared list was unreadable."""
        if not recipients:
            return recipients
        try:
            shared = await asyncio.to_thread(self._shared_recipients)
        except Exception:  # noqa: BLE001 -- loud, then the roster alone
            logger.error("notification (%s): shared recipient list unreadable -- org roster only", kind, exc_info=True)
            return recipients
        return merge_shared_recipients(recipients, list(shared or []), audiencia=AUDIENCIA_CLIENTE,
                                       product=_CATALOG_PRODUCT, kind=kind)

    async def _dispatch(
        self,
        *,
        kind: str,
        org_id: UUID,
        recipients: list[dict[str, Any]],
        message: dict[str, str],
        upload_job_id: UUID | None = None,
        marca_id: Any = None,
    ) -> DispatchOutcome:
        """Channel fan-out shared by every notification entry point.

        Owns lazy per-channel client construction, per-recipient error
        containment (a failure becomes a ``notification_log`` row, never
        an exception), and dispatch counting. ``kind`` (e.g. "upload" |
        "lead") is a label for diagnostic log messages only — the
        ``notification_log`` schema has no per-kind column yet;
        ``upload_job_id`` stays the only structured link back to a
        triggering row and is ``None`` for non-upload callers.
        """
        # Audience (owner rule 2026-11-30, data on the catalog): an internal kind never uses this org's roster or line.
        if require_declared(_CATALOG_PRODUCT, kind).audiencia == AUDIENCIA_INTERNO:
            return await self._notify_interno(kind=kind, org_id=org_id, message=message)
        recipients = await self._with_shared(kind, recipients)
        outcome = DispatchOutcome(recipients=len(recipients))
        # Owner switch (core admin "Notificações") + send ledger. An undeclared kind raises here — declare it in
        # notification_kinds.py. Off => nothing is sent and the ledger says so (the page shows it was suppressed).
        gate = get_notification_gate(_CATALOG_PRODUCT)
        if not await asyncio.to_thread(gate.allowed, kind):
            await asyncio.to_thread(
                gate.record, kind, org_id=org_id, status="suppressed", recipients=len(recipients),
                reason="desligada em Notificações",
            )
            logger.info("notification (%s) suppressed for org=%s: switched off in core Notificações", kind, org_id)
            return outcome
        if not recipients:
            await asyncio.to_thread(
                gate.record, kind, org_id=org_id, status="no_recipient", reason="nenhum destinatário ativo",
            )
            return outcome

        # Build clients lazily — empty WAHA url → FakeWahaClient (logs
        # instead of sends, safe for dev). Email service raises
        # EmailNotConfigured when SMTP creds are missing; in that case
        # email channel becomes a per-log "skipped" row, not a fatal.
        # Email transport, in preference order:
        #   1. the CLIENT's connected Gmail mailbox — mail arrives from a real
        #      address the recipient recognises, and each client sends from its
        #      own account, so One's leads never appear to come from João's.
        #   2. SMTP, if it is configured.
        # SMTP has never actually been configured on this deployment (verified
        # 2026-08-05: unset in prod env, container env and the Fernet vault),
        # which is why email notifications had never worked. Gmail is now the
        # real transport; SMTP stays as the fallback rather than being ripped
        # out, because removing a configured-elsewhere path is a separate
        # decision from adding this one.
        email_service = self._try_build_gmail_sender(
            org_id=org_id, marca_id=marca_id
        ) or self._try_build_email_service()
        # WhatsApp only when someone has a number; an org without a line gets a named `sem_linha` failure row per
        # recipient (email + in-app continue) -- never the env, never another org's line.
        whatsapp_client = None
        linha_erro: str | None = None
        if any(r.get("whatsapp_number") for r in recipients):
            try:
                whatsapp_client = await asyncio.to_thread(self._build_whatsapp_client, org_id)
            except Exception as exc:  # noqa: BLE001 -- SemLinha / LinhaAmbigua / store failure: all named below
                linha_erro = getattr(exc, "motivo", None) or f"linha_indisponivel: {type(exc).__name__}"
                logger.warning(
                    "notification (%s): WhatsApp skipped for org=%s -- %s", kind, org_id, linha_erro,
                )

        # Dispatch per recipient × per channel. Tasks gathered in
        # parallel so a slow SMTP server doesn't serialize all sends.
        tasks: list = []
        for recipient in recipients:
            if recipient.get("email"):
                tasks.append(self._send_email_logged(
                    email_service=email_service,
                    upload_job_id=upload_job_id,
                    org_id=org_id,
                    recipient=recipient,
                    message=message,
                    kind=kind,
                ))
            if recipient.get("whatsapp_number") and linha_erro is not None:
                self._log(
                    upload_job_id=upload_job_id, org_id=org_id, recipient_id=recipient["id"],
                    channel="whatsapp", status="failed", error_message=linha_erro,
                )
                outcome.attempted += 1
                outcome.failed += 1
            elif recipient.get("whatsapp_number"):
                tasks.append(self._send_whatsapp_logged(
                    whatsapp_client=whatsapp_client,
                    upload_job_id=upload_job_id,
                    org_id=org_id,
                    recipient=recipient,
                    message=message,
                ))

        outcome.attempted += len(tasks)
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for result in results:
            if isinstance(result, BaseException) or result is False:
                outcome.failed += 1
            else:
                outcome.succeeded += 1
        await asyncio.to_thread(
            gate.record, kind, org_id=org_id,
            status=status_for(recipients=len(recipients), delivered=outcome.succeeded, failed=outcome.failed),
            recipients=len(recipients), delivered=outcome.succeeded, reason=linha_erro,
        )
        return outcome

    # ─── Per-channel dispatch (always log; never raise) ────────────────
    async def _send_email_logged(
        self,
        *,
        email_service: EmailService | None,
        upload_job_id: UUID | None,
        org_id: UUID,
        recipient: dict[str, Any],
        message: dict[str, str],
        kind: str = "upload",
    ) -> bool:
        """Returns True when the send succeeded; False otherwise. Always
        writes a notification_log row (status=sent | failed)."""
        if email_service is None:
            self._log(
                upload_job_id=upload_job_id, org_id=org_id,
                recipient_id=recipient["id"],
                channel="email", status="failed",
                error_message=(
                    "no email transport: no connected Gmail mailbox for this "
                    "client (Configuração → Integrações) and SMTP unset"
                ),
            )
            return False
        try:
            # seed rule: notifications on one sending line leave >= 10 s apart (pacing.py)
            await pace_notification_async(org_line_key(org_id, "email"))
            await email_service.send_email(
                to=recipient["email"],
                subject=message["subject"],
                html_body=message["html"],
                text_body=message["text"],
            )
        except EmailServiceError as exc:
            self._log(
                upload_job_id=upload_job_id, org_id=org_id,
                recipient_id=recipient["id"],
                channel="email", status="failed",
                error_message=str(exc),
            )
            return False
        except Exception as exc:                         # pragma: no cover
            logger.exception("unexpected email send failure (kind=%s)", kind)
            self._log(
                upload_job_id=upload_job_id, org_id=org_id,
                recipient_id=recipient["id"],
                channel="email", status="failed",
                error_message=f"unexpected: {exc}",
            )
            return False
        self._log(
            upload_job_id=upload_job_id, org_id=org_id,
            recipient_id=recipient["id"],
            channel="email", status="sent", error_message=None,
        )
        return True

    async def _send_whatsapp_logged(
        self,
        *,
        whatsapp_client,
        upload_job_id: UUID | None,
        org_id: UUID,
        recipient: dict[str, Any],
        message: dict[str, str],
    ) -> bool:
        try:
            chat_id = chat_id_for_phone(recipient["whatsapp_number"])
            # seed rule: no WhatsApp bursts -- this org's line sends one notification per >= 10 s (pacing.py)
            await pace_notification_async(org_line_key(org_id, "whatsapp"))
            await whatsapp_client.send_text(chat_id, message["text"])
        except Exception as exc:
            self._log(
                upload_job_id=upload_job_id, org_id=org_id,
                recipient_id=recipient["id"],
                channel="whatsapp", status="failed",
                error_message=str(exc),
            )
            return False
        self._log(
            upload_job_id=upload_job_id, org_id=org_id,
            recipient_id=recipient["id"],
            channel="whatsapp", status="sent", error_message=None,
        )
        return True

    # ─── Internals ─────────────────────────────────────────────────────
    def _fetch_job(self, job_id: UUID) -> dict[str, Any] | None:
        response = (
            self._admin
            .schema(_SCHEMA)
            .table("upload_jobs")
            .select("*")
            .eq("id", str(job_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            return None
        return response.data[0]

    def _fetch_recipients(
        self, *, org_id: UUID, recipient_ids: list[str] | None = None
    ) -> list[dict[str, Any]]:
        """Active recipients for the org. ``recipient_ids=None`` (the
        ``notify_new_lead`` path) returns EVERY active row on the org's
        roster; a list (the ``notify_upload`` path) narrows to that
        per-job subset — same query, same filters, the ``.in_()`` leg is
        just conditional."""
        query = (
            self._admin
            .schema(_SCHEMA)
            .table(_RECIPIENTS)
            .select("*")
            .eq("org_id", str(org_id))
            .eq("is_active", True)
        )
        if recipient_ids is not None:
            query = query.in_("id", recipient_ids)
        response = query.execute()
        return list(response.data or [])

    def resolve_lead_recipients(
        self, *, org_id: UUID, marca_id: Any = None
    ) -> tuple[list[dict[str, Any]], str]:
        """Who to alert about a lead, resolved by client with an org fallback.

        Two tiers, and the order between them is the whole design:

        1. **Client tier** — active recipients whose ``marca_id`` matches the
           client this lead belongs to. If the client has any, they are the
           ONLY recipients: a client with its own roster must not also reach
           the org-wide fallback, or "One's leads go to One" quietly becomes
           "One's leads go to One *and* everyone else".
        2. **Org tier** (``marca_id IS NULL``) — used when the lead resolves
           to no client, or to a client that has no active recipient of its
           own. This tier is what stops an unattributed lead from alerting
           nobody, which is the exact silent failure this area shipped with.

        Returns ``(recipients, tier)`` — the tier is returned rather than
        inferred by the caller because "0 recipients" needs different wording
        depending on whether a client was resolved at all, and a caller
        guessing that would get it wrong.
        """
        if marca_id:
            client_rows = self._fetch_recipients_scoped(
                org_id=org_id, marca_id=str(marca_id)
            )
            if client_rows:
                return client_rows, "client"
        return self._fetch_recipients_scoped(org_id=org_id, marca_id=None), "org"

    def _fetch_recipients_scoped(
        self, *, org_id: UUID, marca_id: str | None
    ) -> list[dict[str, Any]]:
        """Active recipients for one tier. ``marca_id=None`` selects the
        org-wide rows (``marca_id IS NULL``), NOT "any client" — the two
        readings differ and conflating them would make every client-scoped
        recipient also an org-wide one."""
        query = (
            self._admin
            .schema(_SCHEMA)
            .table(_RECIPIENTS)
            .select("*")
            .eq("org_id", str(org_id))
            .eq("is_active", True)
        )
        query = (
            query.is_("marca_id", "null") if marca_id is None
            else query.eq("marca_id", marca_id)
        )
        try:
            return list(query.execute().data or [])
        except Exception:  # noqa: BLE001
            # Pre-migration-045 databases have no such column at all; 045
            # shipped it as `client_id` and 046 renamed it `marca_id`. Degrade
            # to the org-wide roster rather than alerting nobody: a deploy that
            # lands before its migration must not silence alerts.
            logger.warning(
                "notification recipients: client scoping unavailable (is "
                "migration 045 applied?) — falling back to the whole roster"
            )
            return self._fetch_recipients(org_id=org_id)

    def _try_build_gmail_sender(self, *, org_id: UUID, marca_id: Any = None):
        """The client's connected Gmail mailbox as an email transport.

        Returns an object exposing the same ``send_email(...)`` signature as
        ``EmailService`` so the per-recipient send path is untouched — the
        transport swap is invisible below this line.

        ``None`` when no usable mailbox exists (not connected, no refresh
        token, missing send scope, GCP app unconfigured). Each of those is
        logged with its specific cause by ``build_gmail_client_for``; the
        caller then falls back to SMTP and, failing that, writes a `failed`
        notification_log row. At no point does a send silently succeed.
        """
        if self._gmail_sender_factory is not None:
            return self._gmail_sender_factory(org_id=org_id, marca_id=marca_id)
        try:
            from app.config import settings
            from app.services.account_credentials import build_gmail_client_for

            gmail, sender = build_gmail_client_for(
                self._admin, settings, org_id=org_id, marca_id=marca_id
            )
            if gmail is None:
                return None
            return _GmailEmailSender(gmail, sender_label=sender)
        except Exception:  # noqa: BLE001 — never let transport selection raise
            logger.exception(
                "notification: could not build a Gmail sender for org=%s "
                "client=%s; falling back to SMTP",
                org_id, marca_id,
            )
            return None

    def _try_build_email_service(self) -> EmailService | None:
        """Returns None when SMTP isn't configured — callers log the
        skip per-recipient rather than raising globally."""
        try:
            return self._email_service_factory(
                smtp_host=self._smtp_host,
                smtp_port=self._smtp_port,
                smtp_user=self._smtp_user,
                smtp_password=self._smtp_password,
            )
        except EmailNotConfigured:
            logger.info(
                "email channel disabled: SMTP creds missing — recipients with "
                "an email address will get a per-log failure row"
            )
            return None

    def _resolve_line(self, org_id: UUID) -> Any:
        """The org's line (raises ``SemLinha`` / ``LinhaAmbigua``)."""
        from app.services.julia_linha import linha_da_org  # noqa: PLC0415

        return (self._line_resolver or (lambda org: linha_da_org(org, admin_client=self._admin)))(org_id)

    def _build_whatsapp_client(self, org_id: UUID):
        """A WAHA client bound to the org's own line. The factory (explicit DI seam, else the module-level
        ``get_whatsapp_client``) is looked up HERE so ``patch("...notification_service.get_whatsapp_client")`` stays live."""
        return self._resolve_line(org_id).waha_client(self._whatsapp_client_factory or get_whatsapp_client)

    def _build_upload_message(self, job: dict[str, Any]) -> dict[str, str]:
        """Compose the notification body — a small dict with subject /
        html / text. Templating stays inline for Phase 4; promote to
        a Jinja2 template module if a 2nd notification type ships.

        Enriched with property code + listing URL (from
        ``settings.listing_url_template``) so the recipient gets a
        one-click path to the listing alongside the YT URL."""
        from app.config import settings

        title = job.get("title") or "Untitled video"
        video_id = job.get("youtube_video_id")
        product_code = job.get("product_code") or ""
        url = (
            f"https://www.youtube.com/watch?v={video_id}"
            if video_id else "https://www.youtube.com"
        )
        listing_url = ""
        if product_code and settings.listing_url_template:
            try:
                listing_url = settings.listing_url_template.format(code=product_code)
            except (KeyError, IndexError):
                listing_url = ""

        subject = (
            f"[Social Wiring] Novo video publicado: {title}"
            + (f" ({product_code})" if product_code else "")
        )
        text_lines = [f"🎬 Novo video publicado: {title}", f"📺 {url}"]
        if listing_url:
            text_lines.append(f"📋 Anúncio: {listing_url}")
        text_lines.extend(["", "Enviado pelo Social Wiring."])
        text = "\n".join(text_lines)

        listing_html = (
            f"<p style='margin:0 0 12px'><a href='{listing_url}' "
            f"style='color:#2563eb;text-decoration:none'>📋 Anúncio do imóvel</a></p>"
            if listing_url else ""
        )
        html = (
            "<div style='font-family:sans-serif;max-width:560px'>"
            f"<h2 style='margin:0 0 8px'>🎬 Novo video publicado</h2>"
            f"<h3 style='margin:0 0 12px;font-weight:500'>{title}</h3>"
            f"<p style='margin:0 0 16px'>"
            f"<a href='{url}' style='display:inline-block;padding:10px 16px;"
            f"background:#cc0000;color:#fff;text-decoration:none;border-radius:6px'>"
            f"Assistir no YouTube</a></p>"
            f"{listing_html}"
            "<p style='color:#888;font-size:12px;margin:24px 0 0'>"
            "Enviado pelo Social Wiring.</p>"
            "</div>"
        )
        return {"subject": subject, "html": html, "text": text}

    async def notify_visita_feedback(
        self, *, org_id: UUID, pendentes: list[dict[str, Any]]
    ) -> DispatchOutcome:
        """Daily prompt: roteiros whose visit date passed with no answer
        ("Visita de {cliente} aconteceu?").

        Addressed to EVERY member assigned to the card (the "Membros" button —
        parceria means several brokers), one message per member listing their
        cards. A card with no assigned member, or whose members have no
        reachable channel (`lead_corretores.email_login` / `telefone`), falls
        back to the org's notification roster — logged, never silent.
        Never raises per-recipient (same contract as the other notifiers).
        """
        total = DispatchOutcome()
        if not pendentes:
            return total
        por_membro: dict[str, list[dict[str, Any]]] = {}
        org_items: list[dict[str, Any]] = []
        contatos = self._fetch_corretor_contacts(
            org_id, {m["id"] for p in pendentes for m in p.get("membros") or []}
        )
        for p in pendentes:
            alcancaveis = [m["id"] for m in p.get("membros") or [] if m["id"] in contatos]
            if not alcancaveis:
                if p.get("membros"):
                    logger.warning(
                        "notify_visita_feedback: card %s has members but none with an "
                        "email/telefone — falling back to the org roster",
                        p.get("cliente_id"),
                    )
                org_items.append(p)
                continue
            for mid in alcancaveis:
                por_membro.setdefault(mid, []).append(p)

        for mid, itens in por_membro.items():
            outcome = await self._dispatch(
                kind="visita_feedback", org_id=org_id,
                recipients=[contatos[mid]],
                message=self._build_visita_feedback_message(itens),
            )
            total.recipients += outcome.recipients
            total.attempted += outcome.attempted
            total.succeeded += outcome.succeeded
            total.failed += outcome.failed

        if org_items:
            recipients = self._fetch_recipients_scoped(org_id=org_id, marca_id=None)
            if not recipients:
                logger.warning(
                    "notify_visita_feedback: %d roteiro(s) await feedback (org=%s), the "
                    "card has no reachable member and NO active notification recipient "
                    "is configured — nobody was alerted.",
                    len(org_items), org_id,
                )
                await self._no_recipient(kind="visita_feedback", org_id=org_id)
                return total
            outcome = await self._dispatch(
                kind="visita_feedback", org_id=org_id, recipients=recipients,
                message=self._build_visita_feedback_message(org_items),
            )
            total.recipients += outcome.recipients
            total.attempted += outcome.attempted
            total.succeeded += outcome.succeeded
            total.failed += outcome.failed
        return total

    def _fetch_corretor_contacts(
        self, org_id: UUID, corretor_ids: set[str]
    ) -> dict[str, dict[str, Any]]:
        """`lead_corretores.id -> recipient dict` for those with a channel.
        `id` is None: the notification_log FK points at notification_recipients,
        which a broker is not."""
        if not corretor_ids:
            return {}
        rows = (
            self._admin.schema(_SCHEMA)
            .table("lead_corretores")
            .select("id, nome, email_login, telefone")
            .eq("org_id", str(org_id))
            .in_("id", sorted(corretor_ids))
            .execute()
            .data
            or []
        )
        return {
            str(r["id"]): {
                "id": None,
                "name": r.get("nome"),
                "email": r.get("email_login"),
                "whatsapp_number": r.get("telefone"),
            }
            for r in rows
            if r.get("email_login") or r.get("telefone")
        }

    def _build_visita_feedback_message(
        self, pendentes: list[dict[str, Any]]
    ) -> dict[str, str]:
        from app.config import settings

        base = (settings.frontend_base_url or "").rstrip("/")
        linhas = []
        for p in pendentes:
            nome = p.get("cliente_nome") or "Cliente sem nome"
            link = (
                f"{base}/clientes?cliente={p['cliente_id']}&aba=roteiros"
                if base and p.get("cliente_id") else ""
            )
            linhas.append((f"Visita de {nome} aconteceu?", link))
        subject = (
            "[Social Wiring] Visita aconteceu?"
            if len(linhas) == 1
            else f"[Social Wiring] {len(linhas)} visitas aguardam resposta"
        )
        text = "\n".join(
            [f"{t}" + (f" {l}" if l else "") for t, l in linhas]
            + ["", "Responda no card do cliente, aba Roteiros.", "", "Enviado pelo Social Wiring."]
        )
        itens = "".join(
            f"<li>{t}" + (f" <a href='{l}'>abrir</a>" if l else "") + "</li>"
            for t, l in linhas
        )
        html = (
            "<div style='font-family:sans-serif;max-width:560px'>"
            "<h2 style='margin:0 0 8px'>Visita aconteceu?</h2>"
            f"<ul>{itens}</ul>"
            "<p style='color:#888;font-size:12px;margin:24px 0 0'>"
            "Enviado pelo Social Wiring.</p></div>"
        )
        return {"subject": subject, "html": html, "text": text}

    def _build_lead_message(self, lead: dict[str, Any]) -> dict[str, str]:
        """Compose the new-lead notification body — pt-BR copy, same
        subject/html/text shape as :meth:`_build_upload_message`.

        ``lead`` is the ``meta_ads_leads`` row shape (see
        ``app/modules/meta_ads/services/leads_sync_service.py``):
        ``full_name``, ``phone``, ``email``, ``form_name``,
        ``campaign_name``, ``created_time`` — every field individually
        optional, so every line degrades to a generic label rather than
        raising on a missing key."""
        name = lead.get("full_name") or "Lead sem nome"
        phone = lead.get("phone") or "sem telefone"
        email = lead.get("email")
        form_name = lead.get("form_name") or "formulário não identificado"
        campaign_name = lead.get("campaign_name")
        when = self._format_lead_time(lead.get("created_time"))

        subject = f"[Social Wiring] Novo lead: {name}"

        text_lines = [f"🎯 Novo lead recebido: {name}", f"📞 {phone}"]
        if email:
            text_lines.append(f"✉️ {email}")
        text_lines.append(f"📝 Formulário: {form_name}")
        if campaign_name:
            text_lines.append(f"📢 Campanha: {campaign_name}")
        text_lines.append(f"🕐 Recebido em: {when}")
        text_lines.extend(["", "Enviado pelo Social Wiring."])
        text = "\n".join(text_lines)

        email_html = (
            f"<p style='margin:0 0 4px'>✉️ {email}</p>" if email else ""
        )
        campaign_html = (
            f"<p style='margin:0 0 4px'>📢 Campanha: {campaign_name}</p>"
            if campaign_name else ""
        )
        html = (
            "<div style='font-family:sans-serif;max-width:560px'>"
            "<h2 style='margin:0 0 8px'>🎯 Novo lead recebido</h2>"
            f"<h3 style='margin:0 0 12px;font-weight:500'>{name}</h3>"
            f"<p style='margin:0 0 4px'>📞 {phone}</p>"
            f"{email_html}"
            f"<p style='margin:0 0 4px'>📝 Formulário: {form_name}</p>"
            f"{campaign_html}"
            f"<p style='margin:0 0 16px'>🕐 Recebido em: {when}</p>"
            "<p style='color:#888;font-size:12px;margin:24px 0 0'>"
            "Enviado pelo Social Wiring.</p>"
            "</div>"
        )
        return {"subject": subject, "html": html, "text": text}

    def _format_lead_time(self, created_time: str | None) -> str:
        """Best-effort human-readable timestamp for ``created_time`` (an
        ISO-8601 string per ``leads_sync_service._iso``). Falls back to
        the raw value on an unexpected format — this is alert copy, not
        a structured field, so it must never raise."""
        if not created_time:
            return "agora"
        try:
            dt = datetime.fromisoformat(created_time.replace("Z", "+00:00"))
            return dt.strftime("%d/%m/%Y %H:%M")
        except (ValueError, AttributeError):
            return created_time

    def _log(
        self,
        *,
        upload_job_id: UUID | None,
        org_id: UUID,
        recipient_id: str,
        channel: str,
        status: str,
        error_message: str | None,
    ) -> None:
        """Insert a notification_log row. Best-effort — a logging
        failure must never tank the dispatch. ``upload_job_id`` is None
        for non-upload callers (e.g. ``notify_new_lead``) — the column is
        nullable; NEVER stringify a None into the literal ``"None"``."""
        try:
            now = datetime.now(timezone.utc).isoformat()
            (
                self._admin
                .schema(_SCHEMA)
                .table(_NOTIFICATION_LOG)
                .insert({
                    "org_id": str(org_id),
                    "upload_job_id": (
                        str(upload_job_id) if upload_job_id is not None else None
                    ),
                    "recipient_id": recipient_id,
                    "channel": channel,
                    "status": status,
                    "error_message": error_message,
                    "sent_at": now if status == "sent" else None,
                })
                .execute()
            )
        except Exception:
            logger.exception(
                "notification_log insert failed for "
                "(upload_job_id=%s, recipient_id=%s, channel=%s)",
                upload_job_id, recipient_id, channel,
            )


# ─── construction ───────────────────────────────────────────────────────────
#: The SMTP channel-credential attributes every caller has to forward.
_CHANNEL_ATTRS = (
    "smtp_host",
    "smtp_port",
    "smtp_user",
    "smtp_password",
)


def build_notification_service(
    admin_supabase: Any, source: Any = None, **overrides: Any
) -> NotificationService:
    """Construct a :class:`NotificationService` from a credential source.

    Formalized at N=3 per the recurrence rule: the YouTube upload router
    passed an org-scoped ``cfg``, ``whatsapp_intake_service`` passed the
    global ``settings``, and the Meta leadgen receiver was about to become
    the third hand-rolled copy of the same seven-keyword call. All three
    sources expose the same attribute names, which is precisely why the
    duplication was invisible — and why a new channel credential would have
    had to be threaded through every call site by hand.

    ``source`` defaults to the global ``settings``; pass an org-scoped config
    object to keep per-org credentials. ``overrides`` forwards the DI seams
    (``email_service_factory`` / ``whatsapp_client_factory``) untouched.
    """
    if source is None:
        from app.config import settings as source  # noqa: PLC0415

    creds = {name: getattr(source, name) for name in _CHANNEL_ATTRS}
    return NotificationService(admin_supabase=admin_supabase, **creds, **overrides)
