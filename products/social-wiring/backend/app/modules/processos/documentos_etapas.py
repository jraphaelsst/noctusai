"""What each stage of a sale collects, as the checklist the sale screen shows (owner brief 2026-12-08, rev10).

DERIVED, never a second list: the certidoes come from the registry that already owns them (`certidoes.registry`), the stage keys are the
sale's own (`nova`, `em_negociacao`, `documentos`, `contrato`, `sinal`, `financiamento`, `escritura`, `qualquer`). A row is:

- `recebido`      -- a confirmed `documento_anexado` carries its `categoria` (and `parte`), OR a person marked it received (`documento_marcado`);
- `nao_se_aplica` -- a person marked it not applicable (`documento_marcado`), e.g. no prenuptial agreement, no company party;
- `falta`         -- anything else.

A missing document WARNS and never blocks a step: nothing here is a guard of the pack. The per-stage `faltando` count and the labels of what
is missing ride on the ficha, and on every step of the stage as `documentos_faltando` (the screen shows them before the step is confirmed).
The event `documento_marcado` carries ids/enums only (`categoria`, `parte`, `situacao`): no free text (LGPD).
"""
from __future__ import annotations

from typing import Any, Iterable, Optional

from app.modules.certidoes import registry

from .domain import Processo

SITUACOES_MARCAVEIS = ("recebido", "nao_se_aplica", "falta")

#: stage key -> (label of the stage, the track whose steps carry the warning; None = the proposal phase / any stage)
ETAPAS: tuple[tuple[str, str, Optional[str]], ...] = (
    ("nova", "Nova", None), ("em_negociacao", "Em negociação", None), ("documentos", "Documentos", "documentos"),
    ("contrato", "Contrato", "contrato"), ("sinal", "Sinal", "sinal"), ("financiamento", "Financiamento", "financiamento"),
    ("escritura", "Escritura", "escritura"), ("qualquer", "Em qualquer etapa", None),
)

PESSOAS = (("comprador", "do comprador"), ("vendedor", "do vendedor"))


def _item(chave: str, rotulo: str, parte: str, tipo: str = "pessoal", *, so_financiado: bool = False, so_a_vista: bool = False,
          dado: bool = False, opcional: bool = False) -> dict[str, Any]:
    return {"chave": chave, "rotulo": rotulo, "parte": parte, "tipo": tipo, "so_financiado": so_financiado, "so_a_vista": so_a_vista,
            "dado": dado, "opcional": opcional}


def _por_pessoa(chave: str, rotulo: str, **kw: Any) -> list[dict[str, Any]]:
    return [_item(f"{chave}_{parte}", f"{rotulo} {suf}", parte, **kw) for parte, suf in PESSOAS]


# Operation's answers 2026-12-08: "Serasa" and "Serasa Crednet" are ONE item (Crednet is the query type on Serasa's site), and SP's two state
# certificates (Fazenda + Divida Ativa) became ONE joint certificate (`certidao_unica_sp`, which the contract generator already models): the
# checklist shows only that one, never the old pair, and a single Serasa row.
_FORA_DO_CHECKLIST = frozenset({"serasa", "cnd_fazenda_sp", "divida_ativa_sp"})
# Categories that satisfy ONE item: the Crednet upload and the registry's `serasa` cell are the same document.
CATEGORIAS_EQUIVALENTES: dict[str, tuple[str, ...]] = {"serasa_crednet": ("serasa_crednet", "certidao_serasa", "serasa")}


def _certidoes() -> list[dict[str, Any]]:
    """Every certidao the contract asks for, in the registry's own names (the matrix rows + the manual ones), plus the two property ones."""
    linhas = [(m["tipo"], m["rotulo"]) for m in registry.MATRIZ_LINHAS]
    linhas += [(c["tipo"], c["nome"]) for c in registry.MANUAL_TIPOS_CONFIG if c["tipo"] not in {t for t, _ in linhas}]
    linhas = [(t, r) for t, r in linhas if t not in _FORA_DO_CHECKLIST]
    return [_item(f"certidao_{t}", r, "vendedor", "certidao") for t, r in linhas]


