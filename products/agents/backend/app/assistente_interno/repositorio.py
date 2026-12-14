"""Persistence of a Bia turn (CONTRACT §5.2): ``Protocol`` + ``Fake`` + ``Supabase`` + factory (seed IO shape).

Every read and write carries the owner (``usuario_id``): there is no "by conversation only" lookup. The conversation is
INSERTED private (a conversation never becomes private later, and its owner never changes: S6 triggers). The approval
functions are the S6 SQL functions (one conditional UPDATE decides); the Fake mirrors their semantics so the mechanism
suite can exercise the whole turn, while the SQL itself is proven by the S6 replay."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol
from uuid import UUID, uuid4

__all__ = [
    "AprovacaoProposta", "BiaRepositorio", "ConversaBia", "FakeBiaRepositorio", "MensagemBia", "OrcamentoEstado",
    "SupabaseBiaRepositorio", "get_bia_repositorio",
]

_SCHEMA = "agents"
AGENT_KEY = "bia"


@dataclass(frozen=True)
class ConversaBia:
    id: UUID
    org_id: UUID
    usuario_dono: UUID
    titulo: str | None = None
    titulo_origem: str | None = None


@dataclass(frozen=True)
class MensagemBia:
    id: UUID
    role: str
    texto: str


@dataclass(frozen=True)
class AprovacaoProposta:
    id: UUID
    expira_em: datetime


@dataclass(frozen=True)
class OrcamentoEstado:
    custo_usd: float
    teto_usd: float
    pct: float
    estado: str  # ok | aviso | estourado


class BiaRepositorio(Protocol):
    def ligada(self, org_id: UUID) -> bool: ...

    def conversa(self, org_id: UUID, conversa_id: UUID) -> ConversaBia | None:
        """The conversation row of this org by id (any owner: the caller compares the owner), or ``None``."""
        ...

    def criar_conversa(
        self, org_id: UUID, usuario_id: UUID, conversa_id: UUID, agent_id: UUID, version_id: UUID | None,
        contexto_origem: dict[str, Any] | None,
    ) -> ConversaBia: ...

    def tentar_turno(self, org_id: UUID, conversa_id: UUID, instancia: str, ttl_s: int) -> bool: ...

    def soltar_turno(self, org_id: UUID, conversa_id: UUID, instancia: str) -> None: ...

    def mensagens(self, org_id: UUID, usuario_id: UUID, conversa_id: UUID, limite: int) -> list[MensagemBia]: ...

    def mensagem_do_cliente(self, org_id: UUID, usuario_id: UUID, conversa_id: UUID, mensagem_cliente_id: UUID) -> bool:
        """Was this client message id already stored (an idempotent retry of the same turn)?"""
        ...

    def salvar_mensagem(
        self, org_id: UUID, usuario_id: UUID, conversa_id: UUID, role: str, texto: str, *, agent_id: UUID | None = None,
        contexto_tela: dict[str, Any] | None = None, desfecho: str | None = None, mensagem_cliente_id: UUID | None = None,
        meta: dict[str, Any] | None = None,
    ) -> UUID: ...

    def definir_titulo_sugerido(self, org_id: UUID, usuario_id: UUID, conversa_id: UUID, titulo: str) -> bool: ...

    def propor(
        self, org_id: UUID, usuario_id: UUID, conversa_id: UUID, acao: str, tool_input: dict[str, Any], sha: str, resumo: str,
    ) -> AprovacaoProposta: ...

    def consumir(self, org_id: UUID, id: UUID, usuario_id: UUID, sha: str, conversa_id: UUID | None) -> dict[str, Any]: ...

    def registrar_aviso(
        self, org_id: UUID, tema: str, processo_id: UUID | None, observacao: str, correlation_id: str,
    ) -> dict[str, Any]: ...

    def orcamento(self, org_id: UUID, teto_usd: float, aviso_pct: int = 80) -> OrcamentoEstado: ...

    def marcar_orcamento(self, org_id: UUID, tipo: str, custo: float, teto: float) -> bool: ...

    def registrar_custo(
        self, org_id: UUID, origem: str, correlation_id: str, chamada: int, modelo: str, tokens_entrada: int,
        tokens_saida: int, custo_usd: float,
    ) -> None: ...


# ── Fake ────────────────────────────────────────────────────────────────────


@dataclass
class _Linha:
    conversa_id: UUID
    usuario_dono: UUID
    role: str
    texto: str
    id: UUID = field(default_factory=uuid4)
    desfecho: str | None = None
    contexto_tela: dict[str, Any] | None = None
    mensagem_cliente_id: UUID | None = None
    meta: dict[str, Any] = field(default_factory=dict)


class FakeBiaRepositorio:
    def __init__(self, *, ligada: bool = True) -> None:
        self._ligada: dict[UUID, bool] = {}
        self._default_ligada = ligada
        self.conversas: dict[UUID, ConversaBia] = {}
        self.linhas: list[_Linha] = []
        self.trava: dict[UUID, str] = {}
        self.aprovacoes: dict[UUID, dict[str, Any]] = {}
        self.custos: dict[tuple[UUID, str, str, int], dict[str, Any]] = {}
        self.avisos: list[dict[str, Any]] = []
        self.marcas: set[tuple[UUID, str, str]] = set()
        self.agora = lambda: datetime.now(timezone.utc)  # tests move the clock
        self.falha_orcamento: Exception | None = None
        self.chamadas: list[str] = []

    def ligar(self, org_id: UUID, valor: bool = True) -> None:
        self._ligada[org_id] = valor

    def ligada(self, org_id: UUID) -> bool:
        return self._ligada.get(org_id, self._default_ligada)

    def conversa(self, org_id: UUID, conversa_id: UUID) -> ConversaBia | None:
        c = self.conversas.get(conversa_id)
        return c if c is not None and c.org_id == org_id else None

    def criar_conversa(self, org_id, usuario_id, conversa_id, agent_id, version_id, contexto_origem) -> ConversaBia:
        if conversa_id in self.conversas:
            raise ValueError("a conversation never changes owner")
        c = ConversaBia(conversa_id, org_id, usuario_id)
        self.conversas[conversa_id] = c
        return c

    def tentar_turno(self, org_id, conversa_id, instancia, ttl_s) -> bool:
        if conversa_id in self.trava:
            return False
        self.trava[conversa_id] = instancia
        return True

    def soltar_turno(self, org_id, conversa_id, instancia) -> None:
        if self.trava.get(conversa_id) == instancia:
            del self.trava[conversa_id]

    def mensagens(self, org_id, usuario_id, conversa_id, limite) -> list[MensagemBia]:
        rows = [m for m in self.linhas if m.conversa_id == conversa_id and m.usuario_dono == usuario_id]
        return [MensagemBia(m.id, m.role, m.texto) for m in rows[-limite:]]

    def mensagem_do_cliente(self, org_id, usuario_id, conversa_id, mensagem_cliente_id) -> bool:
        return any(m.conversa_id == conversa_id and m.usuario_dono == usuario_id
                   and m.mensagem_cliente_id == mensagem_cliente_id for m in self.linhas)

    def salvar_mensagem(self, org_id, usuario_id, conversa_id, role, texto, *, agent_id=None, contexto_tela=None,
                        desfecho=None, mensagem_cliente_id=None, meta=None) -> UUID:
        c = self.conversas.get(conversa_id)
        if c is None or c.usuario_dono != usuario_id:
            raise PermissionError("a message of a private conversation carries its owner")
        if desfecho is not None and desfecho not in (
                "respondida", "pediu_esclarecimento", "sem_resposta", "recusada_contexto", "recusada_permissao"):
            raise ValueError("desfecho not allowed by the messages CHECK")
        if mensagem_cliente_id is not None and self.mensagem_do_cliente(org_id, usuario_id, conversa_id, mensagem_cliente_id):
            raise ValueError("duplicate mensagem_cliente_id")
        m = _Linha(conversa_id, usuario_id, role, texto, desfecho=desfecho, contexto_tela=contexto_tela,
                   mensagem_cliente_id=mensagem_cliente_id, meta=dict(meta or {}))
        self.linhas.append(m)
        return m.id

    def definir_titulo_sugerido(self, org_id, usuario_id, conversa_id, titulo) -> bool:
        c = self.conversas.get(conversa_id)
        if c is None or c.usuario_dono != usuario_id or c.titulo_origem == "usuario":
            return False
        self.conversas[conversa_id] = ConversaBia(c.id, c.org_id, c.usuario_dono, titulo[:120], "sugerido")
        return True

    def propor(self, org_id, usuario_id, conversa_id, acao, tool_input, sha, resumo) -> AprovacaoProposta:
        c = self.conversas.get(conversa_id)
        if c is None or c.usuario_dono != usuario_id or c.org_id != org_id:
            raise LookupError("conversation not found for this user")
        for a in self.aprovacoes.values():  # one pending per (conversation, hash)
            if a["conversa_id"] == conversa_id and a["sha"] == sha and a["estado"] == "pendente" and self.agora() < a["expira_em"]:
                return AprovacaoProposta(a["id"], a["expira_em"])
        aid, expira = uuid4(), self.agora() + timedelta(minutes=15)
        self.aprovacoes[aid] = {"id": aid, "org_id": org_id, "usuario_id": usuario_id, "conversa_id": conversa_id,
                                "acao": acao, "tool_input": tool_input, "sha": sha, "estado": "pendente",
                                "expira_em": expira, "resumo": resumo}
        return AprovacaoProposta(aid, expira)

    def consumir(self, org_id, id, usuario_id, sha, conversa_id) -> dict[str, Any]:
        """Same decision as ``agents.bia_aprovacao_consumir``: ONE conditional step, the reason only to the row's user."""
        a = self.aprovacoes.get(id)
        if a is None or a["org_id"] != org_id or a["usuario_id"] != usuario_id:
            return {"ok": False, "motivo": "nao_encontrada"}
        if conversa_id is not None and a["conversa_id"] != conversa_id:
            return {"ok": False, "motivo": "nao_encontrada"}
        if a["estado"] == "pendente" and self.agora() < a["expira_em"] and a["sha"] == sha:
            a["estado"] = "aprovada"
            return {"ok": True, "confirmacao_id": id, "acao": a["acao"], "tool_input": a["tool_input"],
                    "conversa_id": a["conversa_id"], "payload_sha256": a["sha"]}
        if a["estado"] == "pendente" and self.agora() >= a["expira_em"]:
            a["estado"] = "expirada"
            return {"ok": False, "motivo": "expirada"}
        if a["estado"] == "expirada":
            return {"ok": False, "motivo": "expirada"}
        if a["estado"] != "pendente":
            return {"ok": False, "motivo": "ja_decidida"}
        return {"ok": False, "motivo": "hash_divergente"}

    def registrar_aviso(self, org_id, tema, processo_id, observacao, correlation_id) -> dict[str, Any]:
        chave = (org_id, tema, processo_id)
        for a in self.avisos:
            if (a["org_id"], a["tema"], a["processo_id"]) == chave:
                a["ocorrencias"] += 1
                return {"emitido": False, "ocorrencias": a["ocorrencias"]}
        self.avisos.append({"org_id": org_id, "tema": tema, "processo_id": processo_id, "observacao": observacao,
                            "correlation_id": correlation_id, "ocorrencias": 1})
        return {"emitido": True, "ocorrencias": 1}

    def orcamento(self, org_id, teto_usd, aviso_pct=80) -> OrcamentoEstado:
        if self.falha_orcamento is not None:
            raise self.falha_orcamento
        mes = self.agora().strftime("%Y-%m")
        custo = sum(c["custo_usd"] for k, c in self.custos.items() if k[0] == org_id and c["mes"] == mes)
        pct = round(100.0 * custo / teto_usd, 2)
        return OrcamentoEstado(custo, teto_usd, pct, "estourado" if pct >= 100 else "aviso" if pct >= aviso_pct else "ok")

    def marcar_orcamento(self, org_id, tipo, custo, teto) -> bool:
        chave = (org_id, tipo, self.agora().strftime("%Y-%m"))
        if chave in self.marcas:
            return False
        self.marcas.add(chave)
        return True

    def registrar_custo(self, org_id, origem, correlation_id, chamada, modelo, tokens_entrada, tokens_saida, custo_usd) -> None:
        self.custos.setdefault((org_id, correlation_id, origem, chamada), {
            "modelo": modelo, "tokens_entrada": tokens_entrada, "tokens_saida": tokens_saida,
            "custo_usd": float(custo_usd), "mes": self.agora().strftime("%Y-%m")})


