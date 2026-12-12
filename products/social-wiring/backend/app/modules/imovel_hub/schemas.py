"""Request bodies for `/api/imoveis/{codigo}/...`.

`StrictHttpModel` (house default) rejects unknown keys, so a typo'd field is
a 422 naming it rather than a silently-ignored value.
"""
from __future__ import annotations

from datetime import date
from typing import Literal, Optional
from uuid import UUID

from pydantic import Field, model_validator

from noctusai_lib.api import StrictHttpModel


#: Migration 264 — valuation characteristics. The CHECKs in the migration
#: and these Literals are two halves of one contract (structural test pins it).
PadraoConstrutivo = Literal["simples", "medio", "superior", "fino", "luxo"]
EstadoConservacao = Literal[
    "novo",
    "entre_novo_e_regular",
    "regular",
    "reparos_simples",
    "reparos_importantes",
    "sem_valor",
]
Topografia = Literal[
    "plano",
    "aclive_leve",
    "aclive_acentuado",
    "declive_leve",
    "declive_acentuado",
    "irregular",
]
PosicaoLote = Literal["meio_quadra", "esquina", "multiplas_frentes"]


class ImovelDadosPatchBody(StrictHttpModel):
    """The cartório fields a human may set.

    Every field is Optional AND nullable, and absence is what means "leave
    alone" — `None` is a real value, because clearing a wrongly-typed
    matrícula number has to be possible. `model_fields_set` is what the
    service reads, never `is None`.
    """

    numero_matricula: Optional[str] = Field(default=None, max_length=64)
    #: Migration 099. Free TEXT rather than a Literal over
    #: `dados_service.SITUACOES_ONUS`: the rules that consume this are
    #: deliberately not decided yet, and pinning the vocabulary at the HTTP
    #: boundary would make the first new value a schema change in two places.
    #: The UI offers the tuple; this accepts what the UI sends.
    situacao_onus: Optional[str] = Field(default=None, max_length=64)
    onus_observacoes: Optional[str] = Field(default=None, max_length=4000)
    onus_certidao_em: Optional[date] = None
    onus_documento_id: Optional[UUID] = None
    #: 200, not 64: the value is the cartório's full name as the certidão
    #: heading prints it ("OFICIAL DE REGISTRO DE IMÓVEIS DA COMARCA DE SÃO
    #: PAULO/SP"), which migration 154's extraction now fills — a human must
    #: be able to save back what the machine wrote.
    numero_registro_imoveis: Optional[str] = Field(default=None, max_length=200)
    prefeitura_cadastro_imobiliario: Optional[str] = Field(
        default=None, max_length=200
    )
    #: 🔴 A user id, never a name. The 5% captação slice (migration 076) is
    #: attributed to whoever brought the property in, and free text cannot be
    #: aggregated: two spellings become two people and "what did I earn this
    #: month" stops being answerable.
    captador_user_id: Optional[UUID] = None
    #: Migration 158 — the development/condomínio name, for a manually
    #: registered imóvel (149) that has no Vista mirror `imoveis.
    #: empreendimento` to read at all. `carregador._empreendimento` prefers
    #: this over the mirror when set.
    empreendimento_manual: Optional[str] = Field(default=None, max_length=200)
    #: Migration 300 — the condomínio (master list, 265) this imóvel sits in.
    #: `None` detaches. Mutually exclusive with `casa_de_rua=true` (422 here,
    #: CHECK in the DB); setting one clears the other in `dados_service`.
    #: The legacy `em_condominio` flag (202) is no longer writable.
    condominio_id: Optional[UUID] = None
    #: Migration 300 — TRUE = explicitly outside any condomínio. Not nullable.
    casa_de_rua: bool = False
    #: Migration 264 — physical attributes for the price evaluator. `None`
    #: clears; absence leaves alone (same `model_fields_set` contract).
    padrao_construtivo: Optional[PadraoConstrutivo] = None
    estado_conservacao: Optional[EstadoConservacao] = None
    area_terreno_m2: Optional[float] = Field(default=None, gt=0, lt=10_000_000_000)
    area_construida_m2: Optional[float] = Field(default=None, gt=0, lt=10_000_000_000)
    testada_m: Optional[float] = Field(default=None, gt=0, lt=1_000_000)
    profundidade_m: Optional[float] = Field(default=None, gt=0, lt=1_000_000)
    topografia: Optional[Topografia] = None
    posicao_lote: Optional[PosicaoLote] = None

    @model_validator(mode="after")
    def _condominio_ou_casa_de_rua(self):
        _exigir_condominio_exclusivo(self)
        return self


