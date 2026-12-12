"""What is CODE in pre_venda (situations, allowed moves, event names, roles, profile keys); what is data (reasons, labels, intake switch) lives in
`pre_venda_config`.

Flow v3: only two working roles (`coordenacao` picks the broker, `gerencia` follows every case until the proposal); `dono` runs everything and `admin`
reads everything. Brokers are NOT users of the system: they are rows of the lead broker roster (`lead_corretores`), so nobody is notified.
"""
from __future__ import annotations

from typing import Any

from app.modules import documentos_coleta as _coleta

STREAM = "pre_venda_caso"
PROJECAO_CASOS, PROJECAO_LEADS = "pre_venda_casos_idx", "pre_venda_leads_idx"
TABELA_CASOS, TABELA_LEADS = "pre_venda_casos", "pre_venda_leads"

#: the situation of a case (the Kanban column). `encerrado` is terminal; `proposta` hands the case to the post-proposal flow (no due date).
SITUACOES = ("novo", "com_corretor", "conversando", "visita_marcada", "visitou", "credito", "sem_resposta", "conferir", "proposta", "encerrado")
#: situations a person may name when checking an imported case
SITUACOES_CONFERIVEIS = ("novo", "com_corretor", "visita_marcada", "visitou", "sem_resposta")
#: open cases that carry a stored due date `volta_em` (everything open except `novo`, and `proposta` which leaves this flow)
COM_PRAZO = ("com_corretor", "conversando", "visita_marcada", "visitou", "credito", "sem_resposta", "conferir")
#: where "Quer fazer proposta" may start the credit question (the person wants the property and will pay with financing): every open stage before the proposal
ANTES_DA_PROPOSTA = ("com_corretor", "conversando", "visita_marcada", "visitou", "sem_resposta", "conferir")
#: how the person pays, as the lead states it; a financed proposal needs approved credit first (the operation's rule, 2026-12-08)
FORMAS_PAGAMENTO = ("financiado", "a_vista")
#: where an approved credit came from: the client's own bank app, or the agency's own approval process
ORIGENS_CREDITO = ("banco", "conosco")
#: what a refused credit does next
PROXIMOS_DO_CREDITO = ("tentar_de_novo", "pagar_a_vista", "encerrar")
#: the reason key that demands the observation text (the configured list may or may not carry it)
MOTIVO_OUTRO = "outro"
ENCERRAMENTOS = ("descartado", "unificado", "pessoa_removida")
ENCERRAMENTOS_REABRIVEIS = ("descartado",)

ABAS = ("tarefas", "todos", "encerrados")

# roles: two stored working roles, plus the ones derived from the org membership
CO, GE = "coordenacao", "gerencia"
PAPEIS_GUARDADOS = (CO, GE)
DONO, ADMIN = "dono", "admin"
STAFF_VE_TUDO = (DONO, ADMIN, CO, GE)

#: command -> roles allowed (DONO may run all of them; ADMIN none: it only reads)
PERMISSOES: dict[str, frozenset[str]] = {
    "designar": frozenset({CO}),
    "marcar_visita": frozenset({GE}),
    "visita_resultado": frozenset({GE}),
    "continuar_conversa": frozenset({GE}),
    "marcar_sem_resposta": frozenset({GE}),
    "cliente_respondeu": frozenset({GE}),
    "tentar_depois": frozenset({GE}),
    "encerrar": frozenset({CO, GE}),
    "reabrir": frozenset({CO, GE}),    # the undo of `encerrar`: whoever may close may reopen
    "registrar_proposta": frozenset({GE}),
    "pedir_credito": frozenset({GE}),
    "credito_ja_aprovado": frozenset({GE}),
    "aprovar_credito": frozenset({GE}),
    "recusar_credito": frozenset({GE}),
    "conferir": frozenset({GE}),
    "anotar": frozenset({CO, GE}),
    "salvar_perfil": frozenset({CO, GE}),
    # the two icons of "Detalhes": the roles that work the case's CURRENT situation (see `domain.pode_no_caso`), never a stage move
    "remarcar": frozenset({CO, GE}),
    "definir_passo": frozenset({CO, GE}),
}
COMANDOS = tuple(PERMISSOES)
#: commands that only annotate the case (never move its stage, never touch the standard buttons)
COMANDOS_SEM_ETAPA = ("anotar", "salvar_perfil", "remarcar", "definir_passo")
#: the free-text "next step" of ONE case (a note of what to do next; the standard steps stay mandatory and identical for everyone)
PASSO_LIVRE_MAX = 300
#: who adds a lead by hand (`POST /leads`, not a case command): the same working roles as `anotar`; DONO may always; ADMIN only reads
PODE_CRIAR_LEAD = frozenset({CO, GE})
#: the lead sources shown first when choosing where a lead came from: portals and Meta (what the owner asked for); the rest keep their own order
ORIGENS_EM_DESTAQUE_CATEGORIAS = ("portal",)
ORIGENS_EM_DESTAQUE_PREFIXOS = ("meta",)

# --------------------------------------------------------------------------- documents of a lead (stage map 2026-12-11)

