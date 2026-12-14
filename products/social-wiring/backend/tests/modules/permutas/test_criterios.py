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
    """Counts the paid calls; replies per sentence like a correct reading would.

    A reply with no `evidencia` quotes the whole sentence for every field it fills
    (a correct reading always has a quote); the quote rule itself is tested on
    :func:`crit.aplicar` below with real partial quotes.
    """

    def __init__(self, respostas: dict[str, object]):
        self.respostas, self.chamadas = respostas, []

    async def __call__(self, texto: str, contexto: str) -> str:
        self.chamadas.append(texto)
        r = self.respostas.get(texto, {"confianca": {}})
        if isinstance(r, dict) and "evidencia" not in r:
            r = {**r, "evidencia": {k: texto for k in r.get("confianca", {}) if k in crit.COLUNA}}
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
        "outras_exigencias": None, "criterios_origem": {}, "criterios_confianca": {}, "criterios_ia": None,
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


# ── Schema v2: no quote, no value; booleans only when explicit ──────────────
# Invented sentences (never an owner's real text).


def _ler(resposta: dict) -> crit.CriteriosExtraidos:
    return crit.parse_extracao(json.dumps(resposta))


def test_v2_parse_aceita_evidencia_texto_ou_lista_e_outras_exigencias():
    r = _ler({
        "regioes": ["cotia", "Vila Exemplo"], "outras_exigencias": "terreno de 800m2",
        "confianca": {"regioes": 0.9, "outras_exigencias": 0.9},
        "evidencia": {"regioes": ["Cotia", "Vila Exemplo"], "outras_exigencias": "terreno de 800m2"},
    })
    assert r.evidencia["regioes"] == ["Cotia", "Vila Exemplo"] and r.outras_exigencias == "terreno de 800m2"


@pytest.mark.parametrize("resposta", [
    {"percentual_max": 30, "confianca": {"percentual_max": 0.9}, "evidencia": {"campo_inventado": "x"}},
    {"percentual_max": 30, "confianca": {"campo_inventado": 0.9}},
    {"percentual_max": 30, "confianca": {"percentual_max": 0.9}, "evidencia": {"percentual_max": 30}},
])
def test_v2_parse_recusa_evidencia_ou_confianca_fora_do_schema(resposta):
    with pytest.raises(crit.ExtracaoInvalida):
        _ler(resposta)


def test_campo_cuja_citacao_nao_esta_no_texto_e_descartado():
    texto = "Aceito apartamento de menor valor, até 40% do valor."
    leitura = _ler({
        "tipos_aceitos": ["apartamento"], "percentual_max": 40, "aceita_pagar_diferenca": False,
        "confianca": {"tipos_aceitos": 0.95, "percentual_max": 0.95, "aceita_pagar_diferenca": 0.95},
        "evidencia": {"tipos_aceitos": "apartamento", "percentual_max": "até 40% do valor",
                      "aceita_pagar_diferenca": "não pago a diferença"},
    })
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto)
    assert r["aplicados"] == ["tipos_aceitos", "percentual_max"]
    assert r["ignorados_sem_evidencia"] == ["aceita_pagar_diferenca"]
    assert "aceita_completar_diferenca" not in r["payload"]
    assert r["a_qualificar"] is False, "uma invenção não é dúvida do corretor"


def test_campo_sem_citacao_nenhuma_e_descartado():
    texto = "Aceito casa em Cotia"
    leitura = _ler({"tipos_aceitos": ["casa"], "regioes": ["cotia"],
                    "confianca": {"tipos_aceitos": 0.95, "regioes": 0.95}, "evidencia": {"tipos_aceitos": "casa"}})
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto)
    assert r["aplicados"] == ["tipos_aceitos"] and r["ignorados_sem_evidencia"] == ["regioes"]


def test_lista_de_citacoes_exige_todas_no_texto():
    texto = "Apto em Cotia ou Barueri"
    leitura = _ler({"regioes": ["cotia", "alphaville"], "confianca": {"regioes": 0.95},
                    "evidencia": {"regioes": ["Cotia", "Alphaville"]}})
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto)
    assert r["ignorados_sem_evidencia"] == ["regioes"]


