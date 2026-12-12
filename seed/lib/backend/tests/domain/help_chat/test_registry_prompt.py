"""help-chat on the prompt registry: a router mounted with `chave=` reads its prompt template AND its model + vendor from the
registry row per request (`prompt_e_modelo`), renders `{product_name}` / `{marcador}` / `{knowledge}` into it, and answers
503 `ia_nao_configurada` (never a guessed prompt) when the row is missing, inactive or has no `{knowledge}`.
Real seams only: the seed `FakePromptRegistry` injected through the router's `prompt_registry` seam."""
from __future__ import annotations

import json

import pytest

from noctusai_lib.domain.help_chat import (
    MARCADOR_CONCLUSAO,
    FakeHelpChatStore,
    HelpChatPromptInvalido,
    build_system_prompt,
    create_help_chat_router,
    render_system_prompt,
)
from noctusai_lib.domain.help_chat import service as help_chat_service
from noctusai_lib.integrations.prompt_registry import FakePromptRegistry, PromptEntry

from tests.domain.help_chat.conftest import AUTH_HEADER, FakeStream, build_harness

CHAVE = "suporte.ajuda_chat"
KNOWLEDGE = "## Como criar um negócio\nClique em 'Novo negócio' na tela Comercial."
TEMPLATE = "Ajuda do {product_name}. Marca {marcador}.\n--- base ---\n{knowledge}\n--- fim ---"


def _registry(prompt: str = TEMPLATE, *, modelo: str = "claude-sonnet-5", vendor: str = "anthropic", ativo: bool = True):
    return FakePromptRegistry([PromptEntry(
        chave=CHAVE, nome="Suporte: assistente de ajuda", descricao="d", vendor=vendor, modelo=modelo, prompt=prompt,
        ativo=ativo,
    )])


def _ask(harness) -> object:
    return harness.client.post("/api/ajuda/chat", json={"messages": [{"role": "user", "content": "oi"}]}, headers=AUTH_HEADER)


class TestReadsTheRegistryRow:
    def test_prompt_model_and_vendor_come_from_the_row(self, tmp_path):
        harness = build_harness(tmp_path, knowledge_text=KNOWLEDGE, chave=CHAVE, prompt_registry=_registry())
        assert _ask(harness).status_code == 200
        [call] = harness.stream.calls
        assert call["model"] == "claude-sonnet-5" and call["provider"] == "anthropic"
        assert call["messages"][0]["content"] == (
            f"Ajuda do IgIg. Marca {MARCADOR_CONCLUSAO}.\n--- base ---\n{KNOWLEDGE}\n--- fim ---"
        )
        assert harness.store.mensagens[-1]["modelo"] == "claude-sonnet-5"  # the stored reply names the model that answered

    def test_an_edit_in_the_registry_takes_effect_on_the_next_request(self, tmp_path):
        registry = _registry()
        harness = build_harness(tmp_path, knowledge_text=KNOWLEDGE, chave=CHAVE, prompt_registry=registry)
        _ask(harness)
        registry.atualizar(CHAVE, prompt="Novo texto {knowledge}", modelo="claude-haiku-4-5")
        _ask(harness)
        first, second = harness.stream.calls
        assert first["model"] == "claude-sonnet-5" and second["model"] == "claude-haiku-4-5"
        assert second["messages"][0]["content"] == f"Novo texto {KNOWLEDGE}"

    def test_continuation_round_uses_the_row_model(self, tmp_path):
        stream = FakeStream(chunks=(("parte 1",), ("parte 2",)), truncated=(True, False))
        harness = build_harness(tmp_path, knowledge_text=KNOWLEDGE, chave=CHAVE, prompt_registry=_registry(), stream=stream)
        _ask(harness)
        assert [c["model"] for c in harness.stream.calls] == ["claude-sonnet-5", "claude-sonnet-5"]
        assert harness.stream.calls[1]["messages"][0]["content"] == harness.stream.calls[0]["messages"][0]["content"]

    def test_the_legacy_preamble_through_the_registry_is_byte_identical(self, tmp_path):
        """Behaviour unchanged: the row seeded with the organ's former in-code text renders exactly what the in-code path did."""
        registry = _registry(help_chat_service._BEHAVIOUR_PREAMBLE_TEMPLATE, modelo="claude-haiku-4-5")
        harness = build_harness(tmp_path, knowledge_text=KNOWLEDGE, chave=CHAVE, prompt_registry=registry)
        _ask(harness)
        [call] = harness.stream.calls
        assert call["messages"][0]["content"] == build_system_prompt(product_name="IgIg", knowledge=KNOWLEDGE)


class TestRefusesWithoutAUsableRow:
    @pytest.mark.parametrize("registry", [
        FakePromptRegistry([]),  # not registered
        _registry(ativo=False),  # switched off in the UI
        _registry("Sem base nenhuma, {product_name}."),  # no {knowledge}: would invent the product
    ], ids=["missing", "inactive", "no-knowledge-placeholder"])
    def test_503_ia_nao_configurada_and_the_model_is_never_called(self, tmp_path, registry):
        store = FakeHelpChatStore()
        harness = build_harness(tmp_path, knowledge_text=KNOWLEDGE, chave=CHAVE, prompt_registry=registry, store=store)
        resp = _ask(harness)
        assert resp.status_code == 503
        assert resp.json()["code"] == "ia_nao_configurada"
        assert harness.stream.calls == []
        assert store.mensagens == []  # no orphan user turn for a request that never reached the model

    def test_unreadable_registry_is_503(self, tmp_path):
        registry = _registry()
        registry.falha = RuntimeError("db down")
        harness = build_harness(tmp_path, knowledge_text=KNOWLEDGE, chave=CHAVE, prompt_registry=registry)
        resp = _ask(harness)
        assert resp.status_code == 503 and resp.json()["code"] == "ia_nao_configurada"

    def test_an_invalid_chave_fails_at_mount(self, tmp_path):
        guia = tmp_path / "guia.md"
        guia.write_text(KNOWLEDGE, encoding="utf-8")
        with pytest.raises(ValueError):
            create_help_chat_router(
                product_name="X", product_slug="x", knowledge_path=guia, store=FakeHelpChatStore(),
                auth_dependency=lambda: None, org_id_from_auth=str, chave="Suporte Chat",
            )


class TestRenderSystemPrompt:
    def test_braces_typed_in_the_ui_are_text_not_a_crash(self):
        out = render_system_prompt('Use {"json": 1} e {outra}. {knowledge}', product_name="P", knowledge="K")
        assert out == 'Use {"json": 1} e {outra}. K'

    def test_placeholders_inside_the_knowledge_are_not_substituted(self):
        assert render_system_prompt("{knowledge}", product_name="P", knowledge="veja {product_name}") == "veja {product_name}"

    def test_template_without_knowledge_is_refused(self):
        with pytest.raises(HelpChatPromptInvalido):
            render_system_prompt("{product_name}", product_name="P", knowledge="K")


def test_sse_frames_are_json(tmp_path):
    harness = build_harness(tmp_path, knowledge_text=KNOWLEDGE, chave=CHAVE, prompt_registry=_registry())
    frames = [json.loads(line[len("data: "):]) for line in _ask(harness).text.splitlines() if line.startswith("data: ")]
    assert frames[-1] == {"done": True}
