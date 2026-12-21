"""Processo de venda -- the real-estate pack: the proposal phase + the five parallel tracks, as DATA.

A sale is not a queue: documents run alongside the contract, financing often starts before the CCV is signed. So the
declaration is one process machine (proposal phase -> in progress -> closed | cancelled | refused) plus ONE machine per
track, in the order of SPEC D31: down payment, documents, contract, financing OR deed (ITBI inside), registry, closing. Edges are named by the EVENT
that moves them (`credito_aprovado`, `registro_concluido`), the same name the event store records, so a policy
subscribes to the right event. Declared once; nothing here branches on an org (a different agency swaps the pack).

How a consumer uses it (SW wave 1b): one stream `processo_venda/<id>` holds the process events AND every track's
events; the state of a track is the fold of the events carrying that `trilha`. Rules a machine cannot express
live HERE as small pure functions, each for a stated reason:

* `etapa_principal` -- the main stage shown in the list is DERIVED (first unfinished track in order, ties by nearest due date).
* `correcao_valida` -- the manual `subetapa_corrigida{motivo}` jumps to ANY sub-stage; its target is data, and an edge
  is `(source, event) -> one target`, so it cannot be an edge. Permissive inside a track, by the spec.
* `estado_importado_valido` -- `imported_initial_state` puts a track in a sub-stage taken from the legacy card: the
  machine only declares the process-level creation; track sub-stages are checked here.

Guards are NAMES the caller satisfies (`facts=`), resolved by the product from its source of truth:
`ccv_assinado`, `contrato_banco_ou_escritura_assinado`, `itbi_pago`, `registro_concluido_ou_nao_financiado`,
`pagamento_ou_escritura_assinada`, `todas_as_trilhas_concluidas`, `tem_motivo`. Grants (`requires=`):
`proposta.avaliar`, `minuta.aprovar` (the Owner or a role holding it -- the product resolves who).

Event names are snake_case, past tense, free of text and personal data (events are immutable -- LGPD): text lives in a
mutable table and the event carries its id. Names not in the SPEC §7 list are the pack's additions, marked
`ADDITION` below, for the agency's operator to validate.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable, Mapping, Optional

from noctusai_lib.domain.state_machine import Edge, StateMachine

PROCESSO_VENDA_STREAM_TYPE = "processo_venda"
MINUTA_STREAM_TYPE = "minuta"

GRANT_AVALIAR_PROPOSTA = "proposta.avaliar"
GRANT_APROVAR_MINUTA = "minuta.aprovar"

#: Events common to every track (self-loops: they change data, not the sub-stage). The consumer appends them with the `trilha` key.
CORRECAO_EVENT = "subetapa_corrigida"
EVENTOS_DE_DADOS: tuple[str, ...] = (
    "campos_da_trilha_atualizados", "proxima_acao_definida", "comentario_adicionado", "documento_anexado", "documento_marcado",
)
#: Process-level events that are not state edges (they never move the process machine).
EVENTOS_TRANSVERSAIS: tuple[str, ...] = (
    "acesso_concedido", "acesso_revogado", "escrevente_definido", "documento_vinculado", "contrato_versao_gerada", "apontamento_registrado", "apontamento_decidido",
    "etapa_movida_manualmente",
)
#: A person dragged the sale's card to another stage of the board. It moves ONLY the card (the stage the board shows): no track, no sub-stage, no
#: task and no notice changes, so it is not an edge of any machine. Payload: `de_etapa`, `para_etapa` (track keys), `motivo_texto_id` (required
#: when going back), `por`. The consumer decides how long the shown stage holds (see `sentido_da_etapa` for the direction).
ETAPA_MOVIDA_EVENT = "etapa_movida_manualmente"

MODALIDADES: tuple[str, ...] = ("a_vista", "financiado", "fgts", "permuta", "parcelado")
#: ADDITION (pack data, operator to validate): which modalities open the financing track vs the deed track.
MODALIDADES_FINANCIAMENTO: frozenset[str] = frozenset({"financiado", "fgts"})
MODALIDADES_ESCRITURA: frozenset[str] = frozenset({"a_vista", "permuta", "parcelado"})
#: rev10: a financed sale at a bank that has BOTH a physical and a digital registry asks which one (a field of the financing track).
REGISTRO_VIAS: tuple[str, ...] = ("fisico", "digital")
BANCOS_COM_REGISTRO_DIGITAL: frozenset[str] = frozenset({"caixa", "itau"})
#: Guards that are NOT preconditions but "does this step even exist for this sale": a step whose guard of this kind fails is HIDDEN, not shown
#: blocked (the consumer resolves them in its facts; they never gate the event store).
GUARDAS_DE_APLICABILIDADE: frozenset[str] = frozenset({
    "fluxo_antigo_de_certidoes", "fluxo_novo_de_certidoes", "registro_pela_one", "registro_pelo_banco", "itbi_a_fazer", "itbi_ja_pago",
    "assinatura_do_banco_pendente", "assinatura_do_banco_feita", "devolve_ao_banco", "sem_devolucao_ao_banco",
})

#: `instante` = an ISO-8601 date AND time with offset (contract versions show hour: several a day, D33).
CAMPO_TIPOS: tuple[str, ...] = ("valor", "data", "instante", "inteiro", "booleano", "enum", "referencia")

#: When the down payment falls due (SPEC D29): at signing, within 24h / 48h (a weekend), or on a date.
SINAL_VENCIMENTOS: tuple[str, ...] = ("na_assinatura", "ate_24h", "ate_48h", "data")
#: Milestones an installment ("entrada") can be tied to, in the order they happen (D29). `data` = a calendar date;
#: `dias_corridos` = N calendar days counted from one of the EVENT milestones (`apos`, see `MARCOS_DE_EVENTO`).
MARCOS_DA_ENTRADA: tuple[str, ...] = (
    "na_assinatura", "na_entrega_das_certidoes_dos_vendedores", "na_apresentacao_do_boleto", "na_assinatura_da_escritura",
    "na_assinatura_do_contrato_de_financiamento", "dias_corridos", "data")
#: The marcos that are EVENTS of the sale (what a `dias_corridos` installment can count from).
MARCOS_DE_EVENTO: tuple[str, ...] = tuple(m for m in MARCOS_DA_ENTRADA if m not in ("dias_corridos", "data"))
#: Cash sale only: the seller's boleto (issued after the private contract) and the deed. With a financing the bank contract IS the deed.
MARCOS_SO_SEM_FINANCIAMENTO: tuple[str, ...] = ("na_apresentacao_do_boleto", "na_assinatura_da_escritura")
#: Financed sale only.
MARCOS_SO_COM_FINANCIAMENTO: tuple[str, ...] = ("na_assinatura_do_contrato_de_financiamento",)
FINANCIAMENTO_MARCO = "na_assinatura_do_contrato_de_financiamento"


@dataclass(frozen=True)
class CampoDef:
    """A typed status field. There is NO free-text type: text goes to a mutable table and the field is a `referencia`."""

    nome: str
    tipo: str
    opcoes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.tipo not in CAMPO_TIPOS:
            raise ValueError(f"campo {self.nome!r}: tipo {self.tipo!r} not in {CAMPO_TIPOS}")
        if (self.tipo == "enum") != bool(self.opcoes):
            raise ValueError(f"campo {self.nome!r}: options go with (and only with) the enum type")


@dataclass(frozen=True)
class TrilhaDef:
    """One parallel track: its machine, order in the list, the fields it carries and who it applies to."""

    chave: str
    nome: str
    ordem: int
    machine: StateMachine
    campos: tuple[CampoDef, ...]
    modalidades: Optional[frozenset[str]] = None  # None = every modality

    @property
    def estados_finais(self) -> frozenset[str]:
        return self.machine.terminal_states

    @property
    def estado_inicial(self) -> str:
        return self.machine.apply(None, ABERTURA_DAS_TRILHAS)

    def aplica(self, modalidade: str) -> bool:
        return self.modalidades is None or modalidade in self.modalidades


#: The creation edge of every track: accepting the proposal opens them (one event, every applicable track).
ABERTURA_DAS_TRILHAS = "proposta_aceita"


def _e(event: str, source: Optional[str], target: str, *, requires: Optional[str] = None, guards: Iterable[str] = ()) -> Edge:
    return Edge(event, source, target, requires=requires, guards=tuple(guards))


# --------------------------------------------------------------------------- the process (proposal phase)

#: What one negotiation round carries (event data). Money is INTEGER CENTS, dates are ISO `YYYY-MM-DD`: `validar_campo`.
PROPOSTA_CAMPOS: tuple[CampoDef, ...] = (
    CampoDef("rodada", "inteiro"), CampoDef("quem_propos", "enum", ("comprador", "vendedor")),
    CampoDef("valor", "valor"), CampoDef("forma", "enum", MODALIDADES), CampoDef("sinal", "valor"),
    CampoDef("validade", "data"), CampoDef("condicoes", "referencia"), CampoDef("motivo_recusa", "referencia"),
)

_PROCESSO_ESTADOS = ("recebida", "em_avaliacao", "devolvida_ao_corretor", "em_negociacao", "contraproposta",
                     "expirada", "em_andamento", "recusada", "desistida", "preterida", "encerrado", "cancelado")
_NEGOCIANDO = ("recebida", "em_avaliacao", "devolvida_ao_corretor", "em_negociacao", "contraproposta")
_ABERTOS = (*_NEGOCIANDO, "expirada", "em_andamento")

PROCESSO = StateMachine("processo_venda", states=_PROCESSO_ESTADOS, edges=(
    _e("proposta_registrada", None, "recebida"),
    _e("imported_initial_state", None, "em_andamento"),
    _e("proposta_avaliacao_iniciada", "recebida", "em_avaliacao", requires=GRANT_AVALIAR_PROPOSTA),  # ADDITION
    _e("proposta_avaliada", "em_avaliacao", "em_negociacao", requires=GRANT_AVALIAR_PROPOSTA),
    _e("proposta_devolvida_ao_corretor", "em_avaliacao", "devolvida_ao_corretor", requires=GRANT_AVALIAR_PROPOSTA),
    _e("proposta_reenviada", "devolvida_ao_corretor", "recebida"),  # ADDITION: the broker revises and resubmits
    _e("contraproposta_registrada", "em_negociacao", "contraproposta"),
    _e("contraproposta_registrada", "contraproposta", "contraproposta"),  # another round
    # Negotiation ROUNDS (SPEC D22-D24): any number, from either side. A round is an event carrying `rodada` (integer),
    # `valor` (integer cents), `forma`, `sinal` (integer cents), `validade` (ISO date): see PROPOSTA_CAMPOS. ADDITION: the
    # two named events refine the generic `contraproposta_registrada`, which stays for the legacy/imported vocabulary.
    _e("contraproposta_do_vendedor_registrada", "em_negociacao", "contraproposta"),
    _e("contraproposta_do_vendedor_registrada", "contraproposta", "contraproposta"),
    _e("contraproposta_do_comprador_registrada", "em_negociacao", "contraproposta"),
    _e("contraproposta_do_comprador_registrada", "contraproposta", "contraproposta"),
    # Expiry and renewal (ADDITION; operator to validate that a renewal goes back to evaluation, not to negotiation).
    *[_e("proposta_expirada", src, "expirada") for src in _NEGOCIANDO],
    _e("proposta_renovada", "expirada", "recebida"),
    _e("proposta_recusada", "expirada", "recusada"),
    # Competing proposals on one imovel are separate processes; accepting one retires the others (`concorrentes_a_preterir`).
    *[_e("proposta_preterida", src, "preterida") for src in (*_NEGOCIANDO, "expirada")],
    # rev6: the owner decides straight from `recebida` / `em_avaliacao` (no forced detour through `em_negociacao`): accept, refuse
    # or counter. Who may do it is unchanged (the product gates it by role); these edges only make the moves LEGAL.
    *[_e(ev, src, tgt) for src in ("recebida", "em_avaliacao")
      for ev, tgt in (("proposta_aceita", "em_andamento"), ("proposta_recusada", "recusada"),
                      ("contraproposta_do_vendedor_registrada", "contraproposta"),
                      ("contraproposta_do_comprador_registrada", "contraproposta"))],
    _e("proposta_aceita", "em_negociacao", "em_andamento"),
    _e("proposta_aceita", "contraproposta", "em_andamento"),
    _e("proposta_recusada", "em_negociacao", "recusada"),
    _e("proposta_recusada", "contraproposta", "recusada"),
    # ADDITION (contract rev5 5.7): the buyer/broker gives up; own end state so reports tell it from a refusal.
    *[_e("proposta_desistida", src, "desistida") for src in (*_NEGOCIANDO, "expirada")],
    _e("processo_encerrado", "em_andamento", "encerrado", guards=("todas_as_trilhas_concluidas",)),
    *[_e("processo_cancelado", s, "cancelado", guards=("tem_motivo",)) for s in _ABERTOS],
))

# --------------------------------------------------------------------------- the tracks

_T1 = StateMachine("trilha_documentos", states=(
    "a_solicitar", "solicitados", "recebidos_parcialmente", "completos", "certidoes_emitidas",
    "certidao_positiva_em_analise", "aprovado_pelo_juridico", "documentos_conferidos"), edges=(
    _e(ABERTURA_DAS_TRILHAS, None, "a_solicitar"),
    _e("documentos_solicitados", "a_solicitar", "solicitados"),
    _e("documentos_recebidos_parcialmente", "solicitados", "recebidos_parcialmente"),  # ADDITION (edge names T1)
    _e("documentos_completos", "solicitados", "completos"),
    _e("documentos_completos", "recebidos_parcialmente", "completos"),
    # rev10: the certidoes moved to the contract track. A sale opened BEFORE that keeps its old path (guard `fluxo_antigo_de_certidoes`,
    # which HIDES the step when it does not apply); a new one closes the documents stage by checking what came in.
    _e("certidoes_emitidas", "completos", "certidoes_emitidas", guards=("fluxo_antigo_de_certidoes",)),
    _e("documentos_conferidos", "completos", "documentos_conferidos", guards=("fluxo_novo_de_certidoes",)),
    _e("certidao_positiva_encontrada", "certidoes_emitidas", "certidao_positiva_em_analise"),
    _e("certidao_positiva_analisada", "certidao_positiva_em_analise", "certidoes_emitidas"),
    _e("documentos_aprovados_pelo_juridico", "certidoes_emitidas", "aprovado_pelo_juridico"),
))

_T2 = StateMachine("trilha_contrato", states=(
    "em_redacao", "aguardando_aprovacao", "devolvido_para_ajuste", "aprovado", "em_revisao_pelas_partes",
    "aguardando_assinatura", "assinado", "certidoes_a_emitir", "certidoes_do_contrato_emitidas",
    "certidao_positiva_do_contrato_em_analise", "de_acordo_das_partes", "certificado_enviado"), edges=(
    # rev10: a NEW sale opens on the certidoes (issue them, then assemble the contract). The sales that opened on `em_redacao` keep folding.
    _e(ABERTURA_DAS_TRILHAS, None, "certidoes_a_emitir"),
    _e("certidoes_do_contrato_emitidas", "certidoes_a_emitir", "certidoes_do_contrato_emitidas"),
    _e("certidao_positiva_do_contrato_encontrada", "certidoes_do_contrato_emitidas", "certidao_positiva_do_contrato_em_analise"),
    _e("certidao_positiva_do_contrato_analisada", "certidao_positiva_do_contrato_em_analise", "certidoes_do_contrato_emitidas"),
    _e("certidoes_do_contrato_aprovadas", "certidoes_do_contrato_emitidas", "em_redacao"),
    _e("minuta_enviada_para_aprovacao", "em_redacao", "aguardando_aprovacao"),
    _e("minuta_enviada_para_aprovacao", "devolvido_para_ajuste", "aguardando_aprovacao"),
    _e("minuta_devolvida", "aguardando_aprovacao", "devolvido_para_ajuste", requires=GRANT_APROVAR_MINUTA),
    _e("minuta_devolvida", "em_revisao_pelas_partes", "devolvido_para_ajuste"),
    _e("minuta_aprovada", "aguardando_aprovacao", "aprovado", requires=GRANT_APROVAR_MINUTA),
    _e("minuta_enviada_as_partes", "aprovado", "em_revisao_pelas_partes"),
    # rev10: the parties answer "De acordo" (any number of adjust rounds before it); only then the contract goes to signature.
    _e("partes_de_acordo", "em_revisao_pelas_partes", "de_acordo_das_partes"),
    _e("ccv_enviado_para_assinatura", "de_acordo_das_partes", "aguardando_assinatura"),  # ADDITION (D4Sign)
    _e("ccv_enviado_para_assinatura", "em_revisao_pelas_partes", "aguardando_assinatura", guards=("fluxo_antigo_de_certidoes",)),
    _e("ccv_assinado", "aguardando_assinatura", "assinado"),
    _e("certificado_de_assinatura_enviado", "assinado", "certificado_enviado"),
))

_T3 = StateMachine("trilha_sinal", states=("aguardando_pagamento", "pago"), edges=(
    _e(ABERTURA_DAS_TRILHAS, None, "aguardando_pagamento"),
    _e("sinal_pago", "aguardando_pagamento", "pago"),
))

#: ITBI is a sub-stage of T4 (SPEC D27), not of the closing: the guide is issued with the contract (the bank's or the deed)
#: for the buyer to pay, has a legal due date (per municipality: `REGRAS_ITBI`, data), and the registry only protocols
#: once it is paid. The same events serve both T4 variants (they are mutually exclusive by modality).
ITBI_EVENTOS: tuple[str, ...] = ("itbi_guia_emitida", "itbi_pagamento_aguardado", "itbi_vencido", "itbi_pago")
_ITBI_ESTADOS = ("itbi_guia_emitida", "itbi_aguardando_pagamento", "itbi_vencido", "itbi_pago")


def _itbi_edges(antes: str) -> tuple[Edge, ...]:
    """The ITBI run hanging off `antes`: guide issued -> awaiting payment -> paid (or overdue, then paid late)."""
    return (
        _e("itbi_guia_emitida", antes, "itbi_guia_emitida"),
        _e("itbi_pagamento_aguardado", "itbi_guia_emitida", "itbi_aguardando_pagamento"),
        _e("itbi_vencido", "itbi_aguardando_pagamento", "itbi_vencido"),
        _e("itbi_pago", "itbi_aguardando_pagamento", "itbi_pago"),
        _e("itbi_pago", "itbi_vencido", "itbi_pago"),
    )


_T4A = StateMachine("trilha_financiamento", states=(
    "documentacao_do_comprador", "simulacao", "analise_de_credito", "credito_aprovado", "credito_reprovado",
    "avaliacao_vistoria_agendada", "avaliacao_laudo_emitido", "analise_juridica", "contrato_banco_em_confeccao",
    "contrato_banco_enviado_ao_banco", "contrato_banco_em_analise", "contrato_banco_aprovado",
    *_ITBI_ESTADOS, "assinatura_banco_agendada", "contrato_banco_assinado", "assinado"), edges=(
    # rev10: the financing opens with the credit ALREADY approved (a financed proposal is never registered without it). A refusal is a
    # correction (`credito_reprovado` from here); the old first steps stay reachable from it, and old streams keep folding.
    _e(ABERTURA_DAS_TRILHAS, None, "credito_aprovado"),
    _e("credito_reprovado", "credito_aprovado", "credito_reprovado"),
    _e("documentos_do_comprador_pedidos", "credito_reprovado", "documentacao_do_comprador"),
    _e("simulacao_realizada", "documentacao_do_comprador", "simulacao"),
    _e("simulacao_realizada", "credito_reprovado", "simulacao"),
    _e("analise_de_credito_iniciada", "simulacao", "analise_de_credito"),
    _e("credito_aprovado", "analise_de_credito", "credito_aprovado"),
    _e("credito_reprovado", "analise_de_credito", "credito_reprovado"),
    _e("vistoria_agendada", "credito_aprovado", "avaliacao_vistoria_agendada"),
    _e("laudo_emitido", "avaliacao_vistoria_agendada", "avaliacao_laudo_emitido"),
    _e("laudo_emitido", "credito_aprovado", "avaliacao_laudo_emitido"),
    _e("analise_juridica_iniciada", "avaliacao_laudo_emitido", "analise_juridica"),
    _e("analise_juridica_concluida", "analise_juridica", "contrato_banco_em_confeccao"),
    _e("contrato_banco_enviado_ao_banco", "contrato_banco_em_confeccao", "contrato_banco_enviado_ao_banco"),
    _e("contrato_banco_em_analise_pelo_banco", "contrato_banco_enviado_ao_banco", "contrato_banco_em_analise"),
    _e("contrato_banco_aprovado", "contrato_banco_em_analise", "contrato_banco_aprovado"),
    _e("contrato_banco_reprovado", "contrato_banco_em_analise", "contrato_banco_em_confeccao"),
    # rev10: the bank contract is SIGNED first; the ITBI guide and receipt come AFTER it. A bank whose registry is digital and done by the
    # bank itself skips the ITBI and the registry (`itbi_e_registro_com_o_banco`). The old order (ITBI before the signature) still finishes.
    _e("assinatura_banco_agendada", "contrato_banco_aprovado", "assinatura_banco_agendada"),
    _e("contrato_banco_assinado", "assinatura_banco_agendada", "contrato_banco_assinado"),
    _e("itbi_guia_emitida", "contrato_banco_assinado", "itbi_guia_emitida", guards=("registro_pela_one", "itbi_a_fazer")),
    *_itbi_edges("contrato_banco_assinado")[1:],
    _e("assinatura_banco_agendada", "itbi_pago", "assinatura_banco_agendada", guards=("assinatura_do_banco_pendente",)),
    _e("financiamento_concluido", "contrato_banco_assinado", "assinado", guards=("itbi_ja_pago",)),
    _e("financiamento_concluido", "itbi_pago", "assinado", guards=("assinatura_do_banco_feita",)),
    _e("itbi_e_registro_com_o_banco", "contrato_banco_assinado", "assinado", guards=("registro_pelo_banco",)),
))

_T4B = StateMachine("trilha_escritura", states=(
    "documentos_da_escritura", "minuta_com_escrevente", *_ITBI_ESTADOS, "data_agendada", "escritura_assinada", "escritura_devolvida", "compradores_avisados_da_escritura"), edges=(
    _e(ABERTURA_DAS_TRILHAS, None, "documentos_da_escritura"),
    _e("minuta_da_escritura_recebida", "documentos_da_escritura", "minuta_com_escrevente"),
    *_itbi_edges("minuta_com_escrevente"),  # SPEC row 5b: minuta -> guia do ITBI emitida -> ITBI pago -> data agendada
    _e("escritura_agendada", "itbi_pago", "data_agendada"),
    _e("escritura_assinada", "data_agendada", "escritura_assinada"),
    # rev10 (cash): the notary clerk who makes the deed also arranges the registry; ours is to get the physical deed back (scan it) and tell the buyers.
    _e("escritura_devolvida_pelo_cartorio", "escritura_assinada", "escritura_devolvida"),
    _e("compradores_avisados_da_escritura", "escritura_devolvida", "compradores_avisados_da_escritura"),
))

_T5 = StateMachine("trilha_registro", states=(
    "registro_a_protocolar", "registro_protocolado", "registro_em_exigencia",
    "registro_emolumentos_pagos", "registro_concluido", "registro_retirado", "compradores_avisados_do_registro", "registro_com_o_banco"), edges=(
    _e(ABERTURA_DAS_TRILHAS, None, "registro_a_protocolar"),
    # The registry only protocols once the CCV and the bank contract / deed are signed AND the ITBI is paid (D27).
    _e("registro_protocolado", "registro_a_protocolar", "registro_protocolado",
       guards=("registro_pela_one", "ccv_assinado", "contrato_banco_ou_escritura_assinado", "itbi_pago")),
    _e("registro_feito_pelo_banco", "registro_a_protocolar", "registro_com_o_banco", guards=("registro_pelo_banco",)),
    _e("registro_exigencia_registrada", "registro_protocolado", "registro_em_exigencia"),
    _e("registro_exigencia_cumprida", "registro_em_exigencia", "registro_protocolado"),
    _e("registro_emolumentos_pagos", "registro_protocolado", "registro_emolumentos_pagos"),
    _e("registro_concluido", "registro_emolumentos_pagos", "registro_concluido"),
    # rev10: after the registry is done we pick the papers up and tell the buyers
    _e("registro_retirado_do_cartorio", "registro_concluido", "registro_retirado"),
    _e("compradores_avisados_do_registro", "registro_retirado", "compradores_avisados_do_registro"),
))

#: Closing (D31): payment to the seller, keys, invoice. Opens with the others; every step waits on a named fact.
_T6 = StateMachine("trilha_encerramento", states=(
    "pagamento_aguardando_liberacao", "vendedor_pago", "chaves_agendadas", "chaves_entregues",
    "nota_fiscal_a_emitir", "nota_fiscal_emitida", "contrato_devolvido_ao_banco", "encerramento_concluido"), edges=(
    _e(ABERTURA_DAS_TRILHAS, None, "pagamento_aguardando_liberacao"),
    # rev10 (financed): the registry papers go back to the bank, THEN the bank pays the seller. Cash, and a bank that does it all, skip the return.
    _e("contrato_devolvido_ao_banco", "pagamento_aguardando_liberacao", "contrato_devolvido_ao_banco",
       guards=("devolve_ao_banco", "registro_retirado_ou_dispensado")),
    _e("vendedor_pago", "contrato_devolvido_ao_banco", "vendedor_pago"),
    _e("vendedor_pago", "pagamento_aguardando_liberacao", "vendedor_pago", guards=("sem_devolucao_ao_banco", "registro_concluido_ou_nao_financiado")),
    _e("chaves_agendadas", "vendedor_pago", "chaves_agendadas", guards=("pagamento_ou_escritura_assinada",)),
    _e("chaves_entregues", "chaves_agendadas", "chaves_entregues"),
    _e("nota_fiscal_solicitada", "chaves_entregues", "nota_fiscal_a_emitir"),
    _e("nota_fiscal_emitida", "nota_fiscal_a_emitir", "nota_fiscal_emitida"),
    # rev10: more than one invoice is possible; the track ends when keys are delivered AND the invoices are all issued
    _e("nota_fiscal_solicitada", "nota_fiscal_emitida", "nota_fiscal_a_emitir"),
    _e("notas_fiscais_concluidas", "nota_fiscal_emitida", "encerramento_concluido"),
))


def _c(nome: str, tipo: str, *opcoes: str) -> CampoDef:
    return CampoDef(nome, tipo, tuple(opcoes))


#: One spelling with the product catalog (rev6): `banco_do_brasil`. Legacy `bb` is read as an alias (`BANCO_ALIAS`), never written.
BANCOS: tuple[str, ...] = ("itau", "bradesco", "santander", "caixa", "banco_do_brasil", "c6", "inter", "outro")
BANCO_ALIAS: Mapping[str, str] = {"bb": "banco_do_brasil"}
_BANCOS = BANCOS

TRILHAS: tuple[TrilhaDef, ...] = (
    TrilhaDef("documentos", "Documentos e certidoes", 2, _T1, (
        _c("matricula_anexada", "booleano"), _c("iptu_anexado", "booleano"), _c("fgts_aplicavel", "booleano"),
        _c("pendencias", "referencia"))),
    TrilhaDef("contrato", "Contrato de compra e venda", 3, _T2, (
        _c("versao_vigente", "inteiro"), _c("versao_gerada_em", "instante"), _c("rodada", "inteiro"), _c("apontamentos_abertos", "inteiro"),
        _c("modalidade_de_assinatura", "enum", "d4sign", "presencial"), _c("assinatura_d4sign", "referencia"))),
    TrilhaDef("sinal", "Sinal", 1, _T3, (
        _c("valor", "valor"), _c("vencimento", "enum", *SINAL_VENCIMENTOS), _c("data_prevista", "data"), _c("data_paga", "data"), _c("comprovante", "referencia"))),
    TrilhaDef("financiamento", "Financiamento", 4, _T4A, (
        _c("banco", "enum", *_BANCOS), _c("contato_no_banco", "referencia"), _c("valor_financiado", "valor"),
        _c("usa_fgts", "booleano"), _c("previsao", "data"), _c("itbi_municipio", "referencia"), _c("itbi_valor", "valor"), _c("itbi_data_emissao", "data"),
        _c("itbi_prazo_legal", "data"), _c("itbi_data_paga", "data"), _c("itbi_guia", "referencia"),
        _c("itbi_comprovante", "referencia"), _c("pendencias", "referencia"),
        _c("origem_do_financiamento", "enum", "aprovado_em_outro_lugar", "com_a_one"), _c("registro_via", "enum", *REGISTRO_VIAS)),
        modalidades=MODALIDADES_FINANCIAMENTO),
    TrilhaDef("escritura", "Escritura", 4, _T4B, (
        _c("cartorio", "referencia"), _c("escrevente", "referencia"), _c("data_hora", "data"),
        _c("partes_confirmadas", "booleano"), _c("itbi_municipio", "referencia"), _c("itbi_valor", "valor"), _c("itbi_data_emissao", "data"),
        _c("itbi_prazo_legal", "data"), _c("itbi_data_paga", "data"), _c("itbi_guia", "referencia"),
        _c("itbi_comprovante", "referencia"), _c("pendencias", "referencia"),
        # Days the notary takes to give the signed deed back: it varies by city, so it is typed, never a default.
        _c("escritura_prazo_devolucao_dias", "inteiro")),
        modalidades=MODALIDADES_ESCRITURA),
    TrilhaDef("registro", "Registro", 5, _T5, (
        _c("cartorio", "referencia"), _c("data_entrada_cartorio", "data"), _c("protocolo", "referencia"),
        _c("exigencia", "referencia"), _c("data_exigencia", "data"), _c("data_registro", "data"),
        _c("previsao_registro", "data")), modalidades=MODALIDADES_FINANCIAMENTO),
    TrilhaDef("encerramento", "Encerramento", 6, _T6, (
        _c("pagamento_data_prevista", "data"), _c("pagamento_data_paga", "data"), _c("chaves_data", "data"), _c("chaves_prazo_dias", "inteiro"),
        _c("chaves_entregue_por", "referencia"), _c("nota_fiscal_numero", "referencia"),
        # D34: the invoice carries its number + issue date and NO value (the value is the commission: owner-only financeiro).
        _c("nota_fiscal_data_emissao", "data"))),
)
_BY_CHAVE = {t.chave: t for t in TRILHAS}


#: ITBI legal term, in days after the guide is issued, PER MUNICIPALITY. Pack DATA (SPEC D27): the agency fills it in;
#: nothing in code knows a city. An unknown municipality is an error, never a guessed default.
REGRAS_ITBI: Mapping[str, int] = {}


def prazo_legal_itbi(municipio: str, emissao_iso: str, regras: Optional[Mapping[str, int]] = None) -> str:
    """ISO due date of an ITBI guide: issue date + the municipality's legal term from `regras` (default `REGRAS_ITBI`)."""
    tabela = REGRAS_ITBI if regras is None else regras
    if municipio not in tabela:
        raise KeyError(f"no ITBI term declared for municipality {municipio!r}; declared: {sorted(tabela)}")
    return (date.fromisoformat(emissao_iso) + timedelta(days=tabela[municipio])).isoformat()


