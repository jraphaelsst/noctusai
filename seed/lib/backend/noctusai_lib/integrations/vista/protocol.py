"""High-level Vista CRM adapter Protocol.

Contract: take a property `code` (e.g. ``ONE10010``), return a
domain-shape `PropertyData` (cross-CRM vocabulary) or ``None`` when
the property doesn't exist.

This sits one layer ABOVE the low-level `VistaClient`/`FakeVistaClient`
already shipped by this module:

- `VistaClient`           — typed async HTTP client, endpoint-aware
                            (`detalhes_imovel`, `listar_imoveis`, …),
                            raw Vista payloads + showcase DTOs.
- `VistaCRMAdapter`       — domain-shape facade: one method
                            `get_property(code) -> PropertyData | None`.
                            Real impl composes `VistaClient`.

The adapter layer exists so consumers that only need
"property metadata by code" (social-wiring's YouTube fan-out, future
WhatsApp intake) don't reach into the lower-level endpoint surface;
the low-level client stays for full-Vista consumers (ERP showcase,
calibration, MCP server).
"""

from __future__ import annotations

from datetime import date
from typing import Any, Mapping, Optional, Protocol

from noctusai_lib.domain.real_estate import Imovel, ImovelFoto, ImovelPage, ImovelVideo, PropertyData
from noctusai_lib.integrations.vista.video_destaque import DiferencasVideo, VideoDestaqueSubstituido
from noctusai_lib.integrations.vista.escritas import ClienteCriado, FotosCadastradas, LeadEnviado
from noctusai_lib.integrations.vista.clientes import ClienteVista


