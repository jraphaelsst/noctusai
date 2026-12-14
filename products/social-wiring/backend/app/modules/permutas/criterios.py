"""Reads the owner's free text into structured swap criteria, once per distinct text.

Owner (2026-12-11): the sentence an owner wrote ("aceito apto na Granja Viana até
30% de volta") is worth more than the profile data, and the scorer used to see
only structured fields. This module turns the text into the structured columns
the scorer reads, and records where each value came from.

THE TWO HARD RULES
──────────────────
1. 🔴 PAID COMPUTE NEVER REPEATS — enforced here, not remembered. The input is
   fingerprinted (`noctusai_lib.primitives.input_fingerprint.plan_work`) over
   (text, vendor, model, schema version + sha of the registry prompt). The raw
   extraction is stored with that fingerprint (`criterios_ia`). A row whose
   fingerprint is current is skipped: zero provider calls. APPLYING an extraction
   to the columns is free and separate (`criterios_aplicado_sha`), so a dry-run
   (which stores the raw extraction and applies nothing) is never paid for twice
   when the real run follows. `forcar=True` is the only override.
2. 🔴 A HUMAN VALUE IS NEVER OVERWRITTEN. Each applied field is marked in
   `criterios_origem` ('ia'); a filled field with no 'ia' mark is a broker's
   ('corretor') and is left alone. A field below `CONFIANCA_MINIMA` is NOT applied
   and flags the ativo `criterios_a_qualificar`. A field the AI wrote earlier and
   a re-read no longer finds is cleared (a result of old text is not kept).
3. 🔴 NO QUOTE, NO VALUE (schema v2, after the 2026-12-14 dry run on real texts,
   where the model filled fields the text never said at 0.85-0.95 confidence).
   Every filled field carries an `evidencia` quote; :func:`aplicar` drops a field
   whose quote is not in the owner's text (case, accents and spacing folded).
   Booleans need :data:`CONFIANCA_MINIMA_BOOLEANO`: they were the invented ones.
4. ALTERNATIVES NEVER LEAK INTO EACH OTHER (schema v3). A text offering options
   with different conditions comes back as `alternativas`; :func:`achatar` folds
   them into the flat columns keeping only what holds for EVERY option (types and
   places are unioned, a ceiling is the largest, a boolean survives only when all
   options agree). Places are canonicalised server-side against the org gazetteer
   (:func:`canonizar_regioes`): a gazetteer name or alias becomes its key.

The model's output is DATA: strict parse, schema `extra=forbid`, nothing the
server knows (ids, org) comes from it. The prompt is the registry row
`permutas.extrair_criterios` (core migration 135), never code.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Optional, Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from noctusai_lib.domain.real_estate.permuta import resolver_lugares
from noctusai_lib.integrations.llm import attribution
from noctusai_lib.integrations.prompt_registry import chamar_ia, prompt_e_modelo
from noctusai_lib.integrations.prompt_registry.protocol import PromptRegistry
from noctusai_lib.primitives.accents import fold_accents
from noctusai_lib.primitives.input_fingerprint import Item, plan_work

logger = logging.getLogger(__name__)

SCHEMA = "social_wiring"
ATIVOS = "permuta_ativos"
CHAVE_PROMPT = "permutas.extrair_criterios"

#: Bump when the extracted shape or its application changes meaning.
SCHEMA_VERSAO = "v3"

#: Below this a field is read but NOT applied (owner decision 2026-12-11), and the
#: ativo is flagged "a qualificar".
CONFIANCA_MINIMA = 0.7

#: A yes/no field is applied only when said explicitly (dry run 2026-12-14: every
#: invented field was a boolean).
CONFIANCA_MINIMA_BOOLEANO = 0.9

#: Cap on the paid calls of one run (a first run over the whole base must be a
#: decision, not an accident). Never silently truncates: the rest is reported.
LIMITE_PADRAO = 200

#: extracted field -> the permuta_ativos column it fills.
COLUNA: dict[str, str] = {
    "tipos_aceitos": "tipos_aceitos",
    "regioes": "regiao_preferida",
    "percentual_max": "percentual_max",
    "valor_max_permuta": "faixa_preco_max",
    "aceita_pagar_diferenca": "aceita_completar_diferenca",
    "quartos_min": "quartos_min",
    "vagas_min": "vagas_min",
    "condominio_fechado": "condominio_fechado",
    "aceita_planta": "aceita_planta",
    "outros_bens": "outros_bens",
    # Limits on the received property that have no column of their own (area, land
    # size, "com renda"...): free text for the broker, never read by the scorer.
    "outras_exigencias": "outras_exigencias",
}
_LISTAS = frozenset({"tipos_aceitos", "regioes"})
_BOOLEANOS = frozenset({"aceita_pagar_diferenca", "condominio_fechado", "aceita_planta"})

#: How alternatives fold into one flat set (see :func:`achatar`).
_TETOS = frozenset({"percentual_max", "valor_max_permuta"})
_PISOS = frozenset({"quartos_min", "vagas_min"})
_TEXTOS = frozenset({"outros_bens", "outras_exigencias"})

#: Spellings of the city of Sao Paulo an owner abbreviates (folded, letters only).
#: Universal, not org data: the org gazetteer holds the places, this only spells one city.
_ABREVIACOES_LUGAR = {"sp": "São Paulo", "spaulo": "São Paulo", "sampa": "São Paulo", "saopaulo": "São Paulo"}

# NOC-REMEDIATE[permuta-criterios-alternativas]: the extraction now reads alternatives and the
# flat columns keep only what holds for every option (achatar), so no condition leaks across
# options -- but the scorer still sees ONE criteria set, so "100% in A or 50% in B" scores as
# "up to 100% in A or B". Per-option scoring needs one scorer interest per alternative (seed
# permuta scorer + adapter._interesse_estruturado). -- 2026-12-14

COLUNAS_LIDAS = (
    "id,org_id,status,observacoes,"
    + ",".join(sorted(set(COLUNA.values())))
    + ",criterios_origem,criterios_confianca,criterios_ia,criterios_texto_sha,"
    "criterios_aplicado_sha,criterios_escopo,criterios_extraidos_em,criterios_a_qualificar"
)

Extrator = Callable[[str, str], Awaitable[str]]  # (texto do dono, contexto) -> JSON bruto


class AlternativaCriterios(BaseModel):
    """One option the owner accepts. Anything else is a refusal, not a guess."""

    model_config = ConfigDict(extra="forbid")

    tipos_aceitos: list[str] = Field(default_factory=list)
    regioes: list[str] = Field(default_factory=list)
    percentual_max: Optional[int] = Field(default=None, ge=0, le=100)
    valor_max_permuta: Optional[float] = Field(default=None, ge=0)
    aceita_pagar_diferenca: Optional[bool] = None
    quartos_min: Optional[int] = Field(default=None, ge=0, le=50)
    vagas_min: Optional[int] = Field(default=None, ge=0, le=50)
    condominio_fechado: Optional[bool] = None
    aceita_planta: Optional[bool] = None
    outros_bens: Optional[str] = Field(default=None, max_length=500)
    outras_exigencias: Optional[str] = Field(default=None, max_length=500)
    confianca: dict[str, float] = Field(default_factory=dict)
    #: field -> the literal quote(s) of the owner's text that say the value.
    evidencia: dict[str, Union[str, list[str]]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _chaves_conhecidas(self) -> "AlternativaCriterios":
        for nome, mapa in (("confianca", self.confianca), ("evidencia", self.evidencia)):
            estranhas = set(mapa) - set(COLUNA)
            if estranhas:
                raise ValueError(f"{nome} com chave desconhecida: {sorted(estranhas)}")
        return self


class CriteriosExtraidos(AlternativaCriterios):
    """The model's whole reading: the common criteria plus, when the text offers
    options with different conditions, one :class:`AlternativaCriterios` each."""

    alternativas: list[AlternativaCriterios] = Field(default_factory=list, max_length=6)


def _campos(a: AlternativaCriterios) -> dict[str, Any]:
    return {c: v for c, v in a.model_dump(mode="json").items() if c in COLUNA and not _vazio(v)}


def _citacoes(*brutos: Any) -> list[str]:
    saida: list[str] = []
    for b in brutos:
        for t in ([b] if isinstance(b, str) else list(b or [])):
            if t and t not in saida:
                saida.append(t)
    return saida


def achatar(extraido: CriteriosExtraidos) -> CriteriosExtraidos:
    """Fold the alternatives into ONE flat set that is true of every option. Pure.

    Each option inherits the common (top-level) fields. Then: types and places are
    unioned; a ceiling (percentual / valor) is the largest, and only when every
    option states one; a floor (quartos / vagas) is the smallest, only when every
    option states one; a yes/no survives only when every option says the same;
    free text is joined. Confidence is the lowest across the options that set the
    field; every option's quotes are kept (each must still be in the text).
    No alternatives = the reading unchanged.
    """
    if not extraido.alternativas:
        return extraido
    comum = _campos(extraido)
    opcoes = [{**comum, **_campos(a)} for a in extraido.alternativas]
    fontes = [extraido, *extraido.alternativas]
    saida: dict[str, Any] = {}
    for campo in COLUNA:
        valores = [o.get(campo) for o in opcoes]
        presentes = [v for v in valores if not _vazio(v)]
        if not presentes:
            continue
        if campo in _LISTAS:
            unidos: list[str] = []
            for v in presentes:
                unidos += [x for x in v if x not in unidos]
            valor: Any = unidos
        elif campo in _TEXTOS:
            valor = "; ".join(dict.fromkeys(presentes))
        elif len(presentes) < len(opcoes):
            continue  # an option without the limit has no limit: nothing holds for all
        elif campo in _TETOS:
            valor = max(presentes)
        elif campo in _PISOS:
            valor = min(presentes)
        elif campo in _BOOLEANOS:
            if len(set(presentes)) != 1:
                continue
            valor = presentes[0]
        else:  # pragma: no cover -- every COLUNA field is classified above
            raise AssertionError(campo)
        confs = [float(f.confianca[campo]) for f in fontes if campo in f.confianca]
        saida[campo] = valor
        saida.setdefault("confianca", {})[campo] = min(confs) if confs else 0.0
        saida.setdefault("evidencia", {})[campo] = _citacoes(*(f.evidencia.get(campo) for f in fontes))
    return CriteriosExtraidos.model_validate(saida)


def canonizar_regioes(entradas: list[str], regioes: list[dict]) -> list[str]:
    """Places as the scorer keys them: a gazetteer key/name/alias -> its key, an abbreviated
    city spelled out, anything else kept as written. Pure; order kept, duplicates dropped."""
    chaves = {str(r.get("chave")) for r in regioes or () if r.get("chave")}
    saida: list[str] = []
    for bruto in entradas or ():
        texto = (bruto or "").strip()
        texto = _ABREVIACOES_LUGAR.get(re.sub(r"[^a-z0-9]", "", _normalizar(texto)), texto)
        achado = resolver_lugares([texto], regioes) if regioes else []
        if achado and achado[0].get("chave") in chaves:
            texto = achado[0]["chave"]
        if texto and texto not in saida:
            saida.append(texto)
    return saida


class ExtracaoInvalida(ValueError):
    """The model's reply is not the schema. Stored as 'nothing extracted', never retried for free."""


