"""Pure rules of the lead's "ficha": what the campaign already tells (the property and the form answers), who the property's captador is, who a lead
waits under before it is distributed. Nothing here reads a store or writes anything: the service hands the rows in.

Truths, in one place:
- The property's captador is its MAIN broker as the ad-lead intake stored it: Vista's `CodigoCorretor` (== the property's `Agenciador`), the
  `imovel_corretores` row with `papel = principal` and `principal_origem = vista` (`determinar_principal`). The per-broker `agenciador` flag of the
  roster says what a PERSON is, not who captured THIS property, so it is not used. A principal the org's fallback chose (`principal_origem =
  fallback`: Vista did not inform one) is "padrao", never presented as a captador and never preselected. Only an ACTIVE roster broker counts.
- The campaign never overwrites what a person answered, and never invents: a key with nothing to say is simply absent.
"""
from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

from noctusai_lib.primitives.accents import fold_accents

CAPTADOR_VISTA, CAPTADOR_PADRAO = "vista", "padrao"
#: origins a screen may PRESELECT as the captador (the "padrao" one is not a captador)
CAPTADOR_SUGERIVEL = (CAPTADOR_VISTA,)


def nome_da_origem(slug: Optional[str], rotulos: Mapping[str, str]) -> Optional[str]:
    """The source as a person reads it: the source's own label, else the slug spelled out ("meta-lead-ads" -> "Meta lead ads")."""
    if not slug:
        return None
    if rotulos.get(slug):
        return rotulos[slug]
    texto = str(slug).replace("-", " ").replace("_", " ").strip()
    return texto[:1].upper() + texto[1:] if texto else None


def referencia_do_imovel(codigo: Optional[str], imovel: Optional[Mapping[str, Any]]) -> Optional[str]:
    """The reference (e.g. ONE0000) only when the property exists in Vista's mirror; a launch name is a name, not a reference."""
    return codigo if codigo and imovel else None


def _txt(v: Any) -> Optional[str]:
    return v.strip() if isinstance(v, str) and v.strip() else None


def _brl(valor: Any) -> Optional[str]:
    try:
        n = float(valor)
    except (TypeError, ValueError):
        return None
    return "R$ " + f"{n:,.0f}".replace(",", ".") if n > 0 else None


def perfil_da_campanha(qualificacao: Optional[Mapping[str, Any]], codigo: Optional[str], imovel: Optional[Mapping[str, Any]]) -> dict[str, str]:
    """`{criterio: texto}` the campaign already tells, mapped to the profile keys. Only what is known; labelled as campaign by the screen.

    imovel_visto <- the property (title and reference, or the launch's name) · regiao <- the region answered in the form, else the property's city ·
    faixa_valor <- the budget answered in the form (never the property's price: that is not what the client can pay) · prazo <- the buying phase
    answered · quartos <- the property's rooms · operacao <- the property's purpose when it is exactly one of sale / rent."""
    q = qualificacao if isinstance(qualificacao, Mapping) else {}
    out: dict[str, str] = {}
    if codigo:
        if imovel:
            titulo = _txt(imovel.get("titulo"))
            out["imovel_visto"] = f"{titulo} ({codigo})" if titulo else codigo
        else:
            out["imovel_visto"] = codigo
    regiao = q.get("regiao_interesse")
    resposta = _txt(regiao.get("resposta")) if isinstance(regiao, Mapping) else _txt(regiao)
    if isinstance(regiao, Mapping) and regiao.get("confirmou") is not None:
        resposta = None                                         # a yes/no to "are you looking in X?" names no region
    cidade = _txt((imovel or {}).get("cidade"))
    if resposta or cidade:
        out["regiao"] = resposta or str(cidade)
    faixa = _txt(q.get("orcamento_texto")) or _brl(q.get("orcamento_max"))
    if faixa:
        out["faixa_valor"] = faixa
    prazo = _txt(q.get("fase_compra_texto"))
    if prazo:
        out["prazo"] = prazo
    quartos = (imovel or {}).get("dormitorios")
    if isinstance(quartos, int) and not isinstance(quartos, bool) and quartos > 0:
        out["quartos"] = f"{quartos} quarto" + ("" if quartos == 1 else "s")
    fins = {fold_accents(str(f)).casefold() for f in ((imovel or {}).get("finalidades") or [])}
    venda, aluguel = "venda" in fins, ("aluguel" in fins or "locacao" in fins)
    if venda != aluguel:
        out["operacao"] = "comprar" if venda else "alugar"
    return out


def lead_mais_novo(leads: Sequence[Mapping[str, Any]]) -> Optional[Mapping[str, Any]]:
    """The newest lead that carries campaign answers (a repeat contact uses the newest one)."""
    com = [x for x in leads if x.get("qualificacao_form")]
    return max(com, key=lambda x: str(x.get("created_at") or "")) if com else None


def captador_do_imovel(imovel: Optional[Mapping[str, Any]], linhas: Sequence[Mapping[str, Any]], roster: Mapping[str, str]) -> Optional[dict[str, Any]]:
    """`{id, nome, origem}` of the property's captador, or None. `roster` = active roster brokers `{id: nome}`; `linhas` = `imovel_corretores` rows
    still on the property. `origem` = `vista` (Vista named the main broker) | `padrao` (the org's fallback stands in: Vista did not inform)."""
    if not imovel:
        return None
    principal = next((x for x in linhas if x.get("papel") == "principal" and x.get("corretor_id") and str(x["corretor_id"]) in roster), None)
    if principal is None:
        return None
    cid = str(principal["corretor_id"])
    return {"id": cid, "nome": roster[cid], "origem": CAPTADOR_VISTA if principal.get("principal_origem") == "vista" else CAPTADOR_PADRAO}


def sugerivel(captador: Optional[Mapping[str, Any]]) -> Optional[str]:
    """The id a form may preselect (only a real captador, never the org's stand-in)."""
    return str(captador["id"]) if captador and captador.get("origem") in CAPTADOR_SUGERIVEL else None


def responsavel_do_caso(corretor_id: Optional[str], aberto: bool, responsavel_id: Optional[str], roster: Mapping[str, str]) -> Optional[dict[str, str]]:
    """Who the case waits under while it has no broker: the configured person, only if still an active roster broker. Derived on read."""
    if corretor_id or not aberto or not responsavel_id or str(responsavel_id) not in roster:
        return None
    return {"id": str(responsavel_id), "nome": roster[str(responsavel_id)]}
