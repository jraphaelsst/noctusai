# Help chat — the AI specialist bubble organ

A reusable **seed organ**: a floating chat bubble, present on every
authenticated page of a product, where the signed-in user talks to an AI
specialist that knows *that product* — its screens, mechanisms, rules — from
a single knowledge markdown file the product owns. Any product enables it
with one router-mount call plus a knowledge file. No product-specific
backend code required beyond that.

This directory (`noctusai_lib.domain.help_chat`) is the **backend** half.
The frontend organ is `HelpChatBubble` in
`seed/lib/frontend/src/components/help-chat/` (`@noctusai/lib`).

## Why "knowledge-only" (no customer-data access)

The assistant answers from the knowledge file ONLY — it never sees the
org's customers, deals, documents, or any other tenant data. This is a
deliberate, hard boundary: the backend never joins the LLM call to any
product table. It exists to explain the *product*, not to look things up
*in* the product. That keeps the LGPD story simple (no personal data ever
reaches the prompt) and makes the knowledge file the single place a product
maintains "what the assistant knows."

## Quick start (backend)

```python
# products/<slug>/backend/app/main.py (or a routers/help_chat_router.py)
from pathlib import Path

from noctusai_lib.domain.help_chat import create_help_chat_router, make_help_chat_store

from app.dependencies import coerce_org_uuid, get_current_user_org

help_chat_router = create_help_chat_router(
    product_name="IgIg",
    product_slug="igig",
    store=make_help_chat_store(client_fn=lambda: db.get_core_client()),
    knowledge_path=Path(__file__).parent / "help_chat_knowledge.md",
    auth_dependency=get_current_user_org,
    org_id_from_auth=lambda auth: str(coerce_org_uuid(auth[2])),
)
app.include_router(help_chat_router)
```

Mounts `POST /api/ajuda/chat` and `POST /api/ajuda/avaliacao` (the default `prefix="/api/ajuda"`).

`product_slug` and `store` are required: conversations are STORED (see
"Conversation storage" below). `store=make_help_chat_store(client_fn=...)` where
`client_fn` returns a service-role Supabase client bound to `public` (IgIg:
`database._db.get_core_client()`); tests inject `FakeHelpChatStore()`.

**The knowledge file is loaded ONCE, right here, at router-construction
time** — which for a product means at process startup (routers are built
at import/startup time). A missing or empty knowledge file raises
`HelpChatKnowledgeMissing` and **fails app startup** — by design. A help
chat that starts with zero knowledge would confidently invent answers,
which is worse than the feature being absent (CLAUDE.md §1 "no silent
errors" / "no confident zero").

### Env var

The Anthropic key is resolved through the seed's normal credential chain —
`ANTHROPIC_API_KEY` in the product's `.env` (or an `org_settings` /
`platform_settings` override; see `noctusai_lib.config.credentials.
resolve_credential`). No help-chat-specific env var exists. Without a key
configured, every request answers `503 {"code": "ia_nao_configurada"}`
instead of 500ing.

## The knowledge file

Plain markdown, any structure. The behavioural system prompt (built-in,
pt-BR) is prepended automatically; your file is appended verbatim as
`--- Base de conhecimento do {product_name} ---`. Write it the way you'd
brief a new support hire: screen names, button labels, business rules,
known limitations. The model is instructed to say "not covered, contact
support" rather than invent anything not in this file — so the file's
completeness IS the assistant's ceiling.

## Request / response contract

```
POST {prefix}/chat            (default prefix: /api/ajuda)
Authorization: <whatever auth_dependency requires>
Content-Type: application/json

{
  "messages": [
    {"role": "user", "content": "Como eu crio um negócio?"}
  ],
  "pagina_atual": "/comercial/negocios",  // optional — current route pathname
  "conversa_id": "<uuid>",                // one per conversation; server generates one if absent
  "contexto_tela": {                      // optional — Bia v0 screen context
    "tela": {"tipo": "processo", "id": "<uuid>"},   // tipo in TELA_TIPOS; id only for processo/lead
    "anexar_tela": true                              // false = person let the screen go
  }
}
```

`contexto_tela` carries ONLY `tela{tipo,id}`: an extra key (a `rotulo`, a `titulo`)
is a 422, and a `tipo`/`id` that does not fit the closed list is
`422 tela_invalida`. The label the model sees is derived server-side from a
static table (`contexto_tela.py`); the id is never put in the prompt. Absent =
today's behaviour, byte for byte. The SSE frame vocabulary shared with the
Bia stream lives in `frames.py` (TS twin: `screen-context/frames.ts`).

