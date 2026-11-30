"""Behaviour probes of the outbox organ's guards (see `_organ_common.guards`)."""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

from .sql import (
    CK_AUTOR, CK_EVENTS_KIND, CK_IDEM, CK_MOTIVO, CK_STATUS, CK_TENTATIVAS, EVENTS_GUARD_FN, EVENTS_GUARD_MESSAGE, UQ_IDEM,
)


def outbox_guard_probes(schema: str, *, prefix: str = "obx_") -> tuple[OrganGuardProbe, ...]:
    p = prefix
    msgs, events = f"{schema}.{p}mensagens", f"{schema}.{p}events"
    declare = "v_msg uuid;"

    def ins(*, idem: str = "'k1'", motivo: str = "'m'", autor: str = "'a'", status: str = "'pendente'", tentativas: str = "0") -> str:
        return (f"INSERT INTO {msgs} (org_id, destino, operacao, payload, idem_key, motivo, autor, status, tentativas) "
                f"VALUES (v_org, 'vista', 'lead.enviar', '{{}}'::jsonb, {idem}, {motivo}, {autor}, {status}, {tentativas}) "
                f"RETURNING id INTO v_msg;")

    def ev(evento: str = "enfileirada") -> str:
        return f"INSERT INTO {events} (org_id, mensagem_id, evento) VALUES (v_org, v_msg, '{evento}');"

    def check(guard: str, body: str, permitted: str, rationale: str) -> OrganGuardProbe:
        return OrganGuardProbe(guard_name=guard.format(p=p), kind="check", requires=(f"{p}mensagens",), declare=declare,
                               body=body, permitted=permitted, rationale=rationale)

    return (
        OrganGuardProbe(
            guard_name=UQ_IDEM.format(p=p), kind="unique", requires=(f"{p}mensagens",), declare=declare,
            body=ins() + "\n" + ins(),
            permitted="two messages with one idempotency key in one org",
            rationale="The idempotency key is what stops a re-delivered domain event from writing to the vendor twice.",
        ),
        check(CK_STATUS, ins(status="'noc_bogus'"), "a message in an unknown status",
              "The status vocabulary is closed: the drain and every measure over it must never meet a value it does not know."),
        check(CK_MOTIVO, ins(motivo="'   '"), "a message with no motivo",
              "Owner rule: nothing is written to a system we do not own without a reason (it becomes the vendor-side note)."),
        check(CK_AUTOR, ins(autor="''"), "a message with no autor",
              "Every external write is attributable: who (or which agent) asked for it."),
        check(CK_IDEM, ins(idem="'  '"), "a message with a blank idempotency key",
              "A blank key would make every message collide (or none): idempotency needs a real key."),
        check(CK_TENTATIVAS, ins(tentativas="-1"), "a negative attempt count",
              "Attempts count up from 0; a negative count would defeat the dead-letter threshold."),
        OrganGuardProbe(
            guard_name=CK_EVENTS_KIND.format(p=p), kind="check", requires=(f"{p}mensagens", f"{p}events"), declare=declare,
            body=ins() + "\n" + ev("noc_bogus"),
            permitted="an outbox event of an unknown kind",
            rationale="The event vocabulary is closed: the delivery history must only carry kinds the readers know.",
        ),
        OrganGuardProbe(
            guard_name=EVENTS_GUARD_FN.format(p=p), kind="trigger", variant="update", requires=(f"{p}mensagens", f"{p}events"),
            declare=declare, fragment=EVENTS_GUARD_MESSAGE.format(p=p),
            body=ins() + "\n" + ev() + f"\nUPDATE {events} SET nota = 'x' WHERE org_id = v_org;",
            permitted="an UPDATE of an outbox event",
            rationale="Events are the audit trail of what was sent to a vendor, when and why: appended, never rewritten.",
        ),
        OrganGuardProbe(
            guard_name=EVENTS_GUARD_FN.format(p=p), kind="trigger", variant="delete", requires=(f"{p}mensagens", f"{p}events"),
            declare=declare, fragment=EVENTS_GUARD_MESSAGE.format(p=p),
            body=ins() + "\n" + ev() + f"\nDELETE FROM {events} WHERE org_id = v_org;",
            permitted="a DELETE of an outbox event",
            rationale="An erased event rewrites history (what we told the vendor): events are never deleted.",
        ),
    )


__all__ = ["outbox_guard_probes"]
