"""The CLOSED field lists of what Bia reads (CONTRACT §4.3 / §11.2): a positive list, never a blocklist.

A read tool's answer reaches the model only through :func:`projetar`: a key not named here is dropped (so a field the BFF
or social-wiring adds tomorrow, a surname, a CPF, an amount, never reaches the prompt unreviewed). Free text is scraped
(:mod:`app.assistente_interno.raspador`); it travels as ``{texto, autor_papel, origem}``. This module is pure."""
from __future__ import annotations

from typing import Any

from app.assistente_interno.raspador import COMENTARIO_MAX, ScraperFalhou, mascarar, primeiro_nome

__all__ = ["CAMPO_OMITIDO", "FERRAMENTAS_LEITURA", "LIMITES", "OMITIDO_POR_SEGURANCA", "projetar", "textos_livres"]

OMITIDO_POR_SEGURANCA = "[conteúdo omitido por segurança]"
CAMPO_OMITIDO = "[campo omitido]"
RESULTADO_MAX_BYTES = 12 * 1024

#: The whole read catalogue (the only tools the capability may name).
FERRAMENTAS_LEITURA: tuple[str, ...] = (
    "processos_listar", "processo_ver", "processo_status", "processo_historico", "processo_comentarios",
    "processo_propostas", "processo_participantes", "processo_metricas",
)
#: per-tool cap on the items shown (lists <= 30, comments <= 20)
LIMITES: dict[str, int] = {"processos_listar": 30, "processo_historico": 30, "processo_comentarios": 20}

_ITEM: dict[str, tuple[str, ...]] = {
    "processos_listar": ("id", "numero", "etapa", "situacao", "atualizado_em", "n_pendencias"),
    "processo_historico": ("evento_tipo", "em", "ator_papel"),
    "processo_comentarios": ("texto", "autor_papel", "visibilidade", "em", "origem"),
    "processo_propostas": ("estado", "em", "autor_papel"),  # never an amount
    "processo_participantes": ("papel", "lado", "primeiro_nome", "origem"),
}
_FICHA = ("id", "numero", "etapa", "situacao", "criado_em", "atualizado_em", "tipo_negocio")

def _escalar(valor: Any) -> Any:
    """A scalar the model may see: bool/int/float pass, a string is cut (identifiers, enums, dates)."""
    if isinstance(valor, (bool, int, float)) or valor is None:
        return valor
    if isinstance(valor, str):
        return valor[:80]
    return None


def _item(nome: str, bruto: Any) -> dict[str, Any] | None:
    if not isinstance(bruto, dict):
        return None
    out: dict[str, Any] = {}
    for chave in _ITEM[nome]:
        if chave not in bruto:
            continue
        valor = bruto[chave]
        if chave == "primeiro_nome":
            nome_ = primeiro_nome(valor)
            if nome_:
                out["primeiro_nome"] = nome_
        elif chave == "texto":
            try:
                out["texto"] = mascarar(str(valor), limite=COMENTARIO_MAX)
            except ScraperFalhou:
                out["texto"] = CAMPO_OMITIDO  # the scraper failed: the field is omitted, never shipped raw
        else:
            out[chave] = _escalar(valor)
    if nome in ("processo_comentarios", "processo_participantes"):
        out["origem"] = "externo"  # server-known label: outside text is data, whoever wrote it
    return out


def _mascara_curta(valor: Any) -> str | None:
    if not isinstance(valor, str):
        return None
    try:
        return mascarar(valor, limite=120)
    except ScraperFalhou:
        return None


def projetar(nome: str, resposta: dict[str, Any]) -> dict[str, Any]:
    """The BFF answer reduced to the closed list of ``nome``. ``resposta`` = ``{ok, truncado, avisos, dados}``."""
    dados = resposta.get("dados") if isinstance(resposta, dict) else None
    dados = dados if isinstance(dados, (dict, list)) else {}
    out: dict[str, Any] = {}
    if nome in _ITEM:
        itens = dados.get("itens") if isinstance(dados, dict) else dados
        itens = itens if isinstance(itens, list) else []
        limite = LIMITES.get(nome, 30)
        out["itens"] = [i for i in (_item(nome, x) for x in itens[:limite]) if i]
    elif nome == "processo_ver" and isinstance(dados, dict):
        out = {k: _escalar(dados[k]) for k in _FICHA if k in dados}
        imovel = dados.get("imovel_resumo")
        if isinstance(imovel, dict):
            out["imovel_resumo"] = {k: _mascara_curta(imovel.get(k)) for k in ("tipo", "bairro") if k in imovel}
    elif nome == "processo_status" and isinstance(dados, dict):
        out = {k: _escalar(dados[k]) for k in ("etapa", "situacao") if k in dados}
        if "proxima_acao" in dados:
            out["proxima_acao"] = _mascara_curta(dados["proxima_acao"])
        pend = dados.get("pendencias")
        out["pendencias"] = [
            {"tipo": _mascara_curta(p.get("tipo")), "situacao": _escalar(p.get("situacao"))}
            for p in (pend if isinstance(pend, list) else [])[:30] if isinstance(p, dict)
        ]
    elif nome == "processo_metricas" and isinstance(dados, dict):
        out = {k: v for k, v in ((k, _escalar(dados.get(k))) for k in ("dias_na_etapa", "dias_totais")) if v is not None}
        cont = dados.get("contagens")
        if isinstance(cont, dict):
            out["contagens"] = {str(k)[:40]: v for k, v in cont.items() if isinstance(v, int) and not isinstance(v, bool)}
    out["truncado"] = bool(resposta.get("truncado")) if isinstance(resposta, dict) else False
    return out


def textos_livres(nome: str, projetado: dict[str, Any]) -> list[dict[str, Any]]:
    """The free-text items of a projected answer (the ones the injection triage must clear before the model sees them)."""
    if nome != "processo_comentarios":
        return []
    return [i for i in projetado.get("itens", []) if isinstance(i, dict) and "texto" in i]
