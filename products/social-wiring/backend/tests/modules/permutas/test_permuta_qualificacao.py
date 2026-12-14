"""Permuta qualification (migration 416): the queue, the one "may we contact?" answer, and the single-transaction writes.

In-memory PostgREST stand-in passed in as the client argument; nothing of ours is patched. The route-level 401s go through the REAL app.
"""
from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from noctusai_lib.primitives.exceptions import ConflictError
from noctusai_lib.testing import MockSupabaseClient, bind_consent_module_to_mock
from noctusai_lib.testing.migrations import migration_sql

from app.modules.permutas.qualificacao import service as svc
from app.modules.permutas.qualificacao.schemas import RESULTADOS

ORG = UUID("00000000-0000-4000-8000-0000000000aa")
USER = UUID("00000000-0000-4000-8000-0000000000dd")
SQL = migration_sql(Path(__file__).resolve().parents[3] / "migrations", "permuta_qualificacao")


# ── an in-memory PostgREST ──────────────────────────────────────────────────


class _Q:
    def __init__(self, db, table):
        self.db, self.table, self.preds, self._range = db, table, [], None

    def select(self, *_a, **_k): return self
    def order(self, *_a, **_k): return self
    def limit(self, *_a): return self

    def range(self, start, end):
        self._range = (start, end)
        return self

    def eq(self, col, val):
        self.preds.append(lambda r, c=col, v=val: str(r.get(c)) == str(v))
        return self

    def in_(self, col, vals):
        vals = {str(v) for v in vals}
        self.preds.append(lambda r, c=col: str(r.get(c)) in vals)
        return self

    def execute(self):
        hit = [dict(r) for r in self.db.rows.get(self.table, []) if all(p(r) for p in self.preds)]
        if self._range:
            hit = hit[self._range[0] : self._range[1] + 1]
        return SimpleNamespace(data=hit)

    # The service must NEVER write a table itself: state + event live in one SQL function.
    def insert(self, *_a, **_k): raise AssertionError(f"direct write to {self.table}: use the RPC (one transaction)")
    update = upsert = delete = insert


class _Rpc:
    def __init__(self, db, name, params):
        self.db, self.name, self.params = db, name, params

    def execute(self):
        self.db.rpcs.append((self.name, self.params))
        return SimpleNamespace(data=self.db.rpc_result)


class _Db:
    def __init__(self, **tables):
        self.rows = tables
        self.rpcs: list[tuple[str, dict]] = []
        self.rpc_result = "00000000-0000-4000-8000-0000000000ee"

    def schema(self, _s): return self
    def table(self, t): return _Q(self, t)
    def rpc(self, name, params): return _Rpc(self, name, params)


def _ativo(i, *, tel="11974693365", obs=None, **over):
    return {
        "id": f"00000000-0000-4000-8000-00000000a{i:03d}", "org_id": str(ORG), "natureza": "imovel", "imovel_codigo": f"ONE{i}",
        "proprietario_nome": f"Dono {i}", "proprietario_telefone": tel, "proprietario_email": None, "valor": 1_000_000,
        "observacoes": obs, "status": "ativo", "created_at": f"2026-01-0{i}T00:00:00+00:00",
        "nao_contatar_em": None, "nao_contatar_motivo": None, **over,
    }


def _aid(i): return f"00000000-0000-4000-8000-00000000a{i:03d}"


# ── the queue ───────────────────────────────────────────────────────────────


