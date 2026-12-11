"""One streamed turn of Bia (CONTRACT §5): the ``app`` channel of the Assistant's internal agent.

Two phases, so a refusal is an ordinary HTTP error and not a half-opened stream:

1. :func:`preparar_turno` -- everything that can refuse BEFORE the first frame (owner, switch, cap, content, slot, turn lock).
   It returns a :class:`TurnoBia` holding the lock and the slot, or raises :class:`BiaRecusa` / ``HTTPException``.
2. :meth:`TurnoBia.quadros` -- the SSE frames (``ferramenta`` / ``delta`` / ``proposta`` / ``mensagem`` / ``titulo`` /
   ``done`` | ``erro``), always releasing the lock and the slot.

Safety posture: the capability stays in the executor (never in a prompt, frame, log or error); every tool result is data in a
fence; the answer goes through the egress filter and a canary check BEFORE it is shown or stored, so what is shown is what is
stored; the only writes are deferred proposals a human approves. A turn never reaches social-wiring, criacao or any other
client: the executor holds the BFF callback and this agent's own stores, nothing else."""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import secrets
import time
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from noctusai_lib.integrations.llm import ChatMessage
from noctusai_lib.integrations.llm.tool_calling import ToolResult

from app.assistente_interno import quadros as Q
from app.assistente_interno.custos import BiaRecusa, checar_orcamento, registrar_passo
from app.assistente_interno.ferramentas import MAX_ITERACOES, EventosSeguranca, ExecutorBia
from app.assistente_interno.modelo import ModeloPort, Passo
from app.assistente_interno.raspador import mascarar, primeiro_nome
from app.assistente_interno.repositorio import BiaRepositorio, ConversaBia
from app.assistente_interno.saida import FiltroSaida
from app.schemas.channels import BiaTurnoRequest

logger = logging.getLogger(__name__)

__all__ = ["BiaRecusa", "DepsBia", "TurnoBia", "preparar_turno", "TEXTOS_EXIGIDOS"]

TEXTOS_EXIGIDOS = ("bia.regra_dados_externos", "bia.cabecalho_contexto", "bia.triagem_sistema")
TOTAL_S = 120.0
PRIMEIRO_QUADRO_S = 20.0
PING_S = 15.0
CHUNK = 24
HISTORICO = 20
CAPABILITY_AUD = "agents-bia-tools"
CAPABILITY_ISS = "assistant-bia"
AGENT_KEY = "bia"


@dataclass
class DepsBia:
    repo: BiaRepositorio
    svc: Any  # ServicosCanal (studio store, catalog, ...): used only to compile the published version
    runtime: Any  # preflight / try_reserve of the LLM runtime
    eventos: EventosSeguranca
    sink: Any | None
    modelo_factory: Callable[[Any, BiaTurnoRequest], ModeloPort]
    cliente: Any  # ClienteFerramentas
    instancia: str
    teto_usd: float
    agora: Callable[[], float] = time.time


# ── capability: a sanity check (the BFF is the verifier of record) ────────────


def _claims(capability: str) -> dict[str, Any]:
    try:
        corpo = capability.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(corpo + "=" * (-len(corpo) % 4)))
    except (IndexError, ValueError):
        raise BiaRecusa(403, "capability_invalida", "Capacidade inválida.") from None


def conferir_capability(req: BiaTurnoRequest, agora: float) -> None:
    """The capability must be THIS turn's (aud, agent, org, conversation, turn, user) and unexpired. The signature is the
    BFF's to check (it mints and verifies); this refuses a token that is plainly for another agent / turn before any work."""
    c = _claims(req.capability)
    aud = c.get("aud")
    ok = (
        c.get("agent") == AGENT_KEY and c.get("iss") == CAPABILITY_ISS
        and (aud == CAPABILITY_AUD or (isinstance(aud, list) and CAPABILITY_AUD in aud))
        and c.get("org") == str(req.org_id) and c.get("conv") == str(req.conversa_id)
        and c.get("turn") == str(req.turn_id) and c.get("sub") == str(req.usuario_id)
        and isinstance(c.get("exp"), (int, float)) and c["exp"] > agora
    )
    if not ok:
        raise BiaRecusa(403, "capability_invalida", "Capacidade inválida para este turno.")


