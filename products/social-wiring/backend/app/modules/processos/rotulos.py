"""Every word the screens show for the processo_venda pack: states, events, fields, guards and options, in accented pt-BR.

One explicit label per code (rev6 § 1.7): `tests/modules/processos/test_rotulos.py` walks the pack and FAILS on a code without one, so a
new edge in the pack can never reach a screen as a raw snake_case code. No `v1`, `trilha`, `frente`, `subetapa`, `minuta`, `AAL2` in any
user-facing word: version, step, contract, form of payment, phone code.

`ESTADOS[code] = (rotulo, agora)`: `rotulo` names the state, `agora` is the one sentence of "where are we?" (what we are waiting for).
`EVENTOS[code] = rotulo`: the plain ACTION the button says ("Sinal foi pago"), also the title of the history line.
"""
from __future__ import annotations

ESTADOS: dict[str, tuple[str, str]] = {
    # --- process (proposal phase and the ends)
    "recebida": ("Recebida", "Proposta recebida, esperando a avaliação."),
    "em_avaliacao": ("Em avaliação", "Proposta em avaliação."),
    "devolvida_ao_corretor": ("Devolvida ao corretor", "Proposta devolvida ao corretor para ajuste."),
    "em_negociacao": ("Em negociação", "Proposta em negociação com o vendedor."),
    "contraproposta": ("Contraproposta", "Esperando a resposta da contraproposta."),
    "expirada": ("Expirada", "A validade da proposta acabou."),
    "em_andamento": ("Em andamento", "Venda em andamento."),
    "recusada": ("Recusada", "Proposta recusada."),
    "desistida": ("Desistência", "O comprador desistiu da proposta."),
    "preterida": ("Outra proposta aceita", "Outra proposta foi aceita para este imóvel."),
    "encerrado": ("Encerrado", "Venda concluída."),
    "cancelado": ("Cancelado", "Venda cancelada."),
    # --- documentos
    "a_solicitar": ("A solicitar", "Falta pedir os documentos."),
    "solicitados": ("Solicitados", "Documentos pedidos, esperando chegar."),
    "recebidos_parcialmente": ("Recebidos em parte", "Chegou parte dos documentos, falta o resto."),
    "completos": ("Completos", "Documentos completos, falta emitir as certidões."),
    "certidoes_emitidas": ("Certidões emitidas", "Certidões emitidas, falta o jurídico aprovar."),
    "certidao_positiva_em_analise": ("Certidão positiva em análise", "Uma certidão veio com apontamento e está em análise."),
    "aprovado_pelo_juridico": ("Aprovados pelo jurídico", "Documentos aprovados pelo jurídico."),
    # --- contrato
    "em_redacao": ("Em redação", "Contrato em redação."),
    "aguardando_aprovacao": ("Aguardando aprovação", "Contrato esperando aprovação."),
    "devolvido_para_ajuste": ("Devolvido para ajuste", "Contrato devolvido para ajuste."),
    "aprovado": ("Aprovado", "Contrato aprovado, falta enviar às partes."),
    "em_revisao_pelas_partes": ("Em revisão pelas partes", "Contrato com as partes para revisão."),
    "aguardando_assinatura": ("Aguardando assinatura", "Esperando as assinaturas do contrato."),
    "assinado": ("Assinado", "Assinado."),
    # --- sinal
    "aguardando_pagamento": ("Aguardando pagamento", "Esperando o pagamento do sinal."),
    "pago": ("Pago", "Sinal pago."),
    # --- financiamento
    "documentacao_do_comprador": ("Documentos do comprador", "Reunindo os documentos do comprador para o banco."),
    "simulacao": ("Simulação feita", "Simulação feita, falta pedir a análise de crédito."),
    "analise_de_credito": ("Análise de crédito", "O banco está analisando o crédito."),
    "credito_aprovado": ("Crédito aprovado", "Crédito aprovado, falta a avaliação do imóvel."),
    "credito_reprovado": ("Crédito reprovado", "O banco reprovou o crédito."),
    "avaliacao_vistoria_agendada": ("Vistoria agendada", "Vistoria do imóvel agendada."),
    "avaliacao_laudo_emitido": ("Laudo emitido", "Laudo da avaliação emitido, falta a análise jurídica."),
    "analise_juridica": ("Análise jurídica", "O banco está fazendo a análise jurídica."),
    "contrato_banco_em_confeccao": ("Contrato do banco em preparo", "Preparando o contrato do banco."),
    "contrato_banco_enviado_ao_banco": ("Contrato enviado ao banco", "Contrato enviado ao banco."),
    "contrato_banco_em_analise": ("Contrato em análise no banco", "O banco está analisando o contrato."),
    "contrato_banco_aprovado": ("Contrato do banco aprovado", "Contrato do banco aprovado, falta a guia do ITBI."),
    "assinatura_banco_agendada": ("Assinatura no banco agendada", "Assinatura do contrato do banco agendada."),
    # --- ITBI (financiamento e escritura)
    "itbi_guia_emitida": ("Guia do ITBI emitida", "Guia do ITBI emitida, falta mandar para pagamento."),
    "itbi_aguardando_pagamento": ("ITBI aguardando pagamento", "Esperando o pagamento do ITBI."),
    "itbi_vencido": ("ITBI vencido", "O prazo do ITBI venceu."),
    "itbi_pago": ("ITBI pago", "ITBI pago."),
    # --- escritura
    "documentos_da_escritura": ("Documentos da escritura", "Reunindo os documentos da escritura."),
    "minuta_com_escrevente": ("Escritura com o cartório", "Escritura em preparo no cartório."),
    "data_agendada": ("Data agendada", "Escritura agendada."),
    "escritura_assinada": ("Escritura assinada", "Escritura assinada."),
    # --- registro
    "registro_a_protocolar": ("A protocolar", "Falta protocolar o registro no cartório."),
    "registro_protocolado": ("Protocolado", "Registro protocolado no cartório."),
    "registro_em_exigencia": ("Em exigência", "O cartório fez uma exigência."),
    "registro_emolumentos_pagos": ("Taxas pagas", "Taxas do registro pagas, esperando concluir."),
    "registro_concluido": ("Registrado", "Imóvel registrado no nome do comprador."),
    # --- encerramento
    "pagamento_aguardando_liberacao": ("Pagamento aguardando liberação", "Falta liberar o pagamento ao vendedor."),
    "vendedor_pago": ("Vendedor pago", "Vendedor pago, falta combinar as chaves."),
    "chaves_agendadas": ("Chaves agendadas", "Entrega das chaves agendada."),
    "chaves_entregues": ("Chaves entregues", "Chaves entregues, falta pedir a nota fiscal."),
    "nota_fiscal_a_emitir": ("Nota fiscal a emitir", "Falta emitir a nota fiscal."),
    "nota_fiscal_emitida": ("Nota fiscal emitida", "Nota fiscal emitida."),
}