class TestFila:
    def test_so_entra_quem_nao_tem_interesse_nem_observacao_util(self):
        db = _Db(
            permuta_ativos=[
                _ativo(1, tel="1111111111"),
                _ativo(2, tel="2222222222", obs="Aceita casa em condomínio até 60% do valor, só Granja Viana"),
                _ativo(3, tel="3333333333"),
                _ativo(4, tel="4444444444", obs="ok"),
            ],
            permuta_interesses=[{"id": "i1", "org_id": str(ORG), "ativo_id": _aid(3)}],
        )
        ids = [i["ativo_id"] for i in svc.listar_fila(db, ORG)["items"]]
        assert sorted(ids) == [_aid(1), _aid(4)]

    def test_prioriza_por_matches_potenciais(self):
        db = _Db(
            permuta_ativos=[_ativo(1, tel="1111111111"), _ativo(2, tel="2222222222"), _ativo(3, tel="3333333333")],
            permuta_matches=[
                {"id": "m1", "org_id": str(ORG), "ativo_origem_id": _aid(3), "ativo_destino_id": _aid(1)},
                {"id": "m2", "org_id": str(ORG), "ativo_origem_id": _aid(3), "ativo_destino_id": _aid(2)},
            ],
        )
        itens = svc.listar_fila(db, ORG)["items"]
        assert [i["ativo_id"] for i in itens] == [_aid(3), _aid(1), _aid(2)]
        assert itens[0]["matches_potenciais"] == 2

    def test_nao_contatar_exclui_da_fila_o_ativo_e_o_dono(self):
        db = _Db(
            permuta_ativos=[
                _ativo(1, tel="1111111111", nao_contatar_em="2026-02-01T00:00:00+00:00"),
                _ativo(2, tel="5511222222222"),  # same owner key as the next one's flagged phone
                _ativo(3, tel="3333333333"),
            ],
            permuta_proprietario_nao_contatar=[{"org_id": str(ORG), "chave": "tel:1122222222", "motivo": None}],
        )
        db.rows["permuta_ativos"][1]["proprietario_telefone"] = "(11) 2222-2222"
        assert [i["ativo_id"] for i in svc.listar_fila(db, ORG)["items"]] == [_aid(3)]

    def test_resultado_final_sai_da_fila_mas_parcial_e_sem_resposta_ficam(self):
        def q(i, status, resultado):
            return {"id": f"q{i}", "org_id": str(ORG), "ativo_id": _aid(i), "status": status, "resultado": resultado,
                    "created_at": "2026-03-01T00:00:00+00:00"}

        db = _Db(
            permuta_ativos=[_ativo(i, tel=f"{i}{i}{i}{i}{i}{i}{i}{i}{i}{i}") for i in (1, 2, 3, 4)],
            permuta_qualificacoes=[
                q(1, "concluida", "qualificado"), q(2, "concluida", "parcial"),
                q(3, "concluida", "sem_resposta"), q(4, "aberta", None),
            ],
        )
        ids = {i["ativo_id"] for i in svc.listar_fila(db, ORG)["items"]}
        assert ids == {_aid(2), _aid(3), _aid(4)}


# ── the single "may we contact?" answer ─────────────────────────────────────


class TestPodeContatar:
    def test_livre_por_padrao(self):
        db = _Db(permuta_ativos=[_ativo(1)])
        assert svc.pode_contatar_proprietario(db, ORG, ativo_id=_aid(1)) == {"pode": True, "motivo": None}

    def test_ativo_marcado(self):
        db = _Db(permuta_ativos=[_ativo(1, nao_contatar_em="2026-02-01T00:00:00+00:00", nao_contatar_motivo="pediu")])
        assert svc.pode_contatar_proprietario(db, ORG, ativo_id=_aid(1)) == {"pode": False, "motivo": "pediu"}

    def test_dono_marcado_cobre_outro_ativo_e_outro_formato_de_telefone(self):
        db = _Db(
            permuta_ativos=[_ativo(1, tel="+55 (11) 97469-3365")],
            permuta_proprietario_nao_contatar=[{"org_id": str(ORG), "chave": "tel:11974693365", "motivo": "irritado"}],
        )
        r = svc.pode_contatar_proprietario(db, ORG, ativo_id=_aid(1))
        assert r["pode"] is False and r["motivo"] == "irritado"

    def test_por_telefone_sem_ativo(self):
        db = _Db(permuta_proprietario_nao_contatar=[{"org_id": str(ORG), "chave": "tel:11974693365", "motivo": None}])
        assert svc.pode_contatar_proprietario(db, ORG, telefone="11 97469-3365")["pode"] is False

    def test_iniciar_recusa_quem_nao_pode_ser_contatado(self):
        db = _Db(permuta_ativos=[_ativo(1, nao_contatar_em="2026-02-01T00:00:00+00:00")])
        with pytest.raises(ConflictError):
            svc.iniciar(db, ORG, UUID(_aid(1)), operador_tipo="humano", operador_nome="Tami", user_id=USER)
        assert db.rpcs == []