def parse_extracao(bruto: str) -> CriteriosExtraidos:
    """Strict parse of the model's reply. Raises :class:`ExtracaoInvalida`."""
    texto = (bruto or "").strip()
    texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto, flags=re.IGNORECASE).strip()
    try:
        dados = json.loads(texto)
        extraido = CriteriosExtraidos.model_validate(dados)
    except (json.JSONDecodeError, ValidationError, TypeError) as exc:
        raise ExtracaoInvalida(f"{type(exc).__name__}: {str(exc)[:160]}") from exc
    # A confidence outside 0..1 is a misread, not a number to clamp.
    if any(not (0.0 <= v <= 1.0) for v in extraido.confianca.values()):
        raise ExtracaoInvalida("confianca fora de 0..1")
    return extraido


def _vazio(valor: Any) -> bool:
    return valor is None or valor == [] or valor == ""


def _normalizar(texto: str) -> str:
    """Case, accents and spacing folded: the quote check must not fail on how the model typed it."""
    return " ".join(fold_accents(texto).casefold().split())


def tem_evidencia(extraido: CriteriosExtraidos, campo: str, texto: str) -> bool:
    """True when every quote the model gave for ``campo`` is in ``texto`` (and there is at least one)."""
    bruto = extraido.evidencia.get(campo)
    trechos = [bruto] if isinstance(bruto, str) else list(bruto or [])
    alvo = _normalizar(texto)
    trechos = [_normalizar(t) for t in trechos]
    return bool(trechos) and all(t and t in alvo for t in trechos)


