"""Agent Studio value types + cross-slice seams (contract §C, §J2).

Pure data: no IO, no store imports. The compiler consumes the ``*Bundle`` /
``CollectionSummary`` types; the routers build them from the store.

Seams (§J2 — pinned so wave-1 slices never import each other's code):

* ``EvalGate`` / ``GateRun`` / ``FakeEvalGate`` — §J2.1, verbatim. BE-KE's
  ``SupabaseEvalGate`` satisfies the Protocol; BE-RT binds it.
* ``KnowledgeCatalog`` / ``FakeKnowledgeCatalog`` — the knowledge summary the
  compiler needs (§C ``CompileInput.knowledge``). Knowledge is BE-KE's
  (013 tables); this Protocol is the same shape of seam as ``EvalGate`` so
  the compile/publish routes never import BE-KE's store. BE-RT binds it to
  BE-KE's store.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol
from uuid import UUID

from app.studio.eval_mecanismo import MecanismoRequisito
from app.studio.skills_contract import SkillRef

__all__ = [
    "SectionData",
    "TextoData",
    "FerramentaData",
    "OpcaoDecisao",
    "DecisaoData",
    "SpecDefData",
    "ConteudoBundle",
    "SPEC_TIPOS",
    "QualificacaoData",
    "CriterioData",
    "EstagioData",
    "SkillFileRef",
    "SkillData",
    "VersionBundle",
    "CollectionSummary",
    "ClientEntryData",
    "ClientBundle",
    "CompileInput",
    "ManifestOrigin",
    "ManifestSection",
    "OnDemandItem",
    "CompileWarning",
    "CompiledPrompt",
    "GateRun",
    "EvalGate",
    "FakeEvalGate",
    "KnowledgeCatalog",
    "FakeKnowledgeCatalog",
    "LIMITS",
    "OVERRIDE_REASON_MIN_CHARS",
    "PUBLICACAO_LIMIAR_MIN",
    "SEARCH_QUERY_MAX",
    "LIST_QUERY_MAX",
    "RUN_CASE_IDS_MAX",
    "DOCUMENTS_BATCH_MAX",
    "SKILL_FILES_BATCH_MAX",
    "ANTHROPIC_MODELS",
    "EVAL_RUN_MODEL_ALLOWLIST",
    "EVAL_RUN_BUDGET_USD_MIN",
    "EVAL_RUN_BUDGET_USD_MAX",
    "BUDGET_EXCEEDED_NOTA",
    "override_reason_ok",
]


# ── Size caps (wave-1 security review M3) ───────────────────────────────────
#
# ONE source for the three layers that enforce them: the HTTP schemas
# (``app/schemas/studio*.py`` — 422 at the boundary), the stores (Fake AND
# Real validate before writing — the importer reaches the stores without
# the HTTP schemas), and the ``CHECK (length(...) <= N)`` constraints of
# migrations 012/013 (the backstop). Collection metadata and the client
# brain are LIVE prompt inputs (compiled into every turn, never frozen by a
# published version, never behind the eval gate) — so they are capped
# tightest.

LIMITS: dict[str, int] = {
    "collection.nome": 120,
    "collection.tag": 12,
    "collection.descricao": 600,
    "client.resumo": 8_000,
    "entry.titulo": 200,
    "entry.conteudo": 4_000,
    "client.active_entries": 200,
    "section.conteudo": 40_000,
    "skill.corpo": 60_000,
    "skill_file.conteudo": 120_000,
    "document.conteudo": 2_000_000,
    # Julia v2 content tables (migration 031 — the same numbers as its CHECKs).
    "texto.conteudo": 8_000,
    "ferramenta.descricao": 2_000,
    "decisao.regra": 8_000,
    "spec.descricao": 2_000,
    "spec.exemplo": 2_000,
    # Org-spec VALUES by declared type (Julia-line CONTRACT §E1). 031's column CHECK (<= 20 000) stays the DB
    # backstop; the product caps below are what the validator enforces.
    "org_spec.valor.backstop": 20_000,
    "org_spec.valor.texto_curto": 120,
    "org_spec.valor.texto": 1_000,
    "org_spec.valor.texto_longo": 4_000,
    "org_spec.valor.url": 300,
    "org_spec.valor.dominios": 1_000,
    "org_spec.valor.contatos": 4_500,
    "org_spec.valor.cnpj": 32,
    "org_spec.valor.creci": 40,
    "org_spec.valor.horario": 300,
    "org_spec.valor.duracao": 40,
    "org_spec.valor.lista": 1_500,
}

#: `agent_version_specs.tipo` (031 CHECK, widened by 059) — the format AND the cap of the org's value follow it.
#: Free text (fenced in the compiled prompt): texto_curto, texto, texto_longo, lista. Typed (inline): the rest.
SPEC_TIPOS = (
    "texto_curto", "texto", "texto_longo", "url", "dominios", "contatos", "cnpj", "creci", "horario", "duracao", "lista",
)
#: The types whose value is untrusted free text -> compiled as ``[dado: chave]`` + the data fence (E3).
SPEC_TIPOS_TEXTO_LIVRE = ("texto_curto", "texto", "texto_longo", "lista")

#: L1 — an override reason needs this many NON-whitespace characters.
OVERRIDE_REASON_MIN_CHARS = 20
#: H2 — DB CHECK floor on ``agents.publicacao_limiar`` (a threshold of 0.1
#: would make the gate decorative).
PUBLICACAO_LIMIAR_MIN = 0.5
#: L5 — ``q`` cap of the ranked knowledge search (router + SQL function).
SEARCH_QUERY_MAX = 512
#: L4 — ``q`` cap of the document list filter (router + SQL function).
LIST_QUERY_MAX = 200
#: L6 — an explicit eval-run case list is deduped and capped at this size.
RUN_CASE_IDS_MAX = 200
#: UI-KB-BACKEND batch endpoints — bulk knowledge ingest for the Studio UI
#: (382-document / 12-skill corpora can't go through one-document-per-call).
#: `documents:batch` items per call (each still capped at
#: `document.conteudo`, §H4 body-size override below).
DOCUMENTS_BATCH_MAX = 100
#: `skills/{id}/files:batch` items per call (each capped at
#: `skill_file.conteudo`).
SKILL_FILES_BATCH_MAX = 50

# ── Cost control (contract §L) ──────────────────────────────────────────────

#: The cheaper-iteration model override an eval run may request instead of
#: the version's own model (contract §L). Deliberately NARROWER than
#: `agents.agent_versions.model`'s allowlist (012, widened by 015 to add
#: `claude-haiku-4-5` alongside `claude-opus-5`/`claude-sonnet-5`) — this
#: exists to let an iteration run cost LESS than the version's own model,
#: never more, so it stays the two cheapest models even after 015. Mirrored
#: by the migration 014 CHECK (`eval_runs_modelo_geracao_check`) — this
#: tuple is the single source the HTTP schema and the store both validate
#: against.
EVAL_RUN_MODEL_ALLOWLIST: tuple[str, ...] = ("claude-sonnet-5", "claude-sonnet-5-5", "claude-haiku-4-5", "claude-haiku-5-5")
#: `agents.agent_versions.model` / `agent_personas.model` Anthropic allowlist —
#: the ONE backend source (studio_definitions + personas import it; migrations
#: 015/091 mirror it in SQL). Adding a model = here + a migration + the FE lists.
ANTHROPIC_MODELS: tuple[str, ...] = ("claude-opus-5", "claude-sonnet-5", "claude-sonnet-5-5", "claude-haiku-4-5", "claude-haiku-5-5")
#: Migration 014 CHECK floor/ceiling on `eval_runs.limite_usd`.
EVAL_RUN_BUDGET_USD_MIN = 0.0
EVAL_RUN_BUDGET_USD_MAX = 50.0
#: `eval_results.notas_juiz` for a case the runner never started because the
#: run's cumulative `custo_usd` had already reached `limite_usd` (contract
#: §L). A fixed string — never composed from the limit's exact value — so a
#: `LIKE`/equality check in a test or the UI stays stable across limits.
BUDGET_EXCEEDED_NOTA = "limite de custo atingido"


def override_reason_ok(reason: str | None) -> bool:
    """``True`` iff ``reason`` carries at least
    :data:`OVERRIDE_REASON_MIN_CHARS` non-whitespace characters (L1)."""
    if reason is None:
        return False
    return sum(1 for ch in reason if not ch.isspace()) >= OVERRIDE_REASON_MIN_CHARS


# ── Compiler input ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class SectionData:
    id: UUID | None
    chave: str
    titulo: str
    ordem: int
    conteudo: str
    ativo: bool = True
    regras: tuple[str, ...] = ()


@dataclass(frozen=True)
class SkillFileRef:
    """A skill's attached file — metadata only (the text is on-demand)."""

    caminho: str
    titulo: str | None
    chars: int
    #: ``sha256`` of the file's text -- what the content-mode hash covers (the text itself stays on-demand).
    sha256: str = ""


