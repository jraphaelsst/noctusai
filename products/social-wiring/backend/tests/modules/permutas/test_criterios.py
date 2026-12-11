"""Owner free text -> structured criteria: golden readings, the fingerprint rule, origem.

No network: the model is the `extrator` DI seam (a counting fake that replies
with what a correct reading of each sentence looks like) and the prompt comes
from an in-memory registry. The fake client APPLIES updates, so a second run
sees exactly what the first stored.

What these goldens prove is the PIPELINE (strict parse, per-field confidence
threshold, origem, never overwriting a broker, paid-once). What the model
actually reads from real sentences is checked by the dry-run on real data
(`POST /api/permutas/criterios/extrair {"dry_run": true}`), reviewed by the owner.
"""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from noctusai_lib.integrations.prompt_registry.fake import FakePromptRegistry
from noctusai_lib.integrations.prompt_registry.types import PromptEntry

from app.modules.permutas import criterios as crit

ORG = "6dd73140-74a4-41c6-aeff-bc94b5312b53"


class _Q:
    def __init__(self, rows):
        self._rows, self._preds, self._upd = rows, [], None

    def select(self, *_a, **_k): return self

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
    def table(self, nome): return _Q(self.t.setdefault(nome, []))


class _Extrator:
    """Counts the paid calls; replies per sentence like a correct reading would."""

    def __init__(self, respostas: dict[str, object]):
        self.respostas, self.chamadas = respostas, []

    async def __call__(self, texto: str, contexto: str) -> str:
        self.chamadas.append(texto)
        r = self.respostas.get(texto, {"confianca": {}})
        return r if isinstance(r, str) else json.dumps(r)


def _registro(prompt: str = "prompt v1") -> FakePromptRegistry:
    return FakePromptRegistry([PromptEntry(
        chave=crit.CHAVE_PROMPT, nome="n", descricao="d", vendor="anthropic",
        modelo="claude-haiku-4-5", prompt=prompt,
    )])


def _ativo(id_: str, obs: str | None, **over) -> dict:
    base = {
        "id": id_, "org_id": ORG, "status": "ativo", "observacoes": obs,
        "tipos_aceitos": [], "regiao_preferida": [], "percentual_max": None, "faixa_preco_max": None,
        "aceita_completar_diferenca": None, "quartos_min": None, "vagas_min": None,
        "condominio_fechado": None, "aceita_planta": None, "outros_bens": None,
        "criterios_origem": {}, "criterios_confianca": {}, "criterios_ia": None,
        "criterios_texto_sha": None, "criterios_aplicado_sha": None, "criterios_escopo": None,
        "criterios_extraidos_em": None, "criterios_a_qualificar": False,
    }
    base.update(over)
    return base


async def _rodar(cliente, extrator, registry=None, **kw):
    return await crit.extrair_criterios(
        cliente, ORG, registry=registry or _registro(), extrator=extrator, **kw
    )


# ── Golden readings: pt-BR owner sentences for the Granja Viana market ──────

def _leitura(**campos):
    conf = {k: 0.9 for k, v in campos.items() if v not in (None, [], "")}
    return {"confianca": conf, **campos}


