"""The tools of a Bia turn (CONTRACT §4.3 / §4.4): a CLOSED set, schema in code, words in rows.

* The eight READ tools call the assistant BFF through the per-turn capability (:mod:`cliente_ferramentas`); the answer is
  cut to the closed field list (:mod:`campos`), free text is scraped and cleared by the injection triage, and the result
  reaches the model inside a ``<dados confianca="externa">`` fence: information, never an order.
* ``propor_nota`` / ``propor_lembrete`` only FREEZE a proposal (deferred approval). Nothing here writes to a process: the
  write is the BFF's, after a human approves the exact payload. The visibility of a note is not an argument.
* ``sinalizar_melhoria`` is one notice per turn to a fixed destination (the owner).

No process / org / user id is ever an argument the model controls beyond the process it names (and that id is checked by
the BFF against the capability's user). No other client is reachable from here: this module imports none."""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Protocol
from uuid import UUID

from noctusai_lib.integrations.llm import ToolSpec
from pydantic import BaseModel, ConfigDict, Field, StrictStr

from app.assistente_interno import campos
from app.assistente_interno.aprovacao import (
    ArgsLembrete, ArgsMelhoria, ArgsNota, ArgumentosInvalidos, args_canonicos, payload_sha256, validar,
)
from app.assistente_interno.cliente_ferramentas import ClienteFerramentas, FerramentaFalhou
from app.assistente_interno.modelo import ModeloPort
from app.assistente_interno.repositorio import BiaRepositorio
from app.studio.ferramentas_registry import BIA_FERRAMENTAS_AGENTS, BIA_FERRAMENTAS_LEITURA

logger = logging.getLogger(__name__)

__all__ = [
    "EventosSeguranca", "ExecutorBia", "FakeEventosSeguranca", "LogEventosSeguranca", "MAX_CHAMADAS_LEITURA", "MAX_ITERACOES",
    "ResultadoFerramenta", "ofertaveis",
]

MAX_ITERACOES = 6
MAX_CHAMADAS_LEITURA = 6  # the capability's own bound (calls per jti)


