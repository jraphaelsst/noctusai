"""The document-box catalog (`fontes.CAIXA_DO_TIPO`, owner rule 2026-12-16) classifies EVERY tipo the code knows.

Keeper-style: a tipo any store accepts (the person card's `cliente_documento_tipos` rows, the imóvel / empresa / matrículas
tuples, the deal's financing tab) or any extraction `Fonte` names must have exactly one box, or this test names it.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.modules.card_hub import financiamento_service
from app.modules.card_hub.proveniencia import fontes
from app.modules.empresas import documentos_service as empresas_docs
from app.modules.imovel_hub import documentos_service as imovel_docs
from app.modules.matriculas import arquivos_service as matriculas_arquivos

MIGRATIONS = Path(__file__).resolve().parents[3] / "migrations"
_INSERT = re.compile(r"INSERT INTO social_wiring\.cliente_documento_tipos\b(.*?);", re.S | re.I)
_TIPO = re.compile(r"^\s*\(\s*'([a-z0-9_]+)'", re.M)


def _tipos_do_cartao_da_pessoa() -> set[str]:
    """Every `cliente_documento_tipos` row any migration seeds."""
    tipos: set[str] = set()
    for sql in sorted(MIGRATIONS.glob("*.sql")):
        for bloco in _INSERT.findall(sql.read_text(encoding="utf-8")):
            tipos |= set(_TIPO.findall(bloco))
    return tipos


def _todos_os_tipos() -> dict[str, set[str]]:
    return {
        "cliente_documento_tipos": _tipos_do_cartao_da_pessoa(),
        "financiamento_service.TIPOS_DOCUMENTO": set(financiamento_service.TIPOS_DOCUMENTO),
        "imovel_hub.TIPOS_DOCUMENTO": set(imovel_docs.TIPOS_DOCUMENTO),
        "empresas.TIPOS_DOCUMENTO": set(empresas_docs.TIPOS_DOCUMENTO),
        "matriculas.TIPO_DOCUMENTO": {matriculas_arquivos.TIPO_DOCUMENTO},
        "fontes.FONTES": set(fontes.FONTES),
    }


def test_the_person_card_catalog_is_read() -> None:
    # guards the parser: an empty read would make the next test vacuous
    assert {"rg", "cpf", "comprovante_endereco", "a_classificar"} <= _tipos_do_cartao_da_pessoa()


@pytest.mark.parametrize("origem", sorted(_todos_os_tipos()))
def test_every_known_tipo_has_a_box(origem: str) -> None:
    sem_caixa = sorted(_todos_os_tipos()[origem] - set(fontes.CAIXA_DO_TIPO))
    assert sem_caixa == [], f"{origem}: classify these in fontes.CAIXA_DO_TIPO: {sem_caixa}"


def test_unknown_tipo_is_refused_loudly() -> None:
    with pytest.raises(fontes.TipoSemCaixa, match="tipo_inventado"):
        fontes.caixa_do_tipo("tipo_inventado")


@pytest.mark.parametrize(
    ("tipo", "caixa"),
    [
        ("rg", "pessoa"), ("cpf", "pessoa"), ("certidao_casamento", "pessoa"), ("comprovante_residencia", "pessoa"),
        ("extratos_fgts", "pessoa"), ("imposto_renda_com_recibo", "pessoa"), ("serasa_crednet", "pessoa"),
        ("matricula", "imovel"), ("guia_iptu", "imovel"), ("cnd_condominio", "imovel"),
        ("guia_itbi", "negociacao"), ("proposta_financiamento", "negociacao"), ("contrato_financiamento", "negociacao"),
        ("cartao_cnpj", "empresa"),
    ],
)
def test_owner_boxes(tipo: str, caixa: str) -> None:
    assert fontes.caixa_do_tipo(tipo) == caixa


def test_every_fonte_domain_maps_to_a_box() -> None:
    assert {f.dominio for f in fontes.FONTES_REGISTRO} <= set(fontes.CAIXA_DO_DOMINIO)
