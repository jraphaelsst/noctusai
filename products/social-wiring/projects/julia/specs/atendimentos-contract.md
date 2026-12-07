# Atendimentos (services) of one lead conversation - endpoint contract

Written first (contract-first), small on purpose. One conversation per lead stays; inside it the agent serves the lead in
numbered *atendimentos*. Nothing is stored for them: agents derives them from `agents.thread_participante_eventos`.

## Rule (owner decision 2026-12-07)

When the lead writes again to a thread:

| Participant state | Team wrote in the thread in the last 24 h | Result |
|---|---|---|
| `ativo` | any | answered in the same service |
| `encerrado` | any | NEW service, answered |
| `concluido`, `transferido`, `pausado` by a hand-off | < 24 h since the LATER of the hand-off and the last team message | silent; message stored; the person attending is notified |
| `concluido`, `transferido`, `pausado` by a hand-off | >= 24 h since that | NEW service, answered |
| `pausado` by a person's toggle (or the lead opted out) | any | silent, as before |

The team gets 24 h from the LATER of the hand-off / takeover moment and its last message (`role=humano`: a person, from
Conversas or typed on the phone). She never starts a service: no re-engagement follow-up for a handed-off conversation or a
service reopened after a hand-off (`REENGAJAR_APOS_ENTREGA`, off; "ainda"). Window = `JANELA_EQUIPE_PADRAO` (24 h, one constant, `app/channels/atendimentos.py`). Unreadable state fails closed.
A hand-off pause is told from a toggle pause by recorded data: `ator_tipo=agente` (any motivo except `seguranca`) or
`motivo=atendente_assumiu`; the toggle records `ator_tipo=usuario, motivo=toggle_sw`.

The reopen event is `de=<estado> para=ativo ator_tipo=sistema motivo=novo_atendimento:<n>:<estado anterior>`.

## agents (token-bound, scope `channel:status`)

`GET /api/channels/threads/{thread_id}/atendimentos` -> 200

```json
{"thread_id": "uuid",
 "retido_por": "agente | equipe | pausa_manual | ninguem | nenhum",
 "atendimentos": [{"numero": 1, "inicio": "iso", "fim": "iso|null", "abertura": "novo_lead|encerrado|concluido|transferido|pausado",
                   "motivo_fim": "code|null", "estado_fim": "concluido|transferido|encerrado|pausado|null"}]}
```
401 without credentials; 404 `thread_not_found` for a thread of another org / agent (no existence oracle).

## social-wiring (session, any org member)

`GET /api/whatsapp/connections/{connection_id}/chats/{chat_id}/atendimentos` -> `{"data": {thread_id, atendimentos[], retido_por, fonte}}`
with `fonte`: `agents` (live) | `indisponivel` (agents unreachable: empty list, UI draws nothing) | `nenhuma` (never served).
Read only; the browser never talks to agents.

## UI (Conversas)

Same ordered message list. With 2+ services, a divider above the first message of each service from the second on:
`Atendimento 2 · 07/12/2026` and, below it, how the previous one ended (`Atendimento 1 terminou em dd/mm/aaaa: <motivo>`).
One service = no divider (renders as before). The divider is an annotation: never gates the message list.
