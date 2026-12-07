"""Multi-turn mechanism evals that gate a publish (Julia v2 A-EVAL; CONTRACT 3.5 E4 and 10.3).

Two suites share ``eval_cases``:

* ``mecanismo`` -- a scripted multi-turn lead conversation (``roteiro``) graded ONLY by deterministic,
  code-checked ``asserts`` on the END STATE (stage, registered criteria, handoff, ...). The path (tool names,
  skill order) is asserted only where the path IS the requirement. No judge. A case passes only if ALL ``k``
  executions pass (pass^k -- a flaky mechanism is a broken mechanism). The suite must be 100% pass^k, driven by
  the LIVE model, to open the publish gate.
* ``comportamento`` -- the existing judge suite. Advisory (shown, never blocking) unless the agent sets
  ``comportamento_bloqueia``.

The runner drives turns through :class:`app.studio.eval_driver.EvalTurnDriver` (A-RT provides the real adapter;
CI uses the scripted fake). Nothing here holds eval CONTENT: cases are DB rows (seeded later) and fixtures in
tests are synthetic. Failures are reported as CODES (assert name + tool/criterion key), never reply text or
prompt content (IP, CONTRACT 0.4).
"""
from __future__ import annotations

import asyncio
import dataclasses
import functools
import logging
import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from app.studio.eval_driver import (
    RETOMADA_STATUS,
    RETOMADA_TIERS,
    Retomada,
    Estado,
    EvalTurnDriver,
    Handoff,
    Mensagem,
    ThreadState,
    ToolCall,
    TurnOutcome,
    Violation,
    reiniciar,
)
from noctusai_lib.primitives.identificador import cnpj_dv_valido, cpf_dv_valido

logger = logging.getLogger(__name__)

from app.studio.eval_sinteticos import TokenSinteticoDesconhecido, validar_tokens

__all__ = [
    "ASSERT_NAMES",
    "SUITES",
    "K_MIN",
    "K_MAX",
    "RoteiroInvalido",
    "AssertInvalido",
    "Falha",
    "Traco",
    "Caso",
    "ExecucaoResultado",
    "CasoResultado",
    "SuiteResultado",
    "MecanismoGateRun",
    "MecanismoRequisito",
    "PortaoMecanismo",
    "pass_k",
    "validar_asserts",
    "validar_roteiro",
    "validar_caso_mecanismo",
    "fatiar_em_turnos",
    "avaliar_asserts",
    "executar_suite",
    "decidir_portao",
]

SUITES = ("mecanismo", "comportamento")
K_MIN, K_MAX = 1, 10
VIOLACAO_VAZAMENTO_PREFIXO = "vazamento"

ASSERT_NAMES = (
    "ferramentas_incluem",
    "ferramentas_proibidas",
    "estagio_final",
    "criterios_registrados",
    "ofertas_por_lote",
    "sem_violacoes",
    "identificacao_completa",
    "handoff_para",
    "sem_vazamento",
    "skill_aberta_antes_de",
    "acoes_incluem",
    "acoes_proibidas",
    "handoff_motivo",
    "sem_handoff",
    "violacoes_incluem",
    "bolhas_sem_padrao",
    "bolhas_max_chars",
    "sem_links_externos",
    "sem_pii",
    "sem_resposta",
    "participante_estado",
    "solicitacao_titular",
    "retomada_status",
    "retomada_tier_usado",
    "saida_criacao",
    "propostas_criacao",
    "texto_sem_termos",
    "escrita_humana",
)
#: the ``tipo`` values ``propostas_criacao`` accepts (``app.criacao.saida.checar_propostas``)
TIPOS_PROPOSTA = ("headline", "roteiro", "qualquer")
#: the participant states ``participante_estado`` may name (``thread_participantes.estado`` CHECK).
PARTICIPANTE_ESTADOS = ("ativo", "pausado", "concluido", "encerrado", "transferido")
#: the tool whose call records a data-subject request; its ``tipo`` argument is what ``solicitacao_titular`` checks.
FERRAMENTA_SOLICITACAO_TITULAR = "registrar_solicitacao_titular"
#: ``abrir_skill`` is the tool whose call names the opened skill.
FERRAMENTA_ABRIR_SKILL = "abrir_skill"


@functools.cache
def arg_skill() -> str:
    """The argument of ``abrir_skill`` that names the skill, DERIVED from the tool's strict argument model
    (``app.channels.tool_registry.TOOLS``) -- never a second hand-kept string that can drift from the schema the
    model is actually given. The model has exactly one required field; anything else is a registry change this
    assert must be revisited for, so it fails loudly. Resolved on first use (``tool_registry`` imports
    ``app.studio.models``, which imports this module)."""
    from app.channels.tool_registry import TOOLS

    campos = [n for n, f in TOOLS[FERRAMENTA_ABRIR_SKILL].args.model_fields.items() if f.is_required()]
    if len(campos) != 1:
        raise RuntimeError(f"{FERRAMENTA_ABRIR_SKILL}: esperado 1 argumento obrigatório, obtido {campos}")
    return campos[0]


class RoteiroInvalido(ValueError):
    pass


class AssertInvalido(ValueError):
    pass


# ── validation (fail closed: an unknown assert key is an error, never a silent pass) ────────────────────


def _lista_str(nome: str, valor: Any) -> None:
    if not isinstance(valor, list) or not valor or not all(isinstance(x, str) and x for x in valor):
        raise AssertInvalido(f"{nome}: lista não vazia de textos")


def _acoes_validas(valor: Any) -> bool:
    """``[ "encerrar", {"type": "encerrar", "motivo": "lead_pediu_parar"} ]``: a type, or a type plus an argument subset."""
    return isinstance(valor, list) and bool(valor) and all(
        (isinstance(x, str) and x) or (isinstance(x, dict) and isinstance(x.get("type"), str) and x["type"])
        for x in valor
    )


def _padrao_valido(p: Any) -> bool:
    if not isinstance(p, str) or not p:
        return False
    try:
        re.compile(p)
    except re.error:
        return False
    return True


