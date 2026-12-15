"""The text ladder: bytes → the cheapest rung that yields readable text.

WHY THIS IS ITS OWN MODULE
--------------------------
This logic began as `LadderIdentityExtractor._to_text` — private, and
correctly so while exactly one extractor existed. A second one arrived
(`matricula_extractor.LadderMatriculaExtractor`, which reads a property's
registry number off a certidão), and it needs the *identical* first half:
try the PDF's own text layer, fall back to rasterize→vision, and record
which rung answered.

That is N=2 on a decision with real money attached. Copying it would have
produced the exact failure `integrations.documents` was created to stop —
`erp-imobiliario/app/services/matricula_service.py` is a product-local PDF
reader that grew its own copy of this ladder rather than consuming it. It
has since learned rung 1 (2026-08-24) and per-page routing (2026-08-25),
which is precisely the point: every lesson this module learns has to be
re-learned there, one incident at a time. Folding it in is open debt.

So the rung-choosing half lives here, once, and the extractors above it own
only the part that actually differs: which parsers to run on the text and
what typed shape to return.

WHAT THIS DELIBERATELY DOES *NOT* DO
------------------------------------
It does not classify the document, temper confidence, or interpret anything.
It answers one question — "what text is in these bytes, and how sure can you
be of the transcription?" — and the `TextSource` it returns is the whole of
its opinion. Confidence policy belongs to the extractor above, because it is
field-specific: a vision-read *name* is a suggestion (it can be plausibly
wrong), while a vision-read *gênero* is either right or absent.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional, Sequence

from noctusai_lib.integrations.documents.leitura_paga import (
    ERRO_ORCAMENTO_ESGOTADO,
    MENSAGEM_ORCAMENTO_ESGOTADO,
    leitura_paga_permitida,
)
from noctusai_lib.integrations.documents.mime_sniff import sniff_real_mimetype
from noctusai_lib.integrations.documents.types import TextSource

logger = logging.getLogger(__name__)

_PDF_MIMETYPES = frozenset({"application/pdf"})


def looks_like_pdf(mimetype: Optional[str], filename: Optional[str]) -> bool:
    """Is this worth trying the text-layer rung on?

    Checks the declared mimetype AND the filename extension, because
    browsers routinely upload PDFs as `application/octet-stream` and a
    missed PDF costs a vision call that was never needed.
    """
    return (mimetype or "").lower() in _PDF_MIMETYPES or (
        filename or ""
    ).lower().endswith(".pdf")


@dataclass(frozen=True)
class LeituraTexto:
    """`DocumentTextLadder.ler`'s answer: `to_text`'s `(text, source, error)`
    plus `avisos` — soft findings about HOW the text was read that are not
    errors (the text is complete) but lower its trust: today
    `resolucao_reduzida` (`documents.vision_tiling`), carried up from
    `Transcription.avisos` so the extractor can mark the read instead of
    the fact dying in a log line."""

    text: str
    source: TextSource
    error: Optional[tuple[str, str]] = None
    avisos: tuple[str, ...] = ()


class DocumentTextLadder:
    """Cheapest-rung text extraction, shared by every document extractor.

    1. **PDF text layer** (`classify_pdf_text_layer`) — free, exact, no LLM
       call. A digitally-generated document stops here. Note the classifier
       rather than a bare `extract_pdf_text`: a scan's text layer is not
       empty, it is a signature stamp, and rung 1 must not claim it.
    2. **Rasterize → vision** — for images, and for PDFs whose text layer
       is a stamp rather than content (a scan, or a photo of one).
    """

    def __init__(
        self,
        *,
        org_id: Optional[str] = None,
        document_prompt: Optional[str] = None,
        resolver=None,
        max_pages: int | None = -1,
        provider: Optional[str] = None,
        ocr_model: Optional[str] = None,
        render_dpi_policy: Optional[object] = None,
        document_transcriber=None,
    ) -> None:
        self._org_id = org_id
        self._document_prompt = document_prompt
        # Forwarded verbatim to the resolver. `-1` = "not specified", so the
        # adapter's own default applies; `None` = every page. A document whose
        # LAST page can reverse its meaning (a certidão's averbação) must pass
        # `None` — see `_RASTERIZE_MAX_PAGES` in the media real adapter.
        self._max_pages = max_pages
        # Which vendor reads a scanned page. `None` keeps every existing
        # default (the resolver's own provider/model) — a MANUAL selection,
        # forwarded verbatim, never a fallback. See `resolve_llm_provider`.
        self._provider = provider
        # `None` (the default) leaves `provider`'s own `OCR_MODELS` pin in
        # sole charge, unchanged, for every existing caller. A caller that
        # sets this OVERRIDES the model regardless of provider — the seam
        # `documents.real.LadderIdentityExtractor`'s re-read escalation uses
        # to pin `documents.providers.ESCALATION_OCR_MODELS` on a SECOND
        # ladder instance without also having to re-derive/override
        # `provider` (the vendor stays whatever the org already chose; only
        # the model tier changes). Forwarded to both vision paths below —
        # see `_get_resolver`/`_get_document_transcriber`.
        self._ocr_model = ocr_model
        # `None` (the default) leaves the resolver's own render DPI
        # unchanged for every caller that does not set this — see
        # `documents.transcription.RenderDpiPolicy`. Typed loosely
        # (`object`) so importing this module never drags in
        # `documents.transcription`. `LadderIdentityExtractor` is today's
        # only caller that passes one (`identity_document_render_dpi_policy`).
        self._render_dpi_policy = render_dpi_policy
        # Injected in tests; built lazily otherwise so importing this module
        # never drags in PyMuPDF / the LLM stack.
        self._resolver = resolver
        # Separate lazy dependency for the `paginas=` rung 2 (see `to_text`
        # and `_get_document_transcriber`) — it bypasses `_resolver`
        # entirely, so injecting one for the whole-document path does not
        # accidentally satisfy this one, or vice versa.
        self._document_transcriber = document_transcriber

    def _get_resolver(self):
        if self._resolver is None:
            from noctusai_lib.integrations.media import get_media_resolver

            self._resolver = get_media_resolver(
                real=True,
                org_id=self._org_id,
                document_prompt=self._document_prompt,
                max_pages=self._max_pages,
                provider=self._provider,
                ocr_model=self._ocr_model,
                render_dpi_policy=self._render_dpi_policy,
            )
        return self._resolver

    def _get_document_transcriber(self):
        """The page-complete transcriber the `paginas=` rung 2 delegates to.

        `RealMediaResolver._resolve_pdf` (the whole-document rung 2 below)
        already delegates its own scanned-PDF branch to
        `documents.transcription.make_document_transcriber` — this is that
        SAME machinery, called directly instead of through `InboundMedia`,
        because `InboundMedia` has no page-selection hook and adding one
        there is a change to a file outside this seam. Built lazily (or
        injected in tests via `document_transcriber=`) so importing this
        module never drags in `documents.transcription` for a caller who
        never passes `paginas=`.
        """
        if self._document_transcriber is None:
            from noctusai_lib.integrations.documents.transcription import (
                make_document_transcriber,
            )

            kwargs: dict = {
                "real": True,
                "org_id": self._org_id,
                "provider": self._provider,
                "ocr_model": self._ocr_model,
            }
            # The field extractor's OWN "RÓTULO: valor"-shaped prompt, when
            # it named one — the same override `RealMediaResolver.
            # _get_document_transcriber` forwards for the whole-document
            # path (`document_prompt` reaching the PDF vision rung, see
            # that method's docstring). Left at the transcriber's own
            # generic `OCR_PROMPT` otherwise.
            if self._document_prompt:
                kwargs["ocr_prompt"] = self._document_prompt
            if self._render_dpi_policy is not None:
                kwargs["render_dpi_policy"] = self._render_dpi_policy
            self._document_transcriber = make_document_transcriber(**kwargs)
        return self._document_transcriber

    async def to_text(
        self,
        content: bytes,
        mimetype: Optional[str] = None,
        filename: Optional[str] = None,
        *,
        pular_camada_texto: bool = False,
        paginas: Optional[Sequence[int]] = None,
    ) -> tuple[str, TextSource, Optional[tuple[str, str]]]:
        """Return `(text, source, error)`. NEVER raises — `ler` minus its
        `avisos`, for every caller that only needs the text (see `ler`)."""
        leitura = await self.ler(
            content,
            mimetype,
            filename,
            pular_camada_texto=pular_camada_texto,
            paginas=paginas,
        )
        return (leitura.text, leitura.source, leitura.error)

    async def ler(
        self,
        content: bytes,
        mimetype: Optional[str] = None,
        filename: Optional[str] = None,
        *,
        pular_camada_texto: bool = False,
        paginas: Optional[Sequence[int]] = None,
    ) -> LeituraTexto:
        """Return a `LeituraTexto` (`to_text`'s triple + `avisos`). NEVER raises.

        These extractors run detached from the request that triggered them,
        so an exception here would surface nowhere and would leave the
        document stuck mid-pipeline forever. Every failure is returned as a
        value instead.

        `pular_camada_texto=True` goes straight to rung 2. It exists for the
        extractor ABOVE this ladder, which is the only layer that can tell a
        substantive-but-useless text layer apart from a useful one: a PDF
        whose text layer passed `classify_pdf_text_layer` (real, selectable
        text — a header, a QR payload, a signature block) yet carries none of
        the fields the extractor reads. That is "readable, wrong content", and
        only a vision pass over the rendered page can answer it. The ladder
        itself stays field-agnostic; the caller decides when to ask again.

        `paginas=None` (the default) is every page — byte-for-byte the prior,
        page-agnostic behaviour. A concrete sequence narrows the ELIGIBLE
        page set for a PDF: pages outside it are never read, neither for
        free off the text layer nor by vision. Meant for a document whose
        answer lives in a known page WINDOW (a 25-page financing contract's
        "Quadro Resumo", read a few pages at a time — see
        `documents.financiamento_imobiliario`), not the common 1-page case,
        where it is simply a no-op. Ignored for non-PDF media (an image has
        no page concept to restrict).
        """
        # The content wins over the declared mimetype/filename. A mislabelled
        # upload (a PDF saved as `*.jpg`, `image/jpeg` declared) would
        # otherwise skip the free text-layer rung AND be forwarded downstream
        # tagged as an image — the vision call then rejects the PDF bytes
        # outright (`resolve_failed`, "Could not process image"), and the
        # document dies in `erro` instead of being read. See
        # `mime_sniff.sniff_real_mimetype`'s own docstring for the live
        # reproduction. `sniffed` is `None` (no opinion) for the overwhelming
        # majority of calls — the cost of checking is a handful of byte
        # comparisons against the first 16 bytes already in memory.
        sniffed = sniff_real_mimetype(content)
        if sniffed and sniffed != (mimetype or "").lower().strip():
            logger.warning(
                "document text ladder: declared mimetype=%r (filename=%r) "
                "disagrees with the content's own signature — reading it as "
                "%r instead",
                mimetype,
                filename,
                sniffed,
            )
            mimetype = sniffed

        if looks_like_pdf(mimetype, filename) and not pular_camada_texto:
            # `classify_pdf_text_layer`, NOT `extract_pdf_text`: a cartório
            # scan carries a digital-signature stamp as real, selectable
            # text, so "the text layer is non-empty" is not evidence that
            # the document is readable.
            #
            # Getting this wrong is worst here of anywhere in the fleet.
            # `TextSource.TEXT_LAYER` is a provenance claim that
            # `matricula_extractor` treats as the sole route to `alta` —
            # i.e. persistable unattended — precisely because a text layer
            # is supposed to be exact where vision is not. Labelling a
            # signature stamp TEXT_LAYER hands that guarantee to the one
            # input it was built to exclude.
            text = ""
            try:
                from noctusai_lib.integrations.media import classify_pdf_text_layer

                camada = classify_pdf_text_layer(content)
                if paginas is not None:
                    alvo = set(paginas)
                    elegiveis = [p for p in camada.pages if p.number in alvo]
                    # Sound only when EVERY eligible page the classifier
                    # actually saw is substantive — joining just the
                    # substantive ones would silently drop a scanned page
                    # from "the window's text" while still labelling the
                    # result TEXT_LAYER (exact/complete). `elegiveis and`
                    # also guards the vacuous `all([])` when the window is
                    # entirely out of range for this document.
                    if elegiveis and all(p.is_substantive for p in elegiveis):
                        text = "\n\n".join(p.text for p in elegiveis if p.text)
                elif camada.is_substantive:
                    text = camada.text
            except ImportError:
                # Slim environment: fall through to the resolver, which
                # reports its own tooling gap truthfully.
                text = ""
            except Exception:
                logger.debug("pdf text-layer extraction failed", exc_info=True)
                text = ""
            if text.strip():
                return LeituraTexto(text, TextSource.TEXT_LAYER)

        if not leitura_paga_permitida():
            # The caller refused paid reads (`leitura_paga`): rung 1 above is free and already had its chance; every
            # rung below pays a model. A VALUE, never an exception -- see `leitura_paga`'s docstring.
            return LeituraTexto("", TextSource.NENHUMA, (ERRO_ORCAMENTO_ESGOTADO, MENSAGEM_ORCAMENTO_ESGOTADO))

        if paginas is not None and looks_like_pdf(mimetype, filename):
            # Page-targeted vision bypasses the whole-document media
            # resolver entirely (`InboundMedia` has no page-selection hook
            # — see `_get_document_transcriber`) and goes straight through
            # the seed's own page-complete transcriber, restricted to the
            # eligible window.
            transcricao = await self._get_document_transcriber().transcribe(
                content,
                mimetype=mimetype,
                filename=filename,
                force_vision=pular_camada_texto,
                paginas=paginas,
            )
            if not transcricao.ok:
                return LeituraTexto(
                    "",
                    TextSource.NENHUMA,
                    (transcricao.error, transcricao.error_message or ""),
                )
            texto = transcricao.text
            if transcricao.paginas_por_visao:
                # At least one eligible page cost a vision call — the
                # blend is only as trustworthy as its least certain page,
                # same convention every `_temper` in this package family
                # applies to a non-text-layer source.
                fonte = TextSource.OCR
            elif texto.strip():
                fonte = TextSource.TEXT_LAYER
            else:
                # An empty eligible window (e.g. a pass-2 page range past
                # the document's real page count) — nothing was read, and
                # that is not an error: the caller's own two-pass logic
                # decides what an empty window means.
                fonte = TextSource.NENHUMA
            return LeituraTexto(texto, fonte, None, tuple(getattr(transcricao, "avisos", ()) or ()))

        # Rung 2 — images always land here; PDFs land here when the text
        # layer was empty (scanned/photographed) and no `paginas` window
        # was requested.
        try:
            from noctusai_lib.integrations.media import InboundMedia

            resolved = await self._get_resolver().resolve(
                InboundMedia(
                    content=content,
                    mimetype=mimetype,
                    filename=filename,
                    # The resolver's own PDF branch re-derives text-layer
                    # substantiveness independently (`RealMediaResolver.
                    # _resolve_pdf`) — without carrying `pular_camada_texto`
                    # through, a forced retry silently re-reads the SAME
                    # text that already failed the caller's own field
                    # search. See `InboundMedia.force_vision`'s docstring.
                    force_vision=pular_camada_texto,
                )
            )
        except Exception as exc:  # noqa: BLE001 - background job must not die
            logger.warning("document text ladder: resolver failed: %s", exc)
            return LeituraTexto("", TextSource.NENHUMA, ("resolver_failed", str(exc)))

        if getattr(resolved, "error", None):
            return LeituraTexto(
                "",
                TextSource.NENHUMA,
                (resolved.error, getattr(resolved, "error_message", "") or ""),
            )
        return LeituraTexto(
            getattr(resolved, "text", "") or "",
            TextSource.OCR,
            None,
            tuple(getattr(resolved, "avisos", ()) or ()),
        )


__all__ = ["DocumentTextLadder", "LeituraTexto", "looks_like_pdf"]
