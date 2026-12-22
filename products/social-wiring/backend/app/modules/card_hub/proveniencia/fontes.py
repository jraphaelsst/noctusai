"""The catalog: `tipo_documento -> Fonte`.

Source: `KNOWLEDGE-BASE/CONTEXT/PRODUCTS/social-wiring/
CONTRACT-FIELD-PROVENANCE-MAP.md` §0a's table, made executable. That table
stays the human-readable narrative (extra columns: "lands in", worked
example); this module is what code — and a test — can actually walk.

Two products call this catalog's `tipo_documento`s the same word for two
different tables (`social_wiring.cliente_documentos` vs.
`social_wiring.imovel_documentos`); `Fonte.dominio` says which.
"""
from __future__ import annotations

import importlib
from enum import Enum
from typing import Any, Literal

from noctusai_lib.domain.document_extraction import Fonte as _OrganFonte
from noctusai_lib.integrations.documents.capacidades import CAPACIDADES


class Entrada(str, Enum):
    """How a document that feeds a `Fonte` actually arrives.

    Distinct from `origem` (what gets WRITTEN to a provenance column once a
    reading lands) — this is the upload/entry CHANNEL, several of which may
    feed the same `tipo_documento`.
    """

    #: A Meta lead-gen form submission — structured fields, no file at all.
    LEAD_FORM = "lead_form"
    #: Uploaded by an operator on the card_hub `/clientes` card UI.
    CLIENTE_CARD_UPLOAD = "cliente_card_upload"
    #: Uploaded by the party itself through a self-serve panel/link.
    PARTE_PAINEL_UPLOAD = "parte_painel_upload"
    #: Uploaded by an operator on the imovel_hub `/imoveis` page.
    IMOVEL_PAGE_UPLOAD = "imovel_page_upload"
    #: Uploaded by an operator on an empresa's card (Cartão CNPJ).
    EMPRESA_CARD_UPLOAD = "empresa_card_upload"
    #: Uploaded through the dedicated `/matriculas` module.
    MATRICULAS = "matriculas"
    #: Mirrored from an external property-listing/"vista" source, not a
    #: card_hub or imovel_hub upload at all.
    VISTA_MIRROR = "vista_mirror"
    #: Pulled automatically by an API consulta bot (no human upload). Its
    #: document opens the card's Certidões tab (the /certidoes page is retiring).
    CERTIDAO_ROBO = "certidao_robo"
    #: Uploaded by an operator on the card_hub `/clientes` card's
    #: Financiamento/Escritura tab (S2 contract §A) — a DEAL document
    #: (guia_itbi / proposta_financiamento / contrato_financiamento), not a
    #: person's or a property's.
    ATENDIMENTO_CARD_UPLOAD = "atendimento_card_upload"
    #: Typed directly by a human — no document at all.
    MANUAL = "manual"
    #: Computed from other already-stored data — no document, no human typing.
    DERIVADO = "derivado"


Dominio = Literal["cliente", "imovel", "empresa", "atendimento", "certidao"]


# `Fonte` is the seed organ's shape (`noctusai_lib.domain.document_extraction.Fonte`): ONE definition for every product's
# extraction catalog. This module keeps the ROWS (below) and the product's own vocabularies (`Dominio`, `Entrada`).
# See that class's docstring for what `campos` / `campos_sem_capacidade` / `leitura_integral` / `estrutura_extraivel` mean.
Fonte = _OrganFonte


#: `REGISTRO`/`Avaliacao.falta()` field-name suffix -> `capacidades.py`'s
#: canonical vocabulary, for the three spots where they differ (see this
#: module's `Fonte` docstring). Shared by `proveniencia.linhagem`
#: (`REGISTRO`'s own field names, unabridged) and `contrato_gerador.
#: derivacao` (`falta()`'s dotted `campo` strings, translated via their
#: LAST segment) so neither keeps its own copy — importing each other is
#: not an option: `derivacao` is imported BY `validacao_extracao`, which
#: `linhagem` also imports, so `derivacao -> linhagem` would cycle back.
RENOMEADOS_CAMPO: dict[str, str] = {
    "nome_oficial": "nome",
    "rg_orgao_expedidor": "rg_orgao",
    "certidao_estado_civil_emitida_em": "data_emissao",
}

#: `identidade_extracao_service.CAMPOS`' full canonical vocabulary, mapped
#: onto `capacidades.py`'s names (`nome_oficial -> nome`, `rg_orgao_
#: expedidor -> rg_orgao`) — the `clientes` columns an identity document may
#: write. A cliente-document `Fonte` claims `_campos_cliente(tipo)`: this
#: vocabulary NARROWED to what the seed authority table lets that type emit
#: (closes NOC-REMEDIATE[autoridade-capacidades-sync], 2026-10-21).
_CAMPOS_IDENTIDADE_BASE: frozenset[str] = frozenset(
    {
        "data_nascimento", "nome", "genero", "cpf", "rg", "rg_orgao",
        "estado_civil", "regime_bens", "data_casamento", "nacionalidade",
        "profissao", "nome_mae", "nome_pai", "naturalidade",
    }
)


def _campos_cliente(tipo_documento: str) -> frozenset[str]:
    """What a cliente identity document's `Fonte` may claim: the seed
    capability set (derived from `autoridade.AUTORIDADE`) ∩ the `clientes`
    columns — never broader than what the extractor may emit."""
    return CAPACIDADES[tipo_documento] & _CAMPOS_IDENTIDADE_BASE

