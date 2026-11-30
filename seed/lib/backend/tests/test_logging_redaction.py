"""logging_redaction: known identity values masked, message bodies never logged (stdlib filter + structlog processor)."""
from __future__ import annotations

import io
import logging

import pytest

from noctusai_lib.logging_redaction import (
    RedacaoFilter,
    instalar_redacao,
    processador_structlog,
    valores_sensiveis,
)

CPF = "123.456.789-09"


@pytest.fixture()
def capturado():
    buf = io.StringIO()
    handler = logging.StreamHandler(buf)
    handler.setFormatter(logging.Formatter("%(message)s|%(texto)s"))
    lg = logging.getLogger("test.redacao")
    lg.handlers[:] = [handler]
    lg.propagate = False
    lg.setLevel(logging.INFO)
    handler.addFilter(RedacaoFilter())
    yield lg, buf
    lg.handlers[:] = []


def test_known_value_masked_in_message_and_args(capturado) -> None:
    lg, buf = capturado
    with valores_sensiveis(CPF):
        lg.info("contrato para %s (sem pontos: %s)", CPF, "12345678909", extra={"texto": "x"})
    out = buf.getvalue()
    assert "12345678909" not in out and "123.456" not in out
    assert out.startswith("contrato para *** (sem pontos: ***)")


def test_body_fields_never_logged(capturado) -> None:
    lg, buf = capturado
    lg.info("mensagem recebida", extra={"texto": "oi, meu cpf e 123"})
    assert "meu cpf" not in buf.getvalue()
    assert "<corpo omitido: 17 chars>" in buf.getvalue()


def test_values_scoped_to_context(capturado) -> None:
    lg, buf = capturado
    with valores_sensiveis(CPF):
        pass
    lg.info("fora %s", CPF, extra={"texto": ""})
    assert CPF in buf.getvalue()


def test_traceback_masked(capturado) -> None:
    lg, buf = capturado
    with valores_sensiveis(CPF):
        try:
            raise ValueError(f"cpf invalido {CPF}")
        except ValueError:
            lg.exception("falhou", extra={"texto": ""})
    assert CPF not in buf.getvalue()
    assert "cpf invalido ***" in buf.getvalue()


def test_structlog_processor() -> None:
    with valores_sensiveis(CPF):
        out = processador_structlog(None, "info", {"event": f"lead {CPF}", "body": "conteudo", "n": 3})
    assert out == {"event": "lead ***", "body": "<corpo omitido: 8 chars>", "n": 3}


def test_install_is_idempotent() -> None:
    handler = logging.StreamHandler(io.StringIO())
    assert instalar_redacao(handler) == instalar_redacao(handler)
    assert sum(isinstance(f, RedacaoFilter) for f in handler.filters) == 1


def test_filter_never_breaks_logging() -> None:
    def explode():
        raise RuntimeError("x")

    rec = logging.LogRecord("x", logging.INFO, "x", 1, "msg", None, None)
    assert RedacaoFilter(provedor=explode).filter(rec) is True
    assert "withheld" in rec.msg
