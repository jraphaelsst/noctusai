"""The certificate catalogue and its per-endpoint parameter builders.

🔴 `CERTIDOES_CONFIG` IS A CONTRACT WITH TEN THIRD-PARTY ENDPOINTS.
Every entry — `tipo`, `nome`, `endpoint`, `ordem`, `params_fn`,
`response_format` — is carried over from
`products/erp-imobiliario/backend/app/services/certidoes_service.py` UNCHANGED.
Each `params_fn` matches the exact parameter set one InfoSimples endpoint
accepts; the endpoints REJECT unknown parameters, so "send everything and let
them ignore it" is not an option, and a dropped or reordered type is a
certificate a user silently stops getting rather than an error anyone sees.

`ordem` is also the display order of the checklist the operator reads down.

Split out of `service.py` (which the ERP kept as one 1 195-line file) because
this half is DATA about other people's systems and the other half is our
pipeline: they change for entirely different reasons.
"""
from __future__ import annotations

import re
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

from app.modules.certidoes.credentials import (
    INFOSIMPLES_EMAIL_ENVIO,
    govbr_login,
    resolve_key,
)

#: The `resultado` vocabulary — kept in sync BY HAND with migration 107's
#: `certidao_resultados_resultado_check` (widened by migration 116 to add
#: `negativa_com_homonimos`) and `schemas.ResultadoPatch`'s `Literal`. Not a
#: shared import across those three because two of them (SQL, Pydantic)
#: cannot import a Python frozenset; this is the same duplicated-but-documented
#: vocabulary `genero`'s `M`/`F` already lives with elsewhere in this schema.
#:
#: `negativa_com_homonimos` (migration 116): a negativa whose document itself
#: says so ONLY WITH A CAVEAT — the source found no record for this exact
#: identity, but flags that OTHER records exist under the same name/CPF that
#: could not be ruled out (a homônimo). That is materially different due-
#: diligence information from a clean `negativa` and must not be collapsed
#: into it; see `service._analyze_estrutura_with_ai`'s prompt, the one place
#: today capable of reading that caveat off the document text.
RESULTADO_VALUES = frozenset({
    "negativa", "positiva", "positiva_com_efeito_de_negativa", "nao_emitida",
    "negativa_com_homonimos",
})

# --------------- Certificate Registry ---------------

CERTIDOES_CONFIG = [
    {
        "tipo": "cnd_federal",
        "nome": "CND Federal (Receita)",
        "endpoint": "receita-federal/pgfn",
        "ordem": 1,
        "params_fn": "cnd_federal",
        # `receita-federal/pgfn` refuses a CPF lookup without `birthdate`
        # (606 "O parâmetro 'birthdate' é obrigatório para a consulta por
        # CPF") — billed, and retried as 2ª via, billed again: prod F113
        # (2026-10-26, 5.1 of an antigo proprietário with no birth date).
        # CNPJ needs nothing extra. See `pendencia_pre_chamada`.
        "requer_campos": {"cpf": ("data_nascimento",), "cnpj": ()},
        "requisitos_evidencia": (
            "docs receita-federal/pgfn: birthdate obrigatório para CPF; prod 606 "
            "'birthdate é obrigatório' (F113)"
        ),
        "parse_fn": "padrao",
        "response_format": "pdf",
        # Holders of a "positiva com efeitos de negativa" cannot get a NEW
        # certidão from the PGFN portal (InfoSimples `receita-federal/pgfn`
        # docs): a source-side refusal of `preferencia_emissao=nova` is retried
        # once as `2via` (`service._precisa_segunda_via`).
        "segunda_via_fallback": True,
    },
    {
        "tipo": "trf3_sp",
        "nome": "Certidão TRF3 Cível — São Paulo (1ª instância)",
        "endpoint": "tribunal/trf3/certidao-distr",
        "ordem": 2,
        "params_fn": "trf3_sp",
        # Nothing up front: the docs mark nome_mae/birthdate/tipo_documento/
        # documento/endereco/telefone "caso seja necessário dados
        # complementares" and prod emitted 30/71 without them; ONE 606 asked
        # for 'telefone', 'endereco', 'tipo_telefone' (2026-10). The builder
        # sends what the consulta knows; the class guard parks the rest.
        "requer_campos": {"cpf": (), "cnpj": ()},
        "requisitos_evidencia": (
            "docs tribunal/trf3/certidao-distr: dados complementares só quando o "
            "TRF3 pede; prod 30/71 emitidas sem eles, 1 pedido condicional (606)"
        ),
        "parse_fn": "padrao",
        "response_format": "html",
    },
    {
        "tipo": "trf3",
        "nome": "Certidão TRF3 Cível — Tribunal Regional (2ª instância)",
        "endpoint": "tribunal/trf3/certidao-distr",
        "ordem": 3,
        "params_fn": "trf3",
        # Same endpoint as `trf3_sp`: 29/73 emitted with none of the
        # complementary data; ONE 606 asked 'nome_mae', 'birthdate',
        # 'tipo_documento', 'documento' (2026-10) — conditional (the TRF3
        # site's own "dados complementares" step), so never blocked up front.
        "requer_campos": {"cpf": (), "cnpj": ()},
        "requisitos_evidencia": (
            "docs tribunal/trf3/certidao-distr: dados complementares só quando o "
            "TRF3 pede; prod 29/73 emitidas sem eles, 1 pedido condicional (606)"
        ),
        "parse_fn": "padrao",
        "response_format": "html",
    },
    {
        "tipo": "trt2_digital",
        "nome": "TRT2 (Trabalhista SP) Digital",
        "endpoint": "tribunal/trt2/ceat-digital",
        "ordem": 4,
        "params_fn": "trt2_digital",
        "requer_campos": {"cpf": (), "cnpj": ()},
        "requisitos_evidencia": (
            "docs tribunal/trt2/ceat-digital: só cpf/cnpj_raiz; prod sem 606"
        ),
        "parse_fn": "padrao",
        "response_format": "html",
    },
    {
        "tipo": "trt2_fisico",
        "nome": "TRT2 (Trabalhista SP) Físico",
        "endpoint": "tribunal/trt2/ceat",
        "ordem": 5,
        "params_fn": "trt2_fisico",
        # `nome*` is the endpoint's one required parameter besides the token.
        "requer_campos": {"cpf": ("nome",), "cnpj": ("nome",)},
        "requisitos_evidencia": "docs tribunal/trt2/ceat: 'nome' obrigatório (cpf e cnpj)",
        "parse_fn": "padrao",
        "response_format": "pdf",
    },
    {
        "tipo": "cnd_trabalhista_tst",
        "nome": "CND Trabalhistas (TST)",
        "endpoint": "tst/cndt",
        "ordem": 6,
        "params_fn": "simples",
        "requer_campos": {"cpf": (), "cnpj": ()},
        "requisitos_evidencia": "docs tribunal/tst/cndt: só cpf/cnpj; prod sem 606",
        "parse_fn": "padrao",
        "response_format": "pdf",
    },
    {
        "tipo": "tjsp",
        "nome": "Certidão TJSP",
        "endpoint": "tribunal/tjsp/pedido-certidao",
        "ordem": 7,
        "params_fn": "tjsp",
        # modelo 4 (Cível em geral): nome_completo (PF) / razao_social (PJ)
        # identify the pedido; prod 606 "O parâmetro 'rg' não pode ser vazio
        # caso o parâmetro 'cpf' seja preenchido" (3/3 CPF consultas without
        # an RG; 6/6 with one emitted). birthdate/genero/nome_mae are modelo 6
        # only (docs) — sent when known, never required here.
        "requer_campos": {"cpf": ("nome", "rg"), "cnpj": ("nome",)},
        # `email_envio*`: TJSP delivers by e-mail, the org's own address.
        "requer_credencial": "email_envio",
        "requisitos_evidencia": (
            "docs tribunal/tjsp/pedido-certidao: email_envio* + nome; prod 606 "
            "'rg não pode ser vazio caso cpf' (3x)"
        ),
        "observacao": "Tipo antigo (guardava só o recibo do pedido); hoje o TJSP é pedido como e-SAJ e e-PROC",
        "parse_fn": "padrao",
        "response_format": "pdf",
    },
    {
        "tipo": "cenprot",
        "nome": "CENPROT (Protestos)",
        # [docs ieptb/protestos, read 2026-12-18] "IEPTB (CENPROT) / Protestos":
        # the national CENPROT search. Replaces `cenprot-sp/protestos`, which
        # InfoSimples retired ("não está mais disponível desde que o site
        # oficial foi reformulado") — prod 379/379 calls failed there (355x 615
        # "API pausada", 24x 603). The tipo stays `cenprot`: it is the matriz /
        # contract / DB key, not the vendor's path.
        "endpoint": "ieptb/protestos",
        "ordem": 8,
        # GOV.BR login (`login_cpf` + `login_senha`, sent in the POST body) —
        # the same org credential the Certidão Única uses. The GOV.BR CPF must
        # hold an account at pesquisaprotesto.com.br; the source caps requests
        # per login per day.
        # NOC-REMEDIATE[cenprot-ieptb-detalhes-sp]: SP cartórios come back
        # without protest detail here; the detail is `ieptb/protestos/detalhes-sp`
        # (param `obter_detalhes`, one call per cartório). The certidão needs
        # existence + count + receipt, which this call gives; fetch the detail
        # when a positiva's esclarecimentos need the titles. — 2026-12-18
        "params_fn": "govbr",
        "requer_credencial": "govbr",
        "requer_campos": {"cpf": (), "cnpj": ()},
        "requisitos_evidencia": (
            "docs ieptb/protestos: cpf/cnpj + login GOV.BR (login_cpf/login_senha) com conta "
            "em pesquisaprotesto.com.br; cenprot-sp/protestos aposentado (prod 379/379 falhas 615/603)"
        ),
        "observacao": (
            "Pesquisa nacional de protestos (IEPTB) com o login GOV.BR do escritório — "
            "o CPF do login precisa ter conta em pesquisaprotesto.com.br; há limite diário por login"
        ),
        # The docs' example asks the vendor to wait up to 600 s for the source
        # (`timeout` param); our own HTTP wait outlasts it so we never hang up
        # on an answer the vendor will bill.
        "timeout_fonte": 600,
        "timeout": 660.0,
        "parse_fn": "cenprot",
        "response_format": "html",
    },
    {
        "tipo": "certidao_unica_sp",
        "nome": "Certidão Única de Débitos (SP)",
        "endpoint": "sefaz/sp/certidao-debitos",
        "ordem": 9,
        # [Resolução Conjunta SFP/PGE nº 1/2026, DOE-SP 14/09/2026] Since
        # ~14/10/2026 SEFAZ-SP + PGE-SP issue ONE certificate through SIDEB in
        # place of `cnd_fazenda_sp` + `divida_ativa_sp` (validity 90 days; 180
        # for the Cadastro Fiscal Positivo). InfoSimples' `sefaz/sp/certidao-
        # debitos` now documents itself as "Emite a Certidão Negativa de
        # Débitos Tributários Não Inscritos e Inscritos na Dívida Ativa (eCND)
        # no sistema SIDEB" — the endpoint the retired `cnd_fazenda_sp` already
        # called IS the unified certificate; `pge/sp/cndt` (e-CRDA) is retired.
        # Same GOV.BR login contract as before (606/604 without it, prod F112).
        "params_fn": "govbr",
        "requer_credencial": "govbr",
        "requer_campos": {"cpf": (), "cnpj": ()},
        "requisitos_evidencia": (
            "docs sefaz/sp/certidao-debitos (SIDEB eCND) + prod 606/604: login GOV.BR "
            "(login_cpf/login_senha); nenhum dado da parte; CNPJ sai pela raiz de 8 dígitos"
        ),
        "observacao": (
            "Substitui CND Fazenda SP + Dívida Ativa SP (Resolução Conjunta SFP/PGE nº 1/2026) · "
            "a origem atende em dias úteis, das 06h às 21h (Brasília)"
        ),
        # The source answers only on business days 06:00-21:00 São Paulo time.
        # Outside it the cell waits (`na_fila`, never billed) for the next
        # window — `janela_aberta` / `proxima_abertura`.
        "janela_atendimento": "sideb",
        "parse_fn": "unica_sp",
        "response_format": "pdf",
    },
    {
        "tipo": "tjsp_esaj",
        "nome": "TJSP e-SAJ",
        "endpoint": "tribunal/tjsp/pedido-certidao",
        "ordem": 12,
        # modelo 4 (Cível em geral) = "Certidão Estadual de Distribuições
        # Cíveis". CPF: nome_completo + RG (a CIN holder sends `cin`); CNPJ:
        # razão social, no RG. The same request the generic `tjsp` made.
        "params_fn": "tjsp",
        "requer_campos": {"cpf": ("nome", "rg"), "cnpj": ("nome",)},
        "requer_credencial": "email_envio",
        "requisitos_evidencia": (
            "docs tribunal/tjsp/pedido-certidao (modelo 4) + obter-certidao; prod 606 "
            "'rg não pode ser vazio caso cpf' (3x)"
        ),
        "observacao": (
            "Dois passos: o pedido (1 a cada 45 min para todo o escritório) e a busca automática "
            "do PDF quando o TJSP liberar"
        ),
        # Two-step issue (`pedido_estado`): `endpoint` only asks; the PDF comes
        # from `endpoint_busca`, polled by the sweep.
        "pedido": True,
        "endpoint_busca": "tribunal/tjsp/obter-certidao",
        "params_fn_busca": "tjsp_obter",
        # Neither call is retried in place: the pedido is billed and not
        # idempotent, the busca has its own spaced attempts.
        "max_tentativas": 1,
        "parse_fn": "padrao",
        "response_format": "pdf",
    },
    {
        "tipo": "tjsp_eproc",
        "nome": "TJSP e-PROC",
        "endpoint": "tribunal/tjsp/pedido-civel",
        "ordem": 13,
        # CPF: cpf + nome. CNPJ: cnpj + razao_social + pais/uf/municipio of the
        # head office (`requer_sede`; the certidão covers the CNPJ root).
        "params_fn": "tjsp_eproc",
        "requer_campos": {"cpf": ("nome",), "cnpj": ("nome",)},
        "requer_sede": True,
        "requer_credencial": ("govbr", "email_envio"),
        "requisitos_evidencia": (
            "docs tribunal/tjsp/pedido-civel: email + finalidade + instancia + login GOV.BR; "
            "CNPJ exige pais/uf/municipio da sede (cadastro público do CNPJ)"
        ),
        "observacao": (
            "O sistema faz o pedido; o TJSP manda a certidão por e-mail e o PDF é anexado à mão"
        ),
        "pedido": True,
        # NOC-REMEDIATE[tjsp-eproc-leitor-de-email]: the court e-mails the
        # certidão and InfoSimples has no endpoint that returns it, so a person
        # attaches the PDF. Reading the mailbox needs the owner to choose which
        # one and to consent to it being read — 2026-12-21
        "pedido_por_email": True,
        "max_tentativas": 1,
        "parse_fn": "padrao",
        "response_format": "pdf",
    },
]