Response: `text/event-stream`. Every event is a single `data:` JSON line —
no custom `event:` types:

```
data: {"delta": "Para criar um "}

data: {"delta": "negócio, clique em..."}

data: {"encerrado": true}   // only when the model judged the attendance concluded

data: {"done": true}
```

`encerrado` is emitted ONLY on a clean completion, immediately before `done`
— never in a stream that carries an `error` frame. The model signals it by
ending its reply with the marker `[[ATENDIMENTO_CONCLUIDO]]` (the preamble
allows it only when the need is resolved and the person has nothing else);
`MarcadorFilter` strips the marker from the streamed AND stored text, even
when it straddles chunk boundaries.

**Long answers are never silently cut.** Each model round is capped at
`MAX_TOKENS_POR_RODADA` (4096). When the provider reports the reply hit that
cap (`StreamOutcome.truncated`), the router asks the model to continue from
where it stopped and streams the rest as more `delta` frames — up to
`max_continuations` (default 2) extra rounds, invisible to the client. Only if
the reply is STILL cut off after the last round does the stream carry one
extra frame before `done`:

```
data: {"truncated": true}
```

The bubble then tells the user the answer was cut short and offers a
"Continuar resposta" button. (2026-10-01: a 1200-token cap cut an IgIg
orçamento walkthrough mid-section and still sent `done`.)

or, if the seam fails **mid-stream** (the one failure shape that cannot
become an HTTP status once bytes are already flowing):

```
data: {"error": {"code": "ia_indisponivel", "message": "O provedor de IA não respondeu. Tente novamente em instantes."}}
```

### Error mapping

| When | HTTP status | `code` |
|---|---|---|
| No Anthropic key configured | 503 | `ia_nao_configurada` |
| Org's monthly LLM budget exhausted | 429 | `orcamento_ia_excedido` |
| Per-user rate limit exceeded (default 20/min) | 429 | `limite_de_mensagens` |
| Anthropic API error / timeout | 502 | `ia_indisponivel` |
| Request body fails validation (unknown field, empty `messages`, non-`user` last message, too many turns, message too long) | 422 | validation-specific code |
| Missing/invalid auth | 401 | — |

A failure **before** the first streamed chunk answers as a real HTTP status
(the table above). A failure **after** streaming has started degrades to
an in-band SSE `error` event with the same `code`/`message` shape — the
frontend organ treats either shape as "show this error, offer retry."

## Configuration knobs

All keyword-only on `create_help_chat_router(...)`:

| Param | Default | What |
|---|---|---|
| `product_name` | — (required) | Used in the behavioural preamble. |
| `knowledge_path` | — (required) | `Path` to a markdown file, or a zero-arg `Callable[[], str]`. |
| `auth_dependency` | — (required) | The product's FastAPI auth dependency — same seam as `card_hub_routers`. |
| `org_id_from_auth` | — (required) | `(auth_value) -> org_id`. |
| `user_id_from_auth` | `org_id_from_auth` | `(auth_value) -> user_id`, keys the rate limit. Omit for per-org limiting. |
| `chave` | `None` | **Use this.** The prompt-registry row (`public.plataforma_agentes`) holding the prompt template + model + vendor, read per request via `prompt_e_modelo`; `model`/`provider` are then ignored. Missing/inactive row or no `{knowledge}` placeholder -> 503 `ia_nao_configurada`. The suporte bubble uses `suporte.ajuda_chat`. |
| `prompt_registry` | process registry | Test seam (`FakePromptRegistry`). |
| `model` | `"claude-haiku-4-5"` | Legacy path only (no `chave`). Cheap/fast, conversation-optimized. Override for a more demanding assistant. |
| `provider` | `"anthropic"` | Passed straight to the seed LLM stack. |
| `max_turns` | `200` | Abuse bound on messages per request (422 `limite_de_turnos` above). NOT the window: the server fits a longer history itself. |
| `max_history_tokens` | `24000` | Estimated-token budget for prior turns; older turns are dropped server-side (`context_window.fit_history`), never a 422. |
| `max_chars_per_message` | `4000` | Per-message length cap (422 above). |
| `rate_limit` | `20` | Requests/minute per user (429 above, `limite_de_mensagens`). |
| `prefix` | `"/api/ajuda"` | Router prefix. |

