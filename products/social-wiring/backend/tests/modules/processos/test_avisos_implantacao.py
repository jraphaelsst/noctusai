"""Implantacao mode: the holder of `processos.avisos_implantacao` receives EVERY notice, with a role prefix; the ledger keeps the original."""
from __future__ import annotations

import asyncio

from app.modules.processos.domain import GRANT_AVISOS_IMPLANTACAO, GRANTS_DE_CONFIGURACAO, AvisoPedido

from .conftest import CORRETOR_A, CORRETOR_B, GILSON, JOSI, ORG


def drenar(mundo):
    return asyncio.run(mundo.avisos.drenar())


def _pedido(*dest):
    return [AvisoPedido("etapa_mudou", tuple(dest), "AP001", "Contrato")]


def test_grant_is_configuration_not_a_capability():
    assert GRANT_AVISOS_IMPLANTACAO in GRANTS_DE_CONFIGURACAO


def test_holder_receives_notice_meant_for_someone_else_with_role_prefix_and_original_recorded(mundo):
    mundo.repo.permissoes[(ORG, GILSON)] = {GRANT_AVISOS_IMPLANTACAO}
    assert mundo.avisos.preparar(ORG, "p1", "e1", _pedido(CORRETOR_B), ator_id=CORRETOR_A) == 1
    (row,) = mundo.repo.envios
    assert row["destinatario_user_id"] == GILSON and row["destinatario_original_user_id"] == CORRETOR_B and row["redirecionado"] is True
    assert drenar(mundo) == {"enviado": 1}
    _, _, texto = mundo.sender.enviados[0]
    assert texto.startswith("[Implantação · para: corretor] ") and "AP001" in texto


def test_several_originals_collapse_to_one_row_for_the_team(mundo):
    mundo.repo.permissoes[(ORG, GILSON)] = {GRANT_AVISOS_IMPLANTACAO}
    mundo.avisos.preparar(ORG, "p1", "e1", [AvisoPedido("minuta_enviada", (CORRETOR_B, JOSI), "AP001")], ator_id=CORRETOR_A)
    (row,) = mundo.repo.envios
    assert row["destinatario_original_user_id"] is None and row["redirecionado"] is True
    drenar(mundo)
    assert mundo.sender.enviados[0][2].startswith("[Implantação · para: equipe] ")


def test_without_a_holder_nothing_changes(mundo):
    assert mundo.avisos.preparar(ORG, "p1", "e1", _pedido(GILSON), ator_id=CORRETOR_A) == 1
    (row,) = mundo.repo.envios
    assert row["destinatario_user_id"] == GILSON and "redirecionado" not in row and "destinatario_original_user_id" not in row
    drenar(mundo)
    assert not mundo.sender.enviados[0][2].startswith("[Implantação")


def test_holder_who_is_the_actor_gets_nothing(mundo):
    mundo.repo.permissoes[(ORG, GILSON)] = {GRANT_AVISOS_IMPLANTACAO}
    assert mundo.avisos.preparar(ORG, "p1", "e1", _pedido(CORRETOR_B), ator_id=GILSON) == 0
    assert mundo.repo.envios == []
