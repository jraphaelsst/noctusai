"""The generator's pure input — every value a contract can print, already read.

`carregador.carregar` fills this from the existing card_hub / matrículas /
certidões / imóvel / settings services; everything downstream (`derivacao`,
`contexto`, rendering, lint) is pure over it. That split is what lets the
6 variants of spec §1.3 be tested with synthetic fixtures and no database.

WHERE EACH VALUE LIVES, AND WHY THERE
-------------------------------------
Spec §6.1 listed 28 fields the contracts USE and the system did not HOLD. Six
backend slices (migrations 114-118) gave every one of them real storage, so
each now lives on the ENTITY IT DESCRIBES rather than in a side-car:

- `Termos`              <- `atendimento_negociacao_termos` (114): the per-deal
  clauses (posse, itens/ad corpus, ônus, confissão, corretagem).
- `Parcela.dispara_corretagem` / `.permuta_ativo_ids` <- the parcela row (114).
- `Intermediario.*` qualification <- `atendimento_intermediarios` (114).
- `Imovel.titulo_aquisitivo_texto` / `.onus_credor` <- `imovel_dados` (115),
  the operator's CONFIRMED wording (never the recomputed suggestion).
- `Imovel.ultima_transferencia_em` / `.ultima_transferencia_transmitentes` /
  `.ultima_transferencia_sem_registro_confirmado`
  <- the matrícula's last ownership-transferring act (115), the confirmed
  título aquisitivo act when it is one (109/115), or a manual override /
  "não consta" statement (152) — `titulo_service.antigos_proprietarios`.
- `PermutaImovel`       <- the `tipo='permuta'` parcela's `permuta_ativos`
  (114) + each ativo's own imóvel + that ativo's matrícula quote (115).
- `Certidao.consulta_situacao_cadastral` / `.consulta_data_situacao`
  <- `certidao_consultas` (116).
- `Pessoa.certidoes`    <- reachable for EVERY party incl. the titular (116).
- `Pessoa.data_casamento` / `.certidao_estado_civil_emitida_em` <- 117.
- `Imobiliaria` identity <- the resolved `org_imobiliarias` row (215); office
  settings <- `org_dados_cadastrais` (117).
- `Imovel.certidoes`    <- `GET /api/imoveis/{codigo}/certidoes` (118).
- `DadosContrato.prazo_pendencias_dias` <- the contract row (114).

Every field still defaults to None/empty = UNKNOWN, so a partially-filled card
builds a `DadosContrato`; the gate then NAMES what is missing (`faltando`)
with a machine-usable `destino`. Nothing here is ever invented.

WHAT REMAINS WITHOUT A HOME (spec §6.1, named refusals — see `derivacao`)
------------------------------------------------------------------------
- #20 procurador / inventariante qualification wording (`PAPEIS_SEM_REDACAO`):
  no sample contract has it, so there is no wording to generate.
- [Migration 193, 2026-10-03] What used to be listed here as unwritten now
  has wording from the office's signed contracts (redacted corpus catalog):
  `onus_quitacao='ja_quitado'` (deal 867's objeto paragraph, with
  `Termos.onus_baixa_protocolo_em`), `obrigacoes_vendedor` /
  `permuta_obrigacoes_entrega` (printed VERBATIM in the clause position the
  corpus uses, and recorded as a legal-review item on the version), the
  anuente spouse/companion (`PAPEL_ANUENTE`), the PJ party (`ParteJuridica`),
  the pacto antenupcial citation (`PactoAntenupcial`) and the foreign party's
  RNE/RNM (`Pessoa.identidade_tipo`).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Optional

from noctusai_lib.integrations.documents.formatting import FormatRange


@dataclass
class Endereco:
    logradouro: Optional[str] = None
    numero: Optional[str] = None
    complemento: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    uf: Optional[str] = None
    cep: Optional[str] = None


@dataclass
class Certidao:
    tipo: str
    resultado: Optional[str]
    numero: Optional[str]
    emitida_em: Optional[date]
    validade_ate: Optional[date]
    #: The consulta this result belongs to: 'cpf' (the person) or 'cnpj'
    #: (a company linked to the person). `None` = unknown — the loader
    #: infers it from `consulta_documento`'s digit count, and when even that
    #: fails the gate names it (never a silent "cpf").
    consulta_tipo_documento: Optional[str] = None
    consulta_nome: Optional[str] = None
    consulta_documento: Optional[str] = None
    #: [Q9] Receita situação cadastral of the CNPJ consulta — 'ativa' |
    #: 'baixada' | 'inapta' | 'suspensa' | 'nula'; None = unknown. Decides
    #: whether the company's certidão group is required (cnpj only).
    consulta_situacao_cadastral: Optional[str] = None
    #: [Q9] Date of that situação (for 'baixada': when it was closed).
    consulta_data_situacao: Optional[date] = None
    #: The `certidao_resultados` row — the identity an acknowledgment hangs on.
    resultado_id: Optional[str] = None
    #: The certidão is a 2ª via (the Receita refused a new one; its emission
    #: date is the ORIGINAL) — read off the `noctus_segunda_via` marker.
    segunda_via: bool = False
    #: The operator's acknowledgment of a Receita PCEN 2ª via (migration 186):
    #: when, by whom, and the printed validity it was given for.
    pcen_ciente_em: Optional[str] = None
    pcen_ciente_por: Optional[str] = None
    pcen_ciente_validade: Optional[date] = None


@dataclass
class CertidaoImovel:
    """One row of `GET /api/imoveis/{codigo}/certidoes` (migration 118) — the
    contract's imóvel certidão group. Subject to the same [Q10] 30-day rule as
    a party's certidões."""

    tipo: str  # "cnd_iptu" | "cnd_condominio" | "matricula"
    numero: Optional[str] = None
    emitida_em: Optional[date] = None
    validade_ate: Optional[date] = None
    resultado: Optional[str] = None
    inscricao_imobiliaria: Optional[str] = None
    confirmado: bool = False
    #: Migration 199 — matrícula only: 'certidao' | 'visualizacao' | None
    #: (unclassified, pre-199). A visualização has no value as a certidão.
    tipo_documento_matricula: Optional[str] = None
    #: Migration 199 — why `emitida_em` is None (`noctusai_lib.integrations.
    #: documents.matricula_certidao.MOTIVOS_EMISSAO`), else None.
    emissao_motivo: Optional[str] = None
    #: The `imovel_documentos` row — what "Resolver" opens.
    documento_id: Optional[str] = None


