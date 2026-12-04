"""The live :class:`~app.studio.eval_driver.EvalTurnDriver`: the REAL channel turn path over a synthetic thread
(Julia v2 A-RT2; CONTRACT 3.5 E4, 10.3).

What is real: the agent DEFINITION's current DRAFT (compiled for a synthetic org, with the pinned standard), the
turn machinery of :mod:`app.channels.turno` (controls, abuse limits, conformance, the corrective re-run, safe
stop, deterministic escalations), the channel tools of :mod:`app.channels.tool_registry`, the qualification
engine over the pinned standard, and the provider-neutral runtime (``LlmToolRuntime``) calling the real model
with the org's own key.

What is synthetic and isolated: every PER-THREAD store (conversation, messages, shared thread, controls,
conformance, lead qualification, identity) is an in-memory Fake rebuilt for each execution, so an eval run
writes nothing about any lead and cannot touch a tenant's data; social-wiring is replaced by
:class:`FixtureSwClient`, a Fake tools client answering from the roteiro's synthetic catalogue; org specs are the
roteiro's synthetic values (any required one left unset gets a neutral token).

``tipo`` is ``"live"`` ONLY when no provider seam was injected, i.e. the real model produced the turns. A
driver built over a scripted provider (CI) reports ``"fake"`` and can never open the publish gate.

Everything crossing back to the runner is data about WHAT HAPPENED (tool names/args, actions, codes) -- never
the compiled prompt (CONTRACT 0.4).
"""
from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from cryptography.fernet import Fernet

from app.catalogos.fixture import FixtureCatalogo, casa as _casa
from app.channels import turno as turno_mod
from app.channels.controles import (
    STATUS_AGENTE_DESLIGADO, STATUS_AGENTE_DESLIGADO_PLATAFORMA, LeadIdentidade, aplicar_controles,
)
from app.channels.tool_registry import make_channel_tools_factory
from app.config import settings
from app.criacao.canais import CANAL_APP, agente_aceita_canal_app
from app.notifications import FakeNotificationSink, eval_scope
from app.qualificacao.ident_store import FakeIdentificacaoStore
from app.qualificacao.identificacao import IdentCipher, IdentificacaoService
from app.qualificacao.lead_store import FakeLeadQualificacaoStore
from app.qualificacao.models import EventoImovel, Registro
from app.qualificacao.service import QualificacaoService
from app.schemas.channels import ChannelContexto
from app.runtime.llm_runtime import LlmToolRuntime, LlmTurnLimiter, LlmToolset, make_budget_guard, service_principal_id
from app.runtime.types import TurnContext
from app.stores.agent_controles import FakeAgentControleStore
from app.stores.conformidade import FakeConformidadeStore
from app.stores.conversations import FakeConversationStore
from app.stores.messages import FakeMessageStore
from app.stores.thread_alertas import FakeThreadAlertaStore
from app.stores.threads import FakeThreadStore
from app.studio.especificacoes_avaliacao import specs_de_avaliacao
from app.studio.eval_driver import (
    Estado,
    Handoff,
    Retomada,
    ThreadState,
    ToolCall,
    TurnOutcome,
    Violation,
    exigir_cap_semeavel,
)
from app.studio.eval_sinteticos import Sinteticos
from app.studio.camadas import efetivo
from noctusai_lib.integrations.llm import ToolResult
from noctusai_lib.realtime import FakeRealtimeBus

logger = logging.getLogger(__name__)

__all__ = ["FixtureSwClient", "LiveEvalTurnDriver", "make_live_eval_driver_factory"]

_CANAL = "whatsapp"


# ── the fixture social-wiring ───────────────────────────────────────────────


