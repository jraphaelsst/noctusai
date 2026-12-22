"""In-memory deterministic `VistaCRMAdapter` for dev + tests.

Distinct from `FakeVistaClient` (the low-level endpoint-shape fake) —
this is the domain-shape fake: seed it with `{code: PropertyData}` and
calls return the seeded PropertyData (or ``None`` when the code isn't
registered).

Use this in product tests / dev when you don't want to drive raw Vista
payloads through the showcase normalizers.

**Both halves of the seam live here.** When `VistaCRMAdapter` grew
`get_imovel` / `list_imoveis` (roadmap P2.0b), this Fake grew them in the
same commit. A Protocol method with only a Real implementation is a
half-shipped seam: it silently forces every consumer of the new method into
integration tests against a live tenant, which is the failure
`KB § PATTERNS/backend/seed-fake-real-adapter.md` exists to prevent.
"""

from __future__ import annotations

import copy
from datetime import date, datetime
from typing import Any, Mapping, Optional

from noctusai_lib.integrations.vista.client import (
    INCLUIR_NAO_PUBLICADOS,
    VistaError,
    VistaNotFound,
    VistaPermissionDenied,
    VistaRecordUnpublished,
    VistaWriteNotApplied,
    exigir_campos_de_proprietario,
    extract_relation,
    validate_cliente_update_payload,
    validate_fotos_payload,
    validate_imovel_update_payload,
    validate_lead_payload,
    validate_cliente_novo_payload,
)
from noctusai_lib.integrations.vista.clientes import (
    CAMPOS_TELEFONE,
    REL_HISTORICO,
    ClienteVista,
    final_do_telefone,
    parse_cliente_vista,
)
from noctusai_lib.integrations.vista.escritas import (
    ClienteCriado,
    FotosCadastradas,
    LeadEnviado,
    descricao_fotos as _descricao_fotos,
    exigir_um_criterio as _exigir_um_criterio,
    parse_cliente_criado,
    parse_fotos_resposta,
    parse_lead_resposta,
)
from noctusai_lib.integrations.vista.observacoes import (
    OBS_CLIENTE,
    campo_obs,
    compor_campos,
    compor_campos_em,
    compor_nota,
    exigir_motivo,
)
from noctusai_lib.integrations.vista.video_destaque import (
    JA_ALINHADO,
    RELACAO_VIDEO,
    DiferencasVideo,
    PlanoVideo,
    VideoDestaqueSubstituido,
    compor_realinhamento,
    compor_remocao,
    compor_substituicao,
    diferencas_video,
    gravar_video,
    recusa_de_duplicidade,
    youtube_id,
)
from noctusai_lib.primitives.timeutil import platform_tz
from noctusai_lib.domain.real_estate import (
    Imovel,
    ImovelFoto,
    ImovelPage,
    ImovelVideo,
    PropertyData,
    parse_imovel_fotos,
    parse_imovel_videos,
)


#: Vista `filter` key -> `Imovel` attribute, for the keys `search_imoveis` can evaluate in memory.
_FILTER_ATTRS = {
    "Codigo": "codigo", "Status": "status", "Categoria": "categoria", "Bairro": "bairro", "Cidade": "cidade",
    "ValorVenda": "valor_venda", "ValorLocacao": "valor_locacao", "Dormitorios": "dormitorios", "Suites": "suites",
    "Vagas": "vagas", "Empreendimento": "empreendimento", "DataAtualizacao": "data_atualizacao",
}
_COMPARATORS = (">", "<", ">=", "<=", "like", "!=")


def _norm(value: Any) -> Any:
    return value.casefold() if isinstance(value, str) else value


def _num(value: Any) -> Any:
    try:
        return float(value)
    except (TypeError, ValueError):
        return value


def _like(text: Any, pattern: Any) -> bool:
    import re

    if text is None:
        return False
    rx = "".join(".*" if ch == "%" else re.escape(ch) for ch in str(pattern))
    return re.fullmatch(rx, str(text), flags=re.IGNORECASE | re.DOTALL) is not None


def _match(actual: Any, wanted: Any) -> bool:
    """One filter clause, Vista's operator grammar: equality, list-IN, `[lo, hi]` range, `[op, value]` comparison."""
    if isinstance(wanted, list):
        if len(wanted) == 2 and wanted[0] in _COMPARATORS:
            op, ref = wanted
            if op == "like":
                return _like(actual, ref)
            if op == "!=":
                return _norm(actual) != _norm(ref)
            if actual is None:
                return False
            a, r = (_num(actual), _num(ref)) if not hasattr(actual, "isoformat") else (actual.isoformat(), str(ref))
            return {">": a > r, "<": a < r, ">=": a >= r, "<=": a <= r}[op]
        if len(wanted) == 2 and all(isinstance(x, (int, float)) for x in wanted):
            return actual is not None and wanted[0] <= _num(actual) <= wanted[1]
        return _norm(actual) in {_norm(x) for x in wanted}
    return _norm(actual) == _norm(wanted)