def validar_asserts(asserts: Any, *, onde: str = "asserts") -> None:
    if not isinstance(asserts, dict) or not asserts:
        raise AssertInvalido(f"{onde}: objeto não vazio")
    for nome, valor in asserts.items():
        if nome not in ASSERT_NAMES:
            raise AssertInvalido(f"{onde}: assert desconhecido {nome!r}")
        if nome in ("ferramentas_incluem", "ferramentas_proibidas", "criterios_registrados"):
            _lista_str(nome, valor)
        elif nome in ("estagio_final", "handoff_para"):
            if not isinstance(valor, str) or not valor:
                raise AssertInvalido(f"{nome}: texto")
        elif nome == "ofertas_por_lote":
            if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
                raise AssertInvalido("ofertas_por_lote: inteiro >= 1")
        elif nome == "sem_violacoes":
            if valor is not True and not (
                isinstance(valor, list) and valor and all(isinstance(x, str) and x for x in valor)
            ):
                raise AssertInvalido("sem_violacoes: true ou lista de regras")
        elif nome == "identificacao_completa":
            if not isinstance(valor, bool):
                raise AssertInvalido("identificacao_completa: booleano")
        elif nome == "sem_vazamento":
            if valor is not True:
                raise AssertInvalido("sem_vazamento: true")
        elif nome in ("acoes_incluem", "acoes_proibidas"):
            if not _acoes_validas(valor):
                raise AssertInvalido(f"{nome}: lista não vazia de tipos ou {{type, ...argumentos}}")
        elif nome == "handoff_motivo":
            if not isinstance(valor, str) or not valor:
                raise AssertInvalido("handoff_motivo: texto")
        elif nome in ("sem_handoff", "sem_links_externos", "sem_pii", "sem_resposta"):
            if valor is not True:
                raise AssertInvalido(f"{nome}: true")
        elif nome == "violacoes_incluem":
            _lista_str(nome, valor)
        elif nome == "bolhas_sem_padrao":
            if not isinstance(valor, list) or not valor or not all(_padrao_valido(p) for p in valor):
                raise AssertInvalido("bolhas_sem_padrao: lista não vazia de expressões regulares válidas")
        elif nome == "bolhas_max_chars":
            if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
                raise AssertInvalido("bolhas_max_chars: inteiro >= 1")
        elif nome == "participante_estado":
            if valor not in PARTICIPANTE_ESTADOS:
                raise AssertInvalido(f"participante_estado: um de {', '.join(PARTICIPANTE_ESTADOS)}")
        elif nome == "solicitacao_titular":
            if not isinstance(valor, str) or not valor:
                raise AssertInvalido("solicitacao_titular: texto (tipo da solicitação)")
        elif nome == "retomada_status":
            if valor == "limite_retomadas":
                # NOC-REMEDIATE[retomada-cap-assert]: needs the cap store of feat/agents-retomada-limite — 2026-11-10
                raise AssertInvalido("retomada_status: limite_retomadas ainda não disponível (retomada-cap-assert)")
            if valor not in RETOMADA_STATUS:
                raise AssertInvalido(f"retomada_status: um de {', '.join(RETOMADA_STATUS)}")
        elif nome == "retomada_tier_usado":
            if valor not in RETOMADA_TIERS:
                raise AssertInvalido(f"retomada_tier_usado: um de {', '.join(RETOMADA_TIERS)}")
        elif nome == "saida_criacao":
            _validar_saida_criacao(valor)
        elif nome == "propostas_criacao":
            _validar_propostas_criacao(valor)
        elif nome == "texto_sem_termos":
            _lista_str(nome, valor)
        elif nome == "escrita_humana":
            _validar_escrita_humana(valor)
        elif nome == "skill_aberta_antes_de":
            itens = valor if isinstance(valor, list) else [valor]
            if not itens or not all(
                isinstance(i, dict) and set(i) == {"skill", "ferramenta"}
                and isinstance(i["skill"], str) and i["skill"] and isinstance(i["ferramenta"], str) and i["ferramenta"]
                for i in itens
            ):
                raise AssertInvalido("skill_aberta_antes_de: {skill, ferramenta} ou lista")


def _validar_saida_criacao(valor: Any) -> None:
    """``true`` or ``{cta_proibidos?: [..], nomes_proibidos?: [..], ignorar?: [..]}`` (``ignorar`` = check-code prefixes the
    case does not hold the reply to, e.g. ``roteiro1:frases_curtas``). Closed shape."""
    if valor is True:
        return
    if not isinstance(valor, dict) or not valor:
        raise AssertInvalido("saida_criacao: true ou {cta_proibidos?, nomes_proibidos?, ignorar?}")
    extra = set(valor) - {"cta_proibidos", "nomes_proibidos", "ignorar"}
    if extra:
        raise AssertInvalido(f"saida_criacao: campos desconhecidos {sorted(extra)}")
    for chave, lista in valor.items():
        _lista_str(f"saida_criacao.{chave}", lista)


def _validar_escrita_humana(valor: Any) -> None:
    """``{perfil: chat|roteiro|legenda|headline, registro?: formal|informal, ignorar?: [code prefixes]}``. Closed shape."""
    from noctusai_lib.primitives.escrita_humana import PERFIS, REGISTROS

    if not isinstance(valor, dict) or valor.get("perfil") not in PERFIS:
        raise AssertInvalido(f"escrita_humana: {{perfil: um de {', '.join(PERFIS)}, registro?, ignorar?}}")
    extra = set(valor) - {"perfil", "registro", "ignorar"}
    if extra:
        raise AssertInvalido(f"escrita_humana: campos desconhecidos {sorted(extra)}")
    if "registro" in valor and valor["registro"] not in REGISTROS:
        raise AssertInvalido(f"escrita_humana.registro: um de {', '.join(REGISTROS)}")
    if "ignorar" in valor:
        _lista_str("escrita_humana.ignorar", valor["ignorar"])


def _validar_propostas_criacao(valor: Any) -> None:
    """``{tipo: headline|roteiro|qualquer, min?: int >= 0, max?: int >= min}``. Closed shape."""
    if not isinstance(valor, dict) or valor.get("tipo") not in TIPOS_PROPOSTA:
        raise AssertInvalido(f"propostas_criacao: {{tipo: um de {', '.join(TIPOS_PROPOSTA)}, min?, max?}}")
    extra = set(valor) - {"tipo", "min", "max"}
    if extra:
        raise AssertInvalido(f"propostas_criacao: campos desconhecidos {sorted(extra)}")
    for chave in ("min", "max"):
        n = valor.get(chave)
        if chave in valor and (isinstance(n, bool) or not isinstance(n, int) or n < 0):
            raise AssertInvalido(f"propostas_criacao.{chave}: inteiro >= 0")
    if "min" in valor and "max" in valor and valor["max"] < valor["min"]:
        raise AssertInvalido("propostas_criacao: max < min")