@dataclass
class PactoAntenupcial:
    """[Migration 193] The escritura de pacto antenupcial a married couple's
    qualification cites (corpus deal 858). Every field Optional so a half-
    entered pacto is NAMED by the gate rather than printed with a blank."""

    data: Optional[date] = None
    #: As printed in the escritura's heading — "1º Tabelião de Notas de
    #: Cotia". The qualification prints "pelo <tabelionato>".
    tabelionato: Optional[str] = None
    livro: Optional[str] = None
    folha: Optional[str] = None

    def vazio(self) -> bool:
        return not (self.data or self.tabelionato or self.livro or self.folha)


@dataclass
class Pessoa:
    cliente_id: str
    lado: str  # "vendedor" | "comprador"
    papel: str
    #: `atendimento_partes.id`; None for the titular (`atendimentos.cliente_id`).
    parte_id: Optional[str]
    nome: Optional[str] = None  # clientes.nome_oficial
    #: `clientes.nome` — the card's display name. ONLY labels the readiness
    #: report (`derivacao._nome`); never printed in the instrument.
    nome_cadastro: Optional[str] = None
    nacionalidade: Optional[str] = None
    genero: Optional[str] = None
    estado_civil: Optional[str] = None
    #: Migration 198 — lives in união estável with `conjuge_cliente_id` while
    #: `estado_civil` keeps the legal status (deal 867: "divorciado, … que
    #: convive em união estável com …"). `frases.em_uniao_estavel` is the one
    #: reader: the flag OR `estado_civil == 'uniao_estavel'`.
    convive_uniao_estavel: bool = False
    regime_bens: Optional[str] = None
    profissao: Optional[str] = None
    #: `clientes.profissao_origem` — 'manual' = typed by the operator (printed
    #: as typed, never blocked); anything else = machine-read.
    profissao_origem: Optional[str] = None
    cpf: Optional[str] = None
    rg: Optional[str] = None
    rg_orgao: Optional[str] = None
    email: Optional[str] = None
    endereco: Endereco = field(default_factory=Endereco)
    conjuge_cliente_id: Optional[str] = None
    #: [Q2] Marriage date — picks "na vigência" / "anterior à vigência da Lei
    #: 6.515/77" for a casado. None = unknown (faltando for a casado).
    data_casamento: Optional[date] = None
    #: [Q11] Emission date of the estado-civil certidão (nascimento/casamento
    #: with averbações); must be < 90 days old at the assinatura.
    certidao_estado_civil_emitida_em: Optional[date] = None
    #: Keys from `documento_checklist_service.completude_contratual`.
    faltando_qualificacao: list[str] = field(default_factory=list)
    #: Non-blocking keys from the same call (`completude_contratual["avisos"]`).
    avisos_qualificacao: list[str] = field(default_factory=list)
    #: Migration 116 closed spec §6.1 #18: certidões are reachable for EVERY
    #: party, the titular included (`certidoes_por_cliente`). An empty list is
    #: therefore "none issued yet" — a real, nameable gap — never "unreachable".
    certidoes: list[Certidao] = field(default_factory=list)
    #: [Migration 193] Which identity document `rg`/`rg_orgao` hold —
    #: `None`/'rg' (cédula de identidade), 'rne'/'rnm' (a foreign party).
    identidade_tipo: Optional[str] = None
    #: [Migration 193] The couple's pacto antenupcial, when one was entered.
    pacto: Optional[PactoAntenupcial] = None
    #: [Migration 193] `atendimento_partes.representa_parte_id` — the PJ
    #: party (its `parte_id`) this person signs for (papel 'representante').
    representa_parte_id: Optional[str] = None
    #: [Security M1] Identity fields (`cpf` / `rg` / `rg_orgao_expedidor`) that a WhatsApp-origin document extraction
    #: wrote and no human has confirmed yet -- they must not print in a contract (`derivacao._identidade_verificada`
    #: blocks). Empty = every identity field is typed, confirmed, or from a non-WhatsApp source.
    identidade_nao_verificada: list[str] = field(default_factory=list)


@dataclass
class ParteJuridica:
    """[Migration 179 + 193] A COMPANY party of the atendimento
    (`atendimento_partes.empresa_id`). Qualified with the corpus's only PJ
    wording (deal 866) — razão social, CNPJ, NIRE, sede — and represented by
    the `Pessoa`(s) whose `representa_parte_id` names `parte_id`. The PJ
    presents its OWN 11 CNPJ certidões (`certidoes`); its representantes are
    not certificandos."""

    parte_id: str
    empresa_id: str
    lado: str
    papel: str
    razao_social: Optional[str] = None
    cnpj: Optional[str] = None
    nire: Optional[str] = None
    sede: Endereco = field(default_factory=Endereco)
    situacao_cadastral: Optional[str] = None
    data_situacao_cadastral: Optional[date] = None
    certidoes: list[Certidao] = field(default_factory=list)


