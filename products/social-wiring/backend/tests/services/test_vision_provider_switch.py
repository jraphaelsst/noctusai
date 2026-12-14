"""The manual OpenAI ↔ Anthropic switch for document transcription.

🔴 MANUAL, NOT A FALLBACK — that is the design, not an omission.
Nothing in this product moves an org from one vendor to the other on its
own. A silent switch would change which model transcribed a legal document
with no record that it happened, and "why does this matrícula read
differently from last month's" is not a question the logs could answer
afterwards. The operator picks in Settings → Chaves de API; the pick is
visible on the screen and in every failure message.

What is pinned here is the SEAM between the stored choice and the seed
transcriber: `resolve_vision_provider` must always hand
`make_document_transcriber(provider=...)` a value that vendor dispatch can
actually route, because a bad one surfaces much later as "no credential
resolved" — which reads like a missing key rather than a bad setting.
"""
from __future__ import annotations

import pytest

from noctusai_lib.integrations.documents.transcription import OCR_MODELS

from app.services.api_keys_store import (
    API_KEY_SPECS,
    MANAGED_API_KEYS,
    VISION_PROVIDER_KEY,
    get_spec,
    resolve_vision_provider,
)

ORG = "11111111-1111-1111-1111-111111111111"


def _resolvido_como(valor):
    """`resolve_vision_provider` with both tiers stubbed through its OWN DI
    seams: an explicit `store=None` skips the encrypted tier (no Fernet, no
    Supabase), and `resolver` stands in for the platform chain.

    Passed, not monkeypatched. `resolver` is a bound default inside
    `resolve_api_key_detail`, so patching this module's `resolve_credential`
    attribute leaves the real chain in place — the first version of this
    test did exactly that and reported `openai` for every input.
    """
    return lambda org_id: resolve_vision_provider(
        org_id, store=None, resolver=lambda name, org=None: valor
    )


class TestTheSwitchIsWiredEndToEnd:
    def test_both_vendors_are_managed_keys(self) -> None:
        """The switch is useless if the key it selects cannot be saved.

        `main.py` registers the product's encrypted store as tier 0 of
        `resolve_credential` and gates that on `get_spec(key) is not None`,
        so a vendor absent from the specs is a vendor whose UI-entered key
        is invisible to the transcriber.
        """
        assert "openai_api_key" in MANAGED_API_KEYS
        assert "anthropic_api_key" in MANAGED_API_KEYS

    def test_every_option_names_a_provider_the_seed_can_route(self) -> None:
        """🔴 The UI's options and the seed's model map must not drift.

        An option the seed has no model for would fall back to OpenAI's
        model name under a non-OpenAI provider — a 404 that reads like a
        broken key.
        """
        spec = get_spec(VISION_PROVIDER_KEY)
        assert spec is not None
        assert spec.allowed_values, "a choice with no options is not a choice"
        for provider in spec.allowed_values:
            assert provider in OCR_MODELS, provider
            assert get_spec(f"{provider}_api_key") is not None, provider

    def test_the_default_is_the_seeds_document_provider(self) -> None:
        """🔴 Owner directive 2026-09-22: OpenAI has no credit. An org that
        never saved this setting reads documents with Claude — and the spec
        takes that from the seed constant, never a literal, so the UI's
        "effective value" and the transcriber cannot disagree."""
        from noctusai_lib.integrations.documents.providers import (
            DEFAULT_DOCUMENT_PROVIDER,
        )

        spec = get_spec(VISION_PROVIDER_KEY)
        assert spec.default == DEFAULT_DOCUMENT_PROVIDER == "anthropic"
        assert spec.default in spec.allowed_values

    def test_the_option_labels_name_the_real_pinned_model(self) -> None:
        """The option description used to hand-type `claude-opus-5` — it must
        name whatever the seed actually pins."""
        spec = get_spec(VISION_PROVIDER_KEY)
        for option in spec.options:
            assert OCR_MODELS[option.value] in option.description, option.value

    def test_the_choice_is_not_stored_as_a_secret(self) -> None:
        """A masked provider name would show as `...ropic` on the screen
        that exists to tell the operator which vendor is live."""
        spec = get_spec(VISION_PROVIDER_KEY)
        assert spec.is_secret is False

    def test_only_the_deliberate_switches_are_choices(self) -> None:
        """Guards the frontend's branch: it renders a switch iff `options`
        is non-empty, so an API key that grew options would silently lose
        its write-only input.

        Five switches now, all deliberate and all non-secret: the vision
        one (which vendor transcribes scanned pages), the chat one (which
        vendor writes the certidão analysis), the embedding one (which
        vendor generates the permutas semantic vectors), and the re-read
        escalation one (whether a triggering identity read gets a second,
        stronger-model transcription before it is recorded — see
        `documents.releitura.deve_escalar`).

        They are separate specs because the capabilities do not line up
        across vendors OR across documents. The Anthropic API has no
        embeddings endpoint, so folding embeddings in would offer an option
        that cannot work. And a digitally-issued certidão has a text layer,
        so it is analysed without any page being transcribed — routing its
        analysis by the transcription switch would let a control that did no
        work decide where the work went. The escalation switch is WHETHER, not
        WHO — an on/off choice, not a vendor pick — so folding it into any of
        the other three would offer an option ("off") none of them mean.
        """
        com_opcoes = sorted(s.name for s in API_KEY_SPECS if s.options)
        assert com_opcoes == [
            "llm_chat_provider",
            "llm_embedding_provider",
            "llm_vision_provider",
            "permuta_percentual_modo",
            "releitura_identidade_habilitada",
        ]

    def test_no_secret_key_is_ever_a_choice(self) -> None:
        """The invariant the test above actually exists to protect, stated
        directly: a `is_secret` spec that grew options would be rendered as a
        dropdown and lose its password input entirely."""
        for spec in API_KEY_SPECS:
            assert not (spec.is_secret and spec.options), (
                f"{spec.name} é secreta E tem opções — a UI renderiza um "
                f"seletor e o campo de senha desaparece."
            )