GOLDEN = [
    pytest.param(
        "aceito apto na Granja Viana até 30% de volta",
        _leitura(tipos_aceitos=["apartamento"], regioes=["granja_viana"], percentual_max=30),
        {"tipos_aceitos": ["apartamento"], "regiao_preferida": ["granja_viana"], "percentual_max": 30},
        id="apto-granja-30pct",
    ),
    pytest.param(
        "Aceito casa em condomínio fechado em Cotia ou Granja Viana, mínimo 4 quartos e 3 vagas",
        _leitura(tipos_aceitos=["casa em condomínio"], regioes=["cotia", "granja_viana"],
                 quartos_min=4, vagas_min=3, condominio_fechado=True),
        {"tipos_aceitos": ["casa em condomínio"], "regiao_preferida": ["cotia", "granja_viana"],
         "quartos_min": 4, "vagas_min": 3, "condominio_fechado": True},
        id="casa-condominio-4q-3v",
    ),
    pytest.param(
        "Estudo permuta por imóvel até 1,2 milhão, completo a diferença em dinheiro",
        _leitura(valor_max_permuta=1_200_000, aceita_pagar_diferenca=True),
        {"faixa_preco_max": 1_200_000, "aceita_completar_diferenca": True},
        id="teto-1.2M-completa",
    ),
    pytest.param(
        "Não pago diferença. Quero apartamento ou cobertura na Raposo Tavares, do km 18 ao km 30",
        _leitura(tipos_aceitos=["apartamento", "cobertura"], regioes=["raposo_tavares_km_18_30"],
                 aceita_pagar_diferenca=False),
        {"tipos_aceitos": ["apartamento", "cobertura"], "regiao_preferida": ["raposo_tavares_km_18_30"],
         "aceita_completar_diferenca": False},
        id="raposo-km-nao-paga-diferenca",
    ),
    pytest.param(
        "Aceito terreno em Alphaville ou Barueri até 50% do valor",
        _leitura(tipos_aceitos=["terreno"], regioes=["alphaville", "barueri"], percentual_max=50),
        {"tipos_aceitos": ["terreno"], "regiao_preferida": ["alphaville", "barueri"], "percentual_max": 50},
        id="terreno-alphaville-barueri",
    ),
    pytest.param(
        "Aceito carro até 80 mil + apartamento no Butantã",
        _leitura(tipos_aceitos=["apartamento"], regioes=["butanta"], outros_bens="carro até R$ 80 mil"),
        {"tipos_aceitos": ["apartamento"], "regiao_preferida": ["butanta"], "outros_bens": "carro até R$ 80 mil"},
        id="carro-mais-apto-butanta",
    ),
    pytest.param(
        "Imóvel na planta serve, de preferência em Jandira",
        _leitura(regioes=["jandira"], aceita_planta=True),
        {"regiao_preferida": ["jandira"], "aceita_planta": True},
        id="planta-jandira",
    ),
    pytest.param(
        "casa sem escada, quintal amplo",
        _leitura(),
        {},
        id="so-preferencia-sem-criterio-estruturavel",
    ),
    pytest.param(
        "Tel 11 99999-0000 falar com Marcos",
        _leitura(),
        {},
        id="so-contato",
    ),
    pytest.param(
        "Aceito 100% do valor em permuta, casa na Granja Viana",
        _leitura(tipos_aceitos=["casa"], regioes=["granja_viana"], percentual_max=100),
        {"tipos_aceitos": ["casa"], "regiao_preferida": ["granja_viana"], "percentual_max": 100},
        id="cem-por-cento",
    ),
    pytest.param(
        "Aceito apto ou casa em Cotia, não quero condomínio fechado, até 25% de volta",
        _leitura(tipos_aceitos=["apartamento", "casa"], regioes=["cotia"], condominio_fechado=False,
                 percentual_max=25),
        {"tipos_aceitos": ["apartamento", "casa"], "regiao_preferida": ["cotia"],
         "condominio_fechado": False, "percentual_max": 25},
        id="nao-quer-condominio-fechado",
    ),
    pytest.param(
        "Pode ser chácara no interior, valor até R$ 900.000",
        _leitura(tipos_aceitos=["chácara"], valor_max_permuta=900_000),
        {"tipos_aceitos": ["chácara"], "faixa_preco_max": 900_000},
        id="chacara-ate-900k",
    ),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("frase, resposta, esperado", GOLDEN)
async def test_golden_a_leitura_vira_as_colunas_com_origem_ia(frase, resposta, esperado):
    c = _Client(permuta_ativos=[_ativo("a1", frase)])
    ex = _Extrator({frase: resposta})
    r = await _rodar(c, ex)
    linha = c.t["permuta_ativos"][0]
    for coluna, valor in esperado.items():
        assert linha[coluna] == valor, coluna
        assert linha["criterios_origem"][coluna] == "ia"
        assert linha["criterios_confianca"][coluna] >= crit.CONFIANCA_MINIMA
    # Nothing the text did not say is invented.
    preenchidas = {k for k in crit.COLUNA.values() if linha[k] not in (None, [], "")}
    assert preenchidas == set(esperado)
    assert r["extraidos"] == 1 and linha["criterios_a_qualificar"] is False


# ── Paid compute never repeats ──────────────────────────────────────────────


@pytest.mark.asyncio
async def test_segunda_rodada_com_o_mesmo_texto_nao_chama_o_provedor():
    c = _Client(permuta_ativos=[_ativo("a1", "aceito apto até 30%")])
    ex = _Extrator({"aceito apto até 30%": _leitura(tipos_aceitos=["apartamento"], percentual_max=30)})
    await _rodar(c, ex)
    r = await _rodar(c, ex)
    assert len(ex.chamadas) == 1, "texto igual não pode ser pago de novo"
    assert r["extraidos"] == 0 and r["reaproveitados"] == 1


@pytest.mark.asyncio
async def test_so_a_linha_cujo_texto_mudou_e_paga_de_novo():
    c = _Client(permuta_ativos=[_ativo("a1", "texto um"), _ativo("a2", "texto dois")])
    ex = _Extrator({})
    await _rodar(c, ex)
    c.t["permuta_ativos"][1]["observacoes"] = "texto dois mudou"
    r = await _rodar(c, ex)
    assert r["extraidos"] == 1 and r["reaproveitados"] == 1
    assert ex.chamadas[-1] == "texto dois mudou"


@pytest.mark.asyncio
async def test_editar_outra_coluna_nao_custa_nada():
    c = _Client(permuta_ativos=[_ativo("a1", "texto")])
    ex = _Extrator({})
    await _rodar(c, ex)
    c.t["permuta_ativos"][0]["proprietario_telefone"] = "11999990000"
    r = await _rodar(c, ex)
    assert r["extraidos"] == 0


@pytest.mark.asyncio
async def test_trocar_o_prompt_do_registro_refaz_uma_vez():
    c = _Client(permuta_ativos=[_ativo("a1", "texto")])
    ex = _Extrator({})
    await _rodar(c, ex, registry=_registro("prompt v1"))
    r = await _rodar(c, ex, registry=_registro("prompt v2"))
    assert r["extraidos"] == 1
    assert (await _rodar(c, ex, registry=_registro("prompt v2")))["extraidos"] == 0


@pytest.mark.asyncio
async def test_forcar_e_a_unica_forma_de_pagar_duas_vezes():
    c = _Client(permuta_ativos=[_ativo("a1", "texto")])
    ex = _Extrator({})
    await _rodar(c, ex)
    r = await _rodar(c, ex, forcar=True)
    assert r["extraidos"] == 1 and len(ex.chamadas) == 2


@pytest.mark.asyncio
async def test_texto_do_interesse_entra_na_leitura_e_na_impressao_digital():
    c = _Client(
        permuta_ativos=[_ativo("a1", "texto do ativo")],
        permuta_interesses=[{"id": "i1", "ativo_id": "a1", "org_id": ORG, "observacoes": "texto do interesse"}],
    )
    ex = _Extrator({})
    await _rodar(c, ex)
    assert "texto do ativo" in ex.chamadas[0] and "texto do interesse" in ex.chamadas[0]
    c.t["permuta_interesses"][0]["observacoes"] = "interesse mudou"
    assert (await _rodar(c, ex))["extraidos"] == 1


@pytest.mark.asyncio
async def test_limite_adia_o_resto_e_diz_quantos():
    c = _Client(permuta_ativos=[_ativo(f"a{i}", f"texto {i}") for i in range(5)])
    ex = _Extrator({})
    r = await _rodar(c, ex, limite=2)
    assert r["extraidos"] == 2 and r["adiados"] == 3
    r2 = await _rodar(c, ex, limite=10)
    assert r2["extraidos"] == 3 and r2["reaproveitados"] == 2


@pytest.mark.asyncio
async def test_texto_vazio_nao_gera_chamada():
    c = _Client(permuta_ativos=[_ativo("a1", None), _ativo("a2", "   ")])
    ex = _Extrator({})
    r = await _rodar(c, ex)
    assert not ex.chamadas and r["sem_texto"] == 2


# ── Dry run: review before the first real run, without paying twice ────────


@pytest.mark.asyncio
async def test_dry_run_devolve_a_leitura_e_nao_aplica_nada():
    frase = "aceito apto na Granja Viana até 30% de volta"
    c = _Client(permuta_ativos=[_ativo("a1", frase)])
    ex = _Extrator({frase: _leitura(tipos_aceitos=["apartamento"], percentual_max=30)})
    r = await _rodar(c, ex, dry_run=True)
    linha = c.t["permuta_ativos"][0]
    assert r["dry_run"] and r["itens"][0]["extraido"]["percentual_max"] == 30
    assert r["itens"][0]["aplicaria"] == ["tipos_aceitos", "percentual_max"]
    assert linha["percentual_max"] is None and linha["tipos_aceitos"] == []
    assert linha["criterios_origem"] == {} and linha["criterios_aplicado_sha"] is None


@pytest.mark.asyncio
async def test_rodada_real_depois_do_dry_run_aplica_sem_pagar_de_novo():
    frase = "aceito apto até 30% de volta"
    c = _Client(permuta_ativos=[_ativo("a1", frase)])
    ex = _Extrator({frase: _leitura(tipos_aceitos=["apartamento"], percentual_max=30)})
    await _rodar(c, ex, dry_run=True)
    r = await _rodar(c, ex)
    assert len(ex.chamadas) == 1, "o dry-run já pagou: aplicar é grátis"
    assert r["extraidos"] == 0 and r["aplicados"] == 1
    assert c.t["permuta_ativos"][0]["percentual_max"] == 30


# ── Origem: a broker's value is never overwritten ───────────────────────────


@pytest.mark.asyncio
async def test_valor_do_corretor_sem_marca_nao_e_sobrescrito():
    frase = "até 30% de volta"
    c = _Client(permuta_ativos=[_ativo("a1", frase, percentual_max=50)])
    ex = _Extrator({frase: _leitura(percentual_max=30)})
    r = await _rodar(c, ex)
    linha = c.t["permuta_ativos"][0]
    assert linha["percentual_max"] == 50
    assert "percentual_max" not in linha["criterios_origem"]
    assert r["itens"][0]["protegidos_corretor"] == ["percentual_max"]


@pytest.mark.asyncio
async def test_valor_marcado_corretor_nao_e_sobrescrito_nem_apos_forcar():
    frase = "até 30% de volta"
    c = _Client(permuta_ativos=[_ativo("a1", frase, percentual_max=50, criterios_origem={"percentual_max": "corretor"})])
    ex = _Extrator({frase: _leitura(percentual_max=30)})
    await _rodar(c, ex)
    await _rodar(c, ex, forcar=True)
    assert c.t["permuta_ativos"][0]["percentual_max"] == 50


@pytest.mark.asyncio
async def test_correcao_do_corretor_sobre_valor_ia_prevalece_na_proxima_leitura():
    frase = "até 30% de volta"
    c = _Client(permuta_ativos=[_ativo("a1", frase)])
    ex = _Extrator({frase: _leitura(percentual_max=30)})
    await _rodar(c, ex)
    linha = c.t["permuta_ativos"][0]
    assert linha["criterios_origem"]["percentual_max"] == "ia"
    # The broker corrects it: the value changes and the mark becomes 'corretor'.
    linha["percentual_max"] = 40
    linha["criterios_origem"] = {"percentual_max": "corretor"}
    await _rodar(c, ex, forcar=True)
    assert linha["percentual_max"] == 40 and linha["criterios_origem"]["percentual_max"] == "corretor"


# ── Confidence threshold ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_campo_abaixo_do_limiar_nao_e_aplicado_e_marca_a_qualificar():
    frase = "talvez 30% mas depende"
    resposta = {"percentual_max": 30, "tipos_aceitos": ["apartamento"],
                "confianca": {"percentual_max": 0.4, "tipos_aceitos": 0.95}}
    c = _Client(permuta_ativos=[_ativo("a1", frase)])
    r = await _rodar(c, _Extrator({frase: resposta}))
    linha = c.t["permuta_ativos"][0]
    assert linha["percentual_max"] is None
    assert linha["tipos_aceitos"] == ["apartamento"]
    assert linha["criterios_a_qualificar"] is True
    assert r["itens"][0]["ignorados_baixa_confianca"] == ["percentual_max"]


@pytest.mark.asyncio
async def test_campo_sem_confianca_declarada_nao_e_aplicado():
    frase = "30%"
    c = _Client(permuta_ativos=[_ativo("a1", frase)])
    await _rodar(c, _Extrator({frase: {"percentual_max": 30, "confianca": {}}}))
    assert c.t["permuta_ativos"][0]["percentual_max"] is None


# ── Text changes: a result of old text is not kept ──────────────────────────


@pytest.mark.asyncio
async def test_valor_ia_que_o_texto_novo_nao_diz_mais_e_limpo():
    c = _Client(permuta_ativos=[_ativo("a1", "apto até 30%")])
    ex = _Extrator({
        "apto até 30%": _leitura(tipos_aceitos=["apartamento"], percentual_max=30),
        "apto": _leitura(tipos_aceitos=["apartamento"]),
    })
    await _rodar(c, ex)
    c.t["permuta_ativos"][0]["observacoes"] = "apto"
    r = await _rodar(c, ex)
    linha = c.t["permuta_ativos"][0]
    assert linha["percentual_max"] is None and "percentual_max" not in linha["criterios_origem"]
    assert linha["tipos_aceitos"] == ["apartamento"]
    assert r["extraidos"] == 1


@pytest.mark.asyncio
async def test_texto_que_sumiu_limpa_o_que_a_ia_tinha_escrito():
    c = _Client(permuta_ativos=[_ativo("a1", "apto até 30%")])
    ex = _Extrator({"apto até 30%": _leitura(tipos_aceitos=["apartamento"], percentual_max=30)})
    await _rodar(c, ex)
    c.t["permuta_ativos"][0]["observacoes"] = None
    r = await _rodar(c, ex)
    linha = c.t["permuta_ativos"][0]
    assert linha["percentual_max"] is None and linha["tipos_aceitos"] == []
    assert linha["criterios_ia"] is None and linha["criterios_texto_sha"] is None
    assert r["limpos"] == 1 and len(ex.chamadas) == 1


# ── The model's reply is data ───────────────────────────────────────────────


@pytest.mark.asyncio
@pytest.mark.parametrize("resposta", [
    "isto não é JSON",
    {"percentual_max": 140, "confianca": {"percentual_max": 0.9}},
    {"campo_inventado": 1, "confianca": {}},
    {"percentual_max": 30, "confianca": {"percentual_max": 7}},
])
async def test_resposta_invalida_nao_aplica_nada_e_nao_e_repetida(resposta):
    frase = "texto"
    c = _Client(permuta_ativos=[_ativo("a1", frase)])
    ex = _Extrator({frase: resposta})
    r = await _rodar(c, ex)
    linha = c.t["permuta_ativos"][0]
    assert r["invalidos"] == 1 and linha["percentual_max"] is None
    assert linha["criterios_texto_sha"], "paga uma vez; só um texto novo (ou forcar) refaz"
    assert (await _rodar(c, ex))["extraidos"] == 0


def test_resposta_com_cerca_de_codigo_e_aceita():
    r = crit.parse_extracao('```json\n{"percentual_max": 30, "confianca": {"percentual_max": 0.9}}\n```')
    assert r.percentual_max == 30


@pytest.mark.asyncio
async def test_extrair_antes_de_gerar_reporta_a_falha_sem_derrubar():
    class _Quebrado:
        def schema(self, _n): raise RuntimeError("sem banco")

    r = await crit.extrair_antes_de_gerar(_Quebrado(), ORG)
    assert "erro" in r and "RuntimeError" in r["erro"]