#: The plain action of every event of the pack (edges + data events + cross-cutting + the manual correction).
EVENTOS: dict[str, str] = {
    # proposal phase
    "proposta_registrada": "Proposta registrada", "imported_initial_state": "Processo importado",
    "proposta_avaliacao_iniciada": "Começar a avaliar", "proposta_avaliada": "Seguir para a negociação",
    "proposta_devolvida_ao_corretor": "Devolver ao corretor", "proposta_reenviada": "Reenviar a proposta",
    "contraproposta_registrada": "Contraproposta registrada", "contraproposta_do_vendedor_registrada": "Fazer contraproposta do vendedor",
    "contraproposta_do_comprador_registrada": "Registrar contraproposta do comprador", "proposta_expirada": "Marcar como expirada",
    "proposta_renovada": "Renovar a proposta", "proposta_recusada": "Recusar a proposta", "proposta_preterida": "Outra proposta foi aceita",
    "proposta_aceita": "Aceitar a proposta", "proposta_desistida": "Comprador desistiu", "processo_encerrado": "Encerrar a venda",
    "processo_cancelado": "Cancelar a venda", "processo_reaberto": "Reabrir a venda",
    "processo_arquivado": "Arquivar a venda", "processo_desarquivado": "Desarquivar a venda",
    # documentos
    "documentos_solicitados": "Documentos foram pedidos", "documentos_recebidos_parcialmente": "Chegou parte dos documentos",
    "documentos_completos": "Documentos completos", "certidoes_emitidas": "Certidões emitidas",
    "certidao_positiva_encontrada": "Apareceu certidão positiva", "certidao_positiva_analisada": "Certidão positiva analisada",
    "documentos_aprovados_pelo_juridico": "Documentos aprovados",
    # contrato
    "minuta_enviada_para_aprovacao": "Enviar o contrato para aprovação", "minuta_devolvida": "Devolver o contrato para ajuste",
    "minuta_aprovada": "Aprovar o contrato", "minuta_enviada_as_partes": "Contrato enviado às partes",
    "ccv_enviado_para_assinatura": "Contrato enviado para assinatura", "ccv_assinado": "Contrato assinado",
    "contrato_versao_gerada": "Nova versão do contrato",
    # sinal
    "sinal_pago": "Sinal foi pago",
    # financiamento
    "simulacao_realizada": "Simulação feita", "analise_de_credito_iniciada": "Análise de crédito começou",
    "credito_aprovado": "Crédito aprovado", "credito_reprovado": "Crédito reprovado", "vistoria_agendada": "Vistoria agendada",
    "laudo_emitido": "Laudo emitido", "analise_juridica_iniciada": "Análise jurídica começou", "analise_juridica_concluida": "Análise jurídica concluída",
    "contrato_banco_enviado_ao_banco": "Contrato enviado ao banco", "contrato_banco_em_analise_pelo_banco": "Banco está analisando o contrato",
    "contrato_banco_aprovado": "Banco aprovou o contrato", "contrato_banco_reprovado": "Banco reprovou o contrato",
    "assinatura_banco_agendada": "Assinatura no banco agendada", "contrato_banco_assinado": "Contrato do banco assinado",
    # ITBI
    "itbi_guia_emitida": "Guia do ITBI emitida", "itbi_pagamento_aguardado": "Guia do ITBI enviada para pagamento",
    "itbi_vencido": "ITBI venceu", "itbi_pago": "ITBI foi pago",
    # escritura
    "minuta_da_escritura_recebida": "Escritura recebida do cartório", "escritura_agendada": "Escritura agendada",
    "escritura_assinada": "Escritura assinada",
    # registro
    "registro_protocolado": "Registro protocolado", "registro_exigencia_registrada": "Cartório fez uma exigência",
    "registro_exigencia_cumprida": "Exigência cumprida", "registro_emolumentos_pagos": "Taxas do registro pagas",
    "registro_concluido": "Registro concluído",
    # encerramento
    "vendedor_pago": "Vendedor foi pago", "chaves_agendadas": "Chaves agendadas", "chaves_entregues": "Chaves entregues",
    "nota_fiscal_solicitada": "Nota fiscal pedida", "nota_fiscal_emitida": "Nota fiscal emitida",
    # data / cross-cutting
    "campos_da_trilha_atualizados": "Dados da etapa atualizados", "proxima_acao_definida": "Próximo passo definido",
    "proxima_acao_removida": "Próximo passo removido", "comentario_adicionado": "Recado da equipe", "comentario_publicado": "Recado ao corretor",
    "documento_anexado": "Arquivo enviado", "documento_vinculado": "Arquivo ligado a uma etapa",
    "acesso_concedido": "Acesso concedido", "acesso_revogado": "Acesso retirado", "apontamento_registrado": "Apontamento registrado",
    "apontamento_decidido": "Apontamento decidido", "subetapa_corrigida": "Etapa corrigida à mão", "financeiro_atualizado": "Financeiro atualizado",
    "minuta_pdf_acessado": "Arquivo do contrato aberto",
}

