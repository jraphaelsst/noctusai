"""The ONE way to store a document: `guardar(tipo, sujeitos, ...)` picks the owner box from the catalog.

Owner rule (2026-12-16): every document tipo has exactly one owner box (`fontes.CAIXA_DO_TIPO`) and a negotiation
reads from the boxes:

    pessoa      cliente_documentos      RG, CPF, estado civil, residência, renda/financiamento, certidões pessoais
    empresa     empresa_documentos      the company's own papers (Cartão CNPJ)
    imovel      imovel_documentos       matrícula, IPTU, certidões do imóvel, condomínio, planta
    negociacao  atendimento_documentos  only what exists because of THIS deal (ITBI, proposta/contrato do banco)

The screen a file came from never decides where it lives: the financing tab of a funnel card stores an IR on the
PERSON, and the deal it came from is kept as provenance (`cliente_documentos.atendimento_origem_id`). A tipo the
catalog does not classify, or a box whose subject is missing (an imóvel document with no imóvel), is refused loudly.

Every stored document appends one `documento_caixa_eventos` row (`documento_guardado`, which box, which tipo, which
subject): the telemetry of what lands where (migration 435).

The box stores (`documentos_service.upload_documento`, `imovel_hub.documentos_service.upload`, ...) are this seam's
back end: callers outside this module go through `guardar` (keeper `check_documento_grava_pela_caixa`).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional
from uuid import UUID

from noctusai_lib.domain.fact_log import FactLogConfig, SubjectColumn
from noctusai_lib.integrations.storage import StorageBackend
from noctusai_lib.primitives.exceptions import ValidationError_

from app.modules.card_hub.proveniencia import fontes
from app.services import table_reads

logger = logging.getLogger(__name__)

EVENTOS_TABLE = "documento_caixa_eventos"
LOTES_TABLE = "documento_caixa_lotes"

#: `documento_caixa_eventos` is a seed APPEND-ONLY FACT LOG (`noctusai_lib.domain.fact_log`, rendered into migration
#: 435): which box each stored / moved document landed in. The facts are the record; nothing explains them.
EVENTOS_LOG = FactLogConfig(
    schema="social_wiring",
    table=EVENTOS_TABLE,
    subject=(SubjectColumn("cliente_id"), SubjectColumn("por")),
    probe_row=(("tipo_evento", "'documento_guardado'"), ("caixa", "'pessoa'"), ("tipo_documento", "'rg'"),
               ("tabela", "'cliente_documentos'"), ("documento_id", "gen_random_uuid()")),
)
EVENTOS_COLUMNS: tuple[str, ...] = (
    "tipo_evento text NOT NULL CONSTRAINT documento_caixa_eventos_tipo_evento_check "
    "CHECK (tipo_evento IN ('documento_guardado', 'documento_movido'))",
    "caixa text NOT NULL CONSTRAINT documento_caixa_eventos_caixa_check "
    "CHECK (caixa IN ('pessoa', 'empresa', 'imovel', 'negociacao'))",
    "tipo_documento text NOT NULL",
    "tabela text NOT NULL",
    "documento_id uuid NOT NULL",
    "cliente_id uuid",
    "empresa_id uuid",
    "imovel_codigo text",
    "atendimento_id uuid",
    "origem_tabela text",
    "origem_documento_id uuid",
    "lote_id uuid",
    "duplicado boolean NOT NULL DEFAULT false",
    "por uuid",
)

#: `documento_caixa_lotes`: every CONFIRMED run of the move tool -- its scope (people, imóveis or todos) and its
#: counts. Telemetry only: nothing reads it to allow or refuse a run (owner 2026-12-18: "não quero criar regras que
#: dificultem o uso agora"). An append-only fact log.
LOTES_LOG = FactLogConfig(
    schema="social_wiring",
    table=LOTES_TABLE,
    subject=(SubjectColumn("por"),),
    probe_row=(("pessoas", "1"), ("documentos_movidos", "1")),
)
LOTES_COLUMNS: tuple[str, ...] = (
    "todos boolean NOT NULL DEFAULT false",
    "cliente_ids uuid[] NOT NULL DEFAULT '{}'",
    "imovel_codigos text[] NOT NULL DEFAULT '{}'",
    "pessoas integer NOT NULL CONSTRAINT documento_caixa_lotes_pessoas_check CHECK (pessoas >= 0)",
    "documentos_movidos integer NOT NULL CONSTRAINT documento_caixa_lotes_movidos_check CHECK (documentos_movidos >= 0)",
    "duplicados integer NOT NULL DEFAULT 0 CONSTRAINT documento_caixa_lotes_duplicados_check CHECK (duplicados >= 0)",
    "sem_imovel integer NOT NULL DEFAULT 0 CONSTRAINT documento_caixa_lotes_sem_imovel_check CHECK (sem_imovel >= 0)",
    "por uuid",
)

#: The table each box stores in.
TABELA_DA_CAIXA: dict[str, str] = {
    "pessoa": "cliente_documentos",
    "empresa": "empresa_documentos",
    "imovel": "imovel_documentos",
    "negociacao": "atendimento_documentos",
}


@dataclass(frozen=True)
class Sujeitos:
    """Who/what a document may belong to. Only the subject of its box is required; the others are provenance
    (e.g. the deal a person's document was uploaded on). `cliente_ids` of a deal plug in here later as a list."""

    cliente_id: Optional[UUID] = None
    empresa_id: Optional[UUID] = None
    imovel_codigo: Optional[str] = None
    atendimento_id: Optional[UUID] = None


@dataclass(frozen=True)
class Guardado:
    caixa: str
    tabela: str
    documento: dict


#: The subject each box needs, by attribute of `Sujeitos`.
_SUJEITO_DA_CAIXA: dict[str, str] = {
    "pessoa": "cliente_id",
    "empresa": "empresa_id",
    "imovel": "imovel_codigo",
    "negociacao": "atendimento_id",
}

_SUJEITO_ROTULO: dict[str, str] = {
    "cliente_id": "a pessoa",
    "empresa_id": "a empresa",
    "imovel_codigo": "o imóvel",
    "atendimento_id": "a negociação",
}


def caixa_de(tipo_documento: str, sujeitos: Sujeitos) -> str:
    """The box `tipo_documento` goes to, refusing an unclassified tipo or a missing subject (ValidationError_)."""
    try:
        caixa = fontes.caixa_do_tipo(tipo_documento)
    except fontes.TipoSemCaixa as exc:
        raise ValidationError_(str(exc), field="tipo_documento") from None
    campo = _SUJEITO_DA_CAIXA[caixa]
    if not getattr(sujeitos, campo):
        raise ValidationError_(
            f"{tipo_documento!r} é guardado na caixa '{caixa}' e precisa de {_SUJEITO_ROTULO[campo]} "
            f"({campo}); nenhum foi informado.",
            field=campo,
        )
    return caixa


async def guardar(
    client: Any,
    storage: StorageBackend,
    org_id: UUID,
    *,
    tipo_documento: str,
    sujeitos: Sujeitos,
    filename: str,
    content_type: str,
    data: bytes,
    enviado_por: Optional[UUID],
) -> Guardado:
    """Store one uploaded file in the box its tipo belongs to and record where it landed."""
    caixa = caixa_de(tipo_documento, sujeitos)
    comum = dict(filename=filename, content_type=content_type, data=data,
                 tipo_documento=tipo_documento, enviado_por=enviado_por)
    if caixa == "pessoa":
        from app.modules.card_hub import documentos_service  # noqa: PLC0415 - the box store; imports this module

        documento = await documentos_service.upload_documento(client, storage, org_id, sujeitos.cliente_id, **comum)
        if sujeitos.atendimento_id:
            table_reads.table(client, "cliente_documentos").update(
                {"atendimento_origem_id": str(sujeitos.atendimento_id)}
            ).eq("org_id", str(org_id)).eq("id", str(documento["id"])).execute()
            documento = {**documento, "atendimento_origem_id": str(sujeitos.atendimento_id)}
    elif caixa == "imovel":
        from app.modules.imovel_hub import documentos_service as imovel_docs  # noqa: PLC0415

        documento = await imovel_docs.upload(client, storage, org_id, sujeitos.imovel_codigo, **comum)
    elif caixa == "empresa":
        from app.modules.empresas import documentos_service as empresa_docs  # noqa: PLC0415

        if tipo_documento not in empresa_docs.TIPOS_DOCUMENTO:
            # NOC-REMEDIATE[documento-caixa-empresa]: the empresa entity (sócios, documents, numbers) is being built on
            # feat/sw-participantes-conjuges-empresas; its document types join this box there -- 2026-12-16
            raise ValidationError_(
                f"caixa empresa ainda não disponível para {tipo_documento!r}: por enquanto a empresa só guarda "
                f"{', '.join(empresa_docs.TIPOS_DOCUMENTO)}.",
                field="tipo_documento",
            )
        documento = await empresa_docs.upload(client, storage, org_id, sujeitos.empresa_id, **comum)
    else:
        from app.modules.card_hub import financiamento_service  # noqa: PLC0415

        documento = await financiamento_service.guardar_na_negociacao(
            client, storage, org_id, sujeitos.atendimento_id, **comum)
    tabela = TABELA_DA_CAIXA[caixa]
    registrar_guardado(client, org_id, caixa=caixa, tabela=tabela, tipo_documento=tipo_documento,
                       documento_id=documento["id"], sujeitos=sujeitos, por=enviado_por)
    return Guardado(caixa=caixa, tabela=tabela, documento=documento)


def registrar_guardado(
    client: Any, org_id: UUID, *, caixa: str, tabela: str, tipo_documento: str, documento_id: Any,
    sujeitos: Sujeitos, por: Optional[UUID],
) -> None:
    """Append the `documento_guardado` event. The file is already stored: a failed append is logged as an ERROR
    (the telemetry has a hole, the user's upload does not), never swallowed silently."""
    linha = {
        "org_id": str(org_id),
        "tipo_evento": "documento_guardado",
        "caixa": caixa,
        "tipo_documento": tipo_documento,
        "tabela": tabela,
        "documento_id": str(documento_id),
        "cliente_id": str(sujeitos.cliente_id) if sujeitos.cliente_id else None,
        "empresa_id": str(sujeitos.empresa_id) if sujeitos.empresa_id else None,
        "imovel_codigo": sujeitos.imovel_codigo,
        "atendimento_id": str(sujeitos.atendimento_id) if sujeitos.atendimento_id else None,
        "por": str(por) if por else None,
    }
    try:
        table_reads.table(client, EVENTOS_TABLE).insert(linha).execute()
    except Exception:  # noqa: BLE001 - the stored file must not be lost over its telemetry row
        logger.error("documento_caixas: evento documento_guardado não gravado (doc=%s, caixa=%s)",
                     documento_id, caixa, exc_info=True)


RPC_DA_VENDA = "documento_da_venda_para_caixa"


def gravar_recibo(client: Any, tabela: str, org_id: Any, row: dict) -> None:
    """The one writer of a checklist upload's row (`processo_documentos` / `pre_venda_documentos`): the RECEIPT of the
    upload, written pending before the bytes. Where the file lives is decided when it is confirmed (`guardar_da_venda`)."""
    table_reads.table(client, tabela).upsert({**row, "org_id": str(org_id)}, on_conflict="documento_id").execute()


def guardar_da_venda(
    client: Any, org_id: UUID, *, origem_tabela: str, documento_id: Any, tipo_documento: str, sujeitos: Sujeitos,
    movido: bool, por: Optional[Any],
) -> str:
    """File a confirmed checklist upload in the box of its tipo, by reference (same storage object): the box row, the
    pointer on the receipt and the event are ONE transaction (migration 438). Idempotent; returns the box row's id.
    `movido`: the file was already on the sale and its owner became known now."""
    caixa = caixa_de(tipo_documento, sujeitos)
    return str(client.rpc(RPC_DA_VENDA, {
        "p_org": str(org_id), "p_origem_tabela": origem_tabela, "p_origem": str(documento_id), "p_caixa": caixa,
        "p_tipo": tipo_documento, "p_cliente": str(sujeitos.cliente_id) if sujeitos.cliente_id else None,
        "p_empresa": str(sujeitos.empresa_id) if sujeitos.empresa_id else None, "p_codigo": sujeitos.imovel_codigo,
        "p_evento": "documento_movido" if movido else "documento_guardado", "p_por": str(por) if por else None,
    }).execute().data)


def arquivos_so_da_caixa(client: Any, org_id: UUID, documentos: list[dict]) -> list[dict]:
    """The `documentos` (box rows, by `id`) whose stored file nobody else needs. A checklist file is ONE storage object
    named by the box row and by the receipt of the sale / lead (migration 438): deleting the person or the company
    erases their box row, never the file a negotiation still shows. Call it BEFORE the delete."""
    ids = [str(d["id"]) for d in documentos]
    em_uso = {
        str(r["caixa_documento_id"])
        for tabela in ("processo_documentos", "pre_venda_documentos")
        for r in table_reads.in_batched_rows(
            client, tabela, org_id, "caixa_documento_id", ids,
            select="documento_id,caixa_documento_id,estado", order_col="documento_id",
        )
        if r.get("estado") != "removido"
    }
    return [d for d in documentos if str(d["id"]) not in em_uso]


__all__ = ["EVENTOS_COLUMNS", "EVENTOS_LOG", "EVENTOS_TABLE", "LOTES_COLUMNS", "LOTES_LOG", "LOTES_TABLE", "Guardado", "Sujeitos", "TABELA_DA_CAIXA", "arquivos_so_da_caixa", "caixa_de", "gravar_recibo", "guardar", "guardar_da_venda", "registrar_guardado"]
