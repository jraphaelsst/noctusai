"""Property-video lifecycle on YouTube: a remake REPLACES the property's previous video of the same kind.

Owner rule (2026-11-28, project julia-videos-prontos-youtube): when a new video of a property (`product_code`) is
published, the property's previous published video(s) of the SAME kind -- standard (`target_format='youtube'`) <->
standard, Shorts <-> Shorts -- are set to **private** on YouTube. Never deleted: private is reversible.

`ProductVideoLifecycle.supersede_previous` is the ONE implementation; Julia's "Vídeos Prontos" intake orchestrates it
and the YouTube page / chat can call the same thing. Every privacy change goes through the module's existing call,
`YouTubeService.update_video_metadata(privacy_status='private')` (the same one the chat command `privacidade` uses),
then the local catalog + `upload_jobs` mirror (`SupabaseCatalogSync.mirror_update`).

Previous = `upload_jobs` rows of the org + product code that are PUBLISHED (`PUBLISHED_STATUSES`), carry a video id,
are of a kind that was just published, are not one of the new jobs / new videos, and are not already private. A caller
may add `extra_video_ids` (e.g. the property's YouTube field pointing at a video imported from Vista or set by hand,
which no upload_jobs row covers): they are treated as standard videos.

Shared videos are never set private (owner rule 2026-11-28): a video another property of the same org still uses --
the property field `imovel_video_youtube` of a DIFFERENT codigo, or a published `upload_jobs` row of a DIFFERENT
product code -- keeps its privacy (`result='mantido_compartilhado'`, with how many other properties use it and up to
`SHARED_EXAMPLES` example codes). Vista imports put one building / development video on many properties (one id on 83
of them in the 2026-11-28 dry run), so a remake on one must not hide it from the others; this property's own field still
moves to the new video (the caller's S1 `definir`). The check is ONE batched read per supersede, over every candidate,
BEFORE any privacy call (`VideoReferenceLookup.other_properties_using`). Fail-safe: if that read itself fails, NOTHING
is set private (`result='nao_verificado'`, the error CLASS recorded) -- an unverified video stays as it is.

Residual window (accepted, documented): the reference read and the YouTube privacy call are not atomic (one is a DB
read, the other an external API). A property that starts pointing at the candidate video in between (a Vista import or a
manual field edit landing in the same seconds) can end up pointing at a video just set private. The window is the
duration of one supersede (one read + the privacy calls of this remake); private is reversible, and the field rows are
the place a later audit finds it (`imovel_video_youtube` x catalog privacy).

Nothing raises per video: a YouTube refusal (not our channel, not found, quota) is returned as `result='recusado'`
with the error CLASS name (never the message: a Google error body can echo request data) and logged at WARNING; a
catalog mirror that failed after a successful privacy change is `mirror_ok=False`, logged at ERROR.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Iterable, Optional, Protocol, Sequence
from uuid import UUID

from noctusai_lib.integrations.persistence import table_reads

from app.modules.youtube.services.upload import PUBLISHED_STATUSES

logger = logging.getLogger(__name__)

STANDARD_FORMAT = "youtube"
SHORTS_FORMAT = "shorts"
PRIVATE = "private"

RESULT_PRIVATE = "privado"
RESULT_REFUSED = "recusado"
RESULT_SHARED = "mantido_compartilhado"  # another property still uses it: privacy untouched
RESULT_UNVERIFIED = "nao_verificado"  # the reference check failed: privacy untouched (fail-safe)

SHARED_EXAMPLES = 5  # example codes recorded for a shared video


class PublishedJobsLookup(Protocol):
    """`upload_jobs` rows of one product code of the org (newest first): `youtube_chat_commands.SupabaseJobLookup`."""

    def list_jobs(self, code: str) -> list[dict[str, Any]]: ...


class PrivacyUpdater(Protocol):
    """The slice of `YouTubeService` used here (never a second YouTube privacy call)."""

    def update_video_metadata(self, *, org_id: UUID, video_id: str, privacy_status: Optional[str] = None) -> Any: ...


class VideoReferenceLookup(Protocol):
    """Which OTHER properties of the org still use each video: `{video_id: [codes]}` (codes sorted, distinct; a video
    no other property uses is absent). ONE batched read for every id: `SupabaseVideoReferences`."""

    def other_properties_using(self, video_ids: Sequence[str], *, product_code: str) -> dict[str, list[str]]: ...


class CatalogMirror(Protocol):
    def mirror_update(self, video_id: str, patch: dict[str, Any]) -> None: ...


@dataclass(frozen=True)
class SupersededVideo:
    """One previous video the supersede step tried to set private."""

    youtube_video_id: str
    upload_job_id: Optional[str]
    target_format: str
    result: str  # RESULT_PRIVATE | RESULT_REFUSED | RESULT_SHARED | RESULT_UNVERIFIED
    error: Optional[str] = None  # the exception CLASS name on a refusal / a failed reference check
    mirror_ok: bool = True
    source: str = "upload_job"  # upload_job | extra
    shared_count: int = 0  # RESULT_SHARED: how many OTHER properties use the video
    shared_examples: tuple[str, ...] = ()  # RESULT_SHARED: up to SHARED_EXAMPLES of their codes

    @property
    def ok(self) -> bool:
        return self.result == RESULT_PRIVATE


class ProductVideoLifecycle:
    def __init__(self, *, org_id: Any, jobs: PublishedJobsLookup, youtube: PrivacyUpdater,
                 references: VideoReferenceLookup, catalog: Optional[CatalogMirror] = None) -> None:
        self._org_id = UUID(str(org_id))
        self._jobs = jobs
        self._references = references
        self._youtube = youtube
        self._catalog = catalog

    def previous_of_kinds(self, product_code: str, *, kinds: Iterable[str], exclude_job_ids: Iterable[str] = (),
                          exclude_video_ids: Iterable[str] = (),
                          rows: Optional[Sequence[dict[str, Any]]] = None) -> list[dict[str, Any]]:
        """The published, non-private upload_jobs rows of `product_code` of the given kinds, minus the excluded
        jobs / videos, one per video id (newest first). `rows` = an already-read `list_jobs(product_code)`."""
        kinds_set = set(kinds)
        jobs_out = {str(j) for j in exclude_job_ids}
        videos_out = {str(v) for v in exclude_video_ids}
        seen: set[str] = set()
        out: list[dict[str, Any]] = []
        for row in (self._jobs.list_jobs(product_code) or []) if rows is None else rows:
            vid = row.get("youtube_video_id")
            if (not vid or row.get("status") not in PUBLISHED_STATUSES or row.get("target_format") not in kinds_set
                    or str(row.get("id")) in jobs_out or vid in videos_out or vid in seen
                    or row.get("privacy_status") == PRIVATE):
                continue
            seen.add(vid)
            out.append(row)
        return out

    def supersede_previous(self, *, product_code: str, new_jobs: Sequence[dict[str, Any]],
                           extra_video_ids: Iterable[str] = ()) -> list[SupersededVideo]:
        """Set private every previous video of the kinds in `new_jobs` (the just-PUBLISHED jobs: `id`,
        `youtube_video_id`, `target_format`). `extra_video_ids` are standard videos with no upload_jobs row (only
        considered when a new standard video was published). Call it only AFTER the new upload is published: a
        failed new upload must never private the old one."""
        published_new = [j for j in new_jobs if j.get("youtube_video_id")]
        kinds = {j.get("target_format") for j in published_new} & {STANDARD_FORMAT, SHORTS_FORMAT}
        if not kinds:
            return []
        new_videos = {str(j["youtube_video_id"]) for j in published_new}
        rows = list(self._jobs.list_jobs(product_code) or [])
        previous = self.previous_of_kinds(product_code, kinds=kinds, exclude_job_ids=(j.get("id") for j in published_new),
                                          exclude_video_ids=new_videos, rows=rows)
        # an extra already known private (a job row of ours) is not set private again
        already_private = {str(r["youtube_video_id"]) for r in rows
                           if r.get("youtube_video_id") and r.get("privacy_status") == PRIVATE}
        covered = {str(r["youtube_video_id"]) for r in previous} | new_videos | already_private
        # (video id, upload job id, kind, source) -- every candidate, decided below
        candidates = [(str(r["youtube_video_id"]), str(r["id"]), str(r["target_format"]), "upload_job") for r in previous]
        if STANDARD_FORMAT in kinds:
            for vid in dict.fromkeys(str(v) for v in extra_video_ids if v):
                if vid in covered:
                    continue
                covered.add(vid)
                candidates.append((vid, None, STANDARD_FORMAT, "extra"))
        if not candidates:
            return []
        try:  # ONE batched read for every candidate, BEFORE any privacy call
            shared = self._references.other_properties_using([c[0] for c in candidates], product_code=product_code)
        except Exception as exc:  # fail-safe: an unverified video is never set private
            logger.error("video lifecycle: reference check failed for %s (org=%s, %s); nothing set private",
                         product_code, self._org_id, type(exc).__name__)
            return [SupersededVideo(vid, job_id, fmt, RESULT_UNVERIFIED, error=type(exc).__name__, source=source)
                    for vid, job_id, fmt, source in candidates]
        results: list[SupersededVideo] = []
        for vid, job_id, fmt, source in candidates:
            others = sorted(set(shared.get(vid) or ()))
            if others:
                logger.info("video lifecycle: %s kept as is, used by %d other properties (org=%s)", vid, len(others),
                            self._org_id)
                results.append(SupersededVideo(vid, job_id, fmt, RESULT_SHARED, source=source, shared_count=len(others),
                                               shared_examples=tuple(others[:SHARED_EXAMPLES])))
                continue
            results.append(self._set_private(vid, upload_job_id=job_id, target_format=fmt, source=source))
        return results

    def _set_private(self, video_id: str, *, upload_job_id: Optional[str], target_format: str, source: str) -> SupersededVideo:
        try:
            self._youtube.update_video_metadata(org_id=self._org_id, video_id=video_id, privacy_status=PRIVATE)
        except Exception as exc:  # not our channel / not found / quota: recorded by the caller, never raised
            logger.warning("video lifecycle: could not set %s private (org=%s, %s)", video_id, self._org_id,
                           type(exc).__name__)
            return SupersededVideo(video_id, upload_job_id, target_format, RESULT_REFUSED, error=type(exc).__name__,
                                   source=source)
        mirror_ok = True
        if self._catalog is not None:
            try:
                self._catalog.mirror_update(video_id, {"privacy_status": PRIVATE})
            except Exception as exc:  # YouTube already private; the local catalog lags until the next sync
                logger.error("video lifecycle: %s set private on YouTube but the catalog mirror failed (%s)",
                             video_id, type(exc).__name__)
                mirror_ok = False
        return SupersededVideo(video_id, upload_job_id, target_format, RESULT_PRIVATE, mirror_ok=mirror_ok, source=source)


REFERENCES_SCHEMA = "social_wiring"
T_PROPERTY_VIDEO = "imovel_video_youtube"  # the property field (migration 371): one row per (org, codigo)
T_UPLOAD_JOBS = "upload_jobs"


class SupabaseVideoReferences:
    """`VideoReferenceLookup` over the `social_wiring`-scoped service-role client: the property field rows of the org
    and the org's PUBLISHED upload_jobs carrying any of the ids, minus `product_code`. Batched on the ids and paged
    past the row cap (`table_reads.in_batched_rows`) -- two reads per supersede, whatever the candidate count."""

    def __init__(self, client: Any, org_id: UUID) -> None:
        self._db, self._org_id = client, org_id

    def other_properties_using(self, video_ids: Sequence[str], *, product_code: str) -> dict[str, list[str]]:
        ids = sorted({str(v) for v in video_ids if v})
        if not ids:
            return {}
        own = (product_code or "").strip().upper()
        others: dict[str, set[str]] = {}
        for row in table_reads.in_batched_rows(self._db, T_PROPERTY_VIDEO, self._org_id, "youtube_video_id", ids,
                                               select="id,codigo,youtube_video_id"):
            code = str(row.get("codigo") or "").strip().upper()
            if code and code != own:
                others.setdefault(str(row["youtube_video_id"]), set()).add(code)
        for row in table_reads.in_batched_rows(self._db, T_UPLOAD_JOBS, self._org_id, "youtube_video_id", ids,
                                               select="id,product_code,youtube_video_id,status"):
            code = str(row.get("product_code") or "").strip().upper()
            if code and code != own and row.get("status") in PUBLISHED_STATUSES:
                others.setdefault(str(row["youtube_video_id"]), set()).add(code)
        return {vid: sorted(codes) for vid, codes in others.items()}


def build_product_video_lifecycle(org_id: Any) -> ProductVideoLifecycle:
    """Production wiring over the service-role client: the same lookup / YouTube service / catalog mirror the upload
    chat uses."""
    from app.config import settings
    from app.dependencies import get_admin_client
    from app.services.account_credentials import build_youtube_service_for_org
    from app.services.youtube_chat_commands import SupabaseCatalogSync, SupabaseJobLookup

    from app.dependencies import get_scoped_admin_client

    admin = get_admin_client()
    org = UUID(str(org_id))
    return ProductVideoLifecycle(
        org_id=org, jobs=SupabaseJobLookup(admin, org), youtube=build_youtube_service_for_org(admin, settings),
        references=SupabaseVideoReferences(get_scoped_admin_client(REFERENCES_SCHEMA), org),
        catalog=SupabaseCatalogSync(admin, org),
    )


__all__ = [
    "CatalogMirror", "PRIVATE", "ProductVideoLifecycle", "PrivacyUpdater", "PublishedJobsLookup", "RESULT_PRIVATE",
    "RESULT_REFUSED", "RESULT_SHARED", "RESULT_UNVERIFIED", "SHARED_EXAMPLES", "SHORTS_FORMAT", "STANDARD_FORMAT",
    "SupabaseVideoReferences", "SupersededVideo", "VideoReferenceLookup", "build_product_video_lifecycle",
]