def texto_do_dono(ativo: dict, interesses: list[dict]) -> str:
    """The owner's words for one ativo: the intent's prose, then each interest's.

    Interests are taken in id order (PostgREST gives no order guarantee, and the
    text — hence its fingerprint — must not change when the database returns them
    shuffled). Identical sentences are not repeated.
    """
    partes: list[str] = []
    for bruto in [ativo.get("observacoes"), *[i.get("observacoes") for i in sorted(interesses, key=lambda r: str(r.get("id")))]]:
        t = (bruto or "").strip()
        if t and t not in partes:
            partes.append(t)
    return "\n---\n".join(partes)


def aplicar(
    ativo: dict, extraido: CriteriosExtraidos, *, texto: str, regioes: Optional[list[dict]] = None,
    minimo: float = CONFIANCA_MINIMA, minimo_booleano: float = CONFIANCA_MINIMA_BOOLEANO,
) -> dict:
    """Pure: what to write to the ativo for this extraction of ``texto``.

    Alternatives are folded first (:func:`achatar`); places are canonicalised
    against ``regioes`` (the org gazetteer) after the quote check.

    Returns ``{"payload", "aplicados", "ignorados_baixa_confianca",
    "ignorados_sem_evidencia", "protegidos_corretor", "limpos", "a_qualificar"}``.
    ``payload`` holds only column changes + the origem/confianca/qualificar
    bookkeeping; nothing for a field a human owns. A field whose quote is not in
    ``texto`` is treated as not read (an invention is not a doubt: it does not flag
    the ativo "a qualificar").
    """
    origem = dict(ativo.get("criterios_origem") or {})
    confianca = dict(ativo.get("criterios_confianca") or {})
    payload: dict[str, Any] = {}
    aplicados: list[str] = []
    baixa: list[str] = []
    protegidos: list[str] = []
    limpos: list[str] = []
    sem_evidencia: list[str] = []

    extraido = achatar(extraido)
    dados = extraido.model_dump(mode="json")
    dados["regioes"] = canonizar_regioes(dados.get("regioes") or [], regioes or [])
    for campo, coluna in COLUNA.items():
        valor = dados.get(campo)
        atual = ativo.get(coluna)
        humano = not _vazio(atual) and origem.get(coluna) != "ia"
        if not _vazio(valor) and not tem_evidencia(extraido, campo, texto):
            sem_evidencia.append(campo)
            valor = None
        if _vazio(valor):
            # The AI's earlier value for text that no longer says it: not kept.
            if origem.get(coluna) == "ia" and not _vazio(atual):
                payload[coluna] = [] if campo in _LISTAS else None
                origem.pop(coluna, None)
                confianca.pop(coluna, None)
                limpos.append(campo)
            continue
        if humano:
            protegidos.append(campo)
            continue
        c = float(extraido.confianca.get(campo, 0.0))
        if c < (minimo_booleano if campo in _BOOLEANOS else minimo):
            baixa.append(campo)
            continue
        payload[coluna] = valor
        origem[coluna] = "ia"
        confianca[coluna] = round(c, 3)
        aplicados.append(campo)

    payload["criterios_origem"] = origem
    payload["criterios_confianca"] = confianca
    payload["criterios_a_qualificar"] = bool(baixa)
    return {
        "payload": payload,
        "aplicados": aplicados,
        "ignorados_baixa_confianca": baixa,
        "ignorados_sem_evidencia": sem_evidencia,
        "protegidos_corretor": protegidos,
        "limpos": limpos,
        "a_qualificar": bool(baixa),
    }