def validar_campo(campo: CampoDef, valor: object) -> bool:
    """Is `valor` a legal value for `campo`? `valor` = integer cents >= 0 (never float, never bool); `data` = ISO
    `YYYY-MM-DD`; `inteiro` = int >= 0; `enum` = one of the options; `referencia` = a uuid string (never free text)."""
    if campo.tipo in ("valor", "inteiro"):
        return isinstance(valor, int) and not isinstance(valor, bool) and valor >= 0
    if campo.tipo == "booleano":
        return isinstance(valor, bool)
    if campo.tipo == "enum":
        return valor in campo.opcoes
    if campo.tipo == "data":
        try:
            return isinstance(valor, str) and date.fromisoformat(valor).isoformat() == valor
        except ValueError:
            return False
    if campo.tipo == "instante":
        try:
            return isinstance(valor, str) and "T" in valor and datetime.fromisoformat(valor).utcoffset() is not None
        except ValueError:
            return False
    if campo.tipo == "referencia":
        try:
            return isinstance(valor, str) and str(uuid.UUID(valor)) == valor.lower()
        except ValueError:
            return False
    return False


def marco_aplicavel(marco: str, *, financiado: bool) -> bool:
    """Whether an installment milestone exists in this kind of sale (boleto / deed: cash only; bank contract: financed only)."""
    return marco not in (MARCOS_SO_SEM_FINANCIAMENTO if financiado else MARCOS_SO_COM_FINANCIAMENTO)


