"""What each stage collects -- the company's minimum documentation template -- as ONE catalog for the lead (pre_venda) AND the sale
(owner brief 2026-12-08 rev10; stage map 2026-12-11; WHICH document in WHICH case, owner + Marina 2026-12-21).

THE CASES (2026-12-21). The buyer's four basic papers (identity, marriage certificate or, only when not married, birth certificate, proof of
residence) and the e-mail come WITH the proposal, always; a cash deal asks nothing more of the buyer. A financing made with the agency asks the
rest at once, before the proposal: with FGTS or at Caixa, income tax + receipt, work card, 3 payslips (CLT only: nobody else has them, and the bank
statements that replace them in a RENTAL are only offered here, "se o banco pedir") and the proof of residence of 12 months ago; the FGTS statement
only when FGTS is used. Any other bank without FGTS approves on its own and asks nothing more. A financing NOT made with the agency asks only
the basic papers. The seller owes the basic papers and the certidões. In a swap (permuta) each side is buyer AND seller: the buyer owes the
certidões too, and the property given in exchange owes its own papers. What decides is `CasoDosDocumentos`; the table is `_CONDICOES`.

DERIVED, never a second list: the certidoes come from the registry that already owns them (`certidoes.registry`); the lead stages are
`primeiro_contato`, `antes_da_visita`, `credito`, `proposta` (`ETAPAS_LEAD`, read by `pre_venda`), the sale's are `nova`, `em_negociacao`,
`documentos`, `contrato`, `sinal`, `financiamento`, `escritura`, `qualquer`; the sale's `nova` is drawn from the lead rows (`catalogo`).
A lead upload carried into the sale keeps its `categoria`, so the sale checklist shows it received. A row is:

- `recebido`      -- a confirmed `documento_anexado` carries its `categoria` (and `parte`), OR a person marked it received (`documento_marcado`);
- `nao_se_aplica` -- a person marked it not applicable (`documento_marcado`), e.g. no prenuptial agreement, no company party;
- `vencida`       -- a certidão row whose only files are older than `VALIDADE_CERTIDAO_DIAS` (owner 2026-12-16): it says when it ran out, to redo it;
- `falta`         -- anything else.

A missing document WARNS and never blocks a step: nothing here is a guard of the pack. ONE exception (owner decision 2026-12-14): the FIRST
text of a contract -- generated, uploaded or written from nothing -- only exists with the documents of every stage up to `contrato` in the system
(`faltando_para_gerar`), read from this same checklist. There a file row needs a real file: a manual "recebido" without one shows as received here
and still stops the contract. A file held by the LINKED card counts as much as one uploaded on the sale (`DO_CARD`). The per-stage `faltando` count and the labels of what
is missing ride on the ficha, and on every step of the stage as `documentos_faltando` (the screen shows them before the step is confirmed).
The event `documento_marcado` carries ids/enums only (`categoria`, `parte`, `situacao`): no free text (LGPD).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Iterable, Mapping, Optional
from zoneinfo import ZoneInfo

from noctusai_lib.domain.real_estate import processo_venda as pack

from app.modules.card_hub.contrato_gerador.politica import POLITICA_PADRAO
from app.modules.certidoes import registry

from .domain import Processo

SITUACOES_MARCAVEIS = ("recebido", "nao_se_aplica", "falta")

#: The owner's rule (2026-12-16): a certidão counts for 30 days from its issue (the issue day is day 1) and must still count when the deal is
#: signed; from day 31 on it is redone -- a new deal years later or the SAME deal dragging on. The house rule, never the issuer's `validade_ate`.
#: ONE number with the contract gate (`politica.certidao_max_dias`, `(assinatura - emitida_em).days >= N` is too old): never a second literal.
#: Identity documents (RG, CPF, CNH, CIN) never expire under it: only the rows of `tipo == "certidao"` are judged.
VALIDADE_CERTIDAO_DIAS: int = POLITICA_PADRAO.certidao_max_dias
_FUSO = ZoneInfo("America/Sao_Paulo")


def _dia(v: Any) -> Optional[date]:
    """The office's calendar day of a date, a datetime or an ISO string (a moment is read in São Paulo, never UTC)."""
    if v is None or v == "":
        return None
    if isinstance(v, datetime):
        return (v if v.tzinfo else v.replace(tzinfo=timezone.utc)).astimezone(_FUSO).date()
    if isinstance(v, date):
        return v
    s = str(v)
    return date.fromisoformat(s) if len(s) == 10 else _dia(datetime.fromisoformat(s.replace("Z", "+00:00")))


