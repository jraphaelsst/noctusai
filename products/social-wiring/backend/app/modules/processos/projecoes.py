"""Python twin of the SQL sync projection `social_wiring.processo_indice_apply` (migration 397) -- the Fake event store runs THIS, the
real one runs the SQL; `tests/modules/processos/test_projecao_gemea.py` feeds both the same events (reference = this function).
"""
from __future__ import annotations

from typing import Any, MutableMapping, Sequence

from noctusai_lib.domain.event_store import StoredEvent
from noctusai_lib.domain.record_access import RecordAccessConfig, register_projection as register_record_access

PROJECTION = "processo_indice"
TABLE = "processo_indice"
STREAM_TYPES = ("processo_venda",)
#: migration 434: who takes part in which sale (`envolvidos.aplicar_projecao` is the Python twin of `processo_envolvidos_apply`)
PROJECAO_ENVOLVIDOS = TABELA_ENVOLVIDOS = "processo_envolvidos"
# Migration 408: a sale OCCUPIES its property from the accept (or the reopening) until it is cancelled/refused/withdrawn (a closed one keeps it);
# the real index is UNIQUE (org_id, imovel_codigo) WHERE ocupa_imovel, so two concurrent accepts cannot both commit.
_OCUPAM = ("proposta_aceita", "processo_reaberto")
_LIBERAM = ("processo_cancelado", "proposta_recusada", "proposta_desistida", "proposta_preterida")
INDICE_IMOVEL_OCUPADO = "uq_processo_indice_imovel_ocupado"
_TERMINAIS = ("processo_encerrado", "processo_cancelado", "proposta_recusada", "proposta_desistida", "proposta_preterida")   # rev7 L15: + desistida


def apply_indice(events: Sequence[StoredEvent], table: MutableMapping[Any, Any]) -> None:
    for e in events:
        if e.event_type == "proposta_registrada":
            table.setdefault(e.stream_id, {
                "org_id": e.org_id, "processo_id": e.stream_id, "imovel_codigo": e.data.get("imovel_codigo"),
                "corretor_user_id": e.data.get("corretor_user_id"), "terminal": False, "ocupa_imovel": False, "arquivado": False, "ocupava_ao_arquivar": False, "versao": e.version,
                "criado_em": e.occurred_at, "atualizado_em": e.occurred_at})
            continue
        row = table.get(e.stream_id)
        if row is None:
            continue
        row["versao"], row["atualizado_em"] = max(row["versao"], e.version), e.occurred_at
        if e.event_type == "imovel_vinculado":                # migration 414: the property arrives later; the unique index applies from now on
            row["imovel_codigo"] = e.data.get("imovel_codigo")
            if row["ocupa_imovel"]:
                _exige_imovel_livre(table, row)
        if e.event_type in _TERMINAIS:
            row["terminal"] = True
        elif e.event_type == "processo_reaberto":
            row["terminal"] = False
        if e.event_type == "processo_arquivado":              # migration 409: holds nothing while archived; the stash remembers what it held
            if not row["arquivado"]:
                row["ocupava_ao_arquivar"], row["ocupa_imovel"], row["arquivado"] = row["ocupa_imovel"], False, True
        elif e.event_type == "processo_desarquivado":
            if row["arquivado"]:
                if row["ocupava_ao_arquivar"]:
                    _exige_imovel_livre(table, row)           # the unique index: restoring the hold fails if another sale took the property
                row["ocupa_imovel"], row["ocupava_ao_arquivar"], row["arquivado"] = row["ocupava_ao_arquivar"], False, False
        elif row["arquivado"]:                                # an occupy/release landing while archived (outside the API) only moves the stash
            if e.event_type in _OCUPAM:
                row["ocupava_ao_arquivar"] = True
            elif e.event_type in _LIBERAM:
                row["ocupava_ao_arquivar"] = False
        elif e.event_type in _OCUPAM:
            _exige_imovel_livre(table, row)
            row["ocupa_imovel"] = True
        elif e.event_type in _LIBERAM:
            row["ocupa_imovel"] = False


def _exige_imovel_livre(table: MutableMapping[Any, Any], row: dict[str, Any]) -> None:
    outro = next((r for r in table.values() if r is not row and r["org_id"] == row["org_id"] and r.get("ocupa_imovel")
                  and r["imovel_codigo"] is not None and r["imovel_codigo"] == row["imovel_codigo"]), None)
    if outro is not None:                  # the unique index: the second writer fails, es_append refuses (projection_failed)
        raise ValueError(f'duplicate key value violates unique constraint "{INDICE_IMOVEL_OCUPADO}"')


def registrar_projecoes_fake(store: Any) -> None:
    """Fake store only: the same sync projections migrations 397 and 434 register on the real one."""
    store.create_table(TABLE)
    err = store.register_projection(PROJECTION, handler=apply_indice, target=TABLE, stream_types=STREAM_TYPES, mode="sync")
    if err:
        raise RuntimeError(f"processo_indice projection refused: {err}")
    err = register_record_access(store, RecordAccessConfig(schema="social_wiring", stream_types=STREAM_TYPES))
    if err:
        raise RuntimeError(f"record_access projection refused: {err}")
    from .envolvidos import aplicar_projecao

    store.create_table(TABELA_ENVOLVIDOS)
    err = store.register_projection(PROJECAO_ENVOLVIDOS, handler=aplicar_projecao, target=TABELA_ENVOLVIDOS, stream_types=STREAM_TYPES, mode="sync")
    if err:
        raise RuntimeError(f"processo_envolvidos projection refused: {err}")
