"""The org-wide reads a request repeats (the members, the capability grants) are read ONCE per request -- and never longer than the request:
the next request reads again, so a suspension, a role change or a revoked grant is seen on the very next call (no stale read, nothing cached
beyond the request)."""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from noctusai_lib.api.request_memo import RequestMemoMiddleware

from app.modules.processos.identidade import SupabaseIdentidade
from app.modules.processos.repo import SupabaseProcessoRepo

ORG = "00000000-0000-4000-8000-0000000000a1"
U1, U2 = "00000000-0000-4000-8000-0000000000b1", "00000000-0000-4000-8000-0000000000b2"


class Consulta:
    """A PostgREST query chain that answers from `dados[tabela]` and counts its executions."""

    def __init__(self, banco: "Banco", tabela: str) -> None:
        self._banco, self._tabela = banco, tabela

    def __getattr__(self, _nome: str) -> Any:
        return lambda *a, **k: self

    @property
    def not_(self) -> "Consulta":
        return self

    def execute(self) -> Any:
        self._banco.leituras.append(self._tabela)
        return type("R", (), {"data": list(self._banco.dados.get(self._tabela, []))})()


class Banco:
    def __init__(self) -> None:
        self.leituras: list[str] = []
        self.dados: dict[str, list[dict[str, Any]]] = {
            "org_memberships": [{"user_id": U1, "org_role": "owner"}, {"user_id": U2, "org_role": "member"}],
            "noctus_users": [{"id": U1, "nome": "Um", "telefone": None}, {"id": U2, "nome": "Dois", "telefone": None}],
            "processo_permissoes": [{"user_id": U1, "permissao": "processos.dono"}],
        }

    def table(self, nome: str) -> Consulta:
        return Consulta(self, nome)


def _requisicao(banco: Banco, corpo) -> list[str]:
    app = FastAPI()
    app.add_middleware(RequestMemoMiddleware)

    @app.get("/x")
    def _x() -> dict:
        corpo()
        return {}

    banco.leituras.clear()
    assert TestClient(app).get("/x").status_code == 200
    return list(banco.leituras)


def test_os_membros_sao_lidos_uma_vez_por_requisicao():
    banco = Banco()
    ident = SupabaseIdentidade(banco)

    def trabalho():
        ident.ativos(ORG), ident.pessoas(ORG, [U1]), ident.equipe(ORG), ident.pessoas(ORG, [U2])

    lidas = _requisicao(banco, trabalho)
    assert lidas.count("org_memberships") == 1, lidas


def test_as_permissoes_sao_lidas_uma_vez_por_requisicao():
    banco = Banco()
    repo = SupabaseProcessoRepo(banco)

    def trabalho():
        for _ in range(3):
            repo.listar_permissoes(ORG)

    assert _requisicao(banco, trabalho).count("processo_permissoes") == 1


def test_a_proxima_requisicao_le_de_novo_e_ve_a_mudanca():
    """A revoked grant / a suspended member is seen by the very next request: the memo never outlives its request."""
    banco = Banco()
    repo, ident = SupabaseProcessoRepo(banco), SupabaseIdentidade(banco)
    saw: list[Any] = []
    _requisicao(banco, lambda: saw.append((repo.listar_permissoes(ORG), ident.ativos(ORG))))
    banco.dados["processo_permissoes"] = []
    banco.dados["org_memberships"] = [{"user_id": U2, "org_role": "member"}]
    _requisicao(banco, lambda: saw.append((repo.listar_permissoes(ORG), ident.ativos(ORG))))
    assert U1 in saw[0][0] and U1 in saw[0][1]
    assert saw[1][0] == {} and U1 not in saw[1][1]


def test_fora_de_uma_requisicao_nada_e_guardado():
    banco = Banco()
    repo = SupabaseProcessoRepo(banco)
    repo.listar_permissoes(ORG)
    repo.listar_permissoes(ORG)
    assert banco.leituras.count("processo_permissoes") == 2
