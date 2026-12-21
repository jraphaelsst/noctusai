"""Strict request bodies (contract § 1/§ 5.7): `extra="forbid"` -- an unknown or misspelt field is a 422, never silently dropped.

Money is `StrictInt` (integer centavos, never float/str), dates are ISO `YYYY-MM-DD` strings checked as real calendar dates by the
domain (`campo_invalido`). One model per command; the table-driven track edges share `EdgeIn`.
"""
from __future__ import annotations

import re
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import Field, StrictBool, StrictInt, StrictStr, field_validator

from noctusai_lib.api import StrictHttpModel

from app.modules import documentos_coleta as coleta
from app.modules.imovel_hub.schemas import ImovelManualIn

from .errors import invalid

Data = Optional[StrictStr]


class Base(StrictHttpModel):
    expected_version: Optional[StrictInt] = Field(default=None, ge=0)


class SinalIn(StrictHttpModel):
    valor_centavos: StrictInt = Field(ge=0)
    vencimento: StrictStr
    data: Data = None


class EntradaIn(StrictHttpModel):
    valor_centavos: StrictInt = Field(gt=0)
    marco: StrictStr
    data: Data = None
    # marco `dias_corridos` only: "em `dias` dias corridos após `apos`" (an event marco of the sale; domain validates).
    dias: Optional[StrictInt] = None
    apos: Optional[StrictStr] = None


class SaldoIn(StrictHttpModel):
    valor_centavos: StrictInt = Field(ge=0)
    via: StrictStr


class ComposicaoIn(StrictHttpModel):
    valor_proposto_centavos: StrictInt = Field(gt=0)
    sinal: SinalIn
    entradas: list[EntradaIn] = Field(default_factory=list, max_length=20)
    fgts_centavos: StrictInt = Field(default=0, ge=0)
    # "FGTS: Sim" without a value yet. Optional and backward compatible: absent on every older event; read as "uses FGTS" when
    # `fgts_centavos` > 0 as well (see domain.usa_fgts).
    usa_fgts: Optional[StrictBool] = None
    # Marina 2026-12-21: known at the act of the proposal. A salaried buyer (CLT) proves income with payslips, anybody else with bank statements.
    comprador_clt: Optional[StrictBool] = None
    # A swap: the buyer gives a property as part of the payment, so each side is buyer AND seller. With a value the amount says it (like the FGTS).
    tem_permuta: Optional[StrictBool] = None
    permuta_centavos: StrictInt = Field(default=0, ge=0)
    saldo: SaldoIn
    banco: Optional[StrictStr] = None
    banco_texto: Optional[StrictStr] = Field(default=None, max_length=120)
    origem_financiamento: Optional[StrictStr] = None
    # rev9: where the credit was approved (`catalog.ORIGENS_CREDITO`). Optional on the wire; a FINANCED proposal needs it (domain), cash must not carry it.
    credito_aprovado_origem: Optional[StrictStr] = None
    assinatura_financiamento_data: Data = None


class ImovelCadastroIn(ImovelManualIn):
    """`POST /imoveis/manuais` from the sale screens: the manual captação body with the sale price REQUIRED (the pickers list properties
    for sale, so a property without a price would register and then never be found)."""
    valor_venda: float = Field(gt=0)


class ParceiraIn(StrictHttpModel):
    """`POST /parceiras`: a partner agency by name (the service trims, folds and refuses an empty or over-long one)."""
    nome: StrictStr = Field(max_length=400)


class EscreventeIn(StrictHttpModel):
    """The clerk of a cash sale: a catalog code (`catalog.ESCREVENTES`) and, only for `outro`, the name."""
    codigo: StrictStr = Field(min_length=1, max_length=40)
    nome: Optional[StrictStr] = Field(default=None, max_length=120)


class PropostaRegistradaIn(StrictHttpModel):
    #: the lead's case the proposal comes from (owner 2026-12-11): REQUIRED; absent -> 422 `lead_obrigatorio` (checked by the service, not as a generic missing field)
    caso_id: Optional[UUID] = None
    imovel_codigo: Optional[StrictStr] = Field(default=None, min_length=1, max_length=60)    # absent / null = a sale with no property in the system yet (partnership)
    comprador_nome: StrictStr = Field(min_length=1, max_length=120)
    forma: StrictStr
    validade: Data = None
    condicoes: Optional[StrictStr] = Field(default=None, max_length=2000)
    corretor_user_id: Optional[UUID] = None
    composicao: ComposicaoIn
    comprador_telefone: Optional[StrictStr] = None
    comprador_documento: Optional[StrictStr] = None
    escrevente: Optional[EscreventeIn] = None     # cash sales only (domain: 422 escrevente_so_a_vista); optional, can be set later
    corretor_parceiro_nome: Optional[StrictStr] = Field(default=None, max_length=120)    # the outside broker of a partnership (not a user): a name