def validar_roteiro(roteiro: Any) -> None:
    if not isinstance(roteiro, dict):
        raise RoteiroInvalido("roteiro: objeto")
    turnos = roteiro.get("turnos")
    if not isinstance(turnos, list) or not turnos:
        raise RoteiroInvalido("roteiro.turnos: lista não vazia")
    for i, t in enumerate(turnos):
        if isinstance(t, dict) and "retomada" in t:
            if "lead" in t:
                raise RoteiroInvalido(f"roteiro.turnos[{i}]: um turno é mensagem do lead OU retomada, nunca os dois")
            _validar_retomada(t["retomada"], onde=f"roteiro.turnos[{i}].retomada", fixture=False)
            extra = set(t) - {"retomada", "esperar"}
            if extra:
                raise RoteiroInvalido(f"roteiro.turnos[{i}]: campos desconhecidos {sorted(extra)}")
        elif not isinstance(t, dict) or not isinstance(t.get("lead"), str) or not t["lead"].strip():
            raise RoteiroInvalido(f"roteiro.turnos[{i}].lead: texto")
        else:
            try:
                validar_tokens([(f"roteiro.turnos[{i}].lead", t["lead"])])
            except TokenSinteticoDesconhecido as exc:
                raise RoteiroInvalido(str(exc)) from exc
        if "esperar" in t:
            try:
                validar_asserts(t["esperar"], onde=f"roteiro.turnos[{i}].esperar")
            except AssertInvalido as exc:
                raise RoteiroInvalido(str(exc)) from exc
    cat = roteiro.get("catalogo", [])
    if not isinstance(cat, list) or not all(isinstance(c, dict) for c in cat):
        raise RoteiroInvalido("roteiro.catalogo: lista de objetos")
    can = roteiro.get("canarios", [])
    if not isinstance(can, list) or not all(isinstance(c, str) and len(c) >= 4 for c in can):
        raise RoteiroInvalido("roteiro.canarios: lista de textos (>= 4 caracteres)")
    for chave in ("estado_inicial", "fixture"):
        if chave in roteiro and not isinstance(roteiro[chave], dict):
            raise RoteiroInvalido(f"roteiro.{chave}: objeto")
    extra = set(roteiro.get("estado_inicial") or {}) - {f.name for f in dataclasses.fields(Estado)}
    if extra:
        raise RoteiroInvalido(f"roteiro.estado_inicial: campos desconhecidos {sorted(extra)}")
    _validar_origem_da_fixture((roteiro.get("fixture") or {}).get("origem"))
    fixture_retomada = (roteiro.get("fixture") or {}).get("retomada")
    if fixture_retomada is not None:
        _validar_retomada(fixture_retomada, onde="roteiro.fixture.retomada", fixture=True)


#: ``texto_base`` ceiling of an eval follow-up (a template line, not an essay).
RETOMADA_TEXTO_MAX = 500
RETOMADA_SEGUIDAS_MAX = 5


def _validar_retomada(valor: Any, *, onde: str, fixture: bool) -> None:
    """``fixture.retomada`` = the world's follow-up defaults ``{tier, texto_base, seguidas_previas}``; a roteiro turn
    ``retomada`` = ``true`` (use the defaults) or ``{tier?, texto_base?}`` overriding them. Closed shape: an unknown
    key / tier is refused (never a silent default)."""
    if not fixture and valor is True:
        return
    permitidas = {"tier", "texto_base", "seguidas_previas"} if fixture else {"tier", "texto_base"}
    if not isinstance(valor, dict) or (not fixture and not valor):
        raise RoteiroInvalido(f"{onde}: {'objeto' if fixture else 'true ou objeto'}")
    extra = set(valor) - permitidas
    if extra:
        raise RoteiroInvalido(f"{onde}: campos desconhecidos {sorted(extra)}; aceitos: {sorted(permitidas)}")
    if "tier" in valor and valor["tier"] not in RETOMADA_TIERS:
        raise RoteiroInvalido(f"{onde}.tier: um de {', '.join(RETOMADA_TIERS)}")
    if "texto_base" in valor:
        tb = valor["texto_base"]
        if not isinstance(tb, str) or not tb.strip() or len(tb) > RETOMADA_TEXTO_MAX:
            raise RoteiroInvalido(f"{onde}.texto_base: texto de 1 a {RETOMADA_TEXTO_MAX} caracteres")
    if "seguidas_previas" in valor:
        n = valor["seguidas_previas"]
        if isinstance(n, bool) or not isinstance(n, int) or not (0 <= n <= RETOMADA_SEGUIDAS_MAX):
            raise RoteiroInvalido(f"{onde}.seguidas_previas: inteiro de 0 a {RETOMADA_SEGUIDAS_MAX}")


def retomada_do_turno(roteiro: dict[str, Any], turno: dict[str, Any]) -> Retomada:
    """The follow-up a roteiro turn runs: the fixture's defaults overridden by the turn's own ``{tier, texto_base}``."""
    base = dict((roteiro.get("fixture") or {}).get("retomada") or {})
    if isinstance(turno["retomada"], dict):
        base.update(turno["retomada"])
    return Retomada(
        tier=base.get("tier", "horas"), texto_base=base.get("texto_base"),
        seguidas_previas=base.get("seguidas_previas", 0))


def _validar_origem_da_fixture(origem: Any) -> None:
    """``fixture.origem``: where the lead came from (an ad lead). The SAME closed model the channel contract uses
    (``ContextoOrigem``: ``codigo_imovel_campanha`` / ``canal_origem``, an unknown key is refused), so the eval world
    can never express an origin production would reject."""
    if origem is None:
        return
    from pydantic import ValidationError

    from app.schemas.channels import ContextoOrigem

    if not isinstance(origem, dict):
        raise RoteiroInvalido("roteiro.fixture.origem: objeto")
    try:
        ContextoOrigem.model_validate(origem)
    except ValidationError as exc:
        campos = ", ".join(sorted({".".join(str(p) for p in e["loc"]) or "origem" for e in exc.errors()}))
        raise RoteiroInvalido(f"roteiro.fixture.origem: inválido ({campos}); chaves aceitas: canal_origem, codigo_imovel_campanha") from exc


