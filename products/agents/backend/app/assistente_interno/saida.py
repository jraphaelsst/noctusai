"""Egress filter of Bia's text (CONTRACT §11.1): what is shown is what is stored.

* a markdown image becomes its alt text; embedded HTML is removed;
* a link survives only when it points at an internal assistant route or the org's own site; every other link (markdown
  or bare URL) becomes ``[link removido]``.

:class:`FiltroSaida` is STATEFUL across ``delta`` boundaries: syntax split between two chunks (``![a](http://`` +
``evil)``) is held (<= 256 chars) until it can be judged, so the model cannot smuggle an exfiltration link by chunking."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

__all__ = ["FiltroSaida", "LINK_REMOVIDO", "LIMITE_RETENCAO", "link_permitido", "sanitizar"]

LINK_REMOVIDO = "[link removido]"
LIMITE_RETENCAO = 256
_HOST_PERMITIDO = "oneconsultoriaimobiliaria.com.br"
_UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
_ROTA_INTERNA = re.compile(rf"^/(?:processos/{_UUID}|bia|bia/propostas)/?$")
_PAR = r"(?:[^()]|\([^()]*\))*"  # a parenthesised target, one level of nesting
_IMAGEM = re.compile(rf"!\[([^\]]*)\]\({_PAR}\)")
_HTML = re.compile(r"<[^>\n]*>")
_LINK_MD = re.compile(rf"\[([^\]]*)\]\(\s*((?:[^()\s]|\([^()\s]*\))*){_PAR}\)")
_URL_NUA = re.compile(r"(?:https?://|www\.)[^\s<>()\[\]]+", re.IGNORECASE)


def link_permitido(url: str) -> bool:
    url = url.strip()
    if url.startswith("/") and not url.startswith("//"):
        return bool(_ROTA_INTERNA.match(urlsplit(url).path))
    try:
        partes = urlsplit(url)
    except ValueError:
        return False
    host = (partes.hostname or "").lower()
    return partes.scheme == "https" and (host == _HOST_PERMITIDO or host.endswith("." + _HOST_PERMITIDO))


def sanitizar(texto: str) -> str:
    """The pure rewrite of a COMPLETE text (no held syntax)."""
    texto = _IMAGEM.sub(lambda m: m.group(1), texto)
    texto = _HTML.sub("", texto)

    def _link(m: re.Match[str]) -> str:
        return m.group(0) if link_permitido(m.group(2)) else LINK_REMOVIDO

    texto = _LINK_MD.sub(_link, texto)
    guardados: list[str] = []

    def _guarda(m: re.Match[str]) -> str:  # a kept markdown link must not have its URL rewritten as a bare one
        guardados.append(m.group(0))
        return f"\x00{len(guardados) - 1}\x00"

    def _nua(m: re.Match[str]) -> str:
        bruta = m.group(0).rstrip(".,;:!?")
        resto = m.group(0)[len(bruta):]
        return (bruta if link_permitido(bruta) else LINK_REMOVIDO) + resto

    texto = _LINK_MD.sub(_guarda, texto)
    texto = _URL_NUA.sub(_nua, texto)
    return re.sub(r"\x00(\d+)\x00", lambda m: guardados[int(m.group(1))], texto)


_PREFIXO_URL = re.compile(r"(?:https?:?/?/?|www\.?|h|ht|htt|w|ww)\S*$", re.IGNORECASE)


def _inicio_retido(buf: str) -> int:
    """Index from which ``buf`` may still become syntax that needs a decision (``len(buf)`` = hold nothing)."""
    corte = len(buf)
    for m in re.finditer(r"!?\[", buf):  # an unclosed markdown link / image
        if not re.match(rf"!?\[[^\]]*\]\({_PAR}\)", buf[m.start():]):
            corte = min(corte, m.start())
            break
    if buf.endswith("!"):  # a lone '!' may be the start of '![' once the next piece arrives
        corte = min(corte, len(buf) - 1)
    ult = buf.rfind("<")  # an unclosed html tag
    if ult != -1 and ">" not in buf[ult:]:
        corte = min(corte, ult)
    m = _PREFIXO_URL.search(buf)  # a bare URL (or a prefix of one) not yet ended by whitespace
    # (a URL right after "](" is a markdown link target: the link check above already decides it, holding it here would
    #  split a complete link/image in two)
    if m and buf[max(0, m.start() - 2):m.start()] != "](" and (
            m.start() == 0 or buf[m.start() - 1].isspace() or buf[m.start() - 1] in "(["):
        corte = min(corte, m.start())
    return corte


class FiltroSaida:
    def __init__(self) -> None:
        self._buf = ""

    def feed(self, chunk: str) -> str:
        """The text now safe to show (possibly empty while syntax is held)."""
        self._buf += chunk
        corte = _inicio_retido(self._buf)
        if len(self._buf) - corte > LIMITE_RETENCAO:  # a hold that never resolves: neutralise it, never release it raw
            retido = self._buf[corte:]
            neutro = LINK_REMOVIDO if re.match(r"(?:https?:|www)", retido, re.IGNORECASE) else ""
            self._buf = self._buf[:corte] + neutro
            corte = len(self._buf)
        pronto, self._buf = self._buf[:corte], self._buf[corte:]
        return sanitizar(pronto)

    def flush(self) -> str:
        """End of text: whatever is held is judged as it stands (an unclosed construct is text, never a link)."""
        resto, self._buf = self._buf, ""
        return sanitizar(resto).replace("](", "] (")