#: `imovel_hub.documentos_service.ORIGENS_ESTRUTURA`, mirrored — see
#: `Fonte.origens`' own docstring for why this is not an import.
_ORIGENS_ESTRUTURA: frozenset[str] = frozenset({"ia", "manual"})

_ENTRADAS_CLIENTE_UPLOAD = frozenset({Entrada.CLIENTE_CARD_UPLOAD, Entrada.PARTE_PAINEL_UPLOAD})

#: The registry — ordered. `imovel_hub.documentos_service.TIPOS_DOCUMENTO`
#: is re-derived from this tuple's own order (`(f.tipo_documento for f in
#: FONTES_REGISTRO if f.dominio == "imovel")`), so the imóvel entries below
#: are declared in the SAME order that constant has always shipped in:
#: `matricula, guia_iptu, cnd_iptu, cnd_condominio`.
FONTES_REGISTRO: tuple[Fonte, ...] = (
    # ─── cliente_documentos (card_hub/identidade_extracao_service) ────────
    Fonte(
        tipo_documento="rg",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator="noctusai_lib.integrations.documents.factory.make_identity_extractor",
        origens=frozenset({"rg"}),
        campos=_campos_cliente("rg"),
    ),
    Fonte(
        tipo_documento="cpf",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator="noctusai_lib.integrations.documents.factory.make_identity_extractor",
        origens=frozenset({"cpf"}),
        # Narrower than `_CAMPOS_IDENTIDADE_BASE` on purpose — a CPF card
        # carries no birthdate/estado-civil/etc. See the class docstring.
        campos=frozenset({"nome", "cpf"}),
    ),
    Fonte(
        tipo_documento="cin",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator="noctusai_lib.integrations.documents.factory.make_identity_extractor",
        origens=frozenset({"cin"}),
        # Mirrors `cnh` exactly — same reader, same capability
        # (`capacidades.CAPACIDADES["cin"]`). 🔴 THIS ENTRY WAS MISSING
        # (found on prod 2026-09-30 via a live test): migration 164 seeded
        # the `cliente_documento_tipos` catalogue row (`ativo=true`) so a
        # CIN could be UPLOADED, but deliberately left `cin` out of this
        # registry — "no real CIN has been seen yet" was true when 164
        # shipped (2026-09-23). It no longer is: `real.py`'s `_achou_algo`
        # was hardened against the gov.br CIN PDF's own shape (its text
        # layer carries only the app's legal boilerplate; the identity data
        # sits in an embedded image, so the read must fall through to
        # vision) against the P2 corpus, 2026-09-28. With the extractor
        # provably able to read one, the absence here was no longer a
        # deliberate scope cut — it was the reason `extracao_status` stayed
        # NULL on every CIN upload. See `documento_checklist_service.py`'s
        # `_IDENTIDADE_ROTULOS` note and migration 164's own header for the
        # now-superseded "no extraction" ruling.
        #
        # A CIN prints the CPF number AS the identity number (órgão IIGDR)
        # — RG == CPF is its VALID state, not a mismatch: read normally into
        # `rg`, reconciled (never flagged) by `identidade_extracao_service
        # ._e_cin`, which already special-cases `tipo_documento == "cin"`.
        # Not `leitura_integral`: a CIN is a single-page card/PDF, same as
        # `rg`/`cnh` — nothing here carries an averbação further into the
        # document the way a certidão does.
        campos=_campos_cliente("cin"),
    ),
    Fonte(
        tipo_documento="cnh",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator="noctusai_lib.integrations.documents.factory.make_identity_extractor",
        origens=frozenset({"cnh"}),
        campos=_campos_cliente("cnh"),
    ),
    Fonte(
        tipo_documento="certidao_casamento",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator="noctusai_lib.integrations.documents.factory.make_identity_extractor",
        origens=frozenset({"certidao_casamento"}),
        # The averbação carries estado_civil/regime_bens/data_casamento
        # beside identity, PLUS the spouse link and the certidão's own
        # emission date — see `capacidades.CAPACIDADES["certidao_casamento"]`.
        campos=_campos_cliente("certidao_casamento") | {"conjuge", "data_emissao"},
        # Contract F6 / migration 110 — the estado-civil averbação is
        # further into the document than page 1; truncating it inverts the
        # answer (see `identidade_extracao_service.TIPOS_LEITURA_INTEGRAL`).
        leitura_integral=True,
    ),
    Fonte(
        tipo_documento="certidao_nascimento",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator="noctusai_lib.integrations.documents.factory.make_identity_extractor",
        origens=frozenset({"certidao_nascimento"}),
        campos=_campos_cliente("certidao_nascimento") | {"data_emissao"},
        leitura_integral=True,
    ),
    Fonte(
        tipo_documento="comprovante_endereco",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator="noctusai_lib.integrations.documents.address.find_endereco",
        origens=frozenset({"comprovante_endereco"}),
        # Address-only by product policy AND by what the document is
        # evidence of — a utility bill's printed name/CPF belong to
        # whoever it was mailed to, not necessarily this titular.
        campos=frozenset({"endereco"}),
    ),
    # 🔴 `ficha_cadastral` — a bank's OWN registration form (FORMULÁRIO
    # COMPRADOR/VENDEDOR/FGTS ITAÚ). Live prod test, 2026-09-30: the
    # contract's party ADDRESS came from these forms for every party that
    # had one (16/16 CPFs matched, ~12/16 streets); today's product has no
    # reader for them, so address stays empty for most parties. `dominio=
    # "cliente"` (`identidade_svc.TIPOS_EXTRAIVEIS`/`deve_extrair` derive
    # from this automatically) — but `ficha_cadastral_service.aplicar_
    # leitura` owns the WHOLE apply, not `identidade_extracao_service.
    # aplicar_campos_ao_cliente`'s single-titular path: `extrator` here is
    # the seed's OWN factory (a `make_*_extractor(*, real, org_id,
    # provider)` shape, `deps._FACTORY_SHAPED_EXTRATORES` routes it),
    # matching `serasa_crednet`'s "differently-shaped reader" precedent —
    # see `identidade_extracao_service.extrair_identidade`'s own
    # `tipo == "ficha_cadastral"` branch, right beside that one.
    Fonte(
        tipo_documento="ficha_cadastral",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator=(
            "noctusai_lib.integrations.documents.ficha_cadastral_extractor"
            ".make_ficha_cadastral_extractor"
        ),
        origens=frozenset({"ficha_cadastral"}),
        # Mirrors `capacidades.CAPACIDADES["ficha_cadastral"]` — every field
        # `PessoaFichaCadastral` carries. Identity fields (`nome`/`cpf`/
        # `rg`/`rg_orgao`/`data_nascimento`) are claimed here because the
        # seed CAN read them; `ficha_cadastral_service` is the one that
        # enforces "corroboration only, never beats an identity document"
        # (unmeasured `PRECISAO` tier — see that module's own docstring),
        # not this catalogue entry.
        campos=frozenset(
            {"nome", "cpf", "rg", "rg_orgao", "data_nascimento", "estado_civil",
             "regime_bens", "nacionalidade", "profissao", "endereco", "email",
             # The party's checked "Gênero" box (deal 876, 2026-10-19).
             "genero"}
        ),
    ),
    # 🔴 `pacto_antenupcial` — the couple's escritura pública (or its Livro 3
    # registro at the Registro de Imóveis). P4 deal 858 (2026-10-01): a
    # signed contract cited the pacto's date/tabelião/livro/página and the
    # product had no type to file it under at all. Same "differently-shaped
    # reader" dispatch as `ficha_cadastral` above (`pacto_antenupcial_
    # service.aplicar_leitura`, not the single-titular identity apply): the
    # reading names TWO people, each matched to a party by CPF, and
    # `regime_bens` + (migration 193) the escritura's citation are written
    # onto them — through the SAME D1 path, so an
    # existing different value becomes a conflict, never an overwrite. The
    # escritura's own facts (data/tabelionato/livro/folhas/registro) are
    # carried on `cliente_documentos.extracao_pacto_antenupcial` (migration
    # 191), not on any person.
    Fonte(
        tipo_documento="pacto_antenupcial",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator=(
            "noctusai_lib.integrations.documents.pacto_antenupcial"
            ".make_pacto_antenupcial_extractor"
        ),
        origens=frozenset({"pacto_antenupcial"}),
        # Migration 193 — the escritura's citation now ALSO lands on both
        # spouses (`clientes.pacto_antenupcial_*`, same D1 path).
        campos=frozenset({
            "regime_bens", "pacto_antenupcial_data", "pacto_antenupcial_tabelionato",
            "pacto_antenupcial_livro", "pacto_antenupcial_folha",
        }),
    ),
    # ─── imovel_documentos (imovel_hub/documentos_service) ─────────────────
    Fonte(
        tipo_documento="matricula",
        dominio="imovel",
        entradas=frozenset({Entrada.IMOVEL_PAGE_UPLOAD, Entrada.MATRICULAS}),
        extrator="noctusai_lib.integrations.documents.matricula.find_matricula",
        # Two independent write paths land on `matricula`: the número read
        # itself (`origem='matricula'`, the quinteto pattern) and the
        # migration-118 structured read (`origem` in `ia`/`manual`).
        origens=frozenset({"matricula"}) | _ORIGENS_ESTRUTURA,
        # `numero_matricula` — the imóvel-domain header field `extrator`
        # above reads. The other seven are a SEPARATE reader over the SAME
        # upload (`matriculas.qualificacao_service`'s consumer of
        # `noctusai_lib.integrations.documents.matricula_qualificacao
        # .extrair_qualificacoes`, per migration 137) that lands on
        # `clientes` (`ORIGEM_MATRICULA = "matricula"`, the same `origens`
        # value already claimed above) rather than on `imovel_dados` — one
        # `Fonte` because there is one physical document, not two. `Fonte.
        # dominio` stays `"imovel"` (this is the imóvel-upload channel's
        # entry, and every `dominio`-filtered reader —
        # `identidade_extracao_service.TIPOS_EXTRAIVEIS`/`TIPOS_ENDERECO` —
        # only reads `dominio == "cliente"` Fontes, so this stays invisible
        # to card_hub's own identity-upload gating either way): `linhagem
        # ._fontes_possiveis` matches candidates by `campos` alone, not by
        # `dominio`, which is what lets a cliente-domain gap (e.g.
        # `profissao`) legitimately resolve to an imóvel-domain document.
        campos=frozenset(
            {"numero_matricula", "profissao", "estado_civil", "nacionalidade",
             "rg", "rg_orgao", "endereco", "genero"}
        ),
        estrutura_extraivel=True,
    ),
    Fonte(
        tipo_documento="guia_iptu",
        dominio="imovel",
        entradas=frozenset({Entrada.IMOVEL_PAGE_UPLOAD}),
        extrator="app.modules.imovel_hub.documentos_service.extrair_estrutura",
        origens=_ORIGENS_ESTRUTURA,
        # No seed-typed capability backs this read (an ad-hoc per-product
        # LLM JSON prompt, `CAMPOS_ESTRUTURA_POR_TIPO["guia_iptu"]` — see
        # the class docstring's `campos` note) — left empty deliberately.
        estrutura_extraivel=True,
    ),
    Fonte(
        tipo_documento="cnd_iptu",
        dominio="imovel",
        entradas=frozenset({Entrada.IMOVEL_PAGE_UPLOAD}),
        extrator="app.modules.imovel_hub.documentos_service.extrair_estrutura",
        origens=_ORIGENS_ESTRUTURA,
        estrutura_extraivel=True,
    ),
    Fonte(
        tipo_documento="cnd_condominio",
        dominio="imovel",
        entradas=frozenset({Entrada.IMOVEL_PAGE_UPLOAD}),
        extrator="app.modules.imovel_hub.documentos_service.extrair_estrutura",
        origens=_ORIGENS_ESTRUTURA,
        estrutura_extraivel=True,
    ),
    # ─── P0c: Serasa Crednet (cliente_documentos) / Cartão CNPJ (empresa_
    # documentos) — contract `sw-drive-extraction-P0c-contract.md` §B/§C ────
    Fonte(
        tipo_documento="serasa_crednet",
        dominio="cliente",
        entradas=_ENTRADAS_CLIENTE_UPLOAD,
        extrator=(
            "noctusai_lib.integrations.documents.serasa_crednet"
            ".make_crednet_extractor"
        ),
        origens=frozenset({"serasa_crednet"}),
        # 🔴 Narrower than `_CAMPOS_IDENTIDADE_BASE` on purpose — a Crednet
        # consulta is not an identity document and never reads `genero`/
        # `rg`/`rg_orgao`/`estado_civil`/`regime_bens`/`data_casamento`/
        # `nacionalidade`/`profissao` (seed `CrednetFields`, contract §B).
        # It DOES read `nome_mae` — a field no OTHER cliente Fonte claims
        # (§A.6/§A.7). `participacoes`/`ocorrencias` are not `clientes`
        # columns at all (they land on `empresas` and on the certidão 9
        # resultado respectively, via `crednet_service.aplicar_leitura`) —
        # the field-provenance map only walks `clientes` columns, so they
        # are deliberately absent here. Guard 4
        # (`test_proveniencia_fontes.TestCapacidades`) is what caught this
        # Fonte over-claiming `_CAMPOS_IDENTIDADE_BASE` wholesale once the
        # `_PENDING_CROSS_SLICE_TIPOS` skip allowlist was removed.
        campos=frozenset({"nome", "cpf", "data_nascimento", "nome_mae"}),
        # The vision rung must read every page — participações routinely
        # sit on page 2 (§B: "max_pages=None reads every page").
        leitura_integral=True,
    ),
    Fonte(
        tipo_documento="cartao_cnpj",
        dominio="empresa",
        entradas=frozenset({Entrada.EMPRESA_CARD_UPLOAD}),
        extrator=(
            "noctusai_lib.integrations.documents.cartao_cnpj"
            ".make_cartao_cnpj_extractor"
        ),
        origens=frozenset({"cartao_cnpj"}),
        campos=frozenset(
            {"cnpj", "razao_social", "nome_fantasia", "natureza_juridica",
             "data_abertura", "situacao_cadastral", "data_situacao_cadastral",
             "motivo_situacao", "uf"}
        ),
    ),
    # ─── certidoes (automated Receita/PGFN emission -> party profile) —
    # CONTRACT atendimento-partes-imoveis §1.7 ───────────────────────────────
    Fonte(
        tipo_documento="certidao",
        dominio="certidao",
        # CLIENTE_CARD_UPLOAD: a certidão PDF uploaded on the card's Certidões
        # tab offers the CPF it prints to a party that had none
        # (`feed_parte.alimentar_documento_impresso`, F86) — same origem.
        entradas=frozenset({Entrada.CERTIDAO_ROBO, Entrada.CLIENTE_CARD_UPLOAD}),
        extrator="app.modules.certidoes.feed_parte.alimentar_parte",
        origens=frozenset({"certidao"}),
        # No seed-typed capability behind it (InfoSimples JSON, not a
        # document) — see `Fonte.campos_sem_capacidade`. PF -> `clientes`,
        # PJ -> `empresas`; only `cnd_federal` (Receita/PGFN, keyed on the
        # CPF/CNPJ) is identity-authoritative (`feed_parte.TIPOS_FONTE`).
        campos_sem_capacidade=frozenset(
            {"nome", "cpf", "data_nascimento", "razao_social", "situacao_cadastral",
             "data_situacao_cadastral"}
        ),
    ),
    # ─── atendimento_documentos (card_hub/negociacao_extracao_service) —
    # S2 contract `sw-negociacao-extracao-contract.md` §A/§D ─────────────────
    Fonte(
        tipo_documento="guia_itbi",
        dominio="atendimento",
        entradas=frozenset({Entrada.ATENDIMENTO_CARD_UPLOAD}),
        extrator="noctusai_lib.integrations.documents.guia_itbi.make_guia_itbi_extractor",
        origens=frozenset({"guia_itbi"}),
        # `valor_venal`/`base_calculo`/`aliquota_pct`/`valor_itbi`/
        # `vencimento`/`compradores`/`vendedores`/`inscricao_imobiliaria`/
        # `numero_matricula` stay reading-only — cross-check inputs only
        # (contract §B), never promoted to a column.
        campos=frozenset({"valor_transacao"}),
    ),
    Fonte(
        tipo_documento="proposta_financiamento",
        dominio="atendimento",
        entradas=frozenset({Entrada.ATENDIMENTO_CARD_UPLOAD}),
        extrator=(
            "noctusai_lib.integrations.documents.financiamento_imobiliario"
            ".make_proposta_financiamento_extractor"
        ),
        origens=frozenset({"proposta_financiamento"}),
        campos=frozenset(
            {"valor_compra_venda", "valor_financiado", "valor_fgts",
             "numero_proposta", "banco_nome", "banco_codigo"}
        ),
    ),
    Fonte(
        tipo_documento="contrato_financiamento",
        dominio="atendimento",
        entradas=frozenset({Entrada.ATENDIMENTO_CARD_UPLOAD}),
        extrator=(
            "noctusai_lib.integrations.documents.financiamento_imobiliario"
            ".make_contrato_financiamento_extractor"
        ),
        origens=frozenset({"contrato_financiamento"}),
        campos=frozenset(
            {"valor_compra_venda", "valor_financiado", "valor_fgts",
             "banco_nome", "banco_codigo", "conta_credito_vendedor",
             # H6: the Quadro Resumo anchor itself — a real `FinanciamentoFields`
             # field (§D.3), claimed here so `proveniencia.linhagem.
             # CANONICOS_REGISTRO[("financiamento","situacao")]` resolves to a
             # real FONTES-covered candidate rather than needing a
             # MANUAL_APENAS placeholder for a fact that is NOT manual.
             "quadro_encontrado"}
        ),
        # 🔴 `leitura_integral` NOT set here, deliberately: that flag drives
        # `identidade_extracao_service.TIPOS_LEITURA_INTEGRAL` ->
        # `paginas_maximas()` -> `make_identity_extractor`'s own page cap —
        # a mechanism this Fonte never reaches (`_FACTORY_SHAPED_EXTRATORES`
        # routes it to `make_contrato_financiamento_extractor` instead), which
        # reads every page of the contract on its own, unconditionally — see
        # `LadderContratoFinanciamentoExtractor`'s own docstring.
    ),
)