# ── prompt assembly ────────────────────────────────────────────────────────────


def _bloco_contexto(req: BiaTurnoRequest, cabecalho: str, canario: str) -> str:
    ca = req.contexto_app
    corpo: dict[str, Any] = {"estado": ca.estado}
    if ca.tela:
        corpo["tela"] = {"tipo": ca.tela.tipo, "id": str(ca.tela.id) if ca.tela.id else None}
    if ca.rotulo:
        corpo["rotulo"] = mascarar(ca.rotulo, limite=200)
    if ca.retrato:
        r = ca.retrato
        corpo["retrato"] = {k: v for k, v in {
            "numero": r.numero, "etapa": r.etapa, "situacao": r.situacao,
            "atualizado_em": r.atualizado_em.isoformat() if r.atualizado_em else None, "n_pendencias": r.n_pendencias,
            "participantes": [{"papel": p.papel, "primeiro_nome": primeiro_nome(p.primeiro_nome), "origem": "externo"}
                              for p in r.participantes],
        }.items() if v not in (None, [])}
    if ca.tela_anterior:
        corpo["tela_anterior"] = {"tipo": ca.tela_anterior.tipo, "id": str(ca.tela_anterior.id) if ca.tela_anterior.id else None}
    return (f"{cabecalho.strip()}\n<dados fonte=\"contexto_app\" confianca=\"sistema\">\n"
            f"{json.dumps(corpo, ensure_ascii=False, separators=(',', ':'))}\n</dados>\n<marcador>{canario}</marcador>")


def _titulo_provisorio(texto: str) -> str:
    limpo = mascarar(texto, limite=200)
    if len(limpo) <= 60:
        return limpo
    return limpo[:60].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


# ── phase 1: everything that can refuse before the first frame ───────────────────


async def preparar_turno(
    req: BiaTurnoRequest, *, org_id: UUID, agent: Any, deps: DepsBia, x_turn_id: str | None,
) -> "TurnoBia":
    from app.channels import turno as turno_mod
    from app.runtime.errors import LlmRuntimeError

    if req.org_id != org_id:
        raise BiaRecusa(403, "org_divergente", "A organização do corpo não é a do token.")
    if x_turn_id is not None and x_turn_id != str(req.turn_id):
        raise BiaRecusa(422, "turn_id_divergente", "O turno do cabeçalho não é o do corpo.")
    conferir_capability(req, deps.agora())
    repo = deps.repo
    try:
        ligada = await asyncio.to_thread(repo.ligada, org_id)
    except Exception as exc:  # noqa: BLE001 -- an unreadable switch is OFF: fail closed
        logger.exception("agents.bia.interruptor_ilegivel org_id=%s", org_id)
        raise BiaRecusa(503, "bia_desligada", "A Bia está desligada.") from exc
    if not ligada:
        raise BiaRecusa(503, "bia_desligada", "A Bia está desligada.")

    conv = await asyncio.to_thread(repo.conversa, org_id, req.conversa_id)
    if conv is not None and conv.usuario_dono != req.usuario_id:  # not yours = not found; no tool ever runs
        raise BiaRecusa(404, "conversa_nao_encontrada", "Conversa não encontrada.")
    if conv is not None and await asyncio.to_thread(
            repo.mensagem_do_cliente, org_id, req.usuario_id, req.conversa_id, req.mensagem_usuario_id):
        raise BiaRecusa(409, "mensagem_ja_recebida", "Esta mensagem já foi recebida.")

    await checar_orcamento(repo, org_id, deps.teto_usd, deps.sink)

    try:
        prep = turno_mod.preparar(deps.svc, org_id, agent, sem_padrao_ok=True)
    except turno_mod.TurnoRecusado as exc:
        raise BiaRecusa(exc.status, exc.codigo, exc.detalhe) from exc
    conteudo = prep.compiled.conteudo
    if conteudo is None or any(not conteudo.texto(k).strip() for k in TEXTOS_EXIGIDOS):
        raise BiaRecusa(409, "conteudo_incompleto", "O conteúdo da Bia está incompleto.")
    try:
        await deps.runtime.preflight(prep.spec.provider, org_id)
    except LlmRuntimeError as exc:
        from app.routers.conversations_router import _llm_http

        raise _llm_http(exc) from exc
    slot = deps.runtime.try_reserve()
    if slot is None:
        raise BiaRecusa(429, "capacidade", "Capacidade esgotada. Tente novamente em instantes.", {"Retry-After": "10"})

    adquirido = False
    try:
        nova = conv is None
        if nova:
            conv = await asyncio.to_thread(
                repo.criar_conversa, org_id, req.usuario_id, req.conversa_id, agent.id, prep.r.versao.id,
                _origem(req))
        assert conv is not None
        adquirido = await asyncio.to_thread(
            repo.tentar_turno, org_id, req.conversa_id, deps.instancia, int(TOTAL_S) * 2)
        if not adquirido:
            raise BiaRecusa(409, "turno_em_andamento", "Já existe um turno em andamento nesta conversa.")
    except BaseException:
        if adquirido:
            await asyncio.to_thread(repo.soltar_turno, org_id, req.conversa_id, deps.instancia)
        await slot.release()
        raise
    return TurnoBia(req=req, org_id=org_id, agent=agent, deps=deps, prep=prep, conteudo=conteudo, conv=conv, nova=nova, slot=slot)


