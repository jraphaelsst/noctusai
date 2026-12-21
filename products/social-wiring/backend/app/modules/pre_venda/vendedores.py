"""The sellers of a LEAD's imóvel (owner 2026-12-21): the owner(s) of the property and each one's spouse, read and fixed from the lead's card.

The seller is not the lead (that is the buyer). It belongs to the imóvel the campaign advertised: registered once, every lead of that imóvel
shows it. This module only decides WHO may see and write; the records and the Vista import are `imovel_hub.vendedores_service` / `vendedores_vista`.

Who (owner decision 2026-12-21): the office staff and the lead's own broker READ phone and e-mail; the owner, the coordination and the management
WRITE; anybody else is 404. CPF and RG leave masked for everybody. The idempotency ledger keeps the names of the held-back fields, never the person."""
from __future__ import annotations

import json
import logging
from typing import Any, Callable, Optional
from uuid import UUID

from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError

from noctusai_lib.primitives.exceptions import AppException

from app.modules.imovel_hub import vendedores_service, vendedores_vista

from . import domain, schemas
from .domain import Caller, Caso
from .errors import conflito, erro, lista_422, nao_encontrado, proibido
from .service import Resultado, _juntos

logger = logging.getLogger(__name__)


class VendedoresDoLead:
    def __init__(self, base: Any, client: Any, adapter: Callable[[str], Any]) -> None:
        self.base, self.client, self.adapter = base, client, adapter

    # ---------------------------------------------------------------- who

    def _abrir(self, caller: Caller, caso_id: str) -> Caso:
        caso = self.base.carregar(caller.org_id, caso_id)
        if not caso.existe:
            raise nao_encontrado()
        if not caller.ve_tudo:
            meu = self.base.fontes.corretor_do_usuario(caller.org_id, caller.user_id)
            if not meu or meu != caso.corretor_id:
                raise nao_encontrado()                          # a broker sees only the leads assigned to him
        return caso

    def _para_escrever(self, caller: Caller, caso_id: str) -> str:
        """The imóvel's code, once the caller may write on it."""
        caso = self._abrir(caller, caso_id)
        _, cfg, existe = self.base.config(caller.org_id)
        if not (existe and cfg.ativo):
            raise proibido("modulo_desligado")
        if not domain.pode_criar_lead(caller):
            raise proibido()
        if not caso.imovel_codigo:
            raise conflito("lead_sem_imovel")
        return caso.imovel_codigo

    # ---------------------------------------------------------------- read

    def _corpo(self, caller: Caller, caso: Caso, **extra: Any) -> dict[str, Any]:
        org, codigo = caller.org_id, caso.imovel_codigo
        if not codigo:
            return {"imovel": None, "no_catalogo": False, "vendedores": [], "vista": None, "pode_editar": False, **extra}
        lido, imoveis = _juntos(lambda: vendedores_service.ler(self.client, UUID(org), codigo), lambda: self.base.fontes.imoveis(org, [codigo]))
        return {"imovel": {"codigo": codigo, "titulo": (imoveis.get(codigo) or {}).get("titulo")}, **lido,
                "pode_editar": lido["no_catalogo"] and domain.pode_criar_lead(caller), **extra}

    def ler(self, caller: Caller, caso_id: str) -> dict[str, Any]:
        return self._corpo(caller, self._abrir(caller, caso_id))

    # ---------------------------------------------------------------- write

    def _escrever(self, caller: Caller, caso_id: str, chave: str, h: str, status: int, fazer: Callable[[str], Optional[list[str]]]) -> Resultado:
        codigo = self._para_escrever(caller, caso_id)
        prior = self.base._replay(caller, chave, h)
        if prior is None:
            try:
                pendentes = fazer(codigo) or []
            except AppException as exc:                          # the record's own refusals, in this API's flat body
                raise erro(422 if exc.status_code == 400 else exc.status_code,
                           {400: "campo_invalido", 404: "vendedor_nao_encontrado", 409: "vendedor_em_conflito"}.get(exc.status_code, "servico_indisponivel"),
                           exc.message, **({"campos": [{"chave": exc.details["field"], "mensagem": exc.message}]} if exc.details.get("field") else {})) from None
            self.base._guardar(caller, chave, h, Resultado(status, {"pendentes": pendentes}))
        else:
            pendentes = prior.data["pendentes"]
        return Resultado(status, self._corpo(caller, self._abrir(caller, caso_id), pendentes=pendentes), replayed=prior is not None)

    @staticmethod
    def _validar(modelo: type, corpo: dict[str, Any]) -> dict[str, Any]:
        try:
            return modelo.model_validate(corpo).campos()
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False, include_input=False)), schemas.MENSAGENS_VENDEDOR) from None

    def _quem(self, caller: Caller) -> dict[str, Any]:
        return {"por": caller.user_id, "admin": caller.is_dono}

    def registrar(self, caller: Caller, caso_id: str, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        def fazer(codigo: str) -> list[str]:
            return vendedores_service.registrar(self.client, UUID(caller.org_id), codigo, self._validar(schemas.VendedorNovoIn, corpo), **self._quem(caller))

        return self._escrever(caller, caso_id, chave, h, 201, fazer)

    def editar(self, caller: Caller, caso_id: str, vendedor_id: UUID, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        def fazer(codigo: str) -> list[str]:
            return vendedores_service.editar(self.client, UUID(caller.org_id), codigo, str(vendedor_id), self._validar(schemas.VendedorIn, corpo),
                                             **self._quem(caller))

        return self._escrever(caller, caso_id, chave, h, 200, fazer)

    def desvincular(self, caller: Caller, caso_id: str, vendedor_id: UUID, chave: str, h: str) -> Resultado:
        return self._escrever(caller, caso_id, chave, h, 200, lambda codigo: vendedores_service.desvincular(
            self.client, UUID(caller.org_id), codigo, str(vendedor_id), por=caller.user_id))

    async def importar(self, caller: Caller, caso_id: str) -> dict[str, Any]:
        """Ask Vista now (one call). Safe to repeat: it only fills what is empty. The answer says what Vista said (`vista.status`)."""
        codigo = await run_in_threadpool(self._para_escrever, caller, caso_id)
        adapter = await run_in_threadpool(self.adapter, caller.org_id)
        if adapter is None:
            raise conflito("vista_nao_configurado")
        caso = await run_in_threadpool(self._corpo, caller, await run_in_threadpool(self._abrir, caller, caso_id))
        if not caso["no_catalogo"]:
            raise conflito("lead_sem_imovel")
        await vendedores_vista.importar(self.client, adapter, UUID(caller.org_id), codigo)
        return await run_in_threadpool(self.ler, caller, caso_id)