def vencimento_certidao(emitida_em: Any, criado_em: Any, hoje: date) -> Optional[dict[str, str]]:
    """THE age rule of a certidão, for every place a file of one comes from (the sale's upload, the linked card, the parties' SW leads).
    Counted from `emitida_em`, else from when the file entered the system (`criado_em`). None while it still counts; else
    `{"emitida_em", "vencida_em"}` (ISO days; `vencida_em` = the first day it no longer counts). A file with no date at all is not judged."""
    base = _dia(emitida_em) or _dia(criado_em)
    if base is None or (hoje - base).days < VALIDADE_CERTIDAO_DIAS:
        return None
    return {"emitida_em": base.isoformat(), "vencida_em": (base + timedelta(days=VALIDADE_CERTIDAO_DIAS)).isoformat()}


def mais_recente(vencidas: Iterable[Optional[Mapping[str, str]]]) -> Optional[dict[str, str]]:
    """The newest of several expired certidões (the one to show: it says when the last good one ran out)."""
    vs = [dict(v) for v in vencidas if v]
    return max(vs, key=lambda v: v["emitida_em"]) if vs else None

#: stage key -> (label of the stage, the track whose steps carry the warning; None = the proposal phase / any stage)
ETAPAS: tuple[tuple[str, str, Optional[str]], ...] = (
    ("nova", "Nova", None), ("em_negociacao", "Em negociação", None), ("documentos", "Documentos", "documentos"),
    ("contrato", "Contrato", "contrato"), ("sinal", "Sinal", "sinal"), ("financiamento", "Financiamento", "financiamento"),
    ("escritura", "Escritura", "escritura"), ("qualquer", "Em qualquer etapa", None),
)

PESSOAS = (("comprador", "do comprador"), ("vendedor", "do vendedor"))


@dataclass(frozen=True)
class CasoDosDocumentos:
    """The answers that decide which documents a deal asks. None = nobody said yet: a row that hangs on it is shown, but owes nothing."""

    financiado: bool = False
    conosco: Optional[bool] = None            # the financing is made with the agency (False = the buyer runs it alone: only the basic papers)
    banco: Optional[str] = None
    usa_fgts: Optional[bool] = None
    clt: Optional[bool] = None
    permuta: bool = False


def _e(*xs: Optional[bool]) -> Optional[bool]:
    """AND over yes / no / unknown."""
    return False if False in xs else None if None in xs else True


def _ou(*xs: Optional[bool]) -> Optional[bool]:
    """OR over yes / no / unknown."""
    return True if True in xs else None if None in xs else False


def _credito(c: CasoDosDocumentos) -> bool:
    return c.financiado and c.conosco is not False


def _fgts_ou_caixa(c: CasoDosDocumentos) -> Optional[bool]:
    return _e(_credito(c), _ou(c.usa_fgts, None if c.banco is None else c.banco == "caixa"))


#: `quando` of a row -> does this deal ask it? True / False / None (not known yet: shown as optional).
_CONDICOES: dict[str, Callable[[CasoDosDocumentos], Optional[bool]]] = {
    "sempre": lambda c: True,
    "financiado": lambda c: c.financiado,
    "a_vista": lambda c: not c.financiado,
    "credito_conosco": _credito,
    "fgts": lambda c: _e(_credito(c), c.usa_fgts),
    "fgts_ou_caixa": _fgts_ou_caixa,
    "fgts_ou_caixa_clt": lambda c: _e(_fgts_ou_caixa(c), c.clt is not False),      # payslips are the default until somebody says otherwise
    "fgts_ou_caixa_nao_clt": lambda c: _e(_fgts_ou_caixa(c), None if c.clt is None else not c.clt),
    "permuta": lambda c: c.permuta,
    "permuta_financiada": lambda c: c.permuta and c.financiado,
    "permuta_a_vista": lambda c: c.permuta and not c.financiado,
}


def _item(chave: str, rotulo: str, parte: str, tipo: str = "pessoal", *, quando: str = "sempre", dado: bool = False,
          opcional: bool = False) -> dict[str, Any]:
    return {"chave": chave, "rotulo": rotulo, "parte": parte, "tipo": tipo, "quando": quando, "dado": dado, "opcional": opcional}


def _basicos(parte: str) -> list[dict[str, Any]]:
    """The basic papers of a person, "sempre o básico e para qualquer coisa vai ser necessário" (Marina 2026-12-21)."""
    suf = dict(PESSOAS)[parte]
    return [_item(f"identidade_{parte}", f"Documento de identidade {suf} (RG e CPF, CNH ou CIN)", parte),
            _item(f"certidao_estado_civil_{parte}", f"Certidão de casamento {suf} (se não for casado, a de nascimento)", parte),
            _item(f"pacto_antenupcial_{parte}", f"Pacto antenupcial (se houver) {suf}", parte, opcional=True),
            _item(f"comprovante_endereco_{parte}", f"Comprovante de residência {suf} (do mês atual)", parte)]


