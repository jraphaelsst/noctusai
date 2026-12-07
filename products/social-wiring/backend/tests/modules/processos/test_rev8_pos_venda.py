"""rev8: moving the post-sale responsible (the `processos.pos_venda` capability row) is data only: one holder, two holders, none."""
from __future__ import annotations

from .conftest import CORRETOR_A, GILSON, JOSI, MARINA, ORG, Mundo
from .test_rev8_metricas import mundo_fixo

CONTRACT_OF = ("products/social-wiring/projects/processos-venda-REV6.md",)       # § rev8: who is responsible, the two org settings

CAP = "processos.pos_venda"


def _com_quem(m: Mundo, pid: str):
    r = m.get(f"/{pid}").json()["data"]
    return (r["agora"].get("com_quem") or {}).get("user_id") if r.get("agora") else None


def _linha(m: Mundo, pid: str):
    item = next(x for x in m.get("?situacao=todos&limit=100").json()["data"] if x["processo_id"] == pid)
    return (item.get("com_quem") or {}).get("user_id")


def test_moving_the_post_sale_grant_rederives_every_ended_case_and_two_or_no_holders_are_loud():
    m = mundo_fixo()
    encerrado = m.registrar(CORRETOR_A, imovel_codigo="AP001")
    m.ok(encerrado, "proposta_recusada", {"motivo": "x"})
    outro = m.registrar(CORRETOR_A, imovel_codigo="AP003")
    m.ok(outro, "proposta_recusada", {"motivo": "y"})
    assert _linha(m, encerrado) == GILSON and _linha(m, outro) == GILSON and _com_quem(m, encerrado) == GILSON

    # one holder, moved: every ended case follows on the very next read, nothing was migrated
    m.repo.permissoes[(ORG, GILSON)] = set()
    m.repo.permissoes[(ORG, JOSI)] = {CAP}
    assert _linha(m, encerrado) == JOSI and _linha(m, outro) == JOSI and _com_quem(m, encerrado) == JOSI
    assert m.get("/configuracao").json()["data"]["validos"] is True

    # two holders: none is used, loud everywhere, and the commands that need the person are refused
    m.repo.permissoes[(ORG, GILSON)] = {CAP}
    cfg = m.get("/configuracao").json()["data"]
    assert cfg["validos"] is False and cfg["responsavel_pos_venda"]["problema"] == "mais_de_um_titular" and cfg["responsavel_pos_venda"]["user_id"] is None
    assert _linha(m, encerrado) is None and m.get("").json()["meta"]["responsaveis_validos"] is False
    nova = m.registrar(CORRETOR_A, imovel_codigo="AP004")
    r = m.comando(nova, "proposta_recusada", {"motivo": "z"})
    assert r.status_code == 409 and r.json()["code"] == "responsaveis_nao_configurados" and "responsavel_pos_venda" in r.json()["faltando"]

    # none: the same, named differently
    m.repo.permissoes[(ORG, GILSON)] = set()
    m.repo.permissoes[(ORG, JOSI)] = set()
    cfg = m.get("/configuracao").json()["data"]
    assert cfg["validos"] is False and cfg["responsavel_pos_venda"]["problema"] == "nao_configurado"
    assert _linha(m, encerrado) is None
    assert m.comando(nova, "proposta_recusada", {"motivo": "z"}).status_code == 409

    # back to one holder: everything recovers with no repair
    m.repo.permissoes[(ORG, MARINA)] = {"minuta.aprovar", "processos.responsavel", CAP}
    assert m.get("/configuracao").json()["data"]["validos"] is True and _linha(m, encerrado) == MARINA
    assert m.comando(nova, "proposta_recusada", {"motivo": "z"}).status_code == 200
