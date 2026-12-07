"""What is CODE in pre_venda (stages, allowed moves, event names, roles, criteria keys, qualification rules); what is data (scripts,
deadlines, reasons, labels, intake switch) lives in `config.py`/`pre_venda_config`."""
from __future__ import annotations

from typing import Any

STREAM = "pre_venda_caso"
PROJECAO_CASOS, PROJECAO_LEADS = "pre_venda_casos_idx", "pre_venda_leads_idx"
TABELA_CASOS, TABELA_LEADS = "pre_venda_casos", "pre_venda_leads"

ETAPAS = ("novo", "em_conversa", "perfil_basico", "nutrir", "qualificado", "pronto_para_corretor", "visitas", "proposta", "descartado")
COM_QUEM = ("primeiro_contato", "coordenacao", "corretor_pendente", "corretor")
#: stages a person may set with `definir_etapa`; `visitas`/`proposta`/`descartado` have their own commands, `novo` is the entry state.
ETAPAS_DEFINIVEIS = ("em_conversa", "perfil_basico", "nutrir", "qualificado", "pronto_para_corretor")
ETAPAS_TRAVADAS = ("visitas", "proposta")

TIPOS_CONTATO = ("comprador", "parceria", "proprietario", "fornecedor", "outro")
FORA_DO_FUNIL = ("fornecedor", "outro")           # may be closed as `nao_e_lead`; never counted in the funnel metrics
CANAIS = ("whatsapp", "telefone", "email", "presencial", "outro")
RESULTADOS_CONTATO = ("respondeu", "sem_resposta", "numero_errado")
TEMPERATURAS = ("quente", "morno", "frio")
RESULTADOS_VISITA = ("realizada_com_interesse", "realizada_sem_interesse", "nao_compareceu", "remarcada", "cancelada")
DESFECHOS_DESCARTE = ("descartado", "nao_e_lead")
ENCERRAMENTOS_REABRIVEIS = ("descartado", "nao_e_lead")
ENCERRAMENTOS = ("descartado", "nao_e_lead", "unificado", "pessoa_removida")

# roles (stored in pre_venda_papeis) and the derived ones
PC, CO, GE = "primeiro_contato", "coordenacao", "gerencia"
PAPEIS_GUARDADOS = (PC, CO, GE)
DONO, ADMIN, CORRETOR = "dono", "admin", "corretor"
BR = "br"                     # per case: the current broker (never stored)
STAFF_VE_TUDO = (DONO, ADMIN, CO, GE)

#: command -> roles allowed (DONO may run all of them)
PERMISSOES: dict[str, frozenset[str]] = {
    "registrar_contato": frozenset({PC, BR, GE}),
    "salvar_perfil": frozenset({PC, CO, GE, BR}),
    "definir_etapa": frozenset({PC, CO, GE, BR}),
    "encaminhar": frozenset({PC}),
    "devolver_ao_contato": frozenset({CO}),
    "designar": frozenset({CO}),
    "aceitar": frozenset({BR}),
    "recusar": frozenset({BR}),
    "devolver": frozenset({BR}),
    "agendar_visita": frozenset({BR, GE}),
    "visita_resultado": frozenset({BR, GE}),
    "sugerir_descarte": frozenset({PC, CO, GE, BR}),
    "confirmar_descarte": frozenset({CO, GE}),
    "recusar_descarte": frozenset({CO, GE}),
    "reabrir": frozenset({CO, GE}),
    "registrar_proposta": frozenset({BR, CO, GE, ADMIN}),
    "proposta_desfeita": frozenset({CO, GE}),
    "classificar_contato": frozenset({PC, CO, GE, BR}),
    "registrar_cobranca": frozenset({PC, CO, GE, BR}),
}
COMANDOS = tuple(PERMISSOES)

#: command -> the event it appends
EVENTO_DO_COMANDO: dict[str, str] = {
    "registrar_contato": "contato_registrado", "salvar_perfil": "perfil_atualizado", "definir_etapa": "etapa_definida",
    "encaminhar": "encaminhado_ao_coordenador", "devolver_ao_contato": "devolvido_ao_primeiro_contato", "designar": "corretor_designado",
    "aceitar": "corretor_aceitou", "recusar": "corretor_recusou", "devolver": "lead_devolvido", "agendar_visita": "visita_agendada",
    "visita_resultado": "visita_resultado_registrado", "sugerir_descarte": "descarte_sugerido", "confirmar_descarte": "descarte_confirmado",
    "recusar_descarte": "descarte_recusado", "reabrir": "caso_reaberto", "registrar_proposta": "proposta_vinculada",
    "proposta_desfeita": "proposta_desfeita", "classificar_contato": "contato_classificado", "registrar_cobranca": "cliente_cobrou_retorno",
}
#: events only the intake/reconcile job (actor_kind=system) appends
EVENTOS_DO_SISTEMA = ("lead_recebido", "reentrada_registrada", "cliente_unificado", "pessoa_removida")

#: criteria the dossier holds (key, label, type, options); NONE of them ever blocks a command.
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
#: advisory: what each stage would like to know (never a gate)
QUALIFICACAO: dict[str, tuple[str, ...]] = {
    "perfil_basico": ("operacao", "regiao"),
    "qualificado": ("operacao", "regiao", "faixa_valor", "prazo", "forma_pagamento"),
    "pronto_para_corretor": ("operacao", "regiao", "faixa_valor", "prazo"),
}

ROTULOS_ETAPA = {"novo": "Novo", "em_conversa": "Em conversa", "perfil_basico": "Perfil básico", "nutrir": "Nutrir", "qualificado": "Qualificado",
                 "pronto_para_corretor": "Pronto para o corretor", "visitas": "Visitas", "proposta": "Proposta", "descartado": "Descartado"}
ROTULOS_COM_QUEM = {"primeiro_contato": "Primeiro contato", "coordenacao": "Coordenação", "corretor_pendente": "Aguardando aceite do corretor", "corretor": "Corretor"}
ROTULOS_TIPO = {"comprador": "Comprador", "parceria": "Parceria", "proprietario": "Proprietário", "fornecedor": "Fornecedor", "outro": "Outro"}
FILAS = ("minha", "contato", "coordenacao", "corretores", "descarte", "parcerias", "proprietarios", "outros", "todos")
SITUACOES = ("abertos", "encerrados", "todos")


def etapas_catalogo(rotulos: dict[str, str] | None = None) -> list[dict[str, Any]]:
    r = rotulos or {}
    return [{"chave": e, "rotulo": r.get(e) or ROTULOS_ETAPA[e], "definivel": e in ETAPAS_DEFINIVEIS} for e in ETAPAS]


def com_quem_catalogo(rotulos: dict[str, str] | None = None) -> list[dict[str, Any]]:
    r = rotulos or {}
    return [{"chave": c, "rotulo": r.get(c) or ROTULOS_COM_QUEM[c]} for c in COM_QUEM]


def criterios_catalogo() -> list[dict[str, Any]]:
    return [{"chave": c["chave"], "rotulo": c["rotulo"], "tipo": c["tipo"], **({"opcoes": [{"valor": o, "rotulo": o} for o in c["opcoes"]]} if "opcoes" in c else {})}
            for c in CRITERIOS]