#: Keyed like `contrato_gerador.validacao_extracao._POR_ENTIDADE_CAMPO` —
#: same construction (a comprehension over the canonical tuple above), same
#: reason: the tuple is what a human reads top-to-bottom, the dict is what
#: code looks a `tipo_documento` up in.
FONTES: dict[str, Fonte] = {f.tipo_documento: f for f in FONTES_REGISTRO}

#: Human label per `tipo_documento` — `proveniencia.linhagem`'s
#: `fontes_possiveis[].rotulo` and `GET /api/proveniencia/registro`'s FE
#: hints both read this rather than each inventing its own copy.
ROTULOS_TIPO_DOCUMENTO: dict[str, str] = {
    "rg": "RG",
    "cpf": "CPF",
    "cin": "CIN",
    "cnh": "CNH",
    "certidao_casamento": "Certidão de casamento",
    "certidao_nascimento": "Certidão de nascimento",
    "comprovante_endereco": "Comprovante de endereço",
    "ficha_cadastral": "Ficha cadastral / formulário do banco",
    "pacto_antenupcial": "Pacto antenupcial",
    "matricula": "Matrícula do imóvel",
    "guia_iptu": "Guia do IPTU",
    "cnd_iptu": "CND de IPTU",
    "cnd_condominio": "CND de condomínio",
    "serasa_crednet": "Serasa Crednet",
    "cartao_cnpj": "Cartão CNPJ",
    "certidao": "Certidão Receita/PGFN (emitida pelo sistema)",
    "guia_itbi": "Guia do ITBI",
    "proposta_financiamento": "Proposta de financiamento",
    "contrato_financiamento": "Contrato de financiamento imobiliário",
    # What the sale checklist files in the person's box (`TIPO_DO_CHECKLIST`, migration 438).
    "documento_identidade": "Documento de identidade",
    "certidao_estado_civil": "Certidão de estado civil",
    "comprovante_renda": "Comprovante de renda",
    "cnd_federal": "Certidão da Receita Federal",
    "trf3_sp": "Certidão da Justiça Federal (1ª instância)",
    "trf3": "Certidão da Justiça Federal (2ª instância)",
    "trt2_digital": "Certidão trabalhista digital",
    "trt2_fisico": "Certidão trabalhista física",
    "cnd_trabalhista_tst": "Certidão de débitos trabalhistas (CNDT)",
    "tjsp_esaj": "Certidão TJSP e-SAJ",
    "tjsp_eproc": "Certidão TJSP e-Proc",
    "cenprot": "Certidão CENPROT",
    "certidao_unica_sp": "Certidão Única de Débitos (SP)",
}

