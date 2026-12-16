"""Which rows of the sale's checklist the LINKED card already answers (owner decision 2026-12-14: one place for the data, the card is the base; a
document held there counts for the sale and is never asked again).

The table of types is `documentos_etapas.DO_CARD`, beside the catalog. This module is pure over two inputs: the contract's data of the sale and the
card together (`minuta_atendimento.combinar`: it says WHO the parties are) and the files the card holds (`Arquivos`, read by
`atendimentos.SupabaseAtendimentos.arquivos`). Two doors, never more: the org + the link choose the card, and only a person who SIGNS this contract
on a side whose people agree between the two systems is looked at. Another client of the same card is never read.

A row is answered when EVERY person it is about has the file. A type that is one fact of a couple (`DO_CASAL`) is answered by either spouse, when both
sign; a birth certificate is one person's and never answers for the other.
Who has to have a certidão, and which one stands in for which, is the card generator's own rule (`derivacao`), never a second one here."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Optional

from .atendimentos import Arquivos
from .documentos_etapas import DO_CARD, DO_CASAL, catalogo


@dataclass(frozen=True)
class NoCard:
    """One checklist row seen from the card: the files found, and the names of who still lacks one (none = the row is answered)."""

    documento_ids: tuple[str, ...]
    falta_de: tuple[str, ...] = ()

    @property
    def completo(self) -> bool:
        return bool(self.documento_ids) and not self.falta_de


def pessoas_da_venda(dados: Any, lados: Iterable[str]) -> dict[str, list[Any]]:
    """Who signs, by side, on the sides whose people agree between the sale and the card."""
    from app.modules.card_hub.contrato_gerador.dados import signatarios

    por_lado = {"vendedor": dados.vendedores, "comprador": dados.compradores}
    return {lado: signatarios(por_lado[lado]) for lado in lados}


def _certidao(p: Any, tipo: str, com_arquivo: frozenset[str]) -> tuple[str, ...]:
    """The file(s) that answer `tipo` for one person, by the generator's rule (the old SP pair stands for the Única, the system's TJSP for the e-SAJ)."""
    from app.modules.card_hub.contrato_gerador import derivacao, frases

    idx = derivacao.indice_certidoes(p.certidoes, "cpf")
    tipos: Iterable[str] = (tipo,)
    if tipo == frases.CERTIDAO_UNICA_SP and tipo not in derivacao.tipos_exigidos("cpf", idx):
        tipos = frases.CERTIDOES_SUBSTITUIDAS_PELA_UNICA_SP
    ids = [idx[t].resultado_id if t in idx else None for t in tipos]
    return tuple(i for i in ids if i) if all(i and i in com_arquivo for i in ids) else ()


def _da_pessoa(p: Any, donos: list[Any], fontes: Iterable[tuple[str, tuple[str, ...]]], arquivos: Arquivos) -> tuple[str, ...]:
    """The files that answer one row for one person: their own, and the spouse's for what is one fact of the couple."""
    conjuges = [o for o in donos if o.cliente_id == p.conjuge_cliente_id or p.cliente_id == o.conjuge_cliente_id]
    ids: list[str] = []
    for onde, tipos in fontes:
        for t in tipos:
            if onde == "certidao":
                ids += _certidao(p, t, arquivos.certidoes)
            elif onde == "cliente":
                for dono in (p, *conjuges) if t in DO_CASAL else (p,):
                    ids += arquivos.clientes.get(dono.cliente_id, {}).get(t, ())
    return tuple(ids)


def linhas_no_card(dados: Any, lados: Iterable[str], certificandos: Iterable[Any], arquivos: Arquivos) -> dict[str, NoCard]:
    """`{checklist key: NoCard}` for every row the card has at least one file for. A key absent here was not answered at all."""
    return linhas_das_pessoas(pessoas_da_venda(dados, lados), certificandos, arquivos)


def linhas_das_pessoas(pessoas: Mapping[str, Iterable[Any]], certificandos: Iterable[Any], arquivos: Arquivos) -> dict[str, NoCard]:
    """The same rule over people given by side: the card's signers, or the people the team linked to their Social Wiring lead
    (`leads_das_partes`). Each needs `cliente_id`, `conjuge_cliente_id`, `certidoes` and a name."""
    pessoas = {lado: list(ps) for lado, ps in pessoas.items()}
    certifica = {p.cliente_id for p in certificandos}
    out: dict[str, NoCard] = {}
    for chave, (parte, fontes) in DO_CARD.items():
        soltos = [i for onde, tipos in fontes if onde in ("atendimento", "imovel") for t in tipos for i in getattr(arquivos, onde).get(t, ())]
        if parte == "imovel" or soltos:
            if soltos:
                out[chave] = NoCard(tuple(soltos))
            continue
        de_certidao = any(onde == "certidao" for onde, _ in fontes)
        donos = [p for p in pessoas.get(parte, ()) if not de_certidao or p.cliente_id in certifica]

        achados = {p.cliente_id: _da_pessoa(p, donos, fontes, arquivos) for p in donos}
        if not any(achados.values()):
            continue
        falta = [p for p in donos if not achados[p.cliente_id]]
        out[chave] = NoCard(tuple(dict.fromkeys(i for ids in achados.values() for i in ids)), tuple(p.nome or p.nome_cadastro or "Pessoa sem nome" for p in falta))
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
            falta = () if atual.completo or n.completo else tuple(dict.fromkeys((*atual.falta_de, *n.falta_de)))
            out[chave] = NoCard(ids, falta)
    return out


def resumo(linhas: Optional[Mapping[str, NoCard]]) -> list[dict[str, Any]]:
    """The wire shape the checklist reads: `[{chave, rotulo, parte, completo, documento_ids, falta_de}]`."""
    rotulos = {i["chave"]: i["rotulo"] for itens in catalogo().values() for i in itens}
    return [{"chave": c, "rotulo": rotulos[c], "parte": DO_CARD[c][0], "completo": n.completo, "documento_ids": list(n.documento_ids), "falta_de": list(n.falta_de)}
            for c, n in (linhas or {}).items()]


__all__ = ["Arquivos", "NoCard", "juntar", "linhas_das_pessoas", "linhas_no_card", "pessoas_da_venda", "resumo"]
