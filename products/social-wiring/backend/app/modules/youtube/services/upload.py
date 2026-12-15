"""Upload pipeline orchestrator.

Owns the full lifecycle of a single video upload:

    queue_browser_upload(file, metadata) ──┐
                                            ├─→ run_upload_job(job_id)
    queue_drive_upload(url, metadata)   ──┘         │
                                                     ├── (gdrive download if needed)
                                                     ├── youtube_service.upload_video
                                                     ├── notification_service.notify_upload  (Phase 4)
                                                     └── status transitions persisted

Status transitions are written to ``social_wiring.upload_jobs`` via the
service-role client so RLS doesn't block intra-org progress updates from
the backend's BackgroundTasks worker.

Notification dispatch is wired in Phase 4: after the upload reaches
``status='published'``, if a non-empty ``notify_recipients[]`` array
exists on the job AND a ``notification_service`` is configured, the
worker fires per-recipient/per-channel sends and transitions to
``status='notified'`` when any send succeeds. Per-recipient failures
become ``notification_log`` rows (the upload itself stays ``published``).
"""
from __future__ import annotations

import asyncio
import logging
import shutil
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterator, TYPE_CHECKING
from uuid import UUID, uuid4

from app.modules.youtube.schemas.upload import UploadMetadata
from app.modules.youtube.services import upload_progress as prog
from app.modules.youtube.services.upload_queue import (
    LeaseHeartbeat,
    QueueError,
    QueueWaitTimeout,
    UploadQueue,
    beat_instance,
    instance_id,
)
from app.services import gdrive_service
from app.modules.youtube.services.youtube import (
    YouTubeNotConnected,
    YouTubeService,
    YouTubeServiceError,
)

if TYPE_CHECKING:
    # Forward reference only — keeps the import graph cycle-free
    # (notification_service does NOT import from upload_service).
    from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

_TABLE = "upload_jobs"
_SCHEMA = "social_wiring"
#: `upload_jobs.status` values that mean the video is on YouTube (`notified` = published + the recipients were told).
PUBLISHED_STATUSES: frozenset[str] = frozenset({"published", "notified"})
#: `upload_jobs.status` values a job never leaves on its own (everything else is in flight).
TERMINAL_STATUSES: frozenset[str] = PUBLISHED_STATUSES | {"failed"}
#: `upload_jobs.source_type` of a Drive-folder fan-out child: staged on disk, re-fetchable by `source_file_id`.
SOURCE_DRIVE_FOLDER_FILE = "gdrive_folder_file"
#: Source types whose file is staged at ``upload_dir/<job_id>__<file_name>`` before the worker runs.
STAGED_SOURCE_TYPES: frozenset[str] = frozenset({"browser", SOURCE_DRIVE_FOLDER_FILE})
#: The honest pt-BR reason of a job whose queue wait hit its bound (`upload_queue_max_wait_seconds`).
MSG_FILA_ESGOTADA = (
    "Tempo de espera na fila de envio esgotado ({minutos} min, ainda na posição {posicao}). "
    "A fila não andou -- tente de novo; se repetir, avise o suporte."
)

#: Where browser-uploaded multipart bodies and Drive downloads are staged -- ONE path for every entry point (the
#: upload router, the chat router, Julia's Vídeos Prontos worker): `run_upload_job` / the dashboard retry find a
#: staged file under the SAME directory the queue step wrote it to. Mounted as a docker volume in compose so files
#: survive container restarts mid-upload.
UPLOAD_DIR = Path(tempfile.gettempdir()) / "uploads"  # /tmp/uploads in the container (no TMPDIR set)

# YT-side processing wait (S4-1). After videos.insert, the bytes are on
# YT but transcoding may still be in flight. We wait for
# upload_status="processed" so the completion message arrives only when
# the operator can actually share the URL.
YT_PROCESSING_POLL_S = 30.0
YT_PROCESSING_TIMEOUT_S = 10 * 60  # 10 minutes — covers all but the
                                    # longest-form videos.


class UploadServiceError(Exception):
    """Raised by queue_* when the inbound payload is malformed before any
    DB row exists. Pipeline-time failures (during run_upload_job) flip the
    job row to status='failed' instead of raising — the row is the source
    of truth, not the call stack."""


@dataclass
class QueuedJob:
    """What queue_* returns to the router after the row is inserted but
    before any heavy lifting runs."""

    job_id: UUID
    status: str = "queued"


@dataclass(frozen=True)
class BatchChild:
    """One child job queued by ``queue_drive_folder_upload``."""

    job_id: UUID
    file_name: str
    parent_subfolder: str | None


@dataclass(frozen=True)
class SkippedFile:
    """A Drive file ``queue_drive_folder_upload(skip_published_for_product=True)`` did NOT queue: the same Drive file
    (same Drive id AND same size) is already published for this org + product code. ``upload_job_id`` /
    ``youtube_video_id`` / ``target_format`` are the existing publication's."""

    file_name: str
    drive_file_id: str
    upload_job_id: str
    youtube_video_id: str | None
    target_format: str | None


@dataclass
class BatchQueued:
    """What ``queue_drive_folder_upload`` returns to the router.

    ``batch_id`` lets the dashboard group siblings; ``children`` is the
    per-video list the router uses to spawn one BackgroundTask each. An
    empty ``children`` list is never returned — if no videos were found
    the service raises :class:`UploadServiceError` BEFORE inserting
    anything (mirrors the single-file path's pre-insert validation).
    The ONE exception is the opt-in ``skip_published_for_product``: when
    every file of the folder is already published, ``children`` is empty
    and ``skipped`` names them (nothing was inserted under ``batch_id``)."""

    batch_id: UUID
    children: list[BatchChild] = field(default_factory=list)
    skipped: list[SkippedFile] = field(default_factory=list)