#: The table a `<campo>_documento_id` resolved into, mapped onto the
#: `Entrada` it stands for — `validacao_extracao.documentos_de_origem`
#: tags each resolved row `_tabela`; this is the other half of that join,
#: kept here (not there) so that module stays free of `Entrada` vocabulary.
#: `cliente_documentos` covers both cliente-upload channels (`CLIENTE_CARD_
#: UPLOAD`/`PARTE_PAINEL_UPLOAD`) — the row itself does not say which, so
#: this picks the operator-facing one; `Fonte.entradas` is still the
#: authoritative "which channels can feed this tipo_documento" answer.
TABELA_ENTRADA: dict[str, Entrada] = {
    "cliente_documentos": Entrada.CLIENTE_CARD_UPLOAD,
    "imovel_documentos": Entrada.IMOVEL_PAGE_UPLOAD,
    "matricula_extracoes": Entrada.MATRICULAS,
    "empresa_documentos": Entrada.EMPRESA_CARD_UPLOAD,
    "atendimento_documentos": Entrada.ATENDIMENTO_CARD_UPLOAD,
}


def resolver_extrator(fonte: Fonte) -> Any:
    """Import `fonte.extrator` and return the callable it names.

    Fails loudly (`ImportError` / `AttributeError`) on a stale dotted path
    — the whole point of `test_fontes.py::test_every_extrator_path_imports`.
    """
    modulo, _, nome = fonte.extrator.rpartition(".")
    return getattr(importlib.import_module(modulo), nome)


