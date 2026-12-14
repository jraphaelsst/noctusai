"""Never pay twice for the same text; never keep a vector of old text.

Owner rule 2026-12-09. The guarantee is the text fingerprint, not any caller
remembering to clear or skip. The fake client below APPLIES updates to the rows
it holds, so every test runs the real write path and a second `embutir_ativos`
sees exactly what the first one stored. The provider is the `embedder` DI seam
(a counting fake); nothing in our own code is monkeypatched.
"""
from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.modules.permutas import embeddings as emb
from app.modules.permutas import service as svc

ORG = "6dd73140-74a4-41c6-aeff-bc94b5312b53"


class _Q:
    def __init__(self, rows, tabela):
        self._rows, self._preds, self._upd = rows, [], None

    def select(self, *_a, **_k): return self
    def order(self, *_a, **_k): return self
    def limit(self, *_a, **_k): return self

    def eq(self, col, val):
        self._preds.append(lambda r: str(r.get(col)) == str(val)); return self

    def in_(self, col, vals):
        vals = {str(v) for v in vals}
        self._preds.append(lambda r: str(r.get(col)) in vals); return self

    def update(self, payload, *_a, **_k):
        self._upd = payload; return self

    def execute(self):
        alvo = [r for r in self._rows if all(p(r) for p in self._preds)]
        if self._upd is not None:
            for r in alvo:
                r.update(self._upd)
        return SimpleNamespace(data=[dict(r) for r in alvo])


class _Client:
    def __init__(self, **tabelas): self.t = tabelas
    def schema(self, _n): return self
    def table(self, nome): return _Q(self.t.setdefault(nome, []), nome)


class _Embedder:
    """Counts what the provider would have been paid for."""
    def __init__(self): self.chamadas = 0; self.textos = 0
    async def __call__(self, textos, **_kw):
        self.chamadas += 1; self.textos += len(textos)
        return [[0.1] * 1536 for _ in textos]


def _cliente(**over_ativo):
    ativo = {
        "id": "a1", "org_id": ORG, "natureza": "imovel", "imovel_codigo": "X1",
        "status": "ativo", "observacoes": "casa sem escada",
        "proprietario_telefone": "11999990000",
        "embedding": None, "embedding_interesses": None,
        **over_ativo,
    }
    imovel = {
        "codigo": "X1", "org_id": ORG, "titulo": "Casa Cotia", "categoria": "Casa",
        "status": "Venda", "aceita_permuta": True, "cidade": "Cotia", "bairro": "Granja",
        "uf": "SP", "valor_venda": 900000, "dormitorios": 3,
        "descricao_web": "casa ampla",
    }
    interesse = {"id": "i1", "ativo_id": "a1", "org_id": ORG, "tipo": "imovel",
                 "observacoes": "quintal amplo"}
    return _Client(permuta_ativos=[ativo], permuta_interesses=[interesse], imoveis=[imovel])


async def _rodar(cliente, embedder, provedor="openai", **kw):
    return await emb.embutir_ativos(
        cliente, ORG, provider_resolver=lambda _o: provedor, embedder=embedder, **kw
    )


@pytest.mark.asyncio
async def test_first_run_embeds_both_sides_and_stores_the_fingerprints():
    c, e = _cliente(), _Embedder()
    r = await _rodar(c, e)
    row = c.t["permuta_ativos"][0]
    assert e.textos == 2 and r["textos_embutidos"] == 2 and r["textos_reaproveitados"] == 0
    assert row["embedding_texto_sha"] and row["embedding_interesses_texto_sha"]
    assert row["embedding_provider"] == "openai"


@pytest.mark.asyncio
async def test_second_run_with_unchanged_texts_makes_zero_provider_calls():
    c, e = _cliente(), _Embedder()
    await _rodar(c, e)
    antes = e.chamadas
    r = await _rodar(c, e)
    assert e.chamadas == antes, "unchanged text must not be paid for again"
    assert r["processados"] == 0 and r["textos_embutidos"] == 0
    assert r["textos_reaproveitados"] == 2