# --------------- Retired types (Certidão Única de Débitos) ---------------
#
# `cnd_fazenda_sp` + `divida_ativa_sp` are RETIRED as emissions: a new consulta
# never fans them out and the pipeline never calls (or bills) them — an
# existing `pendente` row of either is simply never processed. They stay here
# as DATA, not as catalogue: a certificate already on file keeps being read
# (re-read of its stored `api_response`, its printed-result reader), shown on
# the matriz in the Única's row (`TIPOS_APOSENTADOS_PELA_UNICA`), and still
# satisfies the contract while valid (`derivacao.tipos_exigidos`).
TIPO_CERTIDAO_UNICA_SP = "certidao_unica_sp"
TIPOS_APOSENTADOS_PELA_UNICA: tuple[str, ...] = ("cnd_fazenda_sp", "divida_ativa_sp")

CERTIDOES_APOSENTADAS = [
    {
        "tipo": "cnd_fazenda_sp",
        "nome": "CND Fazenda SP",
        "endpoint": "sefaz/sp/certidao-debitos",
        "ordem": 9,
        "params_fn": "govbr",
        "requer_credencial": "govbr",
        "requer_campos": {"cpf": (), "cnpj": ()},
        "parse_fn": "padrao",
        "response_format": "pdf",
    },
    {
        "tipo": "divida_ativa_sp",
        "nome": "Dívida Ativa SP",
        "endpoint": "pge/sp/cndt",
        "ordem": 10,
        "params_fn": "govbr",
        "requer_credencial": "govbr",
        "requer_campos": {"cpf": (), "cnpj": ()},
        "parse_fn": "padrao",
        "response_format": "pdf",
    },
]
CONFIG_APOSENTADA_BY_TIPO: dict[str, dict] = {c["tipo"]: c for c in CERTIDOES_APOSENTADAS}

# --------------- Manual-upload-only types ---------------
#
# 🔴 DELIBERATELY SEPARATE FROM `CERTIDOES_CONFIG`, NOT FOLDED IN.
# `criar_consulta`'s fan-out iterates `CERTIDOES_CONFIG` — every item,
# a frontend-facing contract (`test_fan_out_grava_um_resultado_por_tipo` pins
# the count). These have no `endpoint`/`params_fn`: there is no InfoSimples
# call to make for a Serasa report or an FGTS
# regularity certificate, only a resultado placeholder a human fills by hand via `POST /resultados/
# {id}/upload`. `vincular_parte`/`vincular_cliente`/`vincular_empresa`
# (routers/certidoes.py) fan these out onto a consulta once it is linked to
# a party/titular/empresa, lazily and idempotently — see `_fan_out_tipos_
# manuais`.
#
# `aplicavel_a`: which `certidao_consultas.tipo_documento` values this type
# fans out onto. Default (absent key) is both — `serasa` is a PF credit
# report (CPF-only), `fgts_regularidade` (the Levantamento de Certidões
# matriz's row 5.13, "Regularidade do FGTS (empresas)") is a company-payroll
# obligation (CNPJ-only, N/A for a person — the matriz shows grey N/A for
# every PF column on that row without a resultado ever existing). Read by
# `_fan_out_tipos_manuais`, which generalizes the old serasa-only special
# case into this per-type table.
#
# `fgts_regularidade` backs the matriz's row 5.13 (`MATRIZ_LINHAS` below) —
# added for the "Certidões" card tab (Levantamento de Certidões.xlsx, first
# tab).
#
# 🔴 `outras_1`/`outras_2` (this module's two-fixed-slot first pass at the
# spreadsheet's "Outras: <nome>" rows) are GONE, replaced by owner directive
# (2026-09-24 follow-up) with per-card CUSTOM rows an operator adds/renames/
# removes from the matriz UI itself (migration 170,
# `card_hub.certidoes_matriz_linhas_service`) — "Outras" is not a fixed
# catalogue entry, it is a fact about ONE card. Those two entries and their
# `certidao_resultados` rows never reached `dev`/prod (this whole feature
# shipped on this same still-unmerged branch), so removing them here
# orphans nothing; a resultado for a custom row instead carries
# `tipo='outras_custom'` + `certidao_resultados.linha_customizada_id`
# (migration 170's pairing CHECK), never a registry-catalogue `tipo`.
MANUAL_TIPOS_CONFIG = [
    {"tipo": "serasa", "nome": "Serasa", "ordem": 11, "aplicavel_a": ("cpf",)},
    {
        "tipo": "fgts_regularidade",
        "nome": "Regularidade do FGTS (empresas)",
        "ordem": 14,
        "aplicavel_a": ("cnpj",),
    },
]