def test_citacao_compara_sem_caixa_acento_nem_espacos():
    texto = "ACEITO  Imóvel na\nPlanta em Jandira"
    leitura = _ler({"aceita_planta": True, "confianca": {"aceita_planta": 0.95},
                    "evidencia": {"aceita_planta": "imovel na planta"}})
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto)
    assert r["aplicados"] == ["aceita_planta"] and r["payload"]["aceita_planta"] is True


def test_citacao_de_campo_ia_antigo_que_nao_vale_mais_limpa_o_valor():
    texto = "Aceito apto"
    ativo = _ativo("a1", texto, aceita_planta=True, criterios_origem={"aceita_planta": "ia"},
                   criterios_confianca={"aceita_planta": 0.95})
    leitura = _ler({"aceita_planta": True, "confianca": {"aceita_planta": 0.95},
                    "evidencia": {"aceita_planta": "na planta"}})
    r = crit.aplicar(ativo, leitura, texto=texto)
    assert r["limpos"] == ["aceita_planta"] and r["payload"]["aceita_planta"] is None


@pytest.mark.parametrize("campo, coluna, valor", [
    ("aceita_pagar_diferenca", "aceita_completar_diferenca", True),
    ("condominio_fechado", "condominio_fechado", True),
    ("aceita_planta", "aceita_planta", False),
])
def test_booleano_abaixo_de_0_9_nao_e_aplicado(campo, coluna, valor):
    texto = "frase inventada de teste"
    leitura = _ler({campo: valor, "confianca": {campo: 0.85}, "evidencia": {campo: "frase inventada"}})
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto)
    assert r["ignorados_baixa_confianca"] == [campo] and coluna not in r["payload"]
    assert r["a_qualificar"] is True
    leitura9 = _ler({campo: valor, "confianca": {campo: 0.9}, "evidencia": {campo: "frase inventada"}})
    r9 = crit.aplicar(_ativo("a1", texto), leitura9, texto=texto)
    assert r9["aplicados"] == [campo] and r9["payload"][coluna] is valor


def test_campo_nao_booleano_segue_o_limiar_geral():
    texto = "uns 3 quartos"
    leitura = _ler({"quartos_min": 3, "confianca": {"quartos_min": 0.75}, "evidencia": {"quartos_min": "3 quartos"}})
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto)
    assert r["aplicados"] == ["quartos_min"]


@pytest.mark.asyncio
async def test_outras_exigencias_vira_coluna_com_origem_ia():
    frase = "Casa com terreno de no mínimo 1000m2"
    c = _Client(permuta_ativos=[_ativo("a1", frase)])
    ex = _Extrator({frase: {
        "tipos_aceitos": ["casa"], "outras_exigencias": "terreno de no mínimo 1000m2",
        "confianca": {"tipos_aceitos": 0.95, "outras_exigencias": 0.9},
        "evidencia": {"tipos_aceitos": "Casa", "outras_exigencias": "terreno de no mínimo 1000m2"},
    }})
    await _rodar(c, ex)
    linha = c.t["permuta_ativos"][0]
    assert linha["outras_exigencias"] == "terreno de no mínimo 1000m2"
    assert linha["criterios_origem"]["outras_exigencias"] == "ia"


# ── Schema v3: alternatives fold, places canonicalised, prompt rules pinned ─
# Invented sentences (never an owner's real text). One test per error pattern
# the 2026-12-14 dry runs found.

_GAZ = [
    {"chave": "cotia", "nome": "Cotia", "aliases": ["cotia"]},
    {"chave": "raposo_km_10_20", "nome": "Rodovia Exemplo km 10 a 20", "aliases": ["rodovia exemplo"]},
    {"chave": "vale_verde", "nome": "Vale Verde", "aliases": ["vale verde", "v. verde"]},
]