@dataclass(frozen=True)
class SkillData:
    id: UUID | None
    nome: str
    descricao: str
    corpo: str
    ordem: int = 0
    ativo: bool = True
    arquivos: tuple[SkillFileRef, ...] = ()


@dataclass(frozen=True)
class VersionBundle:
    """Settings + sections + skills of one version. The compiler filters
    ``ativo`` and orders itself, so a bundle may carry inactive rows."""

    model: str
    effort: str
    max_turns: int
    idioma: str
    tool_policy: dict[str, Any]
    secoes: tuple[SectionData, ...] = ()
    skills: tuple[SkillData, ...] = ()
    version_id: UUID | None = None
    versao: int | None = None
    #: Julia v2: the version's content tables (textos / ferramentas / decisões /
    #: org-spec declarations). ``None`` = a legacy agent (``conteudo_modo='legado'``)
    #: whose compiler strings are still the pre-v2 ones; a bundle (even an empty one)
    #: = every human-readable string comes from rows.
    conteudo: "ConteudoBundle | None" = None
    #: The version's provider (hash payload of a content-mode compile).
    provider: str = "anthropic"
    #: Julia v2 shared skill library: the library versions this agent version PINS (migration 039).
    #: They join the skills index and the on-demand layer; a content-mode hash covers them.
    skill_refs: "tuple[SkillRef, ...]" = ()


