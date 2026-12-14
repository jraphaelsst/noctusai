"""The structured criteria reach the scorer: place gate, percentual, org setting.

Goes through the real adapter projection (`ativo_para_scorer`) and the seed scorer,
so a column that is not wired shows up as a pair that scores the old way.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from noctusai_lib.domain.real_estate.permuta import avaliar_recebimento, pontuar_permuta

from app.modules.permutas import adapter
from app.services import api_keys_store as keys

ORG = "6dd73140-74a4-41c6-aeff-bc94b5312b53"

# One org's gazetteer (rows are data; the seed holds none).
REGIOES = [
    {"chave": "granja_viana", "nome": "Granja Viana", "aliases": ["granja viana"], "cidades": [],
     "km_min": None, "km_max": None},
    {"chave": "raposo_tavares_km_18_30", "nome": "Raposo km 18 a 30", "aliases": ["raposo tavares"],
     "cidades": [], "km_min": 18, "km_max": 30},
]


def _ativo(id_: str, **over) -> dict:
    base = {"id": id_, "natureza": "permuta_imovel", "status": "ativo", "tipo_imovel": "Apartamento",
            "cidade": "Cotia", "bairro": "Granja Viana", "uf": "SP", "valor": 1_000_000,
            "regiao_preferida": [], "tipos_aceitos": []}
    base.update(over)
    return base


def _proj(ativo: dict, **kw) -> dict:
    p = adapter.ativo_para_scorer(ativo, regioes=REGIOES, **kw)
    assert p is not None
    return p


def test_regiao_preferida_vira_lugares_aceitos_pelo_gazetteer():
    p = _proj(_ativo("a", regiao_preferida=["granja_viana", "raposo_tavares_km_18_30"]))
    chaves = [l["chave"] for l in p["lugares_aceitos"]]
    assert chaves == ["granja_viana", "raposo_tavares_km_18_30"]
    assert p["lugares_aceitos"][1]["km_min"] == 18


def test_sem_regiao_preferida_o_lugar_e_desconhecido():
    assert _proj(_ativo("a"))["lugares_aceitos"] == []


def test_imovel_fora_da_regiao_pedida_e_rejeitado_e_dentro_passa():
    quer_granja = _proj(_ativo("a", regiao_preferida=["granja_viana"]))
    dentro = _proj(_ativo("b", bairro="Granja Viana II - Km 26", cidade="Cotia"))
    fora = _proj(_ativo("c", bairro="Tamboré", cidade="Barueri"))
    assert pontuar_permuta(quer_granja, dentro) is not None
    assert pontuar_permuta(quer_granja, fora) is None


def test_faixa_de_km_da_rodovia_do_gazetteer_e_usada():
    quer = _proj(_ativo("a", regiao_preferida=["raposo_tavares_km_18_30"]))
    assert avaliar_recebimento(quer, _proj(_ativo("b", bairro="Vila da Mata - Km 23")))["aceita"]
    assert not avaliar_recebimento(quer, _proj(_ativo("b", bairro="Vila da Mata - Km 45")))["aceita"]


def test_lugar_cru_sem_gazetteer_tambem_vale_como_nome():
    quer = adapter.ativo_para_scorer(_ativo("a", regiao_preferida=["Alphaville"]))
    assert quer["lugares_aceitos"][0]["nomes"] == ["alphaville"]
    assert not avaliar_recebimento(quer, _proj(_ativo("b", bairro="Tamboré", cidade="Barueri")))["aceita"]


def test_tipos_aceitos_e_teto_viram_interesse_estruturado():
    p = _proj(_ativo("a", tipos_aceitos=["apartamento", "casa"], faixa_preco_max=800_000))
    assert [i["tipo_imovel"] for i in p["interesses"]] == ["apartamento", "casa"]
    assert all(i["valor_max"] == 800_000 for i in p["interesses"])
    # ... and the ceiling is honoured by the scorer's existing gate.
    cara = _proj(_ativo("b", tipo_imovel="Apartamento", valor=2_000_000))
    assert not avaliar_recebimento(p, cara)["aceita"]


def test_interesses_digitados_pelo_corretor_prevalecem_sobre_o_estruturado():
    linhas = [{"id": "i1", "ativo_id": "a", "tipo": "imovel", "tipo_imovel": "Casa"}]
    p = _proj(_ativo("a", tipos_aceitos=["apartamento"]), interesses=linhas)
    assert [i["tipo_imovel"] for i in p["interesses"]] == ["Casa"]


def test_percentual_do_interesse_chega_ao_scorer():
    linha = {"id": "i1", "ativo_id": "a", "tipo": "imovel", "percentual_max": 30, "valor_maximo": None}
    p = _proj(_ativo("a"), interesses=[linha])
    assert p["interesses"][0]["percentual_max"] == 30.0


def test_percentual_negociavel_por_padrao_e_rejeitar_pelo_setting():
    quer = _ativo("a", percentual_max=30)
    oferta = _proj(_ativo("b", valor=600_000))
    negociavel = pontuar_permuta(_proj(quer), oferta)
    assert negociavel and "negociável — acima do pedido" in negociavel["justificativa"]
    assert pontuar_permuta(_proj(quer, percentual_modo="rejeitar"), oferta) is None


def test_criterios_obrigatorios_chegam_ao_scorer():
    quer = _proj(_ativo("a", quartos_min=4))
    r = avaliar_recebimento(quer, _proj(_ativo("b", quartos=2)))
    assert r["aceita"] and r["caracteristicas_faltando"] == ["quartos_min"]


def test_embedding_do_interesse_nao_muda_com_os_criterios_novos():
    """The new columns must not re-bill an embedding: its text is unchanged."""
    ativo = _ativo("a", observacoes="casa sem escada", tipos_aceitos=["casa"], percentual_max=30)
    sem = adapter.texto_interesses_para_embedding({"observacoes": "casa sem escada"}, [])
    assert adapter.texto_interesses_para_embedding(ativo, []) == sem


# ── The org setting ─────────────────────────────────────────────────────────


def _modo_de(valor):
    return keys.resolve_permuta_percentual_modo(ORG, store=None, resolver=lambda _n, _o: valor)


def test_setting_padrao_e_negociavel():
    assert _modo_de(None) == "negociavel"


def test_setting_rejeitar_e_honrado():
    assert _modo_de("rejeitar") == "rejeitar"


def test_setting_desconhecido_cai_no_padrao():
    assert _modo_de("talvez") == "negociavel"


def test_setting_e_um_seletor_publico_nao_secreto():
    spec = keys.get_spec("permuta_percentual_modo")
    assert spec and not spec.is_secret and {o.value for o in spec.options} == {"negociavel", "rejeitar"}
