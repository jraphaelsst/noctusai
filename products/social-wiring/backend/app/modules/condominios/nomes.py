"""The condomínio's NAME of a property, and the case title built from it (owner 2026-12-21: `ONE9999 - São Paulo II`), one answer for the
lead case (`pre_venda`) and the sale (`processos`).

Same precedence as the contract (`contrato_gerador.carregador._empreendimento`): the ATTACHED condomínio (the validated master list) > the
operator's typed name > what Vista calls it (`empreendimento`, which the caller already read with the property)."""
from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

LOTE = 100


def _txt(v: Any) -> Optional[str]:
    return v.strip() if isinstance(v, str) and v.strip() else None


def nomes_por_codigo(client: Any, org_id: str, codigos: Sequence[str]) -> dict[str, str]:
    """`{CODIGO: name}` of the properties somebody linked or typed a condomínio for (one read per 100; the rest is Vista's to answer)."""
    alvo = sorted({c.strip().upper() for c in codigos if c and c.strip()})
    out: dict[str, str] = {}
    for i in range(0, len(alvo), LOTE):
        rows = (client.table("imovel_dados").select("codigo,empreendimento_manual,condominios(nome)").eq("org_id", str(org_id))
                .in_("codigo", alvo[i:i + LOTE]).execute().data or [])
        for r in rows:
            nome = _txt((r.get("condominios") or {}).get("nome")) or _txt(r.get("empreendimento_manual"))
            if nome:
                out[str(r["codigo"]).strip().upper()] = nome
    return out


def condominio_de(codigo: str, empreendimento: Any, nomes: Mapping[str, str]) -> Optional[str]:
    return nomes.get(codigo.strip().upper()) or _txt(empreendimento)


def titulo_do_caso(codigo: Optional[str], imovel: Optional[Mapping[str, Any]]) -> Optional[str]:
    """`REF - condomínio`; a property outside a condomínio keeps its own name after the reference (`REF - ad title`); a code that is not a
    known property (a launch's name) is the title by itself."""
    if not codigo:
        return None
    nome = _txt((imovel or {}).get("condominio")) or _txt((imovel or {}).get("titulo"))
    return f"{codigo} - {nome}" if nome and nome != codigo else codigo
