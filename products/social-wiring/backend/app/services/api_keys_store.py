# NOC-REMEDIATE[sw-consume-seed-api-keys]: generic mechanism lifted to `noctusai_lib.security.api_keys` + `noctusai_seed.api_keys_router`; migrate this module to consume it — 2026-09-17
"""Org-scoped API keys — the write-in-the-UI, encrypted-at-rest seam.

WHAT
----
Three operator-supplied credentials the Certidões / Matrículas workflows
need per-org (``openai_api_key``, ``infosimples_token``,
``infosimples_email_envio``), settable from Settings → "Chaves de API",
Fernet-encrypted at rest, and resolvable from anywhere in the product
through one function: :func:`resolve_api_key`.

WHERE THEY LIVE — no new table, no new crypto
---------------------------------------------
Persistence is the EXISTING ``social_wiring.credentials`` table
(migration 001): ``(org_id, provider)`` UNIQUE + ``encrypted_tokens``
(Fernet-encrypted JSON) + RLS + indexes. It is reached through the
product's already-named consume seam
:func:`app.services.credential_vault.build_credential_store` (which owns
the loud "ENCRYPTION_KEY missing → refuse to write plaintext" check),
which itself consumes the seed store
``noctusai_lib.security.token_store``. Zero crypto and zero DB code lives
in this module — it is a naming + resolution layer on top.

One ROW per key, provider ``api_key:<name>`` (e.g.
``api_key:infosimples_token``), bundle ``{"value": "..."}``. One row per
key rather than one bundle row for all three because:
  - ``updated_at`` is then per-key (the UI shows it per-key),
  - DELETE of one key is a row delete, not a read-modify-write that can
    race another tab's save,
  - the ``api_key:`` prefix namespaces these away from the OAuth
    providers (``youtube`` / ``meta`` / ``google_calendar``) that share
    the table, so ``list_providers`` stays readable.

RESOLUTION — two tiers, no silent fallback
------------------------------------------
1. this product's encrypted store, for THIS org;
2. ``noctusai_lib.config.credentials.resolve_credential`` — the platform
   chain (``public.org_settings`` → ``platform_settings`` → env), so a
   key already configured for the org elsewhere keeps working until it
   is re-entered here.

Every tier that answers is logged at DEBUG. A miss returns ``None`` — it
is the CALLER's job to raise its own 422 with the pt-BR "configure em
Configurações → Chaves de API" sentence, because only the caller knows
which workflow is blocked.

A :class:`~noctusai_lib.security.token_store.CredentialDecryptError` is
NOT a miss and is deliberately NOT swallowed: a row that exists but will
not decrypt means a rotated/mismatched ``ENCRYPTION_KEY``, and the seed
store's contract is to fail loud there rather than let every downstream
adapter fail obscurely far from the root cause.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Literal, Optional

from noctusai_lib.config.credentials import (
    invalidate_credential_cache,
    is_llm_api_key,
    org_may_use_own_llm_keys,
    resolve_credential,
)
from noctusai_lib.integrations.documents.providers import (
    DEFAULT_DOCUMENT_PROVIDER,
    DOCUMENT_ANALYSIS_MODELS,
    OCR_MODELS,
)
from noctusai_lib.security.token_store import CredentialStore, StoredCredential

from app.services.credential_vault import (
    EncryptionNotConfigured,
    build_credential_store,
)

logger = logging.getLogger(__name__)

__all__ = [
    "API_KEY_SPECS",
    "ApiKeyOption",
    "CHAT_PROVIDER_KEY",
    "EMBEDDING_PROVIDER_KEY",
    "PERMUTA_PERCENTUAL_MODO_KEY",
    "RELEITURA_HABILITADA_KEY",
    "VISION_PROVIDER_KEY",
    "resolve_chat_provider",
    "resolve_embedding_provider",
    "resolve_permuta_percentual_modo",
    "resolve_releitura_habilitada",
    "resolve_vision_provider",
    "MANAGED_API_KEYS",
    "PROVIDER_PREFIX",
    "ApiKeyResolution",
    "ApiKeySpec",
    "ApiKeySource",
    "build_api_key_store",
    "delete_api_key",
    "get_spec",
    "llm_key_provider",
    "mask_value",
    "provider_for",
    "put_api_key",
    "read_local_api_key",
    "resolve_api_key",
    "resolve_api_key_detail",
]

#: Which tier answered. ``"local"`` = this product's encrypted store.
#: ``"platform"`` = a DB tier of the platform chain (``org_settings`` /
#: ``platform_settings``). ``"env"`` = the platform chain answered with
#: exactly the value the process environment carries under
#: ``NAME.upper()`` — that is the strongest claim provable without
#: forking ``resolve_credential``'s internals, and it is what the tag
#: means (a DB row holding the identical value is indistinguishable, and
#: functionally identical).
ApiKeySource = Literal["local", "platform", "env"]

#: Namespace prefix for the ``credentials.provider`` column.
PROVIDER_PREFIX = "api_key:"


@dataclass(frozen=True)
class ApiKeyOption:
    """One allowed value of a CHOICE setting, and how the UI labels it."""

    value: str
    label: str
    description: str = ""


@dataclass(frozen=True)
class ApiKeySpec:
    """One operator-settable key: its identity + how the UI renders it."""

    name: str
    label: str
    description: str
    #: ``False`` for values that are not secrets (an e-mail address, a
    #: provider choice). A non-secret is shown in full rather than masked —
    #: hiding it buys no security and costs the operator the ability to
    #: spot a typo.
    is_secret: bool = True
    #: Whether ``POST /api/settings/api-keys/{key}/test`` can probe it live.
    testable: bool = False
    #: HTML input type hint for the frontend.
    input_type: str = "text"
    placeholder: str = ""
    #: Non-empty makes this a CHOICE rather than a free-text value: the UI
    #: renders a switch over these options, and the write path REFUSES
    #: anything outside them. Both halves are required — a client-side-only
    #: constraint is a suggestion, and a value the consumer cannot map to a
    #: provider is a silent failure at extraction time, far from here.
    options: tuple[ApiKeyOption, ...] = ()
    #: What the product behaves as when this setting has never been saved.
    #: Stated so the UI can show the effective value instead of an empty
    #: control that implies nothing is chosen.
    default: Optional[str] = None
    #: ``True`` = the PLATFORM manages this key (a delivered grant): the UI
    #: shows it masked with no paste field and the write/delete routes refuse
    #: it (409 ``gerenciada_pela_plataforma``). Julia-line D5.
    read_only: bool = False

    @property
    def allowed_values(self) -> tuple[str, ...]:
        return tuple(option.value for option in self.options)


API_KEY_SPECS: tuple[ApiKeySpec, ...] = (
    ApiKeySpec(
        name="openai_api_key",
        label="OpenAI API Key",
        description=(
            "Usada para análise de certidões com IA, extração de matrículas "
            "e funcionalidades de IA."
        ),
        is_secret=True,
        testable=True,
        input_type="password",
        placeholder="sk-...",
    ),
    ApiKeySpec(
        name="anthropic_api_key",
        label="Anthropic (Claude) API Key",
        description=(
            "Alternativa à OpenAI para leitura de documentos digitalizados "
            "(matrículas e certidões escaneadas). Escolha qual provedor usar "
            "no seletor abaixo."
        ),
        is_secret=True,
        testable=True,
        input_type="password",
        placeholder="sk-ant-...",
    ),
    ApiKeySpec(
        name="gemini_api_key",
        label="Google Gemini API Key",
        description=(
            "Usada para gerar os vetores semânticos do matching de permutas "
            "(camada de IA que lê o texto livre das intenções). Também serve "
            "como alternativa à OpenAI para leitura de documentos. Escolha "
            "onde usá-la nos seletores abaixo."
        ),
        is_secret=True,
        testable=True,
        input_type="password",
        placeholder="AIza...",
    ),
    #: 🔴 A MANUAL SWITCH, NOT A FALLBACK.
    #:
    #: Nothing in this product fails over from one vendor to the other. A
    #: silent switch would change which model transcribed a legal document
    #: without anyone being told, and "why does this matrícula read
    #: differently from last month's" is not a question the logs could
    #: answer afterwards. The operator picks, and the pick is visible.
    ApiKeySpec(
        name="llm_vision_provider",
        label="Provedor de leitura de documentos",
        description=(
            "Qual IA transcreve páginas digitalizadas (documentos de "
            "identidade, matrículas e certidões escaneadas). Padrão: "
            "Anthropic (Claude). A chave do provedor escolhido precisa estar "
            "configurada acima — sem ela a leitura falha dizendo qual chave "
            "falta; nunca troca de provedor sozinha."
        ),
        is_secret=False,
        testable=False,
        input_type="select",
        # Model names DERIVED from the seed pins (`documents.providers`) —
        # a hand-typed copy here said `claude-opus-5` for weeks after nothing
        # it described was true any more.
        options=(
            ApiKeyOption(
                value="openai",
                label="OpenAI",
                description=f"Usa a OpenAI API Key (modelo {OCR_MODELS['openai']}).",
            ),
            ApiKeyOption(
                value="anthropic",
                label="Anthropic (Claude)",
                description=(
                    f"Usa a Anthropic API Key (modelo {OCR_MODELS['anthropic']})."
                ),
            ),
            ApiKeyOption(
                value="gemini",
                label="Google Gemini",
                description=f"Usa a Gemini API Key (modelo {OCR_MODELS['gemini']}).",
            ),
        ),
        # The seed's canonical DOCUMENT provider — never a literal here, so
        # this spec, the transcriber and the resolver can't disagree.
        default=DEFAULT_DOCUMENT_PROVIDER,
    ),
    #: 🔴 A SECOND, SEPARATE SWITCH — AND IT CANNOT OFFER ANTHROPIC.
    #:
    #: Reading a document and embedding a sentence are different capabilities,
    #: and the vendors do not overlap the same way: **the Anthropic API has no
    #: embeddings endpoint at all** (`anthropic_provider.generate_embedding`
    #: raises `ProviderNotImplemented` saying exactly that). Folding embeddings
    #: into the vision switch would therefore offer an option that cannot work,
    #: and the failure would surface as an unexplained empty semantic layer
    #: rather than as "that vendor does not do this".
    #:
    #: Same manual-not-automatic reasoning as the vision switch: nothing fails
    #: over. Re-embedding a corpus under a different model silently would make
    #: old and new vectors incomparable — cosine similarity across two
    #: embedding spaces is noise, not a weaker signal — so the operator picks.
    ApiKeySpec(
        name="llm_embedding_provider",
        label="Provedor dos vetores semânticos (permutas)",
        description=(
            "Qual IA gera os vetores que o matching de permutas usa para ler "
            "o texto livre das intenções (\"casa sem escada\", \"permuta de "
            "30% a 50%\"). Troque para o Gemini quando a conta OpenAI estiver "
            "sem créditos. A chave do provedor escolhido precisa estar "
            "configurada acima. A Anthropic não aparece aqui porque a API "
            "dela não oferece embeddings."
        ),
        is_secret=False,
        testable=False,
        input_type="select",
        options=(
            ApiKeyOption(
                value="openai",
                label="OpenAI",
                description="Usa a OpenAI API Key (text-embedding-3-small, 1536d).",
            ),
            ApiKeyOption(
                value="gemini",
                label="Google Gemini",
                description=(
                    "Usa a Gemini API Key (gemini-embedding-001 truncado "
                    "para 1536d, a largura das colunas de vetor)."
                ),
            ),
        ),
        default="openai",
    ),
    #: 🔴 A THIRD SWITCH — READING A PAGE AND REASONING ABOUT IT ARE NOT THE
    #: SAME PURCHASE.
    #:
    #: The vision switch above answers "who TRANSCRIBES a scanned page"; this
    #: one answers "who ANALYSES the resulting text". Folding the second into
    #: the first would look tidier and be wrong in both directions: a digitally
    #: -issued certidão has a text layer and never calls a vision model at all,
    #: so its analysis would be routed by a switch that had no say in
    #: producing its input; and an org that wants the cheap vendor reading
    #: dense small print but the strong one writing the legal summary could not
    #: express that. The vendors also price the two capabilities differently
    #: enough that one control cannot be tuned for both.
    #:
    #: All three vendors are offered because all three do chat — unlike the
    #: embeddings switch, which cannot offer Anthropic. Same
    #: manual-not-automatic rule as its two siblings: nothing fails over, the
    #: operator picks, and the pick is visible.
    ApiKeySpec(
        name="llm_chat_provider",
        label="Provedor de análise de documentos",
        description=(
            "Qual IA lê o texto de uma certidão e escreve o resumo jurídico "
            "(débitos, pendências, restrições). Independente do provedor de "
            "transcrição acima: uma certidão digital nunca passa pela "
            "transcrição, mas sempre passa por aqui. A chave do provedor "
            "escolhido precisa estar configurada acima. Padrão: Anthropic "
            "(Claude)."
        ),
        is_secret=False,
        testable=False,
        input_type="select",
        options=(
            ApiKeyOption(
                value="openai",
                label="OpenAI",
                description=(
                    f"Usa a OpenAI API Key (modelo {DOCUMENT_ANALYSIS_MODELS['openai']})."
                ),
            ),
            ApiKeyOption(
                value="anthropic",
                label="Anthropic (Claude)",
                description=(
                    "Usa a Anthropic API Key "
                    f"(modelo {DOCUMENT_ANALYSIS_MODELS['anthropic']})."
                ),
            ),
            ApiKeyOption(
                value="gemini",
                label="Google Gemini",
                description=(
                    f"Usa a Gemini API Key (modelo {DOCUMENT_ANALYSIS_MODELS['gemini']})."
                ),
            ),
        ),
        # Every consumer of this switch reads a DOCUMENT's text (certidão
        # analysis, imóvel-document structured read) — so the seed's
        # canonical document provider, not the fleet's chat default.
        default=DEFAULT_DOCUMENT_PROVIDER,
    ),
    #: 🔴 A FOURTH SWITCH — WHETHER, NOT WHO. On by default (owner
    #: decision, 2026-09-28): a document that flags `leitura_comprometida`
    #: or is missing a core field for its declared type
    #: (`documents.releitura.deve_escalar`) gets ONE more transcription
    #: with a stronger model (`documents.providers.ESCALATION_OCR_MODELS`)
    #: before the extraction is recorded. This switch is the escape hatch
    #: for an org that would rather NOT pay the escalated model's higher
    #: per-page cost — never a quality dial past that: escalation, when on,
    #: never lowers a confidence and never applies a value the two reads
    #: disagree on (see `releitura.mesclar`'s own docstring).
    ApiKeySpec(
        name="releitura_identidade_habilitada",
        label="Releitura automática de documentos de identidade",
        description=(
            "Quando uma leitura de RG/CNH/CIN/CPF, comprovante de "
            "endereço ou certidão de casamento vem incompleta ou marcada "
            "como comprometida, ler as mesmas páginas de novo com um "
            "modelo mais forte antes de gravar. Ligado por padrão; "
            "desligue para nunca pagar o custo extra da releitura."
        ),
        is_secret=False,
        testable=False,
        input_type="select",
        options=(
            ApiKeyOption(value="on", label="Ligado", description="Releitura automática ativa."),
            ApiKeyOption(value="off", label="Desligado", description="Nunca releitura automaticamente."),
        ),
        default="on",
    ),
    #: A FIFTH SWITCH -- HOW, not WHO or WHETHER (owner decision 2026-12-11). An
    #: owner who writes "aceito até 30% do valor em permuta" gets an OFFER above
    #: that share either marked "negociável — acima do pedido" (default: kept,
    #: lower score) or rejected outright.
    ApiKeySpec(
        name="permuta_percentual_modo",
        label="Permutas: oferta acima do percentual pedido",
        description=(
            "O que fazer quando o imóvel oferecido vale mais do que o percentual "
            "do valor que o dono disse aceitar em permuta. Negociável (padrão): "
            "mantém a sugestão, com nota menor, marcada como 'negociável — acima "
            "do pedido'. Rejeitar: a sugestão não aparece."
        ),
        is_secret=False,
        testable=False,
        input_type="select",
        options=(
            ApiKeyOption(
                value="negociavel", label="Negociável",
                description="Mantém a sugestão, com nota menor e o aviso 'acima do pedido'.",
            ),
            ApiKeyOption(
                value="rejeitar", label="Rejeitar",
                description="Não sugere imóvel acima do percentual que o dono pediu.",
            ),
        ),
        default="negociavel",
    ),
    ApiKeySpec(
        name="apify_api_token",
        label="Apify API Token",
        description=(
            "Token do Apify usado pela Biblioteca de virais (Criação de Mídia) "
            "para ler posts públicos dos perfis monitorados. Sem ele, os perfis "
            "ficam em 'sem credencial'."
        ),
        is_secret=True,
        testable=False,
        input_type="password",
        placeholder="apify_api_...",
    ),
    ApiKeySpec(
        name="infosimples_token",
        label="InfoSimples Token",
        description=(
            "Token para emissão automatizada de certidões negativas "
            "(CND Federal, TRF3, TJSP, etc.)."
        ),
        is_secret=True,
        testable=True,
        input_type="password",
        placeholder="Token InfoSimples...",
    ),
    ApiKeySpec(
        name="infosimples_govbr_cpf",
        label="Login GOV.BR — CPF (Certidão Única de Débitos SP)",
        description=(
            "CPF da conta GOV.BR do escritório. Obrigatório para a emissão "
            "automática da Certidão Única de Débitos de São Paulo (SEFAZ-SP + "
            "PGE-SP, sistema SIDEB). Sem ele e a senha abaixo, a certidão fica "
            "pendente e deve ser enviada em PDF."
        ),
        is_secret=True,
        testable=False,
        input_type="password",
        placeholder="Somente números",
    ),
    ApiKeySpec(
        name="infosimples_govbr_senha",
        label="Login GOV.BR — Senha (Certidão Única de Débitos SP)",
        description=(
            "Senha da conta GOV.BR acima (Certidão Única de Débitos SP). "
            "Guardada criptografada; nunca é exibida nem registrada em log."
        ),
        is_secret=True,
        testable=False,
        input_type="password",
        placeholder="Senha GOV.BR",
    ),
    #: The org's channel token for the `agents` product (Julia, contract
    #: section 4). Julia-line D5: it is DELIVERED by the platform (agents'
    #: `PUT /api/platform/grants/agents`, `julia_grant_sink`), never pasted;
    #: stored Fernet-encrypted as `api_key:agents` and read through the LOCAL
    #: tier only (`julia_agente_service.agents_token_for_org`) -- a platform/env
    #: fallback would let one org's token answer for another's.
    ApiKeySpec(
        name="agents",
        label="Token do agente (agents) — Julia",
        description=(
            "Token de canal do produto agents. Gerenciado pela plataforma: "
            "é entregue automaticamente quando a Julia é conectada à sua "
            "organização, não é preciso colar nada."
        ),
        is_secret=True,
        testable=False,
        input_type="password",
        placeholder="",
        read_only=True,
    ),
    ApiKeySpec(
        name="infosimples_email_envio",
        label="E-mail de Envio (TJSP)",
        description=(
            "E-mail para recebimento da certidão TJSP. Obrigatório para "
            "emissão da certidão TJSP."
        ),
        is_secret=False,
        testable=False,
        input_type="email",
        placeholder="juridico@suaempresa.com.br",
    ),
)

MANAGED_API_KEYS: tuple[str, ...] = tuple(spec.name for spec in API_KEY_SPECS)

_SPECS_BY_NAME: dict[str, ApiKeySpec] = {spec.name: spec for spec in API_KEY_SPECS}

#: Sentinel so "caller did not pass a store" is distinguishable from
#: "caller passed None because the Fernet key is unusable" — the second
#: must SKIP the local tier, never silently rebuild the store.
_UNSET: Any = object()


def get_spec(name: str) -> Optional[ApiKeySpec]:
    """The spec for ``name``, or ``None`` when it is not a managed key."""
    return _SPECS_BY_NAME.get(name)


def provider_for(name: str) -> str:
    """The ``credentials.provider`` value this key is stored under."""
    return f"{PROVIDER_PREFIX}{name}"


def mask_value(value: Optional[str], spec: ApiKeySpec) -> Optional[str]:
    """A display hint that never leaks a secret.

    Secrets collapse to their last 4 characters (``...b3f9``) — enough to
    tell "the key I pasted" from "some other key", not enough to use.
    Short secrets (≤4 chars) collapse to a fixed dot run so the length
    itself is not disclosed. Non-secrets are returned verbatim.
    """
    if not value:
        return None
    if not spec.is_secret:
        return value
    if spec.read_only:
        # Owner request: a platform-managed token shows its first 4 + last 4.
        return f"{value[:4]}...{value[-4:]}" if len(value) > 8 else "••••"
    if len(value) <= 4:
        return "••••"
    return f"...{value[-4:]}"


def build_api_key_store(client=None, *, encryption_key: Optional[str] = None) -> CredentialStore:
    """Build the encrypted store these keys live in.

    Thin pass-through to :func:`credential_vault.build_credential_store`
    — which validates ``ENCRYPTION_KEY`` loudly (raises
    :class:`EncryptionNotConfigured`, mapped to a 503 at the router
    boundary) so a misconfigured deployment can never persist plaintext.
    ``client`` defaults to the schema-scoped admin client (the RLS write
    policy on ``social_wiring.credentials`` is service-role only).
    """
    if client is None:
        from app.dependencies import get_admin_client

        client = get_admin_client()
    return build_credential_store(client, encryption_key=encryption_key)


def read_local_api_key(
    store: CredentialStore, org_id: str, name: str
) -> Optional[StoredCredential]:
    """This org's locally-stored credential for ``name``, or ``None``.

    Raises ``CredentialDecryptError`` when a row exists but will not
    decrypt — see the module docstring: that is a key-rotation gap, not
    a miss, and swallowing it would hide the root cause.
    """
    return store.get(str(org_id), provider_for(name))


def put_api_key(
    store: CredentialStore, org_id: str, name: str, value: str
) -> StoredCredential:
    """Encrypt + UPSERT ``value`` for this org. Write-only by design —
    the returned bundle is for timestamps, never echoed to a client."""
    saved = store.put(str(org_id), provider_for(name), {"value": value})
    invalidate_credential_cache()  # `resolve_credential` caches per org+key for 30 s: the new key is live at once
    return saved


def delete_api_key(store: CredentialStore, org_id: str, name: str) -> bool:
    """Drop this org's LOCAL override. ``True`` when a row existed.

    The platform tier is untouched and may still answer afterwards —
    callers must re-resolve and tell the operator so, rather than
    reporting "removida" over a key that is still live.
    """
    removed = store.delete(str(org_id), provider_for(name))
    invalidate_credential_cache()
    return removed


@dataclass(frozen=True)
class ApiKeyResolution:
    """Where a key's value came from, alongside the value itself."""

    name: str
    value: Optional[str]
    source: Optional[ApiKeySource]
    updated_at: Optional[datetime] = None

    @property
    def configured(self) -> bool:
        return bool(self.value)