MANUAL_CONFIG_BY_TIPO: dict[str, dict] = {c["tipo"]: c for c in MANUAL_TIPOS_CONFIG}

#: The sentinel `certidao_resultados.tipo` value for a resultado recording a
#: matriz CUSTOM row's cell — `tipo` stays NOT NULL (migration 091), so a
#: real `NULL` was never an option; `linha_customizada_id` (migration 170)
#: is what actually names WHICH custom row. Never appears in `CERTIDOES_
#: CONFIG`/`MANUAL_TIPOS_CONFIG` — there is no fixed catalogue entry for it.
CUSTOM_ROW_TIPO = "outras_custom"

INFOSIMPLES_BASE_URL = "https://api.infosimples.com/api/v2/consultas"

# TJSP has a rate limit of 1 request per 30 minutes per email.
# We use 45 minutes to add a safety margin.
TJSP_COOLDOWN_SECONDS = 45 * 60
#: The LEGACY generic type: it asked the e-SAJ and stored only the receipt. Never
#: requested any more (the office rule splits TJSP into e-SAJ + e-PROC, G12);
#: its stored rows keep being read, and queued/failed ones keep being processed.
TJSP_TIPO = "tjsp"
TJSP_ESAJ_TIPO = "tjsp_esaj"
#: The types asking the SAME source — one queue and one cooldown per org.
TIPOS_FILA_TJSP: tuple[str, ...] = (TJSP_TIPO, TJSP_ESAJ_TIPO)
#: The TJSP types the "Certidão TJSP" switch of a Nova Consulta turns on.
TIPOS_TJSP_SOLICITAVEIS: tuple[str, ...] = (TJSP_ESAJ_TIPO, "tjsp_eproc")


# --------------- Parameter Builders ---------------
# Each builder matches the exact params from the working n8n workflow.
# Endpoints reject unknown params, so only send what each one expects.


def _token_and_doc(consulta: dict, token: str) -> dict:
    """Shared base: token + CPF/CNPJ key."""
    doc_key = "cpf" if consulta["tipo_documento"] == "cpf" else "cnpj"
    return {"token": token, doc_key: consulta["documento"]}


def _build_params_cnd_federal(consulta: dict, token: str) -> dict:
    """CND Federal (Receita): token + cpf/cnpj + birthdate + preferencia_emissao."""
    params = _token_and_doc(consulta, token)
    if consulta.get("data_nascimento"):
        params["birthdate"] = consulta["data_nascimento"]
    params["preferencia_emissao"] = "nova"
    return params


# `tribunal/trf3/certidao-distr` codes, verbatim from the InfoSimples docs
# (API v2.2.39):
#   tipo:        1 = Cível · 2 = Criminal · 3 = Eleitoral
#   abrangencia: 1 = Regional · 2 = Seção Judiciária de São Paulo ·
#                3 = Tribunal Regional Federal da 3ª Região ·
#                4 = Seção Judiciária de Mato Grosso do Sul
# Both TRF3 entries are the Cível certidão; they differ ONLY in abrangência —
# 1ª instância (SJSP + JEF) vs 2ª instância (the Tribunal itself).
TRF3_TIPO_CIVEL = "1"
TRF3_ABRANGENCIA_SAO_PAULO = "2"
TRF3_ABRANGENCIA_TRIBUNAL_REGIONAL = "3"
#: `tipo_documento` of the complementary identification (1 = não informado,
#: 2 = RG, 3 = Passaporte) — NOT the CPF/CNPJ key.
TRF3_DOCUMENTO_RG = "2"


def _so_digitos(valor: Any) -> str:
    return re.sub(r"\D", "", str(valor or ""))


def _rg_e_o_cpf(consulta: dict) -> bool:
    """The party's "RG" is its CPF — a CIN holder (the CIN prints the CPF as
    the identity number, owner directive 2026-09-23). Sources that refuse an
    RG equal to the CPF (TJSP) get the CIN instead."""
    rg = _so_digitos(consulta.get("rg"))
    return consulta.get("tipo_documento") == "cpf" and bool(rg) and rg == _so_digitos(consulta.get("documento"))


def _build_params_trf3_civel(consulta: dict, token: str, abrangencia: str) -> dict:
    """TRF3 Cível at one `abrangencia`: token + cpf/cnpj + tipo + abrangencia
    (+ nome_social for CPF) + the complementary data the consulta knows.

    Complementary data (CPF only): the TRF3 site asks for `nome_mae`,
    `birthdate`, `tipo_documento`+`documento` (or `endereco`/`telefone`)
    ONLY when it cannot settle the identity by CPF alone — the docs' "caso
    seja necessário dados complementares"; prod 2026-10: 1 such 606 per
    endpoint against ~30 emissions without them. So nothing is required up
    front (`requer_campos` empty), but whatever the consulta already holds is
    sent, so the conditional step succeeds instead of a billed 606.
    `tipo_documento` here is the supplementary-ID type (`TRF3_DOCUMENTO_RG`),
    never CPF/CNPJ; an RG that IS the CPF (a CIN) is not sent as an RG.

    Deliberately NOT sent: `nome`/`razao_social` switch the search to
    by-name; `nome_social` is CPF-only per the docs.
    """
    params = _token_and_doc(consulta, token)
    params["tipo"] = TRF3_TIPO_CIVEL
    params["abrangencia"] = abrangencia
    if consulta["tipo_documento"] == "cpf":
        if consulta.get("nome"):
            params["nome_social"] = consulta["nome"]
        if consulta.get("nome_mae"):
            params["nome_mae"] = consulta["nome_mae"]
        if consulta.get("data_nascimento"):
            params["birthdate"] = consulta["data_nascimento"]
        if consulta.get("rg") and not _rg_e_o_cpf(consulta):
            params["tipo_documento"] = TRF3_DOCUMENTO_RG
            params["documento"] = consulta["rg"]
    return params


def _build_params_trf3_sp(consulta: dict, token: str) -> dict:
    """TRF3 1ª instância: Cível, Seção Judiciária e JEF de São Paulo."""
    return _build_params_trf3_civel(consulta, token, TRF3_ABRANGENCIA_SAO_PAULO)


def _build_params_trf3(consulta: dict, token: str) -> dict:
    """TRF3 2ª instância: Cível, Tribunal Regional Federal da 3ª Região."""
    return _build_params_trf3_civel(consulta, token, TRF3_ABRANGENCIA_TRIBUNAL_REGIONAL)


def _build_params_trt2_digital(consulta: dict, token: str) -> dict:
    """TRT2 Digital: token + cpf/cnpj_raiz only."""
    doc_key = "cpf" if consulta["tipo_documento"] == "cpf" else "cnpj_raiz"
    return {"token": token, doc_key: consulta["documento"]}


def _build_params_trt2_fisico(consulta: dict, token: str) -> dict:
    """TRT2 Físico: token + cpf/cnpj + nome."""
    params = _token_and_doc(consulta, token)
    if consulta.get("nome"):
        params["nome"] = consulta["nome"]
    return params


def _build_params_simples(consulta: dict, token: str) -> dict:
    """Simple endpoints (TST): token + cpf/cnpj only."""
    return _token_and_doc(consulta, token)


def _build_params_tjsp(consulta: dict, token: str) -> dict:
    """TJSP: conditional name key (nome_completo for CPF, razao_social for CNPJ).
    Requires email_envio — TJSP delivers the certificate asynchronously via email."""
    params = _token_and_doc(consulta, token)
    # CPF → nome_completo, CNPJ → razao_social
    if consulta.get("nome"):
        name_key = "nome_completo" if consulta["tipo_documento"] == "cpf" else "razao_social"
        params[name_key] = consulta["nome"]
    params["modelo"] = "4"
    # email_envio is required by the TJSP endpoint
    org_id = consulta.get("org_id")
    email = resolve_key(INFOSIMPLES_EMAIL_ENVIO, org_id) if org_id else None
    if email:
        params["email_envio"] = email
    if consulta["tipo_documento"] != "cpf":
        return params  # a company has no RG, birth date or parents
    if consulta.get("data_nascimento"):
        params["birthdate"] = consulta["data_nascimento"]
    # "Não serão processadas as análises de pedidos que tiverem o campo RG
    # preenchido com o número do CPF" (docs): a CIN holder goes as `cin`.
    if _rg_e_o_cpf(consulta):
        params["cin"] = consulta["documento"]
    elif consulta.get("rg"):
        params["rg"] = consulta["rg"]
    if consulta.get("genero"):
        params["genero"] = consulta["genero"]
    if consulta.get("nome_mae"):
        params["nome_mae"] = consulta["nome_mae"]
    if consulta.get("nome_pai"):
        params["nome_pai"] = consulta["nome_pai"]
    return params


def _build_params_tjsp_obter(consulta: dict, token: str) -> dict:
    """`tribunal/tjsp/obter-certidao`: token + cpf/cnpj + the pedido's number and
    date (ISO). `pedido_*` are laid over the consulta by the caller."""
    return {
        **_token_and_doc(consulta, token),
        "numero_pedido": consulta["pedido_numero"],
        "pedido_data": str(consulta["pedido_data"])[:10],
    }