def problema_de_marco(marco: object, *, dias: object = None, apos: object = None, data: object = None,
                      financiado: Optional[bool] = None) -> Optional[str]:
    """The one rule for an installment's "when is it paid" (shared by the pack and the product): returns the problem, or None.
    `dias_corridos` needs `dias` (integer >= 1) and `apos` (an event marco that exists in this sale) and nothing else;
    counting from the financing signing is refused (the installment would necessarily fall AFTER it, D29). Only `data`
    carries a date. `financiado=None` = the kind of sale is unknown: applicability is not checked."""
    if marco not in MARCOS_DA_ENTRADA:
        return f"marco {marco!r} not in {MARCOS_DA_ENTRADA}"
    if financiado is not None and not marco_aplicavel(str(marco), financiado=financiado):
        return f"marco {marco!r} does not exist in a {'financed' if financiado else 'cash'} sale"
    if marco == "dias_corridos":
        if not (isinstance(dias, int) and not isinstance(dias, bool) and dias >= 1):
            return "marco 'dias_corridos' needs `dias` as an integer >= 1"
        if apos not in MARCOS_DE_EVENTO:
            return f"marco 'dias_corridos' needs `apos` in {MARCOS_DE_EVENTO}"
        if apos == FINANCIAMENTO_MARCO:
            return "falls after the financing-contract signing (counted from it)"
        if financiado is not None and not marco_aplicavel(str(apos), financiado=financiado):
            return f"`apos` {apos!r} does not exist in a {'financed' if financiado else 'cash'} sale"
        if data is not None:
            return "only the 'data' marco carries a date"
    elif dias is not None or apos is not None:
        return "only the 'dias_corridos' marco carries `dias` / `apos`"
    if marco == "data":
        if not validar_campo(CampoDef("data", "data"), data):
            return "marco 'data' needs an ISO date"
    elif marco != "dias_corridos" and data is not None:
        return "only the 'data' marco carries a date"
    return None


