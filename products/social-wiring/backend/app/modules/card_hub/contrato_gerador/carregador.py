"""Read `DadosContrato` through the EXISTING services — no duplicated queries.

| Data                          | Service                                              |
|-------------------------------|------------------------------------------------------|
| contract row (404 contract)   | `contratos_service.exigir_contrato`                  |
| titular + partes by lado      | `services.ensure_cliente`, `compradores_service.listar` |
| qualificação gate per person  | `documento_checklist_service.completude_contratual`  |
| certidões per parte           | `certidoes.service.certidoes_por_parte`              |
| certidões do titular (116)    | `certidoes.service.certidoes_por_cliente`            |
| negociação / parcelas / termos| `negociacao_service.obter`, `negociacao_estruturada_service.obter_estruturada` |
| financiamento                 | `financiamento_service.obter`                        |
| imóvel address                | `imovel_hub.busca_service.enriquecer`                |
| imóvel matrícula/ônus/título  | `imovel_hub.dados_service.obter`                     |
| imóvel certidões (118)        | `imovel_hub.documentos_service.certidoes`            |
| última transferência (115/152)| `matriculas.titulo_service.antigos_proprietarios`    |
| matrícula literal text        | `matriculas.estrutura_service.obter_selecao` (logs the text read) |
| ônus source acts (kind/nº)    | `matriculas.estrutura_service.listar_atos` (logs the text read)   |
| permuta ativos (114)          | `permuta_ativos` rows via `table_reads.in_batched_rows` |
| org cadastral (ops, org-wide) | `settings_router.get_dados_imobiliaria`                            |
| signing company (identity)    | `imobiliarias_service.resolver` (215)                              |
| testemunhas SELECIONADAS (168)| `contrato_testemunhas_service.listar` (never the whole registry)  |

Services are called DIRECTLY (Python), never over HTTP — one request, one
transaction-shaped read, and no self-call that would need a token.

🔴 LGPD: the matrícula reads append a `text_view` access row, and the
última-compra-e-venda read a `detalhes_view` row, for the requesting user —
the generator reads the CPF-bearing transcription and its typed details on
their behalf, exactly as the selection panel does.

🔴 THIS MODULE NEVER FORMATS AND NEVER INVENTS. It carries values across
(coercing only types: ISO string -> `date`, numeric string -> `Decimal`).
Wording belongs to `frases`/`contexto`; a value nobody entered stays None so
`derivacao` can NAME it. That is why there is no `or ""` anywhere below.
"""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Any, Iterable, Optional
from uuid import UUID

from noctusai_lib.integrations.documents.formatting import ranges_from_json

from app.modules.card_hub import antigos_proprietarios_service as antigos_svc
from app.modules.card_hub import certidoes_exigencias_service as exig_svc
from app.modules.card_hub import compradores_service as compradores_svc
from app.modules.card_hub import contratos_service as contratos_svc
from app.modules.card_hub import documento_checklist_service as checklist_svc
from app.modules.card_hub import identidade_extracao_service as identidade_svc
from app.modules.card_hub import financiamento_service
from app.modules.card_hub import negociacao_estruturada_service as estruturada_svc
from app.modules.card_hub import negociacao_service
from app.modules.card_hub import rg_matricula_service as rg_matricula
from app.modules.card_hub import services as svc
from app.modules.card_hub.contrato_gerador import certidao_pcen, derivacao
from app.modules.card_hub.contrato_gerador.dados import (
    AtoCitado,
    Certidao,
    CertidaoImovel,
    ClausulaExtra,
    DadosContrato,
    DivisaoFavorecido,
    Empresa,
    Endereco,
    Favorecido,
    Financiamento,
    Imobiliaria,
    Imovel,
    Intermediario,
    MODO_ACRESCENTAR,
    Matricula,
    PactoAntenupcial,
    Parcela,
    ParteJuridica,
    ParticipacaoNaoConfirmada,
    PermutaImovel,
    Pessoa,
    TitularMatricula,
    Termos,
    Testemunha,
    anuentes,
    signatarios,
)
from app.modules.certidoes import service as certidoes_svc
from app.modules.certidoes.pedido_estado import e_tipo_com_pedido
from app.modules.imovel_hub import busca_service, dados_service
from app.modules.imovel_hub import documentos_service as imovel_docs_svc
from app.modules.imovel_hub import vinculo_legal
from app.modules.matriculas import estrutura_service, titulo_service
from app.services import imobiliarias_service as imobiliarias_svc
from app.services import table_reads

#: `permuta_ativos`' own address snapshot (migration 101) — bare column names,
#: same spelling the `imoveis` mirror uses, so ONE `_endereco` call reads either.
_CAMPOS_ENDERECO = ("logradouro", "numero", "complemento", "bairro", "cidade", "uf", "cep")


def _data(valor: Any) -> Optional[date]:
    if not valor:
        return None
    return date.fromisoformat(str(valor)[:10])


def _dec(valor: Any) -> Optional[Decimal]:
    if valor is None or valor == "":
        return None
    return Decimal(str(valor))


def _int(valor: Any) -> Optional[int]:
    if valor is None or valor == "":
        return None
    return int(valor)


def _especificacoes(valor: Any) -> Optional[tuple[str, ...]]:
    """Migration 308. The stored selection exactly as stored (the write path
    validated it) — NULL stays None (legacy mode); an empty array is kept as
    an empty selection, never read as "legacy"."""
    if valor is None:
        return None
    return tuple(str(v) for v in valor)


def _id(valor: Any) -> Optional[str]:
    return str(valor) if valor else None


def _endereco(fonte: dict, prefixo: str = "endereco_") -> Endereco:
    return Endereco(
        logradouro=fonte.get(f"{prefixo}logradouro"),
        numero=fonte.get(f"{prefixo}numero"),
        complemento=fonte.get(f"{prefixo}complemento"),
        bairro=fonte.get(f"{prefixo}bairro"),
        cidade=fonte.get(f"{prefixo}cidade"),
        uf=fonte.get(f"{prefixo}uf"),
        cep=fonte.get(f"{prefixo}cep"),
    )


def _consulta_tipo_documento(r: dict) -> Optional[str]:
    """'cpf' | 'cnpj' — the consulta kind a certidão result belongs to.

    🔴 Never a silent "cpf" default: a CNPJ consulta read as a CPF one puts a
    company's certidão under the PERSON's group (or hides the person's own
    gap behind it). The stored value wins; without one, the consulta's own
    document decides by its digit count (11 = CPF, 14 = CNPJ); anything else
    stays `None` and the gate names it (`derivacao._certidoes`)."""
    tipo = (r.get("consulta_tipo_documento") or "").strip().lower()
    if tipo:
        return tipo
    digitos = "".join(ch for ch in str(r.get("consulta_documento") or "") if ch.isdigit())
    if len(digitos) == 11:
        return "cpf"
    if len(digitos) == 14:
        return "cnpj"
    return None