def _build_params_govbr(consulta: dict, token: str) -> dict:
    """Endpoints behind a GOV.BR login (Certidão Única de Débitos SP, CENPROT/IEPTB): token + cpf/cnpj +
    `login_cpf` + `login_senha`. The login comes from the org credential
    store. The caller (`pendencia_pre_chamada`) has already refused to get
    here without it; a missing login sends none rather than a half pair."""
    params = _token_and_doc(consulta, token)
    org_id = consulta.get("org_id")
    login = govbr_login(org_id) if org_id else None
    if login:
        params["login_cpf"], params["login_senha"] = login
    return params


#: What the office writes on every e-Proc request (a mandatory field).
FINALIDADE_EPROC = "Levantamento para venda de imóvel"


def _build_params_tjsp_eproc(consulta: dict, token: str) -> dict:
    """`tribunal/tjsp/pedido-civel`: token + cpf/cnpj + GOV.BR login + e-mail +
    finalidade + instancia 1 (Primeiro Grau). A company also sends its head
    office (`sede_municipio`/`sede_uf`, laid over the consulta by
    `sede_empresa`)."""
    params = _build_params_govbr(consulta, token)
    org_id = consulta.get("org_id")
    email = resolve_key(INFOSIMPLES_EMAIL_ENVIO, org_id) if org_id else None
    if email:
        params["email"] = email
    params["finalidade"] = FINALIDADE_EPROC
    params["instancia"] = "1"
    if consulta["tipo_documento"] == "cpf":
        params["nome"] = consulta["nome"]
    else:
        params["razao_social"] = consulta["nome"]
        params["pais"] = "Brasil"
        params["uf"] = consulta["sede_uf"]
        params["municipio"] = consulta["sede_municipio"]
    return params


#: Param keys that are secrets: a request carrying one is sent in the POST
#: body (never in a URL that httpx/proxies log), and the keys are never echoed
#: into the watcher's stored `params`.
SEGREDOS_DE_PARAMS = ("login_cpf", "login_senha", "pkcs12_cert", "pkcs12_pass")

CREDENCIAL_GOVBR = "govbr"
#: TJSP's `email_envio*` — the org's own delivery address (`infosimples_email_envio`).
CREDENCIAL_EMAIL_ENVIO = "email_envio"

# --------------- Pre-call requirements (pendências) ---------------
#
# ONE check before every paid call (`pendencia_pre_chamada`): a tipo whose
# config declares something the consulta/org does not have is NEVER sent to
# InfoSimples — the call is guaranteed to fail and is billed anyway. The cell
# parks as `pendente` with a pt-BR, actionable `erro_mensagem` (never `erro`),
# and stays uploadable. Two declarations feed it:
#   `requer_credencial`: an org credential (`CREDENCIAIS`: GOV.BR login — F112;
#                    TJSP delivery e-mail).
#   `requer_campos`: `{tipo_documento: (consulta field, ...)}` — party data the
#                    endpoint refuses to run without — F113. MANDATORY on every
#                    entry (both `cpf` and `cnpj`, empty allowed) together with
#                    a one-line `requisitos_evidencia`; a test refuses an
#                    undeclared endpoint (`test_certidoes_requisitos`).
# Each has a provider-side class guard (`e_erro_login_govbr`,
# `e_erro_parametro_obrigatorio`) for the day the endpoint starts demanding
# something the config does not declare.

#: The cell/resultado message while the org has no GOV.BR login. ONE constant:
#: the pipeline writes it, the cell + consulta aggregate recognise it by it.
MSG_REQUER_GOVBR = (
    "Requer login GOV.BR do escritório — configure em Configurações "
    "ou envie o PDF manualmente"
)
PENDENCIA_CREDENCIAL_GOVBR = "credencial_govbr"
#: The cell/resultado message while the org has no TJSP delivery e-mail.
MSG_REQUER_EMAIL_ENVIO = (
    "Requer o e-mail de envio do TJSP — configure em Configurações → Chaves "
    "de API ou envie o PDF manualmente"
)
PENDENCIA_CREDENCIAL_EMAIL = "credencial_email"
#: A party field the endpoint requires is empty (birth date for CND Federal).
PENDENCIA_DADOS_PARTE = "dados_parte"

#: The two fixed ends of every missing-party-data message — written by
#: `msg_falta_dados`, recognised by `tipo_de_pendencia` (no other code path
#: writes a `pendente` message shaped like this).
_FALTA_PREFIXO = "Falta "
_FALTA_SUFIXO = " — preencha no cadastro ou envie um documento"

#: What the operator calls each consulta field (the cadastro's own words).
ROTULO_CAMPO = {
    "data_nascimento": "data de nascimento",
    "nome_mae": "nome da mãe",
    "nome_pai": "nome do pai",
    "rg": "RG",
    "genero": "gênero",
    "nome": "nome",
    "documento_identificacao": "documento de identificação (RG ou passaporte)",
    "endereco": "endereço",
    "telefone": "telefone",
}

#: InfoSimples parameter → the consulta field that feeds it, so a provider
#: "obrigatório" error is reported in the operator's words.
PARAM_PARA_CAMPO = {
    "birthdate": "data_nascimento",
    "nome_mae": "nome_mae",
    "nome_pai": "nome_pai",
    "rg": "rg",
    "genero": "genero",
    "nome": "nome",
    "nome_completo": "nome",
    "razao_social": "nome",
    "tipo_documento": "documento_identificacao",
    "documento": "documento_identificacao",
    "cin": "rg",
    "endereco": "endereco",
    "telefone": "telefone",
    "tipo_telefone": "telefone",
}

#: The GOV.BR login pairs are exactly the secret params.
_PARAMS_LOGIN_GOVBR = SEGREDOS_DE_PARAMS


def campos_faltantes(config: dict, consulta: dict) -> list[str]:
    """The consulta fields `config` declares as required (`requer_campos`)
    for this consulta's `tipo_documento` that are empty."""
    exigidos = (config.get("requer_campos") or {}).get(consulta.get("tipo_documento"), ())
    return [c for c in exigidos if not consulta.get(c)]


def _juntar(itens: list[str]) -> str:
    return itens[0] if len(itens) == 1 else f"{', '.join(itens[:-1])} e {itens[-1]}"


def msg_falta_dados(campos: list[str], nome: Optional[str]) -> str:
    """`Falta data de nascimento de <nome> — preencha no cadastro ou envie um
    documento`. `campos` are consulta fields (unknown names are quoted)."""
    rotulos = list(dict.fromkeys(ROTULO_CAMPO.get(c, f"'{c}'") for c in campos)) or ["dado obrigatório"]
    alvo = f" de {nome}" if nome else ""
    return f"{_FALTA_PREFIXO}{_juntar(rotulos)}{alvo}{_FALTA_SUFIXO}"


def _tem_email_envio(org_id: Optional[str]) -> bool:
    return bool(org_id and resolve_key(INFOSIMPLES_EMAIL_ENVIO, org_id))


#: `requer_credencial` value → (is it configured for the org?, the cell
#: message, the pendência kind). ONE table: the pre-call check, the cell's
#: `tipo_de_pendencia` and the guia catalog all read it.
CREDENCIAIS: dict[str, tuple[Any, str, str]] = {
    CREDENCIAL_GOVBR: (
        lambda org_id: govbr_login(org_id) is not None, MSG_REQUER_GOVBR, PENDENCIA_CREDENCIAL_GOVBR,
    ),
    CREDENCIAL_EMAIL_ENVIO: (_tem_email_envio, MSG_REQUER_EMAIL_ENVIO, PENDENCIA_CREDENCIAL_EMAIL),
}


def credenciais_exigidas(config: dict) -> tuple[str, ...]:
    """`requer_credencial` as a tuple — one org credential or several."""
    valor = config.get("requer_credencial") or ()
    return (valor,) if isinstance(valor, str) else tuple(valor)


#: A company whose head office's municipality is not known. Never guessed.
PENDENCIA_SEDE_EMPRESA = "sede_empresa"
MSG_FALTA_SEDE = (
    "Falta o município/UF da sede da empresa (não encontrado no cadastro público do CNPJ) — "
    "peça de novo mais tarde ou envie o PDF manualmente"
)

#: The pedido is made and the certidão comes by e-mail: a person attaches it.
PENDENCIA_AGUARDANDO_EMAIL = "aguardando_email_tjsp"
_EMAIL_PREFIXO = "Pedido feito no e-Proc nº "
_EMAIL_SUFIXO = " — o TJSP envia a certidão por e-mail; anexe o PDF aqui quando chegar"


def msg_aguardando_email(numero: str, dia: str) -> str:
    return f"{_EMAIL_PREFIXO}{numero} em {dia}{_EMAIL_SUFIXO}"


def pendencia_pre_chamada(config: dict, consulta: dict) -> Optional[str]:
    """The pt-BR message when `config`'s tipo cannot be emitted for this
    consulta — an org credential or a party field it declares is missing —
    so InfoSimples must NOT be called. `None` = go ahead."""
    for credencial in credenciais_exigidas(config):
        configurada, mensagem, _ = CREDENCIAIS[credencial]
        if not configurada(consulta.get("org_id")):
            return mensagem
    faltam = campos_faltantes(config, consulta)
    if faltam:
        return msg_falta_dados(faltam, consulta.get("nome"))
    if (
        config.get("requer_sede") and consulta.get("tipo_documento") == "cnpj"
        and not (consulta.get("sede_municipio") and consulta.get("sede_uf"))
    ):
        return MSG_FALTA_SEDE
    return None