def _sha_prompt(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]


def _contexto(regioes: list[dict]) -> str:
    return json.dumps(
        {"lugares_conhecidos": [{"chave": r["chave"], "nome": r.get("nome")} for r in regioes]},
        ensure_ascii=False,
    )


async def _extrator_registro(
    texto: str, contexto: str, *, org_id: str, registry: Optional[PromptRegistry], chat: Optional[Callable] = None,
) -> str:
    extra: dict[str, Any] = {"chat": chat} if chat is not None else {}
    mensagem = f"{contexto}\n\ntexto_do_dono:\n{texto}"
    with attribution.llm_usage_context(product="social_wiring", feature="permutas.criterios", org_id=org_id):
        r = await chamar_ia(
            CHAVE_PROMPT, [{"role": "user", "content": mensagem}], org_id=org_id, registry=registry,
            temperature=0, cache=False, purpose="extract", **extra,
        )
    return r.texto


def _carregar_regioes(client: Any, org_id: str) -> list[dict]:
    from app.modules.permutas import adapter

    return adapter.listar_regioes(client, org_id)


async def extrair_criterios(
    client: Any,
    org_id: UUID,
    *,
    ativo_ids: Optional[list[UUID]] = None,
    forcar: bool = False,
    dry_run: bool = False,
    limite: int = LIMITE_PADRAO,
    registry: Optional[PromptRegistry] = None,
    chat: Optional[Callable] = None,
    extrator: Optional[Extrator] = None,
) -> dict:
    """Extract (paid, once per distinct text) and apply (free) the owner's criteria.

    `dry_run`: calls the model for the rows that need it, stores the raw reading,
    applies NOTHING, and returns every row's reading for review. `registry` /
    `chat` / `extrator` are DI seams (tests pass them; production passes none).
    Returns counts (`extraidos` = paid calls, `reaproveitados` = fingerprint hits)
    and per-row `itens`.
    """
    org = str(org_id)
    q = client.schema(SCHEMA).table(ATIVOS).select(COLUNAS_LIDAS).eq("org_id", org).eq("status", "ativo")
    if ativo_ids:
        q = q.in_("id", [str(i) for i in ativo_ids])
    linhas = (q.execute()).data or []
    interesses_rows = (
        client.schema(SCHEMA).table("permuta_interesses").select("id,ativo_id,observacoes").eq("org_id", org).execute()
    ).data or []
    por_ativo: dict[str, list[dict]] = {}
    for r in interesses_rows:
        por_ativo.setdefault(str(r["ativo_id"]), []).append(r)

    prompt, modelo, vendor = prompt_e_modelo(CHAVE_PROMPT, registry=registry)
    escopo = (vendor, modelo, f"{SCHEMA_VERSAO}:{_sha_prompt(prompt)}")
    regioes = _carregar_regioes(client, org)
    contexto = _contexto(regioes)
    if extrator is None:
        async def extrator(texto: str, ctx: str) -> str:  # noqa: F811 -- the production seam
            return await _extrator_registro(texto, ctx, org_id=org, registry=registry, chat=chat)

    textos: dict[str, str] = {}
    itens_plano: list[Item] = []
    for linha in linhas:
        aid = str(linha["id"])
        textos[aid] = texto_do_dono(linha, por_ativo.get(aid, []))
        guardado = tuple((linha.get("criterios_escopo") or "").split("|")) if linha.get("criterios_escopo") else ()
        itens_plano.append(Item(
            chave=aid, texto=textos[aid], sha_guardado=linha.get("criterios_texto_sha"),
            escopo_guardado=guardado, tem_resultado=linha.get("criterios_ia") is not None,
        ))
    plano = plan_work(itens_plano, escopo=escopo, forcar=forcar)
    por_id = {str(l["id"]): l for l in linhas}
    agora = datetime.now(timezone.utc).isoformat()
    escopo_txt = "|".join(escopo)

    itens: list[dict] = []
    extraidos = invalidos = 0
    adiados = max(0, len(plano.todo) - limite)

    # 1. The paid step: only what the fingerprint says is new, capped.
    for t in plano.todo[:limite]:
        linha = por_id[str(t.chave)]
        try:
            bruto = await extrator(t.texto, contexto)
            leitura = parse_extracao(bruto)
            ia = {"extraido": leitura.model_dump(mode="json"), "confianca": leitura.confianca}
        except ExtracaoInvalida as exc:
            logger.warning("permutas.criterios: leitura inválida ativo=%s (%s)", t.chave, exc)
            invalidos += 1
            # Stored as "read, nothing found": the call was paid for, so the
            # fingerprint is recorded and it is not retried until the text changes.
            ia = {"extraido": CriteriosExtraidos().model_dump(mode="json"), "confianca": {}, "invalido": str(exc)}
        extraidos += 1
        linha.update(criterios_ia=ia, criterios_texto_sha=t.sha, criterios_escopo=escopo_txt, criterios_extraidos_em=agora)
        (
            client.schema(SCHEMA).table(ATIVOS)
            .update({
                "criterios_ia": ia, "criterios_texto_sha": t.sha,
                "criterios_escopo": escopo_txt, "criterios_extraidos_em": agora,
            })
            .eq("org_id", org).eq("id", str(t.chave)).execute()
        )

    # 2. The free step: apply every stored reading that matches the current text.
    aplicados_n = 0
    for linha in linhas:
        aid = str(linha["id"])
        ia = linha.get("criterios_ia")
        sha_atual = linha.get("criterios_texto_sha")
        if ia is None or not textos[aid]:
            continue
        leitura = CriteriosExtraidos.model_validate(ia["extraido"])
        previsao = aplicar(linha, leitura, texto=textos[aid], regioes=regioes)
        item = {
            "ativo_id": aid,
            "texto": textos[aid],
            "extraido": ia["extraido"],
            "aplicaria" if dry_run else "aplicados": previsao["aplicados"],
            "ignorados_baixa_confianca": previsao["ignorados_baixa_confianca"],
            "ignorados_sem_evidencia": previsao["ignorados_sem_evidencia"],
            "protegidos_corretor": previsao["protegidos_corretor"],
            "a_qualificar": previsao["a_qualificar"],
            "pago_agora": aid in {str(t.chave) for t in plano.todo[:limite]},
        }
        itens.append(item)
        if dry_run or (linha.get("criterios_aplicado_sha") == sha_atual and not forcar):
            continue
        (
            client.schema(SCHEMA).table(ATIVOS)
            .update({**previsao["payload"], "criterios_aplicado_sha": sha_atual})
            .eq("org_id", org).eq("id", aid).execute()
        )
        aplicados_n += 1

    # 3. An ativo whose text vanished keeps no AI reading of it.
    limpos = 0
    for aid in plano.orfaos:
        if dry_run:
            continue
        (
            client.schema(SCHEMA).table(ATIVOS)
            .update({
                "criterios_ia": None, "criterios_texto_sha": None, "criterios_aplicado_sha": None,
                "criterios_escopo": None, **aplicar(por_id[str(aid)], CriteriosExtraidos(), texto="")["payload"],
            })
            .eq("org_id", org).eq("id", str(aid)).execute()
        )
        limpos += 1

    logger.info(
        "permutas.criterios org=%s dry_run=%s extraidos=%d reaproveitados=%d aplicados=%d invalidos=%d adiados=%d",
        org, dry_run, extraidos, len(plano.reaproveitados), aplicados_n, invalidos, adiados,
    )
    return {
        "dry_run": dry_run,
        "provedor": vendor,
        "modelo": modelo,
        "prompt_versao": escopo[2],
        # Paid provider calls THIS run / rows whose stored reading was current.
        "extraidos": extraidos,
        "reaproveitados": len(plano.reaproveitados),
        "aplicados": aplicados_n,
        "invalidos": invalidos,
        "sem_texto": len(plano.vazios),
        "limpos": limpos,
        # Rows that needed a paid read but were over `limite`: left for the next run.
        "adiados": adiados,
        "itens": itens,
    }