def _certidoes_emitidas(rows: list[dict]) -> list[Certidao]:
    """`rows` as contract certidões, minus the rows that are only a REQUEST to
    the court (a TJSP pedido waiting for its PDF, or one that failed): a
    protocol is not a certidão, and must not hide the certidão on file."""
    return [
        _certidao(r) for r in rows
        if not (
            e_tipo_com_pedido(r.get("tipo")) and r.get("status") in ("na_fila", "processando", "erro")
            and not certidoes_svc.tem_evidencia(r)
        )
    ]


def _certidao(r: dict) -> Certidao:
    return Certidao(
        tipo=r["tipo"],
        resultado=r.get("resultado"),
        numero=r.get("numero"),
        emitida_em=_data(r.get("emitida_em")),
        validade_ate=_data(r.get("validade_ate")),
        consulta_tipo_documento=_consulta_tipo_documento(r),
        consulta_nome=r.get("consulta_nome"),
        consulta_documento=r.get("consulta_documento"),
        # Migration 116 — the CNPJ/CPF's registration state, denormalised onto
        # each resultado by `_resultados_das_consultas`.
        consulta_situacao_cadastral=r.get("consulta_situacao_cadastral"),
        consulta_data_situacao=_data(r.get("consulta_data_situacao")),
        resultado_id=_id(r.get("id")),
        segunda_via=certidao_pcen.e_segunda_via(r.get("api_response")),
        pcen_ciente_em=_id(r.get("pcen_ciente_em")),
        pcen_ciente_por=_id(r.get("pcen_ciente_por")),
        pcen_ciente_validade=_data(r.get("pcen_ciente_validade")),
    )


def _certidoes_da_empresa(client: Any, org_id: UUID, empresa_id: str) -> list[dict]:
    """Isolates the call into S2a's `certidoes.service.certidoes_por_empresa`
    (contract §E, migration 167) — mirrors `certidoes_por_cliente`'s per-
    entity shape (`app/modules/certidoes/service.py:2651-2676`). 🔴 S2b does
    NOT own `certidoes/service.py`: this ONE wrapper is the seam S2a
    integration wires. S1/S2a are merged into this worktree, so the call is
    real — `certidoes_por_empresa`'s row shape (`tipo`, `resultado`,
    `numero`, `emitida_em`, `validade_ate`, `consulta_tipo_documento`,
    `consulta_nome`, `consulta_documento`, `consulta_situacao_cadastral`,
    `consulta_data_situacao`) lines up exactly with `_certidao()` below."""
    return certidoes_svc.certidoes_por_empresa(client, org_id, empresa_id)


def _participacao_vale(row: dict) -> bool:
    """A participação a human stands behind: confirmed (`confirmado_em`), or
    typed by a human in the first place (`origem='manual'`). A machine
    (Crednet) participação nobody confirmed is NOT a fact about the seller —
    the Crednet lists every company a CPF ever appeared in (owner, 2026-10-13:
    "SPEDIREXPRESS" reached a contract this way). The card's Empresas section
    confirms or dismisses one (`card_hub.empresas_service.
    decidir_participacao`, migration 299); a dismissed one never counts."""
    if row.get("descartado_em"):
        return False
    return bool(row.get("confirmado_em")) or row.get("origem") == "manual"


def _aguarda_decisao(row: dict) -> bool:
    """[Migration 299] A machine-read participação nobody has confirmed NOR
    dismissed — the readiness gate names it (non-blocking) so the operator
    decides on the Empresas section instead of the company silently staying
    out of the contract."""
    return (
        row.get("origem") != "manual"
        and not row.get("confirmado_em")
        and not row.get("descartado_em")
    )


def _empresas(
    client: Any,
    org_id: UUID,
    certificando_ids: Iterable[str],
    pessoas_por_id: dict[str, Pessoa],
    *,
    empresas_parte: Iterable[str] = (),
    cnpjs_parte: Iterable[str] = (),
) -> tuple[list[Empresa], list[ParticipacaoNaoConfirmada]]:
    """[E1/E3/E4/E6] The DISTINCT companies (migration 167) a certificando
    holds a Crednet participação in — `cliente_empresa_participacoes` ->
    `empresas`, read directly off the tables (contract §A) rather than
    through S2a's `empresas_service` (not this loader's to own, and not
    guaranteed to exist yet), so this keeps working before that slice
    integrates. `pessoas_por_id` resolves each participação's owner to the
    already-loaded vendedor/comprador `Pessoa` — a cônjuge holding a
    participação who is not otherwise a card party has no `Pessoa` here and
    is excluded from `owners`, but NEVER silently: `derivacao._conjuges_
    sem_pessoa`/`conferir_conjuges_ausentes` (E3) name it as a `faltando`
    off `d.vendedores`/`d.compradores` alone, independent of whether this
    loader ever reaches their empresa at all (S2a's `/empresas` endpoint,
    which loads every parte including bare cônjuges, is the fuller
    picture).

    🔴 Only a participação a human stands behind (`_participacao_vale`), or
    a company that is itself a contract party — a PJ parte
    (`empresas_parte`, `atendimento_partes.empresa_id`) or a PJ
    intermediário (`cnpjs_parte`, digits). An unconfirmed Crednet
    participação never enters the contract, nor therefore its legal-review
    list (`validacao_extracao.coletar` reads `dados.empresas`). It is
    returned instead in the second list (migration 299) — undecided
    participações of a company NOT already in the contract — for the
    gate's non-blocking `EMPRESA_CREDNET_NAO_CONFIRMADA` aviso."""
    ids = sorted({str(i) for i in certificando_ids if i})
    if not ids:
        return [], []
    participacoes = table_reads.in_batched_rows(
        client, "cliente_empresa_participacoes", org_id, "cliente_id", ids
    )
    if not participacoes:
        return [], []
    por_empresa: dict[str, list[dict]] = {}
    for row in participacoes:
        por_empresa.setdefault(str(row["empresa_id"]), []).append(row)
    linhas_empresa = _rows_por_id_generico(client, org_id, "empresas", list(por_empresa))
    partes = {str(e) for e in empresas_parte if e}
    cnpjs = {re.sub(r"\D", "", str(c)) for c in cnpjs_parte if c}
    saida: list[Empresa] = []
    nao_confirmadas: list[ParticipacaoNaoConfirmada] = []
    for empresa_id, participantes in por_empresa.items():
        row = linhas_empresa.get(empresa_id)
        if row is None:
            continue
        e_parte = empresa_id in partes or re.sub(r"\D", "", row.get("cnpj") or "") in cnpjs
        donos = [
            pessoas_por_id[str(r["cliente_id"])]
            for r in participantes
            if str(r["cliente_id"]) in pessoas_por_id and (e_parte or _participacao_vale(r))
        ]
        if not donos:
            nao_confirmadas.extend(
                ParticipacaoNaoConfirmada(
                    empresa_id=empresa_id,
                    cnpj=row.get("cnpj") or "",
                    cliente_id=str(r["cliente_id"]),
                    razao_social=row.get("razao_social"),
                    situacao_cadastral=row.get("situacao_cadastral"),
                    data_situacao_cadastral=_data(row.get("data_situacao_cadastral")),
                )
                for r in participantes
                if str(r["cliente_id"]) in pessoas_por_id and _aguarda_decisao(r)
            )
            continue
        saida.append(
            Empresa(
                id=empresa_id,
                cnpj=row.get("cnpj") or "",
                razao_social=row.get("razao_social"),
                situacao_cadastral=row.get("situacao_cadastral"),
                data_situacao_cadastral=_data(row.get("data_situacao_cadastral")),
                dados_origem=row.get("dados_origem"),
                dados_confirmado_em=_data(row.get("dados_confirmado_em")),
                owners=donos,
                certidoes=_certidoes_emitidas(_certidoes_da_empresa(client, org_id, empresa_id)),
            )
        )
    nao_confirmadas.sort(key=lambda p: (p.cliente_id, p.cnpj, p.empresa_id))
    return saida, nao_confirmadas