def catalogo() -> dict[str, list[dict[str, Any]]]:
    """`{etapa: [item...]}`: the whole catalog (the sale's modality only filters it, see `checklist`)."""
    return {
        "nova": [_item("cpf_comprador", "CPF do comprador", "comprador"), _item("email_comprador", "E-mail do comprador", "comprador", dado=True),
                 _item("ficha_banco_comprador", "Formulário do banco do comprador", "comprador", so_financiado=True)],
        "em_negociacao": [
            *_por_pessoa("identidade", "Documento de identidade (RG e CPF, CNH ou CIN)"),
            *_por_pessoa("certidao_estado_civil", "Certidão de nascimento ou de casamento"),
            *_por_pessoa("pacto_antenupcial", "Pacto antenupcial (se houver)", opcional=True),
            *_por_pessoa("comprovante_endereco", "Comprovante de endereço"),
            _item("matricula", "Matrícula do imóvel", "imovel", "certidao"), _item("iptu", "IPTU do imóvel", "imovel")],
        "documentos": [],      # nothing new: here the team checks what came in and chases what is missing
        "contrato": [_item("serasa_crednet", "Serasa Crednet (vendedor)", "vendedor", "certidao"), *_certidoes(),
                     _item("cnd_iptu", "CND de IPTU", "imovel", "certidao"), _item("cnd_condominio", "CND de condomínio", "imovel", "certidao"),
                     _item("cartao_cnpj", "Cartão CNPJ (só se uma das partes for empresa)", "vendedor", "certidao", opcional=True),
                     _item("fgts_regularidade", "Regularidade do FGTS (só se uma das partes for empresa)", "vendedor", "certidao", opcional=True)],
        "sinal": [_item("comprovante_sinal", "Comprovante do sinal", "venda", "contrato")],
        "financiamento": [_item("contrato_banco", "Contrato do banco", "venda", "contrato", so_financiado=True),
                          _item("guia_itbi", "Guia do ITBI (depois da assinatura do contrato do banco)", "venda", "contrato", so_financiado=True),
                          _item("comprovante_itbi", "Comprovante do ITBI", "venda", "contrato", so_financiado=True)],
        "escritura": [_item("escritura_digitalizada", "Escritura digitalizada (quando voltar do cartório)", "venda", "contrato", so_a_vista=True)],
        "qualquer": [_item("comprovante_pagamento", "Outros comprovantes de pagamento", "venda", "contrato", opcional=True),
                     _item("aditivo_contrato", "Aditivo do contrato", "venda", "contrato", opcional=True),
                     _item("planta", "Planta do imóvel (se o comprador pedir)", "imovel", "contrato", opcional=True)],
    }


def todas_as_chaves() -> frozenset[str]:
    return frozenset(i["chave"] for itens in catalogo().values() for i in itens)


def _marcas(p: Processo) -> dict[tuple[str, str], str]:
    """Latest manual mark per (categoria, parte): the event log is the history, the last one wins."""
    out: dict[tuple[str, str], str] = {}
    for e in p.eventos:
        if e.tipo == "documento_marcado":
            out[(e.data.get("categoria") or "", e.data.get("parte") or "")] = e.data.get("situacao") or "falta"
    return out


def _recebidos(p: Processo) -> dict[tuple[str, str], list[str]]:
    out: dict[tuple[str, str], list[str]] = {}
    for e in p.eventos:
        if e.tipo == "documento_anexado" and e.data.get("categoria"):
            out.setdefault((e.data["categoria"], e.data.get("parte") or ""), []).append(e.data.get("documento_id") or "")
    return out


def checklist(p: Processo) -> list[dict[str, Any]]:
    """The per-stage checklist of this sale, stages in order. Items that do not fit the sale (a bank form in a cash sale) are left out."""
    financiado = bool(p.modalidade and p.modalidade in {"financiado", "fgts"})
    marcas, recebidos = _marcas(p), _recebidos(p)
    out: list[dict[str, Any]] = []
    for etapa, rotulo, trilha in ETAPAS:
        itens = []
        for it in catalogo()[etapa]:
            if (it["so_financiado"] and not financiado) or (it["so_a_vista"] and financiado):
                continue
            pares = [(c, it["parte"]) for c in CATEGORIAS_EQUIVALENTES.get(it["chave"], (it["chave"],))]
            ids = [i for par in pares for i in recebidos.get(par, [])]
            marca = next((marcas[par] for par in pares if par in marcas), None)
            situacao = "nao_se_aplica" if marca == "nao_se_aplica" else ("recebido" if (ids or marca == "recebido") else "falta")
            itens.append({"chave": it["chave"], "rotulo": it["rotulo"], "parte": it["parte"], "tipo": it["tipo"], "situacao": situacao,
                          "documento_ids": [i for i in ids if i], "opcional": it["opcional"], "dado": it["dado"], "trilha": trilha, "etapa": etapa})
        out.append({"etapa": etapa, "rotulo": rotulo, "trilha": trilha, "itens": itens,
                    "faltando": sum(1 for i in itens if i["situacao"] == "falta" and not i["opcional"])})
    return out


def faltando_da_trilha(p: Processo, trilha: str) -> list[str]:
    """Labels of what is missing for the stage whose track is `trilha` (empty when nothing is). Advisory: it never blocks."""
    return [i["rotulo"] for e in checklist(p) if e["trilha"] == trilha for i in e["itens"] if i["situacao"] == "falta" and not i["opcional"]]


def marcar_valido(categoria: str, parte: str, situacao: str, validas: Iterable[str] = ()) -> bool:
    return situacao in SITUACOES_MARCAVEIS and (categoria in (set(validas) or todas_as_chaves())) and parte in ("comprador", "vendedor", "imovel", "venda")