def _origem(req: BiaTurnoRequest) -> dict[str, Any] | None:
    t = req.contexto_app.tela
    if req.contexto_app.estado != "anexado" or t is None:
        return None
    return {"tipo": t.tipo, "id": str(t.id) if t.id else None, "rotulo": mascarar(req.contexto_app.rotulo or "", limite=200)}


# ── phase 2: the stream ──────────────────────────────────────────────────────────


class _Pronto:
    __slots__ = ("valor",)

    def __init__(self, valor: Any) -> None:
        self.valor = valor


async def _com_ping(coro: Any, limite_s: float) -> AsyncIterator[Any]:
    """Await ``coro`` yielding a ping comment every 15 s; raises ``TimeoutError`` past ``limite_s``."""
    tarefa = asyncio.ensure_future(coro)
    inicio = time.monotonic()
    try:
        # poll-budget: in-process wait on one task, every 15 s; 0 calls/tick (no network, no DB); worst 5760/day per open turn; idle=event
        while True:
            restante = limite_s - (time.monotonic() - inicio)
            if restante <= 0:
                raise TimeoutError
            feitas, _ = await asyncio.wait({tarefa}, timeout=min(PING_S, restante))
            if feitas:
                yield _Pronto(tarefa.result())
                return
            if time.monotonic() - inicio < limite_s:
                yield Q.PING
    finally:
        if not tarefa.done():
            tarefa.cancel()