# ── the writes: ONE rpc per action, never a separate event write ────────────


class TestUmaTransacaoPorAcao:
    def test_cada_acao_e_uma_unica_chamada_sql(self):
        db = _Db(permuta_ativos=[_ativo(1)], permuta_qualificacoes=[{"id": "q1", "ativo_id": _aid(1)}])
        q = UUID("00000000-0000-4000-8000-0000000000ee")
        svc.iniciar(db, ORG, UUID(_aid(1)), operador_tipo="humano", operador_nome="Tami", user_id=USER)
        svc.registrar_tentativa(db, ORG, q, toque=0, canal="whatsapp", enviada_em=None, user_id=USER)
        svc.registrar_resposta(db, ORG, q, texto="Aceita casa", criterios={"percentual_max": 50}, user_id=USER)
        svc.concluir(db, ORG, q, resultado="qualificado", motivo=None, user_id=USER)
        assert [n for n, _ in db.rpcs] == [
            "permuta_qualificacao_iniciar", "permuta_qualificacao_tentativa",
            "permuta_qualificacao_resposta", "permuta_qualificacao_concluir",
        ]

    def test_o_servico_nunca_escreve_tabela_direto(self):
        fonte = Path(svc.__file__).read_text()
        assert not re.search(r"\.(insert|update|upsert|delete)\(", fonte)

    @pytest.mark.parametrize("funcao", [
        "permuta_qualificacao_iniciar", "permuta_qualificacao_tentativa", "permuta_qualificacao_resposta", "permuta_qualificacao_concluir",
    ])
    def test_sql_escreve_estado_e_evento_na_mesma_funcao(self, funcao):
        corpo = _corpo(funcao)
        assert "INSERT INTO social_wiring.permuta_qualificacao_eventos" in corpo
        # a function is one transaction: no COMMIT/ROLLBACK/dblink that could split state from event
        assert not re.search(r"\b(COMMIT|ROLLBACK|dblink)\b", corpo, re.I)
        if funcao != "permuta_qualificacao_tentativa":  # an attempt IS the event: it changes no state row
            assert re.search(r"(INSERT INTO|UPDATE) social_wiring\.permuta_(qualificacoes|ativos)", corpo)

    def test_conclusao_nao_contatar_marca_ativo_dono_e_evento_juntos(self):
        corpo = _corpo("permuta_qualificacao_concluir")
        assert "UPDATE social_wiring.permuta_ativos SET nao_contatar_em" in corpo
        assert "INSERT INTO social_wiring.permuta_proprietario_nao_contatar" in corpo
        assert "'qualificacao_concluida'" in corpo

    def test_nao_contatar_em_um_clique_reusa_a_conclusao_na_mesma_transacao(self):
        corpo = _corpo("permuta_qualificacao_nao_contatar")
        assert "permuta_qualificacao_concluir(" in corpo and "'qualificacao_iniciada'" in corpo

    def test_eventos_sao_append_only_por_privilegio(self):
        assert "REVOKE UPDATE, DELETE, TRUNCATE ON social_wiring.permuta_qualificacao_eventos FROM authenticated, service_role" in SQL

    def test_nomes_dos_eventos_e_dos_resultados_batem_com_o_banco(self):
        assert set(re.findall(r"'(qualificacao_\w+|tentativa_registrada|resposta_registrada|criterios_registrados)'", SQL)) >= {
            "qualificacao_iniciada", "tentativa_registrada", "resposta_registrada", "criterios_registrados", "qualificacao_concluida",
        }
        check = re.search(r"resultado\s+TEXT\s+CHECK \(resultado IN \(([^)]*)\)", SQL).group(1)
        assert tuple(re.findall(r"'(\w+)'", check)) == RESULTADOS


def _corpo(funcao: str) -> str:
    m = re.search(rf"FUNCTION social_wiring\.{funcao}\(.*?\$fn\$;", SQL, re.S)
    assert m, funcao
    return m.group(0)