def validar_entradas(entradas: Iterable[Mapping[str, object]], *, assinatura_financiamento: Optional[str] = None,
                     valor_proposto: Optional[int] = None, sinal: int = 0, fgts: int = 0,
                     saldo_financiado: int = 0, financiado: Optional[bool] = None) -> list[str]:
    """Check a payment composition (SPEC D23/D29); returns the problems (empty = valid). Each entrada is
    `{valor: cents, marco: MARCOS_DA_ENTRADA, data?: ISO, dias?: int, apos?: marco}` (see `problema_de_marco`). No entrada may
    fall AFTER the financing-contract signing (the bank contract has the force of a deed: no balance is paid after it) --
    checked for a dated one when `assinatura_financiamento` (ISO date) is known, and always for a `dias_corridos` counted from
    it; `financiado` (when known) also refuses the marcos that do not exist in that kind of sale; and, with `valor_proposto`,
    sinal + entradas + FGTS + financed balance must add up to it exactly (integer cents)."""
    problemas: list[str] = []
    total = 0
    for n, e in enumerate(entradas, 1):
        v, marco, data = e.get("valor"), e.get("marco"), e.get("data")
        if not (isinstance(v, int) and not isinstance(v, bool) and v > 0):
            problemas.append(f"entrada {n}: valor must be integer cents > 0")
            continue
        total += v
        p = problema_de_marco(marco, dias=e.get("dias"), apos=e.get("apos"), data=data, financiado=financiado)
        if p:
            problemas.append(f"entrada {n}: {p}")
        elif marco == "data" and assinatura_financiamento and str(data) > assinatura_financiamento:
            problemas.append(f"entrada {n}: falls after the financing-contract signing ({assinatura_financiamento})")
    if valor_proposto is not None and sinal + total + fgts + saldo_financiado != valor_proposto:
        problemas.append("composition does not add up to the proposed value")
    return problemas


