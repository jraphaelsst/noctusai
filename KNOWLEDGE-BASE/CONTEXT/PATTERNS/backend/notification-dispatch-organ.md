# Notification dispatch organ — a product's notifications agent sends scheduled notices to its own staff

**Born 2026-11-30** (project one-agentic-ops, slice `sw-notificacoes-dispatcher`). Owner decision: each product has a
dedicated NOTIFICATIONS AGENT that specifies and sends all of that product's notifications. Social Wiring is first
(`notificacoes-sw`); its first job is agenda and task reminders to the org owner over WhatsApp and email.

## The rule

1. **A product's notifications are a catalog, kept as DATA** (`TipoNotificacao`). Each entry has: tipo, description,
   trigger, allowed channels, one pt-BR template per channel (email also needs an assunto), whether it is on by default,
   and its audience. Each tipo is also declared as a kind on core's owner catalog (see the
   [owner-notification catalog](owner-notification-catalog.md)), so there is one switch and one send ledger.
2. **Host features schedule; only the job sends.** Every feature goes through the single seam
   `NotificationScheduler.agendar(org, principal, quando, tipo, ref, canais, contexto=)`, plus `cancelar` and
   `reagendar` on the same ref. Scheduling is idempotent per `(org, idem_key)`.
3. **Recipients are internal staff only.** A principal is a user. Before sending, core's `org_memberships` must show
   an active membership. The org switch `ntf_config.modo` has three values:
   - `desligado`: nothing is sent.
   - `somente_dono` (the default): only the owner receives.
   - `equipe`: every active member receives.

   A lead or customer can never be a recipient.
4. **There is never a guessed address.** No preferences means the delivery fails as `sem_destino`. The
   recipient's quiet hours postpone a send and do not use up an attempt.
5. **Retries go only to the channels that failed.** A transient failure is rescheduled with exponential backoff.
   A permanent failure is not retried: an invalid number, unconfigured email, or a missing template field.
6. **Every step is an event** in `ntf_events`, which is append-only and guarded by a trigger:
   - agendada · reagendada · cancelada
   - em_envio · enviada and falhou, recorded per channel
   - suprimida (with a reason) · adiada · lida
   - preferencias_alteradas, which records field names only and never a number or an email
   - config_alterada (from → to)

   Every event carries the sender agent and who composed the message. This supports delivery rate per tipo/channel,
   time-to-send, and suppression reasons.

## Mechanism

| Piece | Where |
|---|---|
| Organ (config, types, catalog, sql, store Fake+Supabase ledger, scheduler, dispatcher, channels, policy, composer, guards) | `seed/lib/backend/noctusai_lib/domain/notification_dispatch/` |
| Registry entry `notification_dispatch` (render with `noctus.dev.render_organ_migration`) | `seed/framework/backend/noctusai_seed/organs.py` |
| RPCs, all `SECURITY DEFINER` and callable by the service role only: `ntf_agendar` · `ntf_transicionar` (compare-and-set on status + lease owner) · `ntf_reivindicar` (SKIP LOCKED lease claim, returns the next due time) · `ntf_salvar_preferencias` · `ntf_salvar_config` | `sql.py` |
| Channels (Protocol + Fake + Real + `make_channels`): `WahaWhatsAppChannel(client_for_org)` (the host picks the line) · `DigestEmailChannel` (`integrations.email.send_to_one`; dry-run counts as a permanent failure) | `channels.py` |
| Pacing: the seed notification pacer — one notification per >= 10 s per org line + channel (`org_line_key`), fleet-wide over Redis (replaced the `rate_limit` bucket `notificacoes`, burst 5, on 2026-11-30). It sits on top of the WAHA client's own `whatsapp` bucket | `domain/notification_catalog/pacing.py` |
| Composition seam: `TemplateComposer` (deterministic, the default) · `DelegatingComposer(agent, agent_key)`, which asks the notifications agent and falls back to the template | `composer.py` |
| SW wiring: catalog, `get_notification_scheduler()`, dispatcher job (30 s ticks behind an `IdleGate`, woken on scheduling), settings API `/api/notificacoes/envio/*`, migration `378_notification_dispatch.sql` | `products/social-wiring/backend/app/modules/notificacoes/` |

**WhatsApp line.** SW sends from the org's own line (Julia's), using `julia_linha.linha_da_org(org).waha_client(...)`.
That line goes from the client org to its own staff. This is not the same as the [owner line](owner-notification-catalog.md),
which is NoctusAI's own number sending to the *platform* owner.

## Anti-patterns

- A feature calling WAHA or email directly for a staff reminder. Schedule it instead, so it is switchable, measured,
  and paced.
- A `jsonb` list of "reminders sent" on the host row. The organ's events are the record.
- Defaulting an address from the user profile. Preferences are explicit, and a missing one is a named failure.
