"""`certidao_eventos` -- the permanent history of every certidão (migration 442).

One immutable row per thing that happened to a consulta or to one of its certidões: created, status changed,
cancelled, reprocessed, filled, linked, deleted, restored, purged. Each row SNAPSHOTS whose certidão it was
(name, document, type), so it still answers after the 30-day purge removes the row and the PDF.

WHO WRITES IT: triggers on `certidao_consultas` / `certidao_resultados`, in the same transaction as the change.
About forty call sites write those tables; a trigger covers all of them, the purge job and any future one.
Nothing in the application inserts here.

WHO DID IT: the service-role client carries no user, so the writers say it on the row:
  * creation -> `created_by`; deletion -> `excluida_por`; a human's fill/confirmation -> `confirmado_por`;
  * cancel / reprocess / restore -> `campos_acao(...)`, merged into the SAME update. The trigger reads it only when
    `acao_em` changed in that update, so a later system write is never attributed to the last person.
  * none of them -> `por` NULL, `ator` = 'sistema' (background processing, the purge job).

The table is the seed fact-log render of `EVENTOS_LOG`: UPDATE / DELETE / TRUNCATE are refused for everyone;
`certidao_eventos_erase_subject` is the only deletion (an LGPD erasure request), and it is itself logged.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from noctusai_lib.domain.fact_log import FactLogConfig, SubjectColumn

EVENTOS_TABLE = "certidao_eventos"

EVENTOS_LOG = FactLogConfig(
    schema="social_wiring",
    table=EVENTOS_TABLE,
    subject=(SubjectColumn("consulta_id"), SubjectColumn("cliente_id"), SubjectColumn("documento", "text")),
    probe_row=(("tipo_evento", "'consulta_criada'"), ("ator", "'sistema'")),
)

TIPOS_EVENTO: tuple[str, ...] = (
    "estado_inicial",
    "consulta_criada", "consulta_status_alterado", "consulta_atualizada", "consulta_excluida",
    "consulta_restaurada", "consulta_expurgada",
    "certidao_criada", "certidao_status_alterado", "certidao_atualizada", "certidao_cancelada",
    "certidao_reprocessada", "certidao_excluida", "certidao_restaurada", "certidao_expurgada",
)

EVENTOS_COLUMNS: tuple[str, ...] = (
    "tipo_evento text NOT NULL CONSTRAINT certidao_eventos_tipo_evento_check CHECK (tipo_evento IN ("
    + ", ".join(f"'{t}'" for t in TIPOS_EVENTO) + "))",
    "consulta_id uuid NOT NULL",
    "resultado_id uuid",
    "nome text",
    "documento text",
    "cliente_id uuid",
    "empresa_id uuid",
    "atendimento_parte_id uuid",
    "origem text",
    "tipo_certidao text",
    "status text",
    "resultado text",
    "por uuid",
    "ator text NOT NULL CONSTRAINT certidao_eventos_ator_check CHECK (ator IN ('usuario', 'sistema'))",
    "dados jsonb NOT NULL DEFAULT '{}'::jsonb",
    "ocorrido_em timestamptz NOT NULL DEFAULT now()",
)

#: The user actions a column of their own does not already name.
ACOES: tuple[str, ...] = ("cancelar", "reprocessar", "restaurar")


def campos_acao(acao: str, usuario_id: Any) -> dict:
    """The columns that tell the history trigger WHO did `acao`. Merge into the update that performs it."""
    if acao not in ACOES:
        raise ValueError(f"unknown certidão action: {acao!r}")
    return {
        "acao": acao,
        "acao_por": str(usuario_id) if usuario_id else None,
        "acao_em": datetime.now(timezone.utc).isoformat(),
    }


__all__ = ["ACOES", "EVENTOS_COLUMNS", "EVENTOS_LOG", "EVENTOS_TABLE", "TIPOS_EVENTO", "campos_acao"]