async def extrair_antes_de_gerar(client: Any, org_id: UUID, *, ativo_id: Optional[UUID] = None, **seams: Any) -> dict:
    """The gerar_matches hook: extract for pending/changed rows only, never raise.

    A missing key / registry row must not stop matching — it runs on whatever is
    already structured — but it is REPORTED (`erro`), not swallowed.
    """
    try:
        r = await extrair_criterios(client, org_id, ativo_ids=[ativo_id] if ativo_id else None, **seams)
        return {k: r[k] for k in ("extraidos", "reaproveitados", "aplicados", "invalidos", "adiados")}
    except Exception as exc:  # noqa: BLE001 -- reported in the response; matching proceeds
        logger.error("permutas.criterios: extração antes de gerar falhou org=%s: %s", org_id, exc)
        return {"erro": f"{type(exc).__name__}: {exc}"[:200]}


__all__ = [
    "CONFIANCA_MINIMA",
    "CONFIANCA_MINIMA_BOOLEANO",
    "CHAVE_PROMPT",
    "AlternativaCriterios",
    "CriteriosExtraidos",
    "achatar",
    "canonizar_regioes",
    "ExtracaoInvalida",
    "aplicar",
    "extrair_antes_de_gerar",
    "extrair_criterios",
    "parse_extracao",
    "tem_evidencia",
    "texto_do_dono",
]