# Operation's answers 2026-12-08: "Serasa" and "Serasa Crednet" are ONE item (Crednet is the query type on Serasa's site), and SP's two state
# certificates (Fazenda + Divida Ativa) became ONE joint certificate (`certidao_unica_sp`, which the contract generator already models): the
# checklist shows only that one, never the old pair, and a single Serasa row.
# The FGTS regularity is a company's paper (registry `aplicavel_a` cnpj; owner 2026-10-21: optional): only its own optional row asks for it.
_FORA_DO_CHECKLIST = frozenset({"serasa", "cnd_fazenda_sp", "divida_ativa_sp", "fgts_regularidade"})
# Categories that satisfy ONE item: the Crednet upload and the registry's `serasa` cell are the same document.
CATEGORIAS_EQUIVALENTES: dict[str, tuple[str, ...]] = {"serasa_crednet": ("serasa_crednet", "certidao_serasa", "serasa"),
                                                       # the old required row (until 2026-12-21), asked of every person by mistake
                                                       "fgts_regularidade": ("fgts_regularidade", "certidao_fgts_regularidade"),
                                                       # the old proposal row "CPF do comprador" (key kept: its uploads still count)
                                                       "identidade_comprador": ("identidade_comprador", "cpf_comprador"),
                                                       # the old row "Comprovante de renda" (until 2026-12-21): what was sent there still counts
                                                       "holerites_comprador": ("holerites_comprador", "comprovante_renda_comprador"),
                                                       "extrato_bancario_comprador": ("extrato_bancario_comprador", "comprovante_renda_comprador")}


def _certidoes() -> list[dict[str, Any]]:
    """Every certidao the contract asks for, in the registry's own names (the matrix rows + the manual ones), plus the two property ones."""
    linhas = [(m["tipo"], m["rotulo"]) for m in registry.MATRIZ_LINHAS]
    linhas += [(c["tipo"], c["nome"]) for c in registry.MANUAL_TIPOS_CONFIG if c["tipo"] not in {t for t, _ in linhas}]
    linhas = [(t, r) for t, r in linhas if t not in _FORA_DO_CHECKLIST]
    return [_item(f"certidao_{t}", r, "vendedor", "certidao") for t, r in linhas]


def _certidoes_da_permuta() -> list[dict[str, Any]]:
    """In a swap the buyer sells too: the same certidões, asked of the buyer."""
    return [_item(f"{i['chave']}_comprador", f"{i['rotulo']} (comprador, na permuta)", "comprador", "certidao", quando="permuta")
            for i in (_item("serasa_crednet", "Serasa Crednet", "vendedor", "certidao"), *_certidoes())]


def _itbi_da_permuta(quando: str) -> list[dict[str, Any]]:
    """The seller receives a property as well: that second transfer has its own tax."""
    return [_item("guia_itbi_permuta", "Guia do ITBI do imóvel dado em permuta", "venda", "contrato", quando=quando),
            _item("comprovante_itbi_permuta", "Comprovante do ITBI do imóvel dado em permuta", "venda", "contrato", quando=quando)]


#: the lead stages (pre_venda), in the owner's order (map of 2026-12-11): what is collected BEFORE a sale exists. `trilha` is always None.
ETAPAS_LEAD: tuple[tuple[str, str, Optional[str]], ...] = (
    ("primeiro_contato", "Primeiro contato", None), ("antes_da_visita", "Antes da visita", None),
    ("credito", "Depois da visita: crédito", None), ("proposta", "Proposta", None),
)
#: lead situation -> the lead stage it is collecting now (`visitou` of a cash lead goes straight to the proposal; closed = None)
_ETAPA_DA_SITUACAO = {"novo": "primeiro_contato", "com_corretor": "primeiro_contato", "conversando": "primeiro_contato",
                      "sem_resposta": "primeiro_contato", "conferir": "primeiro_contato", "visita_marcada": "antes_da_visita",
                      "visitou": "credito", "credito": "credito", "proposta": "proposta"}
#: lead command -> the lead stages whose missing rows WARN on it (advisory, like `faltando_da_trilha`; never a block)
ETAPAS_DO_COMANDO_LEAD: dict[str, tuple[str, ...]] = {
    "visita_resultado": ("antes_da_visita",), "pedir_credito": ("credito",), "aprovar_credito": ("credito",),
    "credito_ja_aprovado": ("credito",), "registrar_proposta": ("antes_da_visita", "credito", "proposta"),
}