#: `cliente_documentos.tipo_documento` of the Serasa Crednet report — the
#: document `cliente_empresa_participacoes` (the `_empresas` source) is
#: read from.
TIPO_DOCUMENTO_CREDNET = "serasa_crednet"


def _clientes_com_crednet(client: Any, org_id: UUID, cliente_ids: Iterable[str]) -> tuple[str, ...]:
    """[P5 F7] Which of `cliente_ids` have a Serasa Crednet READ on file
    (status `ok`, not deleted) — sorted, so the context snapshot hash stays
    deterministic. A `sem_dados`/`erro` reading verified nothing."""
    ids = sorted({str(i) for i in cliente_ids if i})
    if not ids:
        return ()
    linhas = table_reads.in_batched_rows(
        client, "cliente_documentos", org_id, "cliente_id", ids,
        select="id, cliente_id, tipo_documento, extracao_status, deleted_at",
    )
    return tuple(sorted({
        str(r["cliente_id"])
        for r in linhas
        if r.get("tipo_documento") == TIPO_DOCUMENTO_CREDNET
        and r.get("extracao_status") == "ok"
        and not r.get("deleted_at")
    }))


def _rows_por_id_generico(client: Any, org_id: UUID, tabela: str, ids: list[str]) -> dict[str, dict]:
    return {
        str(r["id"]): r
        for r in table_reads.in_batched_rows(client, tabela, org_id, "id", ids)
    }


def _pacto(row: dict) -> Optional[PactoAntenupcial]:
    """[Migration 193] The pacto antenupcial columns as read — `None` when
    none is filled (the gate decides whether the regime needs one)."""
    pacto = PactoAntenupcial(
        data=_data(row.get("pacto_antenupcial_data")),
        tabelionato=row.get("pacto_antenupcial_tabelionato"),
        livro=row.get("pacto_antenupcial_livro"),
        folha=row.get("pacto_antenupcial_folha"),
    )
    return None if pacto.vazio() else pacto


_CAMPOS_IDENTIDADE = ("cpf", "rg", "rg_orgao_expedidor")


def identidade_nao_verificada(client: Any, org_id: UUID, row: dict) -> list[str]:
    """[Security M1] The identity fields of this cliente that came from a document the lead sent over WhatsApp
    (`cliente_documentos.origem_entrada='whatsapp'`, the row `<campo>_documento_id` points at) and that no human has
    confirmed (`<campo>_confirmado_por/_em` empty). Defensive on the flag that marks such an extraction `verificado=false`
    (a column on the document row or `<campo>_verificado` on the cliente, when present): an explicit False counts as
    unverified, an explicit True as verified, an absent flag falls back to the origin."""
    pendentes: dict[str, str] = {}
    for campo in _CAMPOS_IDENTIDADE:
        doc_id = row.get(f"{campo}_documento_id")
        if not doc_id or not row.get(campo):
            continue
        if row.get(f"{campo}_confirmado_por") or row.get(f"{campo}_confirmado_em"):
            continue
        if row.get(f"{campo}_verificado") is True:
            continue
        pendentes[campo] = str(doc_id)
    if not pendentes:
        return []
    docs = _rows_por_id_generico(client, org_id, "cliente_documentos", sorted(set(pendentes.values())))
    saida: list[str] = []
    for campo, doc_id in pendentes.items():
        doc = docs.get(doc_id) or {}
        flag = doc.get("verificado")
        if row.get(f"{campo}_verificado") is False or flag is False or (flag is not True and doc.get("origem_entrada") == "whatsapp"):
            saida.append(campo)
    return saida


def _pessoa(
    client: Any,
    org_id: UUID,
    cliente_id: str,
    lado: str,
    papel: str,
    parte_id: Optional[str],
    representa_parte_id: Optional[str] = None,
) -> Pessoa:
    row = svc.ensure_cliente(client, org_id, UUID(cliente_id))
    # A CNH-only RG (no check digit) completes itself from the matrícula's
    # averbação — the contract must print the full number (rg_matricula_service).
    row = rg_matricula.completar(client, org_id, UUID(cliente_id), row) or row
    # Machine values whose source document was removed are not printed
    # (`completude` below withholds them the same way -> a falta).
    row = identidade_svc.sanear_proveniencia(client, org_id, UUID(cliente_id), row) or row
    completude = checklist_svc.completude_contratual(client, org_id, UUID(cliente_id))
    # Migration 116 closed spec §6.1 #18. A parte's certidões stay DEAL-scoped
    # (`atendimento_parte_id`); the TITULAR has no parte row at all, and
    # `certidoes_por_cliente` is what 116 added to reach them.
    brutas = (
        certidoes_svc.certidoes_por_parte(client, org_id, parte_id)
        if parte_id
        else certidoes_svc.certidoes_por_cliente(client, org_id, cliente_id)
    )
    # Migration 117 — the document's OWN emission date, not its upload date.
    certidao_ec = completude.get("certidao_estado_civil") or {}
    return Pessoa(
        cliente_id=cliente_id,
        lado=lado,
        papel=papel,
        parte_id=parte_id,
        nome=row.get("nome_oficial"),
        nome_cadastro=row.get("nome"),
        nacionalidade=row.get("nacionalidade"),
        genero=row.get("genero"),
        # The canonical token (legacy "Casado(a)" mapped) — completude's reading.
        estado_civil=completude.get("estado_civil"),
        # Migration 198.
        convive_uniao_estavel=bool(row.get("convive_uniao_estavel")),
        regime_bens=row.get("regime_bens"),
        profissao=row.get("profissao"),
        profissao_origem=row.get("profissao_origem"),
        cpf=row.get("cpf"),
        rg=row.get("rg"),
        rg_orgao=row.get("rg_orgao_expedidor"),
        email=row.get("email"),
        endereco=_endereco(row),
        conjuge_cliente_id=_id(row.get("conjuge_cliente_id")),
        data_casamento=_data(row.get("data_casamento")),
        certidao_estado_civil_emitida_em=_data(certidao_ec.get("emitida_em")),
        faltando_qualificacao=list(completude.get("faltando") or []),
        avisos_qualificacao=list(completude.get("avisos") or []),
        certidoes=_certidoes_emitidas(brutas),
        # Migration 193.
        identidade_tipo=row.get("identidade_tipo"),
        pacto=_pacto(row),
        representa_parte_id=representa_parte_id,
        identidade_nao_verificada=identidade_nao_verificada(client, org_id, row),
    )


