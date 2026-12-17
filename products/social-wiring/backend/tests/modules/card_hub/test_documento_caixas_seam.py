"""`documento_caixas.guardar`: the one seam that stores a document refuses loudly before any write.

An unclassified tipo, a box whose subject is missing, and an empresa tipo the company box cannot hold yet are each a
`ValidationError_` naming what is missing; nothing reaches storage or a table (a write would need the client)."""
from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest
from noctusai_lib.integrations.storage import FakeStorageBackend
from noctusai_lib.primitives.exceptions import ValidationError_

from app.services import documento_caixas as dc


class _SemEscrita:
    def __getattr__(self, name):  # any table / rpc touch is a failure of the refusal
        raise AssertionError(f"a refused document touched the database ({name})")


def _guardar(tipo, sujeitos):
    storage = FakeStorageBackend()
    with pytest.raises(ValidationError_) as exc:
        asyncio.run(dc.guardar(_SemEscrita(), storage, uuid4(), tipo_documento=tipo, sujeitos=sujeitos,
                               filename="x.pdf", content_type="application/pdf", data=b"x", enviado_por=None))
    return str(exc.value)


def test_an_unclassified_tipo_is_refused_by_name():
    assert "passaporte_marciano" in _guardar("passaporte_marciano", dc.Sujeitos(cliente_id=uuid4()))


def test_a_box_without_its_subject_is_refused():
    msg = _guardar("matricula", dc.Sujeitos(cliente_id=uuid4(), atendimento_id=uuid4()))
    assert "imovel" in msg and "imovel_codigo" in msg


def test_a_person_document_needs_the_person_even_on_a_deal():
    assert "cliente_id" in _guardar("extratos_fgts", dc.Sujeitos(atendimento_id=uuid4()))


def test_a_company_document_the_company_box_cannot_hold_yet_is_refused():
    """Derived from the store itself: every empresa-box tipo `empresa_documentos` does not accept yet. Once the empresa
    entity work widens the store (feat/sw-participantes-conjuges-empresas) there is none left -- a visible skip."""
    from app.modules.card_hub.proveniencia import fontes
    from app.modules.empresas import documentos_service as empresa_docs

    pendentes = sorted(set(fontes.tipos_da_caixa("empresa")) - set(empresa_docs.TIPOS_DOCUMENTO))
    if not pendentes:
        pytest.skip("the company box already holds every empresa tipo")
    for tipo in pendentes:
        assert "caixa empresa ainda não disponível" in _guardar(tipo, dc.Sujeitos(empresa_id=uuid4())), tipo


def test_box_routing_follows_the_catalog():
    s = dc.Sujeitos(cliente_id=uuid4(), empresa_id=uuid4(), imovel_codigo="CA1", atendimento_id=uuid4())
    assert [dc.caixa_de(t, s) for t in ("rg", "cartao_cnpj", "matricula", "guia_itbi", "extratos_fgts")] == [
        "pessoa", "empresa", "imovel", "negociacao", "pessoa"]
