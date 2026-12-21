"""Which rows of the sale's checklist the LINKED card already answers (owner decision 2026-12-14: one place for the data, the card is the base; a
document held there counts for the sale and is never asked again).

The table of types is `documentos_etapas.DO_CARD`, beside the catalog. This module is pure over two inputs: the contract's data of the sale and the
card together (`minuta_atendimento.combinar`: it says WHO the parties are) and the files the card holds (`Arquivos`, read by
`atendimentos.SupabaseAtendimentos.arquivos`). Two doors, never more: the org + the link choose the card, and only a person who SIGNS this contract
on a side whose people agree between the two systems is looked at. Another client of the same card is never read.

A row is answered when EVERY person it is about has the file. A type that is one fact of a couple (`DO_CASAL`) is answered by either spouse, when both
sign; a birth certificate is one person's and never answers for the other.
Who has to have a certidão, and which one stands in for which, is the card generator's own rule (`derivacao`), never a second one here.
A certidão older than the house window on `hoje` answers nothing (`documentos_etapas.vencimento_certidao`, owner 2026-12-16): its person still
lacks the row, and the row carries the dates (`vencidas`) so the screen says what to redo."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Iterable, Mapping, Optional

from .atendimentos import Arquivos
from .documentos_etapas import DO_CARD, DO_CASAL, SO_DE_SOLTEIRO, catalogo, vencimento_certidao


@dataclass(frozen=True)
class NoCard:
    """One checklist row seen from the card: the files found, the names of who still lacks one (none = the row is answered), and the
    expired certidões found (`{"nome", "emitida_em", "vencida_em"}`: what to redo)."""

    documento_ids: tuple[str, ...]
    falta_de: tuple[str, ...] = ()
    vencidas: tuple[Mapping[str, str], ...] = ()

    @property
    def completo(self) -> bool:
        return bool(self.documento_ids) and not self.falta_de


def pessoas_da_venda(dados: Any, lados: Iterable[str]) -> dict[str, list[Any]]:
    """Who signs, by side, on the sides whose people agree between the sale and the card."""
    from app.modules.card_hub.contrato_gerador.dados import signatarios

    por_lado = {"vendedor": dados.vendedores, "comprador": dados.compradores}
    return {lado: signatarios(por_lado[lado]) for lado in lados}


def _certidao(p: Any, tipo: str, arquivos: Arquivos, hoje: date) -> tuple[tuple[str, ...], list[dict[str, str]]]:
    """The file(s) that answer `tipo` for one person, by the generator's rule (the old SP pair stands for the Única, the system's TJSP for the e-SAJ),
    and the expired ones found: a file older than the house window answers nothing."""
    from app.modules.card_hub.contrato_gerador import derivacao, frases

    idx = derivacao.indice_certidoes(p.certidoes, "cpf")
    tipos: Iterable[str] = (tipo,)
    if tipo == frases.CERTIDAO_UNICA_SP and tipo not in derivacao.tipos_exigidos("cpf", idx):
        tipos = frases.CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP
    achadas = [idx.get(t) for t in tipos]
    if not all(c is not None and c.resultado_id and c.resultado_id in arquivos.certidoes for c in achadas):
        return (), []
    vencidas = [v for c in achadas if (v := vencimento_certidao(c.emitida_em, arquivos.certidoes_em.get(c.resultado_id), hoje))]
    return ((), vencidas) if vencidas else (tuple(c.resultado_id for c in achadas), [])


def _valem(ids: Iterable[str], e_certidao: bool, arquivos: Arquivos, hoje: date) -> tuple[list[str], list[dict[str, str]]]:
    """Of the plain uploads found in a box, the ones that still count and the expired certidões (the row IS a certidão: the 30-day rule)."""
    bons, velhas = [], []
    for i in ids:
        v = vencimento_certidao(None, arquivos.enviados_em.get(i), hoje) if e_certidao else None
        velhas.append(v) if v else bons.append(i)
    return bons, velhas


def _casado(p: Any) -> bool:
    """Known to be married (nothing recorded = not judged)."""
    from app.modules.card_hub.documento_checklist_service import _estado_civil_normalizado

    return _estado_civil_normalizado(getattr(p, "estado_civil", None)) == "casado"


def _da_pessoa(p: Any, donos: list[Any], fontes: Iterable[tuple[str, tuple[str, ...]]], arquivos: Arquivos, e_certidao: bool,
               hoje: date) -> tuple[tuple[str, ...], list[dict[str, str]]]:
    """The files that answer one row for one person (their own, and the spouse's for what is one fact of the couple), and the expired
    certidões that no longer do."""
    conjuges = [o for o in donos if o.cliente_id == p.conjuge_cliente_id or p.cliente_id == o.conjuge_cliente_id]
    ids: list[str] = []
    vencidas: list[dict[str, str]] = []
    for onde, tipos in fontes:
        for t in tipos:
            if onde == "certidao":
                achados, velhas = _certidao(p, t, arquivos, hoje)
                ids += achados
                vencidas += velhas
            elif onde == "cliente":
                if t in SO_DE_SOLTEIRO and (conjuges or _casado(p)):
                    continue
                for dono in (p, *conjuges) if t in DO_CASAL else (p,):
                    bons, velhas = _valem(arquivos.clientes.get(dono.cliente_id, {}).get(t, ()), e_certidao, arquivos, hoje)
                    ids += bons
                    vencidas += velhas
    return tuple(ids), ([] if ids else vencidas)


def linhas_no_card(dados: Any, lados: Iterable[str], certificandos: Iterable[Any], arquivos: Arquivos, *, hoje: date) -> dict[str, NoCard]:
    """`{checklist key: NoCard}` for every row the card has at least one file for (a valid one, or an expired certidão). A key absent here was
    not answered at all."""
    return linhas_das_pessoas(pessoas_da_venda(dados, lados), certificandos, arquivos, hoje=hoje)


def linhas_das_pessoas(pessoas: Mapping[str, Iterable[Any]], certificandos: Iterable[Any], arquivos: Arquivos, *, hoje: date) -> dict[str, NoCard]:
    """The same rule over people given by side: the card's signers, or the people the team linked to their Social Wiring lead
    (`leads_das_partes`). Each needs `cliente_id`, `conjuge_cliente_id`, `certidoes` and a name. Certidões are judged on `hoje`. A key
    `conjuge_<lado>` holds that side's spouses recorded in the sale (their identity rows are theirs; see `documentos_etapas.DO_CARD`)."""
    pessoas = {lado: list(ps) for lado, ps in pessoas.items()}
    certifica = {p.cliente_id for p in certificandos}
    certidoes = {i["chave"] for itens in catalogo().values() for i in itens if i["tipo"] == "certidao"}
    out: dict[str, NoCard] = {}
    for chave, (parte, fontes) in DO_CARD.items():
        soltos = [i for onde, tipos in fontes if onde in ("atendimento", "imovel") for t in tipos for i in getattr(arquivos, onde).get(t, ())]
        if parte == "imovel" or soltos:
            if soltos:
                bons, velhas = _valem(soltos, chave in certidoes, arquivos, hoje)
                out[chave] = NoCard(tuple(bons), (), () if bons else tuple({"nome": "Imóvel", **v} for v in velhas))
            continue
        de_certidao = any(onde == "certidao" for onde, _ in fontes)
        # the spouses recorded IN THIS SALE (`conjuge_<lado>`, the parties' leads only): they answer a couple's fact, and a side's
        # certidões are theirs too when the card's rule certifies them (they sign the deed beside their spouse)
        casais = pessoas.get(f"conjuge_{parte}", [])
        donos = [p for p in (*pessoas.get(parte, ()), *(casais if de_certidao else ())) if not de_certidao or p.cliente_id in certifica]

        lidos = {p.cliente_id: _da_pessoa(p, [*donos, *casais], fontes, arquivos, chave in certidoes, hoje) for p in donos}
        if not any(ids or velhas for ids, velhas in lidos.values()):
            continue
        nome = {p.cliente_id: p.nome or p.nome_cadastro or "Pessoa sem nome" for p in donos}
        falta = [p for p in donos if not lidos[p.cliente_id][0]]
        out[chave] = NoCard(tuple(dict.fromkeys(i for ids, _ in lidos.values() for i in ids)), tuple(nome[p.cliente_id] for p in falta),
                            tuple({"nome": nome[c], **v} for c, (_, velhas) in lidos.items() for v in velhas))
    return out


def juntar(*fontes: Mapping[str, NoCard]) -> dict[str, NoCard]:
    """Rows answered by more than one place (the linked card, the parties' leads): a row any place answers whole is answered, with every file
    found; otherwise who still lacks it is everyone any place named."""
    out: dict[str, NoCard] = {}
    for fonte in fontes:
        for chave, n in fonte.items():
            atual = out.get(chave)
            if atual is None:
                out[chave] = n
                continue
            ids = tuple(dict.fromkeys((*atual.documento_ids, *n.documento_ids)))
            completo = atual.completo or n.completo
            falta = () if completo else tuple(dict.fromkeys((*atual.falta_de, *n.falta_de)))
            out[chave] = NoCard(ids, falta, () if completo else (*atual.vencidas, *n.vencidas))
    return out


def resumo(linhas: Optional[Mapping[str, NoCard]]) -> list[dict[str, Any]]:
    """The wire shape the checklist reads: `[{chave, rotulo, parte, completo, documento_ids, falta_de, vencidas}]`."""
    rotulos = {i["chave"]: i["rotulo"] for itens in catalogo().values() for i in itens}
    return [{"chave": c, "rotulo": rotulos[c], "parte": DO_CARD[c][0], "completo": n.completo, "documento_ids": list(n.documento_ids), "falta_de": list(n.falta_de),
             "vencidas": [dict(v) for v in n.vencidas]}
            for c, n in (linhas or {}).items()]


__all__ = ["Arquivos", "NoCard", "juntar", "linhas_das_pessoas", "linhas_no_card", "pessoas_da_venda", "resumo"]
