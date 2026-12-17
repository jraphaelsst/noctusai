"""The error taxonomy of the processo_venda API (contract § 7): `{"detail": <pt-BR message>, "code": <machine code>, ...extra}`."""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException

#: code -> default pt-BR message (user-presentable); the `code` is what the BFF/FE branch on.
MENSAGENS: dict[str, str] = {
    "token_invalido": "Credencial inválida.",
    "corretor_invalido": "Escolha um corretor ativo da lista.",
    "assertion_ausente": "Identidade do usuário não informada.",
    "assertion_invalida": "Identidade do usuário inválida.",
    "assertion_expirada": "Identidade do usuário expirada.",
    "assertion_replay": "Identidade já utilizada.",
    "usuario_inativo": "Usuário sem acesso.",
    "org_sem_processos": "Esta organização não usa Processos de venda.",
    "papel_insuficiente": "Você não tem permissão para esta ação.",
    "sem_acesso": "Você não tem acesso a este processo.",
    "aal2_obrigatorio": "Confirme com o código do celular para continuar.",
    "processo_nao_encontrado": "Processo não encontrado.",
    "comando_desconhecido": "Não encontrado.",
    "versao_desatualizada": "Este processo mudou enquanto você editava. Atualize e tente de novo.",
    "transicao_invalida": "Esta ação não é possível neste momento.",
    "guarda_nao_satisfeita": "Falta concluir uma etapa anterior.",
    "processo_encerrado": "Este processo está encerrado.",
    "processo_cancelado": "Este processo está cancelado.",
    "processo_arquivado": "Este processo está arquivado. Só o dono pode desarquivar.",
    "participante_ja_existe": "Esta pessoa já acompanha o processo.",
    "imovel_ja_com_proposta_aceita": "Já existe proposta aceita para este imóvel.",
    "idempotency_key_obrigatoria": "Informe o cabeçalho Idempotency-Key.",
    "idempotency_key_reuse": "Esta Idempotency-Key já foi usada com outro conteúdo.",
    "expected_version_obrigatorio": "Informe expected_version.",
    "imovel_nao_encontrado": "Imóvel não encontrado.",
    "imovel_ja_vinculado": "Esta venda já tem um imóvel vinculado.",
    "atendimento_nao_encontrado": "Não encontrei esse atendimento. Escolha um da lista.",
    "atendimento_ja_vinculado": "Esta venda já está ligada a esse atendimento. Atualize a página.",
    "lead_nao_encontrado": "Não encontrei essa pessoa no Social Wiring. Procure de novo e escolha da lista.",
    "lead_unificado": "Esse cadastro foi unificado com outro no Social Wiring. Procure de novo e escolha o cadastro que ficou.",
    "parte_ja_vinculada": "Essa pessoa já está ligada a esta venda. Atualize a página.",
    "parte_sem_vinculo": "Essa pessoa não está mais ligada a esta venda. Atualize a página.",
    "partes_demais": "Um lado da venda tem pessoas demais. Confira quem compra e quem vende.",
    "cadastro_sem_contato": "Informe um telefone ou um e-mail para cadastrar a pessoa no Social Wiring.",
    "venda_sem_imovel": "Esta venda ainda não tem imóvel. Ligue o imóvel antes de cadastrar a pessoa.",
    "certidao_solta_nao_encontrada": "Essa certidão já foi ligada a alguém ou não combina com as pessoas desta venda. Atualize a página.",
    "documento_do_lead_nao_encontrado": "Esse arquivo não é de uma pessoa ligada a esta venda.",
    "atendimento_sem_vinculo": "Esta venda ainda não está ligada a um atendimento. Atualize a página.",
    "atendimento_unificado": "Esse atendimento foi unido a outro. Escolha o atendimento que ficou.",
    "atendimento_de_outro_imovel": "Esse atendimento negocia outro imóvel. Escolha o atendimento deste imóvel.",
    "contrato_fora_do_atendimento": "Esse contrato não está nesse atendimento. Escolha de novo.",
    "campo_invalido": "Valor inválido.",
    "entrada_apos_financiamento": "Nenhuma entrada pode ficar para depois da assinatura do financiamento.",
    "composicao_nao_confere": "A soma da composição não confere com o valor proposto.",
    "telefone_invalido": "Telefone inválido.",
    "documento_invalido": "Documento inválido.",
    "filtro_invalido": "Filtro inválido.",
    "tipo_aviso_invalido": "Tipo de aviso inválido.",
    "participante_invalido": "Esta pessoa não pode ser adicionada ao processo.",
    "motivo_obrigatorio": "Informe o motivo.",
    "etapa_indisponivel": "Esta venda não tem essa etapa.",
    "etapa_ja_atual": "O cartão já está nessa etapa.",
    "etapa_so_por_comando": "Essa etapa só se muda pelo botão próprio da venda.",
    "prazo_no_passado": "O prazo não pode ficar no passado.",
    "tipo_arquivo_nao_aceito": "Este tipo de arquivo não é aceito.",
    "nao_implementado": "Recurso ainda não disponível.",
    "servico_indisponivel": "Serviço indisponível. Tente novamente.",
    "lead_obrigatorio": "Toda proposta nasce de um lead. Abra o lead do cliente e use \"Fazer proposta\".",
    "lead_invalido": "Não encontrei esse lead.",
    "anuncio_sem_pendencia": "Não há nada a fazer no anúncio deste imóvel agora.",
    "conjuge_de_fora_da_venda": "Só uma pessoa que compra ou vende nesta venda tem cônjuge registrado aqui.",
    "conjuge_ja_vinculado": "Essa pessoa já tem cônjuge registrado nesta venda. Atualize a página.",
    "conjuge_sem_vinculo": "Esse cônjuge não está mais registrado nesta venda. Atualize a página.",
    "conjuge_e_a_propria_pessoa": "Uma pessoa não pode ser cônjuge de si mesma.",
    "conjuge_de_outra_parte": "Essa pessoa já é cônjuge de outra parte desta venda.",
    "empresa_nao_encontrada": "Não encontrei essa empresa no Social Wiring. Procure de novo e escolha da lista.",
    "pessoa_na_parte_usa_parte_vinculada": "Para pôr uma pessoa num lado da venda, use \"Quem compra e quem vende\".",
    "participante_sem_principal": "Diga de quem é esse procurador ou representante.",
    "representante_so_de_empresa": "Representante legal é de uma empresa que compra ou vende nesta venda.",
    "principal_fora_da_venda": "Essa parte não está nesta venda. Atualize a página.",
    "participante_ja_vinculado": "Essa pessoa já está nesta venda nesse papel. Atualize a página.",
    "participante_sem_vinculo": "Esse participante não está mais nesta venda. Atualize a página.",
    "participante_e_o_principal": "A pessoa não pode ser procuradora ou representante de si mesma.",
    "cnpj_invalido": "CNPJ inválido. Confira os números.",
}