#: §0a's "Manual-only — no document carries it (by design, not a gap)"
#: paragraph, moved from prose into a value a test can walk. These are
#: CONTRACT data categories, not `contrato_gerador.validacao_extracao.
#: REGISTRO` field names — none of them are machine-validatable (there is
#: no document to extract them from even in principle), so none of them
#: appear in `REGISTRO` at all. Kept here, next to `FONTES`, as the other
#: half of "where does this contract value come from" — and as the backstop
#: `test_fontes.py` checks every `REGISTRO` entry against: FONTES-covered,
#: here, or named in `FORA_DO_ESCOPO_S1` below — never silently neither.
MANUAL_APENAS: frozenset[str] = frozenset(
    {
        # 🔴 `negociacao_valor` DROPPED (S2 contract §B/§F): `valor_negociado`
        # is now machine-sourced off `guia_itbi` / `proposta_financiamento` /
        # `contrato_financiamento` (the three new `atendimento`-domain
        # `Fonte`s above) — H2: no source is authoritative, so a disagreement
        # is a conflict, never a silent overwrite, but the field IS
        # FONTES-covered now. `financiamento` is DROPPED wholesale too:
        # `fgts` / `numero_proposta` / `agente_financeiro` / `situacao` are
        # ALL machine-sourced now (S2b's `ENTIDADE_FINANCIAMENTO` REGISTRO
        # entries resolve via `proveniencia.linhagem.CANONICOS_REGISTRO` ∩
        # `Fonte.campos` — `situacao` via the `quadro_encontrado` field on
        # `contrato_financiamento`'s own `Fonte`, never a bare-string
        # placeholder here). `negociacao_parcelas`/`negociacao_favorecidos`
        # below are legacy documentation labels that never matched a real
        # `REGISTRO` field name (S2b's actual field names are `parcela:valor`
        # / `favorecido:dados`, both FONTES-covered — see the same
        # `CANONICOS_REGISTRO` overlay); kept here as inert historical
        # markers rather than removed mid-slice.
        "negociacao_parcelas", "negociacao_favorecidos",
        "negociacao_termos", "confissao", "permuta_termos", "posse",
        "intermediarios_qualificacao", "intermediarios_comissao",
        "org_dados_cadastrais", "org_imobiliarias", "testemunhas", "parte_email",
        "assinatura_data", "contrato_modelo", "matricula_atos_selecionados",
        "permuta_ativo_endereco",
        # 🔴 `certidao_pj_situacao_cadastral` DROPPED (P0c contract §C1): a
        # company's situação cadastral is now machine-sourced off the Cartão
        # CNPJ (`Fonte("cartao_cnpj", ...)` above), not manual-only.
        "parte_papel_no_card", "politica_constantes",
    }
)

