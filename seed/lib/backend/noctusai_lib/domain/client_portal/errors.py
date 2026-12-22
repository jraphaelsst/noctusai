"""Refusals of the client portal, rendered `{"error": {"code", "message", "details"?}}` by the seed handlers.

Messages are fixed sentences: the handler logs code + message + details, so none of them may ever carry a name, a
token or something a client wrote."""
from __future__ import annotations

from noctusai_lib.domain._organ_common import OrganError, error_factories, not_found

SEM_VINCULO = "SEM_VINCULO"
CONTA_SUSPENSA = "CONTA_SUSPENSA"
AGUARDANDO_CONFIRMACAO = "AGUARDANDO_CONFIRMACAO"
REAUTENTICAR = "REAUTENTICAR"
CONTA_DE_EQUIPE = "CONTA_DE_EQUIPE"
SOMENTE_TERAPEUTA = "SOMENTE_TERAPEUTA"
LIMITE_PILOTO = "LIMITE_PILOTO"
LIMITE_DE_PEDIDOS = "LIMITE_DE_PEDIDOS"
HORARIO_OCUPADO = "HORARIO_OCUPADO"
TERMO_PENDENTE = "TERMO_PENDENTE"
TERMO_DESATUALIZADO = "TERMO_DESATUALIZADO"
CONVITE_INVALIDO = "CONVITE_INVALIDO"
CONTA_JA_VINCULADA = "CONTA_JA_VINCULADA"
EMAIL_NAO_CONFIRMADO = "EMAIL_NAO_CONFIRMADO"
ENTRE_COM_SENHA = "ENTRE_COM_SENHA"
TEM_DADOS_NO_PORTAL = "TEM_DADOS_NO_PORTAL"
PEDIDO_ABERTO = "PEDIDO_ABERTO"
HORARIO_INDISPONIVEL = "HORARIO_INDISPONIVEL"
SESSAO_NAO_REMARCAVEL = "SESSAO_NAO_REMARCAVEL"
ESTADO_INVALIDO = "ESTADO_INVALIDO"
HORARIO_OBRIGATORIO = "HORARIO_OBRIGATORIO"
FOTO_INVALIDA = "FOTO_INVALIDA"
DATA_INVALIDA = "DATA_INVALIDA"
CIFRA_INDISPONIVEL = "CIFRA_INDISPONIVEL"


class ClientPortalError(OrganError):
    """A portal refusal carrying its stable machine `code`."""


invalid, conflict = error_factories(ClientPortalError)


def forbidden(code: str, message: str) -> ClientPortalError:
    return ClientPortalError(code, message, 403)


def sem_vinculo() -> ClientPortalError:
    return forbidden(SEM_VINCULO, "Esta conta não está ligada a um cadastro ativo.")


def conta_suspensa() -> ClientPortalError:
    return forbidden(CONTA_SUSPENSA, "O acesso desta conta está suspenso. Fale com a clínica.")


def aguardando_confirmacao() -> ClientPortalError:
    return forbidden(AGUARDANDO_CONFIRMACAO, "Sua conta foi criada. Falta a clínica confirmar que ela é sua.")


def somente_terapeuta() -> ClientPortalError:
    return forbidden(SOMENTE_TERAPEUTA, "Somente a terapeuta autorizada lê as anotações.")


def termo_pendente() -> ClientPortalError:
    return forbidden(TERMO_PENDENTE, "Leia e aceite o termo para continuar.")


def convite_invalido() -> ClientPortalError:
    """ONE answer for unknown, malformed, expired, used and revoked: the difference would tell a stranger too much."""
    return ClientPortalError(CONVITE_INVALIDO, "Este convite não é válido. Peça um novo link.", 404)


def conta_ja_vinculada() -> ClientPortalError:
    return conflict(CONTA_JA_VINCULADA, "Já existe uma conta ligada a este cadastro.")


def estado_invalido() -> ClientPortalError:
    return conflict(ESTADO_INVALIDO, "Este pedido já mudou de estado. Atualize a tela.")


def cifra_indisponivel() -> ClientPortalError:
    """The encryption keys are missing on this server: what she wrote can be neither stored nor read, and never in clear."""
    return ClientPortalError(CIFRA_INDISPONIVEL, "Não foi possível abrir os textos agora. Tente mais tarde.", 503)


def horario_indisponivel() -> ClientPortalError:
    return conflict(HORARIO_INDISPONIVEL, "Este horário não está mais disponível. Escolha outro.")


def sessao_nao_remarcavel() -> ClientPortalError:
    return conflict(SESSAO_NAO_REMARCAVEL, "Esta sessão não pode ser remarcada.")


__all__ = [
    "AGUARDANDO_CONFIRMACAO", "CIFRA_INDISPONIVEL", "CONTA_DE_EQUIPE", "CONTA_JA_VINCULADA", "CONTA_SUSPENSA", "CONVITE_INVALIDO", "ClientPortalError", "DATA_INVALIDA", "EMAIL_NAO_CONFIRMADO", "ENTRE_COM_SENHA",
    "ESTADO_INVALIDO", "FOTO_INVALIDA", "HORARIO_INDISPONIVEL", "HORARIO_OBRIGATORIO", "HORARIO_OCUPADO", "LIMITE_DE_PEDIDOS",
    "LIMITE_PILOTO", "PEDIDO_ABERTO", "REAUTENTICAR", "SEM_VINCULO", "SESSAO_NAO_REMARCAVEL", "SOMENTE_TERAPEUTA",
    "TEM_DADOS_NO_PORTAL", "TERMO_DESATUALIZADO", "TERMO_PENDENTE", "aguardando_confirmacao", "cifra_indisponivel", "conflict", "conta_ja_vinculada", "conta_suspensa", "convite_invalido",
    "estado_invalido", "forbidden", "horario_indisponivel", "invalid", "not_found", "sem_vinculo",
    "sessao_nao_remarcavel", "somente_terapeuta", "termo_pendente",
]