class FixtureSwClient:
    """The Fake social-wiring tools client of the eval world, fed by the roteiro's synthetic catalogue. Same
    answer shapes as the real ``/api/julia/ferramentas/{nome}`` (CONTRACT 8.3): ``{"data": [...]}`` /
    ``{"data": {...}}``, ``{"erro": ...}`` when unavailable. Records every call (``chamadas``)."""

    def __init__(self, catalogo: tuple[Mapping[str, Any], ...] = (), criacao: Mapping[str, Any] | None = None) -> None:
        self._catalogo = [dict(i) for i in catalogo]
        #: the Diretor de Criacao's tenant (``roteiro.fixture.criacao``): ``{tool name: the SW payload it answers}``
        self._criacao = dict(criacao or {})
        self.chamadas: list[tuple[str, dict[str, Any]]] = []

    def criacao_tools_available(self, org_id: UUID) -> bool:
        return True

    async def criacao_ferramenta(self, org_id: UUID, nome: str, args: dict[str, Any]) -> dict[str, Any]:
        """The SW ``/api/criacao/ferramentas/{nome}`` answer of the synthetic tenant. A tool the fixture does not set
        answers its EMPTY real shape (``criacao_ferramentas_service``), so a tenant is described only by what it has;
        ``estrutura_detalhe`` is looked up in the fixture's ``estruturas_buscar`` (the library is one)."""
        self.chamadas.append((nome, dict(args)))
        if nome == "estrutura_detalhe":
            if "estrutura_detalhe" in self._criacao:
                return json.loads(json.dumps(self._criacao["estrutura_detalhe"]))
            todas = (self._criacao.get("estruturas_buscar") or {}).get("estruturas") or []
            achada = next((e for e in todas if e.get("codigo") == args.get("codigo")), None)
            return json.loads(json.dumps(achada)) if achada is not None else {"erro": "estrutura_nao_encontrada"}
        if nome in self._criacao:
            resposta = json.loads(json.dumps(self._criacao[nome]))
        elif nome in _CRIACAO_VAZIO:
            resposta = json.loads(json.dumps(_CRIACAO_VAZIO[nome]))
        else:
            return {"erro": "ferramenta_desconhecida"}
        if nome == "contexto_marca":
            resposta["marca_id"] = args.get("marca_id")  # SW echoes the brand it found for the token's org
        return resposta

    def julia_tools_available(self, org_id: UUID) -> bool:
        return True

    async def julia_ferramenta(self, org_id: UUID, nome: str, args: dict[str, Any]) -> dict[str, Any]:
        self.chamadas.append((nome, dict(args)))
        if nome == "buscar_imoveis":
            excluir = {str(c) for c in (args.get("excluir_codigos") or [])}
            limite = max(1, int(args.get("limite") or 3))
            todos = [i for i in self._catalogo if str(i.get("codigo")) not in excluir and _casa(i, args)]
            return {"data": todos[:limite], "restantes_estimados": max(0, len(todos) - limite)}
        if nome == "imovel_campanha":
            # Real shape (social-wiring ``imovel_campanha``): a 0-or-1 item LIST, ``[]`` for an unknown / unpublished code.
            # (This used to answer a bare object, which the offer tool read as "nothing to offer": ``esgotado``.)
            achado = next((i for i in self._catalogo if str(i.get("codigo")) == str(args.get("codigo"))), None)
            return {"data": [achado] if achado is not None else []}
        if nome == "detalhes_imovel":
            achado = next((i for i in self._catalogo if str(i.get("codigo")) == str(args.get("codigo"))), None)
            return {"data": achado} if achado is not None else {"erro": "nao_encontrado"}
        if nome == "consultar_empreendimento":
            alvo = str(args.get("nome") or "").casefold()
            return {"data": [i for i in self._catalogo if alvo and alvo in str(i.get("empreendimento") or "").casefold()]}
        return {"erro": "ferramenta_desconhecida"}


#: The EMPTY answer of each criacao tool, in the real shape (``products/social-wiring/.../criacao_ferramentas_service.py``).
_CRIACAO_VAZIO: dict[str, dict[str, Any]] = {
    "contexto_marca": {"perfil": {"bio": "", "apresentacao_magnetica": "", "ctas": "", "nichos": [], "profissoes": []},
                       "brand_kit": None, "memorias": []},
    "cerebros": {"cerebros": [], "vazios": []},
    "estruturas_buscar": {"estruturas": [], "total_candidatas": 0, "ranking": "texto_simples"},
    "pesquisas": {"pesquisas": []},
    "virais": {"virais": []},
    "desempenho": {"janela_dias": 30, "posts_publicados": [], "conta": None,
                   "metricas_por_post": {"disponivel": False, "motivo": "sem_tabela_de_metricas_por_post"},
                   "avisos": ["sem_snapshots_da_conta_na_janela"]},
    "voz_amostras": {"amostras": [], "motivo": "sem_transcricoes_da_marca"},
    "treinamentos": {"treinamentos": []},
}


# ── the call journal ────────────────────────────────────────────────────────


def contexto_de_avaliacao(fixture: Mapping[str, Any]) -> ChannelContexto | None:
    """The SW-rendered turn context of the eval world: ``fixture.origem`` (``codigo_imovel_campanha`` / ``canal_origem``)
    is what an ad lead carries on ``estado.origem``, so the state block shows the campaign code and
    ``oferecer_imoveis modo=campanha`` resolves it against the case's catalogue. No ``origem`` -> ``None`` (the world
    stays exactly what it was: no SW context). The keys are validated by the roteiro validator AND here (fail closed:
    ``ContextoOrigem`` forbids unknown keys, an invalid fixture is an ``erro`` run, never a silently origin-less lead)."""
    origem = fixture.get("origem")
    if origem is None:
        return None
    return ChannelContexto.model_validate({
        "hash": "0" * 64, "agora": datetime.now(timezone.utc).isoformat(), "fuso": "America/Sao_Paulo",
        "estado": {"interacao_id": str(uuid4()), "encerrado": False, "origem": origem},
    })