#: `(entidade, campo)` pairs from `contrato_gerador.validacao_extracao.
#: REGISTRO` whose extractor lives OUTSIDE this slice's file scope
#: (`matriculas/preenchimento_service.py`, `matriculas/titulo_service.py`,
#: `certidoes/service.py`, `matricula_ato_detalhes.py` — none of which S1
#: touches). `("imovel_documento", "certidao")` is NOT here: it IS covered,
#: by the four `dominio == "imovel"` `Fonte`s' `estrutura_extraivel` leg
#: (`imovel_hub.documentos_service.extrair_estrutura`), which this slice
#: does touch. Each of the pairs below is REAL, machine-sourced data per
#: `CONTRACT-FIELD-PROVENANCE-MAP.md` §0a (not manual-only) — naming them
#: here, rather than leaving them uncovered, is what keeps `test_fontes.py`'s
#: REGISTRO sweep from reading a real gap as a silent pass. A future slice
#: (S2 imóvel / S3 certidões) shrinks this set by adding real `Fonte`
#: entries and moving the pair out.
FORA_DO_ESCOPO_S1: frozenset[tuple[str, str]] = frozenset(
    {
        ("imovel", "numero_registro_imoveis"),
        ("imovel", "prefeitura_cadastro_imobiliario"),
        ("imovel", "situacao_onus"),
        ("imovel", "titulo_aquisitivo_texto"),
        ("imovel", "onus_credor"),
        ("imovel", "titulo_aquisitivo"),
        ("imovel", "onus_fonte"),
        ("certidao", "certidao"),
        ("ato_detalhe", "ultima_transferencia"),
        # P0c contract §C1/§E — `("empresa", "dados")` is S2b's GROUP-level
        # `validacao_extracao.REGISTRO` entry for the whole `empresas` D1
        # provenance quintet (`dados_origem/_documento_id/_em/_confirmado_
        # por/_confirmado_em`). `linhagem.CANONICOS_REGISTRO`'s auto-derived
        # translation (`_canonicos_do_registro`) only walks `vx.CAMPOS_
        # CLIENTE` + `vx.CAMPOS_IMOVEL`'s `numero_matricula` special case —
        # extending it for a THIRD entity is a `linhagem.py`/`validacao_
        # extracao.py` change (S2b's files, not this slice's), so this is
        # named here rather than left silently uncovered. The `Fonte`
        # ("cartao_cnpj", dominio="empresa", ...) above DOES claim the real
        # per-field canonical names (`razao_social`, `situacao_cadastral`,
        # ...) — only the GROUP pseudo-field `"dados"` itself has no direct
        # translation entry.
        ("empresa", "dados"),
    }
)


