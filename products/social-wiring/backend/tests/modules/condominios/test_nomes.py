"""The condomínio name of a property and the case title built from it (owner 2026-12-21: `ONE9999 - São Paulo II`)."""
from __future__ import annotations

from typing import Any

from app.modules.condominios import nomes


class _Banco:
    """The one read of `nomes_por_codigo`: `imovel_dados` with its attached condomínio; records the codes asked."""

    def __init__(self, linhas: list[dict[str, Any]]) -> None:
        self.linhas, self.pedidos = linhas, []

    def table(self, nome: str) -> "_Banco":
        assert nome == "imovel_dados"
        return self

    def select(self, *_a: Any) -> "_Banco":
        return self

    def eq(self, *_a: Any) -> "_Banco":
        return self

    def in_(self, _c: str, codigos: list[str]) -> "_Banco":
        self.pedidos.append(list(codigos))
        return self

    def execute(self) -> Any:
        return type("R", (), {"data": [x for x in self.linhas if x["codigo"] in self.pedidos[-1]]})()


def test_o_condominio_vinculado_vence_o_digitado_que_vence_o_vista():
    banco = _Banco([{"codigo": "ONE1", "empreendimento_manual": "digitado", "condominios": {"nome": "São Paulo II"}},
                    {"codigo": "ONE2", "empreendimento_manual": " Granja ", "condominios": None}])
    achados = nomes.nomes_por_codigo(banco, "org", ["one1", "ONE2", "ONE3", ""])
    assert achados == {"ONE1": "São Paulo II", "ONE2": "Granja"}
    assert nomes.condominio_de("one1", "vista", achados) == "São Paulo II"
    assert nomes.condominio_de("ONE3", " Vista ", achados) == "Vista"
    assert nomes.condominio_de("ONE3", "", achados) is None


def test_sem_codigo_nao_le_nada():
    banco = _Banco([])
    assert nomes.nomes_por_codigo(banco, "org", []) == {} and banco.pedidos == []


def test_titulo():
    assert nomes.titulo_do_caso("ONE1", {"condominio": "São Paulo II", "titulo": "Casa"}) == "ONE1 - São Paulo II"
    assert nomes.titulo_do_caso("ONE1", {"condominio": None, "titulo": "Casa"}) == "ONE1 - Casa"
    assert nomes.titulo_do_caso("ONE1", {}) == "ONE1"
    assert nomes.titulo_do_caso("Residencial Aurora", None) == "Residencial Aurora"
    assert nomes.titulo_do_caso(None, None) is None