def test_alternativas_nao_vazam_condicao_de_uma_opcao_para_outra():
    texto = "Casa em condomínio em Cotia até 40%, ou apartamento no Centro Novo até 70%"
    leitura = _ler({
        "alternativas": [
            {"tipos_aceitos": ["casa em condominio"], "regioes": ["cotia"], "condominio_fechado": True,
             "percentual_max": 40,
             "confianca": {"tipos_aceitos": 0.95, "regioes": 0.95, "condominio_fechado": 0.95, "percentual_max": 0.95},
             "evidencia": {"tipos_aceitos": "Casa em condomínio", "regioes": "Cotia",
                           "condominio_fechado": "Casa em condomínio", "percentual_max": "até 40%"}},
            {"tipos_aceitos": ["apartamento"], "regioes": ["Centro Novo"], "percentual_max": 70,
             "confianca": {"tipos_aceitos": 0.95, "regioes": 0.95, "percentual_max": 0.95},
             "evidencia": {"tipos_aceitos": "apartamento", "regioes": "Centro Novo", "percentual_max": "até 70%"}},
        ],
    })
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto, regioes=_GAZ)
    p = r["payload"]
    assert p["tipos_aceitos"] == ["casa em condominio", "apartamento"]
    assert p["regiao_preferida"] == ["cotia", "Centro Novo"]
    assert p["percentual_max"] == 70, "o teto vale para alguma opção: o maior"
    assert "condominio_fechado" not in p, "condição de uma opção só não vale para todas"


def test_alternativas_herdam_o_comum_e_piso_so_quando_todas_dizem():
    leitura = crit.achatar(_ler({
        "valor_max_permuta": 900000, "confianca": {"valor_max_permuta": 0.95},
        "evidencia": {"valor_max_permuta": "até 900 mil"},
        "alternativas": [
            {"quartos_min": 3, "confianca": {"quartos_min": 0.95}, "evidencia": {"quartos_min": "3 quartos"}},
            {"tipos_aceitos": ["terreno"], "confianca": {"tipos_aceitos": 0.9}, "evidencia": {"tipos_aceitos": "terreno"}},
        ],
    }))
    assert leitura.valor_max_permuta == 900000 and leitura.quartos_min is None
    assert leitura.tipos_aceitos == ["terreno"] and leitura.alternativas == []


def test_alternativa_com_citacao_inventada_cai_na_checagem_de_evidencia():
    texto = "Apto em Cotia ou casa"
    leitura = _ler({"alternativas": [
        {"tipos_aceitos": ["apartamento"], "confianca": {"tipos_aceitos": 0.95}, "evidencia": {"tipos_aceitos": "Apto"}},
        {"tipos_aceitos": ["casa"], "aceita_planta": True,
         "confianca": {"tipos_aceitos": 0.95, "aceita_planta": 0.95},
         "evidencia": {"tipos_aceitos": "casa", "aceita_planta": "na planta"}},
    ]})
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto)
    assert r["payload"]["tipos_aceitos"] == ["apartamento", "casa"]
    assert "aceita_planta" not in r["aplicados"]


@pytest.mark.parametrize("entrada, esperado", [
    ("Vale Verde", "vale_verde"),             # gazetteer name -> key
    ("v. verde", "vale_verde"),               # gazetteer alias -> key
    ("Rodovia Exemplo km 10 a 20", "raposo_km_10_20"),
    ("cotia", "cotia"),                       # already a key
    ("SP", "São Paulo"),                      # abbreviated city spelled out
    ("S. Paulo", "São Paulo"),
    ("Bairro Inventado", "Bairro Inventado"),  # unknown place kept as written
    ("Condomínio SP7", "Condomínio SP7"),     # letters + digits is a name, not "SP"
    ("SP7", "SP7"),
])
def test_regiao_canonizada_contra_o_catalogo(entrada, esperado):
    assert crit.canonizar_regioes([entrada], _GAZ) == [esperado]


def test_regioes_canonizadas_sem_duplicar():
    assert crit.canonizar_regioes(["Vale Verde", "vale_verde", "SP", "São Paulo"], _GAZ) == ["vale_verde", "São Paulo"]