def _estrada() -> dict[str, list[dict[str, Any]]]:
    """THE company's minimum documentation template, one list per stage of the road (lead stages, then the sale's). Every other view is
    drawn from this: the sale's `nova` stage is derived (see `catalogo`), nothing is typed twice."""
    comprador = _basicos("comprador")
    return {
        "primeiro_contato": [_item("nome_comprador", "Nome do comprador", "comprador", dado=True),
                             _item("telefone_comprador", "Telefone do comprador", "comprador", dado=True),
                             _item("modalidade", "Como vai pagar (financiado ou à vista)", "venda", dado=True),
                             _item("email_comprador", "E-mail do comprador (se tiver)", "comprador", dado=True, opcional=True)],
        "antes_da_visita": comprador[:1],
        # everything a financing made with the agency needs, asked ONCE and before the proposal ("já pode enfiar tudo no começo")
        "credito": [_item("imposto_renda_comprador", "Imposto de renda do comprador com o recibo de entrega", "comprador", quando="fgts_ou_caixa"),
                    _item("carteira_trabalho_comprador", "Carteira de trabalho do comprador", "comprador", quando="fgts_ou_caixa"),
                    _item("holerites_comprador", "Três últimos holerites do comprador", "comprador", quando="fgts_ou_caixa_clt"),
                    _item("extrato_bancario_comprador", "Extrato bancário do comprador dos últimos 6 meses (quem não é CLT, se o banco pedir)",
                          "comprador", quando="fgts_ou_caixa_nao_clt", opcional=True),
                    _item("comprovante_endereco_12m_comprador", "Comprovante de residência do comprador de 12 meses atrás (o mesmo mês do ano passado)",
                          "comprador", quando="fgts_ou_caixa"),
                    _item("extrato_fgts_comprador", "Extrato do FGTS do comprador", "comprador", quando="fgts"),
                    _item("ficha_banco_comprador", "Formulário do banco do comprador (se o banco pedir)", "comprador", quando="credito_conosco", opcional=True)],
        # moved EARLIER (owner 2026-12-11): confirm the seller owns the property before offering
        # the buyer's basic papers arrive WITH the proposal (owner + Marina 2026-12-21; until then they waited for a deal)
        "proposta": [_item("email_comprador", "E-mail do comprador", "comprador", dado=True), *comprador[1:],
                     _item("matricula", "Matrícula do imóvel", "imovel", "certidao"), _item("iptu", "IPTU do imóvel", "imovel"),
                     _item("matricula_permuta", "Matrícula do imóvel dado em permuta", "venda", "certidao", quando="permuta"),
                     _item("iptu_permuta", "IPTU do imóvel dado em permuta", "venda", quando="permuta")],
        # the seller's: usually already in their record by now
        "em_negociacao": _basicos("vendedor"),
        # the owner's QUALIFICAÇÃO (2026-12-16): after the accepted proposal, before the contract, the parties are qualified -- the spouse of
        # each party (recorded IN THIS SALE: `envolvidos`), the procurador, the anuente, the representante. A spouse's row exists only when
        # the sale has that spouse (`checklist` drops it otherwise); the spouse's file is in the spouse's own box (their SW person).
        "documentos": [_item(f"identidade_conjuge_{parte}", f"Documento de identidade do cônjuge {suf} (RG e CPF, CNH ou CIN)", f"conjuge_{parte}")
                       for parte, suf in PESSOAS],
        "contrato": [_item("serasa_crednet", "Serasa Crednet (vendedor)", "vendedor", "certidao"), *_certidoes(),
                     _item("cnd_iptu", "CND de IPTU", "imovel", "certidao"), _item("cnd_condominio", "CND de condomínio", "imovel", "certidao"),
                     _item("cartao_cnpj", "Cartão CNPJ (só se uma das partes for empresa)", "vendedor", "certidao", opcional=True),
                     _item("fgts_regularidade", "Regularidade do FGTS (só se uma das partes for empresa)", "vendedor", "certidao", opcional=True),
                     *_certidoes_da_permuta(),
                     _item("cnd_iptu_permuta", "CND de IPTU do imóvel dado em permuta", "venda", "certidao", quando="permuta"),
                     _item("cnd_condominio_permuta", "CND de condomínio do imóvel dado em permuta", "venda", "certidao", quando="permuta")],
        "sinal": [_item("comprovante_sinal", "Comprovante do sinal", "venda", "contrato")],
        "financiamento": [_item("contrato_banco", "Contrato do banco", "venda", "contrato", quando="financiado"),
                          _item("guia_itbi", "Guia do ITBI (depois da assinatura do contrato do banco)", "venda", "contrato", quando="financiado"),
                          _item("comprovante_itbi", "Comprovante do ITBI", "venda", "contrato", quando="financiado"),
                          *_itbi_da_permuta("permuta_financiada")],
        "escritura": [_item("guia_itbi", "Guia do ITBI", "venda", "contrato", quando="a_vista"),
                      _item("comprovante_itbi", "Comprovante do ITBI", "venda", "contrato", quando="a_vista"),
                      _item("escritura_digitalizada", "Escritura digitalizada (quando voltar do cartório)", "venda", "contrato", quando="a_vista"),
                      *_itbi_da_permuta("permuta_a_vista")],
        "qualquer": [_item("comprovante_pagamento", "Outros comprovantes de pagamento", "venda", "contrato", opcional=True),
                     _item("aditivo_contrato", "Aditivo do contrato", "venda", "contrato", opcional=True),
                     _item("planta", "Planta do imóvel (se o comprador pedir)", "imovel", "contrato", opcional=True)],
    }