def concorrentes_a_preterir(abertas: Mapping[str, str], aceita: str) -> tuple[str, ...]:
    """Competing proposals on one imovel: `abertas` = `{processo_id: estado}` for that imovel. When `aceita` is accepted,
    every OTHER process still in the proposal phase gets `proposta_preterida` (sorted, deterministic)."""
    return tuple(sorted(pid for pid, est in abertas.items() if pid != aceita and est in (*_NEGOCIANDO, "expirada")))


def trilha(chave: str) -> TrilhaDef:
    try:
        return _BY_CHAVE[chave]
    except KeyError:
        raise KeyError(f"unknown track {chave!r}; declared: {sorted(_BY_CHAVE)}") from None


def trilhas_para(modalidade: str) -> tuple[TrilhaDef, ...]:
    """The tracks `proposta_aceita{modalidade}` opens, in list order."""
    if modalidade not in MODALIDADES:
        raise ValueError(f"unknown modalidade {modalidade!r}; declared: {MODALIDADES}")
    return tuple(t for t in TRILHAS if t.aplica(modalidade))


def todos_os_eventos() -> frozenset[str]:
    """Every event name the pack can produce (edges + the data/cross-cutting events + the manual correction + the property's ad)."""
    names = {e.event for m in (PROCESSO, *(t.machine for t in TRILHAS)) for e in m.edges}
    return frozenset(names | set(EVENTOS_DE_DADOS) | set(EVENTOS_TRANSVERSAIS) | {CORRECAO_EVENT} | set(EVENTOS_DO_ANUNCIO))


