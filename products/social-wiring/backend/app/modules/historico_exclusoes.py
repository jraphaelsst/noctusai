"""`registros_excluidos` -- what was deleted, kept after the delete (migration 443).

Deleting a cliente removed the person and, by cascade, every atendimento, contract, document, note and access log
hanging from them, with nothing left to say what had been there. Owner, 2026-12-21: everything done on the
platform must stay traceable.

WHO WRITES IT: one AFTER DELETE trigger (`registrar_exclusao`) on every table of `TABELAS`, in the same transaction
as the delete. A cascade fires it on each child row too, so one cliente delete leaves one row per row it took with
it. Nothing in the application inserts here.

WHAT IT KEEPS: the whole deleted row (`dados`), its table and id, and the cliente / atendimento / lead / empresa it
belonged to, so "everything that was this person's" is one query.

WHO DID IT: the service-role client carries no user to the database, so the row does not say. The request that
deleted it is in `public.audit_logs` (user, route, path params) at the same instant.

NOT HERE, on purpose: tables purged for LGPD or by retention (matrícula text, WhatsApp, webhook and idempotency
tables). Keeping a copy of those would undo the purge.

The table is the seed fact-log render of `EXCLUSOES_LOG`: UPDATE / DELETE / TRUNCATE are refused for everyone;
`registros_excluidos_erase_subject` (by cliente, table + id, ...) is the only deletion, and it is itself logged.
"""
from __future__ import annotations

from noctusai_lib.domain.fact_log import FactLogConfig, SubjectColumn

EXCLUSOES_TABLE = "registros_excluidos"

EXCLUSOES_LOG = FactLogConfig(
    schema="social_wiring",
    table=EXCLUSOES_TABLE,
    subject=(
        SubjectColumn("cliente_id"),
        SubjectColumn("tabela", "text"),
        SubjectColumn("registro_id"),
        SubjectColumn("lead_id"),
        SubjectColumn("empresa_id"),
    ),
    probe_row=(("dados", "'{}'::jsonb"),),
)

EXCLUSOES_COLUMNS: tuple[str, ...] = (
    "tabela text NOT NULL",
    "registro_id uuid",
    "cliente_id uuid",
    "atendimento_id uuid",
    "lead_id uuid",
    "empresa_id uuid",
    "dados jsonb NOT NULL",
    "excluido_em timestamptz NOT NULL DEFAULT now()",
)

#: The tables whose deleted rows are kept. Roots a user deletes, then what their delete cascades to.
TABELAS: tuple[str, ...] = (
    # a person, and what their delete cascades to
    "clientes",
    "cliente_campo_conflitos", "cliente_checklist_extras", "cliente_checklists", "cliente_checklist_itens",
    "cliente_documento_checklist", "cliente_documentos", "cliente_documento_acessos",
    "cliente_empresa_participacoes", "cliente_imovel_interesses", "cliente_lembretes", "cliente_membros",
    "cliente_notas", "cliente_tag_links", "cliente_touches", "cliente_origens_excluidas",
    "certidao_matriz_linhas_customizadas", "extracao_leitura_resultados", "imovel_proprietarios",
    "proprietario_cadastro", "vista_cliente_avisos", "vista_cliente_links", "vista_saida_mudancas",
    # a lead
    "leads", "lead_corretor_divergencias", "lead_imovel_intakes",
    # a sale (atendimento) and everything in it
    "atendimentos",
    "atendimento_agendamentos", "atendimento_campo_conflitos", "atendimento_partes", "atendimento_imoveis",
    "atendimento_documentos", "atendimento_documento_acessos", "atendimento_favorecidos",
    "atendimento_intermediarios", "atendimento_financiamento", "atendimento_negociacao",
    "atendimento_negociacao_termos", "atendimento_negociacao_parcelas", "atendimento_parcela_favorecidos",
    "atendimento_parcela_permuta_ativos", "atendimento_propostas", "atendimento_contratos",
    "atendimento_contrato_versoes", "atendimento_contrato_versao_acessos", "atendimento_contrato_matricula_atos",
    "atendimento_contrato_aditivos", "atendimento_contrato_aditivo_parcelas",
    "atendimento_contrato_aditivo_versoes", "atendimento_contrato_aditivo_versao_acessos",
    "contrato_testemunhas", "processos_venda", "roteiros", "visitas",
    # a company
    "empresas", "empresa_campo_conflitos", "empresa_documentos", "empresa_documento_acessos",
    # a swap asset
    "permuta_ativos", "permuta_interesses", "permuta_matches", "permuta_qualificacoes",
    # a property's notes and papers
    "imovel_notas", "imovel_documentos", "imovel_documento_acessos", "imovel_certidoes_manuais",
    # contact lists
    "julia_proprietarios_contatos", "contacts",
)

#: Event logs that pointed at their subject with a foreign key, so deleting the subject erased them (CASCADE) or
#: was refused (RESTRICT). A history must outlive its subject: these keys are dropped.
FKS_DE_HISTORICO: tuple[tuple[str, str], ...] = (
    ("empresa_eventos", "empresa_eventos_empresa_id_fkey"),
    ("empresa_eventos", "empresa_eventos_cliente_id_fkey"),
    ("permuta_qualificacao_eventos", "permuta_qualificacao_eventos_qualificacao_id_fkey"),
)

__all__ = ["EXCLUSOES_COLUMNS", "EXCLUSOES_LOG", "EXCLUSOES_TABLE", "FKS_DE_HISTORICO", "TABELAS"]
