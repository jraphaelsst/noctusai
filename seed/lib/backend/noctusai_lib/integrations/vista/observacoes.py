"""The note we leave in Vista with every edit (owner 2026-11-04: "we shall never edit vista data without a reason and without
leaving a note behind").

The team's internal log lives in the property field `ObsVenda` (sale) -- `ObsLocacao` is presumably the rental twin (no sample seen;
verify with `listarcampos`/`detalhes` before relying on it). Its shape: HEADER lines first (lote/quadra/address, partner code,
owner contact), then a dated log, NEWEST FIRST, one line each: `DD/MM/YY <fonte> informa <o que>. (<autor>)`. Variants exist
(`DD/MM/YYYY - texto (CY)`, `DD/MM/YY: texto`), so a dated line is detected by a leading `\\d{2}/\\d{2}/\\d{2,4}`.

OUR line (one line, no phone, no e-mail, Latin-1 only -- `texto_seguro_vista`):
    DD/MM/YY <fonte> informa via <canal>: <campo> <antes> para <depois>. <motivo>. Conversa: <url> (<autor>)
is inserted just BEFORE the first dated line; with none, appended after the header with one blank line between; an empty field
becomes just the line. Header text is never modified. Pure functions, shared by `VistaClient` and `FakeVistaClient`.

ENCODING (production 2026-12, ONE8048): Vista stores this field as Latin-1 -- our `—` and `→` came back as `?`, while Portuguese
letters survive (they are Latin-1; Vista's own replies carry `Permissão` / `Você`). So every line goes through
`texto_seguro_vista`: the usual typographic symbols become their ASCII form, Latin-1 stays, anything else is dropped.

NO `<` / `>` (production 2026-12-16, CA4461): a write carries its fields in the URL query string (`cadastro=`), and the Azion
WAF in front of the Vista API answers a `>` there (our `antes -> depois`) with its HTML "Bad Request" page -- the request never
reaches Vista. So a change reads `antes para depois`, and `sem_sinais_bloqueados` keeps `<`/`>` out of the WHOLE note field we
send, the team's existing lines included (`->` becomes `para`, a bare `<`/`>` becomes `«`/`»`): otherwise one old line with a
`>` would make the listing uneditable through the API.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any, Mapping, Optional

from noctusai_lib.primitives.accents import fold_accents_ascii

OBS_VENDA = "ObsVenda"
OBS_LOCACAO = "ObsLocacao"
#: the client (cliente) twin of `ObsVenda`: same dated-line pattern (vista.md § 4.8, client edits).
OBS_CLIENTE = "Observacoes"
_DATADA = re.compile(r"^\s*\d{2}/\d{2}/\d{2,4}")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_TEL = re.compile(r"\+?\d[\d\s().-]{8,}\d")
#: Typographic symbols Latin-1 lacks -> their ASCII form (Vista would store them as `?`).
_ASCII = {
    "\u2192": "->", "\u2190": "<-", "\u2194": "<->", "\u21d2": "=>", "\u2014": "-", "\u2013": "-", "\u2212": "-",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u2026": "...",
    "\u2022": "-", "\u00a0": " ", "\u2009": " ", "\u202f": " ",
}


#: Arrow spellings -> words, longest first (`sem_sinais_bloqueados`).
_SETAS = (("<->", " e "), ("<=>", " e "), ("->", " para "), ("=>", " para "), ("<-", " de "))


def sem_sinais_bloqueados(texto: str) -> str:
    """`texto` with no `<` / `>`, which the WAF in front of the Vista API refuses in a write's URL: arrows become words
    (`a -> b` -> `a para b`), any other `<` / `>` becomes `«` / `»` (Latin-1). Spacing of the arrow cases is collapsed."""
    if "<" not in texto and ">" not in texto:
        return texto
    for seta, palavra in _SETAS:
        texto = re.sub(rf"[ \t]*{re.escape(seta)}[ \t]*", palavra, texto)
    return texto.replace("<", "\u00ab").replace(">", "\u00bb")


def texto_seguro_vista(texto: Any) -> str:
    """`texto` as Vista's Latin-1 note field keeps it AND the API's WAF lets through: known symbols -> ASCII (`→` -> `->`,
    then `para`; `—` -> `-`), Latin-1 characters (accented Portuguese letters included) unchanged, anything else reduced to its ASCII
    base letter or dropped (an emoji), and no `<` / `>` (`sem_sinais_bloqueados`)."""
    saida: list[str] = []
    for ch in str(texto if texto is not None else ""):
        if ch in _ASCII:
            saida.append(_ASCII[ch])
            continue
        try:
            ch.encode("latin-1")
            saida.append(ch)
        except UnicodeEncodeError:
            saida.append(fold_accents_ascii(ch))
    return sem_sinais_bloqueados("".join(saida))


def campo_obs(finalidade: str) -> str:
    """The internal-observations field for a finalidade (`venda` | `locacao`)."""
    f = (finalidade or "venda").strip().lower()
    if f in ("locacao", "locação", "aluguel"):
        return OBS_LOCACAO
    if f in ("venda", "venda e aluguel"):
        return OBS_VENDA
    raise ValueError(f"finalidade {finalidade!r}: use venda ou locacao")


def _limpo(texto: Any) -> str:
    """One line, no phone, no e-mail, Latin-1 only."""
    return " ".join(_TEL.sub("[telefone]", _EMAIL.sub("[e-mail]", texto_seguro_vista(texto))).split())


def exigir_motivo(motivo: Optional[str], autor: Optional[str]) -> tuple[str, str]:
    m, a = _limpo(motivo).rstrip(". "), _limpo(autor)
    if not m:
        raise ValueError("a Vista edit needs a non-empty `motivo` (the reason is written into the property's internal observations)")
    if not a:
        raise ValueError("a Vista edit needs an `autor` label (who/what makes the edit)")
    return m, a


def montar_linha(
    *, fonte: str, canal: str, campo: str, antes: Any, depois: Any, motivo: str, autor: str,
    conversa_url: Optional[str] = None, hoje: Optional[date] = None,
) -> str:
    """The one-line note for a single field change."""
    return _linha_multipla([f"{_limpo(campo)} {_limpo(antes) or '-'} para {_limpo(depois) or '-'}"], fonte, canal, motivo, autor, conversa_url, hoje)


def inserir_linha(atual: Optional[str], linha: str) -> str:
    """`atual` (the field as Vista holds it NOW) with `linha` placed before its first dated line; header untouched except for
    `<` / `>`, which the API's WAF refuses (`sem_sinais_bloqueados`)."""
    linhas = sem_sinais_bloqueados(atual or "").replace("\r\n", "\n").split("\n")
    if not any(l.strip() for l in linhas):
        return linha
    for i, l in enumerate(linhas):
        if _DATADA.match(l):
            return "\n".join([*linhas[:i], linha, *linhas[i:]])
    return "\n".join([*(linhas[:-1] if not linhas[-1].strip() else linhas), "", linha])


