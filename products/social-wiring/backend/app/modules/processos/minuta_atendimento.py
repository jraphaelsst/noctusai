"""The contract's data of a sale linked to its card_hub atendimento: the sale first, the card fills what the sale lacks (owner decision 2026-12-14).

Pure: `combinar(venda, card, codigo)` takes the two `DadosContrato` (the sale's own, `minuta_gerada.montar_dados`; the card's, read by its loader)
and answers one, plus every DIFFERENCE found and what stops the generation. Precedence:

- PRICE and PAYMENT are the accepted composition, always. A card installment of the same kind lends only what the composition does not hold: who
  receives it, how it is paid, the split, the corretagem trigger, and the due date when the composition has none.
- The PARTIES: what the team confirmed on the sale wins, field by field. An address, a marital status (with its regime and date) and an RG (with its
  issuer) are ONE fact each: when the two sides disagree the sale's is used alone, never completed with half of the card's.
- Everything else (matrícula, terms, intermediation, signing company, witnesses, certidões) exists only on the card and comes from it.

A confirmed person is matched to the card's by CPF, then by name when one side has no CPF. Nobody matching stops the generation: two people are never
glued into one. Every difference is returned, so the screen shows both values; nothing is chosen in silence."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from typing import Any, Optional

from noctusai_lib.primitives.accents import fold_accents

from . import rotulos
from .atendimentos import canonico

LADOS = (("vendedor", "vendedores"), ("comprador", "compradores"))
_ENDERECO = ("logradouro", "numero", "complemento", "bairro", "cidade", "uf", "cep")
_TIPOS = {"sinal": "Sinal", "intermediaria": "Parcela", "financiamento": "Financiamento", "saldo": "Saldo", "permuta": "Permuta"}
#: the composition's due-date options as the card's marcos (`card_hub.marcos_prazo`): the same moment in the two vocabularies
_MARCO_DO_CARD = {
    "na_assinatura": "assinatura_contrato_particular", "na_apresentacao_do_boleto": "apresentacao_boleto_financiamento",
    "na_assinatura_do_contrato_de_financiamento": "assinatura_contrato_financiamento", "na_assinatura_da_escritura": "assinatura_escritura",
}

MENSAGENS = {
    "ATENDIMENTO_DE_OUTRO_IMOVEL": "O atendimento ligado a esta venda trata de outro imóvel. Escolha o atendimento deste imóvel.",
    "PESSOA_FORA_DO_ATENDIMENTO": "Quem vocês confirmaram como {lado} nesta venda não está no atendimento. Confira o CPF e o nome nos dois lugares.",
    "CONJUGE_EM_CONFLITO": "O atendimento tem um cônjuge para o {lado}, mas o estado civil confirmado na venda não tem cônjuge. Confira o estado civil.",
}


@dataclass
class Combinado:
    dados: Any
    #: `[{parte, campo, rotulo, venda, atendimento}]`: both values as a person reads them; the sale's is the one used
    diferencas: list[dict[str, Any]] = field(default_factory=list)
    bloqueios: list[dict[str, Any]] = field(default_factory=list)
    #: the sides (`vendedor`, `comprador`) whose people are the card's: only theirs may lend a document
    lados: tuple[str, ...] = ()


def bloqueio(codigo: str, mensagem: Optional[str] = None, **kw: str) -> dict[str, Any]:
    return {"codigo": codigo, "mensagem": mensagem or MENSAGENS[codigo].format(**kw)}


def _dobrado(v: Any) -> str:
    return " ".join(fold_accents(str(v or "")).casefold().split())


def _chave(campo: str, v: Any) -> str:
    """The value as compared: documents and CEP by their letters and digits, words without accents, case or spare spaces."""
    if campo in ("cpf", "rg", "cep"):
        return "".join(c for c in _dobrado(v) if c.isalnum())
    return _dobrado(v)


def _texto(campo: str, v: Any) -> Optional[str]:
    from app.modules.card_hub.contrato_gerador.frases import REGIME_EXTENSO
    from app.modules.card_hub.contrato_gerador.validacao_extracao import _ESTADO_CIVIL_ROTULO

    if v in (None, ""):
        return None
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, Decimal):
        return "R$ " + f"{v:,.2f}".translate(str.maketrans(",.", ".,"))
    if campo == "estado_civil":
        return _ESTADO_CIVIL_ROTULO.get(v, str(v))
    if campo == "regime_bens":
        t = REGIME_EXTENSO.get(v, str(v))
        return t[:1].upper() + t[1:]
    return str(v)


class _Diferencas(list):
    def ver(self, parte: str, campo: str, rotulo: str, venda: Any, atendimento: Any, *, igual: Optional[bool] = None) -> bool:
        """Records the two values when both exist and disagree; answers whether they agree (a missing one never disagrees)."""
        if venda in (None, "") or atendimento in (None, ""):
            return True
        ok = (_chave(campo, venda) == _chave(campo, atendimento)) if igual is None else igual
        if not ok:
            self.append({"parte": parte, "campo": campo, "rotulo": rotulo, "venda": _texto(campo, venda), "atendimento": _texto(campo, atendimento)})
        return ok


# --------------------------------------------------------------------------- the parties


def _a_mesma(confirmada: Any, do_card: list[Any]) -> Optional[Any]:
    """The card's person who IS the confirmed one, or None. Two different CPFs are two people, whatever the names say."""
    from app.modules.card_hub.contrato_gerador.dados import signatarios

    cpf = _chave("cpf", confirmada.cpf)
    if cpf:
        achada = next((p for p in do_card if _chave("cpf", p.cpf) == cpf), None)
        if achada is not None:
            return achada
    nome = _dobrado(confirmada.nome)
    sem_conflito = [p for p in do_card if not (cpf and _chave("cpf", p.cpf))]
    if nome:
        iguais = [p for p in sem_conflito if _dobrado(p.nome) == nome]
        return iguais[0] if len(iguais) == 1 else None
    if cpf:
        return None
    assinam = signatarios(do_card)                        # neither a CPF nor a name was confirmed: only an only person can be meant
    return assinam[0] if len(assinam) == 1 else None