def resolve_api_key_detail(
    name: str,
    org_id: Optional[str],
    *,
    store: Any = _UNSET,
    resolver: Callable[[str, Optional[str]], Optional[str]] = resolve_credential,
) -> ApiKeyResolution:
    """:func:`resolve_api_key`, plus which tier answered.

    ``store`` is the tier-1 DI seam: pass an already-built store (or an
    explicit ``None`` to skip the local tier, e.g. when
    ``ENCRYPTION_KEY`` is unusable) so a router that already built one
    does not build a second. Omit it and one is built lazily; a
    missing/malformed Fernet key degrades to the platform tier alone — a
    READ must not hard-fail when the platform chain can still answer
    (same call the Meta app-config seam makes,
    `app_config_store.resolve_meta_app_creds`).

    ``resolver`` is the tier-2 DI seam, defaulting to the real platform
    chain. It exists so a test can exercise the fallback deterministically
    instead of reaching the AMBIENT shared Supabase project that
    ``configure_credentials`` wires at app start — per
    KB § PATTERNS/backend/di-test-seam.md (Class-B), not a monkeypatch of
    our own code.
    """
    if store is _UNSET:
        try:
            store = build_api_key_store()
        except EncryptionNotConfigured as exc:
            logger.debug(
                "api_keys: local tier unavailable for %s (ENCRYPTION_KEY): %s",
                name,
                exc,
            )
            store = None

    # Tier 1 — this product's encrypted store, scoped to this org. A CLIENT org's own LLM vendor key is not
    # honoured (owner decision 2026-12-11: clients run on the platform key) — same seed rule as the
    # credential chain, so the status screen never shows a stored client key as live.
    if store is not None and org_id and (not is_llm_api_key(name) or org_may_use_own_llm_keys(str(org_id))):
        stored = read_local_api_key(store, str(org_id), name)
        value = (stored.tokens or {}).get("value") if stored else None
        if value:
            logger.debug("api_keys: %s resolved from the local store", name)
            return ApiKeyResolution(
                name=name,
                value=value,
                source="local",
                updated_at=stored.updated_at if stored else None,
            )

    # Tier 2 — the platform chain (org_settings → platform_settings → env).
    chain_value = resolver(name, str(org_id) if org_id else None)
    if not chain_value:
        logger.debug("api_keys: %s not configured in any tier", name)
        return ApiKeyResolution(name=name, value=None, source=None)

    env_value = os.environ.get(name.upper()) or None
    source: ApiKeySource = "env" if env_value and chain_value == env_value else "platform"
    logger.debug("api_keys: %s resolved from the %s tier", name, source)
    return ApiKeyResolution(name=name, value=chain_value, source=source)