# --------------------------------------------------------------------------- the property's ad (owner 2026-12-12, phase 1)
#
# While a sale HOLDS its property (an accepted proposal, until the deal falls), the property must be off the agency's ads (site and portals);
# when the deal falls it goes back. Phase 1 is by hand: the consumer raises a notice ("tirar" / "reativar") and a person answers "Feito", which
# is an event (who and when ride on its metadata). `pendente` = the action still owed (`retirar` | `reativar` | None); `fora` = the ad was
# taken off (as far as the recorded "Feito"s say). Phase 2 (the consumer writes the ad state to its CRM itself) is marked at the consumer's seam.
# A change of `pendente` is RECORDED (`anuncio_pendencia_definida {acao}`), in the same append as the event that caused it: the fold reads the
# owed action from the log, never re-derives it, so a sale recorded before this rule existed owes nothing retroactively.

ANUNCIO_PENDENCIA_DEFINIDA = "anuncio_pendencia_definida"
ANUNCIO_RETIRADO = "anuncio_retirado"
ANUNCIO_REATIVADO = "anuncio_reativado"
EVENTOS_DO_ANUNCIO: tuple[str, ...] = (ANUNCIO_PENDENCIA_DEFINIDA, ANUNCIO_RETIRADO, ANUNCIO_REATIVADO)
ACOES_DO_ANUNCIO: tuple[str, ...] = ("retirar", "reativar")