class EnderecoManualPatchBody(StrictHttpModel):
    """Manual override for all 7 address fields (migration 149, widened by
    159 from the 4 `contrato_gerador.derivacao` gates the contract on to
    also cover complemento/bairro/CEP — e.g. a condo UNIT's own address when
    Vista mirrors only the building's gate) — this product has no write-back
    to the Vista mirror those fields normally come from.

    Same `model_fields_set` contract as `ImovelDadosPatchBody`: absence means
    "leave alone", `None` means "clear the override and fall back to the
    mirror". Every field is optional here — a PARTIAL patch is legitimate
    (e.g. correcting only the número); `RegistrarImovelBody` below is the
    body that REQUIRES a full address, at manual-registration time only.
    """

    logradouro: Optional[str] = Field(default=None, max_length=200)
    numero: Optional[str] = Field(default=None, max_length=20)
    complemento: Optional[str] = Field(default=None, max_length=100)
    bairro: Optional[str] = Field(default=None, max_length=120)
    cidade: Optional[str] = Field(default=None, max_length=120)
    uf: Optional[str] = Field(default=None, max_length=2)
    cep: Optional[str] = Field(default=None, max_length=9)


class RegistrarImovelBody(StrictHttpModel):
    """`POST /{codigo}/registrar` — the body for hand-registering a código
    neither the Vista mirror nor the registry has ever seen (migration 149's
    endpoint, migration 159's required address).

    Owner rule (verbatim, 2026-09-23): "The address doesn't come from the
    matrícula. The address comes from the property table; it will be
    mandatory upon property registration that it has the address in it."
    So every field but `complemento` is REQUIRED here (not `Optional`,
    unlike `EnderecoManualPatchBody`'s partial-patch shape) — a missing one
    is a 422 naming it, not a registry row nobody can ever find the address
    for again. `complemento` stays optional: it names a unit inside a
    building and has no meaning for a house or a standalone lot.
    """

    logradouro: str = Field(min_length=1, max_length=200)
    numero: str = Field(min_length=1, max_length=20)
    complemento: Optional[str] = Field(default=None, max_length=100)
    bairro: str = Field(min_length=1, max_length=120)
    cidade: str = Field(min_length=1, max_length=120)
    uf: str = Field(min_length=2, max_length=2)
    cep: str = Field(min_length=1, max_length=9)


class EnderecoManualIn(StrictHttpModel):
    """`endereco` of `POST /manuais`: logradouro/número/bairro/cidade/UF are
    required (migration 159); the CEP is optional here but format-checked
    (8 digits, optional hyphen) when given."""

    logradouro: str = Field(min_length=1, max_length=200)
    numero: str = Field(min_length=1, max_length=20)
    complemento: Optional[str] = Field(default=None, max_length=100)
    bairro: str = Field(min_length=1, max_length=120)
    cidade: str = Field(min_length=1, max_length=120)
    uf: str = Field(min_length=2, max_length=2)
    cep: Optional[str] = Field(default=None, pattern=r"^\d{5}-?\d{3}$")


def _exigir_condominio_exclusivo(body) -> None:
    """Migration 300 — an imóvel is in ONE condomínio or is a casa de rua,
    never both (the DB CHECK `imovel_dados_condominio_ou_casa_de_rua` is the
    backstop). A 422 naming the conflict, never a silent pick."""
    if body.casa_de_rua and body.condominio_id is not None:
        raise ValueError(
            "condominio_id e casa_de_rua são exclusivos: um imóvel de rua não "
            "pertence a um condomínio."
        )


class _ImovelManualCampos(StrictHttpModel):
    """The listing fields shared by create and patch (CONTRACT §8.3). Money
    and areas are > 0 and rooms >= 0 — the same rules as the table's CHECKs, so
    a bad value is a 422 naming the field, never a 500 from the database."""

    categoria: Optional[str] = Field(default=None, max_length=120)
    #: finalidade, free text like the mirror: "Venda" | "Aluguel" | "Venda e Aluguel"
    status: Optional[str] = Field(default=None, max_length=60)
    finalidades: Optional[list[str]] = None
    valor_venda: Optional[float] = Field(default=None, gt=0)
    valor_locacao: Optional[float] = Field(default=None, gt=0)
    valor_condominio: Optional[float] = Field(default=None, gt=0)
    valor_iptu: Optional[float] = Field(default=None, gt=0)
    area_total: Optional[float] = Field(default=None, gt=0)
    area_privativa: Optional[float] = Field(default=None, gt=0)
    area_construida: Optional[float] = Field(default=None, gt=0)
    dormitorios: Optional[int] = Field(default=None, ge=0)
    suites: Optional[int] = Field(default=None, ge=0)
    vagas: Optional[int] = Field(default=None, ge=0)
    descricao_web: Optional[str] = Field(default=None, max_length=10000)
    observacoes: Optional[str] = Field(default=None, max_length=10000)
    empreendimento: Optional[str] = Field(default=None, max_length=200)
    #: Migration 300 — same pair and exclusivity as `ImovelDadosPatchBody`.
    condominio_id: Optional[UUID] = None
    casa_de_rua: bool = False
    processo_atual_numero: Optional[str] = Field(default=None, max_length=64)
    drive_folder_url: Optional[str] = Field(default=None, max_length=500)
    #: Migration 420 — the partner agency this property belongs to (a list row of `imobiliaria_parceira`); absent/null = our own.
    parceira_id: Optional[UUID] = None

    @model_validator(mode="after")
    def _condominio_ou_casa_de_rua(self):
        _exigir_condominio_exclusivo(self)
        return self