def _endereco(venda: Any, card: Any, difs: _Diferencas, parte: str) -> Any:
    if not any(getattr(venda, c) for c in _ENDERECO):
        return card

    def linha(e: Any) -> str:
        return ", ".join(str(v) for v in (getattr(e, c) for c in _ENDERECO) if v)

    em_comum = [c for c in _ENDERECO if getattr(venda, c) and getattr(card, c)]
    igual = all(_chave(c, getattr(venda, c)) == _chave(c, getattr(card, c)) for c in em_comum)
    if not difs.ver(parte, "endereco", "Endereço", linha(venda), linha(card), igual=igual):
        return venda
    return replace(card, **{c: getattr(venda, c) for c in _ENDERECO if getattr(venda, c)})


def _faltantes(p: Any, do_card: list[str]) -> list[str]:
    """The card's own qualification rule over the merged person, keeping what that rule cannot see (the spouse's own gaps)."""
    from app.modules.card_hub import documento_checklist_service as regra

    linha = {"nome_oficial": p.nome, "nacionalidade": p.nacionalidade, "profissao": p.profissao, "estado_civil": p.estado_civil, "cpf": p.cpf,
             "regime_bens": p.regime_bens, "data_casamento": p.data_casamento.isoformat() if p.data_casamento else None,
             **{f"endereco_{c}": getattr(p.endereco, c) for c in _ENDERECO}}
    faltando = regra._faltantes_qualificacao(linha)
    if p.estado_civil in regra._ESTADOS_QUE_EXIGEM_CONJUGE:
        if not p.conjuge_cliente_id:
            faltando.append("conjuge")
        elif "conjuge_qualificacao" in do_card:
            faltando.append("conjuge_qualificacao")
    return faltando