def test_aplicar_grava_a_chave_mesmo_quando_o_modelo_escreve_o_nome():
    texto = "Aceito casa no Vale Verde ou em S P"
    leitura = _ler({"regioes": ["Vale Verde", "S P"], "confianca": {"regioes": 0.9},
                    "evidencia": {"regioes": ["Vale Verde", "S P"]}})
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto, regioes=_GAZ)
    assert r["payload"]["regiao_preferida"] == ["vale_verde", "São Paulo"]


def test_resposta_v3_com_alternativa_aninhada_e_recusada():
    with pytest.raises(crit.ExtracaoInvalida):
        _ler({"alternativas": [{"alternativas": [], "confianca": {}}]})


def _prompt_semeado() -> str:
    from pathlib import Path

    from noctusai_lib.testing.migrations import migration_sql

    core = Path(__file__).resolve().parents[5] / "core"
    return migration_sql(core, "seed_permutas_extrair_criterios").split("$prompt$")[1]


@pytest.mark.parametrize("regra", [
    "JA TEM ou entrega",                      # own property is never an accepted type
    '"SP", "S P", "S. Paulo" => "Sao Paulo"',  # abbreviated city
    '"30% ou 40%" => 40 com 0.9',            # stated numbers are explicit
    "condominio citado pelo nome",            # named condominio
    '"de A ate B"',                           # a range of places lists both ends
    "- alternativas:",                        # options with different conditions
    "PROPRIO DONO paga",                      # who pays the difference
    # round 2 (v3-r2):
    "sem esse verbo, o imovel citado e o que ele aceita",  # bare "<tipo> em <lugar>" is accepted
    '"Casa de 3 dormitorios"',                # bare type + feature is accepted
    '"residencia", "sobrado" => "casa"',     # house synonyms
    "cada item vai para a sua chave",         # mixed list: types vs other goods
    '"na A ate B"',                           # second end of a range after "ate"
    "nao e abreviacao: copie como esta",      # names with digits are not abbreviations
    "0.9 mesmo fora do catalogo",            # a named place is explicit
    "nunca dois textos soltos sem lista",     # several quotes go in a JSON list
    "Cada trecho e CONTIGUO",                 # a quote is never stitched together
])
def test_prompt_semeado_carrega_cada_regra_dos_erros_medidos(regra):
    assert regra in _prompt_semeado()


def test_frase_curta_tipo_e_lugar_inventada_aplica_tipo_lugar_e_quartos():
    texto = "Sobrado de 3 dorms na Vila Exemplo"
    leitura = _ler({"tipos_aceitos": ["casa"], "regioes": ["Vila Exemplo"], "quartos_min": 3,
                    "confianca": {"tipos_aceitos": 0.9, "regioes": 0.9, "quartos_min": 0.95},
                    "evidencia": {"tipos_aceitos": "Sobrado", "regioes": "Vila Exemplo", "quartos_min": "3 dorms"}})
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto, regioes=_GAZ)
    assert r["payload"]["tipos_aceitos"] == ["casa"]
    assert r["payload"]["regiao_preferida"] == ["Vila Exemplo"]
    assert r["payload"]["quartos_min"] == 3


def test_trecho_costurado_de_partes_diferentes_nao_e_evidencia():
    texto = "Aceita imovel ate 900 mil em condominio fechado"
    leitura = _ler({"condominio_fechado": True, "confianca": {"condominio_fechado": 0.95},
                    "evidencia": {"condominio_fechado": "imovel em condominio"}})
    r = crit.aplicar(_ativo("a1", texto), leitura, texto=texto, regioes=_GAZ)
    assert "condominio_fechado" not in r["payload"]
    assert r["ignorados_sem_evidencia"] == ["condominio_fechado"]


def test_evidencia_como_dois_textos_soltos_e_resposta_invalida():
    bruto = '{"regioes": ["Bairro X"], "confianca": {"regioes": 0.9}, "evidencia": {"regioes": "Bairro", "X"}}'
    with pytest.raises(crit.ExtracaoInvalida):
        crit.parse_extracao(bruto)
