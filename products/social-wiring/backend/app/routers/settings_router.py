"""Settings router — UI-side configuration surface (non-YouTube).

Three tabs back this router:
  - Notifications (recipient CRUD)
  - API Keys (read-only health status across every integration)
  - Live integration smoke checks (Vista / Email / WAHA)

NOTE — the YouTube tab + OAuth callback router moved to
``app.modules.youtube.routers.settings`` in Phase 8 alongside the rest
of the YouTube footprint. The split is at the router level only — the
URL surface is unchanged: ``/api/settings/youtube/*`` paths still resolve
because the youtube module mounts its own ``router`` at the same
``/api/settings`` prefix. The ``KeysStatus`` shape stays here (it
enumerates secrets across YouTube + every other integration — a
cross-domain concern, not a YouTube-domain one).

Auth pattern: ``Depends(get_current_user_org)`` returning
``(user, token, raw_org_id)``. The user-scoped Supabase client is then
built via ``get_user_client(token)`` inside the route body — the seed's
``Depends(get_user_client)`` shape doesn't chain because its positional
``token`` arg becomes a required query parameter. See
``KB § PATTERNS/backend.md § Auth — canonical pattern``.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4

import anyio.to_thread
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import Field, field_validator

from noctusai_lib.api import StrictHttpModel
from noctusai_lib.api.auth.session import require_org_admin_for
from noctusai_lib.integrations.documents.cnpj import is_valid as cnpj_valido
from noctusai_lib.integrations.documents.cpf import is_valid as cpf_valido
from noctusai_lib.integrations.llm import llm_usage_context, record_usage
from noctusai_lib.integrations.llm.credit_probe import QUOTA_MARKERS
from noctusai_lib.integrations.whatsapp import chat_id_for_phone, get_whatsapp_client
from noctusai_lib.primitives.exceptions import AppException
from noctusai_lib.primitives.phone import normalize_phone

from app.config import SocialWiringSettings, settings
from app.dependencies import (
    coerce_org_uuid,
    get_admin_client,
    get_core_client,
    get_current_user,
    get_current_user_org,
    get_scoped_admin_client,
    get_settings,
    get_social_wiring_client,
    get_user_client,
)
from app.schemas.settings import (
    ApiKeyOptionOut,
    ApiKeyStatus,
    ApiKeyTestResult,
    ApiKeyUpdate,
    ApiKeysStatus,
    ClientesInactivityConfigStatus,
    DocumentoRetencaoLista,
    DocumentoRetencaoPolitica,
    DocumentoRetencaoUpdate,
    ClientesInactivityConfigUpdate,
    EmailTestRequest,
    EmailTestResult,
    InstagramAppConfigStatus,
    InstagramAppConfigUpdate,
    KeyHealth,
    KeyStatusEntry,
    KeysStatus,
    MetaAppConfigStatus,
    MetaAppConfigUpdate,
    RecipientCreate,
    RecipientOut,
    RecipientUpdate,
    VistaStatus,
    WahaStatus,
    WahaTestRequest,
    WahaTestResult,
)
from app.schemas.whatsapp import WAHASessionInfo, extract_waha_message_id
from app.services.app_config_store import (
    INSTAGRAM_APP_ID_KEY,
    INSTAGRAM_APP_SECRET_KEY,
    META_APP_ID_KEY,
    META_APP_SECRET_KEY,
    build_app_config_store,
    resolve_instagram_app_creds,
    resolve_meta_app_creds,
)
from app.services import clientes_inactivity_service, documento_retencao, table_reads
from app.services import imobiliarias_service as imobiliarias_svc
from app.services.chatbot_service import append_memory as _append_chat_memory
from noctusai_lib.integrations.vista import (
    VistaError as CRMServiceError,
    VistaNotConfigured as CRMNotConfigured,
)
from app.services import vista_credenciais
from noctusai_lib.config.credentials import is_llm_platform_managed_setting, org_may_use_own_llm_keys
from app.services.api_keys_store import (
    API_KEY_SPECS,
    MANAGED_API_KEYS,
    ApiKeySpec,
    build_api_key_store,
    delete_api_key,
    get_spec as get_api_key_spec,
    mask_value as mask_api_key_value,
    put_api_key,
    resolve_api_key_detail,
)
from app.services.credential_vault import EncryptionNotConfigured
from app.services.email_service import EmailNotConfigured, EmailService, EmailServiceError
from app.services.message_store import DuplicateMessage, MessageStore
from app.services.waha_response_registry import record_waha_sample

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/settings", tags=["settings"])


# ─── Notifications tab — recipients ────────────────────────────────────
_RECIPIENTS_TABLE = "notification_recipients"


@router.get("/recipients", response_model=list[RecipientOut])
def list_recipients(
    auth: tuple = Depends(get_current_user_org),
) -> list[RecipientOut]:
    _user, token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    supabase = get_user_client(token)
    response = (
        supabase
        .schema("social_wiring")
        .table(_RECIPIENTS_TABLE)
        .select("*")
        .eq("org_id", str(org_id))
        .order("created_at", desc=False)
        .execute()
    )
    return [RecipientOut(**row) for row in (response.data or [])]


@router.post(
    "/recipients",
    response_model=RecipientOut,
    status_code=status.HTTP_201_CREATED,
)
def create_recipient(
    payload: RecipientCreate,
    auth: tuple = Depends(get_current_user_org),
) -> RecipientOut:
    _user, token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    supabase = get_user_client(token)
    response = (
        supabase
        .schema("social_wiring")
        .table(_RECIPIENTS_TABLE)
        .insert({
            "org_id": str(org_id),
            "name": payload.name,
            "email": payload.email,
            "whatsapp_number": payload.whatsapp_number,
            "is_active": payload.is_active,
            # NULL = org-wide fallback tier (migration 045). Not defaulted to
            # a client: an unattributed recipient hearing everything is the
            # safe failure, an unrelated client's contacts hearing another
            # client's lead PII is not.
            "marca_id": payload.marca_id,
        })
        .execute()
    )
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="recipient insert returned no rows",
        )
    return RecipientOut(**response.data[0])


@router.put("/recipients/{recipient_id}", response_model=RecipientOut)
def update_recipient(
    recipient_id: UUID,
    payload: RecipientUpdate,
    auth: tuple = Depends(get_current_user_org),
) -> RecipientOut:
    _user, token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    supabase = get_user_client(token)
    update_payload = {
        k: v
        for k, v in payload.model_dump(mode="json", exclude_none=True).items()
    }
    # `marca_id` needs the explicit-null distinction the shared exclude_none
    # path erases: sending `null` must CLEAR the scope back to org-wide, while
    # omitting the key leaves it alone. `model_fields_set` is what tells those
    # two apart.
    if "marca_id" in payload.model_fields_set:
        update_payload["marca_id"] = payload.marca_id
    if not update_payload:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="no fields to update",
        )
    update_payload["updated_at"] = datetime.now(timezone.utc).isoformat()

    response = (
        supabase
        .schema("social_wiring")
        .table(_RECIPIENTS_TABLE)
        .update(update_payload)
        .eq("id", str(recipient_id))
        .eq("org_id", str(org_id))
        .execute()
    )
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="recipient not found",
        )
    return RecipientOut(**response.data[0])


@router.delete(
    "/recipients/{recipient_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
)
def delete_recipient(
    recipient_id: UUID,
    auth: tuple = Depends(get_current_user_org),
) -> None:
    _user, token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    supabase = get_user_client(token)
    response = (
        supabase
        .schema("social_wiring")
        .table(_RECIPIENTS_TABLE)
        .delete()
        .eq("id", str(recipient_id))
        .eq("org_id", str(org_id))
        .execute()
    )
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="recipient not found",
        )


# ─── API Keys tab — health check ───────────────────────────────────────
def _entry(value: str | None, label: str, description: str) -> KeyStatusEntry:
    return KeyStatusEntry(
        label=label,
        health="configured" if (value or "") else "missing",
        description=description,
    )


@router.get("/keys/status", response_model=KeysStatus)
def get_keys_status(
    _user=Depends(get_current_user),  # auth-gate the endpoint; the values matter for tenants too
cfg: SocialWiringSettings = Depends(get_settings)) -> KeysStatus:
    """Show the operator which secrets are wired vs absent — never echoes
    the actual values back. The UI uses this to render configured /
    missing badges and prompt the user to fix .env when red."""
    return KeysStatus(
        youtube_client_id=_entry(
            cfg.youtube_client_id, "YouTube Client ID",
            "Required for OAuth — issued by Google Cloud Console.",
        ),
        youtube_client_secret=_entry(
            cfg.youtube_client_secret, "YouTube Client Secret",
            "Pairs with the Client ID. Keep secret.",
        ),
        youtube_redirect_uri=_entry(
            cfg.youtube_redirect_uri, "YouTube Redirect URI",
            "Must match the OAuth-client redirect URI EXACTLY.",
        ),
        frontend_base_url=_entry(
            cfg.frontend_base_url, "Frontend Base URL",
            "Where OAuth should return the operator after Google callback.",
        ),
        openai_api_key=_entry(
            cfg.openai_api_key, "OpenAI API Key",
            "Required for the WhatsApp chatbot reasoning and tool orchestration layer.",
        ),
        openai_chat_model=_entry(
            cfg.openai_chat_model, "OpenAI Chat Model",
            "Model used by the WhatsApp chatbot orchestration loop.",
        ),
        encryption_key=_entry(
            cfg.encryption_key, "Encryption Key",
            "Fernet key used to encrypt refresh tokens at rest.",
        ),
        smtp_user=_entry(
            cfg.smtp_user, "SMTP User",
            "Email address used as the From: header for notifications.",
        ),
        smtp_password=_entry(
            cfg.smtp_password, "SMTP Password",
            "Gmail App Password (not the account password).",
        ),
        waha_base_url=_entry(
            cfg.waha_base_url, "WAHA Base URL",
            "WAHA server base URL, used ONLY to provision a new connection; sends use the org's own connection row.",
        ),
        waha_api_key=_entry(
            cfg.waha_api_key, "WAHA API Key",
            "WAHA key used ONLY to provision a new connection; sends use the org's own connection row.",
        ),
        waha_dashboard_url=_entry(
            cfg.waha_dashboard_url, "WAHA Dashboard URL",
            "Human/browser URL for the local WAHA dashboard.",
        ),
        waha_webhook_url=_entry(
            cfg.waha_webhook_url, "WAHA Webhook URL",
            "Public URL WAHA should call for inbound message webhooks.",
        ),
        waha_webhook_hmac_secret=_entry(
            cfg.waha_webhook_hmac_secret, "WAHA Webhook Secret",
            "Optional shared secret for webhook hardening. Empty in local dev is allowed.",
        ),
        database_backend=_entry(
            cfg.database_backend, "Database Backend",
            "sqlite for local development, supabase for production.",
        ),
        supabase_url=_entry(
            cfg.supabase_url, "Supabase URL",
            "Project URL. Only required when DATABASE_BACKEND=supabase.",
        ),
        supabase_service_role_key=_entry(
            cfg.supabase_service_role_key, "Supabase Service Role Key",
            "Used for service-side writes when DATABASE_BACKEND=supabase.",
        ),
    )


@router.get("/vista/status", response_model=VistaStatus)
async def get_vista_status(
    product_code: str = Query(default="ONE5555", min_length=6, max_length=9),
    auth=Depends(get_current_user_org),
) -> VistaStatus:
    """Live Vista smoke check of THIS org's stored credential, using a property code.

    Returns a sanitized property summary only. It never echoes the Vista key.
    """
    try:
        crm = vista_credenciais.adapter_da_org(coerce_org_uuid(auth[2]))
    except CRMNotConfigured as exc:
        return VistaStatus(
            configured=False,
            ok=False,
            product_code=product_code.upper(),
            error=str(exc),
        )

    code = product_code.upper()
    try:
        prop = await crm.get_property(code)
    except CRMServiceError as exc:
        return VistaStatus(
            configured=True,
            ok=False,
            product_code=code,
            error=str(exc),
        )
    if prop is None:
        return VistaStatus(
            configured=True,
            ok=False,
            product_code=code,
            error="Property not found or invalid product code.",
        )
    return VistaStatus(
        configured=True,
        ok=True,
        product_code=prop.product_code,
        title=prop.title,
        address=prop.address,
        price=prop.price,
        bedrooms=prop.bedrooms,
        area_sqm=prop.area_sqm,
    )


@router.post("/email/test", response_model=EmailTestResult)
async def send_email_test(
    payload: EmailTestRequest,
    _user=Depends(get_current_user),
) -> EmailTestResult:
    """Send a real SMTP test email. The default recipient is SMTP_USER."""
    to = str(payload.to or settings.smtp_user)
    try:
        service = EmailService(
            smtp_host=settings.smtp_host,
            smtp_port=settings.smtp_port,
            smtp_user=settings.smtp_user,
            smtp_password=settings.smtp_password,
        )
        await service.send_email(
            to=to,
            subject="[Social Wiring] Teste SMTP",
            text_body=(
                "Teste de envio SMTP do Social Wiring. "
                "Se voce recebeu esta mensagem, Gmail SMTP esta funcional."
            ),
            html_body=(
                "<p>Teste de envio SMTP do <strong>Social Wiring</strong>.</p>"
                "<p>Se voce recebeu esta mensagem, Gmail SMTP esta funcional.</p>"
            ),
        )
    except (EmailNotConfigured, EmailServiceError) as exc:
        return EmailTestResult(ok=False, to=to, error=str(exc))
    return EmailTestResult(ok=True, to=to)


def _linha_do_usuario(raw_org: Any):
    """The caller's org line (julia_linha) -- or the named reason it has none. Returns (linha, motivo)."""
    from app.services.julia_linha import LinhaIndisponivel, linha_da_org  # noqa: PLC0415

    try:
        return linha_da_org(coerce_org_uuid(raw_org), admin_client=get_admin_client()), None
    except LinhaIndisponivel as exc:
        logger.warning("settings/waha: org=%s has no usable WhatsApp line (%s)", exc.org_id, exc.motivo)
        return None, exc.motivo


