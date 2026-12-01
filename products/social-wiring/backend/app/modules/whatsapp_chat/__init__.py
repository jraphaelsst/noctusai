"""`whatsapp_chat` -- the floating WhatsApp chat window with ONE person (slice sw-whatsapp-chat-janela, project one-agentic-ops).

A WhatsApp icon next to any lead, cliente or corretor opens a chat with that person: the history and the composer live in
the platform. The conversation storage is the EXISTING one (`conversation_messages` + `whatsapp_chats`, read by the
connection's `GET .../chats/{chat}/messages` + the SSE stream); this module adds:

  contato.py     the subject (`lead` | `cliente` | `corretor`) -> canonical E.164 -> WhatsApp chat id, and its frente
  repository.py  THE storage seam: every message write + the line config + the send ledger (encryption wraps it later)
  linhas.py      the line resolver: the principal's own session (team container) -> FALLBACK to the main SDR line
  service.py     open a conversation (line, opt-out, Julia state), send (opt-out gate, WAHA, store, pause Julia), and
                 an area inbox (`caixa`: the lines with that frente, or my SDR-fallback conversations from the area)
  router.py      `/api/whatsapp-chat/...`

Seam: `app/main.py` iterates `MODULES`; this module exposes `register()`. `/api/whatsapp-chat` is a unique literal prefix
with literal first segments only (`/conversa`, `/enviar`, `/caixas`, `/linhas`), so its position is free. No upload route, no job.
"""
from __future__ import annotations

from typing import Any


def register() -> Any:
    from app.main import ModuleRegistration
    from app.modules.whatsapp_chat.router import router

    return ModuleRegistration(routers=[router], standard_routers=())


__all__ = ["register"]
