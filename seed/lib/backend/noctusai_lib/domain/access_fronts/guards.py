"""Behaviour probes of the access-fronts organ's guards (see `_organ_common.guards`): every UNIQUE, CHECK and trigger the
generator emits, each tried with the exact write it exists to refuse."""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

from .sql import (
    CK_CONFIG_MODO, CK_EVENTS_KIND, CK_FRONTS_KEY, CK_FRONTS_LABEL, CK_GRANT_NIVEL, CK_PRINCIPAL_ID, CK_PRINCIPAL_KIND,
    CK_PROFILES_KEY, CK_PROFILES_LABEL, EVENTS_GUARD_FN, EVENTS_GUARD_MESSAGE, UQ,
)


def access_fronts_guard_probes(schema: str, *, prefix: str = "af_") -> tuple[OrganGuardProbe, ...]:
    p = prefix

    def tbl(name: str) -> str:
        return f"{schema}.{p}{name}"

    def front(key: str = "'permutas'", label: str = "'Permutas'") -> str:
        return f"INSERT INTO {tbl('fronts')} (org_id, key, label) VALUES (v_org, {key}, {label});"

    def profile(key: str = "'op'", label: str = "'Op'") -> str:
        return f"INSERT INTO {tbl('profiles')} (org_id, key, label) VALUES (v_org, {key}, {label});"

    def grant(nivel: str = "'read'") -> str:
        return f"INSERT INTO {tbl('profile_fronts')} (org_id, profile_key, front_key, nivel) VALUES (v_org, 'op', 'permutas', {nivel});"

    def principal(kind: str = "'agent'", pid: str = "'julia'") -> str:
        return (f"INSERT INTO {tbl('principals')} (org_id, principal_kind, principal_id, profile_key) "
                f"VALUES (v_org, {kind}, {pid}, 'op');")

    def config(modo: str = "'desligado'") -> str:
        return f"INSERT INTO {tbl('config')} (org_id, modo) VALUES (v_org, {modo});"

    def event(kind: str = "'modo_alterado'") -> str:
        return f"INSERT INTO {tbl('events')} (org_id, event) VALUES (v_org, {kind});"

    def probe(guard: str, kind: str, table: str, body: str, permitted: str, rationale: str, **kw) -> OrganGuardProbe:
        return OrganGuardProbe(guard_name=guard.format(p=p), kind=kind, requires=(f"{p}{table}",), body=body, permitted=permitted,
                               rationale=rationale, **kw)

    return (
        probe(UQ["fronts"][0], "unique", "fronts", front() + "\n" + front(), "the same front key twice in one org",
              "A front key names ONE front of the org: two rows would make every grant on it ambiguous."),
        probe(UQ["profiles"][0], "unique", "profiles", profile() + "\n" + profile(), "the same profile key twice in one org",
              "A profile key names ONE profile: principals bind to it by key."),
        probe(UQ["profile_fronts"][0], "unique", "profile_fronts", grant() + "\n" + grant("'write'"),
              "two grants of one front to one profile", "A profile holds a front at ONE level; two rows would contradict each other."),
        probe(UQ["principals"][0], "unique", "principals", principal() + "\n" + principal(),
              "one principal bound twice in one org", "A principal holds ONE profile in an org: two bindings make its access undecidable."),
        probe(UQ["config"][0], "unique", "config", config() + "\n" + config("'aplicar'"), "two mode rows for one org",
              "An org has ONE mode; two rows would let the gate read either."),
        probe(CK_FRONTS_KEY, "check", "fronts", front(key="'Bad Key'"), "a front key outside the slug shape",
              "Front keys are declared in code (nav items, require_front): a free-form key can never match one."),
        probe(CK_FRONTS_LABEL, "check", "fronts", front(label="'   '"), "a blank front label",
              "A nameless front cannot be shown in the admin screen or the nav."),
        probe(CK_PROFILES_KEY, "check", "profiles", profile(key="'Bad Key'"), "a profile key outside the slug shape",
              "Profile keys are referenced by bindings and URLs: one shape, no free text."),
        probe(CK_PROFILES_LABEL, "check", "profiles", profile(label="'   '"), "a blank profile label",
              "A nameless profile cannot be chosen by an admin."),
        probe(CK_GRANT_NIVEL, "check", "profile_fronts", grant("'admin'"), "a grant level outside read / write",
              "The decision only knows read and write: an unknown level would be silently treated as nothing."),
        probe(CK_PRINCIPAL_KIND, "check", "principals", principal(kind="'robot'"), "a principal kind outside user / agent",
              "Users and agents are decided differently (agents deny-by-default): an unknown kind has no rule."),
        probe(CK_PRINCIPAL_ID, "check", "principals", principal(pid="'  '"), "a blank principal id",
              "A binding with no identity could never be matched, only pile up."),
        probe(CK_CONFIG_MODO, "check", "config", config("'ligado'"), "a mode outside desligado / observar / aplicar",
              "An unknown mode would leave the gate's behaviour undefined."),
        probe(CK_EVENTS_KIND, "check", "events", event("'noc_bogus'"), "an event of an unknown kind",
              "The event vocabulary is closed: a measure over `event` must never meet a value it does not know."),
        probe(EVENTS_GUARD_FN, "trigger", "events", event() + f"\nUPDATE {tbl('events')} SET note = 'x' WHERE org_id = v_org;",
              "an UPDATE of an access-fronts event",
              "Events are the audit trail of who was given which access and when: appended, never rewritten.",
              fragment=EVENTS_GUARD_MESSAGE.format(p=p), variant="update"),
        probe(EVENTS_GUARD_FN, "trigger", "events", event() + f"\nDELETE FROM {tbl('events')} WHERE org_id = v_org;",
              "a DELETE of an access-fronts event",
              "An erased event rewrites who had access to what: events are never deleted.",
              fragment=EVENTS_GUARD_MESSAGE.format(p=p), variant="delete"),
    )


__all__ = ["access_fronts_guard_probes"]