def catalogo() -> dict[str, list[dict[str, Any]]]:
    """`{etapa: [item...]}` for EVERY stage, lead and sale (the modality only filters it, see `checklist` / `checklist_lead`).
    The sale's `nova` (a sale may start without a lead) = the file/data rows of the lead stages from the visit on: everything of the buyer's
    side that comes with the proposal. Each row is asked at one stage only."""
    e = _estrada()
    nova = [i for etapa in ("antes_da_visita", "credito", "proposta") for i in e[etapa]]
    return {**e, "nova": nova}


#: Where the linked card keeps each row: `{checklist key: (parte, ((store, card types), ...))}`, any of the types answers it. Stores: `cliente` (the
#: file belongs to one person), `certidao` (the file of a certidão result, by person), `imovel` and `atendimento` (the file belongs to the deal).
#: ONE table, and it is closed: a card type that is not named here answers nothing. Read by `documentos_card`; the keys are the catalog's.
DO_CARD: dict[str, tuple[str, tuple[tuple[str, tuple[str, ...]], ...]]] = {
    # `documento_identidade` / `certidao_estado_civil` / `comprovante_renda` and the certidões under `cliente` are what the checklist itself files
    # in the person's box (`fontes.TIPO_DO_CHECKLIST`, migration 438): sent in one sale, they answer in every sale of that person.
    **{f"identidade_{p}": (p, (("cliente", ("rg", "cnh", "cin", "documento_identidade")),)) for p, _ in PESSOAS},
    **{f"certidao_estado_civil_{p}": (p, (("cliente", ("certidao_casamento", "certidao_nascimento", "certidao_estado_civil")),)) for p, _ in PESSOAS},
    **{f"pacto_antenupcial_{p}": (p, (("cliente", ("pacto_antenupcial",)),)) for p, _ in PESSOAS},
    **{f"comprovante_endereco_{p}": (p, (("cliente", ("comprovante_endereco", "comprovante_residencia")),)) for p, _ in PESSOAS},
    **{f"identidade_conjuge_{p}": (f"conjuge_{p}", (("cliente", ("rg", "cnh", "cin", "documento_identidade")),)) for p, _ in PESSOAS},
    "ficha_banco_comprador": ("comprador", (("cliente", ("ficha_cadastral",)),)),
    # the payslips and the bank statements replaced the one "Comprovante de renda" row (2026-12-21): what the person's box holds under it answers both
    "holerites_comprador": ("comprador", (("cliente", ("comprovante_renda",)),)),
    "extrato_bancario_comprador": ("comprador", (("cliente", ("comprovante_renda",)),)),
    # The FGTS statement is the buyer's own (person box, migration 435); a legacy copy still on the deal answers too.
    "extrato_fgts_comprador": ("comprador", (("cliente", ("extratos_fgts",)), ("atendimento", ("extratos_fgts",)))),
    "imposto_renda_comprador": ("comprador", (("cliente", ("imposto_renda_com_recibo",)), ("atendimento", ("imposto_renda_com_recibo",)))),
    "carteira_trabalho_comprador": ("comprador", (("cliente", ("carteira_trabalho",)), ("atendimento", ("carteira_trabalho",)))),
    "comprovante_endereco_12m_comprador": ("comprador", (("cliente", ("comprovante_residencia_1ano",)), ("atendimento", ("comprovante_residencia_1ano",)))),
    "matricula": ("imovel", (("imovel", ("matricula",)),)),
    "iptu": ("imovel", (("imovel", ("guia_iptu",)),)),
    "cnd_iptu": ("imovel", (("imovel", ("cnd_iptu",)),)),
    "cnd_condominio": ("imovel", (("imovel", ("cnd_condominio",)),)),
    "planta": ("imovel", (("imovel", ("planta_imovel",)),)),
    "serasa_crednet": ("vendedor", (("cliente", ("serasa_crednet",)), ("certidao", ("serasa",)))),
    **{i["chave"]: (i["parte"], (("certidao", (t,)), *([] if t == "fgts_regularidade" else [("cliente", (t,))]))) for i in _certidoes() for t in [i["chave"].removeprefix("certidao_")]},
    # a swap: the same certidões, held by the buyer (the card certifies the buyers of a swap too)
    "serasa_crednet_comprador": ("comprador", (("cliente", ("serasa_crednet",)), ("certidao", ("serasa",)))),
    **{f"{i['chave']}_comprador": ("comprador", (("certidao", (t,)), *([] if t == "fgts_regularidade" else [("cliente", (t,))]))) for i in _certidoes() for t in [i["chave"].removeprefix("certidao_")]},
    "contrato_banco": ("venda", (("atendimento", ("contrato_financiamento",)),)),
    "guia_itbi": ("venda", (("atendimento", ("guia_itbi",)),)),
    "comprovante_itbi": ("venda", (("atendimento", ("comprovante_itbi",)),)),
}
#: Card types that are one fact of a couple: the file of either spouse answers for both, when both sign.
DO_CASAL = frozenset({"certidao_casamento", "pacto_antenupcial", "comprovante_endereco", "comprovante_residencia"})
#: Card types a MARRIED person may not answer with: the marriage certificate is the one that counts (Marina 2026-12-21).
SO_DE_SOLTEIRO = frozenset({"certidao_nascimento"})