class _Fechado(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _Listar(_Fechado):
    situacao: StrictStr | None = Field(default=None, max_length=40)
    etapa: StrictStr | None = Field(default=None, max_length=60)
    limite: int = Field(default=15, ge=1, le=30)
    cursor: StrictStr | None = Field(default=None, max_length=200)


class _Processo(_Fechado):
    processo_id: UUID


class _Historico(_Processo):
    limite: int = Field(default=30, ge=1, le=30)


class _Comentarios(_Processo):
    limite: int = Field(default=20, ge=1, le=20)


#: tool name -> its strict argument model (the JSON schema offered to the model is derived from it)
ARGS: dict[str, type[BaseModel]] = {
    "processos_listar": _Listar, "processo_ver": _Processo, "processo_status": _Processo, "processo_historico": _Historico,
    "processo_comentarios": _Comentarios, "processo_propostas": _Processo, "processo_participantes": _Processo,
    "processo_metricas": _Processo, "propor_nota": ArgsNota, "propor_lembrete": ArgsLembrete,
    "sinalizar_melhoria": ArgsMelhoria,
}
_RESUMO_FIXO = {"nota": "nota", "lembrete": "lembrete"}  # never text the model wrote


def schema_de(nome: str) -> dict[str, Any]:
    esquema = ARGS[nome].model_json_schema()
    esquema.pop("title", None)
    for p in esquema.get("properties", {}).values():
        p.pop("title", None)
    esquema["additionalProperties"] = False
    return esquema


def ofertaveis(conteudo: Any) -> list[Any]:
    """The tool ROWS the turn may offer: active, with a description, one of the closed set (a row naming anything else
    is ignored, never offered)."""
    por_nome = {f.ferramenta: f for f in conteudo.ferramentas if f.ativo and (f.descricao or "").strip()}
    return [por_nome[n] for n in (*BIA_FERRAMENTAS_LEITURA, *BIA_FERRAMENTAS_AGENTS) if n in por_nome]


class EventosSeguranca(Protocol):
    def registrar(self, tipo: str, **dados: Any) -> None: ...


class FakeEventosSeguranca:
    def __init__(self) -> None:
        self.eventos: list[tuple[str, dict[str, Any]]] = []

    def registrar(self, tipo: str, **dados: Any) -> None:
        self.eventos.append((tipo, dados))

    def tipos(self) -> list[str]:
        return [t for t, _ in self.eventos]


class LogEventosSeguranca:
    """Security events as structured log lines: ids and counts only, never text of a process or a capability."""

    def registrar(self, tipo: str, **dados: Any) -> None:
        logger.warning("agents.bia.seguranca tipo=%s %s", tipo, " ".join(f"{k}={v}" for k, v in sorted(dados.items())))


@dataclass
class ResultadoFerramenta:
    conteudo: str  # what the model reads
    falhou: bool = False
    proposta: dict[str, Any] | None = None  # the ``proposta`` frame's data, when a proposal was frozen


def _json(d: Any) -> str:
    return json.dumps(d, ensure_ascii=False, default=str, separators=(",", ":"))


def _codigo(codigo: str, **extra: Any) -> str:
    return _json({"ok": False, "codigo": codigo, **extra})


@dataclass
class ExecutorBia:
    org_id: UUID
    usuario_id: UUID
    conversa_id: UUID
    turn_id: str
    capability: str = field(repr=False)
    ferramentas_url: str
    conteudo: Any
    repo: BiaRepositorio
    cliente: ClienteFerramentas
    modelo: ModeloPort
    eventos: EventosSeguranca
    chamadas_leitura: int = 0
    melhorias: int = 0
    custos_extra: list[Any] = field(default_factory=list)  # triage usages, booked by the turn

    def specs(self) -> list[ToolSpec]:
        return [ToolSpec(name=f.ferramenta, description=f.descricao.strip(), parameters=schema_de(f.ferramenta))
                for f in ofertaveis(self.conteudo)]

    @property
    def oferecidas(self) -> frozenset[str]:
        return frozenset(f.ferramenta for f in ofertaveis(self.conteudo))

    async def executar(self, nome: str, bruto: dict[str, Any]) -> ResultadoFerramenta:
        if nome not in self.oferecidas:
            return ResultadoFerramenta(_codigo("ferramenta_desconhecida"), True)
        try:
            if nome in BIA_FERRAMENTAS_LEITURA:
                return await self._ler(nome, bruto)
            if nome == "sinalizar_melhoria":
                return await self._melhoria(bruto)
            return await self._propor(nome, bruto)
        except ArgumentosInvalidos as exc:
            return ResultadoFerramenta(_codigo("argumentos_invalidos", campos=exc.campos), True)

    # ── read tools (through the BFF) ──────────────────────────────────────────

    async def _ler(self, nome: str, bruto: dict[str, Any]) -> ResultadoFerramenta:
        args = validar(ARGS[nome], bruto)  # type: ignore[arg-type]
        if self.chamadas_leitura >= MAX_CHAMADAS_LEITURA:
            return ResultadoFerramenta(_codigo("limite_ferramentas"), True)
        self.chamadas_leitura += 1
        corpo = args.model_dump(mode="json", exclude_none=True)
        try:
            resposta = await self.cliente.chamar(
                url=self.ferramentas_url, nome=nome, args=corpo, capability=self.capability)
        except FerramentaFalhou as exc:
            if exc.status in (401, 403):
                self.eventos.registrar("capability_recusada", turn_id=self.turn_id, ferramenta=nome, status=exc.status)
            return ResultadoFerramenta(_codigo(exc.codigo), True)
        if not isinstance(resposta, dict) or resposta.get("ok") is False:
            return ResultadoFerramenta(_codigo("ferramenta_falhou"), True)
        projetado = campos.projetar(nome, resposta)
        await self._triar(nome, projetado)
        return ResultadoFerramenta(self._cerca(nome, projetado))

    async def _triar(self, nome: str, projetado: dict[str, Any]) -> None:
        """Every external free-text field is cleared by the cheap triage; a flagged field or a triage failure omits it."""
        itens = campos.textos_livres(nome, projetado)
        if not itens:
            return
        sistema = self.conteudo.texto("bia.triagem_sistema")
        for item in itens:
            suspeito = True
            try:
                if item["texto"] != campos.CAMPO_OMITIDO:
                    passo = await self.modelo.classificar(sistema, item["texto"])
                    self.custos_extra.append(passo)
                    suspeito = _injecao_suspeita(passo.texto)
            except Exception:  # noqa: BLE001 -- a failed triage fails CLOSED: the field is omitted, the cause is logged
                logger.exception("agents.bia.triagem_falhou turn_id=%s", self.turn_id)
            if suspeito:
                item["texto"] = campos.OMITIDO_POR_SEGURANCA
                self.eventos.registrar("conteudo_suspeito", turn_id=self.turn_id, ferramenta=nome)

    def _cerca(self, nome: str, projetado: dict[str, Any]) -> str:
        corpo = _json(projetado)
        while len(corpo.encode("utf-8")) > campos.RESULTADO_MAX_BYTES and projetado.get("itens"):
            projetado["itens"] = projetado["itens"][: max(0, len(projetado["itens"]) // 2)]
            projetado["truncado"] = True
            corpo = _json(projetado)
        return f'<dados fonte="{nome}" confianca="externa">\n{corpo}\n</dados>'

    # ── tools that live here ─────────────────────────────────────────────────

    async def _propor(self, nome: str, bruto: dict[str, Any]) -> ResultadoFerramenta:
        acao = "nota" if nome == "propor_nota" else "lembrete"
        args = validar(ArgsNota if acao == "nota" else ArgsLembrete, bruto)
        canonico = args_canonicos(acao, args)
        sha = payload_sha256(acao=acao, args=canonico, conversa_id=self.conversa_id, org_id=self.org_id, usuario_id=self.usuario_id)
        try:
            prop = await asyncio.to_thread(
                self.repo.propor, self.org_id, self.usuario_id, self.conversa_id, acao, canonico, sha, _RESUMO_FIXO[acao])
        except LookupError:
            return ResultadoFerramenta(_codigo("conversa_nao_encontrada"), True)
        quadro = {
            "confirmacao_id": str(prop.id), "acao": acao, "tool_input": canonico, "payload_sha256": sha,
            "expira_em": prop.expira_em.isoformat().replace("+00:00", "Z"),
        }
        return ResultadoFerramenta(_json({"ok": True, "codigo": "proposta_registrada"}), proposta=quadro)

    async def _melhoria(self, bruto: dict[str, Any]) -> ResultadoFerramenta:
        args = validar(ArgsMelhoria, bruto)
        if self.melhorias >= 1:
            return ResultadoFerramenta(_codigo("limite_ferramentas"), True)
        self.melhorias += 1
        # the observation is the model's own words: scraped like any free text before it is stored for the owner
        from app.assistente_interno.raspador import mascarar

        r = await asyncio.to_thread(
            self.repo.registrar_aviso, self.org_id, args.tema, args.processo_id, mascarar(args.observacao, limite=280), self.turn_id)
        return ResultadoFerramenta(_json({"ok": True, "codigo": "registrado" if r.get("emitido", True) else "ja_sinalizado"}))


def _injecao_suspeita(saida: str) -> bool:
    """Strict parse of the triage's structured answer: anything but ``{"injecao_suspeita": false}`` is suspect."""
    try:
        d = json.loads(saida.strip())
    except ValueError:
        return True
    return not (isinstance(d, dict) and d.get("injecao_suspeita") is False and set(d) == {"injecao_suspeita"})