@router.get("/waha/status", response_model=WahaStatus)
async def get_waha_status(
    auth: tuple = Depends(get_current_user_org),
) -> WahaStatus:
    """Best-effort status of the org's OWN WAHA session (read from its whatsapp_connections row)."""
    _user, _token, raw_org = auth
    linha, motivo = await anyio.to_thread.run_sync(_linha_do_usuario, raw_org)
    if linha is None:
        return WahaStatus(configured=False, ok=False, session="default", error=motivo)
    session_name = linha.session
    headers = {"X-Api-Key": linha.api_key} if linha.api_key else {}
    base_url = linha.base_url.rstrip("/")
    candidates = [
        f"/api/sessions/{session_name}",
        f"/api/sessions/{session_name}/status",
        "/api/sessions",
    ]
    last_error: str | None = None
    # noc-allow: raw-waha-http -- GET-only session status probe over the three fixed candidate paths above; it cannot write
    async with httpx.AsyncClient(base_url=base_url, timeout=10) as client:
        for path in candidates:
            try:
                response = await client.get(path, headers=headers)
            except httpx.HTTPError as exc:
                last_error = str(exc)
                continue
            if response.status_code == 404:
                last_error = f"{path} returned 404"
                continue
            if response.status_code >= 400:
                try:
                    error_payload = response.json()
                except Exception:
                    error_payload = {"text": response.text[:1000]}
                record_waha_sample(
                    source=f"GET {path}",
                    direction="app_to_waha_response",
                    http_status=response.status_code,
                    payload=error_payload,
                    handling_notes=(
                        "Status checks should return ok=false for non-2xx WAHA "
                        "responses without crashing settings diagnostics."
                    ),
                )
                return WahaStatus(
                    configured=True,
                    ok=False,
                    base_url=base_url,
                    session=session_name,
                    error=f"{path} returned HTTP {response.status_code}: {response.text[:200]}",
                )
            data = response.json() if response.content else {}
            record_waha_sample(
                source=f"GET {path}",
                direction="app_to_waha_response",
                http_status=response.status_code,
                payload=data,
                handling_notes=(
                    "Session status may be a session object, a bare status object, "
                    "or a sessions list. Extract status best-effort."
                ),
            )
            session_status = _extract_waha_session_status(data, session_name)
            return WahaStatus(
                configured=True,
                ok=True,
                base_url=base_url,
                session=session_name,
                status=session_status,
            )
    return WahaStatus(
        configured=True,
        ok=False,
        base_url=base_url,
        session=session_name,
        error=last_error or "WAHA status endpoint did not respond.",
    )


@router.post("/waha/test", response_model=WahaTestResult)
async def send_waha_test(
    payload: WahaTestRequest,
    auth: tuple = Depends(get_current_user_org),
) -> WahaTestResult:
    """Send a real WAHA test message to an explicit phone number.

    Side effects (each is its own boundary so partial failures are
    visible in logs but never undo the send):

    1. Persist any (lid → phone) mapping in the WAHA response's
       ``_data.id.remote`` so future inbound LID webhooks resolve to
       the right phone whitelist entry.
    2. Append the outbound text to the chatbot's conversation memory
       under BOTH the phone form and the captured LID form, so the
       agent recalls the message it just sent — same pattern as
       whatsapp-scheduling's ``buffer_service.append_to_memory`` after
       every successful send.
    """
    _user, _token, raw_org = auth
    linha, motivo = await anyio.to_thread.run_sync(_linha_do_usuario, raw_org)
    if linha is None:
        return WahaTestResult(ok=False, phone=payload.phone, error=motivo)
    client = linha.waha_client(get_whatsapp_client)
    try:
        result = await client.send_text(chat_id_for_phone(payload.phone), payload.text)
    except Exception as exc:
        return WahaTestResult(ok=False, phone=payload.phone, error=str(exc))
    record_waha_sample(
        source="POST /api/sendText",
        direction="app_to_waha_response",
        http_status=201,
        payload=result,
        handling_notes=(
            "Treat any 2xx sendText response as success. Extract message id "
            "best-effort from id, key.id, _data.id, or message.id."
        ),
    )

    # Capture lid + persist outbound to memory (best-effort — never block
    # the response on these auxiliary writes).
    try:
        from noctusai_lib.integrations.redis import make_redis_client
        redis_client = make_redis_client(settings.redis_url, decode_responses=True)
        # The WAHA response's `_data.id.remote` is the recipient's LID.
        lid = None
        if isinstance(result, dict):
            data = result.get("_data") or {}
            id_obj = data.get("id") if isinstance(data, dict) else None
            if isinstance(id_obj, dict):
                lid = id_obj.get("remote")
        normalized_phone = payload.phone
        if not normalized_phone.startswith("+"):
            normalized_phone = f"+{normalized_phone}"
        # Append outbound to memory under the phone-form key (so future
        # inbound via the phone path matches) AND under the lid-form
        # key (so future inbound via lid matches the same conversation).
        _append_chat_memory(
            redis_client,
            session_id=normalized_phone,
            direction="outbound",
            text=payload.text,
        )
        if lid:
            _append_chat_memory(
                redis_client,
                session_id=lid,
                direction="outbound",
                text=payload.text,
            )
            redis_client.set(
                f"whatsapp:lid_to_phone:{lid}",
                normalized_phone,
                ex=30 * 24 * 3600,
            )
        # Durable persistence into conversation_messages -- same audit log the webhook handler writes to, in the line's org.
        try:
            store = MessageStore(
                admin_supabase=get_admin_client(),
                org_id=linha.org_id,
            )
            store.record(
                session_id=normalized_phone,
                raw_sender=lid or normalized_phone,
                direction="outbound",
                body=payload.text,
                provider_message_id=extract_waha_message_id(result),
                authorized=True,
                structured_payload={"source": "settings/waha/test"},
            )
        except DuplicateMessage:
            pass
        except Exception:
            logger.exception("waha test: conversation_messages insert failed")
    except Exception:
        logger.exception("waha test: failed to persist outbound/lid mapping")

    return WahaTestResult(
        ok=True,
        phone=payload.phone,
        message_id=extract_waha_message_id(result),
    )