# ── Real ────────────────────────────────────────────────────────────────────


class SupabaseBiaRepositorio:
    def __init__(self, client: Any, conversations: Any) -> None:
        self._c = client
        self._conv = conversations  # the seed-shaped conversation store: only its turn lock is reused

    def _t(self, nome: str):
        return self._c.schema(_SCHEMA).table(nome)

    def _rpc(self, fn: str, params: dict[str, Any]):
        return self._c.schema(_SCHEMA).rpc(fn, params).execute()

    def ligada(self, org_id: UUID) -> bool:
        rows = self._t("bia_configuracoes").select("ligada").eq("org_id", str(org_id)).execute().data or []
        return bool(rows and rows[0].get("ligada"))

    def conversa(self, org_id: UUID, conversa_id: UUID) -> ConversaBia | None:
        rows = (self._t("conversations").select("id,org_id,owner_user_id,titulo,titulo_origem,privada_ao_dono")
                .eq("id", str(conversa_id)).eq("org_id", str(org_id)).execute().data or [])
        if not rows:
            return None
        r = rows[0]
        if not r.get("privada_ao_dono") or not r.get("owner_user_id"):
            return None  # a non-private conversation is not a Bia conversation: never reachable here
        return ConversaBia(UUID(r["id"]), UUID(r["org_id"]), UUID(r["owner_user_id"]), r.get("titulo"), r.get("titulo_origem"))

    def criar_conversa(self, org_id, usuario_id, conversa_id, agent_id, version_id, contexto_origem) -> ConversaBia:
        row = {
            "id": str(conversa_id), "org_id": str(org_id), "agent_id": str(agent_id), "owner_user_id": str(usuario_id),
            "tipo": "chat", "status": "ativa", "privada_ao_dono": True, "produto_origem": "assistant",
            "contexto_origem": contexto_origem,
        }
        if version_id is not None:
            row["version_id"] = str(version_id)
        self._t("conversations").insert(row).execute()
        return ConversaBia(conversa_id, org_id, usuario_id)

    def tentar_turno(self, org_id, conversa_id, instancia, ttl_s) -> bool:
        return bool(self._conv.try_acquire_turn(org_id, conversa_id, instancia, ttl_s))

    def soltar_turno(self, org_id, conversa_id, instancia) -> None:
        self._conv.release_turn(org_id, conversa_id, instancia)

    def mensagens(self, org_id, usuario_id, conversa_id, limite) -> list[MensagemBia]:
        rows = self._rpc("bia_mensagens_listar", {
            "p_org_id": str(org_id), "p_usuario_id": str(usuario_id), "p_conversa_id": str(conversa_id),
            "p_limite": limite}).data or []
        return [MensagemBia(UUID(r["id"]), r["role"], r.get("texto") or "") for r in rows][-limite:]

    def mensagem_do_cliente(self, org_id, usuario_id, conversa_id, mensagem_cliente_id) -> bool:
        rows = (self._t("messages").select("id").eq("org_id", str(org_id)).eq("conversation_id", str(conversa_id))
                .eq("usuario_dono", str(usuario_id)).eq("mensagem_cliente_id", str(mensagem_cliente_id)).execute().data or [])
        return bool(rows)

    def salvar_mensagem(self, org_id, usuario_id, conversa_id, role, texto, *, agent_id=None, contexto_tela=None,
                        desfecho=None, mensagem_cliente_id=None, meta=None) -> UUID:
        row: dict[str, Any] = {
            "org_id": str(org_id), "conversation_id": str(conversa_id), "role": role, "texto": texto, "blocks": [],
            "usuario_dono": str(usuario_id),
        }
        for k, v in (("agent_id", agent_id), ("mensagem_cliente_id", mensagem_cliente_id)):
            if v is not None:
                row[k] = str(v)
        if contexto_tela is not None:
            row["contexto_tela"] = contexto_tela
        if desfecho is not None:
            row["desfecho"] = desfecho
        if meta:
            row["meta"] = dict(meta)
        data = self._t("messages").insert(row).execute().data or []
        return UUID(data[0]["id"]) if data else uuid4()

    def definir_titulo_sugerido(self, org_id, usuario_id, conversa_id, titulo) -> bool:
        rows = (self._t("conversations").update({"titulo": titulo[:120], "titulo_origem": "sugerido"})
                .eq("id", str(conversa_id)).eq("org_id", str(org_id)).eq("owner_user_id", str(usuario_id))
                .neq("titulo_origem", "usuario").execute().data or [])
        return bool(rows)

    def propor(self, org_id, usuario_id, conversa_id, acao, tool_input, sha, resumo) -> AprovacaoProposta:
        r = self._rpc("bia_aprovacao_propor", {
            "p_org_id": str(org_id), "p_usuario_id": str(usuario_id), "p_conversa_id": str(conversa_id), "p_acao": acao,
            "p_tool_input": tool_input, "p_payload_sha256": sha, "p_resumo": resumo}).data
        row = r[0] if isinstance(r, list) else r
        return AprovacaoProposta(UUID(row["id"]), datetime.fromisoformat(row["expira_em"].replace("Z", "+00:00")))

    def consumir(self, org_id, id, usuario_id, sha, conversa_id) -> dict[str, Any]:
        return self._rpc("bia_aprovacao_consumir", {
            "p_org_id": str(org_id), "p_id": str(id), "p_usuario_id": str(usuario_id), "p_payload_sha256": sha,
            "p_conversa_id": str(conversa_id) if conversa_id else None}).data

    def registrar_aviso(self, org_id, tema, processo_id, observacao, correlation_id) -> dict[str, Any]:
        return self._rpc("bia_aviso_registrar", {
            "p_org_id": str(org_id), "p_tema": tema, "p_processo_id": str(processo_id) if processo_id else None,
            "p_origem": "sinalizar_melhoria", "p_observacao": observacao, "p_correlation_id": correlation_id}).data

    def orcamento(self, org_id, teto_usd, aviso_pct=80) -> OrcamentoEstado:
        d = self._rpc("agente_orcamento_estado", {
            "p_org_id": str(org_id), "p_agent_key": AGENT_KEY, "p_teto_usd": teto_usd, "p_aviso_pct": aviso_pct}).data
        return OrcamentoEstado(float(d["custo_usd"]), float(d["teto_usd"]), float(d["pct"]), str(d["estado"]))

    def marcar_orcamento(self, org_id, tipo, custo, teto) -> bool:
        return bool(self._rpc("agente_orcamento_marcar", {
            "p_org_id": str(org_id), "p_agent_key": AGENT_KEY, "p_tipo": tipo, "p_custo": custo, "p_teto": teto}).data)

    def registrar_custo(self, org_id, origem, correlation_id, chamada, modelo, tokens_entrada, tokens_saida, custo_usd) -> None:
        self._t("agente_custos").upsert({
            "org_id": str(org_id), "agent_key": AGENT_KEY, "origem": origem, "correlation_id": correlation_id,
            "chamada": chamada, "modelo": modelo[:120], "tokens_entrada": tokens_entrada, "tokens_saida": tokens_saida,
            "custo_usd": round(float(custo_usd), 6)}, on_conflict="org_id,agent_key,correlation_id,chamada",
            ignore_duplicates=True).execute()


def get_bia_repositorio(settings: Any, conversations: Any) -> BiaRepositorio:
    """Real when a Supabase service-role key is configured, Fake otherwise (the other stores' signal)."""
    if not getattr(settings, "supabase_service_role_key", None):
        return FakeBiaRepositorio(ligada=False)
    from app.database import get_admin_client

    return SupabaseBiaRepositorio(get_admin_client(), conversations)