def _falha_da_origem(raw_response: Any) -> Optional[str]:
    """The response's lower-cased error text when it is an InfoSimples
    failure (600-798), else `None`."""
    if not isinstance(raw_response, dict):
        return None
    code = raw_response.get("code")
    if not isinstance(code, int) or code not in range(600, 799):
        return None
    textos = [raw_response.get("code_message")] + list(raw_response.get("errors") or [])
    return " ".join(t for t in textos if isinstance(t, str)).lower()


def e_erro_login_govbr(raw_response: Any) -> bool:
    """Is this InfoSimples failure one that names the GOV.BR login params?

    The class guard behind `requer_credencial`: the provider can start
    demanding a login on a tipo whose config does not declare it (F112,
    `cnd_fazenda_sp` — as a 606 AND as a 604 "passou a exigir autenticação
    via GOV.BR"). Such a failure is a credential pendência, never an error.
    """
    blob = _falha_da_origem(raw_response)
    return blob is not None and any(m in blob for m in _PARAMS_LOGIN_GOVBR)


#: Vendor/account-level refusals (prod 2026-11: 257 CENPROT calls answered 615 "API
#: pausada", 19 answered 603 "sem saldo"). The same request fails the same way
#: seconds later, so retrying only burns ~6s of backoff per call and — for 608 —
#: makes the source's own rate limit worse. The operator gets a pt-BR reason
#: instead of the vendor's English-ish `code_message`; the raw response stays
#: on the row (`api_response`) for support.
MSG_SEM_SALDO = (
    "Saldo da conta InfoSimples esgotado — avise o administrador para recarregar. "
    "Enquanto isso, envie o PDF manualmente"
)
MSG_TOKEN_RECUSADO = (
    "A InfoSimples recusou o token do escritório (inativo ou com limite de uso) — "
    "revise em Configurações → Chaves de API ou envie o PDF manualmente"
)
MSG_API_PAUSADA = (
    "A InfoSimples pausou temporariamente esta consulta por instabilidade na fonte — "
    "tente de novo mais tarde ou envie o PDF manualmente"
)
MSG_MUITAS_TENTATIVAS = (
    "A fonte recusou por excesso de tentativas para este CPF/CNPJ — "
    "aguarde alguns minutos antes de tentar de novo"
)


def falha_de_conta_ou_fonte(raw_response: Any) -> Optional[str]:
    """The pt-BR operator message when this InfoSimples failure is an
    account/vendor-level refusal that a retry cannot fix (603 sem saldo /
    token recusado, 615 "API pausada", 608 excesso de tentativas), else `None`.

    A plain 615 WITHOUT the "pausada" text (the source is momentarily down) is
    NOT here: that one can clear within the retry window.
    """
    blob = _falha_da_origem(raw_response)
    if blob is None:
        return None
    code = raw_response.get("code")
    if code == 603:
        return MSG_SEM_SALDO if "saldo" in blob else MSG_TOKEN_RECUSADO
    if code == 615 and "pausada" in blob:
        return MSG_API_PAUSADA
    if code == 608:
        return MSG_MUITAS_TENTATIVAS
    return None


def e_erro_parametro_obrigatorio(raw_response: Any) -> bool:
    """Is this InfoSimples failure a "required parameter not sent" (606
    "Parâmetros obrigatórios não foram enviados" / "o parâmetro 'x' é
    obrigatório" / "são necessários os seguintes parâmetros adicionais")?

    The class guard behind `requer_campos` (F113): missing data never appears
    on a retry, so it is a party-data pendência, never an error.
    """
    if isinstance(raw_response, dict) and raw_response.get("code") == 606:
        return True
    blob = _falha_da_origem(raw_response)
    return blob is not None and any(
        m in blob for m in ("obrigatório", "obrigatorio", "parâmetros adicionais", "parametros adicionais")
    )


def params_exigidos_no_erro(raw_response: Any) -> list[str]:
    """The quoted parameter names a "required parameter" failure lists
    (`'birthdate'`, `'nome_mae'`), GOV.BR login names excluded."""
    if not isinstance(raw_response, dict):
        return []
    textos = [raw_response.get("code_message")] + list(raw_response.get("errors") or [])
    nomes = re.findall(r"'([A-Za-z_][A-Za-z0-9_]*)'", " ".join(t for t in textos if isinstance(t, str)))
    return [n for n in dict.fromkeys(nomes) if n not in _PARAMS_LOGIN_GOVBR]


def campos_do_erro(raw_response: Any) -> list[str]:
    """`params_exigidos_no_erro`, in consulta-field terms (unmapped names kept)."""
    return list(dict.fromkeys(PARAM_PARA_CAMPO.get(p, p) for p in params_exigidos_no_erro(raw_response)))


def tipo_de_pendencia(row: Optional[dict]) -> Optional[str]:
    """Which pendência this resultado row is parked on (`credencial_govbr` |
    `credencial_email` | `dados_parte` | `sede_empresa` |
    `aguardando_email_tjsp`), or `None`. Pending for a reason a human fixes — never an
    error. Recognised by the status + the message shape this module writes."""
    if not row or row.get("status") != "pendente":
        return None
    msg = row.get("erro_mensagem") or ""
    for _, mensagem, pendencia in CREDENCIAIS.values():
        if msg == mensagem:
            return pendencia
    if msg.startswith(_FALTA_PREFIXO) and msg.endswith(_FALTA_SUFIXO):
        return PENDENCIA_DADOS_PARTE
    if msg == MSG_FALTA_SEDE:
        return PENDENCIA_SEDE_EMPRESA
    if msg.startswith(_EMAIL_PREFIXO) and msg.endswith(_EMAIL_SUFIXO):
        return PENDENCIA_AGUARDANDO_EMAIL
    return None


def e_pendencia(row: Optional[dict]) -> bool:
    """Is this resultado row parked on a pendência (credential or party data)?"""
    return tipo_de_pendencia(row) is not None


PARAM_BUILDERS = {
    "govbr": _build_params_govbr,
    "cnd_federal": _build_params_cnd_federal,
    "trf3_sp": _build_params_trf3_sp,
    "trf3": _build_params_trf3,
    "trt2_digital": _build_params_trt2_digital,
    "trt2_fisico": _build_params_trt2_fisico,
    "simples": _build_params_simples,
    "tjsp": _build_params_tjsp,
    "tjsp_obter": _build_params_tjsp_obter,
    "tjsp_eproc": _build_params_tjsp_eproc,
}


# --------------- Structured-field parsers ---------------
#
# `parse_fn` mirrors `params_fn`'s shape: a name on the config row, dispatched
# through a dict, so every type declares WHICH reader applies to its
# response rather than the pipeline guessing. All nine API types share the
# same reader today ("padrao") because they are all the same family of
# InfoSimples "situação fiscal/judicial" lookups.


def _parse_date_br(value: Any) -> Optional[str]:
    """`"dd/mm/yyyy"` (InfoSimples' own date format) → ISO `"yyyy-mm-dd"`.

    `None` for anything else, INCLUDING an already-ISO string — no field
    observed in these responses has ever used one, so accepting it would
    silently mask a format InfoSimples actually changed rather than one this
    parser correctly declines to guess at.
    """
    if not isinstance(value, str) or not value.strip():
        return None
    # Some endpoints print the emission as a datetime ("dd/mm/yyyy HH:MM:SS");
    # the date part is the emission date, the time is dropped.
    texto = value.strip()
    try:
        m = _DATA_BR_RE.match(texto)
        if m:
            return datetime.strptime(m.group(1), "%d/%m/%Y").date().isoformat()
        m = _DATA_ISO_RE.match(texto)
        if m:
            return datetime.strptime(m.group(1), "%Y-%m-%d").date().isoformat()
    except ValueError:
        return None
    return None


_DATA_BR_RE = re.compile(r"^(\d{2}/\d{2}/\d{4})(?:[\sT,].*)?$")
#: ISO date or datetime ("2026-10-10T08:16:49.000-03:00"): the leading date is
#: already the local date of the offset it carries.
_DATA_ISO_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:[T ].*)?$")

#: Field names InfoSimples uses for the certidão's own number / emission /
#: validity across the endpoints, most specific first.
_NUMERO_KEYS = (
    "numero_controle", "codigo_controle", "numero_certidao", "certidao_numero",
    "certidao_codigo", "numero", "numero_documento", "codigo_autenticidade",
    "codigo_validacao", "codigo_verificacao",
)
_EMISSAO_KEYS = (
    "emissao_data", "data_emissao", "emissao", "data_emissao_certidao",
    "emitida_em", "emissao_datahora", "expedicao_datahora", "data_hora_emissao",
    "data_consulta",
)
_VALIDADE_KEYS = ("validade_data", "data_validade", "validade", "validade_prorrogada")


def _primeiro_numero(item: dict) -> Optional[str]:
    """First non-empty number-like value; an int (a bare certidão number) is
    stringified rather than dropped."""
    for chave in _NUMERO_KEYS:
        valor = item.get(chave)
        if isinstance(valor, bool):
            continue
        if isinstance(valor, int):
            valor = str(valor)
        if isinstance(valor, str) and valor.strip():
            return valor.strip()
    return None


def _primeira_data(item: dict, chaves: tuple[str, ...]) -> Optional[str]:
    for chave in chaves:
        iso = _parse_date_br(item.get(chave))
        if iso:
            return iso
    return None