def resolve_api_key(name: str, org_id: Optional[str]) -> Optional[str]:
    """The value for ``name`` in ``org_id``'s scope, or ``None``.

    THE consume seam for this product's workflows (certidões, matrículas,
    IA). Never raises on a miss — a caller that needs the key raises its
    own 422 naming the workflow it blocked, e.g.::

        token = resolve_api_key("infosimples_token", org_id)
        if not token:
            raise HTTPException(
                422,
                "Token InfoSimples não configurado. "
                "Configure em Configurações → Chaves de API.",
            )
    """
    return resolve_api_key_detail(name, org_id).value


#: The managed keys that hold a manual provider choice.
VISION_PROVIDER_KEY = "llm_vision_provider"
EMBEDDING_PROVIDER_KEY = "llm_embedding_provider"
CHAT_PROVIDER_KEY = "llm_chat_provider"
RELEITURA_HABILITADA_KEY = "releitura_identidade_habilitada"
PERMUTA_PERCENTUAL_MODO_KEY = "permuta_percentual_modo"


def _resolve_provider_choice(
    key: str,
    org_id: Optional[str],
    *,
    store: Any = _UNSET,
    resolver: Callable[[str, Optional[str]], Optional[str]] = resolve_credential,
) -> str:
    """Which vendor this org picked for `key`. Always a valid option.

    The N=2 lift: `resolve_vision_provider` was the first manual switch and
    `resolve_embedding_provider` is the second, with identical semantics —
    read the setting, fall back to the spec default when unset OR unknown,
    and never hand an unroutable vendor name to the LLM stack. Copying it
    would have meant two places to fix the day a third switch appears.

    Falls back on an unknown stored value rather than raising: that can only
    happen if the row was written outside this product's validating write
    path, or if an option was RETIRED from the spec while an org still
    pointed at it. In both cases running on the documented default and
    SAYING SO in the log beats failing one layer down with a message about a
    missing key that was never the real problem.
    """
    spec = _SPECS_BY_NAME[key]
    default = spec.default or "openai"
    escolhido = (
        resolve_api_key_detail(key, org_id, store=store, resolver=resolver).value or ""
    ).strip()
    if not escolhido:
        return default
    if escolhido not in spec.allowed_values:
        logger.warning(
            "api_keys: %s=%r is not a known option %s — using %r",
            key, escolhido, spec.allowed_values, default,
        )
        return default
    return escolhido