# ─── The document BOX of every tipo (owner rule 2026-12-16) ──────────────
#
# Every document type has exactly ONE owner box, and a negotiation reads from
# the boxes: what is personal and individual lives on the PERSON (re-used by
# every negotiation of that person), what is about the property lives on the
# IMÓVEL, and only what exists because of THIS deal lives on the NEGOCIAÇÃO.
# A company (PJ) is its own person record (`empresas`), hence its own box.
# The box decides where a document is STORED, whichever screen it came from;
# the screen is provenance. This extends `FONTES` (its `dominio` is the box of
# every extractable tipo) to the archive-only tipos, so the catalog is ONE.
# `noctus.sw.documentos_para_caixa` moves legacy rows into the right box.

Caixa = Literal["pessoa", "empresa", "imovel", "negociacao"]

#: `Fonte.dominio` -> the box it lives in. `certidao` is a person's certidão.
CAIXA_DO_DOMINIO: dict[str, Caixa] = {
    "cliente": "pessoa",
    "certidao": "pessoa",
    "empresa": "empresa",
    "imovel": "imovel",
    "atendimento": "negociacao",
}

#: The tipos no `Fonte` describes (stored, never extracted) and their box.
_CAIXA_SEM_FONTE: dict[str, Caixa] = {
    # The person's own papers, filed until 2026-12 on the deal's financing tab.
    "escritura_pacto": "pessoa",
    "registro_pacto": "pessoa",
    "comprovante_residencia": "pessoa",
    "imposto_renda_com_recibo": "pessoa",
    "carteira_trabalho": "pessoa",
    "extratos_fgts": "pessoa",
    "comprovante_residencia_1ano": "pessoa",
    # The WhatsApp intake's holding type: the file is the sender's until typed.
    "a_classificar": "pessoa",
    # The person card's catch-all (`cliente_documento_tipos`, migration 057).
    "outro": "pessoa",
    # Paid ITBI: a tax of THIS transfer.
    "comprovante_itbi": "negociacao",
    # Person-card tipos that belong elsewhere (migration 057); still stored on
    # the person until `documentos_para_caixa` can name their deal / imóvel.
    "contrato": "negociacao",
    "proposta": "negociacao",
    "comprovante_pagamento": "negociacao",
    "foto_imovel": "imovel",
    "planta_imovel": "imovel",
    # The company's own papers (owner 2026-12-16: the EMPRESA is its own entity with sócios, documents and numbers).
    # Only `cartao_cnpj` has a store today (`empresa_documentos`, migration 167); the rest are refused by the seam
    # ("caixa empresa ainda não disponível") until the empresa entity work (feat/sw-participantes-conjuges-empresas)
    # lands its document types -- never parked on the person or the deal by guess.
    "contrato_social": "empresa",
    "alteracao_contratual": "empresa",
    # The names the empresa entity work gives its store (`empresa_documentos.tipo_documento`, its migration 434):
    # one vocabulary, never a second list of company papers.
    "certidao_empresa": "empresa",
    "procuracao_empresa": "empresa",
    "ata_eleicao_administrador": "empresa",
    # The sale checklist's coarse tipos (migration 438): one row of it takes "RG e CPF, CNH ou CIN" or "certidão de
    # nascimento ou de casamento", so the file is filed under what the team SAID it is; the precise tipo is never
    # guessed from a file name.
    "documento_identidade": "pessoa",
    "certidao_estado_civil": "pessoa",
    "comprovante_renda": "pessoa",
    # The person's certidões uploaded by hand on the checklist, under the registry's own names.
    "cnd_federal": "pessoa",
    "trf3_sp": "pessoa",
    "trf3": "pessoa",
    "trt2_digital": "pessoa",
    "trt2_fisico": "pessoa",
    "cnd_trabalhista_tst": "pessoa",
    "tjsp_esaj": "pessoa",
    "tjsp_eproc": "pessoa",
    "cenprot": "pessoa",
    "certidao_unica_sp": "pessoa",
}