def _parse_resultado_padrao(raw_response: dict) -> dict:
    """Best-effort structured read of an InfoSimples response's `data[0]`.

    Deliberately narrow: only `numero`/`emitida_em`/`validade_ate`, off the
    handful of field names InfoSimples uses across these endpoints
    (`numero_controle`/`codigo_controle`/`numero_certidao`/`numero`,
    `emissao_data`/`data_emissao`/`data_consulta`, `data_validade`/`validade`).

    It does NOT guess `resultado`. A `code=200` response can be a negativa OR
    a positiva PDF depending on what the DOCUMENT itself says — this module
    has no verified per-endpoint field mapping that tells them apart, and
    InfoSimples' own field names are not consistent enough across all of them to
    risk one. Guessing would write a confident-looking WRONG verdict onto a
    due-diligence screen, which is worse than leaving it undetermined for
    `service._analyze_estrutura_with_ai` (which at least reads the actual
    document text) or a human's `PATCH /resultados/{id}`. See
    `parse_resultado` for the one case (`nada_consta`) that IS unambiguous.
    """
    data = (raw_response or {}).get("data") or []
    if not data or not isinstance(data[0], dict):
        return {}
    item = data[0]
    out: dict = {}
    numero = _primeiro_numero(item)
    if numero:
        out["numero"] = numero
    # `emissao_data` is what Receita/PGFN actually returns (prod 2026-10);
    # the other names cover the remaining endpoints.
    emitida = _primeira_data(item, _EMISSAO_KEYS)
    if emitida:
        out["emitida_em"] = emitida
    validade = _primeira_data(item, _VALIDADE_KEYS)
    if validade:
        out["validade_ate"] = validade
    return out


def emissao_pela_consulta(raw_response: Optional[dict]) -> Optional[str]:
    """ISO date the live consulta ran (`header.requested_at`, local date) — the
    emission date of a certidão issued AT QUERY TIME whose response names no
    emission key at all (TRF3). Last deterministic fallback, live results only
    (a manual upload has no `api_response`); `None` when absent/unparseable."""
    header = (raw_response or {}).get("header")
    if not isinstance(header, dict):
        return None
    return _parse_date_br(header.get("requested_at"))


def _cenprot_protocolo_date(protocolo: Any) -> Optional[str]:
    """The CENPROT protocol number's own date prefix, `YYMMDD` (20YY).

    A CENPROT 200 ("protests found") `data[0]` carries no `data_emissao` /
    `data_consulta` field at all — verified against this module's own
    fixtures (`tests/modules/test_certidoes_service.py`, 2026-09-15) — only
    `protocolo_consulta`, whose first six digits ARE the date the consulta
    ran, per InfoSimples' own numbering for this endpoint. This is "the
    consulta/protocol date" the office named as an acceptable substitute for
    a printed emission date on a source that has no such date itself (see
    `_parse_resultado_cenprot`).

    `None` on anything that does not look like that shape — a malformed or
    unexpectedly-shaped protocol must fall through to "undetermined", never
    a guessed date."""
    # NOC-REMEDIATE[cenprot-protocolo-data]: the CENPROT SITE's 10-digit
    # protocol is NOT date-prefixed (0/13 text-layer files parse as YYMMDD,
    # cenprot.py header); if InfoSimples' protocolo_consulta is that number,
    # this yields a wrong date or None for every live CENPROT — verify on one
    # real 200 response and drop the fallback if so. — 2026-10-03
    if not isinstance(protocolo, str) or len(protocolo) < 6 or not protocolo[:6].isdigit():
        return None
    try:
        return datetime.strptime(protocolo[:6], "%y%m%d").date().isoformat()
    except ValueError:
        return None


def _cenprot_cartorios(item: dict) -> Optional[list[tuple[str, dict]]]:
    """`ieptb/protestos` `data[0].cartorios` as `[(UF, cartório), ...]`, or
    `None` when the field is absent or not the documented `{UF: [cartório]}`."""
    cartorios = item.get("cartorios")
    if not isinstance(cartorios, dict):
        return None
    saida: list[tuple[str, dict]] = []
    for uf, lista in cartorios.items():
        if not isinstance(lista, list):
            return None
        saida.extend((str(uf), c) for c in lista if isinstance(c, dict))
    return saida


def _cenprot_titulos(item: dict) -> Optional[int]:
    """How many protested titles `ieptb/protestos` reports, or `None` when the
    response does not say it unambiguously.

    `quantidade_titulos` is the source's own count; when it is absent the
    protests listed under `cartorios` are counted instead. A count that
    CONTRADICTS the cartórios (zero titles, yet a cartório listing protests —
    or the reverse) is undetermined: a due-diligence verdict is never picked
    between two halves of one answer that disagree."""
    cartorios = _cenprot_cartorios(item)
    listados = None
    if cartorios is not None:
        listados = sum(
            len(c["protestos"]) if isinstance(c.get("protestos"), list) else int(c.get("quantidade") or 0)
            for _, c in cartorios
        )
    quantidade = item.get("quantidade_titulos")
    if isinstance(quantidade, bool):
        quantidade = None
    if isinstance(quantidade, str) and quantidade.strip().isdigit():
        quantidade = int(quantidade.strip())
    if isinstance(quantidade, int):
        if listados is not None and (quantidade == 0) != (listados == 0):
            return None
        return quantidade
    return listados


def _valor_protesto(protesto: dict) -> Optional[Decimal]:
    valor = protesto.get("valor")
    if isinstance(valor, bool) or valor is None:
        return None
    try:
        return Decimal(str(valor).strip())
    except InvalidOperation:
        return None


def _brl(valor: Decimal) -> str:
    inteiro, _, centavos = f"{valor.quantize(Decimal('0.01')):,.2f}".partition(".")
    return f"R$ {inteiro.replace(',', '.')},{centavos}"


def resumo_cenprot(raw_response: Optional[dict]) -> Optional[str]:
    """One pt-BR line the operator reads instead of an AI summary: how many
    titles, in how many cartórios / which UFs, the total value and when the
    consulta ran — all straight from the source. `None` when the response is
    not the documented `ieptb/protestos` shape (the generic path applies).

    A total is printed only when EVERY listed protest carries a readable
    `valor`; otherwise the line says the source did not inform it (a partial
    sum would understate the exposure)."""
    data = (raw_response or {}).get("data") or []
    if not data or not isinstance(data[0], dict):
        return None
    item = data[0]
    titulos = _cenprot_titulos(item)
    if titulos is None:
        return None
    quando = item.get("consulta_datahora") or item.get("consulta_data")
    sufixo = f" Consulta de {quando}." if isinstance(quando, str) and quando.strip() else ""
    if titulos == 0:
        return f"CENPROT (IEPTB): nenhum título protestado.{sufixo}"
    cartorios = _cenprot_cartorios(item) or []
    ufs = ", ".join(sorted({uf for uf, _ in cartorios}))
    protestos = [p for _, c in cartorios for p in (c.get("protestos") or []) if isinstance(p, dict)]
    valores = [_valor_protesto(p) for p in protestos]
    if protestos and all(v is not None for v in valores):
        total = f"total {_brl(sum(valores, Decimal(0)))}"  # type: ignore[arg-type] — all non-None
    else:
        total = "valor total não informado pela fonte"
    onde = f" em {len(cartorios)} cartório(s) — {ufs} —" if cartorios else " —"
    return f"CENPROT (IEPTB): {titulos} título(s) protestado(s){onde} {total}.{sufixo}"


def _parse_resultado_cenprot(raw_response: dict) -> dict:
    """CENPROT's reader, for both response shapes this tipo has stored.

    `ieptb/protestos` (live since 2026-12-18): the source states its own
    verdict in its count — `quantidade_titulos == 0` (no cartório listed) IS a
    negativa, any title IS a positiva (`_cenprot_titulos`; a self-
    contradicting or missing count stays undetermined). `emitida_em` is the
    day the consulta ran (`consulta_data` / `consulta_datahora`) — a protest
    search has no other emission date. No protocol number exists in this
    response, so `numero` is never set from it (the text reader may still
    find one printed on the receipt).

    NOC-REMEDIATE[cenprot-ieptb-resposta-real]: built from the documented 200
    example (docs ieptb/protestos, 2026-12-18), no live call observed yet —
    confirm on the first real emission that `quantidade_titulos` /
    `cartorios` / `consulta_data` arrive as documented and whether the receipt
    prints a protocol the contract's "protocolo nº" can cite. — 2026-12-18

    Legacy `cenprot-sp/protestos` answers (stored before the switch, re-read
    through `config_para_leitura`): `_parse_resultado_padrao` plus the
    `protocolo_consulta` date prefix (`_cenprot_protocolo_date`)."""
    out = _parse_resultado_padrao(raw_response)
    data = (raw_response or {}).get("data") or []
    if not data or not isinstance(data[0], dict):
        return out
    item = data[0]
    if "emitida_em" not in out:
        emitida = _primeira_data(item, ("consulta_data", "consulta_datahora"))
        if emitida:
            out["emitida_em"] = emitida
    if "cartorios" in item or "quantidade_titulos" in item:
        titulos = _cenprot_titulos(item)
        if titulos is not None:
            out["resultado"] = "negativa" if titulos == 0 else "positiva"
        return out
    if "emitida_em" not in out:
        derived = _cenprot_protocolo_date(item.get("protocolo_consulta"))
        if derived:
            out["emitida_em"] = derived
    return out


# --------------- Certidão Única de Débitos (SP): parser + service window ---------------

#: `sefaz/sp/certidao-debitos` field names for the certificate's own number:
#: the Única prints a "Código de controle" (XXXX.XXXX.XXXX.XXXX) as its number
#: — `certidao_codigo` is the documented field (docs: `certidao_codigo`,
#: `numero`; both carry it in the published example). Most specific first.
_NUMERO_KEYS_UNICA_SP = ("certidao_codigo", "codigo_controle", "numero_controle")


