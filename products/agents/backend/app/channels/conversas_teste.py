"""Test conversations of an agent in evaluation mode: see where each allow-listed number stands, resume it, restart it.

Why (owner 2026-12-05): a test number went silent twice (a handoff paused the thread with no end; later Julia concluded the
qualification and every message was refused ``conversa_com_outro_responsavel``) and NOTHING on screen showed either state.
This module is the read model + the two actions behind the Studio "Conversas de teste" panel:

* :func:`listar` -- for every number the evaluation gates let through (the evaluators' phones + ``contatos_permitidos``), its ACTIVE
  conversation in every org, with the participant's estado, motivo, since when, the last message and what it means in plain language;
* :func:`retomar` -- the participant goes back to ``ativo`` (event ``teste_retomado``);
* :func:`reiniciar` -- the participant closes (event ``teste_reiniciado``) and the thread is ARCHIVED, so the lead's next message opens a
  fresh thread (empty history). Nothing is deleted; the lead's qualification profile belongs to the lead (the CRM contact), not to the
  thread, and is kept.

Every action is allowed ONLY for a conversation whose phone is in the allow-list of ITS org's instance of the agent (never a real lead),
re-computed on the server on every call. Events are the existing ``thread_participante_eventos`` rows (EOA: intent-named, immutable).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from app.stores.agent_controles import normalizar_e164
from app.stores.errors import NotFound, TurnInProgress

logger = logging.getLogger(__name__)

__all__ = [
    "ConversaTeste",
    "ConversaTesteInvalida",
    "MOTIVO_REINICIADO",
    "MOTIVO_RETOMADO",
    "NumeroDeTeste",
    "ResumoTeste",
    "listar",
    "numeros_permitidos",
    "reiniciar",
    "retomar",
    "significado",
]

MOTIVO_RETOMADO = "teste_retomado"
MOTIVO_REINICIADO = "teste_reiniciado"

#: Every participant state a test conversation can be moved out of.
_TODOS = ("ativo", "pausado", "concluido", "transferido", "encerrado")
_PARA_RETOMAR = ("pausado", "concluido", "transferido", "encerrado")

_MOTIVOS = {
    "pedido_humano": "o lead pediu para falar com uma pessoa",
    "novo_lead": "conversa iniciada",
    "teste_retomado": "retomada pelo painel de testes",
    "teste_reiniciado": "reiniciada pelo painel de testes",
    "pausa_expirada": "a pausa terminou",
    "opt_out": "o lead pediu para parar",
    "dreno_inativo": "encerrada por inatividade",
}


class ConversaTesteInvalida(Exception):
    """The conversation is not an allow-listed test conversation of this agent (404 to the caller: no probing)."""


@dataclass(frozen=True)
class NumeroDeTeste:
    numero: str
    nome: str | None
    #: ``avaliador`` (an evaluator user of noc) | ``contato`` (``contatos_permitidos``)
    origem: str


@dataclass(frozen=True)
class ConversaTeste:
    numero: str
    org_id: UUID
    org_nome: str | None
    thread_id: UUID | None
    nome: str | None
    estado: str | None
    motivo: str | None
    motivo_rotulo: str | None
    desde: datetime | None
    pausado_ate: datetime | None
    ultima_mensagem_em: datetime | None
    significado: str
    pode_retomar: bool
    pode_reiniciar: bool


@dataclass(frozen=True)
class ResumoTeste:
    abertas: int = 0
    pausadas: int = 0
    concluidas: int = 0
    encerradas: int = 0


def significado(estado: str | None, motivo: str | None, pausado_ate: datetime | None) -> str:
    """The plain-language meaning of a participant state (pt-BR), for the person testing."""
    if estado is None:
        return "Sem conversa: a próxima mensagem deste número abre uma conversa nova."
    if estado == "ativo":
        return "Ativa: o agente responde nesta conversa."
    if estado == "pausado":
        base = "Pausada: um humano assumiu (ou o agente passou a vez)"
        if motivo in _MOTIVOS and motivo != "novo_lead":
            base += f" porque {_MOTIVOS[motivo]}"
        if pausado_ate is None:
            return base + "; o agente não responde até alguém retomar."
        return base + "; o agente volta a responder quando a pausa terminar."
    if estado == "concluido":
        return "Concluída: o agente passou o lead para a equipe; ele não responde mais nesta conversa."
    if estado == "transferido":
        return "Transferida: a conversa está com outro responsável; o agente não responde nesta conversa."
    if estado == "encerrado":
        return "Encerrada: a próxima mensagem do lead abre um novo ciclo."
    return "Estado desconhecido."


def numeros_permitidos(org_id: UUID, agent_id: UUID, controles: Any, usuarios: Any) -> dict[str, NumeroDeTeste]:
    """The numbers the evaluation gates of THIS org's instance of the agent let through: the evaluators' phones (read now from
    noc, the core's org when the switch is inherited) plus ``contatos_permitidos``. A failed read of the evaluators yields none
    of them (fail closed: nothing becomes actionable on a lookup that did not work)."""
    controle = controles.get(org_id, agent_id)
    out: dict[str, NumeroDeTeste] = {}
    ids = list(controle.avaliacao_usuarios)
    if ids and usuarios is not None:
        try:
            achados = usuarios.da_org(controle.avaliacao_org_id or org_id, ids)
        except Exception:
            logger.exception("agents.conversas_teste.avaliadores_ilegiveis org_id=%s", org_id)
            achados = {}
        for u in achados.values():
            n = normalizar_e164(u.telefone)
            if n is not None:
                out[n] = NumeroDeTeste(n, u.nome, "avaliador")
    for bruto in controle.contatos_permitidos:
        n = normalizar_e164(bruto)
        if n is not None and n not in out:
            out[n] = NumeroDeTeste(n, None, "contato")
    return out


def _telefone(thread: Any) -> str | None:
    return normalizar_e164((thread.contact or {}).get("phone_e164"))


def _linha(
    numero: str, nome: str | None, org_id: UUID, org_nome: str | None, thread: Any, p: Any, desde: datetime | None,
) -> ConversaTeste:
    estado = p.estado if p is not None else None
    motivo = p.motivo if p is not None else None
    ate = p.pausado_ate if p is not None else None
    return ConversaTeste(
        numero=numero, org_id=org_id, org_nome=org_nome, thread_id=thread.id if thread is not None else None, nome=nome,
        estado=estado, motivo=motivo, motivo_rotulo=_MOTIVOS.get(motivo or "", motivo), desde=desde, pausado_ate=ate,
        ultima_mensagem_em=thread.last_message_at if thread is not None else None,
        significado=significado(estado, motivo, ate),
        pode_retomar=estado in _PARA_RETOMAR, pode_reiniciar=thread is not None,
    )


def _agente_da_org(studio_store: Any, org_id: UUID, key: str, cache: dict[UUID, Any]) -> Any | None:
    if org_id not in cache:
        try:
            cache[org_id] = studio_store.get_agent(org_id, key)
        except NotFound:
            cache[org_id] = None
    return cache[org_id]


def _nome_org(orgs: Any, org_id: UUID, cache: dict[UUID, str | None]) -> str | None:
    if org_id not in cache:
        try:
            ref = orgs.get(org_id) if orgs is not None else None
        except Exception:
            logger.exception("agents.conversas_teste.org_ilegivel org_id=%s", org_id)
            ref = None
        cache[org_id] = ref.nome if ref is not None else None
    return cache[org_id]


def listar(
    *, org_id: UUID, agent: Any, controles: Any, usuarios: Any, conversations: Any, threads: Any, studio_store: Any, orgs: Any,
) -> tuple[list[NumeroDeTeste], list[ConversaTeste], ResumoTeste]:
    """Every allow-listed number of ``agent`` in ``org_id`` with its active conversation(s), across orgs (a platform-admin read).
    A number with no conversation anywhere comes back once with ``thread_id=None``."""
    permitidos = numeros_permitidos(org_id, agent.id, controles, usuarios)
    achadas = conversations.list_threads_ativas_por_telefone(list(permitidos)) if permitidos else []
    agentes: dict[UUID, Any] = {org_id: agent}
    nomes_org: dict[UUID, str | None] = {}
    linhas: list[ConversaTeste] = []
    com_conversa: set[str] = set()
    for t in achadas:
        numero = _telefone(t)
        ag = _agente_da_org(studio_store, t.org_id, agent.key, agentes)
        if numero is None or ag is None:
            continue
        # the gate that matters for a thread is the one of ITS org's instance
        if t.org_id != org_id and numero not in numeros_permitidos(t.org_id, ag.id, controles, usuarios):
            continue
        p = threads.get_participante(t.org_id, t.id, ag.id)
        if p is None:
            continue
        eventos = [e for e in threads.list_eventos(t.org_id, t.id) if e.agent_id == ag.id]
        desde = eventos[-1].created_at if eventos else p.entrou_em
        base = permitidos.get(numero)
        nome = (base.nome if base is not None else None) or (t.contact or {}).get("display_name")
        linhas.append(_linha(numero, nome, t.org_id, _nome_org(orgs, t.org_id, nomes_org), t, p, desde))
        com_conversa.add(numero)
    for numero, n in permitidos.items():
        if numero not in com_conversa:
            linhas.append(_linha(numero, n.nome, org_id, _nome_org(orgs, org_id, nomes_org), None, None, None))
    linhas.sort(key=lambda c: (c.numero, c.ultima_mensagem_em is None, -(c.ultima_mensagem_em.timestamp() if c.ultima_mensagem_em else 0)))
    resumo = ResumoTeste(
        abertas=sum(1 for c in linhas if c.estado == "ativo"),
        pausadas=sum(1 for c in linhas if c.estado == "pausado"),
        concluidas=sum(1 for c in linhas if c.estado in ("concluido", "transferido")),
        encerradas=sum(1 for c in linhas if c.estado == "encerrado"),
    )
    return list(permitidos.values()), linhas, resumo


def _resolver(
    *, org_id: UUID, agent: Any, thread_id: UUID, controles: Any, usuarios: Any, conversations: Any, threads: Any,
    studio_store: Any,
) -> tuple[Any, Any, Any, str]:
    """(thread, that org's instance of the agent, participant, phone) -- or :class:`ConversaTesteInvalida`. The thread must be an
    ACTIVE lead thread whose phone is in the allow-list of its org's instance."""
    # The thread may live in another org than the caller's (the panel is cross-org): it is found ONLY through the caller's
    # allow-list, so a thread of a number outside it (a real lead) is simply not there.
    achada = next(
        (t for t in conversations.list_threads_ativas_por_telefone(list(numeros_permitidos(org_id, agent.id, controles, usuarios)))
         if t.id == thread_id),
        None,
    )
    if achada is None:
        raise ConversaTesteInvalida("thread not found")
    try:
        ag = agent if achada.org_id == org_id else studio_store.get_agent(achada.org_id, agent.key)
    except NotFound as exc:
        raise ConversaTesteInvalida("agent not in the thread's org") from exc
    numero = _telefone(achada)
    if numero is None or numero not in numeros_permitidos(achada.org_id, ag.id, controles, usuarios):
        raise ConversaTesteInvalida("number is not in the test allow-list")
    p = threads.get_participante(achada.org_id, achada.id, ag.id)
    if p is None:
        raise ConversaTesteInvalida("agent does not take part in the thread")
    return achada, ag, p, numero


def retomar(
    *, org_id: UUID, agent: Any, thread_id: UUID, ator_user_id: UUID, controles: Any, usuarios: Any, conversations: Any,
    threads: Any, studio_store: Any,
) -> tuple[Any, Any]:
    """The participant of an allow-listed test conversation goes back to ``ativo`` (event ``teste_retomado``). Idempotent.
    Raises :class:`ConversaTesteInvalida` and :class:`~app.stores.threads.OutroAgenteAtivo` (another agent is active)."""
    t, ag, p, _ = _resolver(
        org_id=org_id, agent=agent, thread_id=thread_id, controles=controles, usuarios=usuarios,
        conversations=conversations, threads=threads, studio_store=studio_store)
    if p.estado != "ativo":
        threads.transicionar(
            t.org_id, t.id, ag.id, de=_PARA_RETOMAR, para="ativo", ator_tipo="usuario", ator_id=ator_user_id,
            motivo=MOTIVO_RETOMADO)
    return t, threads.get_participante(t.org_id, t.id, ag.id)


def reiniciar(
    *, org_id: UUID, agent: Any, thread_id: UUID, ator_user_id: UUID, controles: Any, usuarios: Any, conversations: Any,
    threads: Any, studio_store: Any, instance_id: str, ttl_seconds: int,
) -> Any:
    """Close the participant (event ``teste_reiniciado``) and archive the thread: the number's next message opens a fresh
    thread. Takes the thread's turn lock (a running turn -> :class:`~app.stores.errors.TurnInProgress`). Idempotent and safe to
    retry (a failure between the two steps leaves an ``encerrado`` participant on a live thread: the next message reopens it)."""
    t, ag, p, _ = _resolver(
        org_id=org_id, agent=agent, thread_id=thread_id, controles=controles, usuarios=usuarios,
        conversations=conversations, threads=threads, studio_store=studio_store)
    if not conversations.try_acquire_turn(t.org_id, t.id, instance_id, ttl_seconds):
        raise TurnInProgress(f"thread {t.id} has a turn in progress")
    try:
        if p.estado != "encerrado":
            threads.transicionar(
                t.org_id, t.id, ag.id, de=_TODOS, para="encerrado", ator_tipo="usuario", ator_id=ator_user_id,
                motivo=MOTIVO_REINICIADO)
        return conversations.arquivar_thread(t.org_id, t.id)
    finally:
        conversations.release_turn(t.org_id, t.id, instance_id)