class AvaliacaoIn(Base):
    nota: Optional[StrictStr] = Field(default=None, max_length=2000)


class MotivoIn(Base):
    motivo: StrictStr = Field(min_length=1, max_length=2000)
    motivo_codigo: Optional[StrictStr] = Field(default=None, max_length=60)


class ContrapropostaIn(Base):
    composicao: ComposicaoIn
    forma: Optional[StrictStr] = None            # the buyer may switch the form of payment mid-negotiation (financed -> cash -> financed)
    lado: Optional[Literal["vendedor", "gilson", "comprador"]] = None
    validade: Data = None
    condicoes: Optional[StrictStr] = Field(default=None, max_length=2000)


class ExpiradaIn(Base):
    rodada_n: Optional[StrictInt] = Field(default=None, ge=1)


class RenovadaIn(Base):
    nova_validade: StrictStr
    composicao: Optional[ComposicaoIn] = None


class AceitaIn(Base):
    """Both optional: the default is the last round's terms and the proposal's form of payment (one-button acceptance)."""
    modalidade: Optional[StrictStr] = None
    composicao: Optional[ComposicaoIn] = None


class EncerradoIn(Base):
    nota: Optional[StrictStr] = Field(default=None, max_length=2000)
    sem_nota_fiscal: Optional[StrictBool] = None
    motivo: Optional[StrictStr] = Field(default=None, max_length=2000)


class ReabertoIn(Base):
    motivo: StrictStr = Field(min_length=1, max_length=2000)


class ComentarioIn(Base):
    trilha: Optional[StrictStr] = None
    texto: StrictStr = Field(min_length=1, max_length=2000)
    visibilidade: Optional[Literal["status", "equipe"]] = None


class AcessoIn(Base):
    user_id: UUID
    motivo: Optional[StrictStr] = Field(default=None, max_length=500)


class ProximaAcaoIn(Base):
    trilha: StrictStr
    responsavel_user_id: Optional[UUID] = None     # proposal phase: required (checked by the domain); accepted sale: must be absent (rev8)
    prazo: Data = None
    texto: Optional[StrictStr] = Field(default=None, max_length=300)


class EscreventeDefinidoIn(Base):
    """`escrevente_definido`: set or change (or, with a null `codigo`, remove) the clerk of a cash sale."""
    codigo: Optional[StrictStr] = Field(default=None, max_length=40)
    nome: Optional[StrictStr] = Field(default=None, max_length=120)


class ImovelVinculadoIn(Base):
    """`imovel_vinculado`: attach the property to a case that was registered without one."""
    imovel_codigo: StrictStr = Field(min_length=1, max_length=60)


class AtendimentoVinculadoIn(Base):
    """`atendimento_vinculado` / `vinculo_do_atendimento_corrigido`: the card_hub atendimento of this sale and, when it has several contracts, which
    one. A null `atendimento_id` on the correction takes the link off."""
    atendimento_id: Optional[UUID] = None
    contrato_id: Optional[UUID] = None


class CadastroLeadIn(StrictHttpModel):
    """`POST /{pid}/partes/leads/cadastro`: a person nobody found, created IN Social Wiring (name + phone or e-mail)."""
    nome: str = Field(min_length=1, max_length=200)
    telefone: Optional[str] = Field(default=None, max_length=40)
    email: Optional[str] = Field(default=None, max_length=200)


class VincularCertidaoIn(StrictHttpModel):
    """`POST /{pid}/partes/leads/certidoes-soltas/{consulta_id}/vincular`: whose the consulta is (one of the offered people)."""
    cliente_id: UUID


class ParteLeadIn(Base):
    """`parte_vinculada_ao_lead` (`cliente_id` = the SW person added to `lado`) / `vinculo_da_parte_corrigido` (`cliente_id` = the person linked
    now, `novo_cliente_id` = who replaces them; null takes the person off)."""
    lado: Literal["comprador", "vendedor"]
    cliente_id: UUID
    novo_cliente_id: Optional[UUID] = None