def resolve_embedding_provider(
    org_id: Optional[str],
    *,
    store: Any = _UNSET,
    resolver: Callable[[str, Optional[str]], Optional[str]] = resolve_credential,
) -> str:
    """Which vendor generates this org's semantic vectors.

    THE consume seam for the embeddings switch. Never returns "anthropic" —
    it is not an option on this spec, because that API has no embeddings
    endpoint (see the spec's own note).
    """
    return _resolve_provider_choice(
        EMBEDDING_PROVIDER_KEY, org_id, store=store, resolver=resolver
    )


def resolve_vision_provider(
    org_id: Optional[str],
    *,
    store: Any = _UNSET,
    resolver: Callable[[str, Optional[str]], Optional[str]] = resolve_credential,
) -> str:
    """Which vendor this org transcribes scanned documents with.

    THE consume seam for the manual switch. Always returns a value from the
    spec's own option list, so a caller can hand it straight to
    `make_document_transcriber(provider=...)` without re-validating.

    `store` / `resolver` are the same two DI seams `resolve_api_key_detail`
    exposes, forwarded rather than re-invented: `resolver` is a BOUND
    DEFAULT there, so a test that monkeypatched this module's
    `resolve_credential` attribute would silently keep hitting the real
    chain and pass for the wrong reason.

    Falls back to the spec default when the setting was never saved OR when
    the stored value is not a known option. The second case can only happen
    if the row was written outside this product's write path (which
    validates) or if an option was RETIRED from the spec while an org still
    pointed at it — and in that case the honest move is to run on the
    documented default and say so in the log, not to hand an unroutable
    provider name to the LLM stack and fail one layer down with a message
    about a missing key.
    """
    return _resolve_provider_choice(
        VISION_PROVIDER_KEY, org_id, store=store, resolver=resolver
    )