class DomainError(HTTPException):
    """An HTTPException whose body is the house flat dict (`http_exception_handler` passes it through verbatim)."""

    def __init__(self, status: int, code: str, detail: str | None = None, **extra: Any) -> None:
        body = {"detail": detail or MENSAGENS.get(code, "Não foi possível concluir."), "code": code, **extra}
        super().__init__(status_code=status, detail=body)
        self.code = code


def forbidden(code: str = "papel_insuficiente", **extra: Any) -> DomainError:
    return DomainError(403, code, **extra)


def conflict(code: str, **extra: Any) -> DomainError:
    return DomainError(409, code, **extra)


def invalid(code: str = "campo_invalido", detail: str | None = None, **extra: Any) -> DomainError:
    return DomainError(422, code, detail, **extra)


_MENSAGEM_DO_TIPO: dict[str, str] = {
    "missing": "Campo obrigatório.", "extra_forbidden": "Campo não reconhecido.", "json_invalid": "JSON inválido.",
    "dict_type": "Esperado um objeto JSON.", "string_too_short": "Texto curto demais.", "string_too_long": "Texto longo demais.",
    "greater_than": "O valor precisa ser maior.", "greater_than_equal": "O valor não pode ser negativo.", "less_than_equal": "O valor passa do limite.",
    "int_type": "Informe um número inteiro.", "string_type": "Informe um texto.", "bool_type": "Informe sim ou não.",
    "uuid_parsing": "Identificador inválido.", "literal_error": "Valor não permitido.", "too_long": "Itens demais.",
    "string_pattern_mismatch": "Formato inválido.", "list_type": "Informe uma lista.", "model_type": "Informe um objeto.",
}


def lista_422(erros: list[dict[str, Any]], mensagens: dict[str, str] | None = None) -> DomainError:
    """The 422 of a body that failed schema validation (rev6 § 1.13): `{code: campo_invalido, detail: <pt-BR>, campos: [{chave, mensagem}]}`.
    A pt-BR message per pydantic error type (never its English text), the field path in `chave` (`composicao.sinal.valor_centavos`).
    `mensagens` = `{chave: pt-BR text}` for a field whose own sentence says more than its error type (a phone that is not a number)."""
    campos = []
    for e in erros:
        chave = ".".join(str(x) for x in (e.get("loc") or ()) if x != "body")
        campos.append({"chave": chave, "mensagem": (mensagens or {}).get(chave) or _MENSAGEM_DO_TIPO.get(str(e.get("type")), "Valor inválido.")})
    detalhe = campos[0]["mensagem"] if len(campos) == 1 else "Há campos com valor inválido."
    if len(campos) == 1 and campos[0]["chave"]:
        detalhe = f"{campos[0]['mensagem'][:-1]} em {campos[0]['chave']}."
    return DomainError(422, "campo_invalido", detalhe, campos=campos)