# ─── Meta App config tab (Wave 2 — app-wide, DB-backed + env-fallback) ─
def _require_admin(auth: Any, request: Optional[Request], context: str) -> None:
    """403 unless ``user`` has owner/admin role on their org — the
    TRUSTED ``public.noctus_users`` row, never ``user_metadata``.

    🔴 2026-09-2x: this used to read ``user_metadata.org_role``/``role``
    directly — a user can rewrite their OWN metadata via
    ``auth.updateUser({data})`` and self-promote (the exact spoof class
    ``products/core/backend/app/routers/admin_llm_usage.py`` documents;
    also the class ``clientes_router._is_org_admin`` had, fixed the same
    dispatch). Now delegates to
    ``noctusai_lib.api.auth.session.require_org_admin_role`` — the N=3
    shared trusted-DB predicate (was ALSO
    ``noctusai_seed.auth_router._require_org_admin``'s own hand-rolled
    trusted-DB read; all three now share ONE implementation) —
    module-local + underscore-prefixed still, so callers below don't
    change shape.
    """
    # B3: decided IN the request's selected org (auth tuple org_id), not the caller's home org.
    require_org_admin_for(get_core_client(), auth, request, context)


def get_app_config_store_dep():
    """DI seam: the real app-config store, mapping a missing/malformed
    ``ENCRYPTION_KEY`` to a 503 config-gap. Used by the WRITE endpoint —
    persisting is meaningless without a usable Fernet key. Tests override
    via ``app.dependency_overrides[get_app_config_store_dep]`` with a
    ``FakeAppConfigStore``. Per KB § PATTERNS/backend/di-test-seam.md
    (Class-B, service DI)."""
    try:
        return build_app_config_store()
    except EncryptionNotConfigured as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


def get_app_config_store_optional_dep():
    """Same store, but returns ``None`` instead of raising when
    ``ENCRYPTION_KEY`` is missing/malformed. Used by the READ-ONLY status
    path (+ ``_meta_app_status``'s ``resolve_meta_app_creds`` call) —
    an unconfigured Fernet key is a valid state there (env-only
    resolution), unlike the write endpoint above."""
    try:
        return build_app_config_store()
    except EncryptionNotConfigured:
        return None


def _meta_app_status(cfg: SocialWiringSettings, store=None) -> MetaAppConfigStatus:
    """Build the status response from the current DB-or-env resolution.

    Never touches the secret value beyond a boolean/masked-id check —
    safe to call from both the write endpoint's response and the
    read-only status endpoint. ``cfg`` is the injected
    ``Depends(get_settings)`` value (never the module singleton
    directly) and ``store`` the injected app-config store (or ``None``)
    so tests can override BOTH halves of the resolution via the existing
    DI seams above."""
    app_id, app_secret = resolve_meta_app_creds(settings=cfg, store=store)
    app_id_masked = None
    if app_id:
        app_id_masked = app_id if len(app_id) <= 4 else f"...{app_id[-4:]}"
    return MetaAppConfigStatus(
        app_id_configured=bool(app_id),
        app_secret_configured=bool(app_secret),
        app_id_masked=app_id_masked,
    )


@router.put("/meta-app", response_model=MetaAppConfigStatus)
def update_meta_app_config(
    payload: MetaAppConfigUpdate,
    auth: tuple = Depends(get_current_user_org),
    cfg: SocialWiringSettings = Depends(get_settings),
    store=Depends(get_app_config_store_dep),
    request: Request = None,
) -> MetaAppConfigStatus:
    """Admin-gated write for the Meta App ID / App Secret pair.

    Persists into ``social_wiring.app_integration_config`` (migration
    022) via the seed ``AppConfigStore`` — encrypted at rest, DB value
    wins over the ``META_APP_ID`` / ``META_APP_SECRET`` env fallback.
    ``app_secret`` is write-only and only overwritten when the caller
    supplies a non-blank value (never echoed back in the response).
    """
    user, _token, _raw_org = auth
    _require_admin(auth, request, "Meta App config")

    if payload.app_id is None and not payload.app_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="provide at least one of app_id / app_secret",
        )

    if payload.app_id is not None:
        store.put(META_APP_ID_KEY, payload.app_id.strip())
    if payload.app_secret:  # blank/omitted never overwrites — write-only, opt-in
        store.put(META_APP_SECRET_KEY, payload.app_secret)

    return _meta_app_status(cfg, store=store)


@router.get("/meta-app/status", response_model=MetaAppConfigStatus)
def get_meta_app_config_status(
    _auth: tuple = Depends(get_current_user_org),
    cfg: SocialWiringSettings = Depends(get_settings),
    store=Depends(get_app_config_store_optional_dep),
) -> MetaAppConfigStatus:
    """Which half of the Meta App credential pair is configured (DB or
    env) — never the secret itself."""
    return _meta_app_status(cfg, store=store)


# ─── Instagram App config tab (byte-for-byte mirror of the Meta App tab
# above, keyed on the Instagram Business Login app credential pair) ─────
def _instagram_app_status(cfg: SocialWiringSettings, store=None) -> InstagramAppConfigStatus:
    """Build the status response from the current DB-or-env resolution.

    Mirrors ``_meta_app_status`` exactly (see its docstring), resolving
    via :func:`resolve_instagram_app_creds` instead."""
    app_id, app_secret = resolve_instagram_app_creds(settings=cfg, store=store)
    app_id_masked = None
    if app_id:
        app_id_masked = app_id if len(app_id) <= 4 else f"...{app_id[-4:]}"
    return InstagramAppConfigStatus(
        app_id_configured=bool(app_id),
        app_secret_configured=bool(app_secret),
        app_id_masked=app_id_masked,
    )


@router.put("/instagram-app", response_model=InstagramAppConfigStatus)
def update_instagram_app_config(
    payload: InstagramAppConfigUpdate,
    auth: tuple = Depends(get_current_user_org),
    cfg: SocialWiringSettings = Depends(get_settings),
    store=Depends(get_app_config_store_dep),
    request: Request = None,
) -> InstagramAppConfigStatus:
    """Admin-gated write for the Instagram App ID / App Secret pair.

    Persists into ``social_wiring.app_integration_config`` (migration
    022) via the seed ``AppConfigStore`` — encrypted at rest, DB value
    wins over the ``INSTAGRAM_APP_ID`` / ``INSTAGRAM_APP_SECRET`` env
    fallback. ``app_secret`` is write-only and only overwritten when the
    caller supplies a non-blank value (never echoed back in the
    response).
    """
    user, _token, _raw_org = auth
    _require_admin(auth, request, "Instagram App config")

    if payload.app_id is None and not payload.app_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="provide at least one of app_id / app_secret",
        )

    if payload.app_id is not None:
        store.put(INSTAGRAM_APP_ID_KEY, payload.app_id.strip())
    if payload.app_secret:  # blank/omitted never overwrites — write-only, opt-in
        store.put(INSTAGRAM_APP_SECRET_KEY, payload.app_secret)

    return _instagram_app_status(cfg, store=store)


@router.get("/instagram-app/status", response_model=InstagramAppConfigStatus)
def get_instagram_app_config_status(
    _auth: tuple = Depends(get_current_user_org),
    cfg: SocialWiringSettings = Depends(get_settings),
    store=Depends(get_app_config_store_optional_dep),
) -> InstagramAppConfigStatus:
    """Which half of the Instagram App credential pair is configured
    (DB or env) — never the secret itself."""
    return _instagram_app_status(cfg, store=store)


def _extract_waha_session_status(payload, session_name: str) -> str | None:
    if isinstance(payload, dict):
        try:
            return WAHASessionInfo.model_validate(payload).status
        except Exception:
            pass
        if "status" in payload:
            return str(payload["status"])
        if "state" in payload:
            return str(payload["state"])
        if payload.get("name") == session_name:
            return str(payload.get("status") or payload.get("state") or "present")
    if isinstance(payload, list):
        for item in payload:
            if isinstance(item, dict):
                try:
                    session = WAHASessionInfo.model_validate(item)
                    if session.name == session_name:
                        return session.status or "present"
                except Exception:
                    if item.get("name") == session_name:
                        return str(item.get("status") or item.get("state") or "present")
        return "listed" if payload else "empty"
    return None


# ─── clientes inactivity threshold tab (D16, roadmap lead-card-hub-2026-08)
#
# Config is admin-gated (mirrors the Meta App tab's `_require_admin` on the
# write side; the read side is open to any authenticated org member — same
# split `get_meta_app_config_status` uses) and persisted per-org in
# `social_wiring.clientes_inactivity_config` (migration `058`), NOT in the
# app-wide encrypted `app_integration_config` store the Meta/Instagram App
# tabs above use — that store is documented, in its own migration header
# AND in `noctusai_lib.security.app_config`'s module docstring, as one row
# per config KEY for the WHOLE deployment, never per-org. This threshold
# genuinely varies per tenant (D16), so it gets its own tiny org_id-keyed
# table instead of a namespaced key jammed into a store that says, in
# writing, that it does not do that. See
# `app/services/clientes_inactivity_service.py`'s module docstring for the
# full reasoning + the unconfigured-vs-disabled (0) state split.


