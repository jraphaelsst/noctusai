"""Vista REST adapter — the higher-level `VistaCRMAdapter` Real impl.

Lifted 2026-05-20 from
``products/social-wiring/backend/app/services/crm_service.py``
(``CRMService``) via ``social-wiring-vista-seed-lift``. The logic is
ported VERBATIM — same Vista wire shape (``GET /imoveis/detalhes?
imovel=<code>&pesquisa=<json>&key=<key>``), same field list, same
``_map_response`` normalization, same ``update_property_video_url``
best-effort write semantics.

Why a second adapter at this layer (when the module already ships the
lower-level `VistaClient`):

- ``VistaClient`` is endpoint-shape (raw Vista payloads + showcase
  DTOs + 8-class error hierarchy + paginated listing). Useful for the
  ERP showcase + MCP server.
- ``VistaRESTAdapter`` is property-by-code-shape (returns a domain
  ``PropertyData``). Useful for social-wiring's YouTube fan-out.

The two will eventually converge — once a second domain-shape consumer
arrives we can refactor ``VistaRESTAdapter`` to compose ``VistaClient`` +
``vista_imovel_to_showcase`` + a showcase-to-PropertyData mapper. For
now we keep the port verbatim to minimize behavioral risk.
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import date
from typing import Any, Awaitable, Callable, Mapping, Optional, Sequence

import httpx

from noctusai_lib.domain.real_estate import (
    Imovel,
    ImovelFoto,
    ImovelPage,
    ImovelVideo,
    PropertyData,
    parse_imovel_fotos,
    parse_imovel_videos,
    validate_product_code,
)
from noctusai_lib.integrations.vista.calibration import calibrator
from noctusai_lib.integrations.vista.client import (
    INCLUIR_NAO_PUBLICADOS,
    RELEITURA_ESPERAS,
    VistaClient,
    VistaConfigError,
    VistaError,
    VistaFieldNotAvailable,
    PAGINATION_KEYS,
    WRITE_DENIED,
    WRITE_PERMITTED,
    VistaNotFound,
    VistaRecordUnpublished,
    exigir_campos_de_proprietario,
    extract_corretores_items,
    extract_relation,
    VistaUpstreamError,
    extract_items,
    redact_api_key,
    unwrap_keyed_record,
    validate_fotos_payload,
)
from noctusai_lib.integrations.vista.clientes import (
    CAMPOS_FICHA,
    CAMPOS_HISTORICO,
    CAMPOS_TELEFONE,
    REL_CORRETORES,
    REL_HISTORICO,
    ClienteVista,
    filtro_de_telefone,
    nao_encontrado,
    parse_cliente_vista,
)
from noctusai_lib.integrations.vista.escritas import (
    ClienteCriado,
    FotosCadastradas,
    LeadEnviado,
    cliente_recusado,
    descricao_fotos,
    exigir_um_criterio,
    parse_cliente_criado,
    parse_fotos_resposta,
    parse_lead_resposta,
)
from noctusai_lib.integrations.vista.imovel_normalizer import vista_to_imovel
from noctusai_lib.integrations.vista.observacoes import campo_obs, exigir_motivo
from noctusai_lib.integrations.vista.video_destaque import (
    JA_ALINHADO, VIDEO_SUBCAMPOS, DiferencasVideo, VideoDestaqueSubstituido, diferencas_video, gravar_video,
)

logger = logging.getLogger(__name__)

#: Vista caps `paginacao.quantidade` at 50; concurrent requests per search stay small (rate courtesy).
SEARCH_PAGE_SIZE = 50
SEARCH_CONCURRENCY = 4
#: A code that cannot exist at any tenant: the write-permission probe names it so an (impossible) accepted request creates nothing.
WRITE_PROBE_CODE = "ZZNOCPROBE0"


# Alias the existing seed names to the adapter-layer vocabulary the
# `social-wiring-vista-seed-lift` brief uses. Importers can use either
# name interchangeably (same class objects, same hierarchy).
VistaNotConfigured = VistaConfigError


class VistaRESTAdapter:
    """Fetch property metadata from the Vista REST API by code.

    Constructed from config values. Missing configuration raises
    ``VistaNotConfigured`` at construction time; callers treat that as
    "Vista disabled" and fall back to manual metadata entry or the bare
    product code.
    """

    def __init__(
        self, *, base_url: str, api_key: str,
        rate_bucket: str = "vista", rate_per_sec: float | None = None, rate_burst: float | None = None, pooled: bool = False,
        http_client: httpx.AsyncClient | None = None, incluir_nao_publicados: bool = INCLUIR_NAO_PUBLICADOS,
        releitura_esperas: Sequence[float] = RELEITURA_ESPERAS, dormir: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ):
        if not base_url:
            raise VistaNotConfigured(
                "VISTA_BASE_URL is empty — Vista integration disabled."
            )
        if not api_key:
            raise VistaNotConfigured(
                "VISTA_API_KEY is empty — Vista integration disabled."
            )
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        # Pacing (see `VistaClient`): the bucket is per ADAPTER, so a per-org adapter paces itself apart from the rest.
        self._rate = {"rate_bucket": rate_bucket, "rate_per_sec": rate_per_sec, "rate_burst": rate_burst, "pooled": pooled}
        # Injected transport seam for tests (httpx.MockTransport) -- the same DI `VistaClient` takes; None = pooled / per call.
        self._http_client = http_client
        # Unpublished listings visible to per-property reads (`showInternal`+`showSuspended`, vista.md § 4.1): the client's seam.
        self._incluir_nao_publicados = incluir_nao_publicados
        # Read-after-write re-reads of the `Video` relation (`VistaClient`, `RELEITURA_ESPERAS`) + the wait seam for tests.
        self._releitura = {"releitura_esperas": tuple(releitura_esperas), "dormir": dormir}

    async def get_property(self, code: str) -> PropertyData | None:
        """Fetch property data by code.

        Returns ``None`` when the code doesn't exist (404 or empty
        response). Raises :class:`VistaError` on transport/auth failures
        so callers can surface the issue.

        Uses Vista's confirmed live shape:
        ``GET /imoveis/detalhes?imovel=<code>&pesquisa=<json>&key=<key>``.
        """
        if not validate_product_code(code):
            logger.warning("invalid product code format: %s", code)
            return None

        pesquisa = {
            "fields": [
                "Codigo",
                "TituloSite",
                "TipoImovel",
                "Categoria",
                "Cidade",
                "Bairro",
                "Endereco",
                "ValorVenda",
                "ValorLocacao",
                "Dormitorios",
                "Suites",
                "Vagas",
                "AreaPrivativa",
                "AreaTotal",
                "DescricaoWeb",
                "Observacoes",
            ]
        }
        url = f"{self._base_url}/imoveis/detalhes"
        params = {
            "imovel": code,
            "pesquisa": json.dumps(pesquisa, separators=(",", ":")),
            "key": self._api_key,
        }
        headers = {"Accept": "application/json"}

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(url, params=params, headers=headers)
        except httpx.HTTPError as exc:
            # httpx renders the full URL, which carries ?key=<secret>.
            raise VistaError(
                f"Vista API request failed: "
                f"{redact_api_key(str(exc), self._api_key)}"
            ) from exc

        if response.status_code == 404:
            logger.info("Vista: property %s not found (404)", code)
            return None

        if response.status_code == 401:
            raise VistaError(
                "Vista API returned 401 — check VISTA_API_KEY in .env"
            )

        if response.status_code >= 400:
            # Vista echoes the API key inside 4xx bodies (vista.md § 3).
            raise VistaError(
                f"Vista API error {response.status_code}: "
                f"{redact_api_key(response.text, self._api_key)[:200]}"
            )

        try:
            data = response.json()
        except Exception as exc:
            raise VistaError(
                f"Vista API returned non-JSON response: {exc}"
            ) from exc

        if data in (None, [], {}):
            logger.info("Vista: property %s returned an empty payload", code)
            return None
        if isinstance(data, list):
            first = next((item for item in data if isinstance(item, dict)), None)
            if first is None:
                logger.info(
                    "Vista: property %s returned a list without object items",
                    code,
                )
                return None
            data = first
        if not isinstance(data, dict):
            raise VistaError(
                f"Vista API returned unsupported payload type: {type(data).__name__}"
            )

        return self._map_response(code, data)

    # ─── Canonical `Imovel` surface (roadmap P2.0b) ──────────────────────
    #
    # These compose `VistaClient` + the per-tenant `calibrator` rather than
    # hand-rolling httpx and a hardcoded field list the way `get_property`
    # above does. That is deliberate: a hardcoded field list is exactly the
    # Phase-4.5 showcase incident (`KB § INTEGRATIONS/vista.md` § 6), and it
    # is why `get_property` cannot see `BanheiroSocial`, `Caracteristicas`
    # or any field the tenant enabled after that list was written.
    #
    # NOC-REMEDIATE[seed-fork]: `get_property` still uses raw httpx with a
    # frozen 16-field `pesquisa` (`update_property_video_url` already goes
    # through `atualizar_imovel`, 2026-11-04). It should be re-based onto
    # `VistaClient` + `calibrator` so the adapter has ONE transport. Deferred
    # here rather than done in-flight because it feeds the live YouTube
    # fan-out and a field-set change alters
    # `PropertyData.description` — a behaviour change that wants its own
    # slice, not a drive-by. Named destination: roadmap
    # `social-wiring-imoveis-vista-2026-08`, Phase 2 follow-up. — 2026-08-03

    def _client(self) -> VistaClient:
        return VistaClient(self._base_url, self._api_key, http_client=self._http_client,
                           incluir_nao_publicados=self._incluir_nao_publicados, **self._rate, **self._releitura)

    async def get_imovel(self, code: str) -> Imovel | None:
        """Full canonical listing for one code.

        Issues BOTH calls, because neither endpoint is a superset of the
        other: `detalhes` carries `Caracteristicas`/`Numero`/`FinalidadeStatus`,
        while `FotoDestaque`/`BanheiroSocial`/`CodigoImobiliaria` exist only
        on `listar`. Fetching one and calling it complete is the bug this
        method exists to prevent.
        """
        if not validate_product_code(code):
            logger.warning("invalid product code format: %s", code)
            return None

        client = self._client()
        listing = await self._fetch_listing_row(client, code)
        detalhes: dict | None = None
        try:
            fields = await calibrator.get_imovel_detail_fields(
                client, sample_codigo=code
            )
            result = await client.detalhes_imovel(code, fields=fields)
            if isinstance(result.data, dict):
                detalhes = result.data
        except (VistaNotFound, VistaRecordUnpublished):
            # VistaRecordUnpublished: the record exists but this key can't
            # see its property fields (vista.md § 4.1) — same "no detail
            # data" outcome as a 404 from this domain layer's perspective.
            detalhes = None

        if listing is None and detalhes is None:
            return None
        return vista_to_imovel(listing=listing, detalhes=detalhes)

    async def _fetch_listing_row(
        self, client: VistaClient, code: str
    ) -> dict | None:
        """The `listar` row for one code — carries the listar-only fields."""
        fields = await calibrator.get_imovel_list_fields(client)
        try:
            result = await client.listar_imoveis(
                fields=fields, filter_={"Codigo": [code]}, page=1, page_size=1
            )
        except VistaNotFound:
            return None
        items, _ = extract_items(result.data)
        return items[0] if items else None

    async def list_imovel_fotos(self, codigo: str) -> list[ImovelFoto]:
        """Read-only photo gallery for one imóvel.

        🔴 Contract proven live 2026-09-16 (`CA2830`: 200, 28 photos):
        ``GET /imoveis/detalhes?imovel=<codigo>&pesquisa={"fields":
        ["Codigo",{"Foto":["Codigo","Foto","FotoPequena","Destaque","Tipo",
        "Descricao"]}]}``. Three traps, all proven, all encoded here:

        - ``Foto`` is DETALHES-only. It is NOT ``fotos`` (lowercase) and it
          is NOT on ``listar`` — `{"fotos": ...}` on `listar` errors
          identically to a nonexistent relation; `{"Foto": ...}` on
          `listar` errors with "não está disponível **para este método**".
          Hence this always calls `detalhes_imovel`, never `listar_imoveis`.
        - The `Foto` payload is a DICT keyed by photo code, not a list —
          `parse_imovel_fotos` (shared with `Corretor`'s shape) normalizes
          it; this method never indexes the raw payload.
        - `GET /imoveis/fotos` is 405 (write-only — `Allow: POST, PUT,
          DELETE`, and can DELETE live listing photos). It is never called
          from this read path.

        Vista returns 401 for BOTH permission-denial and missing
        parameters — status alone cannot tell them apart. Validating
        `codigo` up front keeps this call from ever emitting the
        missing-parameter variant; a genuine `VistaPermissionDenied` still
        propagates with Vista's own message on `.body`; a 404 (imóvel
        doesn't exist) yields an empty gallery rather than an error.
        """
        if not validate_product_code(codigo):
            logger.warning("invalid product code format: %s", codigo)
            return []

        client = self._client()
        fields: list[Any] = [
            "Codigo",
            {"Foto": ["Codigo", "Foto", "FotoPequena", "Destaque", "Tipo", "Descricao"]},
        ]
        try:
            result = await client.detalhes_imovel(codigo, fields=fields)
        except VistaNotFound:
            logger.info("Vista: imóvel %s not found (404) — no photos", codigo)
            return []
        except VistaRecordUnpublished:
            logger.info(
                "Vista: imóvel %s is unpublished (ExibirNoSite=Nao) — no visible photos",
                codigo,
            )
            return []

        if not isinstance(result.data, dict):
            return []
        return parse_imovel_fotos(result.data.get("Foto"))

    #: The `Video` relation's subfields, exactly as `/imoveis/listarcampos` lists them (2026-11-27).
    _VIDEO_SUBCAMPOS = VIDEO_SUBCAMPOS

    async def list_imovel_videos(self, codigo: str) -> list[ImovelVideo]:
        """The listing's `Video` relation (`GET /imoveis/detalhes`, `fields=["Codigo", {"Video": [...]}, {"Corretor": ["Codigo"]}]`).

        `Video` is a DETALHES relation like `Foto` (live sample 2026-11-27:
        `{"Video": "9cgV72Lq9gs", "Tipo": "youtube", "Destaque": "Nao", ...}`).
        `{"Corretor": ["Codigo"]}` rides along ONLY as the discriminator of
        `VistaRecordUnpublished.payload_keys` (the persistent relation an
        unpublished record keeps; a nonexistent code answers `[]`) -- no
        broker data is read from it. Unpublished / unknown / 404 propagate
        (see the Protocol); the call is paced + retried by `VistaClient`.
        """
        if not validate_product_code(codigo):
            logger.warning("invalid product code format: %s", codigo)
            return []
        fields: list[Any] = ["Codigo", {"Video": list(self._VIDEO_SUBCAMPOS)}, {"Corretor": ["Codigo"]}]
        result = await self._client().detalhes_imovel(codigo, fields=fields)
        if not isinstance(result.data, dict):
            return []
        return parse_imovel_videos(result.data.get("Video"))

    async def list_imovel_proprietarios(self, codigo: str, *, fields: list[str]) -> list[dict[str, Any]]:
        """See the Protocol. Proven live 2026-12-21 (16 listings, one owner each). `Corretor` rides along only as the discriminator of
        `VistaRecordUnpublished.payload_keys`, as in `list_imovel_videos`."""
        campos = exigir_campos_de_proprietario(fields)
        if not validate_product_code(codigo):
            logger.warning("invalid product code format: %s", codigo)
            return []
        client = self._client()
        for _ in range(4):  # a field this key rejects is dropped and the read repeated (Codigo never dropped)
            try:
                result = await client.detalhes_imovel(codigo, fields=["Codigo", {"proprietarios": campos}, {"Corretor": ["Codigo"]}])
                return extract_relation(result.data, "proprietarios")
            except VistaFieldNotAvailable as exc:
                restantes = [c for c in campos if c not in set(exc.fields) or c == "Codigo"]
                if restantes == campos:
                    raise
                campos = restantes
        raise VistaError("Vista /imoveis/detalhes kept rejecting proprietarios fields")

    async def list_imoveis(
        self, *, page: int = 1, page_size: int = 50, with_detalhes: bool = False
    ) -> ImovelPage:
        """One page of the catalog.

        `with_detalhes=True` costs one extra HTTP call per imóvel. On this
        tenant that is ~1919 extra calls for a full catalog walk — measured
        at ~4–6 min end-to-end at concurrency 4–8. The caller decides;
        the default stays cheap.
        """
        client = self._client()
        fields = await calibrator.get_imovel_list_fields(client)
        result = await client.listar_imoveis(
            fields=fields, page=page, page_size=page_size
        )
        rows, pagination = extract_items(result.data)

        imoveis: list[Imovel] = []
        for row in rows:
            detalhes = None
            if with_detalhes:
                codigo = row.get("Codigo")
                if codigo:
                    try:
                        detail_fields = await calibrator.get_imovel_detail_fields(
                            client, sample_codigo=codigo
                        )
                        detail_result = await client.detalhes_imovel(
                            codigo, fields=detail_fields
                        )
                        if isinstance(detail_result.data, dict):
                            detalhes = detail_result.data
                    except VistaError as exc:
                        # One imóvel's detail failure must not abort the page —
                        # but it is NOT swallowed: the imóvel is still yielded
                        # from its listar row, and the gap is logged loudly so a
                        # sync reporting "1919 synced" can be trusted.
                        logger.warning(
                            "vista: detalhes failed for %s (%s) — "
                            "yielding listar-only imóvel without caracteristicas",
                            codigo, type(exc).__name__,
                        )
            imoveis.append(vista_to_imovel(listing=row, detalhes=detalhes))

        return ImovelPage(
            items=imoveis,
            total=int(pagination.get("total") or len(imoveis)),
            page=int(pagination.get("pagina") or page),
            pages=int(pagination.get("paginas") or 1),
        )

    async def list_changed_since(self, since: date, *, page_size: int = 50) -> ImovelPage:
        client = self._client()
        fields = await calibrator.get_imovel_list_fields(client)
        items: list[Imovel] = []
        page_no, total, pages = 1, 0, 1
        while True:
            result = await client.listar_imoveis(
                fields=fields, order={"DataAtualizacao": "desc"}, page=page_no, page_size=page_size
            )
            rows, pagination = extract_items(result.data)
            if page_no == 1:
                total = int(pagination.get("total") or len(rows))
                pages = int(pagination.get("paginas") or 1)
            reached_older = False
            for row in rows:
                imovel = vista_to_imovel(listing=row, detalhes=None)
                if imovel.data_atualizacao is None or imovel.data_atualizacao < since:
                    reached_older = True
                    break
                items.append(imovel)
            if reached_older or not rows or page_no >= pages:
                break
            page_no += 1
        return ImovelPage(items=items, total=total, page=page_no, pages=pages)

    async def refresh_imovel(self, code: str) -> Imovel:
        if not validate_product_code(code):
            raise VistaNotFound(404, f"invalid product code {code!r}", "/imoveis/detalhes")
        client = self._client()
        fields = await calibrator.get_imovel_detail_fields(client, sample_codigo=code)
        try:
            result = await client.detalhes_imovel(code, fields=fields)
        except VistaRecordUnpublished as exc:
            if not exc.payload_keys:
                # `[]` is the answer for a code that does not exist at all (an unpublished one keeps `Corretor`).
                raise VistaNotFound(404, f"imovel {code!r} does not exist", "/imoveis/detalhes") from exc
            raise
        return vista_to_imovel(listing=None, detalhes=result.data if isinstance(result.data, dict) else None)

    async def list_corretores(
        self, *, page: int = 1, page_size: int = 50, fields: list[str] | None = None
    ) -> tuple[list[dict], dict]:
        client = self._client()
        result = await client.listar_corretores(page=page, page_size=page_size, fields=fields)
        return extract_corretores_items(result.data)

    async def list_clientes(
        self, *, page: int = 1, page_size: int = 50, fields: list[Any] | None = None, filter_: dict | None = None, order: dict | None = None
    ) -> tuple[list[dict], dict]:
        client = self._client()
        campos = list(fields or ["Codigo", "Nome"])
        for _ in range(4):  # a field this key rejects is dropped and the page re-asked (Codigo never dropped)
            try:
                result = await client.listar_clientes(fields=campos, filter_=filter_, order=order, page=page, page_size=page_size)
                break
            except VistaFieldNotAvailable as exc:
                # a relation (`{"CorretorCliente": [...]}`) is rejected by its own name
                restantes = [c for c in campos if (next(iter(c)) if isinstance(c, dict) else c) not in exc.fields or c == "Codigo"]
                if restantes == campos:
                    raise
                campos = restantes
        else:  # pragma: no cover - 4 consecutive rejections
            raise VistaError("Vista /clientes/listar kept rejecting fields")
        return extract_corretores_items(result.data)  # the `{items, meta}` envelope, else the dict-keyed one

    async def list_destaques(self) -> list[str]:
        client = self._client()
        try:
            result = await client.listar_destaques_imoveis(page=1, page_size=50)
        except VistaNotFound:
            return []
        data = result.data if isinstance(result.data, dict) else {}
        codes: list[str] = []
        for key, value in data.items():
            if key in PAGINATION_KEYS:
                continue
            codigo = (value.get("Codigo") if isinstance(value, dict) else None) or key
            if isinstance(codigo, str) and validate_product_code(codigo.strip().upper()):
                codes.append(codigo.strip().upper())
        return sorted(set(codes))

    async def search_imoveis(
        self,
        *,
        filter_: dict | None = None,
        order: dict | None = None,
        max_results: int = 200,
        with_detalhes: bool = False,
    ) -> ImovelPage:
        """Filtered catalog read (see `VistaCRMAdapter.search_imoveis`).

        Page 1 reports the match count and page count (`showtotal`); the
        remaining pages (up to `max_results`) are fetched concurrently,
        bounded by `SEARCH_CONCURRENCY`. `with_detalhes` adds one `detalhes`
        call per imóvel (the only source of `Caracteristicas`), also bounded;
        a single imóvel's detail failure is logged and that imóvel is yielded
        from its listar row, exactly like `list_imoveis`.
        """
        client = self._client()
        fields = await calibrator.get_imovel_list_fields(client)
        wanted_pages = max(1, -(-max(max_results, 1) // SEARCH_PAGE_SIZE))

        async def fetch(page: int) -> tuple[list[dict], dict]:
            try:
                result = await client.listar_imoveis(
                    fields=fields, filter_=filter_, order=order, page=page, page_size=SEARCH_PAGE_SIZE
                )
            except VistaNotFound:
                return [], {}
            return extract_items(result.data)

        rows, pagination = await fetch(1)
        total_pages = int(pagination.get("paginas") or 1)
        last_page = min(total_pages, wanted_pages)
        if last_page > 1:
            gate = asyncio.Semaphore(SEARCH_CONCURRENCY)

            async def guarded(page: int) -> tuple[list[dict], dict]:
                async with gate:
                    return await fetch(page)

            for more, _ in await asyncio.gather(*(guarded(p) for p in range(2, last_page + 1))):
                rows.extend(more)
        rows = rows[:max_results]

        details: dict[str, dict] = {}
        if with_detalhes and rows:
            detail_fields = await calibrator.get_imovel_detail_fields(client)
            gate = asyncio.Semaphore(SEARCH_CONCURRENCY)

            async def detail(codigo: str) -> None:
                async with gate:
                    try:
                        res = await client.detalhes_imovel(codigo, fields=detail_fields)
                    except VistaError as exc:
                        logger.warning(
                            "vista: detalhes failed for %s (%s) — yielding listar-only imóvel without caracteristicas",
                            codigo, type(exc).__name__,
                        )
                        return
                    if isinstance(res.data, dict):
                        details[codigo] = res.data

            await asyncio.gather(*(detail(r["Codigo"]) for r in rows if r.get("Codigo")))

        imoveis = [vista_to_imovel(listing=r, detalhes=details.get(r.get("Codigo"))) for r in rows]
        return ImovelPage(
            items=imoveis,
            total=int(pagination.get("total") or len(imoveis)),
            page=1,
            pages=total_pages,
        )

    def _map_response(self, code: str, data: dict) -> PropertyData:
        """Map Vista's ``/imoveis/detalhes`` payload to PropertyData."""
        title = (
            data.get("TituloSite")
            or _join_present(
                data.get("TipoImovel") or data.get("Categoria"),
                data.get("Bairro"),
                data.get("Cidade"),
            )
            or f"Imovel {code}"
        )

        description = (
            data.get("DescricaoWeb")
            or data.get("Observacoes")
            or data.get("Descricao")
            or ""
        )

        address = _join_present(
            data.get("Endereco"),
            data.get("Bairro"),
            data.get("Cidade"),
        )

        price = (
            data.get("ValorVenda")
            or data.get("ValorLocacao")
        )
        price = _format_brl(price)

        bedrooms = (
            data.get("Dormitorios")
            or data.get("dormitorios")
        )
        if bedrooms is not None:
            try:
                bedrooms = int(bedrooms)
            except (ValueError, TypeError):
                bedrooms = None

        area = (
            data.get("AreaPrivativa")
            or data.get("AreaTotal")
        )
        if area is not None:
            try:
                area = float(area)
            except (ValueError, TypeError):
                area = None

        thumbnail = _first_photo_url(data.get("fotos"))

        return PropertyData(
            product_code=code,
            title=title,
            description=description,
            address=address,
            price=str(price) if price else None,
            bedrooms=bedrooms,
            area_sqm=area,
            thumbnail_url=thumbnail,
        )

    async def atualizar_imovel(
        self, code: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda", conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        """Set fields on an existing Vista listing -- `PUT /imoveis/detalhes?imovel=<code>` (vista.md § 4.8) -- AND leave a note in
        its internal observations (`ObsVenda`/`ObsLocacao`; `observacoes`). `motivo` + `autor` REQUIRED (owner 2026-11-04: never edit
        Vista without a reason and a note). Returns the note line. Raises the typed Vista error on any refusal; a failed read of the
        current observations writes NOTHING."""
        if not validate_product_code(code):
            raise ValueError(f"invalid Vista product code {code!r}")
        return await self._client().atualizar_imovel(
            code, campos, motivo=motivo, autor=autor, canal=canal, fonte=fonte, finalidade=finalidade, conversa_url=conversa_url, rotulos=rotulos)

    async def substituir_video_destaque(
        self, code: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> VideoDestaqueSubstituido:
        """See the Protocol. Root PUT (`VistaClient.substituir_video_destaque`, PROVEN route) then the relation (documented route, each write confirmed by read-back)."""
        if not validate_product_code(code):
            raise ValueError(f"invalid Vista product code {code!r}")
        client = self._client()
        plano = await client.planejar_substituicao(
            code, video_url, motivo=motivo, autor=autor, canal=canal, fonte=fonte, finalidade=finalidade)
        return await self._gravar_video(client, code, plano)

    @staticmethod
    async def _gravar_video(client: Any, code: str, plano: Any) -> VideoDestaqueSubstituido:
        """Root PUT + relation, independent (`gravar_video`): a duplicity refusal of the root never skips the relation."""
        return await gravar_video(code, plano, gravar_raiz=client.gravar_plano_video, incluir=client.cadastrar_video_imovel,
                                  ocultar=client.ocultar_video_imovel, destacar=client.destacar_video_imovel)

    async def verificar_video_destaque(self, code: str, video_url: str, *, finalidade: str = "venda") -> DiferencasVideo:
        """See the Protocol. One `GET /imoveis/detalhes` (note + `VideoDestaque` + `Video`), compared offline."""
        if not validate_product_code(code):
            raise ValueError(f"invalid Vista product code {code!r}")
        atual = await self._client().ler_video_destaque(code, finalidade=finalidade)
        return diferencas_video(atual, video_url, campo_nota=campo_obs(finalidade))

    async def realinhar_video_destaque(
        self, code: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> VideoDestaqueSubstituido:
        """See the Protocol. Root PUT (`VistaClient.realinhar_video_destaque`, PROVEN route) then the relation (documented routes, each write confirmed by read-back)."""
        if not validate_product_code(code):
            raise ValueError(f"invalid Vista product code {code!r}")
        client = self._client()
        plano = await client.planejar_realinhamento(
            code, video_url, motivo=motivo, autor=autor, canal=canal, fonte=fonte, finalidade=finalidade)
        if plano is None:
            return JA_ALINHADO
        return await self._gravar_video(client, code, plano)

    async def remover_video_destaque(
        self, code: str, video_url: str, *, restaurar: Optional[str] = None, motivo: str, autor: str, canal: str = "NoctusAI",
        fonte: str = "NoctusAI", finalidade: str = "venda",
    ) -> VideoDestaqueSubstituido:
        """See the Protocol. Root PUT (PROVEN route; clearing a field with "" is UNPROVEN) then the relation (documented route, each write confirmed by read-back)."""
        if not validate_product_code(code):
            raise ValueError(f"invalid Vista product code {code!r}")
        client = self._client()
        plano = await client.planejar_remocao(
            code, video_url, restaurar=restaurar, motivo=motivo, autor=autor, canal=canal, fonte=fonte, finalidade=finalidade)
        return await self._gravar_video(client, code, plano)

    async def pode_atualizar_imovel(self) -> Optional[bool]:
        """Is this key allowed to `PUT /imoveis/detalhes`? Non-mutating (empty PUT on a NON-EXISTENT code, no `cadastro`).
        `True` = permitted, `False` = denied, `None` = could not tell (timeout/5xx/unknown)."""
        row = await self._client().probe_write_permission(
            "/imoveis/detalhes", method="PUT", extra_params={"imovel": WRITE_PROBE_CODE},
        )
        if row["verdict"] == WRITE_PERMITTED:
            return True
        if row["verdict"] == WRITE_DENIED:
            return False
        return None

    # -- writes for the outbox handler (2026-11-30, one-agentic-ops S3) -------------------------------------------------

    async def criar_cliente(self, campos: Mapping[str, Any]) -> ClienteCriado:
        """See the Protocol. Vista's duplicate refusal arrives as an HTTP 400: it is an answer here, not an error."""
        try:
            result = await self._client().criar_cliente(campos)
        except VistaUpstreamError as exc:
            recusa = cliente_recusado(exc)
            if recusa is None:
                raise
            return recusa
        return parse_cliente_criado(result.data)

    async def ficha_cliente(self, codigo: str, *, historico: bool = False) -> ClienteVista:
        """See the Protocol. Each relation is read on its own: Vista answers "client not found" when the client has no row in it, so only
        the plain read decides whether the client exists. The history comes from `listar`: `detalhes` drops its `Data` in silence."""
        base = await self._ler_cliente(codigo, list(CAMPOS_FICHA))
        if not base:
            raise VistaNotFound(404, f"cliente {codigo!r} does not exist", "/clientes/detalhes")
        base[REL_CORRETORES] = (await self._ler_cliente(codigo, ["Codigo", {REL_CORRETORES: ["Codigo"]}])).get(REL_CORRETORES)
        if historico:
            lido = await self._client().listar_clientes(
                fields=["Codigo", {REL_HISTORICO: list(CAMPOS_HISTORICO)}], filter_={"Codigo": str(codigo)}, page=1, page_size=1)
            achado = next((i for i in extract_corretores_items(lido.data)[0] if str(i.get("Codigo")) == str(codigo)), {})
            base[REL_HISTORICO] = achado.get(REL_HISTORICO)
        return parse_cliente_vista(base)

    async def _ler_cliente(self, codigo: str, campos: list[Any]) -> dict[str, Any]:
        """One `/clientes/detalhes` read; `{}` when Vista says the client (or the relation asked for) is not there."""
        try:
            lido = await self._client().detalhes_cliente(codigo, fields=campos)
        except VistaUpstreamError as exc:
            if nao_encontrado(exc):
                return {}
            raise
        return dict(unwrap_keyed_record(lido.data, codigo) or {})

    async def enviar_lead(self, lead: Mapping[str, Any]) -> LeadEnviado:
        """`POST /lead` -> the client the lead landed on (created, or matched by Vista's de-dup). See the Protocol."""
        result = await self._client().enviar_lead(lead)
        return parse_lead_resposta(result.data)

    async def cadastrar_fotos_imovel(
        self, code: str, fotos: Mapping[str, str], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> FotosCadastradas:
        """Read the note FIRST (a failed read sends nothing), `POST /imoveis/fotos`, then leave the dated note for the photos that
        landed. A failed note after landed photos comes back in `nota_erro` (logged) -- the photos are not undone."""
        if not validate_product_code(code):
            raise ValueError(f"invalid Vista product code {code!r}")
        validate_fotos_payload(code, fotos)
        exigir_motivo(motivo, autor)
        client = self._client()
        await client.detalhes_imovel(code, fields=["Codigo", campo_obs(finalidade)])
        enviado = await client.cadastrar_fotos_imovel(code, fotos)
        resultado = parse_fotos_resposta(enviado.status, enviado.data, list(fotos))
        if not resultado.ok:
            return resultado
        try:
            linha = await client.anotar_imovel(
                code, descricao_fotos(resultado), motivo=motivo, autor=autor, canal=canal, fonte=fonte, finalidade=finalidade)
        except (VistaError, ValueError) as exc:
            logger.warning("Vista photos landed on %s but the note failed (%s)", code, type(exc).__name__)
            return FotosCadastradas(resultado.status, resultado.ok, resultado.falhas, None, f"{type(exc).__name__}: {exc}"[:300])
        return FotosCadastradas(resultado.status, resultado.ok, resultado.falhas, linha, None)

    async def atualizar_cliente(
        self, codigo: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        return await self._client().atualizar_cliente(
            codigo, campos, motivo=motivo, autor=autor, canal=canal, fonte=fonte, conversa_url=conversa_url, rotulos=rotulos)

    async def get_cliente(self, codigo: str, *, fields: list[str]) -> dict[str, Any]:
        """See the Protocol. The record may come keyed by its code or flat (`unwrap_keyed_record`); an empty body is `VistaNotFound`,
        never "every field is blank" -- a caller would read that as "Vista has nothing here" and write over it."""
        lido = await self._client().detalhes_cliente(codigo, fields=list(dict.fromkeys(["Codigo", *fields])))
        registro = unwrap_keyed_record(lido.data, codigo)
        if not registro:
            raise VistaNotFound(404, f"cliente {codigo!r} does not exist", "/clientes/detalhes")
        return dict(registro)

    async def buscar_clientes(
        self, *, email: Optional[str] = None, fone: Optional[str] = None, limite: int = 5
    ) -> list[dict[str, Any]]:
        """See the Protocol. Vista has no OR filter, so a phone is one read per phone field (`%4417.2683`, proven live 2026-12-21)."""
        exigir_um_criterio(email, fone)
        filtros: list[dict[str, Any]] = (
            [{"EmailResidencial": email.strip()}] if email and email.strip() else [{c: filtro_de_telefone(fone)} for c in CAMPOS_TELEFONE])
        achados: dict[str, dict[str, Any]] = {}
        for filtro in filtros:
            result = await self._client().listar_clientes(fields=["Codigo", "Nome"], filter_=filtro, page=1, page_size=max(1, min(limite, 50)))
            for i in extract_corretores_items(result.data)[0]:
                if i.get("Codigo") is not None:
                    achados.setdefault(str(i["Codigo"]), {"Codigo": str(i["Codigo"]), "Nome": i.get("Nome")})
        return list(achados.values())[:limite]

    async def update_property_video_url(
        self,
        code: str,
        video_url: str,
        *,
        motivo: str,
        autor: str = "NoctusAI",
        field_name: str = "VideoDestaque",
    ) -> bool:
        """Push a video URL onto a Vista property -- best-effort write; ``True`` if Vista accepted it, ``False`` on any
        failure (never raises: a fire-and-forget side effect; `motivo` is still REQUIRED -- a missing one is a caller bug and raises). Goes through `atualizar_imovel`
        (`PUT /imoveis/detalhes`; the old `PUT /imoveis/alterar` never existed -- 404, probed 2026-11-04). The field is Vista's
        `VideoDestaque` (the listing's featured video) by default; it was `Tour360` until 2026-11-27, when no caller used it."""
        if not video_url:
            return False
        exigir_motivo(motivo, autor)
        try:
            await self.atualizar_imovel(code, {field_name: video_url}, motivo=motivo, autor=autor, canal="upload de vídeo")
        except (VistaError, ValueError) as exc:
            logger.warning("Vista update_property_video_url for %s failed (%s)", code, type(exc).__name__)
            return False
        return True


def _join_present(*parts: Any) -> str | None:
    values = [str(part).strip() for part in parts if str(part or "").strip()]
    return ", ".join(values) if values else None


def _format_brl(value: Any) -> str | None:
    if value in (None, ""):
        return None
    if isinstance(value, str):
        cleaned = value.strip()
        if cleaned.startswith("R$"):
            return cleaned
        try:
            value = float(cleaned.replace(".", "").replace(",", "."))
        except ValueError:
            return cleaned
    if isinstance(value, (int, float)):
        return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return str(value)


def _first_photo_url(value: Any) -> str | None:
    """Pick the best property photo URL from Vista's ``fotos`` payload.

    Selection logic:

      1. Walk every photo entry; prefer ones marked ``Destaque`` (Vista's
         "featured" flag — the agent flagged this as the best shot).
      2. For the chosen entry, prefer ``FotoGrande`` (typically 1920×1080+)
         over ``FotoMedia`` over ``Foto`` over ``FotoPequena``. YouTube
         thumbnails should be ≥1280×720 — picking the larger variants
         avoids a blurry default.
      3. Return ``None`` if the payload has no photos or none expose any
         of the recognised URL fields. Caller treats this as "use YT's
         auto-generated frame".

    Vista's payload shape is inconsistent — sometimes ``fotos`` is a list,
    sometimes an object keyed by photo id, sometimes a JSON string. We
    handle the first two and bail on anything else.
    """
    if isinstance(value, list):
        photos = value
    elif isinstance(value, dict):
        photos = list(value.values())
    else:
        return None
    if not photos:
        return None

    dict_photos = [p for p in photos if isinstance(p, dict)]
    if not dict_photos:
        return None

    # Featured first, then any remaining in source order.
    featured = sorted(
        dict_photos,
        key=lambda p: str(p.get("Destaque") or "").lower() not in {"sim", "true", "1"},
    )

    # Highest-resolution variant available for the chosen photo. Walk
    # every featured entry until one yields a usable URL — Vista sometimes
    # has placeholder entries with all-empty URL fields.
    url_priority = ("FotoGrande", "FotoMedia", "Foto", "FotoPequena")
    for entry in featured:
        for field in url_priority:
            url = entry.get(field)
            if isinstance(url, str) and url.strip():
                return url.strip()
    return None