def compor_campos(
    campos: Mapping[str, Any], atual: Mapping[str, Any], *, finalidade: str, fonte: str, canal: str, motivo: str, autor: str,
    conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None, hoje: Optional[date] = None,
) -> tuple[dict[str, Any], str]:
    """`(fields to PUT, the note line)`: `campos` plus the updated Obs field, built from `atual` (the CURRENT detalhes record)."""
    return compor_campos_em(
        campo_obs(finalidade), campos, atual, fonte=fonte, canal=canal, motivo=motivo, autor=autor, conversa_url=conversa_url,
        rotulos=rotulos, hoje=hoje)


def compor_campos_em(
    campo_nota: str, campos: Mapping[str, Any], atual: Mapping[str, Any], *, fonte: str, canal: str, motivo: str, autor: str,
    conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None, hoje: Optional[date] = None,
) -> tuple[dict[str, Any], str]:
    """`compor_campos` for an explicit note field (`ObsVenda` / `ObsLocacao` / clientes `Observacoes`)."""
    exigir_motivo(motivo, autor)
    partes = [f"{(rotulos or {}).get(k, k)} {_limpo(atual.get(k)) or '-'} para {_limpo(v) or '-'}" for k, v in campos.items()]
    linha = _linha_multipla(partes, fonte, canal, motivo, autor, conversa_url, hoje)
    return {**campos, campo_nota: inserir_linha(atual.get(campo_nota), linha)}, linha


def compor_nota(
    atual: Optional[str], descricao: str, *, fonte: str, canal: str, motivo: str, autor: str,
    conversa_url: Optional[str] = None, hoje: Optional[date] = None,
) -> tuple[str, str]:
    """`(the note field's new text, the line)` for a change that is not a field edit (e.g. `fotos +2 (foto1, foto2)`)."""
    if not _limpo(descricao):
        raise ValueError("compor_nota needs a non-empty `descricao` of what changed")
    linha = _linha_multipla([_limpo(descricao)], fonte, canal, motivo, autor, conversa_url, hoje)
    return inserir_linha(atual, linha), linha


def _linha_multipla(partes: list[str], fonte: str, canal: str, motivo: str, autor: str, conversa_url: Optional[str], hoje: Optional[date]) -> str:
    m, a = exigir_motivo(motivo, autor)
    d = (hoje or date.today()).strftime("%d/%m/%y")
    corpo = f"{d} {_limpo(fonte) or 'NoctusAI'} informa via {_limpo(canal) or 'NoctusAI'}: {'; '.join(partes)}. {m}."
    if conversa_url:
        corpo += f" Conversa: {_limpo(conversa_url)}"
    return " ".join(texto_seguro_vista(f"{corpo} ({a})").split())