#: History titles (rev7 L12): what HAPPENED, in the past tense. `EVENTOS` is the button ("Cancelar a venda"); the history of a case
#: reads "Venda cancelada". Only the events whose button is an imperative are listed; every other code's title is its `EVENTOS` label.
TITULOS_DO_HISTORICO: dict[str, str] = {
    "proposta_avaliacao_iniciada": "Avaliação começou", "proposta_avaliada": "Proposta seguiu para a negociação",
    "proposta_devolvida_ao_corretor": "Proposta devolvida ao corretor", "proposta_reenviada": "Proposta reenviada",
    "contraproposta_do_vendedor_registrada": "Contraproposta do vendedor registrada",
    "contraproposta_do_comprador_registrada": "Contraproposta do comprador registrada", "proposta_expirada": "Proposta expirou",
    "proposta_renovada": "Proposta renovada", "proposta_recusada": "Proposta recusada", "proposta_aceita": "Proposta aceita",
    "processo_encerrado": "Venda encerrada", "processo_cancelado": "Venda cancelada", "processo_reaberto": "Venda reaberta",
    "processo_arquivado": "Venda arquivada", "processo_desarquivado": "Venda desarquivada",
    "minuta_enviada_para_aprovacao": "Contrato enviado para aprovação", "minuta_devolvida": "Contrato devolvido para ajuste",
    "minuta_aprovada": "Contrato aprovado",
}