@dataclass
class Empresa:
    """A vendedor's (or, in a permuta, a comprador-who-gives-an-imóvel's:
    E6) company — `cliente_empresa_participacoes` -> `empresas` (migration
    167). `situacao_cadastral`/`data_situacao_cadastral` are Cartão-CNPJ-
    sourced ONLY (E2 — the Crednet "SITUACAO DO CNPJ EM" date is NOT this),
    so `None` genuinely means "no Cartão uploaded yet", never "assumed
    active" (E1). `owners` are the certificando `Pessoa`s holding a
    participação — BOTH spouses when they share it (E4: the empresa itself
    is still ONE row in `DadosContrato.empresas`, never duplicated).
    """

    id: str
    cnpj: str
    razao_social: Optional[str] = None
    situacao_cadastral: Optional[str] = None
    data_situacao_cadastral: Optional[date] = None
    dados_origem: Optional[str] = None
    dados_confirmado_em: Optional[date] = None
    owners: list[Pessoa] = field(default_factory=list)
    #: cnpj-consulta certidões (`Certidao.consulta_tipo_documento == "cnpj"`)
    #: linked to THIS empresa (`certidao_consultas.empresa_id`), not to a
    #: person — reachable regardless of which owner is attributed the check.
    certidoes: list[Certidao] = field(default_factory=list)


@dataclass
class ParticipacaoNaoConfirmada:
    """[Migration 299] A machine-read (Serasa Crednet) participação of a
    certificando that no human has confirmed NOR dismissed — so it stays OUT
    of `DadosContrato.empresas` (`carregador._participacao_vale`), and the
    gate names it as a non-blocking aviso instead of silently dropping the
    company. Only when the company is not already in the contract through
    another, confirmed owner (its certidões are in either way). The
    situação fields let the gate skip a company whose certidões would be
    dispensed anyway (an old baixada)."""

    empresa_id: str
    cnpj: str
    cliente_id: str
    razao_social: Optional[str] = None
    situacao_cadastral: Optional[str] = None
    data_situacao_cadastral: Optional[date] = None


@dataclass
class DivisaoFavorecido:
    """[Migration 192] One share of a parcela paid to several favorecidos —
    a `valor` OR a `percentual` of the parcela. `favorecido_id` is `None`
    only when the favorecido was deleted after the split was drafted (the
    FK is ON DELETE SET NULL); the gate names it."""

    favorecido_id: Optional[str]
    valor: Optional[Decimal] = None
    percentual: Optional[Decimal] = None


@dataclass
class Parcela:
    id: str
    tipo: str
    valor: Optional[Decimal]
    vencimento: Optional[date]
    evento: Optional[str]
    forma_pagamento: Optional[str]
    favorecido_id: Optional[str]
    confissao_divida: bool
    ordem: int
    #: [§6.1 #23] Receiving THIS parcela is what triggers the corretagem
    #: payment — the marco is a fact about the parcela, not a typed number.
    dispara_corretagem: bool = False
    #: [§6.1 #1, #2] The `permuta_ativos` this `tipo='permuta'` parcela is paid
    #: with. More than one is normal (contract 01 swaps two matrículas).
    permuta_ativo_ids: tuple[str, ...] = ()
    #: [Migration 192] The FGTS portion of a `tipo='financiamento'` parcela
    #: (financed part = valor - valor_fgts); `None` = split not known.
    valor_fgts: Optional[Decimal] = None
    #: [Migration 192] The parcela split among >= 2 favorecidos, in order;
    #: empty when it is paid to `favorecido_id` alone.
    divisao: tuple[DivisaoFavorecido, ...] = ()
    #: [Migration 294] 'mes' = `vencimento` is the 1st of the deadline month
    #: ("prazo máximo de pagamento até maio de 2027"); 'dia' = exact date.
    vencimento_precisao: str = "dia"
    #: [Migration 422] WHEN it is due, from `marcos_prazo.MARCOS_PRAZO`:
    #: 'data' (= `vencimento`) or an event marco, plus N dias corridos from
    #: it (`None`/0 = at the marco). `None` = not scheduled by a marco (a
    #: legacy row: `vencimento`/`evento` decide, as before 422).
    vencimento_marco: Optional[str] = None
    vencimento_prazo_dias: Optional[int] = None

    @property
    def vencimento_limite(self) -> Optional[date]:
        """The latest day the parcela may be paid (end of the month for a
        month-precision deadline) — what ordering/past checks compare."""
        if self.vencimento is None or self.vencimento_precisao != "mes":
            return self.vencimento
        import calendar
        v = self.vencimento
        return v.replace(day=calendar.monthrange(v.year, v.month)[1])


@dataclass
class Favorecido:
    id: str
    nome: str
    cpf_cnpj: Optional[str] = None
    banco: Optional[str] = None
    agencia: Optional[str] = None
    conta: Optional[str] = None
    pix: Optional[str] = None


@dataclass
class Intermediario:
    id: str
    corretor_id: Optional[str]
    nome: str
    creci: Optional[str]
    #: "percentual" | "valor_fixo"; `None` = not entered (a `faltando`).
    tipo: Optional[str]
    valor: Optional[Decimal]
    #: [§6.1 #22] Which favorecido receives this intermediário's corretagem.
    favorecido_id: Optional[str] = None
    #: [§6.1 #21] Qualification of an EXTERNAL intermediário (no `corretor_id`):
    #: the office's own intermediação is qualified from `Imobiliaria` instead.
    pessoa_tipo: Optional[str] = None  # "pf" | "pj"
    documento: Optional[str] = None  # CPF (11) or CNPJ (14)
    email: Optional[str] = None
    endereco: Endereco = field(default_factory=Endereco)
    representante_nome: Optional[str] = None
    representante_cpf: Optional[str] = None
    #: Migration 285 — the representative's own CRECI-F and its printed
    #: region ("2ª região"), qualified beside their name in the clause.
    representante_creci: Optional[str] = None
    representante_creci_regiao: Optional[str] = None
    #: Migration 162 — "intermediario" (default): a contracted party the
    #: clause header qualifies (CRECI required). "parceiro_split": a
    #: commission-split beneficiary never qualified in the header and never
    #: required to carry a CRECI (`contexto.py`'s `qualificados` list skips
    #: it; `derivacao.py._intermediacao` skips the CRECI readiness gate).
    #: Both kinds are summed into the split total the same way.
    natureza: str = "intermediario"
    #: Free-text CRM metadata (why this party shares the commission) — never
    #: rendered into the generated contract. See migration 162's header.
    papel: Optional[str] = None