## Conversation storage and rating

Owner decisions (2026-10-07): the FULL text of every turn is stored, kept
forever, readable ONLY by the NoctusAI platform team. Migration
`products/core/backend/migrations/069_help_chat_conversas.sql` creates
`public.help_chat_conversas` (id = `conversa_id`, `produto`, `org_id`,
`user_id`, timestamps, `motivo_encerramento`, `nota`, `comentario`) and
`public.help_chat_mensagens` (role, text, page, model, latency, `truncated`,
`parcial`) with RLS ON, NO policies and grants revoked from anon/authenticated
— only the service role (the store's client) can read or write.

- The user turn is stored on request; the assistant reply when the stream ends
  (a mid-stream error or a client disconnect stores the partial reply with
  `parcial=true`).
- A store failure never breaks the answer: it is logged at ERROR with org and
  conversa ids (never text) and the stream goes on. A `conversa_id` already
  owned by another user is not written to (same logged failure).
- `POST {prefix}/avaliacao` `{conversa_id, nota 1..5, comentario<=1000,
  motivo concluido|inatividade}` -> 204, upsert (last rating wins); 404
  `conversa_nao_encontrada` for a conversation that is not the caller's; 503
  `avaliacao_indisponivel` when the store is down.
- `NOC-REMEDIATE[help-chat-retention]`: no purge job yet (kept forever).

## Answer style (the preamble)

With `chave` the preamble is the registry row's text (edited in the registry UI, no deploy); placeholders
`{product_name}`, `{marcador}`, `{knowledge}` (mandatory) are filled by `render_system_prompt`. The in-code
constant below is the legacy path and the row's one-time seed content (seeded by core migration 134).

`_BEHAVIOUR_PREAMBLE_TEMPLATE` is tuned against real questions from
non-technical staff on a phone: hard format rules (no headings/tables/rules/
emoji, <=5 steps, bold only for button names, ~80 words, one question at a
time), worked examples, and a closing reminder AFTER the knowledge block —
without those Haiku answered with 450-word markdown reports. The knowledge
file itself is markdown-heavy; the preamble tells the model not to imitate it.
Changing the preamble: re-run a multi-question harness (vague questions,
"obrigada", a "detalha" follow-up) on the product's model before shipping.

## What this organ does NOT do

- **Never logs message text** — only ids/sizes/latency/usage. The text lives
  in the store, not in log lines.
- **Never accesses customer/tenant data** — only the knowledge file + the
  conversation itself reach the prompt.
- **No non-streaming fallback** — the seed's `chat_completion_stream` seam
  streams for every registered provider (confirmed for `anthropic`, the
  default), so the "if streaming isn't available" branch the brief asked
  us to consider never triggers today. If a future provider genuinely
  cannot stream, `stream_fn` (a router-factory parameter) is the seam to
  swap for a `chat_completion`-backed non-streaming implementation without
  touching the router's request/response contract.

## Anthropic prompt caching

This organ calls `noctusai_lib.integrations.llm.build_cached_messages(...,
provider="anthropic")`, which marks the system message
`"cache_control": {"type": "ephemeral"}` — the sanctioned seed idiom (see
`products/igig/backend/app/services/assistente.py` for the same call
shape). `AnthropicProvider._split_system_and_messages` (the helper both
`chat_completion` and `chat_completion_stream` use to build the Anthropic
SDK call) translates that marker into Anthropic's content-block system
shape — `[{"type": "text", "text": ..., "cache_control": {...}}]` — so the
knowledge file (the stable, repeated-per-request part of every prompt this
organ sends) IS written to Anthropic's prompt cache, and every subsequent
turn in the same conversation reads it back at cache-hit pricing/latency.
Fixed by `7477a639d` (2026-09-28) — previously the helper read only the
system message's `content` string and silently dropped `cache_control`, so
no Anthropic consumer, this organ included, ever got the benefit. Covered
end-to-end (help-chat's own system prompt through the provider's
translation seam, not just each half in isolation) by
`TestBuildConversationMessagesReachesAnthropicProvider` in
`tests/domain/help_chat/test_service.py`; the provider-level translation
itself is pinned by `tests/integrations/llm/test_anthropic_prompt_cache.py`.