def _parse_resultado_unica_sp(raw_response: dict) -> dict:
    """`_parse_resultado_padrao` plus the two things THIS endpoint documents.

    - The certificate's number is its "Código de controle": `certidao_codigo`
      wins over the bare `numero`.
    - The source states its own verdict in two booleans: `certidao_negativa`
      and `conseguiu_emitir_certidao_negativa`. BOTH `True` is the source
      saying "negativa" — the one unambiguous signal, like a 612 elsewhere.
      Anything else (a refusal, a positive, a boolean we did not expect) is
      left UNDETERMINED for the printed-text reader / a human, never guessed.

    NOC-REMEDIATE[certidao-unica-resposta-real]: the live response of the
    UNIFIED certificate (after the 2026-10 SIDEB change) was not observed —
    the field names are the documented ones; confirm on the first real
    emission (numero/emitida_em/validade_ate filled, `resultado` read). — 2026-12-08
    """
    out = _parse_resultado_padrao(raw_response)
    data = (raw_response or {}).get("data") or []
    if not data or not isinstance(data[0], dict):
        return out
    item = data[0]
    for chave in _NUMERO_KEYS_UNICA_SP:
        valor = item.get(chave)
        if isinstance(valor, str) and valor.strip():
            out["numero"] = valor.strip()
            break
    if item.get("certidao_negativa") is True and item.get("conseguiu_emitir_certidao_negativa") is True:
        out["resultado"] = "negativa"
    return out


#: America/Sao_Paulo has been a fixed UTC-3 since the 2019 end of DST. A fixed
#: offset rather than `zoneinfo`: no tzdata dependency inside the container.
FUSO_SAO_PAULO = timezone(timedelta(hours=-3), "America/Sao_Paulo")

#: `config["janela_atendimento"]` -> when the SOURCE answers. SIDEB (the
#: Certidão Única de Débitos): business days 06:00-21:00 São Paulo time
#: (docs sefaz/sp/certidao-debitos). National holidays are not modelled: a
#: holiday call is a source failure like any other.
JANELAS_ATENDIMENTO: dict[str, dict] = {
    "sideb": {"dias_uteis": (0, 1, 2, 3, 4), "abre": time(6, 0), "fecha": time(21, 0)},
}

_DIAS_SEMANA = ("segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo")


def _janela_do(config: dict) -> Optional[dict]:
    nome = config.get("janela_atendimento")
    return JANELAS_ATENDIMENTO[nome] if nome else None


def _em_sao_paulo(agora: Optional[datetime]) -> datetime:
    agora = agora or datetime.now(timezone.utc)
    if agora.tzinfo is None:
        raise ValueError("janela de atendimento: `agora` precisa ter fuso horário")
    return agora.astimezone(FUSO_SAO_PAULO)


def janela_aberta(config: dict, agora: Optional[datetime] = None) -> bool:
    """Does the source answer right now? `True` for a tipo with no window."""
    janela = _janela_do(config)
    if janela is None:
        return True
    local = _em_sao_paulo(agora)
    return local.weekday() in janela["dias_uteis"] and janela["abre"] <= local.time() < janela["fecha"]


def proxima_abertura(config: dict, agora: Optional[datetime] = None) -> Optional[datetime]:
    """The next moment the window opens (São Paulo time), or `None` when the
    tipo has no window or is open now."""
    janela = _janela_do(config)
    if janela is None or janela_aberta(config, agora):
        return None
    local = _em_sao_paulo(agora)
    dia = local.date()
    if local.weekday() in janela["dias_uteis"] and local.time() < janela["abre"]:
        return datetime.combine(dia, janela["abre"], tzinfo=FUSO_SAO_PAULO)
    for _ in range(8):
        dia += timedelta(days=1)
        if dia.weekday() in janela["dias_uteis"]:
            return datetime.combine(dia, janela["abre"], tzinfo=FUSO_SAO_PAULO)
    raise ValueError("janela de atendimento sem nenhum dia útil")  # pragma: no cover - config error


def msg_aguardando_janela(config: dict, agora: Optional[datetime] = None) -> str:
    """The cell message while a call waits for the source's window (never an
    error, never billed)."""
    abre = proxima_abertura(config, agora)
    quando = (
        f"{_DIAS_SEMANA[abre.weekday()]}, {abre:%d/%m} às {abre:%H}h" if abre else "o próximo horário de atendimento"
    )
    return (
        "A SEFAZ-SP só atende em dias úteis, das 06h às 21h (horário de Brasília) — "
        f"a emissão é retomada sozinha em {quando}"
    )


PARSE_BUILDERS = {
    "padrao": _parse_resultado_padrao,
    "cenprot": _parse_resultado_cenprot,
    "unica_sp": _parse_resultado_unica_sp,
}


def parse_resultado(config: dict, fetch_result: dict) -> dict:
    """The structured-field patch derivable straight from `_fetch_certidao`'s
    own return shape, with NO AI call.

    `nada_consta` (InfoSimples code 612 — "no record at the source") is the
    one unambiguous signal this module has: for a negative-certificate
    lookup, no record found IS a negativa. Every other field is read off
    `raw_response` by the type's own `parse_fn`; `resultado` specifically is
    left for `service._analyze_estrutura_with_ai` or a human when the parser
    cannot say — see `_parse_resultado_padrao`'s docstring for why guessing
    it is worse than leaving it undetermined.
    """
    if fetch_result.get("nada_consta"):
        return {"resultado": "negativa"}
    parser = PARSE_BUILDERS.get(config.get("parse_fn", ""))
    if not parser:
        return {}
    return parser(fetch_result.get("raw_response") or {})


#: `tipo` → its config row. Built once; every lookup in the pipeline goes
#: through it rather than re-scanning the list per resultado.
CONFIG_BY_TIPO: dict[str, dict] = {c["tipo"]: c for c in CERTIDOES_CONFIG}


def config_para_leitura(tipo: Optional[str]) -> Optional[dict]:
    """The config used to RE-READ a stored `api_response`: an emitted type, or a
    retired one (a certificate already on file keeps its own parser). Never
    used to call InfoSimples — that is `config_for`, which answers `None` for a
    retired type so nothing is fetched (or billed) for it."""
    return CONFIG_BY_TIPO.get(tipo) or CONFIG_APOSENTADA_BY_TIPO.get(tipo)


def configs_solicitaveis(*, com_tjsp: bool = True) -> list[dict]:
    """The types a NEW automatic emission may ask for: every automated one
    except the legacy generic `tjsp`; `com_tjsp=False` leaves the TJSP out."""
    return [
        c for c in CERTIDOES_CONFIG
        if c["tipo"] != TJSP_TIPO and (com_tjsp or c["tipo"] not in TIPOS_TJSP_SOLICITAVEIS)
    ]


def status_inicial(config: dict) -> str:
    """The status a REQUESTED resultado is born with. A two-step type goes
    straight to `na_fila`: its `pendente` rows are upload slots nobody asked
    the court about, and must never turn into a billed pedido."""
    return "na_fila" if config.get("pedido") else "pendente"


def get_certidoes_tipos() -> list[dict]:
    """Return the list of available certificate types for the frontend."""
    return [
        {"tipo": c["tipo"], "nome": c["nome"], "ordem": c["ordem"]}
        for c in CERTIDOES_CONFIG
    ]


def get_manual_tipos() -> list[dict]:
    """The manual-upload-only certidão types — Serasa, FGTS —
    as a catalogue SEPARATE from `get_certidoes_tipos()`.

    See `MANUAL_TIPOS_CONFIG`'s own comment for why these are not folded into
    the nine-item automated catalogue.
    """
    return [
        {"tipo": c["tipo"], "nome": c["nome"], "ordem": c["ordem"]}
        for c in MANUAL_TIPOS_CONFIG
    ]


#: The "Levantamento de Certidões" card tab's MATRIX row order — the FIXED
#: set (owner rule, 2026-09-24: "Rows 5.1-5.13 stay fixed"), the Excel
#: source's Nº 5.1-5.13, its own PT-BR labels (some abbreviated compared to
#: `CERTIDOES_CONFIG`'s/`MANUAL_TIPOS_CONFIG`'s emission-checklist `nome`,
#: on purpose: a due-diligence spreadsheet reader and an emission operator
#: read different registers of the same fact). This is a DISPLAY/ORDERING
#: concern separate from `ordem` (the emission checklist's own order,
#: `CERTIDOES_CONFIG`'s 1-10 / `MANUAL_TIPOS_CONFIG`'s 11-14) — the matriz's
#: row 5.7/5.8 (TJSP e-SAJ/e-PROC) sit right after 5.6, while their `ordem`
#: is 12/13; two registries reading the SAME `tipo` key in a different
#: sequence for a different screen, never re-deriving each other.
#:
#: Rows 5.14, 5.15, ... are CUSTOM per-card rows (migration 170,
#: `card_hub.certidoes_matriz_linhas_service`) — NOT in this fixed list;
#: `card_hub.certidoes_matriz_service.montar_matriz` appends them live.
MATRIZ_LINHAS = [
    {"tipo": "cnd_federal", "linha": "5.1", "rotulo": "Receita Federal"},
    {"tipo": "trf3_sp", "linha": "5.2", "rotulo": "Justiça Federal – 1ª instância"},
    {"tipo": "trf3", "linha": "5.3", "rotulo": "Justiça Federal – 2ª instância"},
    {"tipo": "trt2_digital", "linha": "5.4", "rotulo": "Ação trabalhista digital"},
    {"tipo": "trt2_fisico", "linha": "5.5", "rotulo": "Ação trabalhista física"},
    {"tipo": "cnd_trabalhista_tst", "linha": "5.6", "rotulo": "Débito trabalhista (CNDT)"},
    {"tipo": "tjsp_esaj", "linha": "5.7", "rotulo": "TJSP – e-SAJ"},
    {"tipo": "tjsp_eproc", "linha": "5.8", "rotulo": "TJSP – e-Proc"},
    {"tipo": "serasa", "linha": "5.9", "rotulo": "SERASA"},
    {"tipo": "cenprot", "linha": "5.10", "rotulo": "CENPROT"},
    # One row where 5.11 "Débitos não inscritos" + 5.12 "Dívida ativa" stood
    # (Resolução Conjunta SFP/PGE nº 1/2026). 5.12 is deliberately left unused:
    # the numbers are the owner's — FGTS stays 5.13.
    {"tipo": "certidao_unica_sp", "linha": "5.11", "rotulo": "Certidão Única de Débitos (SP)"},
    {"tipo": "fgts_regularidade", "linha": "5.13", "rotulo": "Regularidade do FGTS (empresas)"},
]