@dataclass
class AtoCitado:
    kind: str  # "abertura" | "R" | "AV"
    numero: Optional[int]


@dataclass
class Imovel:
    codigo: str
    titulo: Optional[str] = None
    #: The development/condomínio name `titulo_curto` prefixes onto the
    #: address (contexto.py). Migration 158 — `carregador._empreendimento`
    #: resolves this: `imovel_dados.empreendimento_manual` (the operator's
    #: authored value) wins when set, falling back to the Vista mirror's own
    #: `imoveis.empreendimento` — a MANUALLY registered imóvel (migration
    #: 149) has no mirror row at all, so without the authored override this
    #: is silently `None` forever and the title prints the address alone.
    empreendimento: Optional[str] = None
    #: Migration 202 — the answer to "is this imóvel in a condomínio?".
    #: `None` = not stated; `contexto` treats everything except an explicit
    #: `False` as condomínio (owner decision 2026-10-05, 91/93). Since
    #: migration 300 `carregador` DERIVES it from the typed link (attached ->
    #: True, casa de rua -> False) and falls back to the legacy 202 column
    #: only for an imóvel with neither.
    em_condominio: Optional[bool] = None
    #: Migration 300 — HOW the condomínio question is answered on the imóvel
    #: page: "vinculado" (attached to a master-list condomínio, FK),
    #: "casa_de_rua", or `None` (not answered — a readiness `falta`, or an
    #: `aviso` when the legacy flag says "em condomínio").
    condominio_resposta: Optional[str] = None
    #: 🔴 [endereco-portaria-vs-imovel] THE PROPERTY TABLE's address (owner
    #: rule, 2026-09-23): `carregador._endereco_manual`'s per-field override
    #: (`imovel_dados.endereco_manual_*`, migrations 149/159) over the CRM/
    #: Vista mirror's PÚBLICO endereço (`imoveis.logradouro`/`.numero`/
    #: `.complemento`/...) when set, else the mirror as-is. At at least one
    #: tenant the mirror alone is a DELIBERATE DECOY: the office publishes
    #: the portaria/gatehouse address there — visible to agents outside the
    #: firm — and keeps the real property address only on the matrícula, so
    #: outside agents cannot harvest it; a condomínio's mirror row can ALSO
    #: carry only the GATE address with the unit's own address elsewhere —
    #: the override is how an operator supplies the correct one for either
    #: case. Safe for `cidade`/`uf`/labelling and for the coherence check
    #: below (`derivacao._verificar_coerencia_endereco`, `avisa`-only —
    #: never a reliable "same property?" signal against the matrícula, by
    #: design); NEVER print `.logradouro`/`.numero` as the property's
    #: location in a clause — use `endereco_registro_texto`/`endereco_curto`
    #: (`derivacao.resolver_endereco_posse`), which derive from the
    #: matrícula (with their OWN separate confirmed-override escape hatch)
    #: and are unchanged by this field.
    endereco: Endereco = field(default_factory=Endereco)
    #: The CRM/Vista `AreaTotal` (m²) — used only by the coherence check
    #: below (never printed): a genuinely different property tends to differ
    #: by far more than measurement/rounding noise, so it is a much stronger
    #: signal than the (decoy-prone) street.
    area_total: Optional[Decimal] = None
    numero_matricula: Optional[str] = None
    numero_registro_imoveis: Optional[str] = None
    inscricao_municipal: Optional[str] = None
    situacao_onus: Optional[str] = None
    onus_certidao_em: Optional[date] = None
    onus_fonte_atos: list[AtoCitado] = field(default_factory=list)
    titulo_aquisitivo_confirmado: bool = False
    #: [§6.1 #8] The operator's CONFIRMED título-aquisitivo wording
    #: (`imovel_dados.titulo_aquisitivo_texto`, migration 115) — never the
    #: recomputed suggestion, which may differ from what was confirmed.
    titulo_aquisitivo_texto: Optional[str] = None
    #: [§6.1 #11] The confirmed creditor of the ônus (`imovel_dados.onus_credor`).
    onus_credor: Optional[str] = None
    #: [Q9] Registration date of the LAST transfer of ownership on the
    #: matrícula (any transmissão of propriedade — compra e venda, doação,
    #: permuta, partilha, dação, arrematação, adjudicação, integralização:
    #: `titulo_service.NATUREZAS_ULTIMA_TRANSFERENCIA`, owner 2026-10-22; the
    #: act may live on a closed predecessor matrícula). < 5 years before the assinatura → the
    #: previous owner(s) must present certidões. `None` = unknown (faltando)
    #: UNLESS `ultima_transferencia_sem_registro_confirmado` below is set.
    ultima_transferencia_em: Optional[date] = None
    #: Who sold in that last transfer — so the "add the antigo proprietário"
    #: refusal can NAME them instead of leaving the operator to find them.
    ultima_transferencia_transmitentes: tuple[str, ...] = ()
    #: [migration 152] A human confirmed there is NO registered transfer of
    #: this imóvel at all ("Não consta transferência registrada") — an
    #: explicit STATEMENT, not the absence of one. `ultima_transferencia_em
    #: is None` alone means "unknown"; this flag is what tells
    #: `exige_antigo_proprietario` to stop asking and resolve to `False`.
    ultima_transferencia_sem_registro_confirmado: bool = False
    #: [§6.1 #14] The imóvel's own certidões (migration 118).
    certidoes: tuple[CertidaoImovel, ...] = ()
    #: 🔴 [endereco-portaria-vs-imovel, migration 139] The short address
    #: ("situado à ...") an OPERATOR confirmed after reading the matrícula
    #: (`imovel_dados.endereco_registro_texto`) — never a recomputed
    #: suggestion, never `endereco` above. This is what the posse clauses
    #: print; `None` is `faltando`, not a fallback to the CRM's público
    #: endereço. See this class's `endereco` docstring for why.
    endereco_registro_texto: Optional[str] = None
    #: [F36/F38] The CURRENT owners as the matrícula's last ownership-
    #: transferring act names them (`titulo_service.titularidade_atual`).
    #: Empty = owners UNKNOWN (no concluded matrícula / no such act): the
    #: gate then checks nothing, it never claims "nobody owns it".
    proprietarios_matricula: tuple["TitularMatricula", ...] = ()
    #: `natureza` of that act ('doacao', 'compra_e_venda', 'partilha', ...).
    titulo_natureza: Optional[str] = None
    #: The act's transmitentes — the DOADORES when `titulo_natureza ==
    #: 'doacao'` (the anuentes a doação into the sellers requires).
    transmitentes_titulo: tuple["TitularMatricula", ...] = ()