@pytest.mark.asyncio
async def test_editing_a_non_text_column_through_the_service_costs_nothing():
    """The real `atualizar_ativo` write path, then a second embed run."""
    aid = str(uuid4())
    c, e = _cliente(id=aid), _Embedder()
    c.t["permuta_interesses"][0]["ativo_id"] = aid
    await _rodar(c, e)
    antes = e.chamadas
    svc.atualizar_ativo(
        c, UUID(ORG), UUID(aid), dados={"proprietario_telefone": "11888880000"}
    )
    row = c.t["permuta_ativos"][0]
    assert row["proprietario_telefone"] == "11888880000"
    assert row["embedding"] is not None and row["embedding_interesses"] is not None
    await _rodar(c, e)
    assert e.chamadas == antes


@pytest.mark.asyncio
async def test_changing_interest_observacoes_reembeds_only_the_wants_side():
    c, e = _cliente(), _Embedder()
    await _rodar(c, e)
    antes = e.textos
    c.t["permuta_interesses"][0]["observacoes"] = "quintal com piscina"
    r = await _rodar(c, e)
    assert e.textos - antes == 1
    assert r["textos_embutidos"] == 1 and r["textos_reaproveitados"] == 1


@pytest.mark.asyncio
async def test_changing_the_catalog_listing_reembeds_only_the_profile_side():
    c, e = _cliente(), _Embedder()
    await _rodar(c, e)
    antes = e.textos
    c.t["imoveis"][0]["descricao_web"] = "casa ampla reformada"
    r = await _rodar(c, e)
    assert e.textos - antes == 1
    assert r["textos_embutidos"] == 1 and r["textos_reaproveitados"] == 1
    assert r["reembutidos"] == 1, "a stale vector was replaced, not filled"


@pytest.mark.asyncio
async def test_a_catalog_edit_outside_the_text_does_not_reembed():
    c, e = _cliente(), _Embedder()
    await _rodar(c, e)
    antes = e.textos
    c.t["imoveis"][0]["foto_destaque"] = "https://x/y.jpg"
    await _rodar(c, e)
    assert e.textos == antes


@pytest.mark.asyncio
async def test_provider_or_model_switch_reembeds_both_sides():
    c, e = _cliente(), _Embedder()
    await _rodar(c, e, "openai")
    antes = e.textos
    r = await _rodar(c, e, "gemini")
    assert e.textos - antes == 2 and r["reembutidos"] == 1
    assert c.t["permuta_ativos"][0]["embedding_provider"] == "gemini"
    # and the model alone, with the provider unchanged:
    c.t["permuta_ativos"][0]["embedding_modelo"] = "modelo-antigo"
    antes = e.textos
    await _rodar(c, e, "gemini")
    assert e.textos - antes == 2


@pytest.mark.asyncio
async def test_a_vector_without_a_fingerprint_is_stale():
    c, e = _cliente(
        embedding=[0.1] * 1536, embedding_interesses=[0.1] * 1536,
        embedding_provider="openai", embedding_modelo="text-embedding-3-small",
    ), _Embedder()
    await _rodar(c, e)
    assert e.textos == 2


@pytest.mark.asyncio
async def test_interests_removed_clears_the_wants_vector_for_free():
    c, e = _cliente(observacoes=None), _Embedder()
    await _rodar(c, e)
    c.t["permuta_interesses"].clear()
    antes = e.textos
    r = await _rodar(c, e)
    row = c.t["permuta_ativos"][0]
    assert e.textos == antes, "clearing costs nothing"
    assert row["embedding_interesses"] is None and row["embedding_interesses_texto_sha"] is None
    assert r["vetores_limpos"] == 1


@pytest.mark.asyncio
async def test_apenas_pendentes_false_forces_everything_with_text():
    c, e = _cliente(), _Embedder()
    await _rodar(c, e)
    antes = e.textos
    await _rodar(c, e, apenas_pendentes=False)
    assert e.textos - antes == 2


@pytest.mark.asyncio
async def test_interest_row_order_does_not_change_the_fingerprint():
    c, e = _cliente(), _Embedder()
    c.t["permuta_interesses"].append(
        {"id": "i2", "ativo_id": "a1", "org_id": ORG, "tipo": "imovel", "observacoes": "garagem"}
    )
    await _rodar(c, e)
    antes = e.textos
    c.t["permuta_interesses"].reverse()
    await _rodar(c, e)
    assert e.textos == antes