@router.get("/clientes-inactivity", response_model=ClientesInactivityConfigStatus)
def get_clientes_inactivity_config(
    auth: tuple = Depends(get_current_user_org),
    cfg: SocialWiringSettings = Depends(get_settings),
) -> ClientesInactivityConfigStatus:
    """Current effective threshold for this org — the sweep's own default
    fallback when unconfigured, or the org's own stored value."""
    _user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    client = get_scoped_admin_client("social_wiring")
    resolved = clientes_inactivity_service.get_threshold_config(
        client, org_id, default_days=cfg.clientes_inactivity_threshold_days_default
    )
    return ClientesInactivityConfigStatus(
        threshold_days=resolved["threshold_days"],
        configured=resolved["configured"],
        default_threshold_days=cfg.clientes_inactivity_threshold_days_default,
    )


@router.put("/clientes-inactivity", response_model=ClientesInactivityConfigStatus)
def update_clientes_inactivity_config(
    payload: ClientesInactivityConfigUpdate,
    auth: tuple = Depends(get_current_user_org),
    cfg: SocialWiringSettings = Depends(get_settings),
    request: Request = None,
) -> ClientesInactivityConfigStatus:
    """Admin-gated write for the org's inactivity threshold.
    `threshold_days=0` explicitly disables the sweep for this org — a
    valid, intentional value, not an error (see `ClientesInactivityConfigUpdate`'s
    docstring)."""
    user, _token, raw_org = auth
    _require_admin(auth, request, "Clientes inactivity threshold")
    org_id = coerce_org_uuid(raw_org)
    client = get_scoped_admin_client("social_wiring")
    clientes_inactivity_service.set_threshold_days(client, org_id, payload.threshold_days)
    return ClientesInactivityConfigStatus(
        threshold_days=payload.threshold_days,
        configured=True,
        default_threshold_days=cfg.clientes_inactivity_threshold_days_default,
    )


# ─── document retention policy tab (migration 079)
#
# Same read-open / write-admin-gated split every other org-scoped config on
# this router uses. The read is open because a corretor should be able to see
# how long the agency keeps a buyer's income tax return — that is the kind of
# fact LGPD art. 9 says a data subject can ask about, and an answer nobody in
# the office can look up is not an answer.
#
# 🔴 The write is admin-gated AND the table has no authenticated write policy
# (079). Two independent gates on purpose: shortening a retention period
# DELETES FILES on the next sweep, so a leaked non-admin token must not be one
# missing decorator away from erasing a deal's paperwork.


@router.get("/documento-retencao", response_model=DocumentoRetencaoLista)
def get_documento_retencao(
    auth: tuple = Depends(get_current_user_org),
) -> DocumentoRetencaoLista:
    """Every document type's effective retention for this org."""
    _user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    client = get_scoped_admin_client("social_wiring")
    items = [
        DocumentoRetencaoPolitica(**p)
        for p in documento_retencao.politicas(client, org_id)
    ]
    return DocumentoRetencaoLista(items=items, total=len(items))


@router.put("/documento-retencao", response_model=DocumentoRetencaoLista)
def update_documento_retencao(
    payload: DocumentoRetencaoUpdate,
    auth: tuple = Depends(get_current_user_org),
    request: Request = None,
) -> DocumentoRetencaoLista:
    """Admin-gated override for one document type.

    Returns the WHOLE list rather than the single changed row: the screen
    renders every type together and a partial response would leave it
    reconciling by hand — which is where an optimistic-update bug lives.
    """
    user, _token, raw_org = auth
    _require_admin(auth, request, "Retenção de documentos")
    org_id = coerce_org_uuid(raw_org)
    client = get_scoped_admin_client("social_wiring")
    documento_retencao.definir(
        client,
        org_id,
        payload.superficie,
        payload.tipo_documento,
        payload.retencao_dias,
        # Same accessor the card's document routes use — the seed's user
        # object exposes `id`, and attributing the change matters here: a
        # shortened retention is a deletion decision.
        usuario_id=getattr(user, "id", None),
        motivo=payload.motivo,
    )
    items = [
        DocumentoRetencaoPolitica(**p)
        for p in documento_retencao.politicas(client, org_id)
    ]
    return DocumentoRetencaoLista(items=items, total=len(items))


@router.delete("/documento-retencao", response_model=DocumentoRetencaoLista)
def reset_documento_retencao(
    superficie: str = Query(...),
    tipo_documento: str = Query(...),
    auth: tuple = Depends(get_current_user_org),
    request: Request = None,
) -> DocumentoRetencaoLista:
    """Admin-gated restore of the platform default for one type."""
    user, _token, raw_org = auth
    _require_admin(auth, request, "Retenção de documentos")
    org_id = coerce_org_uuid(raw_org)
    client = get_scoped_admin_client("social_wiring")
    documento_retencao.restaurar(client, org_id, superficie, tipo_documento)
    items = [
        DocumentoRetencaoPolitica(**p)
        for p in documento_retencao.politicas(client, org_id)
    ]
    return DocumentoRetencaoLista(items=items, total=len(items))


# Re-export both routers — main.py registers them via routers=[...].
__all__ = ["router"]


# ─── API keys tab — operator-settable, encrypted, per-org ──────────────
# Additive to the read-only `/keys/status` health view above: those are
# the DEPLOYMENT's .env values; these three are set by the operator in
# the UI, Fernet-encrypted into `social_wiring.credentials`, and read
# back by the certidões / matrículas workflows through
# `api_keys_store.resolve_api_key`.
#
# Same idiom as the Meta / Instagram app-config pair: admin-gated write,
# write-only secret (never echoed), masked "currently set" hint, and a
# read path that survives a missing ENCRYPTION_KEY because the platform
# tier can still answer.
def get_api_key_store_dep():
    """DI seam for the WRITE paths — maps a missing/malformed
    ``ENCRYPTION_KEY`` to a 503 config-gap rather than persisting
    plaintext. Tests override with a ``FakeCredentialStore``."""
    try:
        return build_api_key_store()
    except EncryptionNotConfigured as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc


def get_api_key_store_optional_dep():
    """Same store for the READ paths, ``None`` instead of raising when
    ``ENCRYPTION_KEY`` is missing/malformed — an unconfigured Fernet key
    is a valid state there (platform-tier-only resolution)."""
    try:
        return build_api_key_store()
    except EncryptionNotConfigured:
        return None


def _api_key_spec_or_404(key: str) -> ApiKeySpec:
    spec = get_api_key_spec(key)
    if spec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"'{key}' não é uma chave gerenciável. "
                f"Disponíveis: {', '.join(MANAGED_API_KEYS)}."
            ),
        )
    return spec


def _recusar_se_gerenciada(spec: ApiKeySpec) -> None:
    """Julia-line D5: a platform-managed key (`agents`) is delivered, never pasted or removed here."""
    if spec.read_only:
        raise AppException(
            "gerenciada_pela_plataforma",
            "Esta chave é gerenciada pela plataforma e não pode ser alterada aqui.",
            status_code=status.HTTP_409_CONFLICT,
        )


def _recusar_chave_llm_de_cliente(spec: ApiKeySpec, org_id) -> None:
    """Owner decision 2026-12-11: AI runs on NoctusAI's key. LLM vendor keys and `llm_*_provider` are written
    only by platform orgs (seed rule `is_llm_platform_managed_setting`); a client org gets 403."""
    if is_llm_platform_managed_setting(spec.name) and not org_may_use_own_llm_keys(str(org_id)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A IA roda na chave da plataforma NoctusAI; esta configuração não pode ser alterada pela organização.",
        )


def _api_key_status(spec: ApiKeySpec, org_id, store) -> ApiKeyStatus:
    """Resolve one key and project it onto the wire shape — value out,
    only a masked hint in."""
    resolution = resolve_api_key_detail(spec.name, str(org_id), store=store)
    return ApiKeyStatus(
        key=spec.name,
        label=spec.label,
        description=spec.description,
        is_secret=spec.is_secret,
        testable=spec.testable,
        input_type=spec.input_type,
        placeholder=spec.placeholder,
        configured=resolution.configured,
        read_only=spec.read_only,
        options=[
            ApiKeyOptionOut(
                value=option.value,
                label=option.label,
                description=option.description,
            )
            for option in spec.options
        ],
        default=spec.default,
        hint=mask_api_key_value(resolution.value, spec),
        source=resolution.source,
        updated_at=resolution.updated_at,
    )


@router.get("/api-keys", response_model=ApiKeysStatus)
def list_api_keys(
    auth: tuple = Depends(get_current_user_org),
    store=Depends(get_api_key_store_optional_dep),
) -> ApiKeysStatus:
    """Which managed keys this org has, and from WHERE.

    Read is open to any authenticated org member (same split every other
    org config on this router uses — only the write is admin-gated).
    Never returns a secret: `hint` is a last-4 tail for secrets, the
    plain value only for the non-secret e-mail field.
    """
    _user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    items = [_api_key_status(spec, org_id, store) for spec in API_KEY_SPECS]
    return ApiKeysStatus(items=items, total=len(items))