@dataclass(frozen=True)
class TitularMatricula:
    """A party as the matrícula prints it: name + the document it states."""

    nome: str
    documento: Optional[str] = None


@dataclass
class Matricula:
    """The contract's selected acts (`estrutura_service.obter_selecao`)."""

    codigo: Optional[str] = None
    texto: str = ""
    num_atos: int = 0
    #: The saved selection's extraction belongs to a removed documento: the
    #: quote is empty and `derivacao` blocks (`MATRICULA_REMOVIDA`).
    extracao_removida: bool = False
    #: Bold/underline offsets into `texto` — already re-based by
    #: `obter_selecao` from the extraction's document-level `formatacao`
    #: onto this selection's own concatenated text (contract §5). Empty
    #: for a selection made before the source was (re-)transcribed with
    #: formatting — the quote still renders, just unformatted.
    formatacao: tuple[FormatRange, ...] = ()
    #: [migration 136] The `descricao_imovel` typed block
    #: (`obter_selecao()['descricao_imovel']`), already noise-subtracted and
    #: its own `formatacao` re-based onto IT (not onto `texto` above). The
    #: OBJETO clause's `IMÓVEL:` quote must be JUST the property
    #: description, never the whole abertura/selection: a de-furnitured
    #: abertura still ends in `PROPRIETÁRIOS: …`, which on a resold property
    #: names the PREVIOUS owners. `None` when the selection's extraction
    #: carries no such block (no `IMÓVEL:` label recognised, or a pre-136
    #: row) — `contexto._descricao_matricula_rica` falls back to `texto` /
    #: `formatacao` above and logs that it did.
    descricao_imovel_texto: Optional[str] = None
    descricao_imovel_formatacao: tuple[FormatRange, ...] = ()
    #: [Owner directive, 2026-09-23] The DA ELEIÇÃO DO FORO clause's
    #: comarca, read off THIS matrícula's own FULL transcription
    #: (`derivacao.comarca_de_texto`, run once at load time over the
    #: resolved extraction's raw text — independent of which acts are
    #: selected, same "independent of selection" footing as
    #: `descricao_imovel_texto` above) — never a manual field, never the
    #: imóvel's registration address. `None` blocks
    #: (`derivacao._contrato`, `negociacao.foro_comarca`).
    comarca: Optional[str] = None
    #: The operator-selected `AV` acts, in selection order, as `(numero,
    #: texto)` — the `IMÓVEL:` quote carries them after the description
    #: (`citacao_matricula`). `R` acts are never quoted.
    averbacoes: tuple[tuple[Optional[str], str], ...] = ()
    #: `AV` acts of the CURRENT extraction that `citacao_matricula` WOULD quote
    #: (they change the physical description: construção, numeração …) but
    #: the operator did NOT select, as `(numero, título curto)`. Each blocks
    #: generation (`derivacao`): leaving one out sells a built house as bare
    #: land (deal 876, 2026-10-15).
    averbacoes_citaveis_nao_selecionadas: tuple[tuple[Optional[str], str], ...] = ()


@dataclass
class PermutaImovel:
    """[§6.1 #2, #3] One property given in permuta: the `permuta_ativos` row,
    the imóvel behind it, and THAT imóvel's own matrícula quote
    (`obter_selecao()['permutas']`, `papel='permuta'` — migration 115).

    Every printable field is Optional so a half-linked ativo is NAMED by the
    gate rather than rendered with a blank.
    """

    permuta_ativo_id: str
    #: The WHOLE selection's quote, unchanged in shape — kept as the
    #: fallback `contexto._descricao_matricula_permuta` uses when the
    #: extraction carries no `descricao_imovel` block (see below).
    descricao_matricula: Optional[str] = None
    #: [migration 136] The `descricao_imovel` typed block for THIS ativo's
    #: extraction (`obter_selecao()['permutas'][i]['descricao_imovel']`),
    #: for the SAME reason the OBJETO clause needs it instead of
    #: `descricao_matricula` above: a de-furnitured abertura still ends in
    #: `PROPRIETÁRIOS: …`, which on a resold property names the PREVIOUS
    #: owners. Unlike the OBJETO clause this text is never bold/underlined
    #: (`{{ p.texto }}` in `modelo_texto.py` is a plain var, not a `{{r }}`
    #: rich-text slot — the permuta parcela line has no formatting story at
    #: all), so there is no companion `_formatacao` field here. `None` when
    #: the extraction carries no such block — `contexto.py` falls back to
    #: `descricao_matricula` above and logs that it did.
    descricao_imovel_texto: Optional[str] = None
    #: The catalog imóvel's PÚBLICO endereço when the ativo points at one,
    #: otherwise the ativo's OWN address snapshot — a property brought as
    #: swap currency is often not a catalog listing at all (migration 101's
    #: `permuta_ativos` carries its own profile for exactly that case). Same
    #: decoy risk as `Imovel.endereco` (see its docstring) — safe for
    #: labelling, never for the posse clause; `contexto` used to derive the
    #: printed short form from here, but no longer does.
    endereco: Endereco = field(default_factory=Endereco)
    inscricao_municipal: Optional[str] = None
    matricula_numero: Optional[str] = None
    cartorio: Optional[str] = None
    #: How many acts this imóvel's quote is built from — 0 = no quote selected.
    num_atos: int = 0
    extracao_removida: bool = False
    #: 🔴 [endereco-portaria-vs-imovel, migration 139] Same field, same rule
    #: as `Imovel.endereco_registro_texto` — the operator-confirmed short
    #: address the permuta posse clause prints. `None` is `faltando`.
    endereco_registro_texto: Optional[str] = None