def anuncio_apos(pendente: Optional[str], fora: bool, *, segurava: bool, segura: bool) -> tuple[Optional[str], bool]:
    """The ad's `(pendente, fora)` after an event, from whether the sale held its property before (`segurava`) and after (`segura`).
    Taking the property: take the ad off -- unless a put-back is still owed (then it never went back: nothing to do). Releasing it: put the ad
    back -- unless the take-down was never done (then it never left: nothing to do). No change of holding, no change of the ad."""
    if segura and not segurava:
        if pendente == "reativar":
            return None, fora
        return (None, fora) if fora else ("retirar", fora)
    if segurava and not segura:
        if pendente == "retirar":
            return None, fora
        return ("reativar", fora) if fora else (None, fora)
    return pendente, fora


def anuncio_feito(pendente: Optional[str]) -> tuple[str, bool]:
    """The "Feito" of the action owed: `(event name, fora after it)`. Nothing owed is a caller error (the consumer answers it with a 409)."""
    if pendente == "retirar":
        return ANUNCIO_RETIRADO, True
    if pendente == "reativar":
        return ANUNCIO_REATIVADO, False
    raise ValueError(f"no ad action is owed (pendente={pendente!r})")


def etapa_principal(estados: Mapping[str, str], prazos: Optional[Mapping[str, Optional[date]]] = None, *,
                    trilhas: Iterable[TrilhaDef] = TRILHAS) -> Optional[str]:
    """The derived main stage: the first track, in `ordem`, not yet in a final state; two tracks with the same `ordem`
    -> the one with the nearest due date (no date sorts last, then by key). `estados` = `{trilha: sub-stage}` of the
    OPEN tracks (a track not opened for this modality is simply absent). None when every open track is finished.
    `trilhas` is the declaration to read (default: this pack); another agency passes its own."""
    prazos = prazos or {}
    by_key = {t.chave: t for t in trilhas}
    abertas = [by_key[k] for k in estados if k in by_key and estados[k] not in by_key[k].estados_finais]
    if not abertas:
        return None
    return min(abertas, key=lambda t: (t.ordem, prazos.get(t.chave) is None, prazos.get(t.chave) or date.max, t.chave)).chave