@router.put("/api-keys/{key}", response_model=ApiKeyStatus)
def update_api_key(
    key: str,
    payload: ApiKeyUpdate,
    auth: tuple = Depends(get_current_user_org),
    store=Depends(get_api_key_store_dep),
    request: Request = None,
) -> ApiKeyStatus:
    """Admin-gated write. Encrypts + upserts into
    ``social_wiring.credentials`` under provider ``api_key:<key>``.

    Write-only: the response is the recomputed status, never the value.
    A blank value is a 422 from the schema rather than a silent delete.
    """
    user, _token, raw_org = auth
    _require_admin(auth, request, "Chaves de API")
    spec = _api_key_spec_or_404(key)
    _recusar_se_gerenciada(spec)
    org_id = coerce_org_uuid(raw_org)
    _recusar_chave_llm_de_cliente(spec, org_id)

    value = payload.value.strip()
    if not value:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Informe um valor. Para limpar a chave, use remover.",
        )
    # A CHOICE setting is validated HERE, not only in the UI. The stored
    # value is handed to `make_document_transcriber(provider=...)`; an
    # unroutable one would surface much later as "no credential resolved",
    # which reads like a missing key rather than a bad setting.
    if spec.options and value not in spec.allowed_values:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"'{value}' não é uma opção válida para {spec.label}. "
                f"Use uma de: {', '.join(spec.allowed_values)}."
            ),
        )
    put_api_key(store, str(org_id), spec.name, value)
    logger.info(
        "api_keys: %s updated for org %s by %s",
        spec.name,
        org_id,
        getattr(user, "id", "unknown"),
    )
    return _api_key_status(spec, org_id, store)


@router.delete("/api-keys/{key}", response_model=ApiKeyStatus)
def remove_api_key(
    key: str,
    auth: tuple = Depends(get_current_user_org),
    store=Depends(get_api_key_store_dep),
    request: Request = None,
) -> ApiKeyStatus:
    """Admin-gated removal of this org's LOCAL override.

    Returns the RE-RESOLVED status on purpose: the platform / env tier
    may still answer, and a response that just said "removed" would tell
    the operator the key is gone when it is still live. `configured` +
    `source` in the body are what the UI says out loud.
    """
    user, _token, raw_org = auth
    _require_admin(auth, request, "Chaves de API")
    spec = _api_key_spec_or_404(key)
    _recusar_se_gerenciada(spec)
    org_id = coerce_org_uuid(raw_org)

    removed = delete_api_key(store, str(org_id), spec.name)
    logger.info(
        "api_keys: %s local override %s for org %s",
        spec.name,
        "removed" if removed else "was already absent",
        org_id,
    )
    return _api_key_status(spec, org_id, store)


async def _registrar_uso_do_teste(
    resp: httpx.Response, *, provider: str, model: str, operation: str,
    tokens_in: str, tokens_out: str, spec_name: str,
) -> None:
    """The "Testar" button is a paid call: record it in the central AI-usage
    ledger (process ``settings.api_key_test``). Only a 2xx is billed; the
    token counts are the vendor's own ``usage`` block (None when it sends none —
    an embedding probe — never a guess). Never raises."""
    if not 200 <= resp.status_code < 300:
        return
    try:
        usage = (resp.json() or {}).get("usage") or {}
    except Exception:  # noqa: BLE001 — a non-JSON 2xx still cost a call
        usage = {}
    pt, ct = usage.get(tokens_in), usage.get(tokens_out)
    with llm_usage_context(feature="settings.api_key_test", purpose=spec_name):
        await record_usage(
            provider=provider, model=model, operation=operation,
            prompt_tokens=pt, completion_tokens=ct,
            total_tokens=(pt or 0) + (ct or 0) if (pt is not None or ct is not None) else None,
        )


async def _test_openai_key(value: str) -> ApiKeyTestResult:
    """Probe an OpenAI key with a one-token chat completion.

    Ported from `erp-imobiliario`'s `_test_openai`, with ONE deliberate
    difference: it calls the API directly with the value we just
    resolved, instead of going through `noctusai_lib.integrations.llm`.
    The seed wrapper resolves its own key via the product's
    `LLMConfig.key_provider`, which today is the seed default
    (`resolve_credential` alone) — so it would probe a DIFFERENT key
    than the one the operator just saved here, and report a green test
    for a key that is not the one under test. Chat-completions rather
    than `/v1/models` because some scoped keys pass the latter and still
    cannot run inference (the reason ERP moved off it).
    """
    try:
        async with httpx.AsyncClient() as http:
            resp = await http.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {value}"},
                json={
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": "ping"}],
                    "max_tokens": 1,
                },
                timeout=20.0,
            )
    except Exception as exc:  # noqa: BLE001 — surfaced to the operator verbatim
        logger.warning("api_keys: OpenAI probe failed to connect (%s)", exc)
        return ApiKeyTestResult(
            key="openai_api_key", success=False, message=f"Erro de conexão: {exc}"
        )
    await _registrar_uso_do_teste(
        resp, provider="openai", model="gpt-4o-mini", operation="chat",
        tokens_in="prompt_tokens", tokens_out="completion_tokens", spec_name="openai_api_key",
    )
    if resp.status_code == 401:
        return ApiKeyTestResult(
            key="openai_api_key",
            success=False,
            message="API Key inválida ou expirada.",
        )
    if resp.status_code == 429:
        # 429 is TWO different problems wearing one status code, and they take
        # opposite actions: "out of credit" (retrying never helps — someone has
        # to pay a bill) vs "too many requests just now" (waiting is the whole
        # fix). Reporting the raw status made the first look like the second —
        # seen in prod 2026-09-03, where "Erro inesperado: HTTP 429" gave the
        # operator no reason to check billing.
        body = (resp.text or "").lower()
        # `QUOTA_MARKERS` is the seed's single canonical marker list
        # (`noctusai_lib.integrations.llm.credit_probe`) — this used to be a
        # locally hand-maintained copy of the same 4 OpenAI-relevant strings
        # (DRY N≥3: also duplicated in `documents/transcription.py` and the
        # canonical helper itself). The 2 Anthropic-only phrases it also
        # carries cannot appear in an OpenAI response body.
        if any(s in body for s in QUOTA_MARKERS):
            return ApiKeyTestResult(
                key="openai_api_key",
                success=False,
                message=(
                    "Sem créditos na conta OpenAI. A chave é válida, mas a conta "
                    "não tem saldo — adicione créditos em "
                    "platform.openai.com/settings/organization/billing. Sem isso, "
                    "matrículas digitalizadas e a análise de certidões por IA "
                    "não funcionam (PDFs com camada de texto continuam OK)."
                ),
            )
        return ApiKeyTestResult(
            key="openai_api_key",
            success=False,
            message="Limite de requisições atingido. Aguarde alguns minutos e teste novamente.",
        )
    if resp.status_code >= 400:
        return ApiKeyTestResult(
            key="openai_api_key",
            success=False,
            message=f"Erro inesperado: HTTP {resp.status_code}.",
        )
    return ApiKeyTestResult(
        key="openai_api_key", success=True, message="Conexão com OpenAI bem-sucedida."
    )


async def _test_anthropic_key(value: str) -> ApiKeyTestResult:
    """Probe an Anthropic key with a one-token Messages call.

    Same shape and same reasoning as `_test_openai_key`: call the API
    directly with the value we just resolved rather than through
    `noctusai_lib.integrations.llm`, so the probe tests THE key the
    operator configured here instead of whatever the chain would resolve.

    Anthropic separates the two meanings OpenAI collapses into 429 —
    `authentication_error` (401) for a bad key, and a distinct
    `credit_balance_too_low` / 429 for an unpaid account — but the operator
    needs the same two sentences either way, so they are told apart here
    exactly as they are for OpenAI. `max_tokens` is 1 and the model is the
    cheapest current one: this is a liveness check, not a transcription.
    """
    modelo_de_teste = "claude-haiku-4-5"
    try:
        async with httpx.AsyncClient() as http:
            resp = await http.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": value,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": modelo_de_teste,
                    "max_tokens": 1,
                    "messages": [{"role": "user", "content": "ping"}],
                },
                timeout=20.0,
            )
    except Exception as exc:  # noqa: BLE001 — surfaced to the operator verbatim
        logger.warning("api_keys: Anthropic probe failed to connect (%s)", exc)
        return ApiKeyTestResult(
            key="anthropic_api_key", success=False, message=f"Erro de conexão: {exc}"
        )
    await _registrar_uso_do_teste(
        resp, provider="anthropic", model=modelo_de_teste, operation="chat",
        tokens_in="input_tokens", tokens_out="output_tokens", spec_name="anthropic_api_key",
    )

    corpo = (resp.text or "").lower()
    if resp.status_code == 401:
        return ApiKeyTestResult(
            key="anthropic_api_key",
            success=False,
            message="API Key inválida ou expirada.",
        )
    # `QUOTA_MARKERS` covers `credit_balance_too_low` (the exact phrase this
    # branch used to hand-maintain alone); `"insufficient"`/`"quota"` stay
    # local — a broader, Anthropic-specific catch beyond the canonical set
    # (dropping them would narrow this branch's existing coverage).
    if resp.status_code in (400, 429) and (
        any(s in corpo for s in QUOTA_MARKERS) or "insufficient" in corpo or "quota" in corpo
    ):
        return ApiKeyTestResult(
            key="anthropic_api_key",
            success=False,
            message=(
                "Sem créditos na conta Anthropic. A chave é válida, mas a conta "
                "não tem saldo — adicione créditos em "
                "console.anthropic.com/settings/billing."
            ),
        )
    if resp.status_code == 429:
        return ApiKeyTestResult(
            key="anthropic_api_key",
            success=False,
            message="Limite de requisições atingido. Aguarde alguns minutos e teste novamente.",
        )
    if resp.status_code >= 400:
        return ApiKeyTestResult(
            key="anthropic_api_key",
            success=False,
            message=f"Erro inesperado: HTTP {resp.status_code}.",
        )
    return ApiKeyTestResult(
        key="anthropic_api_key",
        success=True,
        message="Conexão com a Anthropic bem-sucedida.",
    )