@dataclass
class Financiamento:
    existe: bool = False
    #: 'pendente' | 'aprovado' | 'recusado' (migration 078); `None` = not
    #: read — a `faltando` when the deal's financing exists.
    situacao: Optional[str] = None
    fgts: bool = False


@dataclass
class Imobiliaria:
    #: [Migration 215] The resolved signing company's registry id
    #: (`imobiliarias_service.resolver`); `None` = no company resolved — a
    #: `faltando` ("imobiliaria.selecao"), identity fields then all None.
    id: Optional[str] = None
    razao_social: Optional[str] = None
    nome_fantasia: Optional[str] = None
    cnpj: Optional[str] = None
    creci_pj: Optional[str] = None
    #: [Migration 215, D3] Printed in parentheses after the CRECI when set.
    creci_pj_regiao: Optional[str] = None
    responsavel_nome: Optional[str] = None
    responsavel_creci: Optional[str] = None
    responsavel_creci_regiao: Optional[str] = None
    email: Optional[str] = None
    endereco: Endereco = field(default_factory=Endereco)
    #: [Q12] The office's posse multa diária (R$ per day of delay), used in
    #: every contract, permuta included. None = not configured (faltando).
    posse_multa_diaria: Optional[Decimal] = None
    #: Digital signing platform named in the assinatura_digital clause
    #: (spec §6.1 #26). None = not configured (faltando).
    plataforma_assinatura_nome: Optional[str] = None
    plataforma_assinatura_url: Optional[str] = None
    #: [Q11] The office's default pendências prazo (days); None → 10.
    prazo_pendencias_padrao_dias: Optional[int] = None


@dataclass
class Testemunha:
    nome: Optional[str]
    #: [Migration 168] UNUSED — kept only because `carregador._testemunhas_
    #: selecionadas` still passes `None` here rather than dropping the field
    #: outright (a smaller diff than re-shaping every caller). RG left both
    #: the registration form and the print; nothing reads this anymore.
    rg: Optional[str]
    #: [Migration 168, owner decision] The document the contract prints and
    #: the readiness gate requires — CPF replaces RG. Validated mod-11 at
    #: creation (`settings_router.TestemunhaCreateBody`) and re-checked here
    #: at readiness (`derivacao._imobiliaria`).
    cpf: Optional[str] = None
    #: [migration 143] Optional at readiness (an aviso, not a faltando) —
    #: required only to add this witness to a D4Sign envelope.
    email: Optional[str] = None


#: The two ways a clause's special conditions meet its standard wording
#: (migration 207) — the vocabulary the service validates and the card UI offers.
MODO_ACRESCENTAR = "acrescentar"
MODO_SUBSTITUIR = "substituir"
MODOS_CLAUSULA_EXTRA: tuple[str, ...] = (MODO_ACRESCENTAR, MODO_SUBSTITUIR)


@dataclass
class ClausulaExtra:
    """One clause's deal-specific text (migration 207). `texto`: one typed
    paragraph per non-blank line. `modo` is kept AS STORED (never coerced) so
    `derivacao` can refuse a value outside `MODOS_CLAUSULA_EXTRA`."""

    texto: str = ""
    modo: str = MODO_ACRESCENTAR


@dataclass
class Termos:
    """`atendimento_negociacao_termos` (migration 114) — the per-deal clauses
    the instrument prints. One row per atendimento; every field nullable,
    because terms are drafted over several sittings.

    🔴 `posse_marco` / `permuta_posse_marco` use the STORAGE vocabulary
    ('assinatura' | 'parcela' | 'protocolo_registro'), and `parcela` NAMES its
    parcela via `*_marco_parcela_id`. The generator prints that parcela's
    computed NUMBER — it never assumes which parcela the marco is.
    """

    posse_prazo_dias: Optional[int] = None
    posse_marco: Optional[str] = None
    posse_marco_parcela_id: Optional[str] = None
    #: [Migration 201] `posse_marco = 'data_fixa'`: the calendar date the posse
    #: is delivered on (corpus deal 859); the prazo is then irrelevant.
    #: 🔴 `posse_prazo_dias == 0` is a REAL prazo — "concomitante" with the
    #: marco (corpus deals 876 / 863) — so only `None` is "not answered".
    posse_data: Optional[date] = None
    permuta_posse_prazo_dias: Optional[int] = None
    permuta_posse_marco: Optional[str] = None
    permuta_posse_marco_parcela_id: Optional[str] = None
    #: [Migration 193] Printed VERBATIM in the permuta posse clause (corpus
    #: deal 873's position) and recorded as a legal-review item.
    permuta_obrigacoes_entrega: Optional[str] = None
    itens_integrantes: Optional[str] = None
    #: [Migration 163 / owner directive, 2026-09-23] `itens_integrantes`
    #: alone cannot tell "nobody answered" from "confirmed: none" (blank
    #: text collapses to `None` on write, like every other termos text
    #: field). `True` = a human confirmed there are none — same tri-state
    #: shape `ad_corpus` already uses. `False` (default) blocks
    #: (`derivacao._contrato`, `negociacao.itens_integrantes`).
    itens_integrantes_ausente_confirmado: bool = False
    ad_corpus: Optional[bool] = None
    #: [Migration 206] Default ON: the first sinal run prints as Parcela 01
    #: (`derivacao.parcelas_ordenadas`). OFF = the persisted `ordem` verbatim.
    sinal_primeira_parcela: bool = True
    #: [Migration 193] Printed VERBATIM as a paragraph of the ÔNUS clause
    #: (corpus deal 859's position) and recorded as a legal-review item.
    obrigacoes_vendedor: Optional[str] = None
    #: [Migration 299] Where `obrigacoes_vendedor` prints: 'onus' (default —
    #: the paragraph above) or 'certidoes' (lettered "a) …; b) …" inside DAS
    #: CERTIDÕES E DOCUMENTOS, after the certidão groups — signed deal 857).
    obrigacoes_vendedor_local: str = "onus"
    #: 'compradores_prazo' | 'interveniente_quitante' | 'parcela' | 'ja_quitado'
    onus_quitacao: Optional[str] = None
    onus_prazo_dias: Optional[int] = None
    #: [Migration 193] `onus_quitacao='ja_quitado'`: when the seller filed the
    #: baixa request at the Registro de Imóveis (corpus deal 867).
    onus_baixa_protocolo_em: Optional[date] = None
    confissao_juros_am: Optional[Decimal] = None
    confissao_garantia: Optional[str] = None
    #: 'vendedores' | 'compradores' | 'partes'
    corretagem_contratantes: Optional[str] = None
    corretagem_num_parcelas: Optional[int] = None
    #: [Migration 207] clause key (`numeracao.ORDEM_CLAUSULAS`) -> the deal's
    #: special conditions for it. Empty = every clause prints its standard
    #: wording (the contract is byte-identical to one generated before 207).
    clausulas_extras: dict[str, ClausulaExtra] = field(default_factory=dict)
    #: [Migration 207] Per-deal override of `Imobiliaria.posse_multa_diaria`;
    #: None = the office default (`derivacao.posse_multa_diaria`).
    posse_multa_diaria: Optional[Decimal] = None
    #: [Migration 422] Deadline to sign the financing contract / the
    #: escritura, from the SAME marco vocabulary as a parcela's due date
    #: (`marcos_prazo`): marco + dias corridos, or 'data' + the date.
    financiamento_prazo_marco: Optional[str] = None
    financiamento_prazo_dias: Optional[int] = None
    financiamento_prazo_data: Optional[date] = None
    escritura_prazo_marco: Optional[str] = None
    escritura_prazo_dias: Optional[int] = None
    escritura_prazo_data: Optional[date] = None