def todas_as_chaves() -> frozenset[str]:
    """Every row key of the catalog plus the older keys an equivalent row still accepts (`cpf_comprador`, `serasa`, ...)."""
    base = {i["chave"] for itens in catalogo().values() for i in itens}
    return frozenset(base | {c for eq in CATEGORIAS_EQUIVALENTES.values() for c in eq})


def _td(e: Any) -> tuple[str, dict[str, Any]]:
    """(tipo, data) of an event of either log: the sale's (`.tipo`/`.data`) or a folded lead case's (`{"tipo", "data"}`)."""
    if isinstance(e, dict):
        return e.get("tipo") or "", dict(e.get("data") or {})
    return e.tipo, dict(e.data or {})


def _marcas_de(eventos: Iterable[Any]) -> dict[tuple[str, str], str]:
    """Latest manual mark per (categoria, parte): the event log is the history, the last one wins."""
    out: dict[tuple[str, str], str] = {}
    for e in eventos:
        t, d = _td(e)
        if t == "documento_marcado":
            out[(d.get("categoria") or "", d.get("parte") or "")] = d.get("situacao") or "falta"
    return out


def _em(e: Any) -> Any:
    return e.get("em") if isinstance(e, dict) else getattr(e, "em", None)


def enviados_em(eventos: Iterable[Any]) -> dict[str, Any]:
    """`{documento_id: when it was confirmed}` of every upload of a log: the file's date, from which a certidão without its issue date ages."""
    return {d.get("documento_id") or "": _em(e) for e in eventos for t, d in [_td(e)] if t == "documento_anexado" and d.get("categoria")}


def recebidos_de(eventos: Iterable[Any]) -> dict[tuple[str, str], list[str]]:
    """`{(categoria, parte): [documento_id...]}` of every confirmed upload (`documento_anexado`) of a log, lead or sale."""
    out: dict[tuple[str, str], list[str]] = {}
    for e in eventos:
        t, d = _td(e)
        if t == "documento_anexado" and d.get("categoria"):
            out.setdefault((d["categoria"], d.get("parte") or ""), []).append(d.get("documento_id") or "")
    return out


def _montar(etapas: Iterable[tuple[str, str, Optional[str]]], caso: CasoDosDocumentos, marcas: dict[tuple[str, str], str],
            recebidos: dict[tuple[str, str], list[str]], datas: Mapping[str, Any], hoje: date, dados: Optional[dict[str, bool]] = None) -> list[dict[str, Any]]:
    """The rows of `etapas`, drawn from the ONE catalog. `dados` (lead): data rows are received when the record has them (nobody types).
    A certidão row counts only its files younger than `VALIDADE_CERTIDAO_DIAS` on `hoje`; with only older ones it is `vencida` (a warning, like
    `falta`, never a block). A manual "recebido" does not revive an expired file."""
    cat = catalogo()
    out: list[dict[str, Any]] = []
    for etapa, rotulo, trilha in etapas:
        itens = []
        for it in cat[etapa]:
            pede = _CONDICOES[it["quando"]](caso)
            if pede is False:
                continue
            pares = [(c, it["parte"]) for c in CATEGORIAS_EQUIVALENTES.get(it["chave"], (it["chave"],))]
            ids = [i for par in pares for i in recebidos.get(par, [])]
            vencidas = {i: v for i in ids if it["tipo"] == "certidao" and (v := vencimento_certidao(None, datas.get(i), hoje))}
            ids = [i for i in ids if i not in vencidas]
            marca = next((marcas[par] for par in pares if par in marcas), None)
            tem_dado = bool(dados and it["dado"] and dados.get(it["chave"]))
            situacao = ("nao_se_aplica" if marca == "nao_se_aplica" else "recebido" if (ids or tem_dado or (marca == "recebido" and not vencidas))
                        else "vencida" if vencidas else "falta")
            item = {"chave": it["chave"], "rotulo": it["rotulo"], "parte": it["parte"], "tipo": it["tipo"], "situacao": situacao,
                    "documento_ids": [i for i in ids if i], "opcional": it["opcional"] or pede is None, "dado": it["dado"], "trilha": trilha, "etapa": etapa}
            if situacao == "vencida":
                item["vencida"] = mais_recente(vencidas.values())
            itens.append(item)
        out.append({"etapa": etapa, "rotulo": rotulo, "trilha": trilha, "itens": itens,
                    "faltando": sum(1 for i in itens if i["situacao"] in FALTANDO and not i["opcional"])})
    return out