@dataclass(frozen=True)
class TextoData:
    chave: str
    conteudo: str
    id: UUID | None = None


@dataclass(frozen=True)
class FerramentaData:
    ferramenta: str
    descricao: str
    ativo: bool = True
    parametros: dict[str, Any] = field(default_factory=dict)
    obrigatoria_skill: str | None = None
    id: UUID | None = None


@dataclass(frozen=True)
class OpcaoDecisao:
    valor: str
    rotulo: str
    padrao: bool = False


@dataclass(frozen=True)
class DecisaoData:
    chave: str
    titulo: str
    regra: str = ""
    opcoes: tuple[OpcaoDecisao, ...] = ()
    id: UUID | None = None


@dataclass(frozen=True)
class SpecDefData:
    """One org-spec declaration: the ``{{org.<chave>}}`` placeholder the definition
    uses, how Studio asks the org for it, and whether an instance may run without it."""

    chave: str
    rotulo: str
    descricao: str = ""
    tipo: str = "texto"
    obrigatoria: bool = True
    exemplo: str | None = None
    id: UUID | None = None


@dataclass(frozen=True)
class CriterioData:
    chave: str
    rotulo: str
    descricao_modelo: str
    grupo: str = ""
    ordem: int = 0
    #: ``(valor, rotulo, descricao_modelo)`` triples.
    opcoes: tuple[tuple[str, str, str], ...] = ()


@dataclass(frozen=True)
class EstagioData:
    chave: str
    rotulo: str
    descricao: str
    ordem: int = 0


@dataclass(frozen=True)
class QualificacaoData:
    """The pinned qualification standard version as DATA for the prompt (A-QUAL's tables, loaded
    by the caller). Every word is a row; the compiler only orders and lays it out."""

    versao_id: UUID | None
    criterios: tuple[CriterioData, ...] = ()
    estagios: tuple[EstagioData, ...] = ()
    #: Criteria chaves required before the agent may offer properties (data, not code).
    minimo_para_ofertar: tuple[str, ...] = ()
    #: ``(criterio chave, rotulo, momento)`` — the identity requirement, its LABEL (what the model reads; the
    #: identity criteria are not in ``criterios``, so the label travels here) and WHEN it is asked (data).
    identidade: tuple[tuple[str, str, str], ...] = ()


@dataclass(frozen=True)
class ConteudoBundle:
    textos: tuple[TextoData, ...] = ()
    ferramentas: tuple[FerramentaData, ...] = ()
    decisoes: tuple[DecisaoData, ...] = ()
    specs: tuple[SpecDefData, ...] = ()

    def texto(self, chave: str) -> str:
        """The row's text, ``""`` when the row is missing (the compiler turns a
        missing/blank required key into a blocking warning — never into a default)."""
        for t in self.textos:
            if t.chave == chave:
                return t.conteudo
        return ""