RegimeDeBens = Literal["comunhao_parcial", "comunhao_universal", "separacao_total", "separacao_obrigatoria", "participacao_final_aquestos"]
DataIso = Optional[StrictStr]


def _data_iso(v: Optional[str]) -> Optional[str]:
    from datetime import date

    if v is None:
        return None
    try:
        return date.fromisoformat(v).isoformat()
    except ValueError:
        raise ValueError("data_invalida") from None


class ConjugeIn(Base):
    """`conjuge_vinculado` (`cliente_id` = the spouse of `conjuge_de` IN THIS SALE) / `vinculo_do_conjuge_corrigido` (`cliente_id` = the spouse
    linked now, `novo_cliente_id` = who replaces them -- the same one to change the regime / date; null takes the link off). The regime is the
    seed's closed vocabulary (`civil_status.REGIME_BENS_VALORES`)."""
    conjuge_de: UUID
    cliente_id: UUID
    novo_cliente_id: Optional[UUID] = None
    regime_de_bens: Optional[RegimeDeBens] = None
    data_casamento: DataIso = None

    @field_validator("data_casamento")
    @classmethod
    def _data(cls, v: Optional[str]) -> Optional[str]:
        return _data_iso(v)


class ParticipanteIn(Base):
    """`participante_vinculado` / `vinculo_do_participante_corrigido`: an EMPRESA on a side (`papel` comprador|vendedor, `tipo` empresa), a
    procurador of a party / the representante legal of an EMPRESA party (`de_tipo` + `de_id`), an anuente / interveniente (optional `lado`).
    The correction names the one linked now (`id`) and who replaces them (`novo_id`; null takes them off)."""
    papel: Literal["comprador", "vendedor", "procurador", "anuente", "interveniente", "representante_legal"]
    tipo: Literal["pessoa", "empresa"]
    id: UUID
    de_tipo: Optional[Literal["pessoa", "empresa"]] = None
    de_id: Optional[UUID] = None
    lado: Optional[Literal["comprador", "vendedor"]] = None
    novo_id: Optional[UUID] = None


class CadastroEmpresaIn(StrictHttpModel):
    """`POST /{pid}/partes/empresas/cadastro`: a company nobody found, created IN Social Wiring by its CNPJ (validated) and razão social."""
    cnpj: StrictStr = Field(min_length=14, max_length=18)
    razao_social: StrictStr = Field(min_length=2, max_length=200)


class ProximaAcaoRemovidaIn(Base):
    trilha: StrictStr


class CamposIn(Base):
    trilha: StrictStr
    campos: dict[StrictStr, Any] = Field(max_length=40)
    texto_publico: Optional[StrictStr] = Field(default=None, max_length=500)


class CorrecaoIn(Base):
    trilha: StrictStr
    subetapa: StrictStr
    motivo: StrictStr = Field(min_length=1, max_length=2000)


class EtapaMovidaIn(Base):
    """`etapa_movida_manualmente`: the card of a running sale dragged to `etapa` (a track key). `motivo` is required going back, optional forward."""
    etapa: StrictStr = Field(min_length=1, max_length=40)
    motivo: Optional[StrictStr] = Field(default=None, max_length=2000)


class EdgeIn(Base):
    """A table-driven edge of a track: the sub-stage moves, the typed `data` of the edge is written (D27 ITBI, D34 NF, ...)."""
    trilha: Optional[StrictStr] = None
    data: dict[StrictStr, Any] = Field(default_factory=dict, max_length=20)
    nota: Optional[StrictStr] = Field(default=None, max_length=2000)
    documento_ids: Optional[list[UUID]] = Field(default=None, max_length=20)
    prazo_legal_override: Data = None
    versao_n: Optional[StrictInt] = Field(default=None, ge=1)   # minuta_aprovada: the version being approved (D25)
    motivo: Optional[StrictStr] = Field(default=None, max_length=2000)


