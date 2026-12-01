"""Behaviour probes of the work-queue organ's guards (see `_organ_common.guards`): one per named CHECK, UNIQUE index and the
append-only trigger function. Run by `noctus.dev.verify_db_guards` in every product that rendered the migration.

The append-only TRUNCATE path is NOT probed in production on purpose: even a rolled-back TRUNCATE takes an ACCESS EXCLUSIVE
lock on the live events table; it is covered by `tests/domain/work_queue` on a throwaway Postgres instead.
"""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe


def work_queue_guard_probes(schema: str, *, prefix: str = "dem_") -> tuple[OrganGuardProbe, ...]:
    nv, dm, ev = f"{prefix}niveis", f"{prefix}demandas", f"{prefix}events"
    q_nv, q_dm, q_ev = f"{schema}.{nv}", f"{schema}.{dm}", f"{schema}.{ev}"
    declare = "v_dem uuid := gen_random_uuid();"

    def nivel(n: str = "1", rotulo: str = "'x'", prazo: str = "NULL") -> str:
        return f"INSERT INTO {q_nv} (org_id, nivel, rotulo, prazo_padrao_segundos) VALUES (v_org, {n}, {rotulo}, {prazo});"

    def demanda(**over: str) -> str:
        cols = {"id": "v_dem", "org_id": "v_org", "origem": "'sistema'", "solicitante_tipo": "'interno'", "descricao": "'probe'",
                "frente": "'probe'", "nivel": "1", **over}
        return f"INSERT INTO {q_dm} ({', '.join(cols)}) VALUES ({', '.join(cols.values())});"

    def evento(**over: str) -> str:
        cols = {"org_id": "v_org", "demanda_id": "v_dem", "evento": "'criada'", "ator_kind": "'sistema'",
                "situacao_para": "'aberto'", **over}
        return f"INSERT INTO {q_ev} ({', '.join(cols)}) VALUES ({', '.join(cols.values())});"

    def check(name: str, table: str, body: str, permitted: str, rationale: str) -> OrganGuardProbe:
        return OrganGuardProbe(guard_name=name, kind="check", requires=(table,), declare=declare, body=body,
                               permitted=permitted, rationale=rationale)

    fresh = "v_dem := gen_random_uuid();"
    append_msg = f"{ev} is append-only"
    return (
        # ── levels ──
        check(f"{nv}_nivel_range", nv, nivel("5"), "a level outside 1-4",
              "The queue has exactly four urgency levels; a fifth would never be listed nor defaulted."),
        check(f"{nv}_rotulo_nonblank", nv, nivel(rotulo="'  '"), "a level with a blank label",
              "A level the team cannot name is not a level they can triage by."),
        check(f"{nv}_prazo_positive", nv, nivel(prazo="0"), "a non-positive default deadline",
              "A zero/negative default makes every new demand late the moment it is created."),
        OrganGuardProbe(guard_name=f"uq_{nv}_nivel", kind="unique", requires=(nv,), declare=declare,
                        body=nivel() + "\n" + nivel(), permitted="the same level declared twice for one org",
                        rationale="One label + default per level: two rows would make the deadline default ambiguous."),
        # ── demands ──
        check(f"{dm}_origem_valid", dm, demanda(origem="'noc_bogus'"), "a demand from an unknown origem",
              "Origem is a closed enum: entries-by-origin counts must never meet a value they do not know."),
        check(f"{dm}_solicitante_tipo_valid", dm, demanda(solicitante_tipo="'noc_bogus'"), "an unknown solicitante_tipo",
              "Who asked is a closed enum: demand-by-requester metrics depend on it."),
        check(f"{dm}_assunto_tipo_valid", dm, demanda(assunto_tipo="'noc_bogus'"), "an unknown assunto_tipo",
              "What it is about is a closed enum (imovel | lead | campanha | outro)."),
        check(f"{dm}_descricao_nonblank", dm, demanda(descricao="'   '"), "a demand with a blank descricao",
              "A demand nobody can read is not actionable work."),
        check(f"{dm}_frente_shape", dm, demanda(frente="'Not A Slug'"), "a frente that is not a slug",
              "Frentes are stable identifiers the access gate matches on; free text would bypass the gate's grants."),
        check(f"{dm}_nivel_range", dm, demanda(nivel="9"), "a demand at a level outside 1-4",
              "The queue orders and defaults deadlines by the four levels only."),
        check(f"{dm}_situacao_valid", dm, demanda(situacao="'noc_bogus'"), "an unknown situacao",
              "Situacao is the projection of the event log; an unknown value cannot be reconciled."),
        check(f"{dm}_responsavel_kind_valid", dm, demanda(responsavel_kind="'noc_bogus'", responsavel_id="'x'"),
              "a responsavel of an unknown principal kind", "An owner is a user or an agent; anything else cannot act."),
        check(f"{dm}_responsavel_pair", dm, demanda(responsavel_kind="'user'"), "a responsavel kind without an id",
              "Half an owner is no owner: kind and id are set and cleared together."),
        OrganGuardProbe(guard_name=f"uq_{dm}_chave_origem", kind="unique", requires=(dm,), declare=declare,
                        body=demanda(chave_origem="'probe:1'") + f"\n{fresh}\n" + demanda(chave_origem="'probe:1'"),
                        permitted="two demands with the same producer key in one org",
                        rationale="A retried producer (webhook, routine period) must yield ONE demand, never a duplicate."),
        # ── events ──
        check(f"{ev}_evento_valid", ev, demanda() + "\n" + evento(evento="'noc_bogus'"), "an event of an unknown kind",
              "The intent vocabulary is closed: the diário and every measure read `evento`."),
        check(f"{ev}_ator_kind_valid", ev, demanda() + "\n" + evento(ator_kind="'noc_bogus'"), "an event by an unknown actor kind",
              "Every event names who did it: a user, an agent or the system."),
        check(f"{ev}_situacao_para_valid", ev, demanda() + "\n" + evento(situacao_para="'noc_bogus'"),
              "an event moving to an unknown situacao", "Reconciliation compares situacao_para with the row; it must be a real state."),
        OrganGuardProbe(guard_name=f"{ev}_append_only", kind="trigger", variant="update", requires=(dm, ev), declare=declare,
                        fragment=append_msg, body=demanda() + "\n" + evento() + f"\nUPDATE {q_ev} SET dados = '{{}}'::jsonb WHERE org_id = v_org;",
                        permitted="an UPDATE of a demand event",
                        rationale="The events are the diário de bordo and the audit of who did what: appended, never rewritten."),
        OrganGuardProbe(guard_name=f"{ev}_append_only", kind="trigger", variant="delete", requires=(dm, ev), declare=declare,
                        fragment=append_msg, body=demanda() + "\n" + evento() + f"\nDELETE FROM {q_ev} WHERE org_id = v_org;",
                        permitted="a DELETE of a demand event",
                        rationale="An erased event rewrites who handled a demand and when: events are never deleted."),
    )


__all__ = ["work_queue_guard_probes"]
