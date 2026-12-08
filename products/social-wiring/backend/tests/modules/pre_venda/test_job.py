"""The 1-minute intake job: with 407 applied and no configuration row it writes nothing; with the image running BEFORE 407 it fails loud but
never raises (the scheduler keeps ticking, the next minute retries)."""
from __future__ import annotations

import asyncio
import logging
from typing import Any
from unittest import mock

from app.modules.pre_venda import scheduler


class _Resposta:
    def __init__(self, data: Any) -> None:
        self.data = data

    def execute(self) -> "_Resposta":
        return self


class ClienteGravador:
    """The PostgREST client (the external boundary): records every call, answers what the database would."""

    def __init__(self, rpc_data: Any = None, rpc_erro: Exception | None = None) -> None:
        self.chamadas: list[tuple[str, str]] = []
        self._data, self._erro = rpc_data, rpc_erro

    def rpc(self, nome: str, params: Any = None) -> _Resposta:
        self.chamadas.append(("rpc", nome))
        if self._erro:
            raise self._erro
        return _Resposta(self._data)

    def table(self, nome: str) -> Any:
        self.chamadas.append(("table", nome))
        raise AssertionError(f"the job touched table {nome}")

    def schema(self, nome: str) -> Any:
        self.chamadas.append(("schema", nome))
        raise AssertionError("the job re-pinned the schema")


def _rodar(cliente: ClienteGravador) -> None:
    with mock.patch("app.dependencies.get_scoped_admin_client", return_value=cliente):
        asyncio.run(scheduler.entrada())


def test_com_407_aplicada_e_sem_configuracao_o_job_nao_escreve_nada():
    cliente = ClienteGravador(rpc_data=[])
    _rodar(cliente)
    assert cliente.chamadas == [("rpc", "pre_venda_config_vigente")]          # one read: no lead query, no append, no table


def test_imagem_antes_da_407_falha_alto_mas_nao_propaga(caplog):
    cliente = ClienteGravador(rpc_erro=RuntimeError("function social_wiring.pre_venda_config_vigente() does not exist"))
    with caplog.at_level(logging.ERROR, logger="app.modules.pre_venda.scheduler"):
        _rodar(cliente)                                                         # must not raise
    assert cliente.chamadas == [("rpc", "pre_venda_config_vigente")]
    assert any("pre_venda intake: run failed" in r.getMessage() and r.exc_info for r in caplog.records)