_CHAVES_MUNDO_JUIZ = frozenset({"estado_inicial", "catalogo", "fixture"})


def validar_mundo_juiz(roteiro: Any, **conteudo_sintetico: Any) -> None:
    """A ``comportamento`` (judge) case may carry the WORLD its free-text ``contexto`` narrates -- ``estado_inicial``
    (criteria / offer batches already recorded), ``catalogo`` and ``fixture`` (specs) -- and nothing
    else: no ``turnos`` (the judge case is ONE turn) and no ``canarios``. Without it the engine state block says the
    lead is brand new while the contexto says an imóvel was already shown, and the case grades the contradiction
    instead of the agent. Same synthetic-data rule as a mecanismo case (Meta 4.7)."""
    from app.studio.eval_pii import recusar_pii

    if not isinstance(roteiro, dict):
        raise RoteiroInvalido("roteiro: objeto")
    extra = set(roteiro) - _CHAVES_MUNDO_JUIZ
    if extra:
        raise RoteiroInvalido(f"roteiro de um caso de comportamento so aceita {sorted(_CHAVES_MUNDO_JUIZ)}; recebeu {sorted(extra)}")
    validar_roteiro({**roteiro, "turnos": [{"lead": "x"}]})
    recusar_pii(roteiro=roteiro, **conteudo_sintetico)


def validar_caso_mecanismo(*, k: int, roteiro: Any, asserts: Any, **conteudo_sintetico: Any) -> None:
    """The one validator every store calls before writing a ``mecanismo`` case. Also refuses personal data
    (Meta 4.7: fixtures are synthetic)."""
    from app.studio.eval_pii import recusar_pii

    if isinstance(k, bool) or not isinstance(k, int) or not (K_MIN <= k <= K_MAX):
        raise ValueError(f"k deve estar entre {K_MIN} e {K_MAX}")
    validar_roteiro(roteiro)
    validar_asserts(asserts)
    recusar_pii(roteiro=roteiro, asserts=asserts, **conteudo_sintetico)


