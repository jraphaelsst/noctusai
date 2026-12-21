"""In-memory deterministic FakeVistaClient for dev + tests.

Mirrors the public surface of `VistaClient` (the Real adapter) without
any network. Seed it with raw Vista-shaped payloads keyed by endpoint;
calls return `VistaCallResult` with the seeded `data` so the same
showcase normalizers (`vista_imovel_detalhes_to_showcase`, …) exercise
the *real* mapping code path.

The fake reproduces the two behaviors consumers depend on:

- **Config leniency** — `__init__` never raises; an *unconfigured*
  fake raises `VistaConfigError` at call time (same as the Real
  client per vista.md § 1). Pass ``configured=True`` (default) for the
  happy path.
- **Typed-error injection** — map an endpoint to a `VistaError`
  subclass instance in `errors=` and the matching call raises it,
  so tests cover the 401 / 404 / 400-field / timeout branches without
  a live tenant.

Seed-data shape::

    FakeVistaClient(
        responses={
            "/imoveis/detalhes": {
                "Codigo": "ONE10121",
                "TituloSite": "Casa com 2 dormitórios ...",
                "ValorVenda": "850000.00",
                "Caracteristicas": {"Piscina": "Sim"},
            },
        },
        errors={"/clientes/listar": VistaPermissionDenied(401, "{}", "/clientes/listar")},
    )

Validated against the live workspace behavior captured in
`SESSION-NOTES_chatbot-multichannel-2026-05-12` (live
`/imoveis/detalhes?imovel=ONE10121` returning real property data).
"""
from __future__ import annotations

from typing import Any, Mapping, Optional

from .client import (
    DEFAULT_PAGE_SIZE,
    ENDPOINTS_POR_IMOVEL,
    INCLUIR_NAO_PUBLICADOS,
    PARAMS_NAO_PUBLICADOS,
    WRITE_DENIED,
    WRITE_PERMITTED,
    VistaCallResult,
    VistaConfigError,
    VistaError,
    VistaNotFound,
    VistaPermissionDenied,
    _assert_detalhes_describes_record,
    unwrap_keyed_record,
    validate_cliente_novo_payload,
    validate_cliente_update_payload,
    validate_fotos_payload,
    validate_imovel_update_payload,
    validate_lead_payload,
    validate_listarcampos_family,
    validate_negocios_scope,
)
from noctusai_lib.domain.real_estate import ImovelVideo, parse_imovel_videos

from .observacoes import OBS_CLIENTE, campo_obs, compor_campos, compor_campos_em, compor_nota, exigir_motivo
from .video_destaque import (
    CAMPO_VIDEO_DESTAQUE, RELACAO_VIDEO, VIDEO_SUBCAMPOS, PlanoVideo, compor_realinhamento, compor_remocao, compor_substituicao,
    youtube_id,
)


