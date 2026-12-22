"""Behaviour probes of every UNIQUE / CHECK the client portal DDL declares (see `_organ_common.guards`)."""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

_DECLARE = (
    "v_client uuid := gen_random_uuid(); v_client2 uuid := gen_random_uuid(); "
    "v_user uuid := gen_random_uuid(); v_session uuid := gen_random_uuid(); v_slot uuid := gen_random_uuid();"
)


def client_portal_guard_probes(schema: str) -> tuple[OrganGuardProbe, ...]:
    s = schema
    clients = "".join(
        f"INSERT INTO {s}.clients (id, org_id, name, status) VALUES ({v}, v_org, 'noc probe', 'ativo');\n" for v in ("v_client", "v_client2")
    )
    def account(client: str, user: str, status: str = "ativa", confirmed: str = "now()") -> str:
        return (f"INSERT INTO {s}.portal_accounts (org_id, client_id, user_id, status, confirmed_at) "
                f"VALUES (v_org, {client}, {user}, '{status}', {confirmed});\n")

    def invite(client: str, token: str, status: str = "pendente") -> str:
        return (f"INSERT INTO {s}.portal_invites (org_id, client_id, token_hash, status, expires_at) "
                f"VALUES (v_org, {client}, {token}, '{status}', now() + interval '1 day');\n")

    def session(var: str = "v_session") -> str:
        return (f"INSERT INTO {s}.client_sessions (id, org_id, client_id, starts_at, duration_min, status) "
                f"VALUES ({var}, v_org, v_client, now() + interval '3 days', 50, 'agendada');\n")

    def request(status: str, cols: str = "", vals: str = "") -> str:
        return (f"INSERT INTO {s}.reschedule_requests (org_id, client_id, session_id, session_starts_at, status{cols}) "
                f"VALUES (v_org, v_client, v_session, now() + interval '3 days', '{status}'{vals});\n")

    def slot(recurrence: str = "'semanal'", weekday: str = "0", minutes: str = "50", status: str = "'aberto'") -> str:
        return (f"INSERT INTO {s}.availability_slots (id, org_id, recurrence, weekday, start_time, duration_min, starts_on, status) "
                f"VALUES (v_slot, v_org, {recurrence}, {weekday}, '09:00', {minutes}, current_date, {status});\n")

    def probe(name: str, kind: str, table: str, body: str, permitted: str, why: str) -> OrganGuardProbe:
        return OrganGuardProbe(guard_name=name, kind=kind, requires=("clients", table), declare=_DECLARE,
                               body=body.rstrip(), permitted=permitted, rationale=why)

    return (
        probe("uq_portal_accounts_client", "unique", "portal_accounts",
              clients + account("v_client", "v_user") + account("v_client", "gen_random_uuid()"),
              "a second login on the same client", "Two logins on one client would let a second person read her sessions and diary."),
        probe("uq_portal_accounts_user", "unique", "portal_accounts",
              clients + account("v_client", "v_user") + account("v_client2", "v_user"),
              "one login linked to two clients", "The portal resolves the client from the login alone; two rows would be ambiguous."),
        probe("portal_accounts_status", "check", "portal_accounts", clients + account("v_client", "v_user", "outra"),
              "an unknown account status", "Access is decided by status = 'ativa'; an unknown value must never be stored."),
        probe("uq_portal_invites_token", "unique", "portal_invites",
              clients + invite("v_client", "'noc-probe'", "revogado") + invite("v_client2", "'noc-probe'"),
              "two invites with the same token hash", "One link must open exactly one client."),
        probe("uq_portal_invites_pendente", "unique", "portal_invites",
              clients + invite("v_client", "'noc-probe-1'") + invite("v_client", "'noc-probe-2'"),
              "two pending invites for one client", "A new link must kill the previous one; two live links double the exposure."),
        probe("portal_invites_status", "check", "portal_invites", clients + invite("v_client", "'noc-probe'", "outro"),
              "an unknown invite status", "Claiming is a compare-and-set on the status vocabulary."),
        probe("portal_accounts_confirmed", "check", "portal_accounts", clients + account("v_client", "v_user", "ativa", "NULL"),
              "an active account the staff never confirmed", "A stranger who got hold of a link would read a client's data."),
        probe("uq_clinician_grants_user", "unique", "clinician_grants",
              f"INSERT INTO {s}.clinician_grants (org_id, user_id) VALUES (v_org, v_user), (v_org, v_user);",
              "the same grant twice", "Revoking deletes one row; a twin would keep the reading right alive."),
        probe("portal_notices_status", "check", "portal_notices",
              f"INSERT INTO {s}.portal_notices (org_id, kind, bell_status) VALUES (v_org, 'conta_aguardando', 'outro');",
              "an unknown notice status", "The sender picks rows by this vocabulary; an unknown value would never be sent nor shown."),
        probe("portal_events_actor_kind", "check", "portal_events",
              f"INSERT INTO {s}.portal_events (org_id, actor_kind, kind) VALUES (v_org, 'outro', 'conta_suspensa');",
              "an unknown actor kind", "The history must say who acted: the client, the team or the system."),
        probe("uq_calendar_versions_org", "unique", "calendar_versions",
              f"INSERT INTO {s}.calendar_versions (org_id) VALUES (v_org), (v_org);",
              "two calendar versions for one org", "The counter is what stops two people being put into one hour; there can be only one."),
        probe("availability_slots_shape", "check", "availability_slots", slot(weekday="NULL"),
              "a weekly hour with no weekday", "It would never occur, or occur every day, depending on the reader."),
        probe("availability_slots_status", "check", "availability_slots", slot(status="'outro'"),
              "an unknown slot status", "An hour is offered only while `aberto`."),
        probe("availability_slots_hours", "check", "availability_slots", slot(minutes="0"),
              "an hour that lasts nothing", "An empty span overlaps nothing, so it would be offered over a taken hour."),
        probe("uq_availability_slot_exceptions", "unique", "availability_slot_exceptions",
              slot() + f"INSERT INTO {s}.availability_slot_exceptions (org_id, slot_id, occurrence_date) "
                       "VALUES (v_org, v_slot, current_date), (v_org, v_slot, current_date);",
              "the same exception twice", "Removing one date twice is one decision."),
        probe("uq_reschedule_requests_open", "unique", "reschedule_requests",
              clients + session() + request("aguardando_clinica") + request("aguardando_clinica"),
              "two open requests for one session", "Both could be confirmed, and the client would end up with two sessions."),
        probe("reschedule_requests_status", "check", "reschedule_requests", clients + session() + request("outro"),
              "an unknown request status", "The state machine moves by compare-and-set over this vocabulary."),
        probe("reschedule_requests_confirmed", "check", "reschedule_requests", clients + session() + request("confirmada"),
              "a confirmed request without its new session", "She would be told the session moved when it did not."),
        probe("reschedule_requests_proposed", "check", "reschedule_requests", clients + session() + request("aguardando_paciente"),
              "a counter-proposal without an hour", "She would be asked to accept nothing."),
    )


__all__ = ["client_portal_guard_probes"]
