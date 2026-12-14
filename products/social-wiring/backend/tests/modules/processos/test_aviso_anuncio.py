"""The property's ad (owner 2026-12-12, phase 1): accepting a proposal asks the owner to take the property off the ads (Vista: site and portals);
the deal falling after that asks to put it back. Each is a notice (to the owners -- during implantação, to the holders of
`processos.avisos_implantacao`; never a corretor, never a client) plus a "Feito" step that records who/when as an event."""
from __future__ import annotations

import asyncio

from app.modules.processos.domain import GRANT_AVISOS_IMPLANTACAO

from .conftest import CORRETOR_A, GILSON, JOSI, MARINA, ORG

STREAM = "processo_venda"


def _avisos(mundo, pid, chave=None):
    return [e for e in mundo.repo.listar_envios(ORG, pid) if chave is None or e["chave"] == chave]


def _passos(mundo, pid, user=GILSON):
    caminho = f"/{pid}" if user != CORRETOR_A else f"/{pid}/status"          # the corretor reads the status view (the ficha is staff only)
    return [i["comando"] for i in mundo.get(caminho, user).json()["data"]["passos_possiveis"]]


def _tipos(mundo, pid):
    return [e.event_type for e in mundo.es.load(ORG, STREAM, pid).events]


def test_aceitar_pede_ao_dono_para_tirar_o_imovel_do_anuncio_mesmo_sendo_ele_quem_aceitou(mundo):
    pid = mundo.registrar(imovel_codigo="AP002")
    mundo.aceitar(pid)
    assert _tipos(mundo, pid)[-1] == "anuncio_pendencia_definida"
    (aviso,) = _avisos(mundo, pid, "anuncio_retirar")
    assert aviso["destinatario_user_id"] == GILSON and aviso["codigo_imovel"] == "AP002"
    assert all(e["destinatario_user_id"] != CORRETOR_A for e in _avisos(mundo, pid) if e["chave"].startswith("anuncio_"))
    ficha = mundo.get(f"/{pid}").json()["data"]
    assert ficha["anuncio"] == {"acao": "retirar", "texto": "Tirar o imóvel AP002 do anúncio (Vista: site e portais).",
                                "comando": "anuncio_retirado", "fora": False}
    assert "anuncio_retirado" in _passos(mundo, pid)


def test_o_texto_do_aviso_diz_o_que_fazer(mundo):
    pid = mundo.registrar(imovel_codigo="AP002")
    mundo.aceitar(pid)
    asyncio.run(mundo.avisos.drenar())
    textos = [t for _, _, t in mundo.sender.enviados if "anúncio" in t]
    assert len(textos) == 1 and textos[0].startswith("Tirar o imóvel AP002 do anúncio (Vista: site e portais).")


def test_feito_registra_quem_e_quando_e_some_da_tela(mundo):
    pid = mundo.registrar()
    mundo.aceitar(pid)
    mundo.ok(pid, "anuncio_retirado", {}, JOSI)
    ultimo = mundo.es.load(ORG, STREAM, pid).events[-1]
    assert ultimo.event_type == "anuncio_retirado" and ultimo.metadata["actor_id"] == JOSI and ultimo.occurred_at
    assert ultimo.data == {"imovel_codigo": "AP001", "acao": "retirar"}
    ficha = mundo.get(f"/{pid}").json()["data"]
    assert ficha["anuncio"] is None and "anuncio_retirado" not in _passos(mundo, pid)


def test_feito_sem_nada_pendente_e_409(mundo):
    pid = mundo.registrar()
    mundo.aceitar(pid)
    mundo.ok(pid, "anuncio_retirado", {})
    r = mundo.comando(pid, "anuncio_retirado", {})
    assert r.status_code == 409 and r.json()["code"] == "anuncio_sem_pendencia"
    r = mundo.comando(pid, "anuncio_reativado", {})
    assert r.status_code == 409 and r.json()["code"] == "anuncio_sem_pendencia"


def test_corretor_nao_marca_feito(mundo):
    pid = mundo.registrar()
    mundo.aceitar(pid)
    r = mundo.comando(pid, "anuncio_retirado", {}, CORRETOR_A)
    assert r.status_code == 403
    assert "anuncio_retirado" not in _passos(mundo, pid, CORRETOR_A)


def test_negociacao_que_cai_depois_de_tirado_pede_para_reativar(mundo):
    pid = mundo.registrar(imovel_codigo="AP002")
    mundo.aceitar(pid)
    mundo.ok(pid, "anuncio_retirado", {})
    mundo.ok(pid, "processo_cancelado", {"motivo": "Banco negou o crédito"})
    (aviso,) = _avisos(mundo, pid, "anuncio_reativar")
    assert aviso["destinatario_user_id"] == GILSON and aviso["codigo_imovel"] == "AP002"
    ficha = mundo.get(f"/{pid}").json()["data"]
    assert ficha["anuncio"]["acao"] == "reativar" and ficha["anuncio"]["texto"] == "Negociação caiu — reativar o imóvel AP002 no anúncio?"
    assert "anuncio_reativado" in _passos(mundo, pid)
    mundo.ok(pid, "anuncio_reativado", {})
    assert mundo.get(f"/{pid}").json()["data"]["anuncio"] is None


def test_negociacao_que_cai_antes_do_feito_nao_pede_nada(mundo):
    pid = mundo.registrar()
    mundo.aceitar(pid)
    mundo.ok(pid, "processo_cancelado", {"motivo": "Desistiu"})
    assert _avisos(mundo, pid, "anuncio_reativar") == []
    assert mundo.get(f"/{pid}").json()["data"]["anuncio"] is None        # the ad never left: nothing to take off, nothing to put back


def test_reabrir_pede_para_tirar_de_novo(mundo):
    pid = mundo.registrar()
    mundo.aceitar(pid)
    mundo.ok(pid, "anuncio_retirado", {})
    mundo.ok(pid, "processo_cancelado", {"motivo": "Desistiu"})
    mundo.ok(pid, "anuncio_reativado", {})
    mundo.ok(pid, "processo_reaberto", {"motivo": "Voltou"})
    assert len(_avisos(mundo, pid, "anuncio_retirar")) == 2
    assert mundo.get(f"/{pid}").json()["data"]["anuncio"]["acao"] == "retirar"


def test_implantacao_vai_para_o_titular_com_o_papel(mundo):
    mundo.repo.permissoes[(ORG, MARINA)] = mundo.repo.permissoes[(ORG, MARINA)] | {GRANT_AVISOS_IMPLANTACAO}
    pid = mundo.registrar()
    mundo.aceitar(pid)
    (aviso,) = _avisos(mundo, pid, "anuncio_retirar")
    assert aviso["destinatario_user_id"] == MARINA and aviso["redirecionado"] is True and aviso["destinatario_original_user_id"] == GILSON
    asyncio.run(mundo.avisos.drenar())
    (texto,) = [t for _, _, t in mundo.sender.enviados if "anúncio" in t]
    assert texto.startswith("[Implantação · para: dono] Tirar o imóvel AP001 do anúncio")


def test_proposta_sem_aceite_nao_mexe_no_anuncio(mundo):
    pid = mundo.registrar()
    mundo.ok(pid, "proposta_recusada", {"motivo": "Valor baixo"})
    assert [t for t in _tipos(mundo, pid) if t.startswith("anuncio_")] == []
    assert _avisos(mundo, pid, "anuncio_retirar") == []
