"""Log redaction of KNOWN identity values + message bodies -- stdlib logging filter AND structlog processor.

The phone scrub (`noctusai_lib.log_scrub`, installed by `configure_logging`) masks digit runs by PATTERN. This module
masks VALUES the product knows are sensitive (a registered CPF / RG / e-mail / name it is handling right now),
reusing the seed masker `noctusai_lib.primitives.identificador_redacao` (`contem_valores` to detect,
`redigir_valores` / `redigir_estrutura` to mask), and it never lets a MESSAGE BODY reach a log: an ``extra=`` /
event-dict field named like a body (``body``, ``texto``, ``mensagem``, ...) is replaced by its length.

Values are registered per request / task with a context manager (a contextvar, so concurrent requests never see each
other's values)::

    with valores_sensiveis(lead.cpf, lead.rg):
        logger.info("contrato gerado para %s", lead.cpf)   # -> "contrato gerado para ***"

Opt-in wiring (one line at app start; idempotent)::

    from noctusai_lib.logging_redaction import instalar_redacao
    instalar_redacao()                      # stdlib: every root handler
    structlog.configure(processors=[..., processador_structlog, ...])   # structlog: before the renderer

Depth: KB § PATTERNS/backend/logging.md § Value redaction.
"""
from __future__ import annotations

import contextlib
import contextvars
import logging
from typing import Any, Callable, Iterable, Iterator, Optional

from noctusai_lib.primitives.identificador_redacao import contem_valores, redigir_estrutura, redigir_valores

#: Field names whose value is a message body: never logged, replaced by ``<corpo omitido: N chars>``.
CAMPOS_CORPO_PADRAO: frozenset[str] = frozenset({
    "body", "corpo", "texto", "text", "mensagem", "message_body", "message_text", "conteudo", "content",
    "caption", "legenda", "transcricao", "transcription",
})

_VALORES: contextvars.ContextVar[tuple[str, ...]] = contextvars.ContextVar("noctus_log_valores_sensiveis", default=())
_STD_ATTRS = frozenset(logging.LogRecord("x", 0, "x", 0, "x", None, None).__dict__) | {"message", "asctime", "taskName"}


@contextlib.contextmanager
def valores_sensiveis(*valores: Optional[str]) -> Iterator[None]:
    """Register identity values to mask in every log line emitted inside the block (nests; None/blank ignored)."""
    novos = tuple(str(v) for v in valores if v is not None and str(v).strip())
    token = _VALORES.set(_VALORES.get() + novos)
    try:
        yield
    finally:
        _VALORES.reset(token)


def valores_atuais() -> tuple[str, ...]:
    return _VALORES.get()


def _omitir(valor: Any) -> str:
    return f"<corpo omitido: {len(valor) if isinstance(valor, (str, bytes, list, dict)) else '?'} chars>"


def redigir_campos(campos: dict, valores: Iterable[str], campos_corpo: frozenset[str] = CAMPOS_CORPO_PADRAO) -> dict:
    """A new mapping: body fields replaced by their length, every other value masked for ``valores``."""
    lista = list(valores)
    out = {}
    for chave, valor in campos.items():
        if isinstance(chave, str) and chave.lower() in campos_corpo:
            out[chave] = _omitir(valor)
        elif lista and contem_valores(valor, lista):
            out[chave] = redigir_estrutura(valor, lista) if not isinstance(valor, str) else redigir_valores(valor, lista)
        else:
            out[chave] = valor
    return out


class RedacaoFilter(logging.Filter):
    """Masks the registered values in the rendered message, the traceback text and every ``extra=`` field; drops
    body fields. ``provedor`` returns the values to mask (default: the :func:`valores_sensiveis` contextvar)."""

    def __init__(self, *, provedor: Callable[[], Iterable[str]] = valores_atuais,
                 campos_corpo: frozenset[str] = CAMPOS_CORPO_PADRAO) -> None:
        super().__init__()
        self._provedor = provedor
        self._campos_corpo = frozenset(c.lower() for c in campos_corpo)

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            valores = list(self._provedor())
            extras = {k: v for k, v in record.__dict__.items() if k not in _STD_ATTRS}
            if extras:
                record.__dict__.update(redigir_campos(extras, valores, self._campos_corpo))
            if valores:
                mensagem = record.getMessage()
                if contem_valores(mensagem, valores):
                    record.msg, record.args = redigir_valores(mensagem, valores), ()
                if record.exc_info and not record.exc_text:
                    record.exc_text = logging.Formatter().formatException(record.exc_info)
                if record.exc_text and contem_valores(record.exc_text, valores):
                    record.exc_text = redigir_valores(record.exc_text, valores)
                    record.exc_info = None  # a formatter re-rendering exc_info would undo the mask
        except Exception:  # noqa: BLE001 - a logging filter must never break the call it observes
            record.msg, record.args = "<log line withheld: could not be redacted>", ()
        return True


def processador_structlog(logger: Any, method_name: str, event_dict: dict) -> dict:
    """structlog processor (signature ``(logger, method_name, event_dict)``): same rules as :class:`RedacaoFilter`
    over the event dict. Place it before the renderer."""
    return redigir_campos(event_dict, valores_atuais())


def instalar_redacao(alvo: "logging.Logger | logging.Handler | None" = None, *,
                     campos_corpo: frozenset[str] = CAMPOS_CORPO_PADRAO) -> list[RedacaoFilter]:
    """Opt-in wiring. ``alvo=None`` installs on EVERY handler of the root logger (a filter on a logger does not see
    records propagated from child loggers; a handler filter does). Idempotent."""
    alvos: list[Any] = [alvo] if alvo is not None else list(logging.getLogger().handlers)
    instalados = []
    for t in alvos:
        existente = next((f for f in t.filters if isinstance(f, RedacaoFilter)), None)
        if existente is None:
            existente = RedacaoFilter(campos_corpo=campos_corpo)
            t.addFilter(existente)
        instalados.append(existente)
    return instalados


__all__ = [
    "CAMPOS_CORPO_PADRAO",
    "RedacaoFilter",
    "instalar_redacao",
    "processador_structlog",
    "redigir_campos",
    "valores_atuais",
    "valores_sensiveis",
]