GUARDAS: dict[str, str] = {
    "ccv_assinado": "o contrato de compra e venda precisa estar assinado",
    "contrato_banco_ou_escritura_assinado": "o contrato do banco ou a escritura precisa estar assinado",
    "itbi_pago": "o ITBI precisa estar pago",
    "pagamento_ou_escritura_assinada": "o contrato do banco ou a escritura precisa estar assinado",
    "registro_concluido_ou_nao_financiado": "o registro do imóvel precisa estar concluído",
    "tem_motivo": "é preciso informar o motivo",
    "todas_as_trilhas_concluidas": "todas as etapas precisam estar concluídas, inclusive a nota fiscal",
}

CAMPOS: dict[str, str] = {
    "apontamentos_abertos": "Apontamentos abertos", "assinatura_d4sign": "Código da assinatura eletrônica", "banco": "Banco",
    "cartorio": "Cartório", "chaves_data": "Data das chaves", "chaves_entregue_por": "Chaves entregues por",
    "comprovante": "Comprovante", "contato_no_banco": "Contato no banco", "data_entrada_cartorio": "Data de entrada no cartório",
    "data_exigencia": "Data da exigência", "data_hora": "Data e hora", "data_paga": "Data do pagamento", "data_prevista": "Data prevista",
    "data_registro": "Data do registro", "escrevente": "Escrevente", "exigencia": "Exigência do cartório",
    "fgts_aplicavel": "Usa FGTS", "iptu_anexado": "IPTU anexado", "itbi_comprovante": "Comprovante do ITBI",
    "itbi_data_emissao": "Data de emissão da guia", "itbi_data_paga": "Data do pagamento do ITBI", "itbi_guia": "Guia do ITBI",
    "itbi_municipio": "Município do ITBI", "itbi_prazo_legal": "Prazo legal do ITBI", "itbi_valor": "Valor do ITBI",
    "matricula_anexada": "Matrícula anexada", "modalidade_de_assinatura": "Forma de assinatura",
    "nota_fiscal_data_emissao": "Data de emissão da nota", "nota_fiscal_numero": "Número da nota fiscal",
    "origem_do_financiamento": "Origem do financiamento", "pagamento_data_paga": "Data do pagamento ao vendedor",
    "pagamento_data_prevista": "Data prevista do pagamento ao vendedor", "partes_confirmadas": "Partes confirmadas",
    "pendencias": "Pendências", "previsao": "Previsão", "previsao_registro": "Previsão do registro", "protocolo": "Número do protocolo",
    "rodada": "Rodada", "usa_fgts": "Usa FGTS", "valor": "Valor", "valor_financiado": "Valor financiado", "vencimento": "Vencimento",
    "versao_gerada_em": "Versão gerada em", "versao_vigente": "Versão em vigor",
}