#: The situations that still owe the row (a warning on the step, never a block).
FALTANDO = ("falta", "vencida")


def caso_da_venda(p: Processo) -> CasoDosDocumentos:
    """What decides the documents of a sale, read from its terms: the accepted ones, else those of the last round. The form of payment counts from
    the proposal on (its documents come with it)."""
    from .domain import tem_permuta, usa_fgts

    rodadas = getattr(p, "rodadas", None)
    comp = getattr(p, "composicao_final", None) or (rodadas[-1].composicao if rodadas else None) or {}
    forma = p.modalidade or getattr(p, "forma", None)
    # who runs the financing: said outright, else where the credit was approved (the bank's own app = the buyer runs it alone)
    conosco = {"vai_fazer_com_a_one": True, "com_a_one": True, "ja_aprovado_fora": False, "app_do_banco": False}.get(
        comp.get("origem_financiamento") or comp.get("credito_aprovado_origem") or "")
    return CasoDosDocumentos(financiado=forma in pack.MODALIDADES_FINANCIAMENTO, conosco=conosco, banco=comp.get("banco"),
                             usa_fgts=forma == "fgts" or usa_fgts(comp), clt=comp.get("comprador_clt"), permuta=tem_permuta(comp, forma))


def checklist(p: Processo, *, hoje: date) -> list[dict[str, Any]]:
    """The per-stage checklist of this sale on `hoje` (the office's day), stages in order. Items that do not fit the sale (a bank form in a cash
    sale) are left out."""
    linhas = _montar(ETAPAS, caso_da_venda(p), _marcas_de(p.eventos), recebidos_de(p.eventos), enviados_em(p.eventos), hoje)
    casados = {f"conjuge_{e['lado']}" for e in getattr(p, "envolvidos", ()) if e["papel"] == "conjuge" and e.get("lado")}
    for etapa in linhas:                                  # a spouse's rows only when this sale has that spouse
        if any(i["parte"].startswith("conjuge_") for i in etapa["itens"]):
            etapa["itens"] = [i for i in etapa["itens"] if not i["parte"].startswith("conjuge_") or i["parte"] in casados]
            etapa["faltando"] = sum(1 for i in etapa["itens"] if i["situacao"] in FALTANDO and not i["opcional"])
    return linhas


# ----------------------------------------------------------------------------- the lead (pre_venda) view of the same catalog


def caso_do_lead(c: Any) -> CasoDosDocumentos:
    """The same answers for a lead case (`pre_venda.domain.Caso`). Credit approved in the bank's own app = the buyer runs the financing alone."""
    return CasoDosDocumentos(financiado=c.forma_pagamento == "financiado", conosco={"banco": False, "conosco": True}.get(c.credito_aprovado_origem or ""),
                             banco=c.banco, usa_fgts=c.usa_fgts, clt=c.clt)


def checklist_lead(eventos: Iterable[Any], caso: CasoDosDocumentos, dados: dict[str, bool], *, hoje: date) -> list[dict[str, Any]]:
    """The lead stages of the catalog for ONE lead case: its own uploads (`documento_anexado` on the case stream) and the data the record
    holds (`dados`: name, phone, how it pays, e-mail). The credit rows only for a financing made with the agency (`caso`)."""
    eventos = list(eventos)
    return _montar(ETAPAS_LEAD, caso, _marcas_de(eventos), recebidos_de(eventos), enviados_em(eventos), hoje, dados)