CAIXA_DO_TIPO: dict[str, Caixa] = {
    **{f.tipo_documento: CAIXA_DO_DOMINIO[f.dominio] for f in FONTES_REGISTRO},
    **_CAIXA_SEM_FONTE,
}


class TipoSemCaixa(ValueError):
    """A tipo the catalog does not classify: never stored anywhere by guess."""


def caixa_do_tipo(tipo_documento: str) -> Caixa:
    """The box `tipo_documento` is stored in. Raises `TipoSemCaixa` for an
    unclassified tipo (a new tipo is classified HERE first)."""
    try:
        return CAIXA_DO_TIPO[tipo_documento]
    except KeyError:
        raise TipoSemCaixa(
            f"tipo_documento {tipo_documento!r} não tem caixa no catálogo "
            "(app/modules/card_hub/proveniencia/fontes.py::CAIXA_DO_TIPO)"
        ) from None


# ─── The checklist's rows -> the tipo of the box (owner 2026-12-18) ───────
#
# "Fica na negociação só o que for da negociação em si." One explicit entry per
# row of the lead / sale checklist (`processos.documentos_etapas`), `None` = the
# file is born of THIS deal and stays on it. WHO the person of a row is comes
# from the row's `parte` + the sale's envolvidos (`processos.caixas`). A row
# missing here fails `test_documentos_nas_caixas_catalogo`.

TIPO_DO_CHECKLIST: dict[str, str | None] = {
    **{f"identidade_{p}": "documento_identidade" for p in ("comprador", "vendedor", "conjuge_comprador", "conjuge_vendedor")},
    "cpf_comprador": "cpf",
    **{f"certidao_estado_civil_{p}": "certidao_estado_civil" for p in ("comprador", "vendedor")},
    **{f"pacto_antenupcial_{p}": "pacto_antenupcial" for p in ("comprador", "vendedor")},
    **{f"comprovante_endereco_{p}": "comprovante_endereco" for p in ("comprador", "vendedor")},
    "ficha_banco_comprador": "ficha_cadastral",
    "comprovante_renda_comprador": "comprovante_renda",
    # the financing-with-the-agency papers of the buyer (owner + Marina 2026-12-21)
    "holerites_comprador": "comprovante_renda",
    "extrato_bancario_comprador": "comprovante_renda",
    "imposto_renda_comprador": "imposto_renda_com_recibo",
    "carteira_trabalho_comprador": "carteira_trabalho",
    "comprovante_endereco_12m_comprador": "comprovante_residencia_1ano",
    # a swap: the buyer sells too, so the buyer's certidões go to the buyer's box
    "serasa_crednet_comprador": "serasa_crednet",
    **{f"certidao_{t}_comprador": t for t in ("cnd_federal", "trf3_sp", "trf3", "trt2_digital", "trt2_fisico", "cnd_trabalhista_tst",
                                              "tjsp_esaj", "tjsp_eproc", "cenprot", "certidao_unica_sp")},
    "extrato_fgts_comprador": "extratos_fgts",
    "serasa_crednet": "serasa_crednet",
    "certidao_serasa": "serasa_crednet",
    "serasa": "serasa_crednet",
    **{f"certidao_{t}": t for t in ("cnd_federal", "trf3_sp", "trf3", "trt2_digital", "trt2_fisico", "cnd_trabalhista_tst",
                                    "tjsp_esaj", "tjsp_eproc", "cenprot", "certidao_unica_sp")},
    "matricula": "matricula",
    "iptu": "guia_iptu",
    "cnd_iptu": "cnd_iptu",
    "cnd_condominio": "cnd_condominio",
    "planta": "planta_imovel",
    "cartao_cnpj": "cartao_cnpj",
    "fgts_regularidade": "certidao_empresa",
    "certidao_fgts_regularidade": "certidao_empresa",
    # Born of the deal: stay in `processo_documentos`.
    "comprovante_sinal": None,
    "contrato_banco": None,
    "guia_itbi": None,
    "comprovante_itbi": None,
    "escritura_digitalizada": None,
    "comprovante_pagamento": None,
    "aditivo_contrato": None,
    # a swap: the property given in exchange is not the advertised one (its box is unknown) and its ITBI is the deal's
    **{k: None for k in ("matricula_permuta", "iptu_permuta", "cnd_iptu_permuta", "cnd_condominio_permuta", "guia_itbi_permuta", "comprovante_itbi_permuta")},
}

#: The certidão of a side that is a company, filed on the company under its one coarse tipo.
CERTIDAO_DA_EMPRESA = "certidao_empresa"

#: Uploads that name no checklist row (the older coarse `processo_documentos.tipo`), by (tipo, side of a person): the
#: person's catch-all. Every other pair (contrato, a paper of the venda or the imóvel with no name) stays on the sale.
TIPO_SEM_CATEGORIA: dict[tuple[str, str], str] = {
    (tipo, parte): "outro"
    for tipo in ("pessoal", "certidao")
    for parte in ("comprador", "vendedor", "conjuge_comprador", "conjuge_vendedor")
}


def tipos_da_caixa(caixa: Caixa) -> frozenset[str]:
    return frozenset(t for t, c in CAIXA_DO_TIPO.items() if c == caixa)