def _antigos_dispensados(client: Any, org_id: UUID, atendimento_id: UUID) -> bool:
    """Migration 203 — has an admin dispensed the previous owners for THIS
    deal? The stamp itself is the flag (`antigos_dispensados_em`)."""
    return antigos_svc.esta_dispensado(client, org_id, str(atendimento_id))


def _partes_juridicas(client: Any, org_id: UUID, atendimento_id: UUID) -> list[ParteJuridica]:
    """[Migration 179 + 193] The company parties, each with its contract
    qualification (NIRE, sede — deal-scoped on the party row) and its OWN
    CNPJ certidões (`certidoes_por_empresa`, the same per-entity read
    `_empresas` uses)."""
    from app.modules.card_hub import partes_service

    saida: list[ParteJuridica] = []
    for pj in partes_service.partes_pj(client, org_id, str(atendimento_id)):
        sede = pj.get("sede") or {}
        saida.append(
            ParteJuridica(
                parte_id=pj["parte_id"],
                empresa_id=pj["empresa_id"],
                lado=pj["lado"],
                papel=pj["papel"],
                razao_social=pj.get("nome") or None,
                cnpj=pj.get("cnpj"),
                nire=pj.get("nire"),
                sede=_endereco(sede, prefixo=""),
                situacao_cadastral=pj.get("situacao_cadastral"),
                certidoes=_certidoes_emitidas(
                    _certidoes_da_empresa(client, org_id, pj["empresa_id"])
                ),
            )
        )
    return saida


def _endereco_manual(catalogo: dict, dados: dict) -> Endereco:
    """The imóvel's address for the contract — THE property table (owner
    rule, 2026-09-23): a manual override (migration 149, widened by 159)
    wins PER-FIELD over the CRM/Vista mirror for all 7 `Endereco` fields.
    149 shipped only the 4 `derivacao._imovel` gates the contract on
    (logradouro/número/cidade/UF); 159 extends the same per-field-override
    shape to complemento/bairro/CEP, so a condo UNIT's own address (e.g.
    "Alameda Alemanha, 535") can win over the mirror's GATE address (e.g.
    "Itália, 343, compl. 535") when Vista mirrors only the building's
    entrance. This product has no write-back to Vista (see `dados_service.
    CAMPOS_ENDERECO_MANUAL`'s docstring), so the override is the only
    correction path."""
    base = _endereco(catalogo, prefixo="")
    return Endereco(
        logradouro=dados.get("endereco_manual_logradouro") or base.logradouro,
        numero=dados.get("endereco_manual_numero") or base.numero,
        complemento=dados.get("endereco_manual_complemento") or base.complemento,
        bairro=dados.get("endereco_manual_bairro") or base.bairro,
        cidade=dados.get("endereco_manual_cidade") or base.cidade,
        uf=dados.get("endereco_manual_uf") or base.uf,
        cep=dados.get("endereco_manual_cep") or base.cep,
    )


def _empreendimento(catalogo: dict, dados: dict) -> Optional[str]:
    """The development/condomínio name `titulo_curto` prefixes onto the
    address. Precedence (migration 300, over 158):

    1. the ATTACHED condomínio's `nome` (`imovel_dados.condominio_id` ->
       `condominios`, the owner-validated master list) — the typed answer;
    2. the operator-authored free text (`imovel_dados.empreendimento_manual`,
       158) — the pre-300 override, still honoured for an unlinked imóvel;
    3. the CRM/Vista mirror's own `empreendimento`.

    A casa de rua has no condomínio to name, but 2/3 still apply (a street
    house inside a named loteamento keeps its CRM name). A manually
    registered imóvel (migration 149) has NO mirror row at all, so without
    the override `catalogo` is `{}` and this is unconditionally `None` —
    exactly the gap this migration closes. `titulo_curto` itself
    (`contexto.py`) is unchanged: it already prints `empreendimento` when
    present and falls through to the address alone when it is not."""
    vinculado = (dados.get("condominio") or {}).get("nome")
    return vinculado or dados.get("empreendimento_manual") or catalogo.get("empreendimento")


def _condominio_resposta(dados: dict) -> Optional[str]:
    """Migration 300 — "vinculado" | "casa_de_rua" | None (see `dados.Imovel`)."""
    if dados.get("condominio_id"):
        return "vinculado"
    if dados.get("casa_de_rua"):
        return "casa_de_rua"
    return None


def _em_condominio(dados: dict) -> Optional[bool]:
    """Migration 300 — the derived answer when the link answers it; the
    legacy 202 column (`em_condominio_legado`, read-only) otherwise, so an
    in-flight deal an operator once marked "em condomínio" keeps its wording."""
    if _condominio_resposta(dados) is not None:
        return dados.get("em_condominio")
    return dados.get("em_condominio_legado")


def _descricao_imovel_manual(client: Any, org_id: UUID, codigo: Optional[str]) -> Optional[str]:
    """Migration 306 — the operator-typed IMÓVEL: description, or `None`.
    When set it WINS over the matrícula's derived `descricao_imovel` block
    (the human's text is never replaced by a re-read); read through the
    manual<->Vista link like every other property-level field."""
    if not codigo:
        return None
    linha = vinculo_legal.linha_efetiva(client, org_id, codigo) or {}
    return (linha.get("descricao_imovel_texto") or "").strip() or None