def contexto_de_retomada(fixture: Mapping[str, Any], retomada: Retomada) -> ChannelContexto:
    """The SW-rendered context of a follow-up turn: the world's own context (``fixture.origem``) plus the flavour that
    triggered it (``estado.reengajamento``) and SW's template text (``texto_base``, rewritten in the agent's voice)."""
    estado: dict[str, Any] = {
        "interacao_id": str(uuid4()), "encerrado": False, "reengajamento": retomada.tier,
        "reescrever": retomada.texto_base is not None}
    if retomada.texto_base is not None:
        estado["texto_base"] = retomada.texto_base
    if fixture.get("origem") is not None:
        estado["origem"] = fixture["origem"]
    return ChannelContexto.model_validate({
        "hash": "0" * 64, "agora": datetime.now(timezone.utc).isoformat(), "fuso": "America/Sao_Paulo", "estado": estado})


class _Diario:
    """What the toolset was asked to do in the current turn (the runtime's tool events carry no arguments)."""

    def __init__(self) -> None:
        self.chamadas: list[ToolCall] = []

    def limpar(self) -> None:
        self.chamadas = []


def _com_diario(inner_factory: Callable[[Any, Any], LlmToolset | None], diario: _Diario):
    def factory(spec: Any, ctx: Any) -> LlmToolset | None:
        toolset = inner_factory(spec, ctx)
        if toolset is None:
            return None
        handler = toolset.handler

        async def _registrando(call: Any) -> ToolResult:
            res = handler(call)
            if hasattr(res, "__await__"):
                res = await res
            ok = not res.is_error
            try:
                corpo = json.loads(res.content)
                if isinstance(corpo, dict) and corpo.get("ok") is False:
                    ok = False
            except (TypeError, ValueError):
                pass
            diario.chamadas.append(ToolCall(call.name, dict(call.arguments or {}), ok))
            return res

        return replace(toolset, handler=_registrando)

    return factory


# ── the world of one execution ──────────────────────────────────────────────


@dataclass
class _Mundo:
    org_id: UUID
    agent: Any
    version_id: UUID
    specs: dict[str, str]
    svc: turno_mod.ServicosCanal
    runtime: LlmToolRuntime
    bus: FakeRealtimeBus
    sw: FixtureSwClient
    diario: _Diario
    messages: FakeMessageStore
    conversations: FakeConversationStore
    threads: FakeThreadStore
    controles: FakeAgentControleStore
    leads: FakeLeadQualificacaoStore
    lead_externo: str
    channel_ref: dict[str, Any]
    #: The synthetic identity values of THIS execution (``[[cpf_sintetico_valido]]`` / ``[[email_sintetico]]``).
    sinteticos: Sinteticos = field(default_factory=Sinteticos)
    lead_ref_id: UUID | None = None
    concluido: bool = False
    turnos: int = 0
    #: What social-wiring would send with each turn (``estado.origem`` -> the campaign property); ``None`` = no origin.
    contexto: ChannelContexto | None = None
    #: the ``app``-channel conversation (the Diretor de Criacao): a plain ``chat`` row, created on the first turn
    conversa_app: Any = None