@dataclass(frozen=True)
class CollectionSummary:
    slug: str
    nome: str
    tag: str | None
    descricao: str
    doc_count: int
    #: Additive to §C's summary (default 0): the collection's display order,
    #: so the compiled list follows the UI order deterministically
    #: (sorted by ``(ordem, slug)`` — never by provider row order).
    ordem: int = 0


@dataclass(frozen=True)
class ClientEntryData:
    tipo: str
    titulo: str
    conteudo: str
    status: str = "ativo"


@dataclass(frozen=True)
class ClientBundle:
    nome: str
    resumo: str
    entradas: tuple[ClientEntryData, ...] = ()
    id: UUID | None = None


@dataclass(frozen=True)
class ConfigValidacao:
    """How org-spec values are validated: ``modo`` ``report`` (accept + warn) | ``block`` (refuse), and the public
    hosts a ``url`` spec may use besides the org's ``dominios_permitidos``."""

    modo: str = "report"
    hosts_publicos: tuple[str, ...] = ()

    @property
    def bloqueia(self) -> bool:
        return self.modo == "block"


@dataclass(frozen=True)
class CompileInput:
    agent_nome: str
    version: VersionBundle
    knowledge: tuple[CollectionSummary, ...]
    client: ClientBundle | None
    tool_policy: dict[str, Any]
    #: ``None`` = compile the DEFINITION (``{{org.x}}`` placeholders stay visible in the
    #: text; this is the draft/publish hash). A mapping (possibly empty) = compile it FOR
    #: AN ORG: every placeholder is replaced by that org's value and the hash covers the
    #: resolved content. Only meaningful in content mode.
    org_specs: "dict[str, str] | None" = None
    #: Other slices' hash-covered inputs (the pinned qualification-standard version, the
    #: shared-skill pins, ...) — JSON-serialisable, merged into the hash payload verbatim.
    extras: "dict[str, Any] | None" = None
    #: Channel agent (``owner_product`` set) — selects the channel-applicable required texts.
    canal: bool = False
    #: The pinned qualification standard rendered as the "Qualificação" block (static layer).
    qualificacao: "QualificacaoData | None" = None
    #: Org-spec validation config (mode + public hosts) the compiler re-validates stored values with (CONTRACT §E2).
    spec_validacao: ConfigValidacao = field(default_factory=ConfigValidacao)


# ── Compiler output ─────────────────────────────────────────────────────────


@dataclass(frozen=True)
class ManifestOrigin:
    tipo: str  # "secao" | "auto"
    id: UUID | None
    campo: str | None


@dataclass(frozen=True)
class ManifestSection:
    chave: str
    titulo: str
    origem: ManifestOrigin
    #: ``None`` for content that reaches the model OUTSIDE the system prompt (tool
    #: descriptions, runtime texts, decisions) — attributed to its row all the same.
    inicio: int | None
    fim: int | None
    chars: int
    tokens: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "chave": self.chave,
            "titulo": self.titulo,
            "origem": {
                "tipo": self.origem.tipo,
                "id": str(self.origem.id) if self.origem.id is not None else None,
                "campo": self.origem.campo,
            },
            "inicio": self.inicio,
            "fim": self.fim,
            "chars": self.chars,
            "tokens": self.tokens,
        }


@dataclass(frozen=True)
class OnDemandItem:
    tipo: str  # "skill" | "arquivo_skill" | "colecao"
    nome: str
    caminho: str | None
    chars: int
    tokens: int
    gatilho: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "tipo": self.tipo,
            "nome": self.nome,
            "caminho": self.caminho,
            "chars": self.chars,
            "tokens": self.tokens,
            "gatilho": self.gatilho,
        }


@dataclass(frozen=True)
class CompileWarning:
    codigo: str
    mensagem: str
    bloqueante: bool

    def to_dict(self) -> dict[str, Any]:
        return {"codigo": self.codigo, "mensagem": self.mensagem, "bloqueante": self.bloqueante}