def _imovel(client: Any, org_id: UUID, codigo: str, usuario_id: Optional[Any]) -> Imovel:
    canonico = busca_service.canonical(codigo)
    catalogo = busca_service.enriquecer(client, org_id, [codigo]).get(canonico) or {}
    dados = dados_service.obter(client, org_id, codigo)

    atos: list[AtoCitado] = []
    fonte_onus = dados.get("onus_fonte")
    if fonte_onus and fonte_onus.get("atos"):
        extracao = estrutura_service.listar_atos(
            client, org_id, UUID(str(fonte_onus["extracao_id"])), usuario_id=usuario_id
        )
        por_id = {str(a["id"]): a for a in extracao["atos"]}
        for citado in fonte_onus["atos"]:
            ato = por_id.get(str(citado.get("ato_id")))
            if ato is not None:
                atos.append(AtoCitado(kind=ato["kind"], numero=ato.get("numero")))

    # Migration 115/152. Only `data_registro` + `transmitentes` + `sem_
    # registro` are read: the service's own `exige_certidoes` is computed
    # against TODAY, while the contract's [Q9] rule runs against the
    # ASSINATURA date — `derivacao` recomputes it there rather than
    # inheriting a differently-dated answer.
    antigos = titulo_service.antigos_proprietarios(client, org_id, codigo, usuario_id=usuario_id)
    ultima = antigos.get("ultima_transferencia") or {}
    # [F36/F38] Who owns it now, and — for a doação — who donated it.
    titularidade = titulo_service.titularidade_atual(client, org_id, codigo, usuario_id=usuario_id)

    fonte_titulo = dados.get("titulo_aquisitivo_fonte") or {}
    return Imovel(
        codigo=codigo,
        titulo=catalogo.get("titulo"),
        # Migration 158 — the authored override wins over the mirror; see
        # `_empreendimento`'s docstring for why a manually registered imóvel
        # needs this at all.
        empreendimento=_empreendimento(catalogo, dados),
        # Migration 300 (over 202) — derived from the typed link, legacy
        # flag as the fallback; see `_em_condominio`.
        em_condominio=_em_condominio(dados),
        condominio_resposta=_condominio_resposta(dados),
        endereco=_endereco_manual(catalogo, dados),
        # Migration 093 — the CRM/Vista mirror's own m², used only by the
        # `derivacao` coherence check (never printed) — see `dados.Imovel
        # .area_total`'s docstring.
        area_total=_dec(catalogo.get("area_total")),
        numero_matricula=dados.get("numero_matricula"),
        numero_registro_imoveis=dados.get("numero_registro_imoveis"),
        inscricao_municipal=dados.get("prefeitura_cadastro_imobiliario"),
        situacao_onus=dados.get("situacao_onus"),
        onus_certidao_em=_data(dados.get("onus_certidao_em")),
        onus_fonte_atos=atos,
        titulo_aquisitivo_confirmado=bool(fonte_titulo.get("confirmado_em")),
        # Migration 115 — the operator's CONFIRMED wording, never the suggestion.
        titulo_aquisitivo_texto=dados.get("titulo_aquisitivo_texto"),
        onus_credor=dados.get("onus_credor"),
        # Migration 139 — the operator-confirmed OVERRIDE for the posse
        # clause's address (an escape hatch; `derivacao.resolver_endereco_
        # posse` derives from the matrícula when this is unset).
        endereco_registro_texto=dados.get("endereco_registro_texto"),
        ultima_transferencia_em=_data(ultima.get("data_registro")),
        ultima_transferencia_transmitentes=tuple(
            t["nome"] for t in antigos.get("transmitentes") or [] if t.get("nome")
        ),
        ultima_transferencia_sem_registro_confirmado=bool(antigos.get("sem_registro")),
        proprietarios_matricula=tuple(
            TitularMatricula(nome=t["nome"], documento=t.get("cpf_cnpj"))
            for t in titularidade["proprietarios"]
        ),
        titulo_natureza=titularidade["natureza"],
        transmitentes_titulo=tuple(
            TitularMatricula(nome=t["nome"], documento=t.get("cpf_cnpj"))
            for t in titularidade["transmitentes"]
        ),
        # Migration 118 — the imóvel's own CND / matrícula certidões.
        certidoes=tuple(
            CertidaoImovel(
                tipo=i["tipo"],
                numero=i.get("numero"),
                emitida_em=_data(i.get("emitida_em")),
                validade_ate=_data(i.get("validade_ate")),
                resultado=i.get("resultado"),
                inscricao_imobiliaria=i.get("inscricao_imobiliaria"),
                confirmado=bool(i.get("confirmado")),
                # Migration 199 — a visualização / a missing emission date is
                # named by the gate, never silently dropped.
                tipo_documento_matricula=i.get("tipo_documento_matricula"),
                emissao_motivo=i.get("emissao_motivo"),
                documento_id=str(i["documento_id"]) if i.get("documento_id") else None,
            )
            for i in imovel_docs_svc.certidoes(client, org_id, codigo)["items"]
        ),
    )


def _permuta_imoveis(
    client: Any,
    org_id: UUID,
    ativo_ids: Iterable[str],
    selecao: dict,
) -> list[PermutaImovel]:
    """One `PermutaImovel` per ativo the permuta parcela is paid with, in link
    order (migration 114), each carrying ITS OWN matrícula quote —
    `obter_selecao()['permutas']`, keyed by `permuta_ativo_id` (migration 115's
    `papel='permuta'`). That keying IS the per-imóvel act role: a contract
    swapping two matrículas quotes each under its own ativo."""
    ids = [str(a) for a in ativo_ids]
    if not ids:
        return []
    citacoes = {str(p["permuta_ativo_id"]): p for p in selecao.get("permutas") or []}
    ativos = {
        str(r["id"]): r
        for r in table_reads.in_batched_rows(client, "permuta_ativos", org_id, "id", ids)
    }

    saida: list[PermutaImovel] = []
    for ativo_id in ids:
        ativo = ativos.get(ativo_id) or {}
        citacao = citacoes.get(ativo_id) or {}
        codigo = ativo.get("imovel_codigo")
        imovel_dados: dict = {}
        catalogo: dict = {}
        if codigo:
            imovel_dados = dados_service.obter(client, org_id, codigo)
            catalogo = (
                busca_service.enriquecer(client, org_id, [codigo]).get(
                    busca_service.canonical(codigo)
                )
                or {}
            )
        # The catalog imóvel answers when it holds the field; otherwise the
        # ativo's own snapshot does. A permuta ativo is often NOT a catalog
        # listing (migration 101 carries its profile for exactly that case),
        # and a registered-but-empty mirror row must not blank the address.
        fonte_endereco = {
            **{campo: ativo.get(campo) for campo in _CAMPOS_ENDERECO},
            **{campo: catalogo[campo] for campo in _CAMPOS_ENDERECO if catalogo.get(campo)},
        }
        texto = (citacao.get("texto") or "").strip()
        # Migration 136 — the SAME narrowing the OBJETO clause gets
        # (`selecao["descricao_imovel"]`, computed by `_citacao` for every
        # group including permutas). `contexto.py` is where the "prefer
        # this, else fall back to `texto` above and log it" decision lives
        # — this module only carries the value across, never decides.
        descricao_imovel_texto = (
            # Migration 306 — the typed override wins (catalog ativos only).
            (imovel_dados.get("descricao_imovel_texto") or "").strip()
            or ((citacao.get("descricao_imovel") or {}).get("texto") or "").strip()
        )
        saida.append(
            PermutaImovel(
                permuta_ativo_id=ativo_id,
                descricao_matricula=texto or None,
                descricao_imovel_texto=descricao_imovel_texto or None,
                endereco=_endereco(fonte_endereco, prefixo=""),
                inscricao_municipal=imovel_dados.get("prefeitura_cadastro_imobiliario"),
                matricula_numero=imovel_dados.get("numero_matricula"),
                cartorio=imovel_dados.get("numero_registro_imoveis"),
                num_atos=len(citacao.get("atos") or []),
                extracao_removida=bool(citacao.get("extracao_removida")),
                # Migration 139 — same operator-confirmed OVERRIDE as
                # `Imovel.endereco_registro_texto`. Only reachable when this
                # ativo IS a catalog imóvel (`codigo` set, same guard the
                # rest of this row's `imovel_dados` reads already use); an
                # ativo with no catalog code has no `imovel_dados` row to
                # confirm an override in, so it always derives.
                endereco_registro_texto=imovel_dados.get("endereco_registro_texto"),
            )
        )
    return saida