class LiveEvalTurnDriver:
    """Runs ONE inbound lead message at a time through the real turn path of the agent's current DRAFT.

    ``studio_store`` / ``catalog`` / ``padroes`` are the READ side (the definition, its knowledge index and the
    qualification standard); every per-thread store is created here, in memory, per execution.
    ``provider_impl`` (the seed's ``FakeProvider``) is the CI seam: with it the driver is ``fake``.
    ``key_resolver`` defaults to this org's own key only (``make_org_llm_key_resolver``): the eval org is the
    platform org that owns the definition, so that org needs its provider key.
    """

    def __init__(
        self, *, studio_store: Any, catalog: Any, padroes: Any, agent_key: str | None = None,
        key_resolver: Callable[[str, UUID], str | None] | None = None, provider_impl: Any | None = None,
        skills_factory: Any | None = None, tools_factory: Callable[[Any, Any], Any] | None = None,
        daily_cap_usd: float = 0.0, conformidade: Any | None = None, metricas: Any | None = None,
    ) -> None:
        self._studio = studio_store
        self._catalog = catalog
        self._padroes = padroes
        self._agent_key = agent_key
        self._key_resolver = key_resolver
        self._provider_impl = provider_impl
        self._skills_factory = skills_factory
        self._tools_factory = tools_factory or make_channel_tools_factory()
        self._daily_cap = daily_cap_usd
        #: READ side of the conformance config (rules + abuse limits of the definition's row); copied into the
        #: per-execution Fake so the suite runs under the rules that run in production. ``None`` = code defaults.
        self._conformidade = conformidade
        #: ``agents.turn_metrics`` store: every eval turn books its cost / speed / size tagged ``origem='eval'``.
        self._metricas = metricas
        self._mundo: _Mundo | None = None
        self._modelo: str | None = None
        self._temperatura: float | None = None
        self._historico: int | None = None

    def definir_agente(self, agent_key: str) -> None:
        """The agent this run evaluates (the suite route sets it from its path -- no agent key lives in code); a
        fixture's own ``agent_key`` still wins per thread."""
        self._agent_key = agent_key

    def definir_modelo(self, modelo: str | None) -> None:
        """Run the turns on ``modelo`` instead of the version's (the cheaper-iteration override; the hash is unaffected)."""
        self._modelo = modelo

    def definir_temperatura(self, temperatura: float | None) -> None:
        """A/B knob: overrides the version's temperature for this driver's turns (``None`` = the version's own)."""
        self._temperatura = temperatura

    def definir_historico(self, mensagens: int | None) -> None:
        """A/B knob: how many history messages the turn's runtime reads (``None`` = the setting)."""
        self._historico = mensagens

    @property
    def tipo(self) -> str:
        return "live" if self._provider_impl is None else "fake"

    def nova_execucao(self) -> None:
        """A fresh thread: drop the whole in-memory world."""
        self._mundo = None

    def preflight(self) -> None:
        """Compile the agent's turn once (the SAME ``preparar`` every case runs) and raise :class:`TurnoRecusado` with the reason
        when it cannot start -- so a run is refused BEFORE it is booked, never discovered 46 times at 350 ms each."""
        m = self._montar(ThreadState())
        turno_mod.preparar(m.svc, m.org_id, m.agent, versao=m.version_id, specs=m.specs, sem_padrao_ok=True)

    # ── world construction ──

    def _montar(self, thread: ThreadState) -> _Mundo:
        key = thread.fixture.get("agent_key") or self._agent_key
        if not key:
            raise turno_mod.TurnoRecusado(409, "agente_nao_informado", "A avaliação não indica qual agente executar.")
        key = str(key)
        definicao = self._studio.get_platform_definition(key)
        if definicao is None:
            raise turno_mod.TurnoRecusado(409, "agente_nao_encontrado", "O agente da avaliação não existe.")
        org_id = definicao.org_id
        draft = self._studio.get_draft(org_id, definicao.id)
        if draft is None:
            raise turno_mod.TurnoRecusado(409, "no_draft", "O agente não tem rascunho para avaliar.")
        declaradas = efetivo(self._studio).list_spec_defs(org_id, draft.id)
        specs = specs_de_avaliacao(declaradas, thread.fixture.get("specs"))
        for ausente in thread.fixture.get("specs_ausentes") or ():  # a case that tests the org NOT having filled a spec
            specs.pop(str(ausente), None)
        messages, conversations = FakeMessageStore(), FakeConversationStore()
        threads, controles = FakeThreadStore(conversations), FakeAgentControleStore()
        leads = FakeLeadQualificacaoStore()
        ident = IdentificacaoService(FakeIdentificacaoStore(), IdentCipher(Fernet.generate_key()))
        qual = QualificacaoService(self._padroes, leads, identificacao=ident)
        sw = FixtureSwClient(thread.catalogo, criacao=thread.fixture.get("criacao"))
        # the generic offer tools read the SAME synthetic catalogue (the eval world never builds a real adapter)
        catalogo = FixtureCatalogo(thread.catalogo)
        diario = _Diario()
        runtime = LlmToolRuntime(
            messages=messages,
            key_resolver=self._key_resolver or _chave_do_org(),
            limiter=LlmTurnLimiter(2),
            budget_guard=make_budget_guard(messages=messages, daily_cap_usd=self._daily_cap),
            tools_factory=_com_diario(self._tools_factory, diario),
            provider_impl=self._provider_impl,
            history_messages=self._historico or int(getattr(settings, "llm_history_messages", 40) or 40),
            max_iterations=int(getattr(settings, "llm_max_tool_iterations", 6) or 6),
        )
        conformidade = self._conformidade_do_mundo(org_id, definicao.id)
        svc = turno_mod.ServicosCanal(
            studio_store=self._studio, catalog=self._catalog, conversations=conversations, messages=messages,
            threads=threads, controles=controles, conformidade=conformidade, qual=qual,
            padroes=self._padroes, ident=ident, sw=sw, catalogo_fixo=catalogo, skills_factory=self._skills_factory,
            # an eval never notifies a real owner; the world org has a synthetic admin so a notice lands in the Fake
            # (a Fake with no recipients made every eval opt-out log a failed notification)
            notificacoes=FakeNotificationSink(org_admins={org_id: [str(UUID(int=0xE7A1))]}),
            # the channel route always wires an alert store; without one ``sinalizar_alerta`` is not offered and the
            # ``info_indisponivel`` alert is never raised, so the suite would judge a toolset prod does not run
            alertas=FakeThreadAlertaStore(), metricas=self._metricas,
        )
        controles.set(org_id, definicao.id, modo=str(thread.fixture.get("modo") or "ligado"))
        externo = f"eval-{uuid4()}"
        return _Mundo(
            contexto=contexto_de_avaliacao(thread.fixture),
            org_id=org_id, agent=definicao, version_id=draft.id, specs=specs, svc=svc, runtime=runtime,
            bus=FakeRealtimeBus(), sw=sw, diario=diario, messages=messages, conversations=conversations,
            threads=threads, controles=controles, leads=leads, lead_externo=externo,
            channel_ref={"connection_id": str(UUID(int=1)), "chat_id": externo},
        )

    def _conformidade_do_mundo(self, org_id: UUID, agent_id: UUID) -> FakeConformidadeStore:
        """A per-execution Fake carrying the REAL rules (active, policy, parameters, correction text key) and abuse
        limits configured for the definition's row. A real-store read that fails is not hidden behind defaults:
        the suite would then test rules that do not run in production, so the error propagates (run -> ``erro``)."""
        fake = FakeConformidadeStore()
        if self._conformidade is None:
            return fake
        for regra, cfg in self._conformidade.regras(org_id, agent_id).items():
            fake.definir_regra(
                org_id, agent_id, regra, ativo=cfg.ativo, politica=cfg.politica,
                mensagem_correcao_texto_chave=cfg.mensagem_correcao_texto_chave, parametros=dict(cfg.parametros))
        lim = self._conformidade.limites(org_id, agent_id)
        fake.definir_limites(org_id, agent_id, **{f: getattr(lim, f) for f in lim.__dataclass_fields__})
        return fake

    def _semear(self, m: _Mundo, estado: Estado) -> None:
        """The roteiro's starting estado (criteria already recorded, offer batches already made) into the lead
        store, so the real engine sees it. The first turn creates the thread; the lead ref exists by now."""
        if not estado.criterios and not estado.lotes:
            return
        padrao = turno_mod.padrao_do_turno(m.svc, turno_mod.resolve_agent_for_org(
            m.svc.studio_store, m.org_id, m.agent.key, versao=m.version_id), sem_padrao_ok=True)
        if estado.criterios:
            m.leads.adicionar_registros(
                m.org_id, m.lead_ref_id, agent_id=m.agent.id, versao_id=padrao.id, thread_id=None, message_id=None,
                registros=[Registro(k, v, "migracao") for k, v in estado.criterios.items()])
        for n, lote in enumerate(estado.lotes, start=1):
            for codigo in lote:
                m.leads.adicionar_evento(
                    m.org_id, m.lead_ref_id, agent_id=m.agent.id, thread_id=None,
                    evento=EventoImovel(codigo, "oferecido", "similar", lote=n))

    # ── one turn ──

    async def executar_turno(self, thread: ThreadState, mensagem_lead: str) -> TurnOutcome:
        with eval_scope():  # a Real notifier reached from here refuses (app.notifications.EvalSideEffectRefused)
            return await self._executar_turno(thread, mensagem_lead)

    async def _executar_turno(self, thread: ThreadState, mensagem_lead: str) -> TurnOutcome:
        if self._mundo is None:
            self._mundo = self._montar(thread)
        m = self._mundo
        if agente_aceita_canal_app(m.agent.key):
            return await self._executar_turno_app(m, mensagem_lead)
        agora = datetime.now(timezone.utc)
        m.diario.limpar()
        # The roteiro carries TOKENS where the lead types identity data (fixtures never hold a CPF/email, Meta 4.7);
        # the value is generated per execution and only ever lives in this in-memory world.
        mensagem_lead = m.sinteticos.substituir(mensagem_lead)

        ctl = aplicar_controles(
            org_id=m.org_id, agent_id=m.agent.id, gatilho="mensagem", channel=_CANAL, channel_ref=m.channel_ref,
            controles=m.controles, conversations=m.conversations, threads=m.threads,
            lead=LeadIdentidade(ref=m.lead_externo), contact={"display_name": "Lead de teste"},
            version_id=m.version_id, messages=m.messages, agora=agora)
        th = ctl.thread
        if th is not None and m.lead_ref_id is None:
            m.lead_ref_id = th.lead_ref_id
            self._semear(m, thread.estado)
        if not ctl.prosseguir or th is None:
            if th is not None and ctl.status not in turno_mod.STATUS_RECUSA_SEM_OPT_OUT:
                # the SAME step the channel route runs before answering a refusal: a stop word is honoured in EVERY
                # conversation state (a paused / handed-over participant included), so the eval world must too
                feito = await self._opt_out_em_recusa(m, th, ctl, mensagem_lead)
                if feito is not None:
                    return self._outcome(m, th, feito)
            return TurnOutcome(
                estado=self._estado(m), violacoes=(Violation("sem_turno", ctl.status),),
                participante_estado=self._participante_estado(m, th), valores_terceiros=m.sinteticos.terceiros())

        m.messages.add(m.org_id, th.id, "user", mensagem_lead, lead_ref_id=th.lead_ref_id)
        m.conversations.touch_lead_message(m.org_id, th.id)
        tripped = turno_mod.limite_atingido(m.svc, m.org_id, th.id, m.agent.id, agora)
        if tripped is not None:
            return TurnOutcome(
                estado=self._estado(m), violacoes=(Violation("limite_atingido", tripped),),
                participante_estado=self._participante_estado(m, th), valores_terceiros=m.sinteticos.terceiros())

        prep = turno_mod.preparar(m.svc, m.org_id, m.agent, versao=m.version_id, specs=m.specs, sem_padrao_ok=True)
        if self._modelo or self._temperatura is not None:  # cheaper / A-B iteration; never changes the compiled hash
            prep = replace(prep, spec=replace(
                prep.spec, model=self._modelo or prep.spec.model,
                temperature=prep.spec.temperature if self._temperatura is None else self._temperatura))
        await m.runtime.preflight(prep.spec.provider, m.org_id)
        slot = m.runtime.try_reserve()
        if slot is None:
            raise turno_mod.TurnoRecusado(429, "capacidade", "Capacidade esgotada.")
        rascunhos: list[dict[str, Any]] = []
        try:
            res = await turno_mod.executar(
                svc=m.svc, prep=prep, agent=m.agent, org_id=m.org_id, thread=th, runtime=m.runtime, slot=slot,
                bus=m.bus, contexto=m.contexto, gatilho="mensagem", lote_lead=[mensagem_lead], ultima_resposta_em=agora,
                agora=agora, nota_caso=thread.contexto_caso, origem="eval", rascunhos_bloqueados=rascunhos)
        finally:
            await slot.release()
        return self._outcome(m, th, res, tentativas_bloqueadas=tuple(rascunhos))

    async def _opt_out_em_recusa(self, m: _Mundo, th: Any, ctl: Any, mensagem_lead: str) -> Any:
        """``turno.opt_out_em_conversa_recusada`` over the eval world (None when the message is no stop word)."""
        prep = None  # agent off (control mode or platform kill): nothing compiles, nothing is sent -- as channels_router
        if ctl.status not in (STATUS_AGENTE_DESLIGADO, STATUS_AGENTE_DESLIGADO_PLATAFORMA):
            try:
                prep = turno_mod.preparar(
                    m.svc, m.org_id, m.agent, versao=m.version_id, specs=m.specs, sem_padrao_ok=True)
            except turno_mod.TurnoRecusado:
                prep = None  # the agent cannot compile: the opt-out still stands, nothing is sent (as in production)
        return await turno_mod.opt_out_em_conversa_recusada(
            svc=m.svc, prep=prep, agent=m.agent, org_id=m.org_id, thread=th, lote_lead=[mensagem_lead],
            participante=ctl.participante)

    async def _executar_turno_app(self, m: _Mundo, texto: str) -> TurnOutcome:
        """One ``app``-channel turn (the Diretor de Criacao): the SAME steps as ``app.criacao.canal_app`` minus what an
        eval world has no use for (token, idempotency ledger, brand-ownership read): the draft compiled, the criacao
        toolset over the fixture tenant, the runtime with the real model. None of the lead pipeline runs (no lead, no
        qualification, no hand-off) -- exactly as in production."""
        from app.criacao.ferramentas import CriacaoTurno

        m.diario.limpar()
        marca_id = UUID(int=1)
        if m.conversa_app is None:
            m.conversa_app = m.conversations.create_channel(
                m.org_id, m.agent.id, CANAL_APP, {"connection_id": str(marca_id), "chat_id": m.lead_externo}, None,
                version_id=m.version_id, tipo="chat")
        conv = m.conversa_app
        m.messages.add(m.org_id, conv.id, "user", texto)
        prep = turno_mod.preparar(m.svc, m.org_id, m.agent, versao=m.version_id, specs=m.specs, sem_padrao_ok=True)
        if self._modelo or self._temperatura is not None:
            prep = replace(prep, spec=replace(
                prep.spec, model=self._modelo or prep.spec.model,
                temperature=prep.spec.temperature if self._temperatura is None else self._temperatura))
        conteudo = prep.compiled.conteudo
        if conteudo is None:
            raise turno_mod.TurnoRecusado(409, "conteudo_incompleto", "O conteúdo do agente está incompleto.")
        await m.runtime.preflight(prep.spec.provider, m.org_id)
        slot = m.runtime.try_reserve()
        if slot is None:
            raise turno_mod.TurnoRecusado(429, "capacidade", "Capacidade esgotada.")
        turno = CriacaoTurno(org_id=m.org_id, marca_id=marca_id, sw=m.sw, conteudo=conteudo)
        ctx = TurnContext(
            org_id=m.org_id, conversation_id=conv.id, requested_by=service_principal_id(m.agent.id),
            instance_id="eval", sdk_session_id=None, julia=turno,
            resposta_fallback=conteudo.texto("runtime.resposta_fallback").strip())
        textos: list[str] = []
        custo: float | None = None
        try:
            async for event in m.runtime.run_turn(prep.spec, ctx, "", None, slot=slot):
                kind, evt = event["event"], event.get("payload") or {}
                if kind == "message.new":
                    textos.append(evt.get("texto", ""))
                elif kind == "session.status":
                    custo = evt.get("custo_usd")
        finally:
            await slot.release()
        texto_final = "\n\n".join(t for t in textos if t and t.strip())
        if texto_final.strip():
            m.messages.add(m.org_id, conv.id, "assistant", texto_final, agent_id=m.agent.id)
        m.turnos += 1
        return TurnOutcome(
            bolhas=tuple(_bolhas(texto_final)), ferramentas=tuple(m.diario.chamadas), estado=Estado(),
            custo_usd=custo, texto=texto_final, resultados_ferramentas=tuple(turno.resultados),
            valores_terceiros=m.sinteticos.terceiros(),
        )

    def _outcome(self, m: _Mundo, th: Any, res: Any, **extra: Any) -> TurnOutcome:
        m.turnos += 1
        m.concluido = m.concluido or any(a["type"] == "lead_pronto" for a in res.actions)
        handoffs = m.threads.list_handoffs(m.org_id, th.id)
        h = handoffs[-1] if handoffs else None
        return TurnOutcome(
            bolhas=tuple(_bolhas(res.partes_texto)),
            ferramentas=tuple(m.diario.chamadas),
            acoes=tuple(a["type"] for a in res.actions),
            acoes_detalhe=tuple(dict(a) for a in res.actions),
            participante_estado=self._participante_estado(m, th),
            valores_terceiros=m.sinteticos.terceiros(),
            estado=self._estado(m),
            handoff=(
                Handoff(
                    para=h.para.papel or str(h.para.agent_id or h.para.user_id), tipo=h.para.tipo,
                    motivo_codigo=h.motivo_codigo)
                if h is not None else None),
            violacoes=tuple(Violation(v.regra, "bloqueada" if v.bloqueada else v.politica) for v in res.violacoes),
            custo_usd=res.usage.get("custo_usd"),
            **extra,
        )

    async def executar_retomada(self, thread: ThreadState, retomada: Retomada) -> TurnOutcome:
        with eval_scope():
            return await self._executar_retomada(thread, retomada)

    async def _executar_retomada(self, thread: ThreadState, retomada: Retomada) -> TurnOutcome:
        """ONE follow-up turn through the real path: ``gatilho=reengajamento``, no lead message, no abuse-limit check
        (the channel route skips it for this trigger too), the flavour in ``estado.reengajamento``. The controls decide
        whether it runs; a refusal is reported as ``retomada_status`` (``reengajamento_ignorado``), never as a pass."""
        exigir_cap_semeavel(retomada)
        if self._mundo is None:
            self._mundo = self._montar(thread)
        m = self._mundo
        agora = datetime.now(timezone.utc)
        m.diario.limpar()
        ctl = aplicar_controles(
            org_id=m.org_id, agent_id=m.agent.id, gatilho="reengajamento", channel=_CANAL, channel_ref=m.channel_ref,
            controles=m.controles, conversations=m.conversations, threads=m.threads,
            lead=LeadIdentidade(ref=m.lead_externo), contact={"display_name": "Lead de teste"},
            version_id=m.version_id, messages=m.messages, agora=agora)
        th = ctl.thread
        if not ctl.prosseguir or th is None:
            return TurnOutcome(
                estado=self._estado(m), participante_estado=self._participante_estado(m, th),
                valores_terceiros=m.sinteticos.terceiros(), retomada_status=ctl.status, retomada_tier=retomada.tier)
        contexto = contexto_de_retomada(thread.fixture, retomada)
        prep = turno_mod.preparar(m.svc, m.org_id, m.agent, versao=m.version_id, specs=m.specs, sem_padrao_ok=True)
        if self._modelo or self._temperatura is not None:
            prep = replace(prep, spec=replace(
                prep.spec, model=self._modelo or prep.spec.model,
                temperature=prep.spec.temperature if self._temperatura is None else self._temperatura))
        await m.runtime.preflight(prep.spec.provider, m.org_id)
        slot = m.runtime.try_reserve()
        if slot is None:
            raise turno_mod.TurnoRecusado(429, "capacidade", "Capacidade esgotada.")
        try:
            res = await turno_mod.executar(
                svc=m.svc, prep=prep, agent=m.agent, org_id=m.org_id, thread=th, runtime=m.runtime, slot=slot,
                bus=m.bus, contexto=contexto, gatilho="reengajamento", lote_lead=[], ultima_resposta_em=agora,
                agora=agora, nota_caso=thread.contexto_caso, origem="eval")
        finally:
            await slot.release()
        return self._outcome(m, th, res, retomada_status=ctl.status, retomada_tier=retomada.tier)

    @staticmethod
    def _participante_estado(m: _Mundo, th: Any) -> str | None:
        """The agent's participant state in the thread AFTER any turn outcome, served or not (read from the
        thread store). ``None`` only when no thread exists (a control that refuses before one is created)."""
        if th is None:
            return None
        p = m.threads.get_participante(m.org_id, th.id, m.agent.id)
        return p.estado if p is not None else None

    def _estado(self, m: _Mundo) -> Estado:
        """The estado AFTER the turn, read from the engine's stores (never from what the model said)."""
        if m.lead_ref_id is None:
            return Estado()
        r = turno_mod.resolve_agent_for_org(m.svc.studio_store, m.org_id, m.agent.key, versao=m.version_id)
        padrao = turno_mod.padrao_do_turno(m.svc, r, sem_padrao_ok=True)
        e = m.svc.qual.avaliar(
            m.org_id, m.lead_ref_id, padrao.id, turno_mod.escopo_de(m.agent), turno_mod.LeadSinais())
        lotes: dict[int, list[str]] = {}
        for ev in m.svc.qual.eventos(m.org_id, m.lead_ref_id):
            if ev.evento == "oferecido" and ev.lote is not None:
                lotes.setdefault(ev.lote, []).append(ev.codigo_imovel)
        return Estado(
            estagio=e.estagio,
            criterios={k: v for k, v in e.valores.items()},
            lotes=tuple(tuple(lotes[n]) for n in sorted(lotes)),
            identificacao_faltando=tuple(e.identificacao_faltando),
            concluido=m.concluido,
        )