def _chave_de_ordem(valor: Any) -> tuple[int, str]:
    """Numeric strings compare as numbers (Vista's `Codigo`), everything else as text."""
    t = str(valor or "")
    return (len(t), t) if t.isdigit() else (0, t)


def _cliente_casa(valor: Any, regra: Any) -> bool:
    if isinstance(regra, dict):  # a relation (`historicos`): some ONE entry matches every condition
        return bool(_entradas_que_casam(valor, regra))
    if not isinstance(regra, list):
        return str(valor or "") == str(regra)
    if len(regra) == 2 and regra[0] in (">=", "<=", ">", "<"):
        v, alvo = str(valor or ""), str(regra[1])
        return bool(v) and {">=": v >= alvo, "<=": v <= alvo, ">": v > alvo, "<": v < alvo}[regra[0]]
    raise NotImplementedError(f"FakeVistaAdapter.list_clientes: filter rule {regra!r}")


def _entradas_que_casam(relacao: Any, regras: dict) -> dict[str, dict]:
    """The entries of a relation that match EVERY condition (dict-keyed like Vista). Measured live 2026-12-22 on `historicos`: the list
    answers with the relation holding only the matching entries, and text equality ignores case ("Novo Atendimento" for "Novo atendimento").
    That both conditions hold on the SAME entry is this double's reading; Vista's is not proven (vista.md § 6e)."""
    def casa(entrada: dict, campo: str, regra: Any) -> bool:
        if isinstance(regra, list):
            return _cliente_casa(entrada.get(campo), regra)
        return str(entrada.get(campo) or "").strip().casefold() == str(regra).strip().casefold()

    entradas = extract_relation({"r": relacao}, "r")
    return {str(e.get("Codigo") or n): dict(e) for n, e in enumerate(entradas, 1) if all(casa(e, k, v) for k, v in regras.items())}