class TestResolveVisionProvider:
    def test_unset_falls_back_to_the_documented_default(self) -> None:
        assert _resolvido_como(None)(ORG) == "anthropic"

    def test_an_explicit_openai_choice_is_still_honoured(self) -> None:
        """The default moved; the manual switch did not."""
        assert _resolvido_como("openai")(ORG) == "openai"

    def test_a_saved_choice_is_honoured(self) -> None:
        assert _resolvido_como("anthropic")(ORG) == "anthropic"

    def test_whitespace_around_a_saved_value_does_not_break_it(self) -> None:
        assert _resolvido_como("  anthropic\n")(ORG) == "anthropic"

    def test_an_unknown_value_degrades_to_the_default_loudly(self, caplog) -> None:
        """🔴 Degrade, but never silently.

        The write path validates, so this can only happen if a row was
        written around it or an option was retired while an org still
        pointed at it. Running on the documented default is the honest
        move; handing an unroutable name to the LLM stack would fail one
        layer down with a message about a missing key.
        """
        with caplog.at_level("WARNING"):
            assert _resolvido_como("cohere")(ORG) == "anthropic"
        assert "cohere" in caplog.text

    def test_an_org_less_call_still_answers(self) -> None:
        """The transcriber factory is also reachable from paths with no org
        (a sweep, a CLI); it must get a routable provider, not a crash."""
        assert _resolvido_como(None)(None) == "anthropic"


# ---------------------------------------------------------------------------
# The chat switch — who WRITES the analysis, as opposed to who READS the page
# ---------------------------------------------------------------------------


def _chat_resolvido_como(valor):
    """`resolve_chat_provider` with both tiers stubbed through its own DI
    seams — same reasoning as `_resolvido_como` above, including why the
    resolver is passed rather than monkeypatched."""
    from app.services.api_keys_store import resolve_chat_provider

    return lambda org_id: resolve_chat_provider(
        org_id, store=None, resolver=lambda name, org=None: valor
    )


class TestTheChatSwitchIsWiredEndToEnd:
    def test_every_option_names_a_provider_certidoes_can_route(self) -> None:
        """🔴 The UI's options and the analysis model map must not drift.

        Identical hazard to the vision switch's version of this test, one
        layer over: an option with no entry in `ANALYSIS_MODELS` falls back
        to OpenAI's model id under a non-OpenAI provider, which the API
        answers with a 404 that reads like a broken key.
        """
        from app.modules.certidoes.service import ANALYSIS_MODELS
        from app.services.api_keys_store import CHAT_PROVIDER_KEY

        spec = get_spec(CHAT_PROVIDER_KEY)
        assert spec.allowed_values, "a choice with no options is not a choice"
        for provider in spec.allowed_values:
            assert provider in ANALYSIS_MODELS, provider
            assert get_spec(f"{provider}_api_key") is not None, provider

    def test_the_default_matches_the_code_default(self) -> None:
        """Two defaults exist — the spec's and the module's — and they answer
        different callers. If they disagree, an org that never opened Settings
        is analysed by one vendor while the pre-flight checks the other's key.
        """
        from app.modules.certidoes.service import DEFAULT_ANALYSIS_PROVIDER
        from app.services.api_keys_store import CHAT_PROVIDER_KEY

        assert get_spec(CHAT_PROVIDER_KEY).default == DEFAULT_ANALYSIS_PROVIDER

    def test_unset_falls_back_to_the_documented_default(self) -> None:
        """Every consumer of this switch reads a document's text, so the
        seed's canonical document provider — not the fleet chat default."""
        assert _chat_resolvido_como(None)(ORG) == "anthropic"

    def test_a_saved_choice_is_honoured(self) -> None:
        assert _chat_resolvido_como("anthropic")(ORG) == "anthropic"

    def test_an_unknown_value_falls_back_rather_than_being_forwarded(self) -> None:
        """A retired or hand-written value must not reach the LLM stack: it
        would fail one layer down as a missing credential for a vendor that
        does not exist, instead of running on the documented default."""
        assert _chat_resolvido_como("mistral")(ORG) == "anthropic"

    def test_it_is_a_separate_setting_from_the_vision_switch(self) -> None:
        """The whole point of the third spec. If these ever became one key,
        an org could no longer read pages with the cheap vendor and write
        summaries with the strong one — and, worse, the switch would appear
        to govern certidões that never pass through transcription at all.
        """
        from app.services.api_keys_store import CHAT_PROVIDER_KEY

        assert CHAT_PROVIDER_KEY != VISION_PROVIDER_KEY