def _termos(bruto: dict) -> Termos:
    """`atendimento_negociacao_termos` (114) as read. `ad_corpus` stays
    TRI-STATE: None = never answered (an aviso), False = answered "not ad
    corpus" (the expression is omitted) — collapsing them would silently turn
    an unanswered question into an answer."""
    return Termos(
        posse_prazo_dias=_int(bruto.get("posse_prazo_dias")),
        posse_marco=bruto.get("posse_marco"),
        posse_marco_parcela_id=_id(bruto.get("posse_marco_parcela_id")),
        posse_data=_data(bruto.get("posse_data")),
        permuta_posse_prazo_dias=_int(bruto.get("permuta_posse_prazo_dias")),
        permuta_posse_marco=bruto.get("permuta_posse_marco"),
        permuta_posse_marco_parcela_id=_id(bruto.get("permuta_posse_marco_parcela_id")),
        permuta_obrigacoes_entrega=bruto.get("permuta_obrigacoes_entrega"),
        itens_integrantes=bruto.get("itens_integrantes"),
        itens_integrantes_ausente_confirmado=bool(bruto.get("itens_integrantes_ausente_confirmado")),
        ad_corpus=bruto.get("ad_corpus"),
        sinal_primeira_parcela=bruto.get("sinal_primeira_parcela") is not False,
        obrigacoes_vendedor=bruto.get("obrigacoes_vendedor"),
        # Migration 299 — absent (un-migrated row / no termos yet) = 'onus'.
        obrigacoes_vendedor_local=bruto.get("obrigacoes_vendedor_local") or "onus",
        onus_quitacao=bruto.get("onus_quitacao"),
        onus_prazo_dias=_int(bruto.get("onus_prazo_dias")),
        # Migration 193.
        onus_baixa_protocolo_em=_data(bruto.get("onus_baixa_protocolo_em")),
        confissao_juros_am=_dec(bruto.get("confissao_juros_am")),
        confissao_garantia=bruto.get("confissao_garantia"),
        corretagem_contratantes=bruto.get("corretagem_contratantes"),
        corretagem_num_parcelas=_int(bruto.get("corretagem_num_parcelas")),
        # Migration 207.
        clausulas_extras=_clausulas_extras(bruto.get("clausulas_extras")),
        posse_multa_diaria=_dec(bruto.get("posse_multa_diaria")),
        # Migration 422.
        financiamento_prazo_marco=bruto.get("financiamento_prazo_marco"),
        financiamento_prazo_dias=_int(bruto.get("financiamento_prazo_dias")),
        financiamento_prazo_data=_data(bruto.get("financiamento_prazo_data")),
        escritura_prazo_marco=bruto.get("escritura_prazo_marco"),
        escritura_prazo_dias=_int(bruto.get("escritura_prazo_dias")),
        escritura_prazo_data=_data(bruto.get("escritura_prazo_data")),
    )


def _clausulas_extras(bruto: Any) -> dict[str, ClausulaExtra]:
    """`atendimento_negociacao_termos.clausulas_extras` (207) as read. Every
    key is kept — an unknown clause key or mode is the GATE's to name
    (`derivacao._clausulas_extras`), never silently dropped here."""
    if not isinstance(bruto, dict):
        return {}
    saida: dict[str, ClausulaExtra] = {}
    for chave, valor in bruto.items():
        if isinstance(valor, dict):
            saida[str(chave)] = ClausulaExtra(
                texto=str(valor.get("texto") or ""),
                modo=str(valor.get("modo") or MODO_ACRESCENTAR),
            )
        else:
            # Not the {texto, modo} shape: surfaced (modo "invalido" is outside
            # MODOS_CLAUSULA_EXTRA -> a bloqueio), never dropped.
            saida[str(chave)] = ClausulaExtra(texto=str(valor), modo="invalido")
    return saida


def _imobiliaria(client: Any, org_id: UUID, imobiliaria_id: Any) -> Imobiliaria:
    """[Migration 215] Identity from the contract's RESOLVED company
    (`imobiliarias_service.resolver` — the one rule shared with the GET route
    and readiness); the org-wide operational answers from `org_dados_cadastrais`.
    No resolved company => `id=None` and every identity field None."""
    # Imported here, not at module top: `settings_router` pulls in the whole
    # settings surface and card_hub must not import it at app assembly time.
    from app.routers import settings_router

    auth = (None, None, str(org_id))
    org = settings_router.get_dados_imobiliaria(auth, client)
    empresa, _origem = imobiliarias_svc.resolver(client, org_id, imobiliaria_id)
    empresa = empresa or {}
    return Imobiliaria(
        id=str(empresa["id"]) if empresa.get("id") else None,
        razao_social=empresa.get("razao_social"),
        nome_fantasia=empresa.get("nome_fantasia"),
        cnpj=empresa.get("cnpj"),
        creci_pj=empresa.get("creci_pj"),
        creci_pj_regiao=empresa.get("creci_pj_regiao"),
        responsavel_nome=empresa.get("responsavel_nome"),
        responsavel_creci=empresa.get("responsavel_creci"),
        responsavel_creci_regiao=empresa.get("responsavel_creci_regiao"),
        email=empresa.get("email"),
        endereco=_endereco(empresa),
        # Migration 117 — the office's own operational answers (org-wide).
        posse_multa_diaria=_dec(org.get("posse_multa_diaria")),
        plataforma_assinatura_nome=org.get("plataforma_assinatura_nome"),
        plataforma_assinatura_url=org.get("plataforma_assinatura_url"),
        prazo_pendencias_padrao_dias=_int(org.get("prazo_pendencias_padrao_dias")),
    )