class FakeVistaAdapter:
    """In-memory ``VistaCRMAdapter`` stand-in.

    Seed at construction (``data={...}`` for `PropertyData`, ``imoveis={...}``
    for `Imovel`) or via ``add_property`` / ``add_imovel``. Getters return the
    seeded value or ``None``; never raise.

    The two stores are independent on purpose — a test exercising only the
    YouTube fan-out seeds `PropertyData` and never thinks about `Imovel`,
    and vice versa.
    """

    def __init__(
        self,
        data: dict[str, PropertyData] | None = None,
        imoveis: dict[str, Imovel] | None = None,
        fotos: dict[str, dict[str, Any]] | None = None,
        corretores: list[dict[str, Any]] | None = None,
        clientes: list[dict[str, Any]] | None = None,
        incluir_nao_publicados: bool = INCLUIR_NAO_PUBLICADOS,
    ) -> None:
        self._data: dict[str, PropertyData] = dict(data or {})
        #: Parity with `VistaRESTAdapter(incluir_nao_publicados=...)` / `VistaClient`: ON (the default) => a detalhes read of an
        #: UNPUBLISHED listing (`exibir_no_site=False`) returns the record, as Vista does with `showInternal`+`showSuspended`;
        #: OFF => the `VistaRecordUnpublished` stub of a flag-less read (vista.md § 4.1).
        self._incluir_nao_publicados = incluir_nao_publicados
        self._imoveis: dict[str, Imovel] = dict(imoveis or {})
        # Dict-shaped like the real ``Foto`` payload (keyed by photo code),
        # NOT pre-parsed `ImovelFoto`s — so `list_imovel_fotos` exercises
        # `parse_imovel_fotos`'s dict-keyed normalization on the Fake too.
        self._fotos: dict[str, dict[str, Any]] = dict(fotos or {})
        # The broker roster, Vista's own dict shape (`Codigo`, `Nome`, ...), served page by page like `/corretores/listar`.
        self._corretores: list[dict[str, Any]] = [dict(c) for c in (corretores or [])]
        # Vista's client list, Vista's own dict shape (`Codigo`, `Nome`, `Celular`, ...), paged like `/clientes/listar`.
        self._clientes: list[dict[str, Any]] = [dict(c) for c in (clientes or [])]
        self.clientes_fields_asked: list[Optional[list[str]]] = []
        self._escrita_permitida: Optional[bool] = True
        self._erro_escrita: Optional[Exception] = None
        self._atualizacoes: list[tuple[str, dict[str, Any]]] = []
        self._registros: dict[str, dict[str, Any]] = {}
        self._erro_leitura: Optional[Exception] = None
        #: codigo -> the owners of the listing (raw), or the error its read raises; and every read asked: `(codigo, fields)`.
        self._proprietarios: dict[str, list[dict[str, Any]] | Exception] = {}
        self.proprietarios_pedidos: list[tuple[str, list[str]]] = []
        # The `Video` relation, raw (dict-keyed or list, Vista's shape) + per-code errors (unpublished / unknown / 404).
        self._videos: dict[str, Any] = {}
        self._erros_videos: dict[str, Exception] = {}
        #: Every `Video` relation write that would have reached Vista: `("incluir", code, link)` / `("ocultar", code, entry Codigo)`.
        self.videos_relacao_escritas: list[tuple[str, str, str]] = []
        # Read-after-write lag of the relation (`atrasar_leitura_videos`): per code, N reads after a write still show the old one.
        self._atraso_videos: dict[str, int] = {}
        self._videos_defasados: dict[str, list[Any]] = {}  # code -> [pre-write relation, reads left]
        # The outbox-handler writes (lead / fotos / cliente): recorded, never sent; per-operation seeded errors.
        self._erros_escrita: dict[str, Exception] = {}
        self._leads: list[dict[str, Any]] = []
        self._lead_sem_codigo = False
        self._ignora_corretor = False
        self._clientes_criados: list[tuple[str, dict[str, Any]]] = []
        self._proximo_cliente = 90001
        self._fotos_enviadas: list[tuple[str, dict[str, str]]] = []
        self._fotos_falhas: set[str] = set()
        self._clientes_atualizados: list[tuple[str, dict[str, Any]]] = []

    # ── PropertyData surface ──

    def add_property(self, code: str, prop: PropertyData) -> None:
        self._data[code] = prop

    async def get_property(self, code: str) -> PropertyData | None:
        return self._data.get(code)

    # ── Imovel surface ──

    def add_imovel(self, imovel: Imovel) -> None:
        """Register an `Imovel`, keyed by its own `codigo`.

        Takes the model rather than a ``(code, model)`` pair — the code is
        already on it, and accepting both invites them to disagree.
        """
        self._imoveis[imovel.codigo] = imovel

    async def get_imovel(self, code: str) -> Optional[Imovel]:
        return self._imoveis.get(code)

    # ── Corretor roster surface ──

    def add_corretor(self, corretor: dict[str, Any]) -> None:
        """Register one roster row in Vista's own shape (`{"Codigo": "16", "Nome": "...", "Email": ...}`)."""
        self._corretores.append(dict(corretor))

    def clear_corretores(self) -> None:
        self._corretores.clear()

    async def list_corretores(
        self, *, page: int = 1, page_size: int = 50, fields: Optional[list[str]] = None
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """Paginate the seeded roster. `fields` is honoured by projecting the row (a key that ignores it answers every seeded key)."""
        total = len(self._corretores)
        inicio = max(0, (page - 1) * page_size)
        itens = [dict(c) for c in self._corretores[inicio : inicio + page_size]]
        return itens, {"total": total, "paginas": max(1, (total + page_size - 1) // page_size), "pagina": page, "quantidade": page_size}

    # ── Cliente surface ──

    def add_cliente(self, cliente: dict[str, Any]) -> None:
        self._clientes.append(dict(cliente))

    async def list_clientes(
        self, *, page: int = 1, page_size: int = 50, fields: Optional[list[Any]] = None, filter_: Optional[dict] = None, order: Optional[dict] = None
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """Paginate the seeded clients; `fields` projects each row (plus `Codigo`) and is recorded in `clientes_fields_asked`.
        `filter_` supports equality and `[op, value]`; an operator the Fake does not know raises (never a silent "everything matches")."""
        self.clientes_fields_asked.append(list(fields) if fields is not None else None)
        achados = [c for c in self._clientes if all(_cliente_casa(c.get(k), v) for k, v in (filter_ or {}).items())]
        for campo, sentido in reversed(list((order or {}).items())):
            achados.sort(key=lambda c: _chave_de_ordem(c.get(campo)), reverse=str(sentido).lower() == "desc")
        nomes = {n for f in (fields or []) for n in (f if isinstance(f, dict) else (f,))} | {"Codigo"}
        total = len(achados)
        inicio = max(0, (page - 1) * page_size)
        itens = []
        relacoes = {k: v for k, v in (filter_ or {}).items() if isinstance(v, dict)}
        for c in achados[inicio : inicio + page_size]:
            c = {**c, **{k: _entradas_que_casam(c.get(k), v) for k, v in relacoes.items()}}
            itens.append(dict(c) if fields is None else {k: v for k, v in c.items() if k in nomes})
        return itens, {"total": total, "paginas": max(1, (total + page_size - 1) // page_size), "pagina": page, "quantidade": page_size}

    # ── Foto surface ──

    def add_imovel_fotos(self, codigo: str, fotos_raw: dict[str, Any]) -> None:
        """Seed one imóvel's gallery with a raw, dict-keyed-by-photo-code
        payload — the same wire shape Vista sends, e.g.
        ``{"1": {"Codigo": "1", "Foto": "https://...", "Destaque": "Sim"}}``.
        """
        self._fotos[codigo] = fotos_raw

    async def list_imovel_fotos(self, codigo: str) -> list[ImovelFoto]:
        """Read-only photo gallery for one imóvel; ``[]`` when unseeded."""
        return parse_imovel_fotos(self._fotos.get(codigo, {}))

    # ── Owners (`proprietarios` relation) ──

    def add_imovel_proprietarios(self, codigo: str, proprietarios: list[dict[str, Any]] | Exception) -> None:
        """Seed one listing's owners (Vista's own dicts) or the error its read raises (unpublished / unknown / down)."""
        self._proprietarios[codigo] = proprietarios

    async def list_imovel_proprietarios(self, codigo: str, *, fields: list[str]) -> list[dict[str, Any]]:
        campos = exigir_campos_de_proprietario(fields)
        self.proprietarios_pedidos.append((codigo, list(campos)))
        achado = self._proprietarios.get(codigo)
        if isinstance(achado, Exception):
            raise achado
        if achado is None and codigo not in self._imoveis:
            raise VistaNotFound(404, f"imovel {codigo!r} does not exist", "/imoveis/detalhes")
        return [{k: v for k, v in p.items() if k in campos} for p in (achado or [])]

    # ── Video surface ──

    def add_imovel_videos(self, codigo: str, videos_raw: Any) -> None:
        """Seed one imóvel's raw `Video` relation (Vista's shape), e.g.
        ``{"1": {"Codigo": "11458", "VideoCodigo": "1", "Video": "<id>", "Tipo": "youtube"}}`` -- `Codigo` (`id_vista`) is how the
        hide/promote writes IDENTIFY the entry (an entry without it is left out, like on the Real, whose PUT key is resolved from it)."""
        self._videos[codigo] = videos_raw

    def falhar_videos(self, codigo: str, erro: Optional[Exception]) -> None:
        """Make `list_imovel_videos(codigo)` raise `erro` (e.g. `VistaRecordUnpublished`); None clears it."""
        if erro is None:
            self._erros_videos.pop(codigo, None)
        else:
            self._erros_videos[codigo] = erro

    def atrasar_leitura_videos(self, codigo: str, leituras: int) -> None:
        """Model Vista's eventually-consistent relation read (prod 2026-12-17, ONE8048: the entry a POST created was listed only a
        minute later): after each `Video` relation write on `codigo`, the next `leituras` reads (`list_imovel_videos` and the
        featured-video planning read) still show the relation as it was before the write; the next one shows it. 0 clears it."""
        if leituras > 0:
            self._atraso_videos[codigo] = int(leituras)
        else:
            self._atraso_videos.pop(codigo, None)
            self._videos_defasados.pop(codigo, None)

    def _antes_de_escrever_video(self, code: str) -> None:
        atraso = self._atraso_videos.get(code)
        if not atraso:
            return
        pendente = self._videos_defasados.get(code)
        antiga = pendente[0] if pendente and pendente[1] > 0 else copy.deepcopy(self._relacao_dict(code))
        self._videos_defasados[code] = [antiga, atraso]

    def _relacao_lida(self, code: str) -> Any:
        """The relation a READ sees now: the pre-write one while a lag is pending (`atrasar_leitura_videos`), else the current."""
        pendente = self._videos_defasados.get(code)
        if pendente and pendente[1] > 0:
            pendente[1] -= 1
            return copy.deepcopy(pendente[0])
        return self._videos.get(code)

    async def list_imovel_videos(self, codigo: str) -> list[ImovelVideo]:
        """The seeded relation through `parse_imovel_videos`; ``[]`` when unseeded; a seeded error is raised."""
        if codigo in self._erros_videos:
            raise self._erros_videos[codigo]
        return parse_imovel_videos(self._relacao_lida(codigo))

    def permitir_escrita(self, permitido: Optional[bool], erro: Optional[Exception] = None) -> None:
        """Seed the write side: the probe verdict (`True`/`False`/`None`) and an optional error every `atualizar_imovel` raises."""
        self._escrita_permitida = permitido
        self._erro_escrita = erro

    @property
    def atualizacoes(self) -> list[tuple[str, dict[str, Any]]]:
        """Every `atualizar_imovel` that would have reached Vista: `(code, campos)`."""
        return self._atualizacoes

    def set_registro(self, code: str, registro: Mapping[str, Any]) -> None:
        """Seed the CURRENT `/imoveis/detalhes` record (Vista field names, e.g. `ObsVenda`, `ValorVenda`) an update reads before it writes."""
        self._registros[code] = dict(registro)

    def falhar_leitura(self, erro: Optional[Exception]) -> None:
        """Make the pre-write read of the current record fail with `erro` (a failed read must write nothing)."""
        self._erro_leitura = erro

    async def atualizar_imovel(
        self, code: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda", conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        validate_imovel_update_payload(code, campos)  # same validators as the Real
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        if self._erro_escrita is not None:
            raise self._erro_escrita
        if self._escrita_permitida is False:
            raise VistaPermissionDenied(401, "Permissão Negada", "/imoveis/detalhes")
        if code not in self._imoveis:
            raise VistaNotFound(404, f"imovel {code!r} does not exist", "/imoveis/detalhes")
        if self._erro_leitura is not None:
            raise self._erro_leitura
        atual = self._registros.get(code, {})
        a_enviar, linha = compor_campos(
            campos, atual, finalidade=finalidade, fonte=fonte, canal=canal, motivo=motivo, autor=autor, conversa_url=conversa_url, rotulos=rotulos)
        self._registros[code] = {**atual, **a_enviar}
        self._atualizacoes.append((code, a_enviar))
        return linha

    # ── The featured YouTube video (same planners as the Real; the relation lives in the seeded `_videos`) ──

    def _relacao_dict(self, code: str) -> dict[str, dict[str, Any]]:
        raw = self._videos.get(code)
        if isinstance(raw, list):
            raw = {str(e.get("VideoCodigo") or i + 1): dict(e) for i, e in enumerate(raw) if isinstance(e, dict)}
        relacao = {str(k): dict(v) for k, v in (raw or {}).items() if isinstance(v, dict)}
        self._videos[code] = relacao
        return relacao

    def _ler_video(self, code: str) -> dict[str, Any]:
        """The record the Real's `GET /imoveis/detalhes` would return (note + `VideoDestaque` + `Video`), with its read failures."""
        if code in self._erros_videos:  # the read (e.g. an unpublished listing) fails before anything is written
            raise self._erros_videos[code]
        if code not in self._imoveis:
            raise VistaNotFound(404, f"imovel {code!r} does not exist", "/imoveis/detalhes")
        if self._erro_leitura is not None:
            raise self._erro_leitura
        relacao = self._relacao_dict(code)
        lida = self._relacao_lida(code)
        return {**self._registros.get(code, {}), RELACAO_VIDEO: relacao if lida is relacao else lida}

    async def _gravar_video(self, code: str, montar: Any) -> VideoDestaqueSubstituido:
        if self._escrita_permitida is False:
            raise VistaPermissionDenied(401, "Permissão Negada", "/imoveis/detalhes")
        if self._erro_escrita is not None and not recusa_de_duplicidade(self._erro_escrita):
            raise self._erro_escrita
        plano: Optional[PlanoVideo] = montar(self._ler_video(code))
        if plano is None:  # already in step at the write-time read: nothing written
            return JA_ALINHADO
        return await gravar_video(code, plano, gravar_raiz=self._gravar_raiz_video, incluir=self._incluir_video,
                                  ocultar=self._ocultar_video, destacar=self._destacar_video)

    async def _gravar_raiz_video(self, code: str, plano: PlanoVideo) -> None:
        """The root `PUT /imoveis/detalhes` of a featured-video plan; a seeded DUPLICITY refusal (`falhar_escrita_imovel`) is
        raised HERE, after the read, like the Real (where the relation is still written)."""
        if self._erro_escrita is not None:
            raise self._erro_escrita
        self._registros[code] = {**self._registros.get(code, {}), **plano.campos}
        self._atualizacoes.append((code, dict(plano.campos)))

    def _entrada_video(self, code: str, video_id: str) -> dict[str, Any]:
        """The relation entry whose `Codigo` (`ImovelVideo.id_vista`) is `video_id` -- like the Real, a write naming an entry that is
        not there raises `VistaWriteNotApplied` (Vista itself answers `200 Ok` to it, live 2026-12-16)."""
        for entrada in self._relacao_dict(code).values():
            if str(entrada.get("Codigo") or "") == str(video_id):
                return entrada
        raise VistaWriteNotApplied(0, f"O vídeo de código {video_id} não está na lista de vídeos do imóvel {code}; nada foi enviado.",
                                   "/imoveis/videos")

    async def _destacar_video(self, code: str, video_id: str) -> None:
        self._talvez_falhar("video_relacao")
        self._talvez_falhar("video_destacar")
        self._antes_de_escrever_video(code)
        self._entrada_video(code, video_id).update({"Destaque": "Sim", "ExibirNoSite": "Sim"})
        self.videos_relacao_escritas.append(("destacar", code, str(video_id)))

    async def verificar_video_destaque(self, code: str, video_url: str, *, finalidade: str = "venda") -> DiferencasVideo:
        return diferencas_video(self._ler_video(code), video_url, campo_nota=campo_obs(finalidade))

    async def realinhar_video_destaque(
        self, code: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> VideoDestaqueSubstituido:
        validate_imovel_update_payload(code, {"VideoDestaque": video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        return await self._gravar_video(code, lambda atual: compor_realinhamento(
            atual, video_url, campo_nota=obs, fonte=fonte, canal=canal, motivo=motivo, autor=autor))

    async def _incluir_video(self, code: str, link: str) -> None:
        self._talvez_falhar("video_relacao")
        self._talvez_falhar("video_incluir")
        self._antes_de_escrever_video(code)
        relacao = self._relacao_dict(code)
        proximo = str(max([int(k) for k in relacao if k.isdigit()] or [0]) + 1)
        # Vista numbers the entry twice: `VideoCodigo` per listing, `Codigo` tenant-wide (our identity for it).
        ids = [int(e.get("Codigo")) for r in self._videos.values() if isinstance(r, dict) for e in r.values()
               if isinstance(e, dict) and str(e.get("Codigo") or "").isdigit()]
        relacao[proximo] = {"Codigo": str(max(ids + [90000]) + 1), "VideoCodigo": proximo, "Video": youtube_id(link),
                            "Tipo": "youtube", "Destaque": "Sim", "ExibirNoSite": "Sim"}
        self.videos_relacao_escritas.append(("incluir", code, link))

    async def _ocultar_video(self, code: str, video_id: str) -> None:
        self._talvez_falhar("video_relacao")
        self._talvez_falhar("video_ocultar")
        self._antes_de_escrever_video(code)
        self._entrada_video(code, video_id).update({"Destaque": "Nao", "ExibirNoSite": "Nao"})
        self.videos_relacao_escritas.append(("ocultar", code, str(video_id)))

    async def substituir_video_destaque(
        self, code: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> VideoDestaqueSubstituido:
        validate_imovel_update_payload(code, {"VideoDestaque": video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        return await self._gravar_video(code, lambda atual: compor_substituicao(
            atual, video_url, campo_nota=obs, fonte=fonte, canal=canal, motivo=motivo, autor=autor))

    async def remover_video_destaque(
        self, code: str, video_url: str, *, restaurar: Optional[str] = None, motivo: str, autor: str, canal: str = "NoctusAI",
        fonte: str = "NoctusAI", finalidade: str = "venda",
    ) -> VideoDestaqueSubstituido:
        validate_imovel_update_payload(code, {"VideoDestaque": video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        return await self._gravar_video(code, lambda atual: compor_remocao(
            atual, video_url, restaurar=restaurar, campo_nota=obs, fonte=fonte, canal=canal, motivo=motivo, autor=autor))

    async def pode_atualizar_imovel(self) -> Optional[bool]:
        return self._escrita_permitida

    # ── Writes for the outbox handler (2026-11-30): lead / fotos / cliente ──

    def falhar_escrita(self, operacao: str, erro: Optional[Exception]) -> None:
        """Make ONE write raise `erro` (`enviar_lead` / `criar_cliente` / `criar_cliente_resposta` (the client landed, its answer was lost) / `cadastrar_fotos_imovel` / `anotar_fotos` (the note after the photos) /
        `atualizar_cliente` / `buscar_clientes` / `video_relacao` (EVERY `Video` relation step of the featured-video writes) /
        `video_incluir` / `video_destacar` / `video_ocultar` (just that step -- the others still land))
        or the `get_cliente` / `ficha_cliente` read; None clears it."""
        if erro is None:
            self._erros_escrita.pop(operacao, None)
        else:
            self._erros_escrita[operacao] = erro

    def _talvez_falhar(self, operacao: str) -> None:
        if operacao in self._erros_escrita:
            raise self._erros_escrita[operacao]

    def lead_sem_codigo(self, ativo: bool = True) -> None:
        """Model a `/lead` reply that does not echo `Codigo` (the caller must resolve the client by search)."""
        self._lead_sem_codigo = ativo

    @property
    def leads(self) -> list[dict[str, Any]]:
        """Every lead that would have reached `POST /lead`."""
        return self._leads

    @property
    def fotos_cadastradas(self) -> list[tuple[str, dict[str, str]]]:
        """Every `POST /imoveis/fotos` that would have reached Vista: `(code, fotos)`."""
        return self._fotos_enviadas

    @property
    def clientes_atualizados(self) -> list[tuple[str, dict[str, Any]]]:
        """Every `PUT /clientes/detalhes` that would have reached Vista: `(codigo, campos incl. the Observacoes note)`."""
        return self._clientes_atualizados

    def falhar_fotos(self, chaves: list[str]) -> None:
        """Make these photo keys fail (Vista could not fetch the URL -> a 207 for that key)."""
        self._fotos_falhas = set(chaves)

    def ignorar_corretor(self, ativo: bool = True) -> None:
        """Model Vista answering "Ok" to a `/lead` that names a broker without assigning it (seen live on the PUT route)."""
        self._ignora_corretor = ativo

    @property
    def clientes_criados(self) -> list[tuple[str, dict[str, Any]]]:
        """Every client `POST /clientes/detalhes` created: `(codigo, campos)`."""
        return self._clientes_criados

    def _clientes_por(self, *, email: Optional[str], fone: Optional[str]) -> list[dict[str, Any]]:
        """Vista's own loose match: the e-mail, or the phone's last eight digits in any of its phone fields."""
        alvo = final_do_telefone(fone)
        return [c for c in self._clientes if (email and str(c.get("EmailResidencial") or "").strip().lower() == email.strip().lower())
                or (alvo and any(final_do_telefone(c.get(f)) == alvo for f in CAMPOS_TELEFONE))]

    def _novo_codigo(self) -> str:
        codigo = str(self._proximo_cliente)
        self._proximo_cliente += 1
        return codigo

    async def criar_cliente(self, campos: Mapping[str, Any]) -> ClienteCriado:
        validate_cliente_novo_payload(campos)  # same validator as the Real
        self._talvez_falhar("criar_cliente")
        digitos = "".join(ch for ch in str(campos["FonePrincipal"]) if ch.isdigit())
        for c in self._clientes_por(email=None, fone=campos["FonePrincipal"]):
            if any("".join(ch for ch in str(c.get(f) or "") if ch.isdigit()) == digitos for f in CAMPOS_TELEFONE):
                return parse_cliente_criado({"status": 400, "message": [
                    "O cadastro que você está tentando inserir já existe.", {"FonePrincipal": campos["FonePrincipal"], "Cliente_codigo": c["Codigo"]}]})
        codigo = self._novo_codigo()
        # no broker and Vista's own date, as live
        self._clientes.append({"Codigo": codigo, "DataCadastro": datetime.now(platform_tz()).date().isoformat(), **campos})
        self._clientes_criados.append((codigo, dict(campos)))
        self._talvez_falhar("criar_cliente_resposta")  # the client landed and the answer was lost
        return parse_cliente_criado({"status": 200, "Codigo": int(codigo)})

    async def ficha_cliente(self, codigo: str, *, historico: bool = False) -> ClienteVista:
        self._talvez_falhar("ficha_cliente")
        cliente = next((c for c in self._clientes if str(c.get("Codigo")) == str(codigo)), None)
        if cliente is None:
            raise VistaNotFound(404, f"cliente {codigo!r} does not exist", "/clientes/detalhes")
        return parse_cliente_vista(cliente if historico else {k: v for k, v in cliente.items() if k != REL_HISTORICO})

    async def enviar_lead(self, lead: Mapping[str, Any]) -> LeadEnviado:
        validate_lead_payload(lead)  # same validator as the Real
        self._talvez_falhar("enviar_lead")
        self._leads.append(dict(lead))
        achados = self._clientes_por(email=lead.get("email"), fone=lead.get("fone"))
        if not achados:  # Vista creates the client from the lead
            existente = {"Codigo": self._novo_codigo(), "Nome": lead.get("nome"), "VeiculoCaptacao": lead.get("veiculo"),
                         "EmailResidencial": lead.get("email"), "Celular": lead.get("fone")}
            self._clientes.append(existente)
            mensagem = "Ok."
        else:  # live 2026-12-21: it lands on the first loose match and overwrites its source label
            existente = achados[0]
            existente["VeiculoCaptacao"] = lead.get("veiculo")
            mensagem = "O cadastro foi encontrado."
        if lead.get("corretor") and not self._ignora_corretor:
            corretor = str(lead["corretor"])
            existente["CorretorCliente"] = {**(existente.get("CorretorCliente") or {}), corretor: {"Codigo": corretor}}
        corpo: dict[str, Any] = {"status": 200, "message": mensagem, "Corretor": lead.get("corretor") or 1}
        if not self._lead_sem_codigo:
            corpo["Codigo"] = int(existente["Codigo"])
        return parse_lead_resposta(corpo)

    async def cadastrar_fotos_imovel(
        self, code: str, fotos: Mapping[str, str], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> FotosCadastradas:
        validate_fotos_payload(code, fotos)
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        if code not in self._imoveis:
            raise VistaNotFound(404, f"imovel {code!r} does not exist", "/imoveis/detalhes")
        if self._erro_leitura is not None:  # the note is read FIRST: a failed read sends nothing
            raise self._erro_leitura
        self._talvez_falhar("cadastrar_fotos_imovel")
        self._fotos_enviadas.append((code, dict(fotos)))
        falhas = {k: ["Erro ao resgatar imagem %s (http_code: 0)" % fotos[k]] for k in fotos if k in self._fotos_falhas}
        corpo = {"Fotos": {k: falhas.get(k) or {"CodigoFoto": str(i + 1)} for i, k in enumerate(fotos)}}
        resultado = parse_fotos_resposta(207 if falhas else 200, corpo, list(fotos))
        if not resultado.ok:
            return resultado
        try:
            self._talvez_falhar("anotar_fotos")
            atual = self._registros.get(code, {})
            texto, linha = compor_nota(
                atual.get(obs), _descricao_fotos(resultado), fonte=fonte, canal=canal, motivo=motivo, autor=autor)
        except (VistaError, ValueError) as exc:  # mirrors the Real: the photos landed, the note did not -> surfaced, not raised
            return FotosCadastradas(resultado.status, resultado.ok, resultado.falhas, None, f"{type(exc).__name__}: {exc}"[:300])
        self._registros[code] = {**atual, obs: texto}
        self._atualizacoes.append((code, {obs: texto}))
        return FotosCadastradas(resultado.status, resultado.ok, resultado.falhas, linha, None)

    async def atualizar_cliente(
        self, codigo: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        validate_cliente_update_payload(codigo, campos)
        exigir_motivo(motivo, autor)
        cliente = next((c for c in self._clientes if str(c.get("Codigo")) == str(codigo)), None)
        if cliente is None:
            raise VistaNotFound(404, f"cliente {codigo!r} does not exist", "/clientes/detalhes")
        self._talvez_falhar("atualizar_cliente")
        a_enviar, linha = compor_campos_em(
            OBS_CLIENTE, campos, cliente, fonte=fonte, canal=canal, motivo=motivo, autor=autor, conversa_url=conversa_url, rotulos=rotulos)
        cliente.update(a_enviar)
        self._clientes_atualizados.append((str(codigo), a_enviar))
        return linha

    async def get_cliente(self, codigo: str, *, fields: list[str]) -> dict[str, Any]:
        self._talvez_falhar("get_cliente")
        cliente = next((c for c in self._clientes if str(c.get("Codigo")) == str(codigo)), None)
        if cliente is None:
            raise VistaNotFound(404, f"cliente {codigo!r} does not exist", "/clientes/detalhes")
        return {"Codigo": str(cliente["Codigo"]), **{f: cliente.get(f) for f in fields if f != "Codigo"}}

    async def buscar_clientes(
        self, *, email: Optional[str] = None, fone: Optional[str] = None, limite: int = 5
    ) -> list[dict[str, Any]]:
        _exigir_um_criterio(email, fone)
        self._talvez_falhar("buscar_clientes")
        return [{"Codigo": str(c["Codigo"]), "Nome": c.get("Nome")} for c in self._clientes_por(email=email, fone=fone)][:limite]

    def set_destaques(self, codes: list[str]) -> None:
        self._destaques = list(codes)

    async def refresh_imovel(self, code: str) -> Imovel:
        """Detalhes-only read: the seeded imóvel WITHOUT its listar-only fields; `VistaNotFound` when unseeded,
        `VistaRecordUnpublished` when seeded with `exibir_no_site=False` (same split as the Real)."""
        imovel = self._imoveis.get(code)
        if imovel is None:
            raise VistaNotFound(404, f"imovel {code!r} does not exist", "/imoveis/detalhes")
        if imovel.exibir_no_site is False and not self._incluir_nao_publicados:
            # The stub body keeps the persistent `Corretor` relation (dict keyed by broker code), like the Real.
            relacao = {str(c.codigo or n): {"Codigo": c.codigo, "Nome": c.nome, "Email": c.email, "Fone": c.fone} for n, c in enumerate(imovel.corretores)}
            raise VistaRecordUnpublished(code, "/imoveis/detalhes", ["Corretor"], {"Corretor": relacao})
        return imovel.model_copy(update={"foto_destaque": None, "banheiro_social": None, "codigo_imobiliaria": None})

    async def list_changed_since(self, since: date, *, page_size: int = 50) -> ImovelPage:
        """Seeded imóveis newest-first with `data_atualizacao >= since` (same contract as the Real)."""
        publicados = [i for i in self._imoveis.values() if i.exibir_no_site is not False]  # an unpublished code is invisible to listar
        todos = sorted((i for i in publicados if i.data_atualizacao is not None), key=lambda i: i.data_atualizacao, reverse=True)
        novos = [i for i in todos if i.data_atualizacao >= since]
        pages = max(1, (len(publicados) + page_size - 1) // page_size)
        lidas = min(pages, max(1, (len(novos) + page_size) // page_size))
        return ImovelPage(items=novos, total=len(publicados), page=lidas, pages=pages)

    async def list_destaques(self) -> list[str]:
        return list(getattr(self, "_destaques", []))

    async def search_imoveis(
        self,
        *,
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        max_results: int = 200,
        with_detalhes: bool = False,
    ) -> ImovelPage:
        """Evaluate a Vista `filter` over the seeded imóveis (same operator grammar as the Real).

        Supported keys: `_FILTER_ATTRS` plus `ExibirNoSite` ("Sim" matches anything not explicitly
        unpublished, mirroring the real key's published-only grant). An unsupported key raises
        `ValueError` rather than silently matching everything -- a Fake that ignores a filter would
        let a consumer's wrong filter pass its tests. `with_detalhes` is accepted and ignored.
        """
        items = list(self._imoveis.values())
        for key, wanted in (filter_ or {}).items():
            if key == "ExibirNoSite":
                want_pub = _norm(wanted) == "sim"
                items = [i for i in items if (i.exibir_no_site is not False) == want_pub]
            elif key in _FILTER_ATTRS:
                attr = _FILTER_ATTRS[key]
                items = [i for i in items if _match(getattr(i, attr), wanted)]
            else:
                raise ValueError(f"FakeVistaAdapter.search_imoveis: unsupported filter key {key!r}")
        for key, direction in (order or {}).items():
            attr = _FILTER_ATTRS.get(key)
            if attr is None:
                raise ValueError(f"FakeVistaAdapter.search_imoveis: unsupported order key {key!r}")
            items.sort(key=lambda i, a=attr: (getattr(i, a) is None, getattr(i, a)), reverse=str(direction).lower() == "desc")
        total = len(items)
        return ImovelPage(items=items[:max_results], total=total, page=1, pages=max(1, (total + 49) // 50))

    async def list_imoveis(
        self, *, page: int = 1, page_size: int = 50, with_detalhes: bool = False
    ) -> ImovelPage:
        """Paginate the seeded imóveis in insertion order.

        `with_detalhes` is accepted and ignored: the Fake's imóveis are
        already whole, so there is no second call to make. Honouring the
        signature still matters — a consumer that passes it must not break
        when swapped onto the Fake, which is the point of the seam.
        """
        items = list(self._imoveis.values())
        total = len(items)
        pages = max(1, (total + page_size - 1) // page_size)
        start = max(0, (page - 1) * page_size)
        return ImovelPage(
            items=items[start : start + page_size],
            total=total,
            page=page,
            pages=pages,
        )