@dataclass
class DadosContrato:
    contrato_id: str
    #: The card's titular (`atendimentos.cliente_id`) — what every `faltando`
    #: item's `destino.ids` navigates by. Optional so a synthetic fixture can
    #: omit it; a destino then simply carries no `cliente_id`.
    cliente_id: Optional[str]
    modelo: str
    vendedores: list[Pessoa]
    compradores: list[Pessoa]
    imovel: Optional[Imovel]
    matricula: Matricula
    valor_negociado: Optional[Decimal]
    pct_comissao: Optional[Decimal]
    parcelas: list[Parcela]
    favorecidos: list[Favorecido]
    intermediarios: list[Intermediario]
    financiamento: Financiamento
    imobiliaria: Imobiliaria
    testemunhas: list[Testemunha]
    termos: Termos = field(default_factory=Termos)
    #: The imóveis the `tipo='permuta'` parcela is paid with, in link order.
    #: 🔴 Permuta is driven by that PARCELA (114), not by the legacy
    #: `atendimento_negociacao.permuta_ativo_id` that service marks superseded.
    permuta_imoveis: list[PermutaImovel] = field(default_factory=list)
    #: [E1/E3/E4/E6] Every empresa a certificando (a signing vendedor, their
    #: cônjuge, or — in a permuta — a signing comprador/cônjuge) holds a
    #: Crednet participação in; migration 167. One row per DISTINCT empresa
    #: (E4), `owners` names who. `carregador._empresas` loads it; unit tests
    #: build it directly via `fx.empresa(...)`.
    empresas: list[Empresa] = field(default_factory=list)
    #: [P5 F7] The certificandos (by `cliente_id`, sorted) with a READ Serasa
    #: Crednet on file (`cliente_documentos.tipo_documento='serasa_crednet'`,
    #: `extracao_status='ok'`) — the only source of `empresas` above. A
    #: certificando missing from it had their companies never verified, which
    #: the gate names (`EMPRESAS_NAO_VERIFICADAS`) instead of silently
    #: demanding nothing. `None` = not loaded (unit fixtures): no check.
    clientes_com_crednet: Optional[tuple[str, ...]] = None
    #: [Migration 299] The certificandos' Crednet participações nobody has
    #: confirmed or dismissed yet (and whose company is not in `empresas`
    #: anyway) — `derivacao` names each as the non-blocking
    #: `EMPRESA_CREDNET_NAO_CONFIRMADA` aviso. Sorted (snapshot hash).
    participacoes_nao_confirmadas: list[ParticipacaoNaoConfirmada] = field(default_factory=list)
    #: [Q11] Per-contract pendências prazo (days), overriding the office's
    #: `Imobiliaria.prazo_pendencias_padrao_dias`; None = use that default.
    prazo_pendencias_dias: Optional[int] = None
    #: `atendimento_contratos.origem`. 'gerado' = started by the card's
    #: "Gerar contrato" button: its `modelo` is DERIVED, so `service.gerar`
    #: keeps it in sync; an 'upload' contract's modelo is the user's label
    #: and is only ever flagged, never overridden.
    origem: str = "upload"
    #: The signing date STORED on the contract (`atendimento_contratos.
    #: assinatura_data`, migration 114). It wins over "today"; today in
    #: São Paulo stays the fallback (`service.hoje`). An explicit
    #: `assinatura_data` in the POST body still wins over both — that is an
    #: operator asking for a specific date at generation time.
    assinatura_data: Optional[date] = None
    #: Migration 151. `atendimento_contratos.processo_legado` — an explicit,
    #: admin-only, logged flag (owner directive 2026-09-22): this deal
    #: started before the platform, so `derivacao._certidoes`'s certidão
    #: TIME rules (emission age / validade) become warnings instead of
    #: blocks. NEVER inferred here or anywhere else from a date — this is
    #: exactly the stored column, nothing derived.
    processo_legado: bool = False
    #: Migration 203. `atendimentos.antigos_dispensados_em IS NOT NULL` — an
    #: admin dispensed the previous owners' certidões for this DEAL (owner
    #: decision 2026-10-05). Readiness then names the dispensation as an
    #: `aviso` instead of a `falta`, and the antigos do not enter the
    #: instrument. Exactly the stored stamp, nothing derived.
    antigos_dispensados: bool = False
    #: Migration 295 (owner 2026-10-21). `atendimentos.exigir_certidoes_antigos`
    #: — the deal OPTED IN to requiring the previous owners' certidões. The
    #: default is optional: readiness warns, the antigos do not enter the
    #: instrument. Exactly the stored column, nothing derived.
    exigir_certidoes_antigos: bool = False
    #: Migration 295. `atendimentos.exigir_crf_fgts` — the deal opted in to
    #: requiring the company FGTS regularity certificate (CRF). Off: optional
    #: (a CRF already on file is still printed).
    exigir_crf_fgts: bool = False
    #: Migration 157. `atendimento_contratos.modalidade_assinatura` —
    #: 'digital' (e-signature; the instrument carries the DA ASSINATURA
    #: DIGITAL clause) or 'fisica' (printed, signed by hand: no digital
    #: clause, signature lines, "em NN vias"). Exactly the stored column.
    modalidade_assinatura: str = "digital"
    #: Migration 308. `atendimento_contratos.especificacoes` — the operator's
    #: SELECTED contract specifications (`especificacoes.CATALOGO` keys, in
    #: catalogue order), and `especificacoes_versao` the `CATALOGO_VERSAO`
    #: they were chosen against. `None` = nothing selected: LEGACY mode (the
    #: readiness asks what the derived switches imply, as before).
    especificacoes: Optional[tuple[str, ...]] = None
    especificacoes_versao: Optional[int] = None
    #: [S2b, negociação/financiamento extraction contract §E4] The deal's
    #: `atendimentos.id` — `carregador.carregar` already resolves it (it
    #: returns it as its own second value); this is that SAME id, kept on
    #: the dataclass so `validacao_extracao.coletar` can key its
    #: `atendimento_negociacao`/`atendimento_negociacao_parcelas`/
    #: `atendimento_financiamento`/`atendimento_favorecidos` reads without a
    #: second lookup. `None` only for a synthetic fixture that never went
    #: through the loader (`contrato_gerador_fixtures` — the D2 gate reads
    #: nothing atendimento-scoped for those, by construction: §H1/D1).
    atendimento_id: Optional[str] = None
    #: The PJ (company) parties of the atendimento — `atendimento_partes.
    #: empresa_id` (migration 179), qualified since migration 193 with the
    #: corpus's PJ wording (`ParteJuridica`). Never a `Pessoa`.
    partes_pj: list[ParteJuridica] = field(default_factory=list)