#: the lead stages documents are filed under: the ONE catalog's (`processos.documentos_etapas.ETAPAS_LEAD`), never a second list
ETAPAS_DOCUMENTO: tuple[str, ...] = ("primeiro_contato", "antes_da_visita", "credito", "proposta")
#: the broker assigned to the lead (`lead_corretores.user_id` = the caller): an upload role resolved per lead, never stored
PAPEL_CORRETOR = "corretor"
#: who may upload a document to a lead at which lead stage (DATA: `pre_venda_config.conteudo.documentos.enviar` overrides it; this is the
#: default). Owner 2026-12-11: the office staff ALWAYS may, at every stage, on any lead, on behalf of a broker; the broker's own upload is
#: built but OFF until the operation turns it on. `dono` may always (nobody can lock the owner out).
ENVIO_DOCUMENTOS_PADRAO: dict[str, tuple[str, ...]] = {DONO: ETAPAS_DOCUMENTO, ADMIN: ETAPAS_DOCUMENTO, CO: ETAPAS_DOCUMENTO, GE: ETAPAS_DOCUMENTO,
                                                       PAPEL_CORRETOR: ()}
PAPEIS_DE_ENVIO = tuple(ENVIO_DOCUMENTOS_PADRAO)
#: how a document reached the person who uploaded it (measurable later: completeness per broker and per channel)
CANAIS_DOCUMENTO = _coleta.CANAIS          # one list for the lead and the sale (`app.modules.documentos_coleta`)
EVENTO_DOCUMENTO = "documento_anexado"

#: command -> the event it appends. They record what the broker REPORTED to the person who asked (nothing is sent to anyone).
EVENTO_DO_COMANDO: dict[str, tuple[str, ...]] = {
    "designar": ("corretor_designado",), "marcar_visita": ("visita_marcada",), "visita_resultado": ("visita_feita", "visita_nao_aconteceu"),
    "continuar_conversa": ("conversa_continuada",), "marcar_sem_resposta": ("cliente_sem_resposta",), "cliente_respondeu": ("cliente_respondeu",),
    "tentar_depois": ("adiado",), "encerrar": ("caso_encerrado",), "reabrir": ("caso_reaberto",), "registrar_proposta": ("proposta_vinculada",),
    "pedir_credito": ("credito_pedido",), "credito_ja_aprovado": ("credito_aprovado",), "aprovar_credito": ("credito_aprovado",),
    "recusar_credito": ("credito_recusado", "caso_encerrado"),
    "conferir": ("situacao_conferida",), "anotar": ("anotacao_registrada",), "salvar_perfil": ("perfil_atualizado",),
    "remarcar": ("retorno_remarcado",), "definir_passo": ("proximo_passo_escrito", "proximo_passo_limpo"),
}
#: events only the intake/reconcile job (actor_kind=system) appends
EVENTOS_DO_SISTEMA = ("lead_recebido", "reentrada_registrada", "cliente_unificado", "pessoa_removida")

#: profile keys the dossier holds (key, label, type, options); NONE of them ever blocks a command.
CRITERIOS: tuple[dict[str, Any], ...] = (
    {"chave": "operacao", "rotulo": "Comprar ou alugar", "tipo": "enum", "opcoes": ("comprar", "alugar")},
    {"chave": "imovel_visto", "rotulo": "Imóvel que viu", "tipo": "texto"},
    {"chave": "quer_visitar", "rotulo": "Quer visitar", "tipo": "enum", "opcoes": ("sim", "nao", "talvez")},
    {"chave": "regiao", "rotulo": "Região", "tipo": "texto"},
    {"chave": "quartos", "rotulo": "Quartos e itens", "tipo": "texto"},
    {"chave": "faixa_valor", "rotulo": "Faixa de valor", "tipo": "texto"},
    {"chave": "prazo", "rotulo": "Prazo", "tipo": "texto"},
    {"chave": "forma_pagamento", "rotulo": "Como paga", "tipo": "texto"},
    {"chave": "precisa_vender", "rotulo": "Precisa vender o atual", "tipo": "enum", "opcoes": ("sim", "nao")},
    {"chave": "ja_tem_corretor", "rotulo": "Já tem corretor", "tipo": "enum", "opcoes": ("sim", "nao")},
    {"chave": "observacoes", "rotulo": "Observações", "tipo": "texto_longo"},
)
CRITERIOS_POR_CHAVE = {c["chave"]: c for c in CRITERIOS}

ROTULOS_SITUACAO = {"novo": "Novo", "com_corretor": "Com o corretor", "conversando": "Conversando", "visita_marcada": "Visita marcada",
                    "visitou": "Já visitou", "credito": "Aprovação de crédito", "sem_resposta": "Sem resposta", "conferir": "Conferir", "proposta": "Proposta", "encerrado": "Encerrado"}
#: the short imperative of what the case needs NOW (None when nothing is due)
TAREFA_DA_SITUACAO = {"novo": "Escolher o corretor", "com_corretor": "Perguntar ao corretor", "conversando": "Perguntar ao corretor",
                      "visita_marcada": "Confirmar a visita", "visitou": "Perguntar ao corretor", "credito": "Cuidar do crédito", "sem_resposta": "Falar com o cliente",
                      "conferir": "Conferir a situação"}
#: the task of a case whose credit is approved (the proposal is the next thing)
TAREFA_CREDITO_APROVADO = "Fazer a proposta"
TAREFAS_DO_CO = ("novo",)                       # what the coordinator acts on
TAREFAS_DO_GE = COM_PRAZO                       # what the manager acts on (due, overdue, or to be checked)


def situacoes_catalogo(rotulos: dict[str, str] | None = None) -> list[dict[str, Any]]:
    r = rotulos or {}
    return [{"chave": s, "rotulo": r.get(s) or ROTULOS_SITUACAO[s]} for s in SITUACOES]


def criterios_catalogo() -> list[dict[str, Any]]:
    return [{"chave": c["chave"], "rotulo": c["rotulo"], "tipo": c["tipo"], **({"opcoes": [{"valor": o, "rotulo": o} for o in c["opcoes"]]} if "opcoes" in c else {})}
            for c in CRITERIOS]
