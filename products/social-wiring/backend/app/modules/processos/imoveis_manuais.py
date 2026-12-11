"""Register a property by hand FROM the sale screens: the partner sale whose property is not in the Vista list.

It is the EXISTING manual captação (`imovel_hub.captacao_service.registrar_manual`, code `SW-NNNN`, `fonte: manual`) behind this module's
two-hop door -- no second property store. Protocol + Fake + Real (house shape); the Fake backs every test and lands the property in the
same list the case reads (`FakeProcessoRepo.imoveis`), exactly as the catalog view does for the real one.
"""
from __future__ import annotations

from typing import Any, Optional, Protocol

from noctusai_lib.primitives.exceptions import AppException

from .errors import DomainError


class CadastroImovel(Protocol):
    def registrar(self, org_id: str, valores: dict[str, Any], *, usuario_id: str) -> str:
        """Creates the property and returns its code. A refusal raises `DomainError` (never a bare AppException)."""


class FakeCadastroImovel:
    def __init__(self, imoveis: list[dict[str, Any]], parceiras: Any = None) -> None:
        self.imoveis = imoveis
        self.parceiras = parceiras      # the `FakeParceiras` whose rows a `parceira_id` names (None = no partner list)
        self.chamadas: list[dict[str, Any]] = []

    def registrar(self, org_id: str, valores: dict[str, Any], *, usuario_id: str) -> str:
        if valores.get("parceira_id") is not None and not any(p["org_id"] == org_id and p["id"] == valores["parceira_id"] for p in (self.parceiras.linhas if self.parceiras else [])):
            raise DomainError(422, "campo_invalido", "Escolha uma imobiliária parceira da lista.", campos=[{"chave": "parceira_id", "mensagem": "Escolha uma imobiliária parceira da lista."}])
        codigo = f"SW-{sum(1 for i in self.imoveis if str(i['codigo']).startswith('SW-')) + 1:04d}"
        self.chamadas.append({"org_id": org_id, "usuario_id": usuario_id, **valores})
        parceira = next((p for p in (self.parceiras.linhas if self.parceiras else []) if p["org_id"] == org_id and p["id"] == valores.get("parceira_id")), None)
        self.imoveis.append({"org_id": org_id, "codigo": codigo, "titulo": valores["titulo"], "bairro": valores["endereco"]["bairro"],
                             "valor_tabela_centavos": int(round(float(valores["valor_venda"]) * 100)), "corretor_principal": None,
                             "parceira": {"id": parceira["id"], "nome": parceira["nome"]} if parceira else None})
        return codigo


class SupabaseCadastroImovel:
    def __init__(self, client: Any) -> None:
        self.client = client

    def registrar(self, org_id: str, valores: dict[str, Any], *, usuario_id: str) -> str:
        from uuid import UUID

        from app.modules.imovel_hub import captacao_service

        try:
            out = captacao_service.registrar_manual(self.client, UUID(org_id), valores, usuario_id=UUID(usuario_id))
        except AppException as exc:
            from .parceiras import recusa_do_servico

            raise recusa_do_servico(exc) from None
        codigo: Optional[str] = (out or {}).get("codigo")
        if not codigo:
            raise DomainError(503, "servico_indisponivel")
        return str(codigo)