OPCOES: dict[str, str] = {
    "aprovado_em_outro_lugar": "Já aprovado em outro lugar", "com_a_one": "Vai fazer com a imobiliária",
    "ja_aprovado_fora": "Já aprovado fora", "vai_fazer_com_a_one": "Vai fazer com a imobiliária",
    "ate_24h": "Em até 24 horas", "ate_48h": "Em até 48 horas", "data": "Em uma data", "na_assinatura": "Na assinatura",
    "na_entrega_das_certidoes_dos_vendedores": "Na entrega das certidões dos vendedores",
    "na_assinatura_do_contrato_de_financiamento": "Na assinatura do contrato do financiamento",
    "banco_do_brasil": "Banco do Brasil", "bradesco": "Bradesco", "c6": "C6 Bank", "caixa": "Caixa", "inter": "Inter", "itau": "Itaú",
    "outro": "Outro", "santander": "Santander", "d4sign": "Assinatura eletrônica", "presencial": "Presencial",
    "a_vista": "À vista", "financiado": "Financiado", "fgts": "Com FGTS", "permuta": "Permuta", "parcelado": "Parcelado",
    "comprador": "Comprador", "vendedor": "Vendedor", "advogado_comprador": "Advogado do comprador",
    "advogado_vendedor": "Advogado do vendedor", "interno": "Equipe interna",
}

#: Names that are tracks (etapas) in the pack; their label is the plain word of the screens.
TRILHAS: dict[str, str] = {
    "sinal": "Sinal", "documentos": "Documentos e certidões", "contrato": "Contrato de compra e venda", "financiamento": "Financiamento",
    "escritura": "Escritura", "registro": "Registro", "encerramento": "Encerramento", "proposta": "Proposta",
}

#: A raw guard fact that reaches the user is translated into a sentence of what is MISSING.
FALTA: dict[str, str] = {
    "ccv_assinado": "Falta assinar o contrato de compra e venda.",
    "contrato_banco_ou_escritura_assinado": "Falta assinar o contrato do banco ou a escritura.",
    "itbi_pago": "Falta pagar o ITBI.",
    "pagamento_ou_escritura_assinada": "Falta assinar o contrato do banco ou a escritura.",
    "registro_concluido_ou_nao_financiado": "Falta concluir o registro do imóvel.",
    "tem_motivo": "Falta informar o motivo.",
    "todas_as_trilhas_concluidas": "Faltam etapas a concluir, inclusive a nota fiscal.",
}


def rotulo_estado(codigo: str | None) -> str:
    if not codigo:
        return ""
    return ESTADOS[codigo][0] if codigo in ESTADOS else _humano(codigo)


def frase_agora(codigo: str | None) -> str:
    return ESTADOS[codigo][1] if codigo in ESTADOS else ""


def rotulo_evento(codigo: str) -> str:
    return EVENTOS.get(codigo) or _humano(codigo)


def titulo_do_historico(codigo: str) -> str:
    return TITULOS_DO_HISTORICO.get(codigo) or rotulo_evento(codigo)


def rotulo_campo(codigo: str) -> str:
    return CAMPOS.get(codigo) or _humano(codigo)


def rotulo_opcao(codigo: str) -> str:
    return OPCOES.get(codigo) or _humano(codigo)


def _humano(codigo: str) -> str:
    texto = codigo.replace("_", " ").strip()
    return texto[:1].upper() + texto[1:]