def _pessoa(venda: Any, card: Any, difs: _Diferencas, parte: str) -> Any:
    """One person: the confirmed fields over the card's row."""
    novo: dict[str, Any] = {}
    for campo, rotulo in (("nome", "Nome completo"), ("cpf", "CPF"), ("nacionalidade", "Nacionalidade"), ("genero", "Gênero"), ("profissao", "Profissão")):
        if getattr(venda, campo):
            difs.ver(parte, campo, rotulo, getattr(venda, campo), getattr(card, campo))
            novo[campo] = getattr(venda, campo)
    if venda.profissao:
        novo["profissao_origem"] = "manual"                # the team confirmed it
    # RG + issuer: one document
    if venda.rg or venda.rg_orgao:
        mesmo = difs.ver(parte, "rg", "RG", venda.rg, card.rg)
        difs.ver(parte, "rg_orgao", "Órgão expedidor do RG", venda.rg_orgao, card.rg_orgao)
        novo["rg"] = venda.rg or card.rg
        novo["rg_orgao"] = venda.rg_orgao or (card.rg_orgao if mesmo else None)
        novo["identidade_tipo"] = card.identidade_tipo if mesmo else None
    # marital status + regime + date: one fact
    if venda.estado_civil or venda.regime_bens or venda.data_casamento:
        mesmo = difs.ver(parte, "estado_civil", "Estado civil", venda.estado_civil, card.estado_civil)
        if mesmo:
            difs.ver(parte, "regime_bens", "Regime de bens", venda.regime_bens, card.regime_bens)
            difs.ver(parte, "data_casamento", "Data do casamento", venda.data_casamento, card.data_casamento)
        for campo in ("estado_civil", "regime_bens", "data_casamento"):
            novo[campo] = getattr(venda, campo) or (getattr(card, campo) if mesmo else None)
    novo["endereco"] = _endereco(venda.endereco, card.endereco, difs, parte)
    confirmados = {"cpf": venda.cpf, "rg": venda.rg, "rg_orgao_expedidor": venda.rg_orgao}
    novo["identidade_nao_verificada"] = [c for c in card.identidade_nao_verificada if not confirmados.get(c)]
    out = replace(card, **novo)
    out.faltando_qualificacao = _faltantes(out, card.faltando_qualificacao)
    return out


# --------------------------------------------------------------------------- the payment


def _pares(venda: list[Any], card: list[Any]) -> dict[str, Any]:
    """`{sale installment id: the card's one}`: same kind and value when that names one, else the only one of its kind on both sides."""
    out: dict[str, Any] = {}

    def casar(chave: Any) -> None:
        livres_v = [p for p in venda if p.id not in out]
        usados = {c.id for c in out.values()}
        livres_c = [p for p in card if p.id not in usados]
        for p in livres_v:
            meus = [x for x in livres_v if chave(x) == chave(p)]
            deles = [x for x in livres_c if chave(x) == chave(p)]
            if len(meus) == len(deles) == 1:
                out[p.id] = deles[0]

    casar(lambda p: (p.tipo, p.valor))
    casar(lambda p: p.tipo)
    return out


def _quando(p: Any) -> Optional[str]:
    """When an installment is due, as a person reads it."""
    from app.modules.card_hub.marcos_prazo import MARCO_DATA, ROTULOS

    if p.vencimento is not None:
        return p.vencimento.strftime("%m/%Y" if p.vencimento_precisao == "mes" else "%d/%m/%Y")
    if p.vencimento_marco and p.vencimento_marco != MARCO_DATA:
        rotulo = ROTULOS.get(p.vencimento_marco, p.vencimento_marco)
        return f"{p.vencimento_prazo_dias} dias corridos: {rotulo[:1].lower()}{rotulo[1:]}" if p.vencimento_prazo_dias else rotulo
    return p.evento or None


def _mesmo_prazo(venda: Any, card: Any) -> bool:
    if venda.vencimento or card.vencimento:
        return (venda.vencimento, venda.vencimento_precisao) == (card.vencimento, card.vencimento_precisao)
    if card.vencimento_marco:
        codigo = next((c for c, m in _MARCO_DO_CARD.items() if m == card.vencimento_marco), None)
        dias = card.vencimento_prazo_dias or 0
        esperado = em_dias(dias, codigo) if dias and codigo else (rotulos.OPCOES.get(codigo) if codigo else None)
        return _dobrado(venda.evento) == _dobrado(esperado)
    return _dobrado(venda.evento) == _dobrado(card.evento)


def em_dias(dias: int, apos: Optional[str]) -> str:
    """"Em 30 dias corridos após a assinatura do contrato particular"."""
    return " ".join(x for x in (f"Em {dias} dias corridos" if dias != 1 else "Em 1 dia corrido", rotulos.APOS_DOS_MARCOS.get(apos or "")) if x)