class FakeVistaClient:
    """Deterministic in-memory `VistaClient` stand-in.

    Every domain helper resolves its endpoint, then either raises the
    seeded `VistaError` for that endpoint or returns a `VistaCallResult`
    wrapping the seeded payload (`{}` when nothing was seeded — a
    valid empty Vista response). `latency_ms` is fixed at 0; the call
    is recorded in `self.calls` as `(endpoint, params_keys)` for
    post-hoc assertions.
    """

    def __init__(
        self,
        responses: Optional[dict[str, Any]] = None,
        errors: Optional[dict[str, VistaError]] = None,
        *,
        configured: bool = True,
        base_url: str = "https://fake-vista.local",
        incluir_nao_publicados: bool = INCLUIR_NAO_PUBLICADOS,
        nao_publicados: Optional[dict[str, Any]] = None,
    ) -> None:
        self._responses: dict[str, Any] = dict(responses or {})
        #: Parity with `VistaClient(incluir_nao_publicados=...)`: the per-property endpoints carry `showInternal` + `showSuspended`.
        self._incluir_nao_publicados = incluir_nao_publicados
        #: codigo -> the `/imoveis/detalhes` record of an UNPUBLISHED listing: returned only with BOTH flags, else `[]`
        #: (the live behaviour, vista.md § 4.1, probe 2026-12-16).
        self._nao_publicados: dict[str, Any] = dict(nao_publicados or {})
        self._errors: dict[str, VistaError] = dict(errors or {})
        self._configured = configured
        self._base_url = base_url.rstrip("/")
        self.calls: list[tuple[str, list[str]]] = []
        #: every `atualizar_imovel` that would have reached Vista: `(codigo, campos)`.
        self.updates: list[tuple[str, dict[str, Any]]] = []
        #: every `atualizar_cliente` that would have reached Vista: `(codigo, campos incl. the Observacoes note)`.
        self.cliente_updates: list[tuple[str, dict[str, Any]]] = []

    # ─── Parity properties (mirror VistaClient) ─────────────────────────

    @property
    def configured(self) -> bool:
        return self._configured

    @property
    def base_url(self) -> str:
        return self._base_url

    # ─── Core resolution ────────────────────────────────────────────────

    def _resolve(
        self, endpoint: str, params_keys: list[str]
    ) -> VistaCallResult:
        if not self._configured:
            raise VistaConfigError(
                "Vista is not configured (VISTA_BASE_URL / VISTA_API_KEY missing)"
            )
        if self._incluir_nao_publicados and endpoint in ENDPOINTS_POR_IMOVEL:
            params_keys = [*params_keys, *PARAMS_NAO_PUBLICADOS]
        self.calls.append((endpoint, sorted(params_keys)))
        if endpoint in self._errors:
            raise self._errors[endpoint]
        data = self._responses.get(endpoint, {})
        return VistaCallResult(
            data=data,
            status=200,
            latency_ms=0,
            endpoint=endpoint,
            params_keys=sorted(params_keys),
        )

    # ─── Domain helpers (signature-parity with VistaClient) ─────────────

    async def listar_imoveis(
        self,
        *,
        fields: list[Any],
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        return self._resolve("/imoveis/listar", ["key", "pesquisa", "showtotal"])

    async def detalhes_imovel(
        self, codigo: str, *, fields: list[Any]
    ) -> VistaCallResult:
        result = self._resolve("/imoveis/detalhes", ["imovel", "key", "pesquisa"])
        if codigo in self._nao_publicados:
            data = self._nao_publicados[codigo] if self._incluir_nao_publicados else []
            result = VistaCallResult(data=data, status=200, latency_ms=0, endpoint=result.endpoint, params_keys=result.params_keys)
        _assert_detalhes_describes_record(result, codigo)
        return result

    async def listar_conteudo_imoveis(
        self, *, fields: list[str]
    ) -> VistaCallResult:
        return self._resolve("/imoveis/listarConteudo", ["key", "pesquisa"])

    async def listar_usuarios(self, *, fields: list[str]) -> VistaCallResult:
        return self._resolve("/usuarios/listar", ["key", "pesquisa"])

    async def listar_agencias(self, *, fields: list[str]) -> VistaCallResult:
        return self._resolve("/agencias/listar", ["key", "pesquisa"])

    async def listar_clientes(
        self,
        *,
        fields: list[str],
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        # `showtotal` is in the params list because the Real client now sends
        # it — the Fake records the same param_keys the Real would, or the
        # recorded-call assertions stop meaning anything.
        return self._resolve("/clientes/listar", ["key", "pesquisa", "showtotal"])

    async def detalhes_cliente(
        self, codigo: str, *, fields: list[Any]
    ) -> VistaCallResult:
        return self._resolve("/clientes/detalhes", ["cliente", "key", "pesquisa"])

    async def listar_corretores(
        self,
        *,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
        fields: Optional[list[str]] = None,
    ) -> VistaCallResult:
        # Top-level `page` + `limit`, no `pesquisa` — the Real's wire shape
        # since the 2026-10-26 `{items, meta}` envelope. Seed the response
        # with that envelope to exercise `extract_corretores_items`.
        return self._resolve("/corretores/listar", ["key", "limit", "page"])

    # ─── Pipeline / CRM surface (parity with VistaClient, 2026-10-26) ──

    async def listar_negocios(
        self,
        *,
        fields: list[str],
        codigo_pipe: Optional[str] = None,
        codigo_cliente: Optional[str] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        # Same XOR guard as the Real — a Fake that accepted both would let a
        # consumer ship the call Vista answers with an empty body.
        validate_negocios_scope(codigo_pipe, codigo_cliente)
        scope = "codigo_pipe" if codigo_pipe else "codigo_cliente"
        return self._resolve("/negocios/listar", [scope, "key", "pesquisa", "showtotal"])

    async def detalhes_negocio(
        self, codigo: str, *, fields: Optional[list[str]] = None
    ) -> VistaCallResult:
        keys = ["codigo_negocio", "key"] + (["pesquisa"] if fields else [])
        return self._resolve("/negocios/detalhes", keys)

    async def listar_pipes(
        self, *, empresa: str = "1", fields: Optional[list[str]] = None
    ) -> VistaCallResult:
        return self._resolve("/pipes/listar", ["key", "pesquisa"])

    async def listar_agenda(
        self,
        *,
        fields: list[str],
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        return self._resolve("/agenda/listar", ["key", "pesquisa", "showtotal"])

    async def detalhes_agenda(self, codigo: str, *, fields: list[str]) -> VistaCallResult:
        return self._resolve("/agenda/detalhes", ["codigo", "key", "pesquisa"])

    async def listar_proprietarios(
        self,
        *,
        fields: list[str],
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        return self._resolve("/proprietarios/listar", ["key", "pesquisa", "showtotal"])

    async def detalhes_proprietario(self, codigo: str, *, fields: list[str]) -> VistaCallResult:
        return self._resolve("/proprietarios/detalhes", ["codigo", "key", "pesquisa"])

    async def listar_contratos(self) -> VistaCallResult:
        return self._resolve("/contratos/listar", ["key"])

    async def listar_destaques_imoveis(
        self,
        *,
        fields: Optional[list[str]] = None,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
    ) -> VistaCallResult:
        return self._resolve("/imoveis/destaques", ["key", "pesquisa"])

    async def listar_finalidades_imoveis(self) -> VistaCallResult:
        return self._resolve("/imoveis/finalidades", ["key"])

    async def historico_imovel(self, codigo: str, *, fields: list[str]) -> VistaCallResult:
        # Rides detalhes_imovel exactly like the Real, so the unpublished
        # guard fires on the Fake too.
        return await self.detalhes_imovel(codigo, fields=["Codigo", {"prontuarios": list(fields)}])

    async def historico_cliente(self, codigo: str, *, fields: list[str]) -> VistaCallResult:
        return await self.detalhes_cliente(codigo, fields=["Codigo", {"historicos": list(fields)}])

    async def listar_conteudo_clientes(self, *, fields: list[str]) -> VistaCallResult:
        return self._resolve("/clientes/listarConteudo", ["key", "pesquisa"])

    async def listar_campos(self, family: str) -> VistaCallResult:
        validate_listarcampos_family(family)
        return self._resolve(f"/{family}/listarcampos", ["key"])

    # ─── Writes (parity with VistaClient — same validation, no network) ─

    async def cadastrar_fotos_imovel(
        self, codigo: str, fotos: Mapping[str, str]
    ) -> VistaCallResult:
        # Same validator as the Real: a Fake that accepts what the Real
        # rejects lets a consumer ship a call that fails in production.
        validate_fotos_payload(codigo, fotos)
        return self._resolve("/imoveis/fotos", ["cadastro", "imovel", "key"])

    async def atualizar_imovel(
        self, codigo: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda", conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        # Same validators + same note composition as the Real; the write is RECORDED (`self.updates`), never sent anywhere. The CURRENT
        # record is read from the seeded `/imoveis/detalhes` response (a seeded error there => nothing is written, like the Real).
        validate_imovel_update_payload(codigo, campos)
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        lido = await self.detalhes_imovel(codigo, fields=["Codigo", obs, *campos.keys()])
        atual = unwrap_keyed_record(lido.data, codigo) or {}
        a_enviar, linha = compor_campos(
            campos, atual, finalidade=finalidade, fonte=fonte, canal=canal, motivo=motivo, autor=autor, conversa_url=conversa_url, rotulos=rotulos)
        escrita = self._errors.get("PUT /imoveis/detalhes")  # seed THIS to fail only the write (a read error stops before it)
        if escrita is not None:
            raise escrita
        self._resolve("/imoveis/detalhes", ["cadastro", "imovel", "key"])
        self.updates.append((codigo, a_enviar))
        return linha

    async def anotar_imovel(
        self, codigo: str, descricao: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda", conversa_url: Optional[str] = None,
    ) -> str:
        # Parity with the Real: read the seeded `/imoveis/detalhes`, record a note-only PUT in `self.updates`.
        if not codigo or not str(codigo).strip():
            raise ValueError("anotar_imovel needs the imovel codigo")
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        lido = await self.detalhes_imovel(codigo, fields=["Codigo", obs])
        atual = unwrap_keyed_record(lido.data, codigo) or {}
        texto, linha = compor_nota(atual.get(obs), descricao, fonte=fonte, canal=canal, motivo=motivo, autor=autor, conversa_url=conversa_url)
        escrita = self._errors.get("PUT /imoveis/detalhes")
        if escrita is not None:
            raise escrita
        self._resolve("/imoveis/detalhes", ["cadastro", "imovel", "key"])
        self.updates.append((codigo, {obs: texto}))
        return linha

    # ─── The featured YouTube video (parity with VistaClient: same planners, the PUT recorded in `self.updates`) ──
    async def _ler_video_destaque(self, codigo: str, obs: str) -> dict:
        lido = await self.detalhes_imovel(codigo, fields=["Codigo", obs, CAMPO_VIDEO_DESTAQUE, {RELACAO_VIDEO: list(VIDEO_SUBCAMPOS)}])
        return unwrap_keyed_record(lido.data, codigo) or {}

    def _gravar(self, codigo: str, campos: dict) -> None:
        escrita = self._errors.get("PUT /imoveis/detalhes")
        if escrita is not None:
            raise escrita
        self._resolve("/imoveis/detalhes", ["cadastro", "imovel", "key"])
        self.updates.append((codigo, campos))

    async def planejar_substituicao(
        self, codigo: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> PlanoVideo:
        validate_imovel_update_payload(codigo, {CAMPO_VIDEO_DESTAQUE: video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        return compor_substituicao(await self._ler_video_destaque(codigo, obs), video_url, campo_nota=obs, fonte=fonte, canal=canal,
                                   motivo=motivo, autor=autor)

    async def planejar_realinhamento(
        self, codigo: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> Optional[PlanoVideo]:
        validate_imovel_update_payload(codigo, {CAMPO_VIDEO_DESTAQUE: video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        return compor_realinhamento(await self._ler_video_destaque(codigo, obs), video_url, campo_nota=obs, fonte=fonte,
                                    canal=canal, motivo=motivo, autor=autor)

    async def planejar_remocao(
        self, codigo: str, video_url: str, *, restaurar: Optional[str] = None, motivo: str, autor: str, canal: str = "NoctusAI",
        fonte: str = "NoctusAI", finalidade: str = "venda",
    ) -> PlanoVideo:
        validate_imovel_update_payload(codigo, {CAMPO_VIDEO_DESTAQUE: video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        return compor_remocao(await self._ler_video_destaque(codigo, obs), video_url, restaurar=restaurar, campo_nota=obs,
                              fonte=fonte, canal=canal, motivo=motivo, autor=autor)

    async def gravar_plano_video(self, codigo: str, plano: PlanoVideo) -> VistaCallResult:
        self._gravar(codigo, plano.campos)
        return VistaCallResult(data={}, status=200, latency_ms=0, endpoint="/imoveis/detalhes", params_keys=[])

    async def substituir_video_destaque(
        self, codigo: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> PlanoVideo:
        validate_imovel_update_payload(codigo, {CAMPO_VIDEO_DESTAQUE: video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        plano = compor_substituicao(await self._ler_video_destaque(codigo, obs), video_url, campo_nota=obs, fonte=fonte, canal=canal,
                                    motivo=motivo, autor=autor)
        self._gravar(codigo, plano.campos)
        return plano

    async def ler_video_destaque(self, codigo: str, *, finalidade: str = "venda") -> dict:
        if not codigo or not str(codigo).strip():
            raise ValueError("ler_video_destaque needs the imovel codigo")
        return await self._ler_video_destaque(codigo, campo_obs(finalidade))

    async def realinhar_video_destaque(
        self, codigo: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> Optional[PlanoVideo]:
        validate_imovel_update_payload(codigo, {CAMPO_VIDEO_DESTAQUE: video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        plano = compor_realinhamento(await self._ler_video_destaque(codigo, obs), video_url, campo_nota=obs, fonte=fonte,
                                     canal=canal, motivo=motivo, autor=autor)
        if plano is not None:
            self._gravar(codigo, plano.campos)
        return plano

    async def remover_video_destaque(
        self, codigo: str, video_url: str, *, restaurar: Optional[str] = None, motivo: str, autor: str, canal: str = "NoctusAI",
        fonte: str = "NoctusAI", finalidade: str = "venda",
    ) -> PlanoVideo:
        validate_imovel_update_payload(codigo, {CAMPO_VIDEO_DESTAQUE: video_url})
        exigir_motivo(motivo, autor)
        obs = campo_obs(finalidade)
        plano = compor_remocao(await self._ler_video_destaque(codigo, obs), video_url, restaurar=restaurar, campo_nota=obs,
                               fonte=fonte, canal=canal, motivo=motivo, autor=autor)
        self._gravar(codigo, plano.campos)
        return plano

    async def ler_relacao_videos(self, codigo: str) -> list[ImovelVideo]:
        lido = await self.detalhes_imovel(codigo, fields=["Codigo", {RELACAO_VIDEO: list(VIDEO_SUBCAMPOS)}])
        return parse_imovel_videos((unwrap_keyed_record(lido.data, codigo) or {}).get(RELACAO_VIDEO))

    async def cadastrar_video_imovel(self, codigo: str, video_url: str) -> VistaCallResult:
        if not codigo or not str(codigo).strip() or not youtube_id(video_url):
            raise ValueError("cadastrar_video_imovel needs the imovel codigo and a YouTube link")
        return self._resolve("/imoveis/videos", ["cadastro", "imovel", "key"])

    async def ocultar_video_imovel(self, codigo: str, id_vista: str) -> VistaCallResult:
        return self._alterar_video(codigo, id_vista)

    async def destacar_video_imovel(self, codigo: str, id_vista: str) -> VistaCallResult:
        return self._alterar_video(codigo, id_vista)

    def _alterar_video(self, codigo: str, id_vista: str) -> VistaCallResult:
        # Same refusal as the Real: WE identify the entry by its numeric `Codigo` (`ImovelVideo.id_vista`); the Real resolves the
        # `codigo_video` key it sends (VideoCodigo first) from a relation read the fake has no wire for.
        if not codigo or not str(codigo).strip() or not str(id_vista or "").strip().isdigit():
            raise ValueError("the Video relation write needs the imovel codigo and the entry's numeric Codigo (ImovelVideo.id_vista)")
        return self._resolve("/imoveis/videos", ["cadastro", "codigo_video", "imovel", "key"])

    async def atualizar_cliente(
        self, codigo: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        # Same validators + note composition as the Real; the CURRENT record is the seeded `/clientes/detalhes`; recorded in
        # `self.cliente_updates`; `PUT /clientes/detalhes` seeded in `errors` fails only the write.
        validate_cliente_update_payload(codigo, campos)
        exigir_motivo(motivo, autor)
        lido = await self.detalhes_cliente(codigo, fields=["Codigo", OBS_CLIENTE, *campos.keys()])
        atual = unwrap_keyed_record(lido.data, codigo) or {}
        a_enviar, linha = compor_campos_em(
            OBS_CLIENTE, campos, atual, fonte=fonte, canal=canal, motivo=motivo, autor=autor, conversa_url=conversa_url, rotulos=rotulos)
        escrita = self._errors.get("PUT /clientes/detalhes")
        if escrita is not None:
            raise escrita
        self._resolve("/clientes/detalhes", ["cadastro", "cliente", "key"])
        self.cliente_updates.append((str(codigo), a_enviar))
        return linha

    async def criar_cliente(self, campos: Mapping[str, Any]) -> VistaCallResult:
        validate_cliente_novo_payload(campos)
        return self._resolve("/clientes/detalhes", ["cadastro", "key"])

    async def enviar_lead(self, lead: Mapping[str, Any]) -> VistaCallResult:
        validate_lead_payload(lead)
        return self._resolve("/lead", ["cadastro", "key"])

    async def probe_write_permission(
        self, endpoint: str, method: str = "POST", extra_params: Optional[Mapping[str, Any]] = None
    ) -> dict:
        """Verdict from the seeded errors: a `VistaPermissionDenied` seeded
        for `endpoint` reads as denied, anything unseeded as permitted."""
        if not self._configured:
            return {"endpoint": endpoint, "verdict": "not_configured", "http_status": None}
        self.calls.append((endpoint, ["key"]))
        err = self._errors.get(endpoint)
        if isinstance(err, VistaPermissionDenied):
            return {"endpoint": endpoint, "verdict": WRITE_DENIED, "http_status": err.status}
        if isinstance(err, VistaNotFound):
            return {"endpoint": endpoint, "verdict": "absent", "http_status": err.status}
        return {"endpoint": endpoint, "verdict": WRITE_PERMITTED, "http_status": 401}

    async def probe(self, endpoint: str) -> dict:
        """Structured status row — never raises (mirrors VistaClient.probe)."""
        try:
            result = self._resolve(endpoint, ["key", "pesquisa"])
            return {
                "endpoint": endpoint,
                "status": "ok",
                "http_status": 200,
                "latency_ms": result.latency_ms,
            }
        except VistaConfigError:
            return {
                "endpoint": endpoint,
                "status": "not_configured",
                "http_status": None,
            }
        except VistaError as exc:
            return {
                "endpoint": endpoint,
                "status": "error",
                "http_status": getattr(exc, "status", None),
            }


__all__ = ["FakeVistaClient"]
