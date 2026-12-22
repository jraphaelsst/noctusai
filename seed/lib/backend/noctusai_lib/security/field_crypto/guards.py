"""Behaviour probes of every guard the field_crypto DDL declares (see `domain/_organ_common/guards.py`)."""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

_LEDGER = "cripto_fragmentacoes is append-only"


def field_crypto_guard_probes(schema: str) -> tuple[OrganGuardProbe, ...]:
    s = schema
    kek = (f"INSERT INTO {s}.cripto_chaves_org (org_id, versao, kek_wrapped, mk_versao) VALUES (v_org, 1, 'wrap:v1:probe', 'probe');\n")
    vault = kek + (f"INSERT INTO {s}.cripto_cofres (id, org_id, tipo, dek_wrapped, kek_versao) "
                   "VALUES (v_cofre, v_org, 'pessoa', 'wrap:v1:probe', 1);\n")
    ledger = vault + (f"INSERT INTO {s}.cripto_fragmentacoes (id, cofre_id, org_id, motivo, fragmentado_em) "
                      "VALUES (gen_random_uuid(), v_cofre, v_org, 'noc probe', now());\n")

    def probe(name: str, kind: str, table: str, body: str, permitted: str, why: str, *, fragment: str = "", variant: str = "") -> OrganGuardProbe:
        return OrganGuardProbe(guard_name=name, kind=kind, requires=("cripto_chaves_org", "cripto_cofres", table), body=body, permitted=permitted,
                               rationale=why, fragment=fragment, declare="v_cofre uuid := gen_random_uuid();", variant=variant)

    return (
        probe("cripto_cofres_fragmentado_sem_dek", "check", "cripto_cofres",
              kek + f"INSERT INTO {s}.cripto_cofres (id, org_id, tipo, kek_versao) VALUES (v_cofre, v_org, 'pessoa', 1);",
              "a vault with neither a key nor a shred date", "A vault without its key looks shredded but is in no ledger."),
        probe("cripto_cofres_guard", "trigger", "cripto_cofres", vault + f"DELETE FROM {s}.cripto_cofres WHERE id = v_cofre;",
              "DELETE of a vault", "A deleted vault leaves unreadable data and no record of why.",
              fragment="cripto_cofres rows are never deleted", variant="delete"),
        probe("cripto_cofres_guard", "trigger", "cripto_cofres",
              vault + f"UPDATE {s}.cripto_cofres SET dek_wrapped = NULL, fragmentado_em = now() WHERE id = v_cofre;\n"
                      f"UPDATE {s}.cripto_cofres SET dek_wrapped = 'wrap:v1:again', fragmentado_em = NULL WHERE id = v_cofre;",
              "writing a key back into a shredded vault", "Erasure is final: a restored key would make erased data readable.",
              fragment="is shredded and can never be written again", variant="shredded"),
        probe("cripto_fragmentacoes_append_only", "trigger", "cripto_fragmentacoes",
              ledger + f"DELETE FROM {s}.cripto_fragmentacoes WHERE cofre_id = v_cofre;",
              "DELETE of a shred record", "The ledger is replayed after a restore: a lost row brings erased data back.", fragment=_LEDGER),
        probe("cripto_fragmentacoes_refuse_truncate", "trigger", "cripto_fragmentacoes", f"TRUNCATE {s}.cripto_fragmentacoes;",
              "TRUNCATE of the shred ledger", "The ledger is replayed after a restore: a lost row brings erased data back.", fragment=_LEDGER),
    )


__all__ = ["field_crypto_guard_probes"]