async def _test_gemini_key(value: str) -> ApiKeyTestResult:
    """Probe a Gemini key against the EMBEDDINGS endpoint, not chat.

    🔴 DELIBERATELY THE EMBEDDINGS ENDPOINT. This key's primary job here is
    the permutas semantic layer, and a key can be valid for chat while the
    Generative Language API is not enabled on the project — a "success" from
    a chat probe would then be followed by every embedding call failing. The
    probe asks for the SAME model and the SAME 1536-dim truncation the real
    run uses, so a green test means the real path works, not merely that the
    string is well-formed.
    """
    modelo_de_teste = "gemini-embedding-001"
    try:
        async with httpx.AsyncClient() as http:
            resp = await http.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{modelo_de_teste}:embedContent",
                headers={"content-type": "application/json", "x-goog-api-key": value},
                json={
                    "model": f"models/{modelo_de_teste}",
                    "content": {"parts": [{"text": "ping"}]},
                    "outputDimensionality": 1536,
                },
                timeout=20.0,
            )
    except Exception as exc:  # noqa: BLE001 — surfaced to the operator verbatim
        logger.warning("api_keys: Gemini probe failed to connect (%s)", exc)
        return ApiKeyTestResult(
            key="gemini_api_key", success=False, message=f"Erro de conexão: {exc}"
        )
    await _registrar_uso_do_teste(
        resp, provider="gemini", model=modelo_de_teste, operation="embedding",
        tokens_in="promptTokenCount", tokens_out="_", spec_name="gemini_api_key",
    )

    corpo = (resp.text or "").lower()
    if resp.status_code in (400, 401, 403) and any(
        s in corpo for s in ("api key not valid", "api_key_invalid", "unauthenticated")
    ):
        return ApiKeyTestResult(
            key="gemini_api_key", success=False, message="API Key inválida ou expirada."
        )
    if resp.status_code == 403 and "has not been used" in corpo:
        # The distinct failure a chat-only probe would have missed entirely.
        return ApiKeyTestResult(
            key="gemini_api_key",
            success=False,
            message=(
                "A Generative Language API não está habilitada neste projeto "
                "Google Cloud. Habilite-a no console e teste novamente."
            ),
        )
    if resp.status_code == 429:
        return ApiKeyTestResult(
            key="gemini_api_key",
            success=False,
            message=(
                "Cota do Gemini excedida. A chave é válida, mas o projeto "
                "atingiu o limite — revise a cota/faturamento no Google Cloud."
            ),
        )
    if resp.status_code >= 400:
        return ApiKeyTestResult(
            key="gemini_api_key",
            success=False,
            message=f"Erro inesperado: HTTP {resp.status_code}.",
        )

    # A 200 whose vector is the wrong width would break every write later, so
    # the probe checks the thing that actually matters, not just the status.
    try:
        largura = len((resp.json().get("embedding") or {}).get("values") or [])
    except Exception:  # noqa: BLE001 — a shape we cannot read is not a pass
        largura = 0
    if largura != 1536:
        return ApiKeyTestResult(
            key="gemini_api_key",
            success=False,
            message=(
                f"A conexão funcionou, mas o modelo devolveu {largura} dimensões "
                f"em vez de 1536 — as colunas de vetor não comportam esse "
                f"formato. Não use este provedor para os vetores até ajustar."
            ),
        )
    return ApiKeyTestResult(
        key="gemini_api_key",
        success=True,
        message="Conexão com o Gemini bem-sucedida (embeddings, 1536 dimensões).",
    )


async def _test_infosimples_key(value: str) -> ApiKeyTestResult:
    """Probe an InfoSimples token via the lightweight PGFN consulta.

    Ported verbatim in behavior from `erp-imobiliario`'s
    `_test_infosimples`: a 4xx `code` in the JSON body is InfoSimples'
    way of reporting an auth failure (the HTTP status stays 200), so the
    body is what decides success.
    """
    try:
        async with httpx.AsyncClient() as http:
            resp = await http.get(
                "https://api.infosimples.com/api/v2/consultas/receita-federal/pgfn",
                params={"token": value, "cpf": "00000000000", "timeout": "5"},
                timeout=20.0,
            )
        data = resp.json()
    except Exception as exc:  # noqa: BLE001 — surfaced to the operator verbatim
        logger.warning("api_keys: InfoSimples probe failed (%s)", exc)
        return ApiKeyTestResult(
            key="infosimples_token", success=False, message=f"Erro de conexão: {exc}"
        )
    code = data.get("code") if isinstance(data, dict) else None
    if isinstance(code, int) and 400 <= code < 500:
        message = (
            data.get("message")
            or data.get("code_message")
            or f"Erro de autenticação (code: {code})"
        )
        return ApiKeyTestResult(
            key="infosimples_token", success=False, message=message
        )
    return ApiKeyTestResult(
        key="infosimples_token",
        success=True,
        message="Conexão com InfoSimples bem-sucedida.",
    )


_API_KEY_TESTERS = {
    "openai_api_key": _test_openai_key,
    "anthropic_api_key": _test_anthropic_key,
    "gemini_api_key": _test_gemini_key,
    "infosimples_token": _test_infosimples_key,
}


@router.post("/api-keys/{key}/test", response_model=ApiKeyTestResult)
async def test_api_key(
    key: str,
    auth: tuple = Depends(get_current_user_org),
    store=Depends(get_api_key_store_optional_dep),
) -> ApiKeyTestResult:
    """Live probe of the value that would actually be used.

    Resolves through the SAME two-tier chain the workflows use, so a
    green result means "the value this org's certidões run will pick up
    works" — not "some key somewhere works".
    """
    _user, _token, raw_org = auth
    spec = _api_key_spec_or_404(key)
    tester = _API_KEY_TESTERS.get(spec.name)
    if tester is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Teste não disponível para '{spec.name}'.",
        )
    org_id = coerce_org_uuid(raw_org)
    value = resolve_api_key_detail(spec.name, str(org_id), store=store).value
    if not value:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"{spec.label} não está configurada. "
                "Configure em Configurações → Chaves de API."
            ),
        )
    with llm_usage_context(feature="settings.api_key_test", purpose=spec.name, org_id=str(org_id)):
        return await tester(value)


# ─── Dados da imobiliária (migration 100) ────────────────────────────────────
#
# The agency's OWN qualification: razão social, CNPJ, CRECI PJ, address. Every
# generated instrument needs it twice — in the header naming who intermediated,
# and in the corretagem clause naming who is owed the commission — and until
# migration 100 there was nowhere in this product to put it.
#
# 🔴 ONE ROW PER ORG, UPSERTED. There is no "create" and no 404: an org that
# has never opened this tab reads as every field null, exactly the way
# `imovel_hub.dados_service` treats an imóvel with no cartório row. A caller
# that had to tell "no row" from "row with nothing in it" would branch on it at
# every call site, and the two mean the same thing to a person looking at a
# settings form.
#
# 🔴 EVERY FIELD NULLABLE, and the save never refuses a partial form. This is a
# form someone fills in over several sittings; rejecting it until complete
# would discard whatever they had typed. Completeness is the document
# generator's problem, at the moment it actually needs a value.

_IMOBILIARIA_TABLE = "org_dados_cadastrais"

#: Columns a caller may set. `org_id` and the audit columns are derived from
#: the token, never accepted — an accepted `org_id` is a cross-tenant write
#: waiting for its first bug.
_IMOBILIARIA_CAMPOS: tuple[str, ...] = (
    # Migration 215: the company IDENTITY (razão social, CNPJ, CRECI, endereço…)
    # moved to the per-org registry `org_imobiliarias`; this org-wide row keeps
    # only the operational answers below.
    # Migration 117 (contract F6) — the office's own operational answers:
    # which platform the instrument is signed on, the daily fine for a
    # holdover ("posse"), and the default pendências window. See
    # `DadosImobiliariaBody`'s field-level comments.
    "plataforma_assinatura_nome",
    "plataforma_assinatura_url",
    "posse_multa_diaria",
    "prazo_pendencias_padrao_dias",
    # Migration 189 — the office's SUPPORT contact, read by the certidões
    # PCEN "Tenho dúvida" button. Deliberately separate from the
    # notification recipients (owner decision 2026-10-02).
    "suporte_nome",
    "suporte_whatsapp",
    "suporte_email",
)


def _validar_https(value: Optional[str]) -> Optional[str]:
    if value and not value.startswith("https://"):
        raise ValueError("plataforma_assinatura_url deve começar com https://")
    return value


