"""Behaviour probes of the notification-dispatch organ's guards (see `_organ_common.guards`): every UNIQUE / CHECK /
trigger is proven by running the exact write it claims to refuse, inside a rolled-back transaction."""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

from .sql import (
    CK_CONFIG_MODO, CK_EVENTS_CANAL, CK_EVENTS_EVENTO, CK_NTF_CANAIS, CK_NTF_PRINCIPAL, CK_NTF_STATUS, CK_PREF_CANAIS,
    CK_PREF_PRINCIPAL, CK_PREF_WHATSAPP, EVENTS_GUARD_FN, EVENTS_GUARD_MESSAGE, UQ_CONFIG_ORG, UQ_IDEM, UQ_PREF_PRINCIPAL,
)


def notification_dispatch_guard_probes(schema: str, *, prefix: str = "ntf_") -> tuple[OrganGuardProbe, ...]:
    p = prefix
    n, pref, conf, ev = (f"{schema}.{p}{t}" for t in ("notificacoes", "preferencias", "config", "events"))

    def ntf(idem: str = "'k1'", status: str = "'agendada'", principal_kind: str = "'user'",
            canais: str = "ARRAY['whatsapp']::text[]") -> str:
        return (f"INSERT INTO {n} (org_id, tipo, principal_kind, principal_id, agendada_para, canais, status, idem_key) "
                f"VALUES (v_org, 'agenda.lembrete', {principal_kind}, 'u1', now(), {canais}, {status}, {idem});")

    def prf(principal_kind: str = "'user'", canais: str = "ARRAY['email']::text[]", whatsapp: str = "NULL") -> str:
        return (f"INSERT INTO {pref} (org_id, principal_kind, principal_id, canais, whatsapp_e164) "
                f"VALUES (v_org, {principal_kind}, 'u1', {canais}, {whatsapp});")

    def cfg(modo: str = "'somente_dono'") -> str:
        return f"INSERT INTO {conf} (org_id, modo) VALUES (v_org, {modo});"

    def evt(evento: str = "'agendada'", canal: str = "NULL") -> str:
        return f"INSERT INTO {ev} (org_id, evento, canal) VALUES (v_org, {evento}, {canal});"

    def probe(guard: str, kind: str, table: str, body: str, permitted: str, rationale: str, **kw) -> OrganGuardProbe:
        return OrganGuardProbe(guard_name=guard.format(p=p), kind=kind, requires=(f"{p}{table}",), body=body,
                               permitted=permitted, rationale=rationale, **kw)

    return (
        probe(UQ_IDEM, "unique", "notificacoes", ntf() + "\n" + ntf(), "the same idem_key scheduled twice in one org",
              "Scheduling is idempotent: a retried agenda save must never send the same reminder twice."),
        probe(UQ_PREF_PRINCIPAL, "unique", "preferencias", prf() + "\n" + prf(), "two preference rows for one principal",
              "One principal has one set of preferences: two rows make 'where do I send' ambiguous."),
        probe(UQ_CONFIG_ORG, "unique", "config", cfg() + "\n" + cfg(), "two switch rows for one org",
              "The org's kill switch is one row: two would let one say 'off' while the other says 'on'."),
        probe(CK_NTF_STATUS, "check", "notificacoes", ntf(status="'noc_bogus'"), "a notification in an unknown status",
              "The lifecycle is closed: a measure over status must never meet a value it does not know."),
        probe(CK_NTF_PRINCIPAL, "check", "notificacoes", ntf(principal_kind="'lead'"), "a notification for a non-internal principal",
              "Notifications go to internal staff (users) only -- never to a lead or a customer."),
        probe(CK_NTF_CANAIS, "check", "notificacoes", ntf(canais="ARRAY['sms']::text[]"), "a notification on an unknown channel",
              "Only the channels the organ can deliver exist; an unknown one would sit undeliverable forever."),
        probe(CK_PREF_PRINCIPAL, "check", "preferencias", prf(principal_kind="'lead'"), "preferences for a non-internal principal",
              "Preferences exist for internal staff only."),
        probe(CK_PREF_CANAIS, "check", "preferencias", prf(canais="ARRAY['sms']::text[]"), "a preference for an unknown channel",
              "A preferred channel the organ cannot deliver is a silent never-send."),
        probe(CK_PREF_WHATSAPP, "check", "preferencias", prf(whatsapp="'11 99999-9999'"), "a WhatsApp number that is not E.164",
              "Numbers are stored canonical (E.164) so the WAHA send never guesses a country or a ninth digit."),
        probe(CK_CONFIG_MODO, "check", "config", cfg(modo="'noc_bogus'"), "an unknown kill-switch mode",
              "The switch is closed (desligado | somente_dono | equipe): an unknown mode must not read as 'on'."),
        probe(CK_EVENTS_EVENTO, "check", "events", evt(evento="'noc_bogus'"), "an event of an unknown kind",
              "The event vocabulary is closed: every delivery metric counts known events."),
        probe(CK_EVENTS_CANAL, "check", "events", evt(canal="'sms'"), "an event on an unknown channel",
              "Per-channel delivery rates need a closed channel set."),
        probe(EVENTS_GUARD_FN, "trigger", "events", evt() + f"\nUPDATE {ev} SET motivo = 'x' WHERE org_id = v_org;",
              "an UPDATE of a notification event",
              "Events are the record of what was sent to whom and when: appended, never rewritten.",
              variant="update", fragment=EVENTS_GUARD_MESSAGE.format(p=p)),
        probe(EVENTS_GUARD_FN, "trigger", "events", evt() + f"\nDELETE FROM {ev} WHERE org_id = v_org;",
              "a DELETE of a notification event",
              "An erased event rewrites what the owner was told: events are never deleted.",
              variant="delete", fragment=EVENTS_GUARD_MESSAGE.format(p=p)),
    )


__all__ = ["notification_dispatch_guard_probes"]