def aplicavel_a_tipo_documento(tipo: str, tipo_documento: str) -> bool:
    """Does the manual type `tipo` fan out onto a `tipo_documento`
    ('cpf'/'cnpj') consulta? Automated `CERTIDOES_CONFIG` types have no
    per-type restriction (every one applies to both) — only `MANUAL_TIPOS_
    CONFIG` rows carry an `aplicavel_a`, defaulting to both when absent
    (`serasa`→cpf-only, `fgts_regularidade`→cnpj-only; see that config's own
    comment). Unknown `tipo` → True (never silently drop a resultado the
    caller already knows about over a registry miss)."""
    config = MANUAL_CONFIG_BY_TIPO.get(tipo)
    if config is None:
        return True
    return tipo_documento in config.get("aplicavel_a", ("cpf", "cnpj"))


def config_for(tipo: str) -> Optional[dict]:
    """The config row for `tipo`, or `None` when the registry has no such type.

    `None` is a real answer, not a swallowed error: a `certidao_resultados` row
    can outlive a type that was removed from the registry, and the callers
    treat that as "skip this one" rather than crashing the whole consulta.

    Only the nine AUTOMATED types — `manual_config_for` is the manual-type
    sibling, kept separate because a manual type has no `endpoint`/
    `params_fn` and every existing caller of THIS function (`processar_
    consulta`, the TJSP scheduler) means "is there an API call to make".
    """
    return CONFIG_BY_TIPO.get(tipo)


def manual_config_for(tipo: str) -> Optional[dict]:
    """The manual-type config row for `tipo`, or `None`."""
    return MANUAL_CONFIG_BY_TIPO.get(tipo)


# --------------- Requirements catalog (guia de documentos) ---------------

#: The two consulta document kinds every requirement is declared for.
TIPOS_DOCUMENTO_CONSULTA: tuple[str, ...] = ("cpf", "cnpj")

FONTE_INFOSIMPLES = "infosimples"
FONTE_MANUAL = "manual"


def rotulo_campo(campo: str) -> str:
    """`ROTULO_CAMPO`, capitalised for a standalone label ("Data de nascimento")."""
    rotulo = ROTULO_CAMPO.get(campo, campo)
    return rotulo[:1].upper() + rotulo[1:]


def _requisitos_de(config: dict, documentos: tuple[str, ...]) -> list[dict]:
    exigidos = config.get("requer_campos") or {}
    return [
        {
            "documento": doc,
            "campos": [{"campo": c, "rotulo": rotulo_campo(c)} for c in exigidos.get(doc, ())],
        }
        for doc in documentos
    ]


def _observacao(config: dict) -> Optional[str]:
    partes = []
    if CREDENCIAL_GOVBR in credenciais_exigidas(config):
        partes.append("Requer login GOV.BR do escritório")
    if config.get("observacao"):
        partes.append(config["observacao"])
    if config.get("segunda_via_fallback"):
        partes.append("Se a origem recusar a emissão nova, busca a 2ª via ainda válida")
    return " · ".join(partes) or None


def requisitos_catalogo() -> list[dict]:
    """Every certidão type — automatic (`CERTIDOES_CONFIG`) and manual
    (`MANUAL_TIPOS_CONFIG`) — with what it needs before it can be requested:
    per `cpf`/`cnpj`, the party fields (`requer_campos`, the SAME declaration
    `pendencia_pre_chamada` enforces) and the org credential. Ordered like the
    matriz (`MATRIZ_LINHAS`), then the remaining types by `ordem`. A manual
    type has no fields: its PDF is sent by hand. `linha` is `None` for a type
    outside the fixed matriz (`tjsp`)."""
    linhas = {l["tipo"]: l for l in MATRIZ_LINHAS}
    automaticos = [(c, FONTE_INFOSIMPLES, TIPOS_DOCUMENTO_CONSULTA) for c in CERTIDOES_CONFIG]
    manuais = [
        (c, FONTE_MANUAL, tuple(c.get("aplicavel_a", TIPOS_DOCUMENTO_CONSULTA))) for c in MANUAL_TIPOS_CONFIG
    ]
    ordem_matriz = {l["tipo"]: i for i, l in enumerate(MATRIZ_LINHAS)}
    todos = sorted(
        automaticos + manuais,
        key=lambda t: (ordem_matriz.get(t[0]["tipo"], len(ordem_matriz)), t[0]["ordem"]),
    )
    saida = []
    for config, fonte, documentos in todos:
        linha = linhas.get(config["tipo"])
        observacao = _observacao(config)
        if fonte == FONTE_MANUAL:
            observacao = " · ".join(filter(None, ["Envio manual do PDF (sem emissão automática)", observacao]))
        saida.append({
            "tipo": config["tipo"],
            "linha": linha["linha"] if linha else None,
            "rotulo": linha["rotulo"] if linha else config["nome"],
            "fonte": fonte,
            "requisitos": _requisitos_de(config, documentos),
            # The contract's `credencial` names only the GOV.BR login; TJSP's
            # delivery e-mail is said in `observacao` (its `observacao` key).
            "credencial": CREDENCIAL_GOVBR if CREDENCIAL_GOVBR in credenciais_exigidas(config) else None,
            "observacao": observacao,
        })
    return saida


MARCADOR_REQUISITOS_INICIO = "<!-- AUTOGEN:certidoes-requisitos:begin -->"
MARCADOR_REQUISITOS_FIM = "<!-- AUTOGEN:certidoes-requisitos:end -->"


def renderizar_tabela_requisitos() -> str:
    """The per-tipo requirements table of `KB § INTEGRATIONS/infosimples-
    certidoes.md`, generated from `CERTIDOES_CONFIG` (pinned byte-for-byte by
    `tests/modules/test_certidoes_requisitos.py`)."""
    def campos(config: dict, doc: str) -> str:
        exigidos = (config.get("requer_campos") or {}).get(doc, ())
        return ", ".join(f"`{c}`" for c in exigidos) or "—"

    linhas = [
        "| Tipo | Endpoint | CPF exige | CNPJ exige | Credencial do escritório | Evidência |",
        "|---|---|---|---|---|---|",
    ]
    for c in CERTIDOES_CONFIG:
        linhas.append(
            f"| `{c['tipo']}` | `{c['endpoint']}` | {campos(c, 'cpf')} | {campos(c, 'cnpj')} | "
            f"{', '.join(f'`{x}`' for x in credenciais_exigidas(c)) or '—'} | "
            f"{c['requisitos_evidencia']} |"
        )
    return "\n".join(linhas)


def bloco_requisitos_kb() -> str:
    """The marker-delimited block the KB doc carries verbatim."""
    return (
        f"{MARCADOR_REQUISITOS_INICIO}\n"
        "<!-- DO NOT EDIT BY HAND — regenerate via `app.modules.certidoes.registry."
        "bloco_requisitos_kb()`. -->\n\n"
        f"{renderizar_tabela_requisitos()}\n"
        f"{MARCADOR_REQUISITOS_FIM}"
    )


__all__ = [
    "CERTIDOES_APOSENTADAS",
    "CERTIDOES_CONFIG",
    "CONFIG_APOSENTADA_BY_TIPO",
    "CONFIG_BY_TIPO",
    "CUSTOM_ROW_TIPO",
    "INFOSIMPLES_BASE_URL",
    "MANUAL_CONFIG_BY_TIPO",
    "MANUAL_TIPOS_CONFIG",
    "MATRIZ_LINHAS",
    "PARAM_BUILDERS",
    "PARSE_BUILDERS",
    "RESULTADO_VALUES",
    "TIPOS_APOSENTADOS_PELA_UNICA",
    "TIPO_CERTIDAO_UNICA_SP",
    "TIPOS_FILA_TJSP",
    "TIPOS_TJSP_SOLICITAVEIS",
    "TJSP_COOLDOWN_SECONDS",
    "TJSP_ESAJ_TIPO",
    "TJSP_TIPO",
    "aplicavel_a_tipo_documento",
    "MSG_FALTA_SEDE",
    "PENDENCIA_AGUARDANDO_EMAIL",
    "PENDENCIA_SEDE_EMPRESA",
    "config_for",
    "credenciais_exigidas",
    "msg_aguardando_email",
    "config_para_leitura",
    "configs_solicitaveis",
    "status_inicial",
    "janela_aberta",
    "msg_aguardando_janela",
    "proxima_abertura",
    "get_certidoes_tipos",
    "get_manual_tipos",
    "manual_config_for",
    "parse_resultado",
    "requisitos_catalogo",
    "rotulo_campo",
]