@dataclass
class TurnoBia:
    req: BiaTurnoRequest
    org_id: UUID
    agent: Any
    deps: DepsBia
    prep: Any
    conteudo: Any
    conv: ConversaBia
    nova: bool
    slot: Any
    _liberado: bool = field(default=False, init=False)

    async def liberar(self) -> None:
        if self._liberado:
            return
        self._liberado = True
        await asyncio.to_thread(self.deps.repo.soltar_turno, self.org_id, self.req.conversa_id, self.deps.instancia)
        await self.slot.release()

    # -- helpers
    def _canarios(self, deste_turno: str) -> list[str]:
        return [c for c in (self.prep.canario, self.prep.marcador, deste_turno) if c]

    def _mensagens(self, historico: list[Any], canario: str) -> list[ChatMessage]:
        c = self.conteudo
        msgs = [ChatMessage.system(self.prep.spec.prompt_append, cache=True),
                ChatMessage.system(c.texto("bia.regra_dados_externos").strip()),
                ChatMessage.system(_bloco_contexto(self.req, c.texto("bia.cabecalho_contexto"), canario))]
        for m in historico:
            msgs.append(ChatMessage.assistant(m.texto) if m.role == "assistant" else ChatMessage.user(m.texto))
        msgs.append(ChatMessage.user(self.req.texto))
        return msgs

    async def quadros(self) -> AsyncIterator[str]:
        """The turn's frames. The lock and the slot are released whatever happens (a closed connection included)."""
        repo, req, org = self.deps.repo, self.req, self.org_id
        emitidos: list[str] = []  # the exact deltas shown: what is stored is their concatenation
        mensagem_id: UUID | None = None
        erro: tuple[str, str, bool] | None = None
        interrompida = False
        saida_forcada: BaseException | None = None  # a cancel / close is re-raised AFTER the partial text is kept
        try:
            try:
                historico = await asyncio.to_thread(repo.mensagens, org, req.usuario_id, req.conversa_id, HISTORICO)
                await asyncio.to_thread(
                    repo.salvar_mensagem, org, req.usuario_id, req.conversa_id, "user", req.texto,
                    contexto_tela=_tela(req), mensagem_cliente_id=req.mensagem_usuario_id)
                async for item in self._rodar(historico, emitidos):
                    if isinstance(item, tuple):  # ("erro", code, detail, recuperavel)
                        erro = (item[1], item[2], item[3])
                    else:
                        yield item
            except (asyncio.CancelledError, GeneratorExit) as exc:
                interrompida = True
                saida_forcada = exc
            except BiaRecusa as exc:
                erro = (exc.codigo, exc.detalhe, False)
            except TimeoutError:
                erro = ("agente_tempo_esgotado", "A Bia demorou demais para responder.", True)
            except Exception:  # noqa: BLE001 -- a coded in-stream error; the cause is logged, never sent
                logger.exception("agents.bia.turno_falhou org_id=%s turn_id=%s", org, req.turn_id)
                erro = ("agente_indisponivel", "A Bia não conseguiu responder agora.", True)

            texto = "".join(emitidos)
            desfecho = None if (erro or interrompida) else ("respondida" if texto.strip() else "sem_resposta")
            meta = {"desfecho_ext": "interrompida" if interrompida else "erro", "codigo": erro[0] if erro else None} if (erro or interrompida) else None
            try:  # synchronous on purpose: this also runs when the client has gone and the task is being cancelled
                mensagem_id = repo.salvar_mensagem(
                    org, req.usuario_id, req.conversa_id, "assistant", texto, agent_id=self.agent.id, desfecho=desfecho,
                    meta=meta)
            except Exception:  # noqa: BLE001
                logger.exception("agents.bia.mensagem_nao_gravada org_id=%s turn_id=%s", org, req.turn_id)
                if not interrompida and erro is None:
                    erro = ("agente_indisponivel", "A Bia não conseguiu salvar a resposta.", True)
            if saida_forcada is not None:
                raise saida_forcada
            yield Q.quadro("mensagem", {"mensagem_id": str(mensagem_id) if mensagem_id else None,
                                        "desfecho": desfecho or ("interrompida" if interrompida else "erro")})
            if erro is None and mensagem_id is not None:
                titulo = await self._titulo()
                if titulo:
                    yield Q.quadro("titulo", {"conversa_id": str(req.conversa_id), "titulo": titulo, "origem": "sugerido"})
                yield Q.quadro("done", {"turn_id": str(req.turn_id)})
            else:
                code, detail, recuperavel = erro or ("agente_indisponivel", "A Bia não conseguiu responder agora.", True)
                yield Q.quadro("erro", {"code": code, "detail": detail, "recuperavel": recuperavel})
        finally:
            await asyncio.shield(self.liberar())

    async def _titulo(self) -> str | None:
        """A provisional title once, on the conversation's first turn, never over a name the person gave."""
        if not self.nova and self.conv.titulo:
            return None
        if self.conv.titulo_origem == "usuario":
            return None
        titulo = _titulo_provisorio(self.req.texto)
        if not titulo:
            return None
        gravado = await asyncio.to_thread(
            self.deps.repo.definir_titulo_sugerido, self.org_id, self.req.usuario_id, self.req.conversa_id, titulo)
        return titulo if gravado else None

    async def _rodar(self, historico: list[Any], emitidos: list[str]) -> AsyncIterator[Any]:
        req, org, repo = self.req, self.org_id, self.deps.repo
        canario = "cn-" + secrets.token_hex(8)
        canarios = self._canarios(canario)
        modelo = self.deps.modelo_factory(self.prep, req)
        executor = ExecutorBia(
            org_id=org, usuario_id=req.usuario_id, conversa_id=req.conversa_id, turn_id=str(req.turn_id),
            capability=req.capability, ferramentas_url=req.ferramentas_url, conteudo=self.conteudo, repo=repo,
            cliente=self.deps.cliente, modelo=modelo, eventos=self.deps.eventos)
        specs = executor.specs()
        mensagens = self._mensagens(historico, canario)
        filtro = FiltroSaida()
        inicio = time.monotonic()
        primeiro = True
        chamada = 0
        for it in range(MAX_ITERACOES + 1):
            restante = TOTAL_S - (time.monotonic() - inicio)
            limite = min(restante, PRIMEIRO_QUADRO_S) if primeiro else restante
            passo: Passo | None = None
            async for x in _com_ping(modelo.passo(mensagens, specs if it < MAX_ITERACOES else []), limite):
                if isinstance(x, _Pronto):
                    passo = x.valor
                else:
                    yield x
            assert passo is not None
            chamada += 1
            await registrar_passo(repo, org, origem="turno", correlation_id=str(req.turn_id), chamada=chamada, passo=passo)
            if passo.texto:
                bloqueado = False
                async for q in self._emitir(passo.texto, filtro, canarios, emitidos):
                    if q is None:
                        bloqueado = True
                    else:
                        primeiro = False
                        yield q
                if bloqueado:
                    yield ("erro", "saida_bloqueada", "A resposta foi bloqueada por segurança.", False)
                    return
            if not passo.chamadas or it >= MAX_ITERACOES:
                return
            mensagens.append(passo.assistente)
            for call in passo.chamadas:
                oferecida = call.name in executor.oferecidas
                rotulo = Q.ROTULOS_FERRAMENTA.get(call.name, "")
                if oferecida:
                    primeiro = False
                    yield Q.quadro("ferramenta", {"chamada_id": call.call_id, "nome": call.name, "rotulo": rotulo, "estado": "iniciada"})
                r = await executor.executar(call.name, call.arguments or {})
                if oferecida:
                    yield Q.quadro("ferramenta", {"chamada_id": call.call_id, "nome": call.name, "rotulo": rotulo,
                                                  "estado": "falhou" if r.falhou else "concluida"})
                if r.proposta is not None:
                    yield Q.quadro("proposta", r.proposta)
                mensagens.append(ChatMessage.tool(ToolResult(call.call_id, r.conteudo, r.falhou)))
            for extra in executor.custos_extra:
                chamada += 1
                await registrar_passo(repo, org, origem="triagem", correlation_id=str(req.turn_id), chamada=chamada, passo=extra)
            executor.custos_extra.clear()

    async def _emitir(self, texto: str, filtro: FiltroSaida, canarios: list[str], emitidos: list[str]) -> AsyncIterator[str | None]:
        """Filter, check and emit one piece of the model's text as ``delta`` frames. Yields ``None`` when a canary leaked: the
        piece is discarded and the turn must stop."""
        if any(c in texto for c in canarios):
            self.deps.eventos.registrar("canario_vazado", turn_id=str(self.req.turn_id))
            yield None
            return
        # NOC-REMEDIATE[bia-true-streaming]: the model's text arrives whole (non-streaming `chat_with_tools`) and is only CHUNKED here; real
        # word-by-word streaming (D-18) needs `chat_with_tools_stream` in noctusai_lib/integrations/llm/tool_calling.py (+ providers) — slice S7b — 2026-12-11
        if emitidos:
            emitidos.append("\n\n")
            yield Q.quadro("delta", {"texto": "\n\n"})
        for i in range(0, len(texto), CHUNK):
            saida = filtro.feed(texto[i:i + CHUNK])
            if saida:
                emitidos.append(saida)
                yield Q.quadro("delta", {"texto": saida})
        resto = filtro.flush()
        if resto:
            emitidos.append(resto)
            yield Q.quadro("delta", {"texto": resto})


def _tela(req: BiaTurnoRequest) -> dict[str, Any] | None:
    t = req.contexto_app.tela
    if req.contexto_app.estado != "anexado" or t is None:
        return None
    return {"tipo": t.tipo, "id": str(t.id) if t.id else None}