def _averbacoes_citaveis_nao_selecionadas(
    client: Any, org_id: UUID, selecao: dict
) -> tuple[tuple[Optional[str], str], ...]:
    """Quotable `AV` acts (`estrutura_service.averbacoes_citaveis` — the
    quote's own predicate, no second term list) of the contract's extraction
    that the operator left out of the selection. Without an extraction there
    is nothing to compare."""
    extracao_id = selecao.get("extracao_id")
    if not extracao_id:
        return ()
    extracao = estrutura_service.exigir_extracao(client, org_id, UUID(str(extracao_id)))
    texto = extracao.get("texto_extraido") or ""
    selecionados = {str(a.get("ato_id")) for a in (selecao.get("atos") or [])}
    atos = estrutura_service.atos_da_extracao(client, org_id, extracao)
    return tuple(
        (a["numero"], a["titulo"])
        for a in estrutura_service.averbacoes_citaveis(texto, atos)
        if str(a["id"]) not in selecionados
    )


def _testemunhas_selecionadas(
    client: Any, org_id: UUID, atendimento_id: UUID, contrato_id: UUID
) -> list[Testemunha]:
    """[Migration 168] The witnesses the operator SELECTED for THIS contract
    (`contrato_testemunhas`), in print order — never the whole
    `org_testemunhas` registry (that changed with 168: the office may
    register far more than the two a contract actually needs). Imported
    here for the same reason `_imobiliaria` above imports lazily."""
    from app.modules.card_hub import contrato_testemunhas_service as testemunhas_svc

    selecionadas = testemunhas_svc.listar(client, org_id, atendimento_id, contrato_id)["items"]
    return [
        Testemunha(
            nome=item["testemunha"].get("nome"),
            rg=None,
            cpf=item["testemunha"].get("cpf"),
            email=item["testemunha"].get("email"),
        )
        for item in selecionadas
    ]