MODELOS: dict[str, type[Base]] = {
    "proposta_avaliacao_iniciada": AvaliacaoIn, "proposta_avaliada": AvaliacaoIn, "proposta_devolvida_ao_corretor": MotivoIn,
    "proposta_reenviada": AvaliacaoIn, "contraproposta_do_vendedor_registrada": ContrapropostaIn,
    "contraproposta_do_comprador_registrada": ContrapropostaIn, "proposta_expirada": ExpiradaIn, "proposta_renovada": RenovadaIn,
    "proposta_aceita": AceitaIn, "proposta_recusada": MotivoIn, "proposta_desistida": MotivoIn, "processo_encerrado": EncerradoIn,
    "processo_cancelado": MotivoIn, "processo_reaberto": ReabertoIn, "processo_arquivado": ReabertoIn, "processo_desarquivado": ReabertoIn, "comentario_adicionado": ComentarioIn, "acesso_concedido": AcessoIn,
    "acesso_revogado": AcessoIn, "proxima_acao_definida": ProximaAcaoIn, "escrevente_definido": EscreventeDefinidoIn, "imovel_vinculado": ImovelVinculadoIn, "atendimento_vinculado": AtendimentoVinculadoIn,
    "vinculo_do_atendimento_corrigido": AtendimentoVinculadoIn, "parte_vinculada_ao_lead": ParteLeadIn, "vinculo_da_parte_corrigido": ParteLeadIn,
    "conjuge_vinculado": ConjugeIn, "vinculo_do_conjuge_corrigido": ConjugeIn, "participante_vinculado": ParticipanteIn,
    "vinculo_do_participante_corrigido": ParticipanteIn,
    "proxima_acao_removida": ProximaAcaoRemovidaIn,
    "campos_da_trilha_atualizados": CamposIn, "subetapa_corrigida": CorrecaoIn, "etapa_movida_manualmente": EtapaMovidaIn,
    "anuncio_retirado": Base, "anuncio_reativado": Base,
}

#: Commutative commands: `expected_version` is optional (contract § 1, `ev=opt`).
VERSAO_OPCIONAL: frozenset[str] = frozenset({"comentario_adicionado"})


def modelo_do_comando(evento: str) -> type[Base]:
    return MODELOS.get(evento, EdgeIn)


class ClausulaIn(StrictHttpModel):
    numero: StrictStr = Field(min_length=1, max_length=20)
    texto: StrictStr = Field(min_length=1, max_length=200_000)


class MinutaRedigidaIn(Base):
    """`minuta_redigida`: only the clauses that CHANGED; the new version is the previous one with these replaced (D25)."""
    clausulas: list[ClausulaIn] = Field(min_length=1, max_length=300)


class DadosParteConfirmadosIn(StrictHttpModel):
    """POST /{id}/partes/{parte}/dados: the fields the team vouches for (kept as read, corrected, or typed with no reading).
    `null` clears a field. The field names are the closed `extracao.CAMPOS_PARTE` vocabulary (checked by the service)."""
    extracao_id: Optional[UUID] = None
    campos: dict[StrictStr, Optional[StrictStr]] = Field(min_length=1, max_length=40)

    def model_dump(self, **kw: Any) -> dict[str, Any]:            # the uuid travels as text (it is compared with stored ids)
        d = super().model_dump(**kw)
        d["extracao_id"] = str(d["extracao_id"]) if d.get("extracao_id") else None
        return d


class MinutaGerarIn(Base):
    """POST /{id}/minuta/gerar: generate the next version of the contract from the case's confirmed data (contrato_gerador)."""


class DocumentoIn(StrictHttpModel):
    """POST /{id}/documentos/uploads (D26): metadata of ONE document, optionally tied to a track step as its evidence."""
    parte: Literal["comprador", "vendedor", "imovel", "venda", "conjuge_comprador", "conjuge_vendedor"]
    tipo: Literal["pessoal", "certidao", "contrato"]
    nome: StrictStr = Field(min_length=1, max_length=200)
    mime: StrictStr = Field(min_length=3, max_length=100, pattern=r"^[\w.+-]+/[\w.+-]+$")
    tamanho_bytes: StrictInt = Field(ge=1)
    trilha: Optional[StrictStr] = Field(default=None, max_length=40)
    subetapa: Optional[StrictStr] = Field(default=None, max_length=60)
    evidencia: Optional[Literal["sinal_comprovante", "laudo", "contrato_banco", "itbi_comprovante", "matricula", "outro"]] = None
    categoria: Optional[StrictStr] = Field(default=None, max_length=60)
    # Who should have collected it / who handed it over / how (`app.modules.documentos_coleta`, the lead's vocabulary). The type is
    # required when the file is a checklist document (`categoria` set); the screen pre-fills the processo's broker (one click).
    responsavel_coleta_tipo: Optional[coleta.TipoResponsavel] = None
    responsavel_coleta_corretor_id: Optional[UUID] = None
    recebido_de_corretor_id: Optional[UUID] = None
    canal: Optional[coleta.Canal] = None