class UploadService:
    """Per-request collaborator. Constructed from the user-scoped Supabase
    client (for the queue insert + RLS-checked reads) and the service-role
    client (for status transitions during the background run).

    The two-client split is deliberate: queueing must be RLS-bounded so a
    user can't insert a job for someone else's org, but the background
    worker has no JWT context — it needs service-role to write progress.
    """

    def __init__(
        self,
        *,
        user_supabase,
        admin_supabase,
        upload_dir: Path,
        youtube_service: YouTubeService,
        notification_service: "NotificationService | None" = None,
        redis_client: Any = None,
        classifier: Callable[[Path], str] | None = None,
        stage_log: Any = None,
        queue_sleep: Callable[[float], None] | None = None,
        max_queue_wait_seconds: float | None = None,
        drive_download: Callable[..., Any] | None = None,
    ):
        self._user = user_supabase
        self._admin = admin_supabase
        self._upload_dir = upload_dir
        self._youtube = youtube_service
        # DI seam for the on-disk video classifier. Defaults to the real
        # ``gdrive_service.classify_video_format``; tests inject a stub via
        # the constructor instead of patching our own module function (which
        # trips ``check_no_self_monkeypatch``). Per KB § PATTERNS/di-test-seam.md.
        self._classifier: Callable[[Path], str] = (
            classifier or gdrive_service.classify_video_format
        )
        # Optional: when None, the publishing path stops at status='published'
        # and skips the notification dispatch. Backward-compatible with
        # Phase 2/3 tests that constructed the service without it.
        self._notification_service = notification_service
        # Redis client used by the global upload queue. When None, the
        # queue is bypassed (single-process dev paths + tests that don't
        # care about queueing semantics). Production paths always pass
        # the real client so the queue gates every upload uniformly —
        # browser uploads, dashboard retries, and WhatsApp triggers all
        # share the same FIFO + bounded-parallel budget.
        self._redis_client = redis_client
        # DI seams for the stage transition log (`upload_job_events`, migration 383), the queue wait's sleep and
        # its bound. Defaults: the Supabase transition log over the admin client, `time.sleep`, settings.
        self._stage_log_override = stage_log
        self._stage_log_cache: Any = None
        self._queue_sleep = queue_sleep
        self._max_queue_wait_seconds = max_queue_wait_seconds
        # The Drive single-file download (seam; default the gdrive_service one -- no new client).
        self._drive_download = drive_download or gdrive_service.download_from_drive
        self._upload_dir.mkdir(parents=True, exist_ok=True)

    def _stage_log(self) -> Any:
        """The `upload_job` transition log (stage changes = events). Built once, lazily; None (logged) if not."""
        if self._stage_log_override is not None:
            return self._stage_log_override
        if self._stage_log_cache is None:
            try:
                from noctusai_lib.domain.transition_log import make_transition_log

                self._stage_log_cache = make_transition_log(
                    "supabase", cfg=prog.transition_log_config(), client=self._admin.schema(_SCHEMA)
                )
            except Exception:
                logger.exception("upload: stage transition log unavailable -- stages will not be recorded")
                return None
        return self._stage_log_cache

    def _tracker(self, job_id: UUID, job: dict[str, Any]) -> prog.ProgressTracker:
        return prog.ProgressTracker(
            job_id=job_id,
            org_id=job["org_id"],
            write_row=lambda row: self._update_row(job_id, **row),
            stage_log=self._stage_log(),
            initial_stage=job.get("stage") or prog.NA_FILA,
        )

    # ─── Queue (RLS-bounded; runs synchronously in the request) ────────
    def queue_browser_upload(
        self,
        *,
        org_id: UUID,
        created_by: UUID | None,
        metadata: UploadMetadata,
        file_name: str,
        file_size_bytes: int | None,
        local_path: Path,
    ) -> QueuedJob:
        """Insert a row for a browser-uploaded file already on local disk.

        The router writes the multipart body to ``upload_dir`` BEFORE
        calling this — so by the time we insert, the file path is real
        and ``run_upload_job`` can stream it to YouTube without touching
        the request body again."""
        if not local_path.exists():
            raise UploadServiceError(
                f"queue_browser_upload called with missing local file: {local_path}"
            )

        return self._insert_job(
            org_id=org_id,
            created_by=created_by,
            metadata=metadata,
            source_type="browser",
            source_url=None,
            file_name=file_name,
            file_size_bytes=file_size_bytes,
        )

    def queue_drive_upload(
        self,
        *,
        org_id: UUID,
        created_by: UUID | None,
        metadata: UploadMetadata,
        drive_url: str,
    ) -> QueuedJob:
        """Insert a row for a Drive-sourced upload. Download happens in
        ``run_upload_job`` (background) — file_size_bytes is unknown
        until then so it stays NULL on the queued row.

        Accepts both single-file URLs and folder URLs. Folder URLs
        trigger the pick_youtube_video() path in _materialise_source()."""
        # Defensive parse — schema-level validator already ran, but a
        # malformed URL slipping through would fail in the background
        # task with worse diagnostics.
        if gdrive_service.is_folder_url(drive_url):
            try:
                gdrive_service.parse_folder_id(drive_url)
            except gdrive_service.InvalidDriveURL as exc:
                raise UploadServiceError(str(exc)) from exc
        else:
            try:
                gdrive_service.parse_file_id(drive_url)
            except gdrive_service.InvalidDriveURL as exc:
                raise UploadServiceError(str(exc)) from exc

        return self._insert_job(
            org_id=org_id,
            created_by=created_by,
            metadata=metadata,
            source_type="gdrive",
            source_url=drive_url,
            file_name=_filename_from_drive_url(drive_url),
            file_size_bytes=None,
        )

    def _insert_job(
        self,
        *,
        org_id: UUID,
        created_by: UUID | None,
        metadata: UploadMetadata,
        source_type: str,
        source_url: str | None,
        file_name: str,
        file_size_bytes: int | None,
        batch_id: UUID | None = None,
        target_format: str | None = None,
        source_file_id: str | None = None,
    ) -> QueuedJob:
        payload = {
            "org_id": str(org_id),
            "title": metadata.title,
            "description": metadata.description,
            "tags": metadata.tags,
            "privacy_status": metadata.privacy_status,
            "category_id": metadata.category_id,
            "source_type": source_type,
            "source_url": source_url,
            "file_name": file_name,
            "file_size_bytes": file_size_bytes,
            "notify_recipients": [str(r) for r in metadata.notify_recipients],
            "product_code": metadata.product_code or None,
            "thumbnail_url": metadata.thumbnail_url,
            "created_by": str(created_by) if created_by else None,
            # The process that will run this job (BackgroundTasks / the Vídeos Prontos worker run it in the SAME
            # process). The recovery sweeper fails rows whose process stopped beating (upload_recovery).
            "worker_instance": instance_id(),
        }
        # youtube-drive-folder-fanout columns — omitted from payload when
        # None so legacy callers + the single-file paths don't accidentally
        # spam NULLs (the columns default to NULL in the DB anyway).
        if batch_id is not None:
            payload["batch_id"] = str(batch_id)
        if target_format is not None:
            payload["target_format"] = target_format
        if source_file_id is not None:
            payload["source_file_id"] = source_file_id

        response = (
            self._user
            .schema(_SCHEMA)
            .table(_TABLE)
            .insert(payload)
            .execute()
        )
        if not response.data:
            raise UploadServiceError(
                "upload_jobs insert returned no rows — RLS or constraint failure"
            )
        row = response.data[0]
        return QueuedJob(job_id=UUID(row["id"]))

    # ─── Drive-folder fan-out (youtube-drive-folder-fanout) ─────────────
    def queue_drive_folder_upload(
        self,
        *,
        org_id: UUID,
        created_by: UUID | None,
        metadata: UploadMetadata,
        drive_folder_url: str,
        skip_published_for_product: bool = False,
        expected_product_code: str | None = None,
    ) -> BatchQueued:
        """Download a Drive folder + queue one row per video found.

        ``expected_product_code`` (opt-in): the property the folder was posted
        for. A video file NAME carrying another code of the same prefix
        ("YT ONE11120.mp4" posted as ONE11066) refuses the whole folder --
        nothing is queued (``UploadServiceError`` from
        ``gdrive_service.DriveFolderCodeMismatch``).

        Every queued row records the video's Drive file id in
        ``upload_jobs.source_file_id`` (when gdown's listing gave it) -- the
        file's identity across re-posts of the same folder.

        ``skip_published_for_product=True`` (opt-in; requires
        ``metadata.product_code``): a file whose Drive id AND size match an
        upload_jobs row already PUBLISHED for this org + product code is not
        queued again (no YouTube duplicate) and comes back in
        ``BatchQueued.skipped``; a re-edited file (new id, or the same id with
        another size) is queued as usual. A file whose id is unknown is
        queued (it cannot be recognised; logged at WARNING).

        Strategy:
          1. Parse the folder URL upfront (cheap; bad URL → 4xx without
             touching disk).
          2. Call :func:`gdrive_service.iter_drive_folder_videos` which
             downloads everything via gdown and returns one ref per
             accepted video (one level of subfolder recursion; oversized
             + non-video files dropped on the floor).
          3. For each ref, insert an ``upload_jobs`` row sharing the
             same ``batch_id`` then **rename** the on-disk file into the
             canonical ``<job_id>__<file_name>`` shape that the existing
             browser-source ``_materialise_source`` path knows how to
             find. Source type stays ``"browser"`` (the file is already
             on disk — re-fetching from Drive would be wasteful) and
             ``source_url`` records the originating folder for audit.
          4. Worker classifies each video at run time and stamps
             ``target_format``; Shorts-tagged videos get a ``#Shorts``
             description suffix before the YT upload call.

        Raises:
            :class:`UploadServiceError` — the folder URL is unparseable,
                the Drive download failed, the folder contained no
                accepted videos, OR no row could be inserted (RLS / DB
                gap). The exception wraps the underlying message so the
                router can translate to the right HTTP status.

        Sibling failure isolation: once at least one row is inserted,
        per-row failures (e.g. one rename hitting EEXIST) mark THAT
        child failed and continue with the rest — matches the
        "each job independent" contract.
        """
        # Pre-flight URL parse so a typo never costs a Drive download.
        try:
            gdrive_service.parse_folder_id(drive_folder_url)
        except gdrive_service.InvalidDriveURL as exc:
            raise UploadServiceError(str(exc)) from exc
        if skip_published_for_product and not metadata.product_code:
            raise UploadServiceError("skip_published_for_product requires metadata.product_code")

        batch_id = uuid4()
        target_dir = self._upload_dir / "drive-batch" / str(batch_id)

        try:
            refs = gdrive_service.iter_drive_folder_videos(
                folder_url=drive_folder_url,
                target_dir=target_dir,
                expected_product_code=expected_product_code,
            )
        except gdrive_service.GoogleDriveError as exc:
            raise UploadServiceError(
                f"Drive folder fanout failed: {exc}"
            ) from exc

        skipped: list[SkippedFile] = []
        if skip_published_for_product:
            refs, skipped = self._drop_already_published(org_id, str(metadata.product_code), refs)
            if not refs:
                logger.info("queue_drive_folder_upload: every file (%d) of batch %s is already published for %s",
                            len(skipped), batch_id, metadata.product_code)
                return BatchQueued(batch_id=batch_id, children=[], skipped=skipped)

        children: list[BatchChild] = []
        first_error: Exception | None = None
        for ref in refs:
            try:
                queued = self._insert_job(
                    org_id=org_id,
                    created_by=created_by,
                    metadata=metadata,
                    # A child with its Drive file id is RE-FETCHABLE: the staged copy lives in the container's tmp,
                    # which every restart/deploy wipes, so a retry re-downloads that one file by id (root cause 5,
                    # 2026-12-02). Without an id (gdown's listing gave none) it is a plain staged file.
                    source_type=SOURCE_DRIVE_FOLDER_FILE if ref.drive_file_id else "browser",
                    # source_url records the original folder (audit); the worker reads the staged path first.
                    source_url=drive_folder_url,
                    file_name=ref.file_name,
                    file_size_bytes=ref.file_size_bytes,
                    batch_id=batch_id,
                    source_file_id=ref.drive_file_id,
                )
            except UploadServiceError as exc:
                # Insert failure: drop this ref's file (the worker would
                # never get to it) and remember the first error so we
                # can re-raise if ALL inserts failed.
                gdrive_service.cleanup(ref.local_path)
                first_error = first_error or exc
                logger.exception(
                    "queue_drive_folder_upload: insert failed for %s in batch %s",
                    ref.file_name, batch_id,
                )
                continue

            # Move from drive-batch/<batch_id>/.../<name> to the canonical
            # browser-upload location so `_materialise_source` (source_type
            # ="browser") finds it deterministically. Use rename_for_job
            # to share the same naming convention as browser uploads.
            try:
                rename_for_job(
                    ref.local_path,
                    queued.job_id,
                    ref.file_name,
                    target_dir=self._upload_dir,
                )
            except OSError as exc:
                # File-system gap (disk full, permission). Mark the row
                # failed so the dashboard reflects it; the sibling jobs
                # keep running.
                logger.exception(
                    "queue_drive_folder_upload: rename failed for job %s (file %s)",
                    queued.job_id, ref.file_name,
                )
                self._mark_failed(
                    queued.job_id,
                    f"failed to stage Drive file on disk: {exc}",
                    org_id=org_id,
                )
                continue

            children.append(
                BatchChild(
                    job_id=queued.job_id,
                    file_name=ref.file_name,
                    parent_subfolder=ref.parent_subfolder,
                )
            )

        if not children:
            # Every ref hit an insert error — surface the first one so
            # the router returns a meaningful detail.
            if first_error is not None:
                raise UploadServiceError(
                    f"all {len(refs)} Drive folder rows failed to queue: {first_error}"
                ) from first_error
            # Defensive: refs was non-empty (iter_drive_folder_videos
            # raises otherwise) so we shouldn't reach here. Surface a
            # loud signal if we ever do.
            raise UploadServiceError(
                "Drive folder fanout produced no queued jobs (unreachable branch)"
            )

        return BatchQueued(batch_id=batch_id, children=children, skipped=skipped)

    def _drop_already_published(
        self, org_id: UUID, product_code: str, refs: list[gdrive_service.DriveFolderVideoRef],
    ) -> tuple[list[gdrive_service.DriveFolderVideoRef], list[SkippedFile]]:
        """Split ``refs`` into (to queue, skipped): a ref is skipped when an upload_jobs row of this org + product
        code is PUBLISHED with the same ``source_file_id`` AND the same ``file_size_bytes``. The skipped file's
        local copy is cleaned up (it will never be uploaded)."""
        ids = sorted({r.drive_file_id for r in refs if r.drive_file_id})
        unknown = sum(1 for r in refs if not r.drive_file_id)
        if unknown:
            logger.warning("queue_drive_folder_upload: %d file(s) have no Drive id -- they cannot be recognised as "
                           "already published and are uploaded", unknown)
        if not ids:
            return refs, []
        rows = (
            self._user.schema(_SCHEMA).table(_TABLE)
            .select("id,source_file_id,file_size_bytes,youtube_video_id,target_format,status")
            .eq("org_id", str(org_id)).eq("product_code", product_code)
            .in_("status", sorted(PUBLISHED_STATUSES)).in_("source_file_id", ids)
            .execute().data or []
        )
        published: dict[tuple[str, int | None], dict[str, Any]] = {}
        for row in rows:
            size = row.get("file_size_bytes")
            published.setdefault((str(row["source_file_id"]), int(size) if size is not None else None), row)
        keep: list[gdrive_service.DriveFolderVideoRef] = []
        skipped: list[SkippedFile] = []
        for ref in refs:
            hit = published.get((ref.drive_file_id, ref.file_size_bytes)) if ref.drive_file_id else None
            if hit is None:
                keep.append(ref)
                continue
            gdrive_service.cleanup(ref.local_path)
            skipped.append(SkippedFile(
                file_name=ref.file_name, drive_file_id=str(ref.drive_file_id), upload_job_id=str(hit["id"]),
                youtube_video_id=hit.get("youtube_video_id"), target_format=hit.get("target_format"),
            ))
        return keep, skipped

    # ─── Run (background; uses service-role client) ────────────────────
    def run_upload_job(self, *, job_id: UUID) -> None:
        """Background-task entry point. Owns the full pipeline for a job.

        Errors are CAPTURED into the job row, not raised — the request
        already returned 202 by the time this runs, so an uncaught
        exception would only land in the worker log and the user would
        see "uploading..." forever.

        Queue: every entry point flows through this method. When a Redis
        client was injected at construction, the job acquires a slot in
        the global :class:`UploadQueue` before doing any Drive/YT work —
        so browser uploads, dashboard retries, and WhatsApp triggers
        share the same FIFO + bounded-parallel budget without any per-call-
        site plumbing. When the client is None (legacy / test paths),
        queueing is bypassed cleanly.
        """
        job = self._fetch_job(job_id)
        if job is None:
            logger.error("run_upload_job: job_id=%s not found", job_id)
            return
        if job.get("status") in PUBLISHED_STATUSES:
            # Never upload a published file again (a re-delivered trigger / a retry of the wrong row).
            logger.warning("run_upload_job: job %s is already %s -- not uploading again", job_id, job.get("status"))
            return

        tracker = self._tracker(job_id, job)
        # This process owns the row from now on (the recovery sweeper's liveness signal).
        self._update_row(job_id, worker_instance=instance_id())
        if tracker.stage != prog.NA_FILA:
            # A retried / re-run job starts over in the queue (`falhou -> na_fila` is an event too).
            tracker.set_stage(prog.NA_FILA, dados={"motivo": "reexecucao"})

        try:
            queue_token = self._acquire_queue_slot(job_id, tracker)
        except QueueWaitTimeout as exc:
            self._release_queue_slot(True, job_id)
            self._mark_failed(
                job_id,
                MSG_FILA_ESGOTADA.format(minutos=int(exc.waited_s // 60), posicao=exc.position),
                tracker,
            )
            return

        heartbeat = (
            LeaseHeartbeat(
                UploadQueue(self._redis_client),
                str(job_id),
                last_activity=tracker.last_activity,
                on_beat=lambda: beat_instance(self._redis_client),
            )
            if queue_token
            else None
        )
        try:
            if heartbeat is not None:
                heartbeat.__enter__()
            self._do_upload_pipeline(job_id, job, tracker)
        except Exception as exc:
            # The background worker has no other error surface: a crash anywhere in the pipeline fails the row
            # honestly instead of leaving it `processing` forever.
            logger.exception("run_upload_job: pipeline crashed for job_id=%s", job_id)
            self._mark_failed(job_id, f"Falha inesperada no envio: {type(exc).__name__}: {exc}", tracker)
        finally:
            if heartbeat is not None:
                heartbeat.__exit__(None, None, None)
            self._release_queue_slot(queue_token, job_id)

    def fail_interrupted_job(self, *, job_id: UUID) -> bool:
        """Fail an in-flight row whose process died (restart): "interrompido por reinício", stage ``falhou``, queue
        entry dropped. Compare-and-set on status + owner -- a row a live process just took is left alone."""
        from app.modules.youtube.services.upload_recovery import fail_dead_job

        response = (
            self._admin.schema(_SCHEMA).table(_TABLE)
            .select("id,org_id,status,stage,worker_instance").eq("id", str(job_id)).limit(1).execute()
        )
        row = (response.data or [None])[0]
        if row is None or row.get("status") in TERMINAL_STATUSES:
            return False
        return fail_dead_job(
            self._admin, self._redis_client, self._stage_log(), row,
            now_iso=lambda: datetime.now(timezone.utc).isoformat(),
        )

    def _queue_max_wait(self) -> float:
        if self._max_queue_wait_seconds is not None:
            return float(self._max_queue_wait_seconds)
        from app.config import settings
        from app.modules.youtube.services.upload_queue import DEFAULT_MAX_WAIT_SECONDS

        return float(getattr(settings, "upload_queue_max_wait_seconds", DEFAULT_MAX_WAIT_SECONDS))

    def _live_job_ids(self, job_ids: list[str]) -> set[str]:
        """The queue's ghost check: of ``job_ids``, those whose `upload_jobs` row exists and is NOT terminal."""
        if not job_ids:
            return set()
        response = (
            self._admin
            .schema(_SCHEMA)
            .table(_TABLE)
            .select("id,status")
            .in_("id", list(job_ids))
            .execute()
        )
        return {str(r["id"]) for r in (response.data or []) if r.get("status") not in TERMINAL_STATUSES}

    def _acquire_queue_slot(self, job_id: UUID, tracker: prog.ProgressTracker | None = None) -> bool:
        """Enqueue + block (bounded) until the job is within the run band.

        Returns True when the queue is enabled (release should fire), False when the Redis client is None or
        Redis failed (the upload proceeds without the queue -- logged). Raises :class:`QueueWaitTimeout` when the
        wait hit its bound (the caller fails the job honestly). Every tick renews this job's lease and prunes
        dead entries (lease expired / row terminal or missing) -- the sync wait used to prune nothing.
        """
        if self._redis_client is None:
            return False
        from app.config import settings

        queue = UploadQueue(self._redis_client)
        max_concurrent = max(1, getattr(settings, "upload_max_concurrent", 1))
        job_key = str(job_id)
        sleep = self._queue_sleep or time.sleep

        def on_poll(pos: int) -> None:
            if tracker is not None:
                tracker.queue_waiting(pos)

        for attempt in (1, 2):
            try:
                queue.enqueue(job_key)
                beat_instance(self._redis_client)
            except Exception:
                logger.exception("upload_queue.enqueue failed for job %s -- proceeding without queue", job_id)
                return False
            try:
                # Blocking wait -- we run inside asyncio.to_thread / a BackgroundTasks worker thread.
                queue.wait_for_turn_blocking(
                    job_key,
                    max_concurrent=max_concurrent,
                    max_wait_seconds=self._queue_max_wait(),
                    is_live_job=self._live_job_ids,
                    on_poll=on_poll,
                    sleep=sleep,
                )
                return True
            except QueueWaitTimeout:
                raise
            except QueueError:
                # Our own entry vanished (its lease lapsed while this thread was starved). Re-join at the back once.
                logger.warning("upload_queue: entry of job %s vanished while waiting (attempt %d)", job_id, attempt)
                continue
            except Exception:
                logger.exception("upload_queue wait failed for job %s -- proceeding without wait", job_id)
                return True
        return True

    def _release_queue_slot(self, was_acquired: bool, job_id: UUID) -> None:
        """Release the queue slot. Safe to call when acquisition failed."""
        if not was_acquired or self._redis_client is None:
            return
        try:
            from app.modules.youtube.services.upload_queue import UploadQueue

            UploadQueue(self._redis_client).release(str(job_id))
        except Exception:
            logger.exception("upload_queue.release failed for job %s", job_id)

    def _do_upload_pipeline(
        self, job_id: UUID, job: dict[str, Any], tracker: prog.ProgressTracker | None = None
    ) -> None:
        """Inner pipeline -- runs AFTER the queue slot is acquired.

        Every stage change goes through ``tracker`` (a transition-log event + the progress row); byte progress of
        the Drive download and the YouTube resumable upload feeds the bar + ETA (throttled writes).
        """
        if tracker is None:
            tracker = self._tracker(job_id, job)
        try:
            local_path = self._materialise_source(job, tracker)
        except gdrive_service.GoogleDriveError as exc:
            self._mark_failed(job_id, f"Drive download failed: {exc}", tracker)
            return

        # youtube-drive-folder-fanout Phase 4 — classify + stamp
        # target_format AFTER the file is on disk. Skipped on retries
        # where the row already carries a value (idempotent).
        if not job.get("target_format"):
            tracker.set_stage(prog.CLASSIFICANDO)
        target_format = self._classify_and_stamp_target_format(
            job_id=job_id,
            local_path=local_path,
            existing=job.get("target_format"),
        )

        # Shorts-aware description: when YT auto-detects vertical+≤3min
        # as a Short on its side, the `#Shorts` tag in the description
        # is a documented ranking signal. Idempotent — never duplicates
        # the tag if it's already present.
        description = self._shorts_aware_description(
            description=job.get("description") or "",
            target_format=target_format,
        )

        try:
            size = local_path.stat().st_size
        except OSError:
            size = None
        try:
            tracker.set_stage(
                prog.ENVIANDO,
                bytes_total=size,
                extra={"status": "uploading", "updated_at": datetime.now(timezone.utc).isoformat()},
            )
            video_id = self._youtube.upload_video(
                org_id=UUID(job["org_id"]),
                file_path=str(local_path),
                title=job["title"],
                description=description,
                tags=job.get("tags") or [],
                privacy_status=job.get("privacy_status") or "private",
                category_id=job.get("category_id") or "22",
                on_progress=tracker.bytes_progress,
            )
            tracker.flush()
        except YouTubeNotConnected as exc:
            # NO cleanup on failure — keep the file on disk so the
            # dashboard retry button can re-run the upload without
            # re-downloading from Drive. The download cache TTL +
            # cleanup_orphans sweep eventually reclaim orphaned files.
            self._mark_failed(
                job_id,
                f"YouTube not connected for this org: {exc}. "
                "Reconnect via Settings → YouTube before retrying.",
                tracker,
            )
            return
        except YouTubeServiceError as exc:
            self._mark_failed(job_id, f"YouTube upload failed: {exc}", tracker)
            return
        except Exception as exc:
            # Catch-all because the background worker has no other error
            # surface — let the user SEE the failure on the job row.
            logger.exception("upload_video raised unexpected error for job_id=%s", job_id)
            self._mark_failed(job_id, f"Unexpected upload failure: {exc}", tracker)
            return

        # The bytes are on YouTube: from here on, every failure path keeps the video id on the row.
        tracker.set_stage(
            prog.FINALIZANDO,
            extra={
                "status": "processing",
                "youtube_video_id": video_id,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
        )

        # Thumbnail upload (S4-2) — best-effort. The video stays up even
        # if the thumbnail fails; YT picks a frame from the video as the
        # default. Done BEFORE the processing wait so the thumbnail is
        # ready by the time the operator clicks the URL.
        thumbnail_url = job.get("thumbnail_url")
        if thumbnail_url:
            self._upload_thumbnail_best_effort(
                org_id=UUID(job["org_id"]),
                video_id=video_id,
                thumbnail_url=thumbnail_url,
            )

        # YT-side processing: poll until playable, bounded by YT_PROCESSING_TIMEOUT_S.
        try:
            self._wait_for_yt_processing(
                job_id=job_id, org_id=UUID(job["org_id"]), video_id=video_id, tracker=tracker
            )
        except YouTubeServiceError as exc:
            self._mark_failed(job_id, str(exc), tracker)
            return

        # Success path — mark published + cleanup the local file. The
        # cleanup runs HERE (not in a finally) so failure paths keep the
        # file for retry.
        tracker.set_stage(
            prog.PUBLICADO,
            dados={"youtube_video_id": video_id},
            extra={
                "status": "published",
                "youtube_video_id": video_id,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        try:
            gdrive_service.cleanup(local_path)
        except Exception:
            logger.exception(
                "post-upload cleanup failed for job_id=%s path=%s",
                job_id,
                local_path,
            )

        # ─── Phase 4: notification dispatch ────────────────────────────
        # Stays at 'published' when notify_recipients[] is empty or every send failed; 'notified' when ≥1 succeeded.
        notify_ids = job.get("notify_recipients") or []
        if self._notification_service and notify_ids:
            self._dispatch_notifications(job_id)

    def _dispatch_notifications(self, job_id: UUID) -> None:
        """Run the notification dispatcher, catch all exceptions, flip
        to status='notified' when at least one recipient succeeded.

        Errors here MUST NOT undo the publish — the upload itself is
        already final. The notification_log captures per-recipient
        failures for the dashboard's "delivery health" panel."""
        if self._notification_service is None:
            return
        try:
            # ``notify_upload`` is async; ``run_upload_job`` is sync (BackgroundTasks
            # runs sync functions in a worker thread, where no event loop is
            # already running — so ``asyncio.run`` is safe). If the worker
            # ever moves to async-native, this becomes ``await``.
            outcome = asyncio.run(
                self._notification_service.notify_upload(job_id=job_id)
            )
        except Exception:
            logger.exception(
                "notification dispatch failed for job_id=%s — "
                "upload stays at status='published'",
                job_id,
            )
            return

        if outcome.succeeded > 0:
            self._update_status(job_id, status="notified")

    # ─── Read endpoints (RLS-bounded via user_supabase) ────────────────
    def get_job(self, *, job_id: UUID, org_id: UUID) -> dict[str, Any] | None:
        """Fetch a single job by id. RLS ensures the caller can only see
        jobs in their own org; the explicit ``org_id`` filter is belt-
        and-braces so a misconfigured RLS policy doesn't leak."""
        response = (
            self._user
            .schema(_SCHEMA)
            .table(_TABLE)
            .select("*")
            .eq("id", str(job_id))
            .eq("org_id", str(org_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            return None
        return response.data[0]

    def list_history(
        self,
        *,
        org_id: UUID,
        limit: int = 25,
    ) -> list[dict[str, Any]]:
        """Most-recent-first job list for the Upload page's history table."""
        response = (
            self._user
            .schema(_SCHEMA)
            .table(_TABLE)
            .select("*")
            .eq("org_id", str(org_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return list(response.data or [])

    def get_batch_status(
        self, *, org_id: UUID, batch_id: UUID
    ) -> dict[str, Any] | None:
        """Aggregate state of one Drive-folder fan-out batch.

        Returns ``None`` when no rows match (404 → caller's
        responsibility). RLS-bounded via the user client; an explicit
        ``org_id`` filter belt-and-braces against policy misconfig.

        Returns:
            ``{ "batch_id": UUID, "total": N, "counts": {<status>: <n>},
                "jobs": [<row>] }`` — counts always include every
                status key with a default of 0 so the UI can render a
                uniform table.
        """
        response = (
            self._user
            .schema(_SCHEMA)
            .table(_TABLE)
            .select("*")
            .eq("org_id", str(org_id))
            .eq("batch_id", str(batch_id))
            .order("created_at", desc=False)
            .execute()
        )
        rows = list(response.data or [])
        if not rows:
            return None

        counts: dict[str, int] = {
            "queued": 0,
            "downloading": 0,
            "uploading": 0,
            "processing": 0,
            "published": 0,
            "notified": 0,
            "failed": 0,
        }
        for row in rows:
            st = row.get("status")
            if st in counts:
                counts[st] += 1

        return {
            "batch_id": batch_id,
            "total": len(rows),
            "counts": counts,
            "jobs": rows,
        }

    # ─── Internals (admin-client paths) ────────────────────────────────
    def _fetch_job(self, job_id: UUID) -> dict[str, Any] | None:
        """Service-role fetch — no org filter because the background task
        already trusts the job_id; row-existence is the only check."""
        response = (
            self._admin
            .schema(_SCHEMA)
            .table(_TABLE)
            .select("*")
            .eq("id", str(job_id))
            .limit(1)
            .execute()
        )
        if not response.data:
            return None
        return response.data[0]

    def _refetch_drive_file(
        self, job: dict[str, Any], local_path: Path, tracker: prog.ProgressTracker | None
    ) -> Path:
        """A Drive-folder child whose staged copy is gone (the container tmp was wiped by a restart/deploy):
        download THAT file again by its Drive id and stage it at the canonical path (a later retry reuses it)."""
        file_id = job["source_file_id"]
        logger.warning("upload: staged file of job %s is gone -- re-downloading Drive file %s", job["id"], file_id)
        if tracker is not None:
            tracker.set_stage(
                prog.BAIXANDO,
                dados={"motivo": "arquivo_local_ausente"},
                extra={"status": "downloading", "updated_at": datetime.now(timezone.utc).isoformat()},
            )
        result = self._drive_download(
            drive_url=f"https://drive.google.com/file/d/{file_id}/view",
            target_dir=self._upload_dir / "drive" / str(job["id"]),
            on_progress=tracker.bytes_progress if tracker is not None else None,
        )
        if tracker is not None:
            tracker.flush()
        try:
            return rename_for_job(
                result.local_path, UUID(str(job["id"])), job["file_name"], target_dir=self._upload_dir
            )
        except OSError:
            logger.exception("upload: could not stage the re-downloaded file of job %s -- using it in place", job["id"])
            return result.local_path

    def _materialise_source(
        self, job: dict[str, Any], tracker: prog.ProgressTracker | None = None
    ) -> Path:
        """Return a local file path that ``upload_video`` can read.

        Browser uploads already live at ``upload_dir/<job_id>__<file_name>``;
        Drive uploads need a download + status='downloading' transition
        for the UI's progress bar.

        Phase 5: folder URLs route through ``pick_youtube_video`` which
        downloads all files, classifies them (YT vs REELS), picks the
        YouTube-format one, and cleans up the rest."""
        if job["source_type"] in STAGED_SOURCE_TYPES:
            local_path = self._upload_dir / f"{job['id']}__{job['file_name']}"
            if local_path.exists():
                return local_path
            if job["source_type"] == SOURCE_DRIVE_FOLDER_FILE and job.get("source_file_id"):
                return self._refetch_drive_file(job, local_path, tracker)
            raise gdrive_service.GoogleDriveError(
                f"browser-uploaded file missing: {local_path}. "
                "It may have been cleaned up before the worker ran."
            )

        # gdrive — single file or folder
        source_url = job["source_url"]
        if tracker is not None:
            tracker.set_stage(
                prog.BAIXANDO,
                extra={"status": "downloading", "updated_at": datetime.now(timezone.utc).isoformat()},
            )
        else:
            self._update_status(UUID(job["id"]), status="downloading", progress_percent=5)

        if gdrive_service.is_folder_url(source_url):
            # Folder path: download all files, classify, pick YT
            folder_result = gdrive_service.pick_youtube_video(
                folder_url=source_url,
                target_dir=self._upload_dir / "drive" / str(job["id"]),
            )
            self._update_row(
                UUID(job["id"]),
                file_name=folder_result.file_name,
                file_size_bytes=folder_result.file_size_bytes,
            )
            return folder_result.local_path
        else:
            # Single file path
            result = self._drive_download(
                drive_url=source_url,
                target_dir=self._upload_dir / "drive",
                on_progress=tracker.bytes_progress if tracker is not None else None,
            )
            if tracker is not None:
                tracker.flush()
            self._update_row(
                UUID(job["id"]),
                file_name=result.file_name,
                file_size_bytes=result.file_size_bytes,
            )
            return result.local_path

    def _update_status(
        self,
        job_id: UUID,
        *,
        status: str,
        progress_percent: int | None = None,
        youtube_video_id: str | None = None,
    ) -> None:
        update: dict[str, Any] = {
            "status": status,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        if progress_percent is not None:
            update["progress_percent"] = progress_percent
        if youtube_video_id is not None:
            update["youtube_video_id"] = youtube_video_id
        self._update_row(job_id, **update)

    def _update_row(self, job_id: UUID, **fields: Any) -> None:
        try:
            (
                self._admin
                .schema(_SCHEMA)
                .table(_TABLE)
                .update(fields)
                .eq("id", str(job_id))
                .execute()
            )
        except Exception:
            # The worker has no caller to surface this to. Log loudly and
            # keep going — a missed status update is degraded UX, not a
            # data-loss event.
            logger.exception("upload_jobs update failed for job_id=%s", job_id)

    def _upload_thumbnail_best_effort(
        self,
        *,
        org_id: UUID,
        video_id: str,
        thumbnail_url: str,
    ) -> None:
        """Download the thumbnail URL + push to YT. Logs + swallows
        every failure mode so a thumbnail issue never fails the video.

        Size cap is enforced loosely (YT-side limit is 2MB). Anything
        beyond 5MB is rejected upfront to avoid a slow + futile upload.
        """
        try:
            import httpx

            with httpx.Client(timeout=20.0, follow_redirects=True) as client:
                response = client.get(thumbnail_url)
                response.raise_for_status()
                content = response.content
                content_type = response.headers.get(
                    "content-type", "image/jpeg"
                ).split(";")[0].strip()
        except Exception:
            logger.warning(
                "thumbnail download failed for %s — leaving YT default. video_id=%s",
                thumbnail_url, video_id,
            )
            return

        if len(content) > 5 * 1024 * 1024:
            logger.warning(
                "thumbnail %s is %.1fMB — exceeds 5MB sanity cap; skipping.",
                thumbnail_url, len(content) / (1024 * 1024),
            )
            return

        try:
            self._youtube.set_thumbnail(
                org_id=org_id,
                video_id=video_id,
                image_bytes=content,
                mime_type=content_type if "image/" in content_type else "image/jpeg",
            )
            logger.info(
                "thumbnail uploaded for video_id=%s (%d bytes)", video_id, len(content)
            )
        except YouTubeServiceError as exc:
            logger.warning(
                "thumbnail set failed for video_id=%s: %s. "
                "Video stays up with default thumbnail.",
                video_id, exc,
            )

    def _wait_for_yt_processing(
        self,
        *,
        job_id: UUID,
        org_id: UUID,
        video_id: str,
        tracker: prog.ProgressTracker | None = None,
    ) -> None:
        """Poll YT's processingDetails until the video is playable.

        Raises :class:`YouTubeServiceError` when YouTube reports the video failed / was rejected (the caller
        fails the job). ``tracker.touch()`` on every poll keeps the row's sign of life fresh.

        Polls every ``YT_PROCESSING_POLL_S`` seconds, up to
        ``YT_PROCESSING_TIMEOUT_S`` total. Each poll costs 1 quota unit
        — the timeout cap keeps it bounded (max ~20 calls for a 10-min
        timeout).

        Terminal "ready" state: ``upload_status == "processed"`` AND
        ``processing_status == "succeeded"``. Either ``failed`` /
        ``rejected`` / ``terminated`` makes us mark the job failed
        instead of published.

        On timeout: we don't fail the job — the video is uploaded, it
        just may still be transcoding. The completion message goes out
        with a small note. Better than blocking the pipeline forever.
        """
        import time as _time

        deadline = _time.time() + YT_PROCESSING_TIMEOUT_S
        last_log = 0.0
        # poll-budget: 30s (YT_PROCESSING_POLL_S) for at most 10 min (YT_PROCESSING_TIMEOUT_S) per upload; 1 calls/tick (YouTube videos.list, not Supabase); worst 2880/day only if an upload were always processing (20 ticks per upload); idle=fixed
        while _time.time() < deadline:
            try:
                state = self._youtube.get_processing_status(
                    org_id=org_id, video_id=video_id
                )
            except YouTubeServiceError as exc:
                logger.warning(
                    "yt-processing-poll: get_processing_status failed for %s: %s. "
                    "Treating as ready and continuing.",
                    video_id, exc,
                )
                return

            up = state.get("upload_status")
            proc = state.get("processing_status")

            if up == "processed" and proc == "succeeded":
                logger.info(
                    "yt-processing: video_id=%s is ready (upload=%s, proc=%s)",
                    video_id, up, proc,
                )
                return

            if up in {"failed", "rejected", "deleted"} or proc == "failed" or proc == "terminated":
                msg = f"YouTube processing failed: upload_status={up} processing_status={proc}"
                logger.error("yt-processing: %s (video_id=%s)", msg, video_id)
                raise YouTubeServiceError(msg)

            if tracker is not None:
                tracker.touch()

            # Periodic visibility log (every ~60s) so the operator can
            # see we're still polling, without spamming.
            now = _time.time()
            if now - last_log > 60:
                logger.info(
                    "yt-processing: still waiting (video_id=%s, upload=%s, proc=%s)",
                    video_id, up, proc,
                )
                last_log = now

            _time.sleep(YT_PROCESSING_POLL_S)

        logger.warning(
            "yt-processing: timeout after %ds (video_id=%s) — proceeding to publish.",
            YT_PROCESSING_TIMEOUT_S, video_id,
        )

    # ─── youtube-drive-folder-fanout Phase 4 helpers ───────────────────
    @staticmethod
    def _shorts_aware_description(*, description: str, target_format: str | None) -> str:
        """Append ``#Shorts`` to vertical-video descriptions, idempotently.

        YouTube auto-promotes vertical + ≤3-min uploads as Shorts on
        their side; the ``#Shorts`` description tag is the documented
        ranking signal that helps the algorithm pick them up faster.
        For horizontal / unknown / pre-existing-tag descriptions the
        function is a pass-through."""
        if target_format != "shorts":
            return description
        if "#Shorts" in description or "#shorts" in description:
            return description
        if description:
            return f"{description}\n\n#Shorts"
        return "#Shorts"

    def _classify_and_stamp_target_format(
        self,
        *,
        job_id: UUID,
        local_path: Path,
        existing: str | None,
    ) -> str:
        """Classify the on-disk video + stamp ``target_format`` on the row.

        Idempotent: if the row already carries a non-NULL value (retry
        path, or batch-fanout with a pre-stamped row), returns it
        without re-classifying. Maps ``gdrive_service.classify_video_format``'s
        ``"reels"`` → ``"shorts"`` (the DB CHECK constraint values are
        ``youtube`` / ``shorts`` / ``unknown``).

        Best-effort: ANY classification failure stamps ``"unknown"``
        rather than failing the upload — a misclassified Shorts goes
        through as long-form (still uploads, just doesn't get the
        Shorts ranking nudge) which is far less bad than aborting.
        """
        if existing:
            return existing

        try:
            raw = self._classifier(local_path)
        except Exception:
            logger.exception(
                "classify_video_format raised for job %s (path=%s) — stamping 'unknown'",
                job_id, local_path,
            )
            raw = "unknown"

        target = "shorts" if raw == "reels" else raw
        if target not in ("youtube", "shorts", "unknown"):
            # Defensive — keeps the DB CHECK happy if classify ever
            # returns a new value we didn't expect.
            target = "unknown"

        self._update_row(job_id, target_format=target)
        return target

    def _mark_failed(
        self,
        job_id: UUID,
        error_message: str,
        tracker: prog.ProgressTracker | None = None,
        *,
        org_id: Any = None,
        de_stage: str = prog.NA_FILA,
    ) -> None:
        """status ``failed`` + the reason, and the stage ``-> falhou`` event (through ``tracker`` when the job ran,
        else straight through the transition log from ``de_stage``)."""
        row = {
            "status": "failed",
            "error_message": error_message,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "eta_seconds": None,
        }
        if tracker is not None:
            tracker.set_stage(prog.FALHOU, dados={"erro": error_message[:200]}, extra=row)
            return
        self._update_row(job_id, **row)
        if org_id is not None:
            prog.transition_stage(self._stage_log(), org_id=org_id, job_id=job_id, de=de_stage, para=prog.FALHOU,
                                  dados={"erro": error_message[:200]})

    # ─── Retry surface (dashboard "🔄 Tentar de novo" button) ───────────
    def retry_failed_job(
        self, *, job_id: UUID, org_id: UUID
    ) -> dict[str, Any]:
        """Re-queue a previously-failed job so ``run_upload_job`` can run again.

        Validates:
          - Job exists (else 404 at router layer).
          - Caller's org matches the job's org (RLS + explicit check).
          - Job is currently in ``failed`` state (else 409).

        Side-effects:
          - status → ``queued`` (the existing transition that
            ``run_upload_job`` reads from).
          - ``error_message`` → cleared.
          - ``progress_percent`` → 0 (so the dashboard's progress bar
            resets cleanly).

        Returns the updated row. The router kicks ``run_upload_job`` via
        ``BackgroundTasks`` so this method itself stays synchronous +
        side-effect-only.

        Note: this does NOT re-validate that the Drive folder (for
        gdrive-sourced jobs) is still accessible. If the source vanished
        between failure + retry, ``run_upload_job`` will re-fail with a
        Drive error and the loop terminates naturally — no infinite
        retry, no data loss.
        """
        row = self.get_job(job_id=job_id, org_id=org_id)
        if row is None:
            raise UploadServiceError(f"job {job_id} not found")
        if row.get("status") != "failed":
            raise UploadServiceError(
                f"job {job_id} is in status={row.get('status')!r}; "
                "retry only works on failed jobs."
            )

        # Drop any stale queue entry so the retry joins fresh at the BACK
        # of the queue (fairness) — not the position the prior attempt
        # held when it failed. Safe-when-absent; idempotent.
        if self._redis_client is not None:
            try:
                from app.modules.youtube.services.upload_queue import UploadQueue

                UploadQueue(self._redis_client).release(str(job_id))
            except Exception:
                logger.exception(
                    "retry_failed_job: stale queue release failed for %s",
                    job_id,
                )

        self._update_row(
            job_id,
            status="queued",
            error_message=None,
            progress_percent=0,
            stage_bytes_done=None,
            stage_bytes_total=None,
            throughput_bps=None,
            eta_seconds=None,
            queue_position=None,
            progress_at=datetime.now(timezone.utc).isoformat(),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
        prog.transition_stage(
            self._stage_log(), org_id=org_id, job_id=job_id, de=row.get("stage") or prog.FALHOU,
            para=prog.NA_FILA, dados={"motivo": "retry"},
        )
        refreshed = self.get_job(job_id=job_id, org_id=org_id)
        return refreshed or row


# ─── Browser-upload helpers (used by the router) ───────────────────────
@contextmanager
def stage_browser_upload(
    *,
    upload_dir: Path,
    file_name: str,
    upload_stream,
) -> Iterator[Path]:
    """Stream the multipart body to a sentinel path the router can pass
    into queue_browser_upload.

    Sentinel naming: ``<random>__<filename>`` until the job_id exists,
    then renamed to ``<job_id>__<filename>`` so the worker can locate it.
    Yielding context-managed for use in routers; the file is NOT auto-
    deleted (the worker owns that)."""
    import uuid as _uuid

    upload_dir.mkdir(parents=True, exist_ok=True)
    sentinel = upload_dir / f"staging-{_uuid.uuid4().hex}__{file_name}"
    try:
        with open(sentinel, "wb") as fh:
            shutil.copyfileobj(upload_stream, fh)
        yield sentinel
    except Exception:
        # If the router fails to queue the job, we leave nothing behind.
        gdrive_service.cleanup(sentinel)
        raise


def rename_for_job(
    staging_path: Path,
    job_id: UUID,
    file_name: str,
    *,
    target_dir: Path | None = None,
) -> Path:
    """Move a staged upload to the canonical job-id-prefixed path.

    ``target_dir`` defaults to ``staging_path.parent`` (rename in place —
    the right default for browser uploads which are staged in
    ``upload_dir`` already). The multi-candidate Drive flow stages files
    in a subdirectory (``upload_dir/<folder_name>``) and MUST pass
    ``target_dir=upload_dir`` explicitly — ``_materialise_source`` looks
    for browser-source files at ``upload_dir / <job_id>__<file_name>``,
    not at the staging subdir, so an in-place rename leaves the worker
    unable to find the file.
    """
    base = target_dir or staging_path.parent
    base.mkdir(parents=True, exist_ok=True)
    final = base / f"{job_id}__{file_name}"
    staging_path.rename(final)
    return final


def _filename_from_drive_url(url: str) -> str:
    """Provisional filename for the queued row before download starts.

    Real filename gets backfilled by ``_materialise_source`` once the
    Content-Disposition header is parsed; this placeholder is only ever
    visible if the job stays queued (e.g. background worker crashed)."""
    return "drive-pending.mp4"