def carregar(
    client: Any,
    org_id: UUID,
    cliente_id: UUID,
    contrato_id: Optional[UUID],
    *,
    usuario_id: Optional[Any],
    atendimento_id: Optional[UUID] = None,
) -> tuple[DadosContrato, UUID]:
    """Returns (dados, atendimento_id). 404 (NotFoundError) for a deleted or
    foreign contract, before anything else is read.

    `atendimento_id` names the deal when the caller already knows it (a sale linked to its atendimento): it is
    validated as this cliente's, and every read below uses IT, never "the single open one". `contrato_id=None` =
    the deal has no contract on the card yet: what hangs off the contract row (matrícula quote, witnesses, the
    chosen signing company) stays empty, so the readiness names it."""
    atendimento_id = UUID(str(svc.resolve_atendimento_id(client, org_id, cliente_id, atendimento_id)))
    contrato: dict = (
        contratos_svc.exigir_contrato(client, org_id, atendimento_id, contrato_id) if contrato_id else {}
    )

    # The titular IS a comprador (compradores_service's module docstring) and
    # has no atendimento_partes row, hence no parte_id.
    compradores = [_pessoa(client, org_id, str(cliente_id), "comprador", "comprador", None)]
    vendedores: list[Pessoa] = []
    for lado, destino in (("comprador", compradores), ("vendedor", vendedores)):
        partes = compradores_svc.listar(
            client, org_id, cliente_id, atendimento_id=atendimento_id, lado=lado
        )["items"]
        for parte in partes:
            destino.append(
                _pessoa(
                    client, org_id, str(parte["cliente_id"]), lado, parte["papel"], str(parte["id"]),
                    representa_parte_id=_id(parte.get("representa_parte_id")),
                )
            )

    partes_pj = _partes_juridicas(client, org_id, atendimento_id)

    negociacao = negociacao_service.obter(client, org_id, cliente_id, atendimento_id=atendimento_id)
    estruturada = estruturada_svc.obter_estruturada(client, org_id, cliente_id, atendimento_id=atendimento_id)
    financiamento = financiamento_service.obter(client, org_id, cliente_id, atendimento_id=atendimento_id)
    codigo = negociacao.get("imovel_codigo")
    imovel = _imovel(client, org_id, codigo, usuario_id) if codigo else None
    selecao = (
        estrutura_service.obter_selecao(client, org_id, contrato_id, usuario_id=usuario_id) if contrato_id else {}
    )
    descricao_manual = _descricao_imovel_manual(client, org_id, codigo)
    # [Owner directive, 2026-09-23] The DA ELEIÇÃO DO FORO comarca, read off
    # THIS matrícula's own FULL transcription — independent of which acts
    # the operator selected to quote (`selecao["extracao_id"]` alone is
    # enough; `selecao["texto"]` can legitimately still be empty).
    comarca = (
        derivacao.comarca_de_texto(
            estrutura_service.texto_da_extracao(client, org_id, selecao["extracao_id"]),
            # "Comarca da Capital" names its city only through a UF.
            uf=imovel.endereco.uf if imovel is not None else None,
        )
        if selecao.get("extracao_id")
        else None
    )
    imobiliaria = _imobiliaria(client, org_id, contrato.get("imobiliaria_id"))
    testemunhas = (
        _testemunhas_selecionadas(client, org_id, atendimento_id, contrato_id) if contrato_id else []
    )

    parcelas = [
        Parcela(
            id=str(p["id"]),
            tipo=p["tipo"],
            valor=_dec(p.get("valor")),
            vencimento=_data(p.get("vencimento")),
            vencimento_precisao=p.get("vencimento_precisao") or "dia",
            # Migration 422.
            vencimento_marco=p.get("vencimento_marco"),
            vencimento_prazo_dias=_int(p.get("vencimento_prazo_dias")),
            evento=p.get("evento"),
            forma_pagamento=p.get("forma_pagamento"),
            favorecido_id=_id(p.get("favorecido_id")),
            confissao_divida=bool(p.get("confissao_divida")),
            ordem=int(p.get("ordem") or 0),
            # Migration 114.
            dispara_corretagem=bool(p.get("dispara_corretagem")),
            permuta_ativo_ids=tuple(str(a) for a in p.get("permuta_ativo_ids") or ()),
            # Migration 192 — the FGTS portion of the financiamento parcela,
            # and the parcela's split among several favorecidos.
            valor_fgts=_dec(p.get("valor_fgts")),
            divisao=tuple(
                DivisaoFavorecido(
                    favorecido_id=_id(q.get("favorecido_id")),
                    valor=_dec(q.get("valor")),
                    percentual=_dec(q.get("percentual")),
                )
                for q in p.get("favorecidos_divisao") or ()
            ),
        )
        for p in estruturada.get("parcelas") or []
    ]
    # 🔴 Permuta is the `tipo='permuta'` PARCELA (114) — not the legacy
    # `atendimento_negociacao.permuta_ativo_id`, which held ONE asset and
    # which `negociacao_estruturada_service` marks superseded.
    permutas = [p for p in parcelas if p.tipo == "permuta"]
    ativos_permuta = [a for p in permutas for a in p.permuta_ativo_ids]

    # [E1/E3/E6] Certificandos: signing vendedores + their cônjuges, plus
    # signing compradores + cônjuges only in a permuta (a comprador giving
    # an imóvel gets exactly the vendedor treatment).
    # [Owner 2026-10-05] An ANUENTE (signs, owns nothing) is never certified,
    # nor are their companies — the signed corpus never does — so they are
    # removed below even though the seller's `conjuge_cliente_id` reaches
    # them. The PREVIOUS owners (`antigo_proprietario`) ARE certificandos:
    # their companies follow the sellers' rule (`derivacao.
    # _empresas_de_certificandos`).
    certificandos = signatarios(vendedores)
    certificando_ids = {p.cliente_id for p in certificandos}
    certificando_ids |= {p.conjuge_cliente_id for p in certificandos if p.conjuge_cliente_id}
    if permutas:
        comp_certificandos = signatarios(compradores)
        certificando_ids |= {p.cliente_id for p in comp_certificandos}
        certificando_ids |= {p.conjuge_cliente_id for p in comp_certificandos if p.conjuge_cliente_id}
    certificando_ids |= {
        p.cliente_id for p in vendedores if p.papel == derivacao.PAPEL_ANTIGO_PROPRIETARIO
    }
    certificando_ids -= {p.cliente_id for p in anuentes(vendedores)}
    pessoas_por_id = {p.cliente_id: p for p in vendedores + compradores}
    empresas, participacoes_nao_confirmadas = _empresas(
        client, org_id, certificando_ids, pessoas_por_id,
        empresas_parte=[pj.empresa_id for pj in partes_pj],
        cnpjs_parte=[
            i.get("documento") for i in estruturada.get("intermediarios") or []
            if len(re.sub(r"\D", "", str(i.get("documento") or ""))) == 14
        ],
    )
    clientes_com_crednet = _clientes_com_crednet(client, org_id, certificando_ids)

    dados = DadosContrato(
        contrato_id=str(contrato_id) if contrato_id else "",
        cliente_id=str(cliente_id),
        # [S2b] Fills `DadosContrato.atendimento_id` — `validacao_extracao
        # .coletar`'s key for the deal-scoped D2 reads (negociação,
        # financiamento, parcelas, favorecidos).
        atendimento_id=str(atendimento_id),
        partes_pj=partes_pj,
        clientes_com_crednet=clientes_com_crednet,
        participacoes_nao_confirmadas=participacoes_nao_confirmadas,
        modelo=contrato.get("modelo") or "",
        vendedores=vendedores,
        compradores=compradores,
        imovel=imovel,
        matricula=Matricula(
            codigo=selecao.get("codigo"),
            texto=selecao.get("texto") or "",
            num_atos=len(selecao.get("atos") or []),
            extracao_removida=bool(selecao.get("extracao_removida")),
            formatacao=ranges_from_json(selecao.get("formatacao")),
            # Migration 136 — `None` (no `descricao_imovel` block for this
            # extraction) reads as `None` through both fields; `contexto.py`
            # is the one place that decides the fallback.
            # Migration 306 — an operator-typed description wins, carrying no
            # formatting (the derived block's ranges index a different text).
            descricao_imovel_texto=(
                descricao_manual or (selecao.get("descricao_imovel") or {}).get("texto")
            ),
            descricao_imovel_formatacao=(
                ()
                if descricao_manual
                else ranges_from_json((selecao.get("descricao_imovel") or {}).get("formatacao"))
            ),
            comarca=comarca,
            averbacoes=tuple(
                (a.get("numero"), a.get("texto") or "")
                for a in (selecao.get("atos") or [])
                if str(a.get("kind") or "").upper() == "AV"
            ),
            averbacoes_citaveis_nao_selecionadas=_averbacoes_citaveis_nao_selecionadas(
                client, org_id, selecao
            ),
        ),
        valor_negociado=_dec(estruturada.get("valor_negociado")),
        pct_comissao=_dec(negociacao.get("pct_comissao")),
        parcelas=parcelas,
        favorecidos=[
            Favorecido(
                id=str(f["id"]), nome=f["nome"], cpf_cnpj=f.get("cpf_cnpj"), banco=f.get("banco"),
                agencia=f.get("agencia"), conta=f.get("conta"), pix=f.get("pix"),
            )
            for f in estruturada.get("favorecidos") or []
        ],
        intermediarios=[
            Intermediario(
                id=str(i["id"]), corretor_id=i.get("corretor_id"), nome=i["nome"], creci=i.get("creci"),
                # Never a silent "percentual": a valor_fixo read as a
                # percentage prints a commission off by orders of magnitude.
                # Missing stays `None` — `derivacao._intermediacao` names it.
                tipo=i.get("tipo") or None, valor=_dec(i.get("valor")),
                # Migration 114 — the favorecido link + PF/PJ qualification.
                favorecido_id=_id(i.get("favorecido_id")),
                pessoa_tipo=i.get("pessoa_tipo"),
                documento=i.get("documento"),
                email=i.get("email"),
                endereco=_endereco(i),
                representante_nome=i.get("representante_nome"),
                representante_cpf=i.get("representante_cpf"),
                representante_creci=i.get("representante_creci"),
                representante_creci_regiao=i.get("representante_creci_regiao"),
                # Migration 162 — old rows read as the table's original,
                # only-ever meaning: a qualified, CRECI-required party.
                natureza=i.get("natureza") or "intermediario",
                papel=i.get("papel"),
            )
            for i in estruturada.get("intermediarios") or []
        ],
        financiamento=Financiamento(
            existe=bool(financiamento.get("existe")),
            # Never a silent "pendente": missing stays `None` and
            # `derivacao._financiamento` names it when financing exists.
            situacao=financiamento.get("situacao") or None,
            fgts=bool(financiamento.get("fgts")),
        ),
        imobiliaria=imobiliaria,
        testemunhas=testemunhas,
        termos=_termos(estruturada.get("termos") or {}),
        permuta_imoveis=_permuta_imoveis(client, org_id, ativos_permuta, selecao),
        empresas=empresas,
        # Migration 114.
        prazo_pendencias_dias=_int(contrato.get("prazo_pendencias_dias")),
        assinatura_data=_data(contrato.get("assinatura_data")),
        origem=contrato.get("origem") or "upload",
        # Migration 151.
        processo_legado=bool(contrato.get("processo_legado")),
        # Migration 203.
        antigos_dispensados=_antigos_dispensados(client, org_id, atendimento_id),
        # Migration 295.
        **exig_svc.ler(client, org_id, str(atendimento_id)),
        # Migration 157.
        modalidade_assinatura=contrato.get("modalidade_assinatura") or "digital",
        # Migration 308 — None (column NULL / absent) = legacy mode.
        especificacoes=_especificacoes(contrato.get("especificacoes")),
        especificacoes_versao=_int(contrato.get("especificacoes_versao")),
    )
    return dados, atendimento_id


__all__ = ["carregar"]
