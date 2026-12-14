"""The ticket lifecycle -- states, enums and the ONLY legal transitions (contract §Estados)."""
from __future__ import annotations

from typing import Literal, Optional

Estado = Literal["aberto", "em_atendimento", "aguardando_cliente", "resolvido", "fechado"]
Origem = Literal["escalado_pelo_bot", "pedido_na_conversa", "botao_direto"]
Categoria = Literal["duvida_de_uso", "defeito", "pedido_de_melhoria", "cobranca_e_creditos", "acesso_e_login", "outro"]
Prioridade = Literal["normal", "alta"]
MotivoResolucao = Literal[
    "orientacao_dada", "defeito_corrigido", "pedido_registrado_no_roadmap", "sem_resposta_do_cliente",
    "duplicado", "fora_de_escopo", "cancelado_pelo_autor",
]
MotivoFechamento = Literal["avaliado", "prazo_sem_reabertura", "cancelado"]
ActorKind = Literal["membro", "admin_org", "equipe_noctus", "bot", "sistema"]

ESTADOS: tuple[str, ...] = ("aberto", "em_atendimento", "aguardando_cliente", "resolvido", "fechado")
ORIGENS: tuple[str, ...] = ("escalado_pelo_bot", "pedido_na_conversa", "botao_direto")
CATEGORIAS: tuple[str, ...] = ("duvida_de_uso", "defeito", "pedido_de_melhoria", "cobranca_e_creditos", "acesso_e_login", "outro")
PRIORIDADES: tuple[str, ...] = ("normal", "alta")
MOTIVOS_RESOLUCAO: tuple[str, ...] = (
    "orientacao_dada", "defeito_corrigido", "pedido_registrado_no_roadmap", "sem_resposta_do_cliente",
    "duplicado", "fora_de_escopo", "cancelado_pelo_autor",
)
MOTIVOS_FECHAMENTO: tuple[str, ...] = ("avaliado", "prazo_sem_reabertura", "cancelado")
ACTOR_KINDS: tuple[str, ...] = ("membro", "admin_org", "equipe_noctus", "bot", "sistema")
CATEGORIA_PADRAO = "outro"

#: Event types (the intent-named vocabulary of `suporte_chamado_events`).
EV_CRIADO = "created"
EV_ASSUMIDO = "chamado_assumido"
EV_RESPONDIDO = "chamado_respondido_pela_equipe"
EV_CLIENTE_RESPONDEU = "cliente_respondeu"
EV_AGUARDANDO = "aguardando_cliente_marcado"
EV_RESOLVIDO = "chamado_resolvido"
EV_REABERTO = "chamado_reaberto"
EV_FECHADO = "chamado_fechado"
EV_RECATEGORIZADO = "chamado_recategorizado"
EV_PRIORIDADE = "prioridade_alterada"
EV_AVALIADO = "chamado_avaliado"

#: from -> the states it may go to. Anything else is refused (`transicao_invalida`) and writes no event.
TRANSICOES: dict[str, frozenset[str]] = {
    "aberto": frozenset({"em_atendimento", "fechado"}),
    "em_atendimento": frozenset({"aguardando_cliente", "resolvido"}),
    "aguardando_cliente": frozenset({"em_atendimento", "resolvido"}),
    "resolvido": frozenset({"em_atendimento", "fechado"}),
    "fechado": frozenset(),
}
ESTADOS_ABERTOS: frozenset[str] = frozenset({"aberto", "em_atendimento", "aguardando_cliente"})


class SuporteErro(Exception):
    """A refusal the API maps to an HTTP status + a stable `code` (never a bare 500)."""

    def __init__(self, status: int, code: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.status, self.code, self.mensagem = status, code, mensagem


def pode_transicionar(de: str, para: str) -> bool:
    return para in TRANSICOES.get(de, frozenset())


def exigir_transicao(de: str, para: str) -> None:
    if not pode_transicionar(de, para):
        raise SuporteErro(409, "transicao_invalida", f"Não é possível passar o chamado de “{de}” para “{para}”.")


def motivo_fechamento_para(motivo_resolucao: Optional[str]) -> str:
    return "cancelado" if motivo_resolucao in ("duplicado", "fora_de_escopo", "cancelado_pelo_autor") else "avaliado"
