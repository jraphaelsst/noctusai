"""The minuta's parties qualified from the SALE's envolvidos (owner decision 2026-12-16: the spouse is per negotiation).

`minuta_gerada` builds the contract's data from the sale and its linked card (`minuta_atendimento.combinar`); the card's people carry the spouse
of their global record (`clientes.conjuge_cliente_id`). This module puts what THIS SALE recorded on top of it, read through the one envolvidos
fold (`Processo.envolvidos`, `envolvidos.aplicar`), never a second reader:

- the SPOUSE of each party (`conjuge_vinculado`) is the one qualified, with the fact's regime de bens and wedding date when it carries them;
  the card's other spouse leaves the contract and the swap is returned as a difference;
- with no spouse fact yet, the card's spouse stays and is RETURNED as such (`conjuges[].origem == "atendimento"`): the screen warns, never silent;
- a PROCURADOR of a party, a COMPANY party (its CNPJ, from the company's own box) and its REPRESENTANTE LEGAL join the contract's data;
- anyone the sale names that the card's loader cannot read stops the contract by name (`ENVOLVIDO_NAO_ENCONTRADO`).

Pure: the people and companies are read by the two callables (`ler_pessoas(ids) -> {id: Pessoa}`, `ler_empresas(ids) -> {id: ParteJuridica}`,
the card loader behind `atendimentos.Atendimentos.qualificar`), whatever role or side they come back with: this module sets both.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any, Callable, Iterable, Mapping, Optional, Sequence

from . import envolvidos as env

#: the generator's side lists and the role its principal person holds there
_LADOS = (("vendedor", "vendedores", "proprietario"), ("comprador", "compradores", "comprador"))
_SEM_LEITURA = "Quem esta venda registra como {papel} não foi encontrado no cadastro. Confira as partes da venda."
_PAPEL_DO_GERADOR = {"representante_legal": "representante"}


@dataclass
class Qualificada:
    dados: Any
    #: one per party with a spouse in the contract: `{lado, cliente_id, nome, conjuge_cliente_id, conjuge_nome, origem, regime_de_bens,
    #: data_casamento}`; `origem` = "venda" (a fact of this sale) or "atendimento" (the card's record: no fact here yet)
    conjuges: list[dict[str, Any]] = field(default_factory=list)
    diferencas: list[dict[str, Any]] = field(default_factory=list)
    bloqueios: list[dict[str, Any]] = field(default_factory=list)


def _data(v: Any) -> Optional[date]:
    if isinstance(v, date) or v is None:
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError:
        return None


def _bloqueio(papel: str) -> dict[str, Any]:
    return {"codigo": "ENVOLVIDO_NAO_ENCONTRADO", "mensagem": _SEM_LEITURA.format(papel=papel.replace("_", " "))}


def _principais(lista: Sequence[Any], lado: str, papel: str, partes: Sequence[str]) -> dict[str, int]:
    """`{sale's person id: index in the side list}`: the contract's person who IS that party (same id, or -- a sale without a card -- the one
    confirmed person of a side that links exactly one person)."""
    out: dict[str, int] = {}
    for i, p in enumerate(lista):
        if p.papel != papel:
            continue
        if p.cliente_id in partes:
            out[p.cliente_id] = i
        elif p.cliente_id == f"processo-{lado}" and len(partes) == 1:
            out[partes[0]] = i
    return out


def a_ler(dados: Any, envolvidos: Iterable[Mapping[str, Any]]) -> tuple[list[str], list[str]]:
    """The people and companies the sale names that the contract's data does not hold yet (what the loader must read)."""
    tem = {p.cliente_id for _, campo, _ in _LADOS for p in getattr(dados, campo)}
    empresas = {pj.empresa_id for pj in dados.partes_pj}
    pessoas = [e["id"] for e in envolvidos if e["tipo"] == "pessoa" and e["papel"] not in env.LADOS and e["id"] not in tem
               and e["papel"] in ("conjuge", "procurador", "representante_legal")]
    firmas = [e["id"] for e in envolvidos if e["tipo"] == "empresa" and e["papel"] in env.LADOS and e["id"] not in empresas]
    return list(dict.fromkeys(pessoas)), list(dict.fromkeys(firmas))