@dataclass(frozen=True)
class CompiledPrompt:
    texto: str
    hash: str
    manifest: list[ManifestSection]
    tokens_estimados: int
    sob_demanda: list[OnDemandItem]
    #: Additive to §C's dataclass: the compile warnings the endpoint returns
    #: and publish blocks on (§C "Compile warnings").
    avisos: list[CompileWarning] = field(default_factory=list)
    #: Content mode: the (org-resolved when compiled for an org) rows the model also receives
    #: outside ``texto`` — the runtime reads tool descriptions / texts from HERE, never from
    #: code. ``None`` for a legacy agent.
    conteudo: ConteudoBundle | None = None
    #: Required org specs the org has not filled (compile-for-org only).
    specs_faltando: tuple[str, ...] = ()
    #: Prompt-caching breakpoint: the offset in ``texto`` where the STATIC prefix (definition with
    #: this org's specs resolved, skills, knowledge index, tools) ends and the dynamic layer (the
    #: client in focus) begins. Everything before it is byte-stable across an org's turns.
    ponto_cache: int = 0
    #: Per-PART hashes (``app.studio.partes``): WHAT of the spec changed between two compiles; eval consolidation
    #: compares them per case. Empty only for a hand-built ``CompiledPrompt`` (tests).
    partes: dict[str, str] = field(default_factory=dict)

    @property
    def bloqueado(self) -> bool:
        return any(w.bloqueante for w in self.avisos)

    def manifest_json(self) -> list[dict[str, Any]]:
        return [m.to_dict() for m in self.manifest]


# ── §J2.1 Eval gate seam ────────────────────────────────────────────────────


@dataclass(frozen=True)
class GateRun:
    id: UUID
    score: float | None
    limiar: float
    compiled_hash: str
    status: str
    #: Additive (H1): ``True`` only for a run over EVERY active case at run
    #: time (``case_ids`` omitted). A subset run never satisfies the gate.
    #: Defaults to ``False`` — fail closed for any constructor that predates it.
    completa: bool = False
    #: Additive (H1): number of cases the run covered; the gate needs >= 1.
    total: int = 0


class EvalGate(Protocol):
    def latest_concluded_run(self, org_id: UUID, version_id: UUID) -> GateRun | None:
        """The newest ``concluida`` run of the version that is ``completa``
        (H1 — a later subset run must never hide the complete one)."""
        ...

    def mecanismo_requisito(self, org_id: UUID, agent_id: UUID, version_id: UUID) -> MecanismoRequisito:
        """Julia v2 A-EVAL: what the publish gate needs to know about the multi-turn mechanism suite
        (required?, active cases, newest LIVE-driver run, whether the judge suite blocks)."""
        ...


class FakeEvalGate:
    """In-memory :class:`EvalGate`; tests set runs with :meth:`set_run`."""

    def __init__(self) -> None:
        self._runs: dict[tuple[UUID, UUID], GateRun] = {}
        self._mecanismo: dict[tuple[UUID, UUID], MecanismoRequisito] = {}

    def set_run(self, org_id: UUID, version_id: UUID, run: GateRun | None) -> None:
        if run is None:
            self._runs.pop((org_id, version_id), None)
        else:
            self._runs[(org_id, version_id)] = run

    def latest_concluded_run(self, org_id: UUID, version_id: UUID) -> GateRun | None:
        return self._runs.get((org_id, version_id))

    def set_mecanismo(self, org_id: UUID, version_id: UUID, req: MecanismoRequisito) -> None:
        self._mecanismo[(org_id, version_id)] = req

    def mecanismo_requisito(self, org_id: UUID, agent_id: UUID, version_id: UUID) -> MecanismoRequisito:
        return self._mecanismo.get((org_id, version_id), MecanismoRequisito())


# ── Knowledge catalog seam (compile input from BE-KE's tables) ──────────────


class KnowledgeCatalog(Protocol):
    def collection_summaries(self, org_id: UUID, agent_id: UUID) -> list[CollectionSummary]:
        """Every collection of the agent with its ACTIVE document count."""
        ...


class FakeKnowledgeCatalog:
    """In-memory :class:`KnowledgeCatalog`; tests set summaries with :meth:`set`."""

    def __init__(self) -> None:
        self._by_agent: dict[tuple[UUID, UUID], list[CollectionSummary]] = {}

    def set(self, org_id: UUID, agent_id: UUID, summaries: list[CollectionSummary]) -> None:
        self._by_agent[(org_id, agent_id)] = list(summaries)

    def collection_summaries(self, org_id: UUID, agent_id: UUID) -> list[CollectionSummary]:
        return list(self._by_agent.get((org_id, agent_id), []))