class VistaCRMAdapter(Protocol):
    """Adapter contract for the domain-shape CRM facade — async.

    Two methods, two return shapes, on purpose:

    - `get_property` → `PropertyData`, the 8-field YouTube-metadata carrier.
      Kept as-is; its consumers (the YouTube fan-out) want exactly that.
    - `list_imoveis` / `get_imovel` → `Imovel`, the full canonical listing.

    **Why `list_imoveis` was added (2026-08-03, roadmap P2.0b).** The seam
    previously exposed `get_property` alone — nothing list-shaped crossed it.
    That is fine for by-code lookups and useless for a catalog sync, so any
    consumer needing to walk the catalog had to reach *past* the adapter to
    the low-level `VistaClient`, which is a structural fork of the Fake+Real
    boundary: such a consumer cannot be tested against `FakeVistaAdapter`
    because the Fake has no equivalent. Widening the Protocol keeps the
    seam honest — and per `KB § PATTERNS/backend/seed-fake-real-adapter.md`
    both sides ship it in the same commit, never Protocol-only.

    **Why `list_imovel_fotos` was added (2026-09-16, roadmap S7).** A
    read-only photo gallery, proven live against `/imoveis/detalhes` with a
    nested `{"Foto": [...]}` field — distinct from `listar`'s
    `FotoDestaque` and from the write-only (405-on-GET) `/imoveis/fotos`.

    **Why `list_imovel_videos` was added (2026-11-27, project
    `julia-videos-prontos-youtube` S3).** Vista keeps a listing's videos in
    the `Video` relation of `/imoveis/detalhes` (subfields per
    `listarcampos`: `VideoCodigo`, `Video`, `Tipo`, `Destaque`, ...), not in
    any root field, so neither the sync nor `get_imovel` ever sees them.
    """

    async def get_property(self, code: str) -> PropertyData | None:
        ...

    async def get_imovel(self, code: str) -> Optional[Imovel]:
        """Full canonical listing for one code, or ``None`` if absent."""
        ...

    async def list_imoveis(
        self, *, page: int = 1, page_size: int = 50, with_detalhes: bool = False
    ) -> ImovelPage:
        """One page of the catalog.

        `with_detalhes` costs one extra HTTP call per imóvel and is what
        populates `caracteristicas` + `FinalidadeStatus`-derived
        `finalidades`, both of which are detalhes-only on the wire.
        """
        ...

    async def refresh_imovel(self, code: str) -> Imovel:
        """One imóvel from `/imoveis/detalhes` ALONE (one HTTP call; no `listar`).

        The per-code refresh that keeps a mirror current while `/imoveis/listar` is unavailable. Listar-only fields
        (`foto_destaque`, `banheiro_social`, `codigo_imobiliaria`) come back empty -- the caller keeps what it already
        has. Raises `VistaNotFound` when the code does not exist and `VistaRecordUnpublished` when it exists but is
        not visible to this key (ExibirNoSite=Nao); any other `VistaError` is a transport / auth failure.
        """
        ...

    async def list_changed_since(self, since: date, *, page_size: int = 50) -> ImovelPage:
        """THE cheap change signal: `/imoveis/listar` ordered `DataAtualizacao desc`, paged only until an item is older
        than `since` (so a run where nothing changed costs ONE call). `items` are the listar rows (no detalhes) with
        `data_atualizacao >= since`; `total` is the whole catalog's size on the first page (0 ⇒ listar is silent --
        the caller must not read an empty page as "nothing changed"); `page` is the number of pages actually read.
        A transport / auth failure raises."""
        ...

    async def list_corretores(
        self, *, page: int = 1, page_size: int = 50, fields: Optional[list[str]] = None
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """One page of the broker roster (`/corretores/listar`): `(raw items, pagination)`, `pagination` carrying
        `total` / `paginas` / `pagina` / `quantidade` when Vista sent them. Items are Vista's own dicts (`Codigo`, `Nome`, and whatever
        `fields` the key honours) -- the roster has no canonical model yet. A transport / auth / field failure raises."""
        ...

    async def list_clientes(
        self, *, page: int = 1, page_size: int = 50, fields: Optional[list[Any]] = None, filter_: Optional[dict] = None, order: Optional[dict] = None
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """One page of Vista's clients (`/clientes/listar`, 50 per page max): `(raw items, pagination)`, same shape as
        `list_corretores`. READ-ONLY (the client writes are `atualizar_cliente` / `enviar_lead`, below). Items are Vista's own dicts; `fields` is the
        projection asked (a field the key rejects is dropped and the page re-asked -- the item then lacks it). LGPD: this is
        third-party personal data -- ask only for the fields the caller will use. A transport / auth failure raises.

        `filter_` / `order` are Vista's own `pesquisa.filter` / `pesquisa.order` (e.g. `{"DataCadastro": [">=", "2026-12-01"]}` with
        `{"Codigo": "desc"}`: ordering by `DataCadastro` repeats rows across pages, `Codigo` does not). A field may be a relation
        (`{"CorretorCliente": ["Codigo", "Nome"]}`). No match is an empty page, never an error."""
        ...

    async def list_destaques(self) -> list[str]:
        """Codes in `/imoveis/destaques` (the featured listings -- a handful), a cheap discovery source."""
        ...

    async def search_imoveis(
        self,
        *,
        filter_: Optional[dict] = None,
        order: Optional[dict] = None,
        max_results: int = 200,
        with_detalhes: bool = False,
    ) -> ImovelPage:
        """Filtered catalog read: up to `max_results` imóveis matching a Vista `filter`.

        `filter_` is Vista's own `pesquisa.filter` (equality / list-IN / range /
        comparison operators, `KB § INTEGRATIONS/vista.md` § 2); `order` its
        `pesquisa.order`. Pages are walked for the caller (the 50-per-page cap
        is the adapter's concern, not the consumer's). `ImovelPage.total` is
        the upstream match count, which can exceed `len(items)` when capped.
        An empty match is an empty page, never an error; a transport / auth /
        field failure raises (no silent fallback).
        """
        ...

    async def list_imovel_fotos(self, codigo: str) -> list[ImovelFoto]:
        """Read-only photo gallery for one imóvel code.

        Returns an empty list when the imóvel doesn't exist or has no
        photos. Never mutates — there is deliberately no
        add/update/delete-photo method on this Protocol; the equivalent
        Vista endpoint (`/imoveis/fotos`) is write-only and can DELETE
        photos from a live listing.
        """
        ...

    async def list_imovel_videos(self, codigo: str) -> list[ImovelVideo]:
        """Read-only `Video` relation of one imóvel (ordered by `VideoCodigo`).

        `[]` when the listing has no video (or the code is malformed). UNLIKE
        `list_imovel_fotos`, an unpublished record / unknown code is NOT
        folded into `[]`: `VistaRecordUnpublished` propagates, and its
        `payload_keys` tell them apart (`["Corretor"]` = a hidden listing,
        `[]` = no such code) -- an importer must count them apart from "no
        video". `VistaNotFound` (HTTP 404) propagates too.
        """
        ...

    async def list_imovel_proprietarios(self, codigo: str, *, fields: list[str]) -> list[dict[str, Any]]:
        """The owners Vista keeps on one imóvel (`proprietarios` relation of `/imoveis/detalhes`): Vista's own dicts, each with its `Codigo`.

        READ-ONLY. LGPD: third-party personal data -- `fields` is the caller's allowlist, and bank / password / credit fields are refused
        before the call (`PROPRIETARIO_CAMPOS_PROIBIDOS`). A field the key rejects is dropped and the read repeated. `[]` = the listing
        has no owner on record; an unpublished record and an unknown code PROPAGATE (`VistaRecordUnpublished` / `VistaNotFound`): "no
        owner" and "could not look" are different answers.
        """
        ...

    async def atualizar_imovel(
        self, code: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda", conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        """Set fields on an EXISTING listing (`PUT /imoveis/detalhes`, vista.md § 4.8) and leave a note in its internal observations
        (`ObsVenda`/`ObsLocacao`, inserted before the first dated line of the CURRENT field). `motivo` + `autor` are REQUIRED: owner
        2026-11-04, "we shall never edit vista data without a reason and without leaving a note behind". Returns the note line.
        Raises the typed Vista error on any refusal (permission, not found, transport, a failed read of the current note) -- no
        silent `False`. The caller gates it behind its own switch."""
        ...

    async def substituir_video_destaque(
        self, code: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> VideoDestaqueSubstituido:
        """Make `video_url` (a HORIZONTAL YouTube link) the listing's featured video in BOTH places Vista keeps it (owner 2026-12-15):
        ONE `PUT /imoveis/detalhes` sets `VideoDestaque` and leaves the dated `ObsVenda` line naming the OLD video it replaces
        (`video_destaque.compor_substituicao`), then the new video is added to the `Video` relation as featured (UNPROVEN route,
        see `VistaClient.cadastrar_video_imovel`). The root PUT raises the typed Vista error (nothing landed); a relation failure
        does NOT raise -- it comes back in `relacao=falhou` + `relacao_erro` (the root field + note already landed)."""
        ...

    async def verificar_video_destaque(self, code: str, video_url: str, *, finalidade: str = "venda") -> DiferencasVideo:
        """READ-ONLY: is Vista in step with the WHOLE featured-video contract for `video_url` (owner 2026-12-16, ONE8048)?
        `VideoDestaque` == the link AND the relation's featured+shown entry is it AND no other entry is featured or shown
        (`video_destaque.diferencas_video`). Raises the typed Vista error when the listing cannot be read (unpublished, 404,
        transport) -- the caller decides what that means; never a write."""
        ...

    async def realinhar_video_destaque(
        self, code: str, video_url: str, *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> VideoDestaqueSubstituido:
        """Re-apply the WHOLE contract when Vista is out of step (`video_destaque.compor_realinhamento`): a fresh read, ONE root PUT
        (`VideoDestaque` + a dated note naming every other link not noted yet -- an old link already in the note is never noted
        twice), then the relation: other entries demoted+hidden (never deleted), the current one promoted or added (UNPROVEN
        routes). Already in step at the write-time read => `JA_ALINHADO` (nothing written). Same error split as
        `substituir_video_destaque`; `diferencas` says what was out of step."""
        ...

    async def remover_video_destaque(
        self, code: str, video_url: str, *, restaurar: Optional[str] = None, motivo: str, autor: str, canal: str = "NoctusAI",
        fonte: str = "NoctusAI", finalidade: str = "venda",
    ) -> VideoDestaqueSubstituido:
        """Undo `video_url` as the featured video (a video put on the wrong listing): `VideoDestaque` cleared -- or set back to
        `restaurar` -- only while it still holds `video_url`, a dated note saying what was removed/restored and why, then the
        relation entries of `video_url` are demoted+hidden (never deleted) and `restaurar` added when absent (UNPROVEN routes).
        Same error split as `substituir_video_destaque`."""
        ...

    async def pode_atualizar_imovel(self) -> Optional[bool]:
        """Non-mutating: may this key `PUT /imoveis/detalhes`? `True` permitted / `False` denied / `None` unknown."""
        ...

    # -- writes added 2026-11-30 (project one-agentic-ops S3: the outbox Vista handler) ---------------------------------
    # Every write keeps the owner rule (2026-11-04): a non-empty `motivo` + `autor`, and a dated note left behind.

    async def criar_cliente(self, campos: Mapping[str, Any]) -> ClienteCriado:
        """Create a client (`POST /clientes/detalhes`, vista.md § 4.9) from Vista field names. Required: `Nome`, `FonePrincipal`
        (`99 99999.9999`), `Interesse`, `VeiculoCaptacao` (refused before any call). A phone Vista already holds comes back as
        `existente=True` with that client's code and NOTHING written: re-sending is safe. The caller must prove it is the same
        person before linking. LGPD: the caller holds the legal basis."""
        ...

    async def ficha_cliente(self, codigo: str, *, historico: bool = False) -> ClienteVista:
        """The client's contact, source label, brokers and (with `historico`) its dated history entries, never their text.
        Raises `VistaNotFound` when the client does not exist. A read: always safe to retry."""
        ...

    async def enviar_lead(self, lead: Mapping[str, Any]) -> LeadEnviado:
        """`POST /lead` (vista.md § 4.7): Vista creates -- or, matching LOOSELY by e-mail/phone, finds -- the CLIENT the lead lands on
        and answers its `Codigo`. 🔴 On a match it overwrites that client's `VeiculoCaptacao`: to create a client use
        `criar_cliente`. `corretor` (a broker code) adds that broker to the client. Required:
        `nome`, `mensagem`, `veiculo`, `email` or `fone` (refused before any call). LGPD: writes a third party's personal data
        into the agency's CRM -- the caller holds the legal basis. Raises the typed Vista error on any refusal."""
        ...

    async def cadastrar_fotos_imovel(
        self, code: str, fotos: Mapping[str, str], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        finalidade: str = "venda",
    ) -> FotosCadastradas:
        """Attach photos BY URL (`POST /imoveis/fotos`, Vista pulls and re-hosts them) and leave a dated note in
        `ObsVenda`/`ObsLocacao`. The current note is read FIRST (a failed read writes nothing); per-key verdicts come back in
        `FotosCadastradas` (a 207 is a partial success, not an error). NOT idempotent: a re-send attaches the photos again."""
        ...

    async def atualizar_cliente(
        self, codigo: str, campos: Mapping[str, Any], *, motivo: str, autor: str, canal: str = "NoctusAI", fonte: str = "NoctusAI",
        conversa_url: Optional[str] = None, rotulos: Optional[Mapping[str, str]] = None,
    ) -> str:
        """Set fields on an EXISTING client (`PUT /clientes/detalhes?cliente=`, vista.md § 4.8) and leave a dated note in its
        `Observacoes` (read right before the PUT; a failed read writes nothing). Returns the note line."""
        ...

    async def get_cliente(self, codigo: str, *, fields: list[str]) -> dict[str, Any]:
        """The CURRENT value of `fields` of ONE client (`GET /clientes/detalhes?cliente=`), raw, plus `Codigo`. For a caller that must
        compare before it writes (an outbound change is not sent over a value somebody changed in Vista). LGPD: ask only for the
        fields being compared. Raises `VistaNotFound` when the client does not exist; a read is always safe to retry."""
        ...

    async def buscar_clientes(
        self, *, email: Optional[str] = None, fone: Optional[str] = None, limite: int = 5
    ) -> list[dict[str, Any]]:
        """Clients matching an e-mail (`EmailResidencial`) or sharing a phone's LAST EIGHT DIGITS (`FonePrincipal`, `Celular` or
        `FoneResidencial`) -- `Codigo` + `Nome` only (LGPD: the minimum). A phone hit is a candidate, not a proof: the area code may
        differ (`ficha_cliente` tells). Exactly one of `email` / `fone`."""
        ...
