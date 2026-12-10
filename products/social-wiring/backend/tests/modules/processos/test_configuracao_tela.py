"""PUT /configuracao (owner only): the assistant "Configurações" screen sets the default responsible, the post-sale responsible and who
approves the contract. Owner only (admin and broker 403), a round-trip, the 409 on a stale `versao_base`, and every change is an event."""
from __future__ import annotations

from .conftest import CORRETOR_A, GILSON, JOSI, MARINA, ORG, Mundo

CONTRACT_OF = ("products/social-wiring/projects/processos-venda-REV6.md",)


def _put(m: Mundo, corpo: dict, user: str = GILSON):
    return m.chamar("PUT", "/configuracao", user, corpo)


def test_owner_round_trip_and_every_change_is_an_event():
    m = Mundo()
    antes = m.get("/configuracao").json()["data"]
    assert antes["responsavel_padrao"]["user_id"] == MARINA and antes["aprovadores"] == [MARINA] and antes["versao"]

    r = _put(m, {"versao_base": antes["versao"], "responsavel_padrao": JOSI, "aprovadores": [MARINA, GILSON]})
    assert r.status_code == 200, r.text
    depois = r.json()["data"]
    assert depois["responsavel_padrao"]["user_id"] == JOSI and depois["responsavel_pos_venda"]["user_id"] == GILSON
    assert depois["aprovadores"] == sorted([MARINA, GILSON]) and depois["validos"] is True and depois["versao"] != antes["versao"]
    assert m.get("/configuracao").json()["data"] == depois          # what the PUT answered is what the next read sees

    eventos = {(e["user_id"], e["permissao"], e["acao"], e["quem"]) for e in m.repo.permissoes_eventos}
    assert eventos == {
        (MARINA, "processos.responsavel", "permissao_revogada", GILSON),
        (JOSI, "processos.responsavel", "permissao_concedida", GILSON),
        (GILSON, "minuta.aprovar", "permissao_concedida", GILSON),
    }


def test_admin_and_broker_are_refused_403():
    m = Mundo()
    versao = m.get("/configuracao").json()["data"]["versao"]
    for quem in (MARINA, JOSI, CORRETOR_A):
        r = _put(m, {"versao_base": versao, "responsavel_padrao": JOSI}, user=quem)
        assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente", (quem, r.text)
    assert m.repo.permissoes_eventos == []


def test_stale_version_is_409_but_a_retry_of_what_is_already_there_is_not():
    m = Mundo()
    versao = m.get("/configuracao").json()["data"]["versao"]
    assert _put(m, {"versao_base": versao, "responsavel_padrao": JOSI}).status_code == 200
    r = _put(m, {"versao_base": versao, "responsavel_pos_venda": JOSI})            # read before the first save
    assert r.status_code == 409 and r.json()["code"] == "versao_desatualizada" and r.json()["versao_atual"] != versao
    assert m.get("/configuracao").json()["data"]["responsavel_pos_venda"]["user_id"] == GILSON
    again = _put(m, {"versao_base": versao, "responsavel_padrao": JOSI})           # the same save, retried
    assert again.status_code == 200 and len(m.repo.permissoes_eventos) == 2


def test_a_broker_or_a_stranger_cannot_hold_a_setting_422():
    m = Mundo()
    versao = m.get("/configuracao").json()["data"]["versao"]
    r = _put(m, {"versao_base": versao, "aprovadores": [MARINA, CORRETOR_A]})
    assert r.status_code == 422 and r.json()["code"] == "participante_invalido" and r.json()["campo"] == "aprovadores"
    r = _put(m, {"versao_base": versao, "responsavel_padrao": "00000000-0000-4000-8000-00000000dead"})
    assert r.status_code == 422 and r.json()["campo"] == "responsavel_padrao"
    r = _put(m, {"versao_base": versao, "dono": GILSON})
    assert r.status_code == 422 and r.json()["code"] == "campo_invalido"
    assert m.repo.permissoes[(ORG, MARINA)] == {"minuta.aprovar", "processos.responsavel"}


def test_modo_implantacao_owner_sets_and_clears_it_and_every_change_is_an_event():
    m = Mundo()
    antes = m.get("/configuracao").json()["data"]
    assert antes["avisos_implantacao"] == []

    r = _put(m, {"versao_base": antes["versao"], "avisos_implantacao": [GILSON, MARINA]})
    assert r.status_code == 200, r.text
    ligado = r.json()["data"]
    assert ligado["avisos_implantacao"] == sorted([GILSON, MARINA]) and ligado["versao"] != antes["versao"]
    assert m.get("/configuracao").json()["data"] == ligado

    r = _put(m, {"versao_base": ligado["versao"], "avisos_implantacao": []})
    assert r.status_code == 200 and r.json()["data"]["avisos_implantacao"] == []
    eventos = {(e["user_id"], e["permissao"], e["acao"], e["quem"]) for e in m.repo.permissoes_eventos}
    assert eventos == {(u, "processos.avisos_implantacao", a, GILSON) for u in (GILSON, MARINA) for a in ("permissao_concedida", "permissao_revogada")}


def test_modo_implantacao_left_out_is_kept_and_admin_gets_403():
    m = Mundo()
    versao = m.get("/configuracao").json()["data"]["versao"]
    assert _put(m, {"versao_base": versao, "avisos_implantacao": [GILSON]}).status_code == 200
    atual = m.get("/configuracao").json()["data"]
    assert _put(m, {"versao_base": atual["versao"], "responsavel_padrao": JOSI}).json()["data"]["avisos_implantacao"] == [GILSON]
    r = _put(m, {"versao_base": atual["versao"], "avisos_implantacao": []}, user=MARINA)
    assert r.status_code == 403 and r.json()["code"] == "papel_insuficiente"
    assert m.get("/configuracao").json()["data"]["avisos_implantacao"] == [GILSON]


def test_modo_implantacao_a_broker_cannot_hold_it_422():
    m = Mundo()
    versao = m.get("/configuracao").json()["data"]["versao"]
    r = _put(m, {"versao_base": versao, "avisos_implantacao": [CORRETOR_A]})
    assert r.status_code == 422 and r.json()["code"] == "participante_invalido" and r.json()["campo"] == "avisos_implantacao"
    assert m.repo.permissoes_eventos == []
