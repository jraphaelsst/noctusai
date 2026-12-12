"""Migration 134: the prompt-registry row `suporte.ajuda_chat` the help-chat bubble reads its prompt + model from."""
from __future__ import annotations

import re
from pathlib import Path

from noctusai_lib.testing.migrations import migration_sql

SQL = migration_sql(Path(__file__).resolve().parents[1] / "migrations", "seed_suporte_ajuda_chat")


def test_seeds_the_help_chat_prompt_registry_row_once_with_the_organs_former_text():
    """The help-chat bubble (core/assistant/social-wiring mount `chave="suporte.ajuda_chat"`) reads its prompt + model from
    this registry row. One-time seed (ON CONFLICT DO NOTHING; the UI owns it afterwards) carrying exactly the text and model
    the seed organ used in code, so behaviour is unchanged on the day it lands."""
    from noctusai_lib.domain.help_chat import service as help_chat_service

    m = re.search(
        r"INSERT INTO public\.plataforma_agentes \(chave, nome, descricao, vendor, modelo, prompt, capacidade\)\s*VALUES \(\s*"
        r"'suporte\.ajuda_chat',.*?'anthropic',\s*'claude-haiku-4-5',\s*\$prompt\$(.*?)\$prompt\$,\s*'chat'\s*\)\s*"
        r"ON CONFLICT \(chave\) DO NOTHING;",
        SQL, re.S,
    )
    assert m, "registry seed row for suporte.ajuda_chat"
    assert m.group(1) == help_chat_service._BEHAVIOUR_PREAMBLE_TEMPLATE
    assert "{knowledge}" in m.group(1)