# ── criteria entered by a person are marked 'corretor' ──────────────────────


class TestCriteriosHumanos:
    def test_resposta_marca_cada_campo_como_corretor_e_limpa_a_qualificar(self):
        corpo = _corpo("permuta_qualificacao_resposta")
        assert "criterios_origem = criterios_origem || " in corpo
        assert "'corretor'" in corpo
        assert "criterios_a_qualificar = false" in corpo
        # an existing interest row is never replaced or deleted
        assert "DELETE FROM social_wiring.permuta_interesses" not in corpo

    def test_colunas_de_origem_sao_as_do_slice_de_extracao(self):
        assert "ADD COLUMN IF NOT EXISTS criterios_origem        JSONB NOT NULL DEFAULT '{}'::jsonb" in SQL
        assert "ADD COLUMN IF NOT EXISTS criterios_confianca     JSONB NOT NULL DEFAULT '{}'::jsonb" in SQL
        assert "ADD COLUMN IF NOT EXISTS criterios_a_qualificar  BOOLEAN NOT NULL DEFAULT false" in SQL
        # the row-provenance column `origem` is never touched
        assert not re.search(r"ALTER TABLE[^;]*\borigem\b\s+(TEXT|JSONB)", SQL)

    def test_palavras_do_dono_vao_literais_com_prefixo_datado(self):
        corpo = _corpo("permuta_qualificacao_resposta")
        assert "'[qualificação ' || to_char(now() AT TIME ZONE 'America/Sao_Paulo', 'DD/MM') || ', ' || q.operador_nome || '] '" in corpo
        assert "v_prefixo || v_texto" in corpo
        # verbatim: the text is trimmed at the edges only, never rewritten
        assert "btrim(coalesce(p_texto, ''))" in corpo

    def test_o_servico_repassa_texto_e_criterios_sem_mexer(self):
        db = _Db()
        q = UUID("00000000-0000-4000-8000-0000000000ee")
        svc.registrar_resposta(db, ORG, q, texto="  Só Granja Viana!  ", criterios={"regioes": ["Granja Viana"]}, user_id=USER)
        _, params = db.rpcs[0]
        assert params["p_texto"] == "  Só Granja Viana!  " and params["p_criterios"] == {"regioes": ["Granja Viana"]}

    def test_constantes_de_origem(self):
        assert (svc.CRITERIOS_ORIGEM_HUMANO, svc.CRITERIOS_ORIGEM_IA) == ("corretor", "ia")


# ── the route boundary: strict 401 on every new route ───────────────────────


@pytest.fixture
def client():
    mock_sb = MockSupabaseClient()
    with (
        patch("noctusai_seed.database.DatabaseModule.get_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_core_client", return_value=mock_sb),
        patch("noctusai_seed.database.DatabaseModule.get_admin_client", return_value=mock_sb),
    ):
        from app.main import app

        bind_consent_module_to_mock(mock_sb)
        yield TestClient(app)
        app.dependency_overrides.clear()


_ID = "00000000-0000-4000-8000-0000000000ee"
_ROTAS = [
    ("GET", "/api/permuta-qualificacao/fila", None),
    ("GET", f"/api/permuta-qualificacao/ativos/{_ID}", None),
    ("POST", f"/api/permuta-qualificacao/ativos/{_ID}/iniciar", {}),
    ("POST", f"/api/permuta-qualificacao/ativos/{_ID}/nao-contatar", {}),
    ("POST", f"/api/permuta-qualificacao/{_ID}/tentativas", {"toque": 0}),
    ("POST", f"/api/permuta-qualificacao/{_ID}/respostas", {"texto": "x"}),
    ("POST", f"/api/permuta-qualificacao/{_ID}/concluir", {"resultado": "sem_resposta"}),
]


@pytest.mark.parametrize("metodo,caminho,corpo", _ROTAS)
def test_toda_rota_nova_sem_token_e_401(client, metodo, caminho, corpo):
    resp = client.request(metodo, caminho, json=corpo) if corpo is not None else client.request(metodo, caminho)
    assert resp.status_code == 401