def resolve_chat_provider(
    org_id: Optional[str],
    *,
    store: Any = _UNSET,
    resolver: Callable[[str, Optional[str]], Optional[str]] = resolve_credential,
) -> str:
    """Which vendor writes this org's certidão analyses.

    THE consume seam for the analysis switch, and deliberately NOT the same
    call as `resolve_vision_provider`: a certidão with a real text layer is
    analysed without any page ever being transcribed, so routing the analysis
    by the transcription switch would let a setting that did no work decide
    where the work went. Third caller of `_resolve_provider_choice`, which was
    generalised at N=2 for exactly this.
    """
    return _resolve_provider_choice(
        CHAT_PROVIDER_KEY, org_id, store=store, resolver=resolver
    )


def resolve_releitura_habilitada(
    org_id: Optional[str],
    *,
    store: Any = _UNSET,
    resolver: Callable[[str, Optional[str]], Optional[str]] = resolve_credential,
) -> bool:
    """Is this org's automatic re-read escalation on? Fourth caller of
    `_resolve_provider_choice` — same manual-switch shape as the three
    provider selectors above, just a boolean choice ("on"/"off") instead of
    a vendor name.

    `True` (on) is the documented default: an org that never touched this
    setting, or whose stored value is unrecognised, gets escalation ON,
    matching `documents.factory.make_identity_extractor`'s own
    `escalar_releitura=True` default.
    """
    return (
        _resolve_provider_choice(
            RELEITURA_HABILITADA_KEY, org_id, store=store, resolver=resolver
        )
        == "on"
    )


def resolve_permuta_percentual_modo(
    org_id: Optional[str],
    *,
    store: Any = _UNSET,
    resolver: Callable[[str, Optional[str]], Optional[str]] = resolve_credential,
) -> str:
    """'negociavel' (default) | 'rejeitar' -- what the permuta scorer does with an offer
    above the owner's stated percentual. Fifth caller of `_resolve_provider_choice`."""
    return _resolve_provider_choice(
        PERMUTA_PERCENTUAL_MODO_KEY, org_id, store=store, resolver=resolver
    )


def llm_key_provider(provider: str, org_id: Optional[str] = None) -> Optional[str]:
    """``LLMConfig.key_provider`` adapter — ready to wire, not wired.

    The seed's default key provider resolves ``f"{provider}_api_key"``
    through ``resolve_credential`` ALONE, so a key an operator saves in
    this product's own store is invisible to ``chat_completion`` until
    ``create_product_app(llm_config=...)`` is pointed here. This function
    is that one-line swap, kept in this module so wiring it is a change
    to ``main.py`` only (owned elsewhere this dispatch — see the delivery
    note's integration-notes).
    """
    return resolve_api_key(f"{provider}_api_key", org_id)