class ImovelManualIn(_ImovelManualCampos):
    """`POST /api/imoveis/manuais`. `titulo` and the address (same required
    set as migration 159, minus the CEP) are mandatory."""

    titulo: str = Field(min_length=1, max_length=200)
    endereco: EnderecoManualIn


class ImovelManualPatch(_ImovelManualCampos):
    """`PATCH /api/imoveis/manuais/{codigo}` — partial: absence leaves a
    field alone (`model_fields_set`), `null` clears it. `titulo` is NOT NULL
    in the table, so it cannot be cleared."""

    titulo: Optional[str] = Field(default=None, min_length=1, max_length=200)
    endereco: Optional[EnderecoManualPatchBody] = None

    @model_validator(mode="after")
    def _titulo_nao_nulo(self):
        if "titulo" in self.model_fields_set and self.titulo is None:
            raise ValueError("titulo não pode ser limpo")
        return self


class ReferenciasPatchBody(StrictHttpModel):
    """`PATCH /api/imoveis/{codigo}/referencias` — the deal's refs, for ANY
    imóvel. Absence leaves a field alone; `null`/empty clears it."""

    processo_atual_numero: Optional[str] = Field(default=None, max_length=64)
    drive_folder_url: Optional[str] = Field(default=None, max_length=500)


class ImovelDocumentoExtracaoPatchBody(StrictHttpModel):
    """The operator's confirmation/edit of one document's structured
    extraction (migration 118) — `PATCH .../documentos/{id}/extracao`.

    Every field is Optional, and `model_fields_set` (not `is None`) is what
    the service reads: an empty body is a valid "I reviewed this and it is
    correct" confirmation, not a no-op. `documentos_service.confirmar_
    extracao` refuses any field this document's `tipo_documento` does not
    carry (e.g. `resultado` on a `guia_iptu`) — this schema stays generic
    across every extractable tipo rather than branching on it at the HTTP
    boundary.
    """

    numero: Optional[str] = Field(default=None, max_length=64)
    emitida_em: Optional[date] = None
    validade_ate: Optional[date] = None
    resultado: Optional[
        Literal["negativa", "positiva", "positiva_com_efeito_de_negativa"]
    ] = None
    inscricao_imobiliaria: Optional[str] = Field(default=None, max_length=64)


class ImovelCertidaoManualBody(StrictHttpModel):
    """A certidão's fields typed with NO file (migration 306) — `PUT
    .../certidoes/{tipo}/manual`. A FULL replace of the typed record (an
    omitted field is stored empty). `documentos_service.gravar_certidao_
    manual` refuses a non-empty field the tipo does not carry and an
    all-empty record."""

    numero: Optional[str] = Field(default=None, max_length=64)
    emitida_em: Optional[date] = None
    validade_ate: Optional[date] = None
    resultado: Optional[
        Literal["negativa", "positiva", "positiva_com_efeito_de_negativa"]
    ] = None
    inscricao_imobiliaria: Optional[str] = Field(default=None, max_length=64)


#: Migration 306 — the tipos a typed certidão record may carry.
CertidaoImovelTipo = Literal["cnd_iptu", "cnd_condominio", "matricula"]


class DecidirConflitoImovelBody(StrictHttpModel):
    """A human's decision on an `imovel_campo_conflitos` row (migration 154,
    D1). `aceitar=True` lands the extracted value, confirmed by the decider;
    `aceitar=False` leaves `imovel_dados` untouched."""

    aceitar: bool


__all__ = [
    "CertidaoImovelTipo",
    "DecidirConflitoImovelBody",
    "EnderecoManualPatchBody",
    "ImovelCertidaoManualBody",
    "ImovelDadosPatchBody",
    "ImovelDocumentoExtracaoPatchBody",
    "EnderecoManualIn",
    "ImovelManualIn",
    "ImovelManualPatch",
    "RegistrarImovelBody",
    "ReferenciasPatchBody",
]


class ImovelNotaBody(StrictHttpModel):
    """An internal note (migration 315). Create and edit share the shape —
    the whole text is replaced; the service trims and refuses blank/over-long."""

    texto: str = Field(max_length=4000)