#: Papéis that sign the instrument. `fiador`/`outro` are parties to the deal
#: but not to this contract's qualification.
PAPEIS_SIGNATARIOS: frozenset[str] = frozenset(
    {"proprietario", "comprador", "conjuge", "procurador", "inventariante"}
)
#: Papéis whose qualification wording/data does not exist (spec §6.1 #20) —
#: no sample contract carries it, so there is nothing to generate.
PAPEIS_SEM_REDACAO: frozenset[str] = frozenset({"procurador", "inventariante"})

#: [Migration 193] A seller's spouse/companion who signs WITHOUT owning
#: (corpus: 7 deals — "denominada neste ato simplesmente "ANUENTE""). Signs
#: in its own group, never counted among the VENDEDORES.
PAPEL_ANUENTE = "anuente"
#: [Migration 193] A person who signs FOR a PJ party
#: (`Pessoa.representa_parte_id`). Qualified inside the PJ's qualification.
PAPEL_REPRESENTANTE = "representante"


def signatarios(pessoas: list[Pessoa]) -> list[Pessoa]:
    return [p for p in pessoas if p.papel in PAPEIS_SIGNATARIOS]


def anuentes(pessoas: list[Pessoa]) -> list[Pessoa]:
    return [p for p in pessoas if p.papel == PAPEL_ANUENTE]


def representantes(pessoas: list[Pessoa], parte_id: Optional[str] = None) -> list[Pessoa]:
    """Every representante — or, with `parte_id`, those who sign for THAT PJ."""
    return [
        p for p in pessoas
        if p.papel == PAPEL_REPRESENTANTE and (parte_id is None or p.representa_parte_id == parte_id)
    ]


def parcela_permuta(d: DadosContrato) -> Optional[Parcela]:
    """The deal's FIRST permuta parcela (spec §2.3 `tipo == 'permuta'`), or
    None — what the `tem_permuta` switch keys on. A deal may carry several
    (each paid with its own imóveis); `parcelas_permuta` lists them all."""
    permutas = parcelas_permuta(d)
    return permutas[0] if permutas else None


def parcelas_permuta(d: DadosContrato) -> list[Parcela]:
    """Every permuta parcela, in schedule order. Each is paid with ITS OWN
    `permuta_ativo_ids` (an ativo pays at most one parcela —
    `negociacao_estruturada_service._validar_ativos_permuta`)."""
    return sorted((p for p in d.parcelas if p.tipo == "permuta"), key=lambda p: p.ordem)


__all__ = [
    "AtoCitado",
    "Certidao",
    "CertidaoImovel",
    "DadosContrato",
    "DivisaoFavorecido",
    "Empresa",
    "Endereco",
    "Favorecido",
    "Financiamento",
    "Imobiliaria",
    "Imovel",
    "Intermediario",
    "Matricula",
    "PAPEIS_SEM_REDACAO",
    "PAPEIS_SIGNATARIOS",
    "PAPEL_ANUENTE",
    "PAPEL_REPRESENTANTE",
    "PactoAntenupcial",
    "ParteJuridica",
    "Parcela",
    "PermutaImovel",
    "Pessoa",
    "Termos",
    "Testemunha",
    "anuentes",
    "parcela_permuta",
    "parcelas_permuta",
    "representantes",
    "signatarios",
]