def etapa_do_lead(situacao: str, forma_pagamento: Optional[str]) -> Optional[str]:
    """The lead stage a situation is collecting now (None = closed)."""
    etapa = _ETAPA_DA_SITUACAO.get(situacao)
    return "proposta" if (etapa == "credito" and situacao == "visitou" and forma_pagamento == "a_vista") else etapa


def avisos_lead(linhas: list[dict[str, Any]]) -> dict[str, list[str]]:
    """`{comando: [labels of what is missing]}` for the lead steps that warn (advisory, never a block); a command with nothing missing is absent."""
    falta = {e["etapa"]: [i["rotulo"] for i in e["itens"] if i["situacao"] in FALTANDO and not i["opcional"]] for e in linhas}
    out = {c: [r for e in etapas for r in falta.get(e, [])] for c, etapas in ETAPAS_DO_COMANDO_LEAD.items()}
    return {c: v for c, v in out.items() if v}


def categorias_do_lead() -> dict[str, dict[str, Any]]:
    """The FILE rows of the lead stages (`{chave: item}`): what a lead upload may be filed as."""
    cat = catalogo()
    return {i["chave"]: i for etapa, _, _ in ETAPAS_LEAD for i in cat[etapa] if not i["dado"]}


def faltando_da_trilha(p: Processo, trilha: str, *, hoje: date) -> list[str]:
    """Labels of what is missing (or expired) for the stage whose track is `trilha` (empty when nothing is). Advisory: it never blocks. The plain
    catalog label: the screen matches it against the rows held elsewhere (`avisoSemOsDoCard`); the checklist row itself says "vencida"."""
    return [i["rotulo"] for e in checklist(p, hoje=hoje) if e["trilha"] == trilha for i in e["itens"] if i["situacao"] in FALTANDO and not i["opcional"]]


#: Why a row is still listed as missing for the contract (a warning only since 2026-12-16).
SEM_ARQUIVO, MARCADO_SEM_ARQUIVO, SEM_INFORMACAO, VENCIDA = "sem_arquivo", "marcado_sem_arquivo", "sem_informacao", "vencida"


def _ate_contrato() -> frozenset[str]:
    """The stages whose documents the contract needs: everything up to and including `contrato`, in the order of ETAPAS."""
    ordem = [e for e, _, _ in ETAPAS]
    return frozenset(ordem[: ordem.index("contrato") + 1])


def faltando_para_gerar(p: Processo, no_card: Optional[Mapping[str, Any]] = None, *, hoje: date) -> list[dict[str, Any]]:
    """The checklist rows the contract still lacks (a warning, never a stop), in the order of the screen: required, fitting this sale, not
    marked "não se aplica", and without a file IN the system (a file deleted on request no longer counts). A data row is satisfied by what the
    checklist shows. `no_card`: the rows the linked card / the parties' leads answer (`documentos_card`); one answered in part says who still
    lacks the document. A certidão older than `VALIDADE_CERTIDAO_DIAS` on `hoje`, wherever it came from, answers nothing: when nothing younger
    answers the row, it is listed `vencida` with its dates (`vencida`: the newest expired one)."""
    removidos = {d.get("documento_id") for t, d in map(_td, p.eventos) if t == "documento_removido_a_pedido"}
    valem = _ate_contrato()
    out: list[dict[str, Any]] = []
    for e in checklist(p, hoje=hoje):
        if e["etapa"] not in valem:
            continue
        for i in e["itens"]:
            if i["opcional"] or i["situacao"] == "nao_se_aplica":
                continue
            if i["dado"]:
                motivo = None if i["situacao"] == "recebido" else SEM_INFORMACAO
            elif [d for d in i["documento_ids"] if d not in removidos] or ((card := (no_card or {}).get(i["chave"])) and card.completo):
                motivo = None
            else:
                vencida = None if i["dado"] else mais_recente([i.get("vencida"), *(getattr(card, "vencidas", ()) if card else ())])
                motivo = (VENCIDA if vencida else MARCADO_SEM_ARQUIVO if i["situacao"] == "recebido" and not i["documento_ids"] else SEM_ARQUIVO)
            if motivo:
                linha = {"chave": i["chave"], "rotulo": i["rotulo"], "parte": i["parte"], "etapa": e["etapa"], "etapa_rotulo": e["rotulo"], "motivo": motivo,
                         "falta_de": list(card.falta_de) if not i["dado"] and card else []}
                if motivo == VENCIDA:
                    linha["vencida"] = vencida
                out.append(linha)
    return out


def marcar_valido(categoria: str, parte: str, situacao: str, validas: Iterable[str] = ()) -> bool:
    return situacao in SITUACOES_MARCAVEIS and (categoria in (set(validas) or todas_as_chaves())) and parte in ("comprador", "vendedor", "imovel", "venda", "conjuge_comprador", "conjuge_vendedor")