def sentido_da_etapa(de: str, para: str) -> str:
    """Direction of a manual card move between two track keys, in the BOARD's order (the declaration order of `TRILHAS`, which is the order of
    its columns, left to right; NOT `ordem`, which is the order the work is chased in and puts the down payment first): `frente`, `tras` or
    `mesma`. A key the pack does not declare is a programming error (KeyError)."""
    posicao = {t.chave: i for i, t in enumerate(TRILHAS)}
    a, b = posicao[de], posicao[para]
    return "mesma" if a == b else ("frente" if b > a else "tras")


def correcao_valida(chave: str, para_subetapa: str, tem_motivo: bool) -> bool:
    """`subetapa_corrigida{motivo}`: permissive inside the track (any of ITS sub-stages), but never without a reason."""
    return bool(tem_motivo) and para_subetapa in trilha(chave).machine.states


def estado_importado_valido(chave: str, subetapa: str) -> bool:
    """`imported_initial_state{trilhas}`: the sub-stage carried over from a legacy card must exist in the track."""
    return subetapa in trilha(chave).machine.states


__all__ = [
    "ABERTURA_DAS_TRILHAS", "ACOES_DO_ANUNCIO", "ANUNCIO_PENDENCIA_DEFINIDA", "ANUNCIO_REATIVADO", "ANUNCIO_RETIRADO", "EVENTOS_DO_ANUNCIO", "anuncio_apos", "anuncio_feito", "CAMPO_TIPOS", "CORRECAO_EVENT", "ETAPA_MOVIDA_EVENT", "CampoDef", "EVENTOS_DE_DADOS", "EVENTOS_TRANSVERSAIS",
    "GRANT_APROVAR_MINUTA", "GRANT_AVALIAR_PROPOSTA", "MINUTA_STREAM_TYPE", "MODALIDADES", "MODALIDADES_ESCRITURA",
    "MODALIDADES_FINANCIAMENTO", "ITBI_EVENTOS", "REGISTRO_VIAS", "BANCOS_COM_REGISTRO_DIGITAL", "GUARDAS_DE_APLICABILIDADE", "BANCOS", "BANCO_ALIAS", "REGRAS_ITBI", "PROCESSO", "PROPOSTA_CAMPOS", "PROCESSO_VENDA_STREAM_TYPE", "TRILHAS", "TrilhaDef", "concorrentes_a_preterir", "correcao_valida",
    "estado_importado_valido", "etapa_principal", "sentido_da_etapa", "validar_entradas", "todos_os_eventos", "MARCOS_DA_ENTRADA", "MARCOS_DE_EVENTO", "MARCOS_SO_SEM_FINANCIAMENTO", "MARCOS_SO_COM_FINANCIAMENTO", "FINANCIAMENTO_MARCO", "marco_aplicavel", "problema_de_marco", "SINAL_VENCIMENTOS", "prazo_legal_itbi", "trilha", "trilhas_para", "validar_campo",
]