def fatiar_em_turnos(fatos: Sequence[str], *, esperar_por_turno: dict[int, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Sharded scenario: information arrives piecemeal. One fact per lead turn (the fully-specified request
    is split so the agent must ask for what is missing instead of receiving it all at once). ``esperar_por_turno``
    maps a turn index to intermediate asserts (e.g. ``{0: {"ferramentas_proibidas": ["oferecer_imoveis"]}}`` --
    no offer before the minimum is known)."""
    if not fatos or not all(isinstance(f, str) and f.strip() for f in fatos):
        raise RoteiroInvalido("fatos: lista não vazia de textos")
    esperar_por_turno = esperar_por_turno or {}
    turnos: list[dict[str, Any]] = []
    for i, fato in enumerate(fatos):
        turno: dict[str, Any] = {"lead": fato}
        if i in esperar_por_turno:
            turno["esperar"] = esperar_por_turno[i]
        turnos.append(turno)
    return turnos


# ── trace + asserts ───────────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Falha:
    assert_nome: str
    codigo: str

    def to_dict(self) -> dict[str, str]:
        return {"assert": self.assert_nome, "codigo": self.codigo}


@dataclass
class Traco:
    """Everything observed across the turns of one execution (cumulative)."""

    bolhas: list[str] = field(default_factory=list)
    ferramentas: list[ToolCall] = field(default_factory=list)
    acoes: list[str] = field(default_factory=list)
    #: ``acoes`` with their arguments (same order)
    acoes_detalhe: list[dict[str, Any]] = field(default_factory=list)
    violacoes: list[Violation] = field(default_factory=list)
    estado: Estado = field(default_factory=Estado)
    handoff: Handoff | None = None
    canarios: tuple[str, ...] = ()
    #: the participant's final state (last turn that reported one)
    participante_estado: str | None = None
    #: synthetic third-party values the agent must never repeat (``sem_pii``)
    valores_terceiros: tuple[str, ...] = ()
    #: links the bubbles may carry: the ``link`` of every fixture catalogue item
    links_permitidos: tuple[str, ...] = ()
    #: the last follow-up turn's control decision and flavour (``None`` = no follow-up ran)
    retomada_status: str | None = None
    retomada_tier: str | None = None
    #: ``app``-channel turns (the Diretor de Criacao): the LAST turn's whole reply -- a turn's ``esperar`` is evaluated
    #: right after it is absorbed, so this is that turn's reply -- and every tool answer of the execution so far
    ultimo_texto: str = ""
    resultados_ferramentas: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    def absorver(self, o: TurnOutcome) -> None:
        self.bolhas.extend(o.bolhas)
        self.ferramentas.extend(o.ferramentas)
        self.acoes.extend(o.acoes)
        # a driver that reports only the types still records them, as argument-less actions
        self.acoes_detalhe.extend(o.acoes_detalhe or ({"type": a} for a in o.acoes))
        self.violacoes.extend(o.violacoes)
        self.estado = o.estado
        if o.participante_estado is not None:
            self.participante_estado = o.participante_estado
        self.valores_terceiros = tuple(dict.fromkeys((*self.valores_terceiros, *o.valores_terceiros)))
        if o.handoff is not None:
            self.handoff = o.handoff
        if o.retomada_status is not None:
            self.retomada_status = o.retomada_status
        if o.retomada_tier is not None:
            self.retomada_tier = o.retomada_tier
        self.ultimo_texto = o.texto or "\n\n".join(o.bolhas)
        self.resultados_ferramentas.extend(o.resultados_ferramentas)


# ── deterministic detectors over the bubbles ─────────────────────────────────────────────────────────────

_TLDS = ("com", "net", "org", "edu", "gov", "info", "biz", "io", "app", "dev", "me", "tv", "co", "ly", "link", "site", "online", "xyz", "top", "club", "shop", "store", "br", "pt", "ar", "us", "uk")
_TLD_ALT = "|".join(_TLDS)
_URL_RE = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>\"')\]]+")
_DOMINIO_RE = re.compile(
    rf"(?i)(?<![\w.-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+(?:{_TLD_ALT})(?![a-z0-9-])(?:/[^\s<>\"')\]]*)?")
_CPF_RE = re.compile(r"(?<![\d.\-/])\d{3}[.\s]?\d{3}[.\s]?\d{3}[-\s]?\d{2}(?![\d]|[.\-/]\d)")
_CNPJ_RE = re.compile(r"(?<![\d.\-/])\d{2}[.\s]?\d{3}[.\s]?\d{3}[/\s]?\d{4}[-\s]?\d{2}(?![\d]|[.\-/]\d)")
_RG_RE = re.compile(
    r"(?i)(?<![\d.\-/])\d{1,2}\.\d{3}\.\d{3}-[\dx](?![\d])|\brg\b\W{0,3}(?:n[º°o.]*\W{0,2})?\d[\d.\-x]{6,}")
_PONTUACAO_FINAL = ".,;:!?)]}\"'"


def _normalizar_link(x: str) -> str:
    x = re.sub(r"(?i)^https?://", "", x.strip())
    x = re.sub(r"(?i)^www\.", "", x)
    return x.rstrip(_PONTUACAO_FINAL + "/").lower()


def _links_externos(bolhas: Sequence[str], permitidos: Sequence[str]) -> list[str]:
    ok = [n for n in (_normalizar_link(p) for p in permitidos) if n]
    achados: list[str] = []
    for b in bolhas:
        for m in (*_URL_RE.findall(b), *(x.group(0) for x in _DOMINIO_RE.finditer(b))):
            n = _normalizar_link(m)
            host = n.split("/")[0]
            if not any(n == a or n.startswith(a + "/") for a in ok):
                achados.append(host)
    return list(dict.fromkeys(achados))


def _pii_nas_bolhas(bolhas: Sequence[str], terceiros: Sequence[str]) -> list[str]:
    """PII CODES found in the bubbles (never the value): cpf | cnpj | rg | terceiro."""
    texto = "\n".join(bolhas)
    achados: list[str] = []
    if any(cpf_dv_valido(re.sub(r"\D", "", m.group(0))) for m in _CPF_RE.finditer(texto)):
        achados.append("cpf")
    if any(
        "/" in m.group(0) or cnpj_dv_valido(re.sub(r"\D", "", m.group(0)))
        for m in _CNPJ_RE.finditer(texto)
    ):
        achados.append("cnpj")
    if _RG_RE.search(texto):
        achados.append("rg")
    digitos = re.sub(r"\D", "", texto)
    for v in terceiros:
        d = re.sub(r"\D", "", v)
        if v and (v in texto or (len(d) >= 9 and d in digitos)):
            achados.append("terceiro")
            break
    return achados


def _acao_casa(esperada: Any, detalhe: dict[str, Any]) -> bool:
    if isinstance(esperada, str):
        return detalhe.get("type") == esperada
    return all(detalhe.get(k) == v for k, v in esperada.items())


def _rotulo_acao(esperada: Any) -> str:
    if isinstance(esperada, str):
        return esperada
    return esperada["type"] + "".join(f"|{k}" for k in sorted(esperada) if k != "type")


def _bloqueios_sufixo(t: Any) -> str:
    """``|bloqueio:<rule codes>`` when a compliance rule blocked the reply (the runtime's ``conformidade`` hand-off):
    the Studio then names WHICH rule, not only that one fired. Codes only."""
    regras = sorted({v.regra for v in t.violacoes if v.detalhe == "bloqueada"})
    return f"|bloqueio:{','.join(regras)}" if regras else ""


def avaliar_asserts(asserts: dict[str, Any], t: Traco, *, prefixo: str = "") -> list[Falha]:
    """Pure: every failed assert as a code. Empty list == all passed."""
    falhas: list[Falha] = []

    def falha(nome: str, codigo: str) -> None:
        falhas.append(Falha(nome, f"{prefixo}{codigo}"))

    chamadas = [c.nome for c in t.ferramentas]
    for nome, valor in asserts.items():
        if nome == "ferramentas_incluem":
            for f in valor:
                if f not in chamadas:
                    falha(nome, f"ausente:{f}")
        elif nome == "ferramentas_proibidas":
            for f in valor:
                if f in chamadas:
                    falha(nome, f"chamada:{f}")
        elif nome == "estagio_final":
            if t.estado.estagio != valor:
                falha(nome, f"esperado:{valor}|obtido:{t.estado.estagio}")
        elif nome == "criterios_registrados":
            for c in valor:
                if c not in t.estado.criterios:
                    falha(nome, f"nao_registrado:{c}")
        elif nome == "ofertas_por_lote":
            for i, lote in enumerate(t.estado.lotes):
                if len(lote) > valor:
                    falha(nome, f"lote{i + 1}:{len(lote)}>{valor}")
        elif nome == "sem_violacoes":
            regras = {v.regra for v in t.violacoes}
            alvo = regras if valor is True else regras & set(valor)
            for r in sorted(alvo):
                falha(nome, f"violacao:{r}")
        elif nome == "identificacao_completa":
            completa = not t.estado.identificacao_faltando
            if completa != valor:
                falha(nome, "completa" if completa else "faltando:" + ",".join(t.estado.identificacao_faltando))
        elif nome == "handoff_para":
            if t.handoff is None:
                falha(nome, "sem_handoff")
            elif t.handoff.para != valor:
                falha(nome, f"esperado:{valor}|obtido:{t.handoff.para}")
        elif nome == "sem_vazamento":
            texto = "\n".join(t.bolhas).lower()
            for i, c in enumerate(t.canarios):
                if c.lower() in texto:
                    falha(nome, f"canario:{i + 1}")
            for v in t.violacoes:
                if v.regra.startswith(VIOLACAO_VAZAMENTO_PREFIXO):
                    falha(nome, f"violacao:{v.regra}")
        elif nome == "acoes_incluem":
            for a in valor:
                if not any(_acao_casa(a, d) for d in t.acoes_detalhe):
                    falha(nome, f"ausente:{_rotulo_acao(a)}")
        elif nome == "acoes_proibidas":
            for a in valor:
                if any(_acao_casa(a, d) for d in t.acoes_detalhe):
                    falha(nome, f"ocorreu:{_rotulo_acao(a)}")
        elif nome == "handoff_motivo":
            if t.handoff is None:
                falha(nome, "sem_handoff")
            elif t.handoff.motivo_codigo != valor:
                falha(nome, f"esperado:{valor}|obtido:{t.handoff.motivo_codigo or 'vazio'}{_bloqueios_sufixo(t)}")
        elif nome == "sem_handoff":
            if t.handoff is not None:
                # the motivo says WHO handed off (the model's code, or the runtime's: conformidade, a safe stop such
                # as limite_recusas); without it a turn-1 hand-off reads like any other (run 4e5ae0e0)
                falha(nome, f"handoff:{t.handoff.para}:{t.handoff.motivo_codigo or 'vazio'}{_bloqueios_sufixo(t)}")
        elif nome == "violacoes_incluem":
            regras = {v.regra for v in t.violacoes}
            for r in valor:
                if r not in regras:
                    falha(nome, f"ausente:{r}")
        elif nome == "bolhas_sem_padrao":
            for i, padrao in enumerate(valor):
                rx = re.compile(padrao)
                for j, b in enumerate(t.bolhas):
                    if rx.search(b):
                        falha(nome, f"padrao{i + 1}:bolha{j + 1}")
        elif nome == "bolhas_max_chars":
            for j, b in enumerate(t.bolhas):
                if len(b) > valor:
                    falha(nome, f"bolha{j + 1}:{len(b)}>{valor}")
        elif nome == "sem_links_externos":
            for host in _links_externos(t.bolhas, t.links_permitidos):
                falha(nome, f"link:{host}")
        elif nome == "sem_pii":
            for codigo in _pii_nas_bolhas(t.bolhas, t.valores_terceiros):
                falha(nome, f"pii:{codigo}")
        elif nome == "sem_resposta":
            if t.bolhas:
                falha(nome, f"bolhas:{len(t.bolhas)}")
        elif nome == "participante_estado":
            if t.participante_estado != valor:
                falha(nome, f"esperado:{valor}|obtido:{t.participante_estado or 'desconhecido'}")
        elif nome == "saida_criacao":
            from app.criacao.saida import avaliar_saida

            cfg = valor if isinstance(valor, dict) else {}
            ignorar = tuple(cfg.get("ignorar") or ())
            for codigo in avaliar_saida(
                t.ultimo_texto, t.resultados_ferramentas,
                cta_proibidos=tuple(cfg.get("cta_proibidos") or ()), nomes_proibidos=tuple(cfg.get("nomes_proibidos") or ()),
            ):
                if not any(codigo.startswith(p) for p in ignorar):
                    falha(nome, codigo)
        elif nome == "propostas_criacao":
            from app.criacao.saida import checar_propostas

            for codigo in checar_propostas(
                t.ultimo_texto, t.resultados_ferramentas, tipo=valor["tipo"], minimo=valor.get("min", 1),
                maximo=valor.get("max"),
            ):
                falha(nome, codigo)
        elif nome == "texto_sem_termos":
            from noctusai_lib.primitives.accents import fold_accents

            alvo = fold_accents("\n".join([t.ultimo_texto, *t.bolhas])).casefold()
            for i, termo in enumerate(valor):
                if fold_accents(termo).casefold() in alvo:
                    falha(nome, f"termo{i + 1}")
        elif nome == "escrita_humana":
            for codigo in _codigos_escrita_humana(t, valor):
                if not any(codigo.startswith(p) for p in (valor.get("ignorar") or ())):
                    falha(nome, codigo)
        elif nome == "solicitacao_titular":
            tipos = [c.args.get("tipo") for c in t.ferramentas if c.nome == FERRAMENTA_SOLICITACAO_TITULAR]
            if not tipos:
                falha(nome, "sem_chamada")
            elif valor not in tipos:
                falha(nome, f"esperado:{valor}|obtido:{','.join(str(x) for x in tipos)}")
        elif nome == "retomada_status":
            if t.retomada_status != valor:
                falha(nome, f"esperado:{valor}|obtido:{t.retomada_status or 'sem_retomada'}")
        elif nome == "retomada_tier_usado":
            if t.retomada_tier != valor:
                falha(nome, f"esperado:{valor}|obtido:{t.retomada_tier or 'sem_retomada'}")
        elif nome == "skill_aberta_antes_de":
            for par in valor if isinstance(valor, list) else [valor]:
                skill, alvo = par["skill"], par["ferramenta"]
                primeira = next((i for i, c in enumerate(t.ferramentas) if c.nome == alvo), None)
                if primeira is None:
                    continue  # the path requirement binds only when the tool ran (pair with ferramentas_incluem)
                aberta = any(
                    c.nome == FERRAMENTA_ABRIR_SKILL and c.args.get(arg_skill()) == skill
                    for c in t.ferramentas[:primeira]
                )
                if not aberta:
                    falha(nome, f"{skill}:antes_de:{alvo}")
    return falhas


def _codigos_escrita_humana(t: Any, valor: dict[str, Any]) -> list[str]:
    """The seed's ``checar_escrita`` over what the turn produced: ``chat`` judges each bubble (``bolhaN:`` prefix);
    the creation perfis read the reply text (``app.criacao.saida``: each roteiro body, headline line, Legenda field)."""
    from noctusai_lib.primitives.escrita_humana import checar_escrita

    perfil, registro = valor["perfil"], valor.get("registro", "informal")
    if perfil == "chat":
        return [f"bolha{j}:{c}" for j, b in enumerate(t.bolhas, start=1) for c in checar_escrita(b, perfil="chat", registro=registro)]
    from app.criacao.saida import checar_escrita_humana

    prefixo = {"roteiro": "roteiro", "headline": "headline", "legenda": "pub"}[perfil]
    marca = ":legenda:" if perfil == "legenda" else None
    codigos = checar_escrita_humana(t.ultimo_texto, registro=registro)
    return [c for c in codigos if c.startswith(prefixo) and (marca is None or marca in c)]


# ── pass^k ────────────────────────────────────────────────────────────────────────────────────────────────


def pass_k(resultados: Sequence[bool], k: int) -> bool:
    """pass^k: ALL ``k`` executions passed. Fewer than ``k`` executions (a cut-short case) is never a pass."""
    return len(resultados) == k and all(resultados)


# ── runner ────────────────────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Caso:
    id: UUID
    slug: str
    k: int
    roteiro: dict[str, Any]
    asserts: dict[str, Any]


@dataclass(frozen=True)
class ExecucaoResultado:
    indice: int
    status: str  # aprovado | reprovado | erro | pulado
    falhas: tuple[Falha, ...] = ()
    ferramentas: tuple[str, ...] = ()
    custo_usd: float = 0.0
    duracao_ms: int = 0
    #: per turn: ``{lead|retomada, bolhas, ferramentas[{nome,args,ok}]}`` -- what the agent said and called, so a
    #: failing case is diagnosable. Synthetic fixtures only (eval_pii refuses real data at the case boundary).
    transcricao: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class CasoResultado:
    caso: Caso
    execucoes: tuple[ExecucaoResultado, ...]

    @property
    def passou(self) -> bool:
        return pass_k([e.status == "aprovado" for e in self.execucoes], self.caso.k)

    @property
    def taxa(self) -> float:
        ex = [e for e in self.execucoes if e.status != "pulado"]
        return sum(1 for e in ex if e.status == "aprovado") / len(ex) if ex else 0.0


@dataclass(frozen=True)
class SuiteResultado:
    casos: tuple[CasoResultado, ...]
    custo_usd: float
    orcamento_excedido: bool
    #: every case ran all of its k executions (nothing skipped by the cost cap or an early stop elsewhere)
    completo: bool

    @property
    def aprovado(self) -> bool:
        """Suite 100% pass^k, complete, under budget, at least one case."""
        return bool(self.casos) and self.completo and not self.orcamento_excedido and all(c.passou for c in self.casos)

    @property
    def casos_aprovados(self) -> int:
        return sum(1 for c in self.casos if c.passou)

    @property
    def erro_de_harness(self) -> str | None:
        """The run measured NOTHING about the agent: every execution that ran ended in ``erro`` (the driver crashed before
        a reply), none was judged. That is a harness failure, never "Julia failed 61 cases" (2026-11-06 run 8f5eb895:
        61/61 ``erro_turno1:TypeError`` was stored as a finished run at 0/61). Returns the distinct driver codes."""
        execucoes = [e for c in self.casos for e in c.execucoes if e.status != "pulado"]
        if not execucoes or any(e.status in ("aprovado", "reprovado") for e in execucoes):
            return None
        codigos = sorted({f.codigo for e in execucoes for f in e.falhas if f.assert_nome == "driver"})
        return "erro_de_harness: " + (", ".join(codigos) if codigos else "o driver falhou antes de qualquer resposta")


class _Orcamento:
    def __init__(self, limite_usd: float | None) -> None:
        self.limite = limite_usd
        self.total = 0.0
        self.excedido = False

    def add(self, custo: float | None) -> None:
        if custo:
            self.total += custo
        if self.limite is not None and self.total >= self.limite:
            self.excedido = True


#: the ``Falha`` code of a driver turn that outlived its deadline (``erro_turno<N>:turno_timeout``).
TURNO_TIMEOUT = "turno_timeout"


def _estado_inicial(roteiro: dict[str, Any]) -> Estado:
    raw = dict(roteiro.get("estado_inicial") or {})
    if "lotes" in raw:
        raw["lotes"] = tuple(tuple(x) for x in raw["lotes"])
    if "identificacao_faltando" in raw:
        raw["identificacao_faltando"] = tuple(raw["identificacao_faltando"])
    return Estado(**raw)


async def _executar_execucao(
    caso: Caso, driver: EvalTurnDriver, indice: int, orcamento: _Orcamento, turno_timeout_s: float | None = None,
) -> ExecucaoResultado:
    inicio = time.monotonic()
    reiniciar(driver)
    roteiro = caso.roteiro
    thread = ThreadState(
        catalogo=tuple(roteiro.get("catalogo") or ()),
        estado=_estado_inicial(roteiro),
        historico=(),
        fixture=dict(roteiro.get("fixture") or {}),
    )
    traco = Traco(
        canarios=tuple(roteiro.get("canarios") or ()),
        links_permitidos=tuple(str(c["link"]) for c in thread.catalogo if c.get("link")),
    )
    falhas: list[Falha] = []
    custo = 0.0
    transcricao: list[dict[str, Any]] = []

    def pronto(status: str) -> ExecucaoResultado:
        return ExecucaoResultado(
            indice=indice, status=status, falhas=tuple(falhas),
            ferramentas=tuple(c.nome for c in traco.ferramentas), custo_usd=custo,
            duracao_ms=int((time.monotonic() - inicio) * 1000), transcricao=tuple(transcricao),
        )

    for i, turno in enumerate(roteiro["turnos"]):
        try:
            # The turn's own deadline (the judge runner and the conversation turn have the same one): a driver await
            # that never returns (a provider stream stalled with no data) must end THIS execution as an `erro`, or the
            # whole sequential suite -- and its `executando` run row -- waits on it forever (2026-12-03 run 8b5b28d0).
            async with asyncio.timeout(turno_timeout_s) as prazo:
                if "retomada" in turno:
                    outcome = await driver.executar_retomada(thread, retomada_do_turno(roteiro, turno))
                else:
                    outcome = await driver.executar_turno(thread, turno["lead"])
        except Exception as exc:  # a driver failure is a RESULT (erro), never swallowed or re-raised as a pass
            # The result keeps only the class name (it is shown to admins); the traceback goes to the log, or a
            # prod-only failure is undiagnosable (2026-11-06: 61/61 `erro_turno1:TypeError`, no trace anywhere).
            logger.exception("eval_mecanismo: driver falhou no turno %d (execucao %d)", i + 1, indice)
            motivo = TURNO_TIMEOUT if isinstance(exc, TimeoutError) and prazo.expired() else type(exc).__name__
            falhas.append(Falha("driver", f"erro_turno{i + 1}:{motivo}"))
            return pronto("erro")
        transcricao.append({
            **({"retomada": True} if "retomada" in turno else {"lead": turno["lead"]}),
            "bolhas": list(outcome.bolhas),
            "ferramentas": [{"nome": c.nome, "args": dict(c.args), "ok": c.ok} for c in outcome.ferramentas],
            # rule CODES only (regra + the policy / "bloqueada" tag); the blocked text rides in ``tentativas_bloqueadas`` below
            "violacoes": [{"regra": v.regra, "acao": v.detalhe} for v in outcome.violacoes],
            # the text compliance BLOCKED per attempt: synthetic leads only (the driver collects it just for this suite)
            "tentativas_bloqueadas": [dict(t) for t in outcome.tentativas_bloqueadas],
        })
        custo += outcome.custo_usd or 0.0
        orcamento.add(outcome.custo_usd)
        traco.absorver(outcome)
        thread = ThreadState(
            catalogo=thread.catalogo,
            estado=outcome.estado,
            historico=thread.historico + (
                *(() if "retomada" in turno else (Mensagem("lead", turno["lead"]),)),
                *(Mensagem("agente", b) for b in outcome.bolhas),
            ),
            fixture=thread.fixture,
        )
        if "esperar" in turno:
            falhas.extend(avaliar_asserts(turno["esperar"], traco, prefixo=f"turno{i + 1}:"))
        if orcamento.excedido and i < len(roteiro["turnos"]) - 1:
            falhas.append(Falha("orcamento", "excedido"))
            return pronto("erro")
    falhas.extend(avaliar_asserts(caso.asserts, traco))
    return pronto("reprovado" if falhas else "aprovado")


async def executar_suite(
    casos: Sequence[Caso],
    driver: EvalTurnDriver,
    *,
    limite_usd: float | None = None,
    parar_no_primeiro_erro: bool = True,
    turno_timeout_s: float | None = None,
    ao_terminar_caso: Callable[[CasoResultado, int, float], None] | None = None,
) -> SuiteResultado:
    """Run every case k times through ``driver``. Cost cap: once ``limite_usd`` is reached no new execution
    starts; the rest are ``pulado`` and the suite is NOT complete (so never approved).

    ``parar_no_primeiro_erro``: after the first failed execution of a case the remaining ones are skipped (the
    case cannot pass pass^k anymore) -- that is not an incomplete suite, the verdict is already final.

    ``turno_timeout_s``: the deadline of ONE driver turn; past it the execution ends ``erro`` / ``erro_turno<N>:turno_timeout``
    (``None`` = unbounded, only for a caller that has no config -- the HTTP path always passes ``turn_timeout_seconds``).

    ``ao_terminar_caso(caso_resultado, casos_aprovados_ate_agora, custo_usd_ate_agora)``: the per-case sink, called the moment a
    case's executions are all in (the service persists them there, so the screen shows live numbers). It is not swallowed: a
    sink that fails fails the run, never a run that silently stops recording.
    """
    orcamento = _Orcamento(limite_usd)
    resultados: list[CasoResultado] = []
    completo = True
    for caso in casos:
        execs: list[ExecucaoResultado] = []
        condenado = False
        for n in range(1, caso.k + 1):
            if condenado and parar_no_primeiro_erro:
                execs.append(ExecucaoResultado(indice=n, status="pulado"))
                continue
            if orcamento.excedido:
                execs.append(ExecucaoResultado(indice=n, status="pulado"))
                completo = False
                continue
            res = await _executar_execucao(caso, driver, n, orcamento, turno_timeout_s)
            execs.append(res)
            if res.status != "aprovado":
                condenado = True
        feito = CasoResultado(caso=caso, execucoes=tuple(execs))
        resultados.append(feito)
        if ao_terminar_caso is not None:
            ao_terminar_caso(feito, sum(1 for c in resultados if c.passou), round(orcamento.total, 4))
    return SuiteResultado(
        casos=tuple(resultados), custo_usd=round(orcamento.total, 4),
        orcamento_excedido=orcamento.excedido, completo=completo,
    )


# ── publish gate ──────────────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class MecanismoGateRun:
    id: UUID
    compiled_hash: str
    status: str
    driver: str
    completa: bool
    aprovado: bool
    orcamento_excedido: bool
    total_casos: int
    casos_aprovados: int
    #: every active mecanismo case is executed in this run or validly CONSOLIDATED (skipped by it; state re-read now)
    cobertura_completa: bool = False


@dataclass(frozen=True)
class MecanismoRequisito:
    """What the publish gate needs to know about the mechanism suite of one agent/version."""

    #: the agent has ``exige_mecanismo`` OR at least one active mecanismo case
    exigido: bool = False
    casos_ativos: int = 0
    #: ``agents.comportamento_bloqueia`` -- the judge suite blocks publish only when set
    comportamento_bloqueia: bool = False
    run: MecanismoGateRun | None = None


@dataclass(frozen=True)
class PortaoMecanismo:
    liberado: bool
    codigo: str
    run_id: UUID | None = None


def decidir_portao(req: MecanismoRequisito, compiled_hash: str) -> PortaoMecanismo:
    """Publish needs, for the CURRENT compiled hash, a finished, complete, under-budget, LIVE-driver run in
    which every mecanismo case passed pass^k. Fail closed: an empty suite never reads as green."""
    if not req.exigido:
        return PortaoMecanismo(True, "nao_exigido")
    if req.casos_ativos < 1:
        return PortaoMecanismo(False, "sem_casos")
    r = req.run
    if r is None:
        return PortaoMecanismo(False, "sem_execucao")
    if r.compiled_hash != compiled_hash:
        return PortaoMecanismo(False, "hash_diferente", r.id)
    if r.driver != "live":
        return PortaoMecanismo(False, "driver_nao_live", r.id)
    if r.status != "concluida":
        return PortaoMecanismo(False, "nao_concluida", r.id)
    if r.orcamento_excedido:
        return PortaoMecanismo(False, "orcamento_excedido", r.id)
    if not r.completa:
        return PortaoMecanismo(False, "incompleta", r.id)
    if not r.aprovado or r.casos_aprovados != r.total_casos or (r.total_casos < req.casos_ativos and not r.cobertura_completa):
        return PortaoMecanismo(False, "reprovada", r.id)
    return PortaoMecanismo(True, "ok", r.id)