def qualificar(dados: Any, envolvidos: Sequence[Mapping[str, Any]], ler_pessoas: Callable[[list[str]], Mapping[str, Any]],
               ler_empresas: Callable[[list[str]], Mapping[str, Any]]) -> Qualificada:
    """`dados` with the parties qualified by this sale's facts (see the module docstring)."""
    envs = list(envolvidos)
    ids_p, ids_e = a_ler(dados, envs)
    lidos_p = dict(ler_pessoas(ids_p)) if ids_p else {}
    lidos_e = dict(ler_empresas(ids_e)) if ids_e else {}
    q = Qualificada(dados)
    lados = {campo: list(getattr(dados, campo)) for _, campo, _ in _LADOS}
    partes_pj = list(dados.partes_pj)

    def pessoa(cid: str, lado: str, papel: str, campo: str, **extra: Any) -> Optional[Any]:
        """The person on `campo` (an existing row, else the loader's), set to `papel` on `lado`. None (and a stop) when unreadable."""
        existente = next((p for p in lados[campo] if p.cliente_id == cid), None)
        if existente is not None:
            return replace(existente, **extra) if extra else existente
        lido = lidos_p.get(cid)
        if lido is None:
            q.bloqueios.append(_bloqueio(papel))
            return None
        return replace(lido, lado=lado, papel=_PAPEL_DO_GERADOR.get(papel, papel), **extra)

    def por(lista: list[Any], cid: str, novo: Any) -> None:
        i = next((i for i, p in enumerate(lista) if p.cliente_id == cid), None)
        lista.__setitem__(i, novo) if i is not None else lista.append(novo)

    # the company parties first: a representante points at its company's party id
    parte_da_empresa: dict[str, tuple[str, str]] = {}                   # empresa_id -> (parte_id, lado)
    for e in envs:
        if e["tipo"] != "empresa" or e["papel"] not in env.LADOS:
            continue
        lado, papel = e["papel"], ("proprietario" if e["papel"] == "vendedor" else "comprador")
        ja = next((pj for pj in partes_pj if pj.empresa_id == e["id"]), None)
        if ja is None:
            lida = lidos_e.get(e["id"])
            if lida is None:
                q.bloqueios.append(_bloqueio(f"empresa {lado}"))
                continue
            ja = replace(lida, parte_id=f"venda-empresa-{e['id']}", lado=lado, papel=papel)
            partes_pj.append(ja)
        parte_da_empresa[e["id"]] = (ja.parte_id, ja.lado)

    for lado, campo, papel_principal in _LADOS:
        lista = lados[campo]
        partes = [e["id"] for e in envs if e["papel"] == lado and e["tipo"] == "pessoa"]
        principais = _principais(lista, lado, papel_principal, partes)
        for sid, i in sorted(principais.items(), key=lambda kv: kv[1]):
            principal = lista[i]
            fato = env.conjuge_de(envs, sid)
            if fato is None:
                if principal.conjuge_cliente_id:
                    atual = next((p for p in lista if p.cliente_id == principal.conjuge_cliente_id), None)
                    q.conjuges.append(_linha(lado, sid, principal, principal.conjuge_cliente_id, atual, "atendimento"))
                continue
            regime = fato.get("regime_de_bens") or principal.regime_bens
            casamento = _data(fato.get("data_casamento")) or principal.data_casamento
            novo = pessoa(fato["id"], lado, "conjuge", campo)
            if novo is None:
                continue
            anterior = principal.conjuge_cliente_id
            if anterior and anterior != fato["id"]:
                antigo = next((p for p in lista if p.cliente_id == anterior and p.papel == "conjuge"), None)
                q.diferencas.append({"parte": lado, "campo": "conjuge", "rotulo": "Cônjuge", "venda": novo.nome,
                                     "atendimento": antigo.nome if antigo is not None else None})
                if antigo is not None:
                    lista.remove(antigo)
            principal = replace(principal, conjuge_cliente_id=fato["id"], regime_bens=regime, data_casamento=casamento)
            lista[lista.index(next(p for p in lista if p.cliente_id == principal.cliente_id))] = principal
            novo = replace(novo, papel="conjuge", lado=lado, conjuge_cliente_id=principal.cliente_id, regime_bens=regime, data_casamento=casamento,
                           estado_civil=novo.estado_civil or principal.estado_civil)
            por(lista, novo.cliente_id, novo)
            q.conjuges.append(_linha(lado, sid, principal, fato["id"], novo, "venda"))

    # procuradores (of a person or a company party) and representantes legais (of a company party)
    for e in envs:
        if e["tipo"] != "pessoa" or e["papel"] not in ("procurador", "representante_legal"):
            continue
        if e["de_tipo"] == "empresa":
            if e["de_id"] not in parte_da_empresa:
                continue                                             # its company could not be read: already stopped above
            parte_id, lado = parte_da_empresa[e["de_id"]]
            extra = {"representa_parte_id": parte_id} if e["papel"] == "representante_legal" else {}
        else:
            lado = e.get("lado")
            extra = {}
        if lado not in env.LADOS:
            continue
        campo = next(c for lo, c, _ in _LADOS if lo == lado)
        novo = pessoa(e["id"], lado, e["papel"], campo, **extra)
        if novo is not None:
            por(lados[campo], novo.cliente_id, novo)

    # NOC-REMEDIATE[contrato-conjuge-da-venda-empresas]: a spouse brought in by the sale does not bring the Crednet companies the card loader
    # derives for certificandos (`DadosContrato.empresas` / `clientes_com_crednet` stay the card's) — 2026-12-17
    q.dados = replace(dados, partes_pj=partes_pj, **lados)
    return q


def _linha(lado: str, sid: str, principal: Any, conjuge_id: str, conjuge: Any, origem: str) -> dict[str, Any]:
    regime = conjuge.regime_bens if origem == "venda" and conjuge is not None else principal.regime_bens
    casamento = principal.data_casamento
    return {"lado": lado, "cliente_id": sid, "nome": principal.nome, "conjuge_cliente_id": conjuge_id,
            "conjuge_nome": conjuge.nome if conjuge is not None else None, "origem": origem, "regime_de_bens": regime,
            "data_casamento": casamento.isoformat() if casamento else None}


__all__ = ["Qualificada", "a_ler", "qualificar"]