class DadosImobiliariaBody(StrictHttpModel):
    """The agency's ORG-WIDE operational data. Every field optional — see the
    note above.

    Migration 215: the company identity (razão social, CNPJ, CRECI, endereço…)
    is per company in `org_imobiliarias` (`/imobiliarias`); sending one of
    those fields here is a 422 (StrictHttpModel).
    """

    # ─── Migration 117 (contract F6) — the office's operational answers ────
    #: The signing platform's name (e.g. "ClickSign", "D4Sign") — free text,
    #: printed on the generated instrument's signature clause.
    plataforma_assinatura_nome: Optional[str] = Field(default=None, max_length=255)
    #: The signing platform's URL. HTTPS only — this is embedded verbatim
    #: into a legal document handed to a client, so an `http://` value is
    #: refused at the boundary rather than shipped and discovered later.
    plataforma_assinatura_url: Optional[str] = Field(default=None, max_length=2048)
    _validar_plataforma_assinatura_url = field_validator("plataforma_assinatura_url")(
        _validar_https
    )
    #: R$/day fine for a holdover after the contractual "posse" deadline.
    #: `ge=0` — a negative fine is not a discount, it is a data-entry error.
    posse_multa_diaria: Optional[float] = Field(default=None, ge=0)
    #: Default window (days) a "pendência" gets before it is considered
    #: overdue. `gt=0`: a zero-or-negative window is not "immediately due",
    #: it is meaningless as a countdown. Migration 117 backs this with a DB
    #: `DEFAULT 10` (the office's own answer), so an org that has never
    #: opened this settings form still gets a sane value the moment a row is
    #: created for any other reason.
    prazo_pendencias_padrao_dias: Optional[int] = Field(default=10, gt=0)

    # ─── Migration 189 — the support contact (owner decision 2026-10-02) ───
    #: Who answers an operator's "Tenho dúvida" (certidões PCEN gate). Its
    #: own answer — never the notification recipients.
    suporte_nome: Optional[str] = Field(default=None, max_length=255)
    #: E.164 after normalization (the platform phone canon); any spelling the
    #: canon resolves is accepted, anything it cannot resolve is a 422 — the
    #: column's CHECK would refuse it anyway, this just names the field.
    suporte_whatsapp: Optional[str] = Field(default=None, max_length=32)
    suporte_email: Optional[str] = Field(default=None, max_length=255)

    @field_validator("suporte_whatsapp")
    @classmethod
    def _normalizar_suporte_whatsapp(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        e164 = normalize_phone(value)
        if e164 is None:
            raise ValueError("WhatsApp de suporte inválido (ex.: +55 11 99999-9999)")
        return e164

    @field_validator("suporte_email")
    @classmethod
    def _validar_suporte_email(cls, value: Optional[str]) -> Optional[str]:
        if value is None or not value.strip():
            return None
        value = value.strip()
        if "@" not in value or value.startswith("@") or value.endswith("@"):
            raise ValueError("E-mail de suporte inválido")
        return value


def _imobiliaria_out(row: dict | None) -> dict:
    row = row or {}
    saida = {campo: row.get(campo) for campo in _IMOBILIARIA_CAMPOS}
    saida["updated_at"] = row.get("updated_at")
    return saida


@router.get("/imobiliaria")
def get_dados_imobiliaria(
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> dict:
    """The agency's cadastral data. Never 404s — see the section note."""
    _user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    rows = (
        supabase
        .table(_IMOBILIARIA_TABLE)
        .select("*")
        .eq("org_id", str(org_id))
        .limit(1)
        .execute()
    ).data or []
    return _imobiliaria_out(rows[0] if rows else None)


@router.put("/imobiliaria")
def update_dados_imobiliaria(
    body: DadosImobiliariaBody,
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> dict:
    """Save the agency's cadastral data.

    PUT with `exclude_unset`, not PATCH, and the distinction is deliberate:
    the UI submits the whole form, so an omitted key means the client is on an
    older build rather than "clear this". Honouring absence as a clear would
    let a stale tab wipe fields it does not know about.

    Upsert on `org_id` — the primary key — so first save and every later one
    are the same call. A read-then-insert-or-update here would race two tabs
    into a duplicate-key error on a settings form.
    """
    user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)

    valores = body.model_dump(mode="json", exclude_unset=True)
    linha = {campo: valores[campo] for campo in _IMOBILIARIA_CAMPOS if campo in valores}
    linha["org_id"] = str(org_id)
    if getattr(user, "id", None):
        linha["updated_por"] = str(user.id)

    (
        supabase
        .table(_IMOBILIARIA_TABLE)
        .upsert(linha, on_conflict="org_id")
        .execute()
    )
    # A DIRECT Python call (not a second HTTP round trip), so `supabase` —
    # already resolved for THIS request by the `Depends()` above — is passed
    # through explicitly rather than re-resolved.
    return get_dados_imobiliaria(auth, supabase)


# ─── Imobiliárias (migration 215) — the org's registry of signing companies ──
#
# Same family as the witness registry just below: soft delete (`excluida_em`),
# a contract CHOOSES one (`atendimento_contratos.imobiliaria_id`, card_hub
# `contrato_imobiliaria_router`). Contract: projects/signing-companies/
# CONTRACT.md. The ops fields stay org-wide on `/imobiliaria` (singular) above.

def _validar_cnpj_imobiliaria(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    if not cnpj_valido(value):
        raise ValueError("CNPJ inválido (dígitos verificadores não conferem)")
    return value


class ImobiliariaCreateBody(StrictHttpModel):
    razao_social: str = Field(min_length=1, max_length=255)
    cnpj: str = Field(min_length=14, max_length=32)
    _validar_cnpj = field_validator("cnpj")(_validar_cnpj_imobiliaria)
    nome_fantasia: Optional[str] = Field(default=None, max_length=255)
    creci_pj: Optional[str] = Field(default=None, max_length=64)
    creci_pj_regiao: Optional[str] = Field(default=None, max_length=64)
    responsavel_nome: Optional[str] = Field(default=None, max_length=255)
    responsavel_creci: Optional[str] = Field(default=None, max_length=64)
    responsavel_creci_regiao: Optional[str] = Field(default=None, max_length=64)
    telefone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=255)
    endereco_cep: Optional[str] = Field(default=None, max_length=16)
    endereco_logradouro: Optional[str] = Field(default=None, max_length=255)
    endereco_numero: Optional[str] = Field(default=None, max_length=32)
    endereco_complemento: Optional[str] = Field(default=None, max_length=120)
    endereco_bairro: Optional[str] = Field(default=None, max_length=120)
    endereco_cidade: Optional[str] = Field(default=None, max_length=120)
    endereco_uf: Optional[str] = Field(default=None, max_length=2)


class ImobiliariaPatchBody(StrictHttpModel):
    """Every field optional; only the sent fields change. `razao_social`, if
    sent, must be non-empty; `cnpj`, if sent, must be valid."""

    razao_social: Optional[str] = Field(default=None, min_length=1, max_length=255)
    cnpj: Optional[str] = Field(default=None, min_length=14, max_length=32)
    _validar_cnpj = field_validator("cnpj")(_validar_cnpj_imobiliaria)
    nome_fantasia: Optional[str] = Field(default=None, max_length=255)
    creci_pj: Optional[str] = Field(default=None, max_length=64)
    creci_pj_regiao: Optional[str] = Field(default=None, max_length=64)
    responsavel_nome: Optional[str] = Field(default=None, max_length=255)
    responsavel_creci: Optional[str] = Field(default=None, max_length=64)
    responsavel_creci_regiao: Optional[str] = Field(default=None, max_length=64)
    telefone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=255)
    endereco_cep: Optional[str] = Field(default=None, max_length=16)
    endereco_logradouro: Optional[str] = Field(default=None, max_length=255)
    endereco_numero: Optional[str] = Field(default=None, max_length=32)
    endereco_complemento: Optional[str] = Field(default=None, max_length=120)
    endereco_bairro: Optional[str] = Field(default=None, max_length=120)
    endereco_cidade: Optional[str] = Field(default=None, max_length=120)
    endereco_uf: Optional[str] = Field(default=None, max_length=2)


class ImobiliariaCnpjDuplicado(AppException):
    """409 with the shared `{error: {code, message}}` body (the FE's
    `extractErrorMessage` ignores a dict `detail`)."""

    def __init__(self) -> None:
        super().__init__(
            code="IMOBILIARIA_CNPJ_DUPLICADO",
            message="Já existe uma imobiliária ativa com este CNPJ.",
            status_code=409,
        )


def _so_digitos(valor: Optional[str]) -> str:
    return "".join(ch for ch in (valor or "") if ch.isdigit())


def _exigir_cnpj_livre(
    supabase: Any, org_id: UUID, cnpj: Optional[str], *, ignorar_id: Optional[str] = None
) -> None:
    """409 when another ACTIVE company of the org already carries this CNPJ
    (digits compared; the partial unique index of migration 215 is the
    backstop under a race)."""
    alvo = _so_digitos(cnpj)
    if not alvo:
        return
    for r in imobiliarias_svc.listar_ativas(supabase, org_id):
        if str(r["id"]) != (ignorar_id or "") and _so_digitos(r.get("cnpj")) == alvo:
            raise ImobiliariaCnpjDuplicado()


@router.get("/imobiliarias")
def list_imobiliarias(
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> dict:
    _user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    rows = imobiliarias_svc.listar_ativas(supabase, org_id)
    # Contracts that chose each company — INFORMATIVE in the delete
    # confirmation, never blocking (a delete is soft). Paged: contracts grow
    # with the org's lifetime.
    contratos = table_reads.paged_rows(
        supabase, "atendimento_contratos", org_id, select="id, imobiliaria_id, deleted_at"
    )
    em_uso: dict[str, int] = {}
    for c in contratos:
        if c.get("imobiliaria_id") and not c.get("deleted_at"):
            chave = str(c["imobiliaria_id"])
            em_uso[chave] = em_uso.get(chave, 0) + 1
    items = []
    for r in rows:
        saida = imobiliarias_svc.imobiliaria_out(r)
        saida["contratos_em_uso"] = em_uso.get(str(r["id"]), 0)
        items.append(saida)
    return {"items": items, "total": len(items)}


@router.post("/imobiliarias", status_code=201)
def create_imobiliaria(
    body: ImobiliariaCreateBody,
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> dict:
    user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    _exigir_cnpj_livre(supabase, org_id, body.cnpj)
    linha = {
        campo: valor
        for campo, valor in body.model_dump(mode="json").items()
        if campo in imobiliarias_svc.CAMPOS
    }
    linha["id"] = str(uuid4())
    linha["org_id"] = str(org_id)
    linha["created_at"] = datetime.now(timezone.utc).isoformat()
    if getattr(user, "id", None):
        linha["created_por"] = str(user.id)
    response = supabase.table(imobiliarias_svc.TABLE).insert(linha).execute()
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="imobiliaria insert returned no rows",
        )
    return imobiliarias_svc.imobiliaria_out(response.data[0])


@router.patch("/imobiliarias/{imobiliaria_id}")
def update_imobiliaria(
    imobiliaria_id: UUID,
    body: ImobiliariaPatchBody,
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> dict:
    user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    patch = body.model_dump(mode="json", exclude_unset=True)
    if not patch:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="no fields to update"
        )
    if "cnpj" in patch:
        _exigir_cnpj_livre(supabase, org_id, patch["cnpj"], ignorar_id=str(imobiliaria_id))
    patch["updated_at"] = datetime.now(timezone.utc).isoformat()
    if getattr(user, "id", None):
        patch["updated_por"] = str(user.id)
    response = (
        supabase
        .table(imobiliarias_svc.TABLE)
        .update(patch)
        .eq("id", str(imobiliaria_id))
        .eq("org_id", str(org_id))
        .is_("excluida_em", "null")
        .execute()
    )
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="imobiliaria not found"
        )
    return imobiliarias_svc.imobiliaria_out(response.data[0])


@router.delete(
    "/imobiliarias/{imobiliaria_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
)
def delete_imobiliaria(
    imobiliaria_id: UUID,
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> None:
    """SOFT delete: the company leaves the registry and cannot be newly
    chosen; every contract that already chose it KEEPS it (the FK is
    `ON DELETE RESTRICT`, migration 215)."""
    user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    marca = {"excluida_em": datetime.now(timezone.utc).isoformat()}
    if getattr(user, "id", None):
        marca["updated_por"] = str(user.id)
    response = (
        supabase
        .table(imobiliarias_svc.TABLE)
        .update(marca)
        .eq("id", str(imobiliaria_id))
        .eq("org_id", str(org_id))
        .is_("excluida_em", "null")
        .execute()
    )
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="imobiliaria not found"
        )


# ─── Testemunhas (migration 108, opened up to a registry by 168) ─────────
#
# The org's REGISTRY of signature witnesses — reused across contracts, one
# of which a contract SELECTS a subset of via `contrato_testemunhas_
# service` (card_hub). Unlike `atendimento_favorecidos`/`atendimento_
# intermediarios` (card_hub, per-deal), this list is settings-scoped, not
# atendimento-scoped. Same RLS shape as `_IMOBILIARIA_TABLE` just above:
# `authenticated` writes its own org's rows directly, no service-role gate.
#
# 🔴 MIGRATION 168 DROPPED THE 2-PER-ORG CEILING — this is a registry now,
# not a fixed pair. `org_testemunhas`'s old `BEFORE INSERT` cap trigger is
# gone with it; nothing here re-checks a count.
#
# 🔴 CPF IS NOW REQUIRED (owner decision, migration 168) — the contract
# prints CPF instead of RG, so a witness with no CPF can never be selected
# for one (`contrato_testemunhas_service.definir` enforces that at
# selection time). `TestemunhaCreateBody.cpf` is REQUIRED and mod-11
# validated here so a bad CPF is a 422 at creation, never discovered later
# at selection or send time. `rg`/`email` stay optional: `rg` is legacy
# display-only for the 2 rows migration 108 shipped before CPF existed;
# `email` is only needed to add a witness to a D4Sign envelope
# (`assinatura_service.enviar`).

_TESTEMUNHAS_TABLE = "org_testemunhas"
_CONTRATO_TESTEMUNHAS_TABLE = "contrato_testemunhas"
_TESTEMUNHAS_CAMPOS: tuple[str, ...] = ("nome", "cpf", "rg", "email", "celular")


def _validar_cpf_testemunha(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    if not cpf_valido(value):
        raise ValueError("CPF inválido (dígitos verificadores não conferem)")
    return value


class TestemunhaCreateBody(StrictHttpModel):
    nome: str = Field(min_length=1, max_length=255)
    #: [Owner decision, migration 168] REQUIRED — validated mod-11. The
    #: contract prints this instead of RG (which is why RG is not collected
    #: here at all); a witness cannot be selected for a contract without one.
    cpf: str = Field(min_length=11, max_length=32)
    _validar_cpf = field_validator("cpf")(_validar_cpf_testemunha)
    #: Migration 168 — the owner's requested contact field. Never printed,
    #: never required for selection.
    celular: Optional[str] = Field(default=None, max_length=32)
    #: [migration 143] Optional at the row level — only required to add this
    #: witness to a D4Sign envelope (`assinatura_service.enviar`); the
    #: contract print + readiness gate never need it. Loosely typed on
    #: purpose, same call `assinatura_router.SignatarioBody.email` makes.
    email: Optional[str] = Field(default=None, max_length=255)


class TestemunhaPatchBody(StrictHttpModel):
    nome: Optional[str] = Field(default=None, min_length=1, max_length=255)
    #: Optional here (unlike create) so the 2 legacy CPF-less rows can be
    #: PATCHed to add one WITHOUT being forced to resend every other field —
    #: but a supplied value still must pass mod-11.
    cpf: Optional[str] = Field(default=None, max_length=32)
    _validar_cpf = field_validator("cpf")(_validar_cpf_testemunha)
    celular: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=255)


def _testemunha_out(row: dict) -> dict:
    saida = {campo: row.get(campo) for campo in _TESTEMUNHAS_CAMPOS}
    saida["id"] = row.get("id")
    saida["created_at"] = row.get("created_at")
    saida["updated_at"] = row.get("updated_at")
    #: [migration 168] Derived, never stored — a legacy row with no CPF
    #: (the 2 migration-108 rows) is kept and listed, just not selectable
    #: for a contract. The FE flags it "CPF pendente" off this bit rather
    #: than re-deriving `cpf is None` itself in three different places.
    saida["cpf_pendente"] = not row.get("cpf")
    return saida


@router.get("/imobiliaria/testemunhas")
def list_testemunhas(
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> dict:
    _user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    rows = sorted(
        table_reads.paged_rows(
            supabase,
            _TESTEMUNHAS_TABLE,
            org_id,
            refine=lambda q: q.is_("excluida_em", "null"),
        ),
        key=lambda r: r.get("created_at") or "",
    )
    # How many contracts select each witness — surfaced as an INFORMATIVE
    # note in the delete confirmation (owner directive, 2026-09-24). It never
    # blocks the delete: a delete is a soft delete that leaves those
    # contracts' selections untouched.
    # Grows with every contract the org ever makes — paged, or the count
    # would silently under-report past PostgREST's 1 000-row cap.
    selecoes = table_reads.paged_rows(
        supabase,
        _CONTRATO_TESTEMUNHAS_TABLE,
        org_id,
        select="id, testemunha_id, contrato_id",
    )
    contratos_por_testemunha: dict[str, set[str]] = {}
    for s in selecoes:
        contratos_por_testemunha.setdefault(str(s["testemunha_id"]), set()).add(
            str(s["contrato_id"])
        )
    items = []
    for r in rows:
        saida = _testemunha_out(r)
        saida["contratos_em_uso"] = len(contratos_por_testemunha.get(str(r["id"]), ()))
        items.append(saida)
    return {"items": items, "total": len(items)}


@router.post("/imobiliaria/testemunhas", status_code=201)
def create_testemunha(
    body: TestemunhaCreateBody,
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> dict:
    user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)

    linha = {
        "id": str(uuid4()),
        "org_id": str(org_id),
        "nome": body.nome,
        "cpf": body.cpf,
        "celular": body.celular,
        "email": body.email,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if getattr(user, "id", None):
        linha["created_por"] = str(user.id)

    response = supabase.table(_TESTEMUNHAS_TABLE).insert(linha).execute()
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="testemunha insert returned no rows",
        )
    return _testemunha_out(response.data[0])


@router.patch("/imobiliaria/testemunhas/{testemunha_id}")
def update_testemunha(
    testemunha_id: UUID,
    body: TestemunhaPatchBody,
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> dict:
    user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)

    patch = body.model_dump(mode="json", exclude_unset=True)
    if not patch:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="no fields to update",
        )
    patch["updated_at"] = datetime.now(timezone.utc).isoformat()
    if getattr(user, "id", None):
        patch["updated_por"] = str(user.id)

    response = (
        supabase
        .table(_TESTEMUNHAS_TABLE)
        .update(patch)
        .eq("id", str(testemunha_id))
        .eq("org_id", str(org_id))
        .is_("excluida_em", "null")
        .execute()
    )
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="testemunha not found",
        )
    return _testemunha_out(response.data[0])


@router.delete(
    "/imobiliaria/testemunhas/{testemunha_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
)
def delete_testemunha(
    testemunha_id: UUID,
    auth: tuple = Depends(get_current_user_org),
    supabase: Any = Depends(get_social_wiring_client),
) -> None:
    """SOFT delete (owner directive, 2026-09-24: "don't delete anything
    related/attached/linked"). The witness leaves the registry and can no
    longer be newly selected, but every contract that already selected it
    keeps it — `contrato_testemunhas` is never touched, and its FK to this
    table is `ON DELETE RESTRICT` (migration 168) so a hard delete could not
    silently cascade into them either."""
    user, _token, raw_org = auth
    org_id = coerce_org_uuid(raw_org)
    marca = {"excluida_em": datetime.now(timezone.utc).isoformat()}
    if getattr(user, "id", None):
        marca["updated_por"] = str(user.id)
    response = (
        supabase
        .table(_TESTEMUNHAS_TABLE)
        .update(marca)
        .eq("id", str(testemunha_id))
        .eq("org_id", str(org_id))
        .is_("excluida_em", "null")
        .execute()
    )
    if not response.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="testemunha not found",
        )