class DocumentoMarcaIn(StrictHttpModel):
    """POST /{id}/documentos/marcas (rev10): a person marks a checklist row of the sale received (e.g. an e-mail, which is no file) or not
    applicable (no prenuptial agreement), or takes the mark back (`falta`). The row is the catalog's `categoria` + `parte`; no free text."""
    categoria: StrictStr = Field(min_length=1, max_length=60)
    parte: Literal["comprador", "vendedor", "imovel", "venda", "conjuge_comprador", "conjuge_vendedor"]
    situacao: Literal["recebido", "nao_se_aplica", "falta"]


class FinanceiroIn(StrictHttpModel):
    """PUT /{id}/financeiro (owner-only, D36): the sale commission as R$ OR %, the financing commission typed per deal, optional costs.
    `liquido` is DERIVED -- sending it is a 422 (unknown field)."""
    expected_version: StrictInt = Field(ge=0)
    comissao_venda_centavos: Optional[StrictInt] = Field(default=None, ge=0)
    comissao_venda_pct_bps: Optional[StrictInt] = Field(default=None, ge=0, le=10000)
    comissao_financiamento_centavos: Optional[StrictInt] = Field(default=None, ge=0)
    outros_custos_centavos: Optional[StrictInt] = Field(default=None, ge=0)
    outros_custos: Optional[StrictInt] = Field(default=None, ge=0)     # alias of outros_custos_centavos (the assistant frontend's name)


class AliquotaIn(StrictHttpModel):
    aliquota_bps: StrictInt = Field(ge=0, le=10000)


class ConfiguracaoIn(StrictHttpModel):
    """PUT /configuracao (owner only): the module's org settings as the owner sets them on the "Configurações" screen. Every setting is
    optional: one left out (or null) is kept as it is. `versao_base` is the `versao` the screen READ (409 `versao_desatualizada` when the
    settings changed meanwhile). There is no "nobody" for the two responsibles: the module refuses to work without them."""
    versao_base: StrictStr = Field(min_length=1, max_length=64)
    responsavel_padrao: Optional[UUID] = None
    responsavel_pos_venda: Optional[UUID] = None
    aprovadores: Optional[list[UUID]] = Field(default=None, max_length=30)
    avisos_implantacao: Optional[list[UUID]] = Field(default=None, max_length=30)    # "Modo implantação": holders receive EVERY notice; [] turns it off


class VersaoDoContratoIn(Base):
    """POST /{id}/minuta/versoes (rev6 § 1.10): the contract is FILES -- one confirmed, uploaded document becomes version n."""
    documento_id: UUID


class VistoIn(StrictHttpModel):
    ate_versao: Optional[StrictInt] = Field(default=None, ge=0)


class PreferenciasIn(StrictHttpModel):
    silenciados: list[StrictStr] = Field(max_length=20)


# ---- formats (contract § 1a): E.164 phone, CPF/CNPJ check digits


def validar_telefone(v: Optional[str]) -> Optional[str]:
    if v is None:
        return None
    if not re.fullmatch(r"\+[1-9]\d{7,14}", v):
        raise invalid("telefone_invalido")
    return v


def _digitos_ok(digs: str, pesos: list[int]) -> bool:
    soma = sum(int(d) * p for d, p in zip(digs, pesos))
    resto = soma % 11
    return int(digs[len(pesos)]) == (0 if resto < 2 else 11 - resto)


def validar_documento(v: Optional[str]) -> Optional[str]:
    """CPF (11) / CNPJ (14) digits only, check digits validated. Echoed digits-only; never in events/notices/logs."""
    if v is None:
        return None
    d = re.sub(r"\D", "", v)
    if len(d) == 11 and len(set(d)) > 1 and _digitos_ok(d, list(range(10, 1, -1))) and _digitos_ok(d, list(range(11, 1, -1))):
        return d
    if len(d) == 14 and len(set(d)) > 1 and _digitos_ok(d, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]) and _digitos_ok(d, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]):
        return d
    raise invalid("documento_invalido")
