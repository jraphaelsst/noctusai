"""D25/D33 minuta: numbered versions (all kept, full timestamps), one vigente, the approval points at a version (the approver grant; no second factor since 2026-12-08)."""
from __future__ import annotations

import uuid

from .conftest import CORRETOR_A, GILSON, JOSI, MARINA, ORG


def redigir(mundo, pid, clausulas, user=JOSI, versao=None, **kw):
    v = mundo.servico.carregar(ORG, pid).versao if versao is None else versao
    return mundo.post(f"/{pid}/minuta/comandos/minuta_redigida", {"clausulas": clausulas, "expected_version": v}, user, **kw)


def test_versions_are_numbered_timestamped_kept_and_merge_changed_clauses(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    mundo.documentar(pid)
    r1 = redigir(mundo, pid, [{"numero": "1", "texto": "Objeto v1"}, {"numero": "2", "texto": "Preco v1"}])
    assert r1.status_code == 200 and r1.json()["data"]["versao_n"] == 1 and r1.json()["data"]["criada_em"]
    assert redigir(mundo, pid, [{"numero": "2", "texto": "Preco v2"}]).json()["data"]["versao_n"] == 2
    lista = mundo.get(f"/{pid}/minuta/versoes").json()
    assert [v["versao_n"] for v in lista["data"]] == [2, 1] and all(v["criada_em"] and v["redigida_por"]["nome"] == "Josi" for v in lista["data"])
    v2 = mundo.get(f"/{pid}/minuta/versoes/2").json()["data"]
    assert {c["numero"]: c["texto"] for c in v2["clausulas"]} == {"1": "Objeto v1", "2": "Preco v2"}         # v1's clause 1 carried over
    v1 = mundo.get(f"/{pid}/minuta/versoes/1").json()["data"]
    assert {c["numero"]: c["texto"] for c in v1["clausulas"]}["2"] == "Preco v1"                              # v1 untouched
    cmp = mundo.get(f"/{pid}/minuta/comparar?de=1&para=2").json()["data"]
    assert [(c["numero"], c["alterada"]) for c in cmp["clausulas"]] == [("1", False), ("2", True)]
    assert mundo.get(f"/{pid}/minuta/comparar?de=1&para=1").status_code == 422
    assert mundo.get(f"/{pid}/minuta/versoes/9").json()["code"] == "minuta_versao_nao_encontrada"
    # the text is never in an event
    for e in mundo.servico.carregar(ORG, pid).eventos:
        assert "Preco" not in str(e.data) and "Objeto" not in str(e.data)
    atual = mundo.get(f"/{pid}/minuta").json()["data"]
    assert atual["vigente"] is None and [v["versao_n"] for v in atual["versoes"]] == [2, 1]      # rev6: {estado, vigente, versoes} newest first


def test_redigir_is_idempotent_versioned_and_strict(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    mundo.documentar(pid)
    chave = str(uuid.uuid4())
    v = mundo.servico.carregar(ORG, pid).versao
    a = redigir(mundo, pid, [{"numero": "1", "texto": "x"}], versao=v, chave=chave)
    b = redigir(mundo, pid, [{"numero": "1", "texto": "x"}], versao=v, chave=chave)
    assert a.json() == b.json() and b.headers.get("Idempotent-Replayed") == "true"
    assert len(mundo.get(f"/{pid}/minuta/versoes").json()["data"]) == 1
    assert redigir(mundo, pid, [{"numero": "1", "texto": "y"}], versao=v).status_code == 409                  # stale expected_version
    assert mundo.post(f"/{pid}/minuta/comandos/minuta_redigida", {"clausulas": [{"numero": "1", "texto": "y"}]}).json()["code"] == "expected_version_obrigatorio"
    assert redigir(mundo, pid, []).status_code == 422
    assert mundo.post(f"/{pid}/minuta/comandos/minuta_redigida", {"clausulas": [{"numero": "1", "texto": "y", "x": 1}], "expected_version": 1}).status_code == 422


def test_approval_points_at_the_latest_version_with_the_approver_grant_and_no_second_factor(mundo):
    pid = mundo.processo_em_andamento(contrato_aberto=True)
    mundo.documentar(pid)
    redigir(mundo, pid, [{"numero": "1", "texto": "a"}])
    redigir(mundo, pid, [{"numero": "1", "texto": "b"}])
    mundo.ok(pid, "minuta_enviada_para_aprovacao", {"trilha": "contrato"}, user=JOSI)
    assert redigir(mundo, pid, [{"numero": "1", "texto": "c"}]).json()["code"] == "minuta_travada"           # with the approver
    aprovar = lambda user, n, **kw: mundo.comando(pid, "minuta_aprovada", {"trilha": "contrato", **({"versao_n": n} if n else {})}, user, **kw)
    assert aprovar(JOSI, 2).status_code == 403 and aprovar(JOSI, 2).json()["code"] == "papel_insuficiente"      # a non-approver is still refused (with or without a code)
    assert aprovar(JOSI, 2, aal2=True).json()["code"] == "papel_insuficiente"
    assert aprovar(CORRETOR_A, 2).status_code == 403
    assert aprovar(GILSON, None).status_code == 422                                                            # must name a version
    assert aprovar(GILSON, 9).json()["code"] == "minuta_versao_nao_encontrada"
    assert aprovar(GILSON, 1).json()["code"] == "minuta_versao_desatualizada"
    ok = aprovar(MARINA, 2)                                                                                    # the approver approves with no code at all
    assert ok.status_code == 200, ok.text
    lista = {v["versao_n"]: v["estado"] for v in mundo.get(f"/{pid}/minuta/versoes").json()["data"]}
    assert lista == {2: "vigente", 1: "substituida"}
    atual = mundo.get(f"/{pid}/minuta").json()["data"]
    assert atual["vigente"]["versao_n"] == 2 and atual["vigente"]["aprovada_por"]["nome"] == "Marina" and atual["estado"] == "aprovado"


def test_minuta_is_staff_only_and_unknown_processo_is_404(mundo):
    pid = mundo.registrar(CORRETOR_A)
    for r in (mundo.get(f"/{pid}/minuta", CORRETOR_A), mundo.get(f"/{pid}/minuta/versoes", CORRETOR_A),
              mundo.post(f"/{pid}/minuta/comandos/minuta_redigida", {"clausulas": [{"numero": "1", "texto": "x"}], "expected_version": 1}, CORRETOR_A)):
        assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert mundo.get(f"/{uuid.uuid4()}/minuta").status_code == 404
    assert redigir(mundo, pid, [{"numero": "1", "texto": "x"}]).status_code == 409                            # still a proposal: no contrato track
