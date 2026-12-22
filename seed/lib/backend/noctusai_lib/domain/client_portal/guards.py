"""Behaviour probes of every UNIQUE / CHECK the client portal DDL declares (see `_organ_common.guards`)."""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

_DECLARE = (
    "v_client uuid := gen_random_uuid(); v_client2 uuid := gen_random_uuid(); "
    "v_user uuid := gen_random_uuid();"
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
    )


__all__ = ["client_portal_guard_probes"]