def _parcelas(venda: list[Any], card: list[Any], difs: _Diferencas) -> list[Any]:
    def resumo(ps: list[Any]) -> str:
        return " + ".join(f"{_TIPOS.get(p.tipo, p.tipo)} {_texto('valor', p.valor) or 'sem valor'}" for p in ps)

    if card:
        difs.ver("venda", "pagamento", "Forma de pagamento", resumo(venda), resumo(card),
                 igual=Counter((p.tipo, p.valor) for p in venda) == Counter((p.tipo, p.valor) for p in card))
    pares, out = _pares(venda, card), []
    for n, p in enumerate(venda, start=1):
        c = pares.get(p.id)
        if c is None:
            out.append(p)
            continue
        nome = f"{_TIPOS.get(p.tipo, p.tipo)} {_texto('valor', p.valor)}"
        difs.ver("venda", f"fgts_{n}", f"FGTS — {nome}", p.valor_fgts, c.valor_fgts, igual=p.valor_fgts == c.valor_fgts)
        tem_prazo = _quando(p) is not None
        if tem_prazo:
            difs.ver("venda", f"prazo_{n}", f"Quando é pago — {nome}", _quando(p), _quando(c), igual=_mesmo_prazo(p, c))
        # a split written in reais only fits an installment of the same value
        divisao = c.divisao if (p.valor == c.valor or all(d.valor is None for d in c.divisao)) else ()
        out.append(replace(
            p, id=c.id, favorecido_id=c.favorecido_id, forma_pagamento=c.forma_pagamento, divisao=divisao, confissao_divida=c.confissao_divida,
            dispara_corretagem=c.dispara_corretagem,
            **({} if tem_prazo else {k: getattr(c, k) for k in ("vencimento", "vencimento_precisao", "vencimento_marco", "vencimento_prazo_dias", "evento")})))
    return out


# --------------------------------------------------------------------------- the whole


def combinar(venda: Any, card: Any, codigo: Optional[str]) -> Combinado:
    """`venda` completed by `card`. `codigo`: the property of the sale; card data read for another one is refused whole (the sale's alone is returned)."""
    alvo = canonico(codigo)
    if any(c and canonico(c) != alvo for c in (getattr(card.imovel, "codigo", None), card.matricula.codigo)):
        return Combinado(venda, [], [bloqueio("ATENDIMENTO_DE_OUTRO_IMOVEL")])
    from app.modules.card_hub.documento_checklist_service import _ESTADOS_QUE_EXIGEM_CONJUGE

    difs, bloqueios, lados = _Diferencas(), [], []
    partes: dict[str, list[Any]] = {}
    trocadas: dict[str, Any] = {}                          # cliente_id -> the merged person, for the companies that point at their owners
    for lado, campo in LADOS:
        confirmadas, do_card = getattr(venda, campo), list(getattr(card, campo))
        tem_empresa = any(pj.lado == lado for pj in card.partes_pj)
        if not do_card and not tem_empresa:
            partes[campo] = confirmadas
            continue
        antes = len(bloqueios)
        for confirmada in confirmadas:
            achada = _a_mesma(confirmada, do_card)
            if achada is None:
                bloqueios.append(bloqueio("PESSOA_FORA_DO_ATENDIMENTO", lado=lado))
                continue
            if achada.conjuge_cliente_id and confirmada.estado_civil and confirmada.estado_civil not in _ESTADOS_QUE_EXIGEM_CONJUGE \
                    and not achada.convive_uniao_estavel:
                bloqueios.append(bloqueio("CONJUGE_EM_CONFLITO", lado=lado))
            unida = _pessoa(confirmada, achada, difs, lado)
            trocadas[achada.cliente_id] = unida
            do_card = [unida if p is achada else p for p in do_card]
        partes[campo] = do_card
        if len(bloqueios) == antes:
            lados.append(lado)
    difs.ver("venda", "valor", "Valor da venda", venda.valor_negociado, card.valor_negociado, igual=venda.valor_negociado == card.valor_negociado)
    parcelas = _parcelas(venda.parcelas, card.parcelas, difs)
    fin_v, fin_c = venda.financiamento, card.financiamento
    if fin_v.existe and fin_c.existe:
        difs.ver("venda", "financiamento_situacao", "Situação do financiamento", fin_v.situacao, fin_c.situacao)
    financiamento = replace(fin_v, situacao=fin_v.situacao or (fin_c.situacao if fin_v.existe and fin_c.existe else None))
    dados = replace(
        card, **partes, contrato_id=venda.contrato_id, imovel=card.imovel or venda.imovel, valor_negociado=venda.valor_negociado, parcelas=parcelas,
        financiamento=financiamento, permuta_imoveis=[] if not any(p.tipo == "permuta" for p in parcelas) else card.permuta_imoveis,
        empresas=[replace(e, owners=[trocadas.get(o.cliente_id, o) for o in e.owners]) for e in card.empresas], origem=venda.origem)
    return Combinado(dados, list(difs), bloqueios, tuple(lados))


__all__ = ["Combinado", "bloqueio", "combinar", "em_dias"]