def _bolhas(texto: str) -> list[str]:
    from app.channels.bubbles import split_into_bubbles

    return split_into_bubbles(texto) if texto.strip() else []


def _chave_do_org():
    from app.credentials.org_keys import make_org_llm_key_resolver

    return make_org_llm_key_resolver()


def make_live_eval_driver_factory(
    *, studio_store: Any = None, catalog: Any = None, padroes: Any = None, **kw: Any,
) -> Callable[[], LiveEvalTurnDriver]:
    """The nullary factory ``configure_eval_turn_driver`` takes. Collaborators default to the product's
    production factories, resolved at call time (never at import)."""

    def _factory() -> LiveEvalTurnDriver:
        from app.qualificacao.store import get_padrao_store
        from app.stores.conformidade import get_conformidade_store
        from app.stores.studio_definitions import get_studio_definition_store
        from app.stores.turn_metrics import get_turn_metrics_store
        from app.stores.studio_knowledge import get_studio_knowledge_store
        from app.studio.catalog import StoreKnowledgeCatalog
        from app.dependencies import get_skills_factory_dep

        # the eval world serves the SAME skill source as the channel: the pinned shared-library skills. Without it
        # ``abrir_skill`` found nothing for a library-pinned agent, so a case judged a turn production never has (JL-021)
        kw.setdefault("skills_factory", get_skills_factory_dep())
        return LiveEvalTurnDriver(
            studio_store=studio_store or get_studio_definition_store(settings),
            catalog=catalog or StoreKnowledgeCatalog(get_studio_knowledge_store(settings)),
            padroes=padroes or get_padrao_store(settings),
            **{"conformidade": get_conformidade_store(settings), "metricas": get_turn_metrics_store(settings), **kw},
        )

    return _factory
