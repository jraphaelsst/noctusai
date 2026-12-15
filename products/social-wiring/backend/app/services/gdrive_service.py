"""Google Drive download — link → local file path.

The upload pipeline calls :func:`download_from_drive` with a Drive URL
and gets back a local file path that ``youtube_service.upload_video``
consumes. Two download paths exist because Drive's behavior differs by
file size + sharing config:

1. **Public + small (<100MB)** — direct download via httpx with the
   ``uc?export=download&id={id}`` URL. Fast, no extra dependency.
2. **Large + virus-warning intercept** — Drive injects a confirmation
   page when downloading anything that triggers its scan. ``gdown``
   follows that flow transparently; we fall back to it on any non-binary
   response from the direct path.

Files land under ``tmp/uploads/``; callers are responsible for unlinking
once the YouTube upload completes (or fails). The pipeline does that
cleanup in a try/finally to avoid disk leaks across days of use.
"""
from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable
from urllib.parse import parse_qs, urlparse

import httpx

from noctusai_lib.integrations.media import MediaProbeError, probe_video

logger = logging.getLogger(__name__)

# YouTube's per-file upload ceiling is 256 GB but a more practical cap
# protects the host disk + bandwidth budget. 8 GB covers any reasonable
# vlog / tutorial / talk; bigger files can be uploaded directly via
# YouTube Studio.
DEFAULT_MAX_BYTES: int = 8 * 1024 * 1024 * 1024  # 8 GB

# Accepted YouTube container formats. Drive may serve files as
# ``application/octet-stream`` (no content sniff at upload time), so an
# unknown content-type is allowed past validation but the file extension
# is still checked against this set.
ACCEPTED_VIDEO_EXTENSIONS: set[str] = {
    ".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".mpeg", ".mpg", ".wmv",
}


class GoogleDriveError(Exception):
    """All Drive-side failures route through this — routers translate to
    HTTP 4xx/5xx based on whether the cause was caller (bad URL, oversize)
    or transport (network, server)."""


class InvalidDriveURL(GoogleDriveError):
    """URL doesn't match any of the recognised Drive-share URL shapes."""


class DriveFileTooLarge(GoogleDriveError):
    """File exceeds the configured per-upload byte ceiling."""


class UnsupportedVideoFormat(GoogleDriveError):
    """File extension isn't on the YouTube-accepted list."""


class DriveFolderCodeMismatch(GoogleDriveError):
    """The folder's video file names do not carry the property code the folder was posted for (e.g. "YT ONE11120.mp4"
    posted as ONE11066, or a video naming no code) -- nothing is uploaded. `codigos` = what was found (`conferir_codigo`)."""

    def __init__(self, esperado: str, codigos: list[str]) -> None:
        super().__init__(f"folder files carry {', '.join(codigos)}, expected {esperado}")
        self.esperado = esperado
        self.codigos = codigos


class DriveFolderEmpty(GoogleDriveError):
    """The folder was reachable but yielded no accepted video: gdown listed nothing (an empty folder looks the same
    as one that is not shared publicly) or nothing it listed is an accepted video. Typed so a caller can tell
    "no videos" apart from "the download itself broke" without matching message text."""


#: A Drive / Docs link inside free text (a WhatsApp message). The one scanner: `conversation_module` and the
#: Vídeos Prontos intake import it; `parse_folder_id` then decides whether the link is a folder.
DRIVE_URL_SCAN_PATTERN = re.compile(r"https?://(?:drive|docs)\.google\.com/[^\s]+", re.IGNORECASE)


@dataclass
class DownloadResult:
    """What :func:`download_from_drive` returns to the upload pipeline."""

    local_path: Path
    file_name: str
    file_size_bytes: int


# ─── URL parsing (pure, network-free) ──────────────────────────────────
_FILE_ID_PATTERNS: tuple[re.Pattern[str], ...] = (
    # /file/d/{id}/...   — the canonical share-link shape
    re.compile(r"/file/d/([a-zA-Z0-9_-]{20,})"),
    # /document/d/{id}/  — Docs export shape (we don't support but parse for clarity)
    re.compile(r"/document/d/([a-zA-Z0-9_-]{20,})"),
    # /open?id={id}      — older share shape
    # /uc?id={id}        — direct-download shape
    # Both handled by query-string parsing below.
)


def parse_file_id(url: str) -> str:
    """Extract the Drive file ID from any of the recognised URL shapes.

    Raises :class:`InvalidDriveURL` for unrecognised inputs — callers
    should validate the host BEFORE calling this (Pydantic schema does so).

    Pure function: no I/O. Tested in isolation."""
    if not url:
        raise InvalidDriveURL("empty URL")

    parsed = urlparse(url)
    # Path-based shapes first — they're the most specific.
    for pattern in _FILE_ID_PATTERNS:
        match = pattern.search(parsed.path)
        if match:
            return match.group(1)

    # Query-string fallback (?id={id} or &id={id}).
    qs = parse_qs(parsed.query)
    if "id" in qs and qs["id"]:
        candidate = qs["id"][0]
        if re.fullmatch(r"[a-zA-Z0-9_-]{20,}", candidate):
            return candidate

    raise InvalidDriveURL(
        f"could not extract file ID from URL: {url!r}. "
        "Expected a Drive share link like https://drive.google.com/file/d/<ID>/view."
    )


def validate_video_filename(name: str) -> None:
    """Reject filenames with unsupported extensions before download.

    Filename comes from Drive's content-disposition header (preferred) or
    the URL path as a fallback; either way it carries the original
    extension."""
    suffix = Path(name).suffix.lower()
    if not suffix:
        raise UnsupportedVideoFormat(
            f"file {name!r} has no extension; cannot determine format. "
            "Rename on Drive (e.g. .mp4) and retry."
        )
    if suffix not in ACCEPTED_VIDEO_EXTENSIONS:
        raise UnsupportedVideoFormat(
            f"file extension {suffix!r} is not a YouTube-accepted video "
            f"format. Accepted: {sorted(ACCEPTED_VIDEO_EXTENSIONS)}."
        )


# ─── Download (network I/O) ────────────────────────────────────────────
def _build_direct_download_url(file_id: str) -> str:
    return f"https://drive.google.com/uc?export=download&id={file_id}"


def _filename_from_response(response: httpx.Response, fallback: str) -> str:
    """Parse the ``Content-Disposition`` header for the attachment filename.

    Drive returns headers like ``Content-Disposition: attachment;
    filename="my video.mp4"`` — we honour that to keep the original
    extension. Falls back to ``fallback`` (typically the file_id) when
    the header is absent or malformed."""
    disposition = response.headers.get("content-disposition", "")
    match = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', disposition)
    if match:
        return match.group(1).strip()
    return fallback


def _is_html(response: httpx.Response) -> bool:
    """Drive returns HTML when the file triggers a virus-scan confirmation
    or requires login. Detecting it is the trigger for the gdown fallback."""
    ctype = response.headers.get("content-type", "").lower()
    return "text/html" in ctype


def download_from_drive(
    *,
    drive_url: str,
    target_dir: Path,
    max_bytes: int = DEFAULT_MAX_BYTES,
    httpx_client: httpx.Client | None = None,
    on_progress: Callable[[int, int | None], None] | None = None,
) -> DownloadResult:
    """Download a Drive file to ``target_dir``. Returns the local path +
    filename + size. ``on_progress(bytes_written, content_length_or_None)``
    fires per streamed chunk on the direct path (the gdown fallback has
    no byte callback -- the UI shows that stage as indeterminate).

    The ``httpx_client`` parameter is a test seam — production callers
    don't pass it and a fresh client is built per call (request-scoped,
    short-lived). Tests pass a client wired to a transport mock so no
    real network is touched."""
    file_id = parse_file_id(drive_url)
    target_dir.mkdir(parents=True, exist_ok=True)

    direct_url = _build_direct_download_url(file_id)
    owns_client = httpx_client is None
    client = httpx_client or httpx.Client(timeout=httpx.Timeout(60.0, read=300.0))

    try:
        with client.stream("GET", direct_url, follow_redirects=True) as response:
            response.raise_for_status()

            if _is_html(response):
                # Virus-scan / consent page — fall back to gdown which
                # handles the multi-hop confirmation flow.
                logger.info(
                    "drive direct download returned HTML for file_id=%s; "
                    "falling back to gdown",
                    file_id,
                )
                return _download_via_gdown(
                    file_id=file_id,
                    target_dir=target_dir,
                    max_bytes=max_bytes,
                )

            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > max_bytes:
                raise DriveFileTooLarge(
                    f"Drive file is {int(content_length):,} bytes; ceiling is "
                    f"{max_bytes:,} bytes. Trim or upload directly to YouTube Studio."
                )

            file_name = _filename_from_response(response, fallback=f"{file_id}.mp4")
            validate_video_filename(file_name)
            local_path = target_dir / file_name

            written = _stream_to_file(
                response.iter_bytes(),
                local_path,
                max_bytes,
                on_progress=on_progress,
                total=int(content_length) if content_length else None,
            )

            return DownloadResult(
                local_path=local_path,
                file_name=file_name,
                file_size_bytes=written,
            )
    except httpx.HTTPError as exc:
        raise GoogleDriveError(f"Drive download failed: {exc}") from exc
    finally:
        if owns_client:
            client.close()


def _stream_to_file(
    chunks: Iterable[bytes],
    path: Path,
    max_bytes: int,
    *,
    on_progress: Callable[[int, int | None], None] | None = None,
    total: int | None = None,
) -> int:
    """Write a byte stream to disk + enforce the size cap mid-stream.

    Streaming-with-cap is critical: a malicious / malformed Drive
    response could omit Content-Length but still send GBs. The mid-stream
    check unlinks the partial file rather than letting it consume disk."""
    written = 0
    with open(path, "wb") as fh:
        for chunk in chunks:
            if not chunk:
                continue
            fh.write(chunk)
            written += len(chunk)
            if on_progress is not None:
                try:
                    on_progress(written, total)
                except Exception:
                    logger.exception("drive download: progress callback failed (download continues)")
            if written > max_bytes:
                fh.close()
                path.unlink(missing_ok=True)
                raise DriveFileTooLarge(
                    f"Drive file exceeded {max_bytes:,}-byte ceiling mid-download "
                    f"(after {written:,} bytes). Aborted + cleaned up."
                )
    return written


def _download_via_gdown(
    *,
    file_id: str,
    target_dir: Path,
    max_bytes: int,
) -> DownloadResult:
    """Fallback path for files that need the consent-page hop.

    ``gdown`` is imported lazily so the test suite (which only exercises
    the direct path + URL parsing) doesn't need to install it for the
    happy-path tests to pass."""
    try:
        import gdown
    except ImportError as exc:
        raise GoogleDriveError(
            "Drive returned a consent page (large or shared file) but "
            "gdown isn't installed. `pip install gdown` and retry."
        ) from exc

    output_template = str(target_dir / f"{file_id}.tmp")
    try:
        result_path_str = gdown.download(
            id=file_id,
            output=output_template,
            quiet=True,
            fuzzy=True,
        )
    except Exception as exc:
        raise GoogleDriveError(f"gdown fallback failed: {exc}") from exc

    if not result_path_str:
        raise GoogleDriveError(
            f"gdown returned no path for file_id={file_id} — usually a "
            "permissions issue (not publicly shared)."
        )

    result_path = Path(result_path_str)
    if not result_path.exists():
        raise GoogleDriveError(
            f"gdown reported success but file not present at {result_path}."
        )

    size = result_path.stat().st_size
    if size > max_bytes:
        result_path.unlink(missing_ok=True)
        raise DriveFileTooLarge(
            f"gdown-downloaded file is {size:,} bytes; ceiling is "
            f"{max_bytes:,} bytes. Aborted + cleaned up."
        )

    file_name = result_path.name
    validate_video_filename(file_name)

    return DownloadResult(
        local_path=result_path,
        file_name=file_name,
        file_size_bytes=size,
    )


def cleanup(path: Path) -> None:
    """Best-effort unlink for the upload pipeline's finally block.

    Logs but never raises — a leaked tmp file is preferable to a 500 on
    the upload endpoint when the OS denies the unlink for some transient
    reason (file locked by AV scanner, etc.)."""
    try:
        if path.exists():
            os.unlink(path)
    except OSError as exc:
        logger.warning("failed to unlink upload tmp file %s: %s", path, exc)


# ─── Folder support (Phase 5) ─────────────────────────────────────────

_FOLDER_ID_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"/(?:drive/)?folders/([a-zA-Z0-9_-]{20,})"),
)


def is_folder_url(url: str) -> bool:
    """Return True if the URL looks like a Drive folder (vs single file)."""
    if not url:
        return False
    return "/folders/" in url


def parse_folder_id(url: str) -> str:
    """Extract the folder ID from a Drive folder URL.

    Raises :class:`InvalidDriveURL` if no folder ID is found."""
    if not url:
        raise InvalidDriveURL("empty URL")
    parsed = urlparse(url)
    for pattern in _FOLDER_ID_PATTERNS:
        match = pattern.search(parsed.path)
        if match:
            return match.group(1)
    raise InvalidDriveURL(
        f"could not extract folder ID from URL: {url!r}. "
        "Expected a Drive folder link like "
        "https://drive.google.com/drive/folders/<ID>"
    )


# ─── Video format classification ──────────────────────────────────────

# Filename convention patterns (case-insensitive substring match)
_YT_NAME_HINTS = {"yt", "youtube", "16x9", "landscape", "horizontal"}
_REELS_NAME_HINTS = {"reel", "reels", "9x16", "vertical", "portrait", "shorts"}


def classify_video_format(file_path: Path) -> str:
    """Classify a video file as ``"youtube"``, ``"reels"``, or ``"unknown"``.

    Priority:
    1. Filename/parent folder name convention (substring match)
    2. Aspect ratio via ffprobe (16:9+ → youtube, 9:16- → reels)
    3. "unknown" fallback
    """
    name_lower = file_path.name.lower()
    parent_lower = file_path.parent.name.lower()
    search_text = f"{name_lower} {parent_lower}"

    # Check filename/folder name conventions
    for hint in _YT_NAME_HINTS:
        if hint in search_text:
            logger.debug("classified %s as youtube (name hint: %s)", file_path.name, hint)
            return "youtube"
    for hint in _REELS_NAME_HINTS:
        if hint in search_text:
            logger.debug("classified %s as reels (name hint: %s)", file_path.name, hint)
            return "reels"

    # Fall back to aspect ratio via ffprobe
    ratio = _get_aspect_ratio(file_path)
    if ratio is not None:
        if ratio >= 1.5:
            logger.debug(
                "classified %s as youtube (aspect ratio: %.2f)", file_path.name, ratio
            )
            return "youtube"
        if ratio <= 0.75:
            logger.debug(
                "classified %s as reels (aspect ratio: %.2f)", file_path.name, ratio
            )
            return "reels"

    logger.debug("classified %s as unknown", file_path.name)
    return "unknown"


def _get_aspect_ratio(file_path: Path) -> float | None:
    """Display width:height ratio via the seed media helper (rotation-aware).

    Returns None ONLY when the file is not a readable video
    (``MediaProbeError``) — callers fall back to "unknown". A missing
    ffmpeg/ffprobe (``FfmpegNotInstalled``) is deliberately NOT caught: it
    used to degrade silently to "unknown" for every video.
    """
    try:
        probe = probe_video(file_path)
    except MediaProbeError as exc:
        logger.debug("video probe failed for %s: %s", file_path.name, exc)
        return None
    return probe.display_width / probe.display_height


# ─── Folder download + pick ───────────────────────────────────────────

def download_folder_contents(
    *,
    folder_url: str,
    target_dir: Path,
) -> list[Path]:
    """Download all files from a Drive folder to target_dir.

    Uses gdown.download_folder() which handles public/shared folders
    without needing a service account. Returns a list of local file paths.
    """
    try:
        import gdown
    except ImportError as exc:
        raise GoogleDriveError(
            "gdown isn't installed. `pip install gdown` and retry."
        ) from exc

    folder_id = parse_folder_id(folder_url)
    target_dir.mkdir(parents=True, exist_ok=True)

    try:
        downloaded = gdown.download_folder(
            id=folder_id,
            output=str(target_dir),
            quiet=True,
        )
    except Exception as exc:
        raise GoogleDriveError(f"folder download failed: {exc}") from exc

    if not downloaded:
        raise GoogleDriveError(
            f"gdown returned no files for folder_id={folder_id} — "
            "usually a permissions issue (not publicly shared)."
        )

    # Collect all video files from the downloaded tree
    video_files = []
    for path_str in downloaded:
        path = Path(path_str)
        if path.exists() and path.suffix.lower() in ACCEPTED_VIDEO_EXTENSIONS:
            video_files.append(path)

    return video_files


@dataclass
class FolderPickResult:
    """Result of pick_youtube_video — the chosen file + classification."""

    local_path: Path
    file_name: str
    file_size_bytes: int
    format: str  # "youtube", "reels", "unknown"
    all_files: list[str]  # all video filenames found in the folder


@dataclass
class VideoCandidate:
    """One candidate from ``list_youtube_candidates``.

    ``duration_seconds`` is best-effort (depends on ffprobe); ``None``
    when the probe fails. The intake's choice prompt formats it as
    mm:ss when available.
    """

    local_path: Path
    file_name: str
    file_size_bytes: int
    format: str  # "youtube" / "reels" / "unknown"
    duration_seconds: float | None = None


@dataclass
class OversizedFile:
    """A file that was dropped from candidates because it exceeded
    ``max_bytes``. Returned so the intake can surface a "⚠️ N arquivos
    acima do limite foram ignorados" warning instead of silently
    omitting them."""

    file_name: str
    file_size_bytes: int


@dataclass
class CandidateListResult:
    """Result of ``list_youtube_candidates`` — both the usable
    candidates and the files that got dropped (oversized) so the
    consumer can choose what to surface to the user."""

    candidates: list[VideoCandidate]
    oversized: list[OversizedFile]


def list_youtube_candidates(
    *,
    folder_url: str,
    target_dir: Path,
    max_bytes: int = DEFAULT_MAX_BYTES,
    keep_vertical: bool = False,
) -> CandidateListResult:
    """Return every YT-format video in a Drive folder, no silent pick.

    ``keep_vertical=True`` keeps portrait ("reels") files too, so the
    caller can queue them as YouTube Shorts; the default still drops them.

    Mirrors ``pick_youtube_video`` for the download + classify steps,
    but does NOT pick the first match — returns the full list so the
    intake state machine can present a menu when N≥2.

    Behavior:

      - Downloads all files in the folder.
      - Classifies each.
      - Filters out reels (vertical-format).
      - Returns an empty candidates list when no horizontal videos
        were found.
      - Drops candidates that exceed ``max_bytes`` (cleans up their
        local file) — they couldn't be uploaded anyway. Dropped files
        appear in ``result.oversized`` so the intake can warn the user.

    Caller is responsible for cleanup of the local files (the candidates
    are kept on disk until the intake state machine resolves the user's
    choice, then ``cleanup(candidate.local_path)`` is called per
    discarded entry).
    """
    video_files = download_folder_contents(
        folder_url=folder_url,
        target_dir=target_dir,
    )
    if not video_files:
        raise GoogleDriveError(
            "No video files found in the Drive folder. "
            f"Accepted formats: {sorted(ACCEPTED_VIDEO_EXTENSIONS)}"
        )

    candidates: list[VideoCandidate] = []
    oversized: list[OversizedFile] = []
    for vf in video_files:
        fmt = classify_video_format(vf)
        size = vf.stat().st_size
        if fmt == "reels" and not keep_vertical:
            # Reels are wrong-aspect for YouTube long-form; drop early
            # so the menu doesn't list them.
            cleanup(vf)
            continue
        if size > max_bytes:
            logger.info("dropping oversized candidate %s (%d bytes)", vf.name, size)
            oversized.append(OversizedFile(file_name=vf.name, file_size_bytes=size))
            cleanup(vf)
            continue
        duration = _get_duration_seconds(vf)
        candidates.append(
            VideoCandidate(
                local_path=vf,
                file_name=vf.name,
                file_size_bytes=size,
                format=fmt,
                duration_seconds=duration,
            )
        )

    return CandidateListResult(candidates=candidates, oversized=oversized)


def _get_duration_seconds(file_path: Path) -> float | None:
    """Probe video duration via ffprobe. Returns None on any failure.

    Used by the multi-video choice menu so the operator sees "4:32" /
    "1:54" next to each candidate. Best-effort — a missing duration
    just renders as an empty field, no error.
    """
    import subprocess
    import json as _json

    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "json",
                str(file_path),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            return None
        data = _json.loads(result.stdout)
        duration_str = data.get("format", {}).get("duration")
        return float(duration_str) if duration_str else None
    except Exception:
        return None


def pick_youtube_video(
    *,
    folder_url: str,
    target_dir: Path,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> FolderPickResult:
    """Download a Drive folder, classify each video, return the YT one.

    Strategy:
    1. Download all files from the folder
    2. Classify each video file
    3. Return the first "youtube" match
    4. If no "youtube" found, return the first "unknown" (single-file fallback)
    5. Clean up non-selected files

    Raises :class:`GoogleDriveError` if no suitable video is found.
    """
    video_files = download_folder_contents(
        folder_url=folder_url,
        target_dir=target_dir,
    )

    if not video_files:
        raise GoogleDriveError(
            "No video files found in the Drive folder. "
            f"Accepted formats: {sorted(ACCEPTED_VIDEO_EXTENSIONS)}"
        )

    all_names = [f.name for f in video_files]

    # Classify each file
    classifications: list[tuple[Path, str]] = []
    for vf in video_files:
        fmt = classify_video_format(vf)
        classifications.append((vf, fmt))

    # Pick the best match
    youtube_files = [(p, f) for p, f in classifications if f == "youtube"]
    unknown_files = [(p, f) for p, f in classifications if f == "unknown"]

    chosen_path: Path | None = None
    chosen_format: str = "unknown"

    if youtube_files:
        chosen_path = youtube_files[0][0]
        chosen_format = "youtube"
    elif len(video_files) == 1:
        # Single file fallback — use it regardless of classification
        chosen_path = video_files[0]
        chosen_format = classifications[0][1]
    elif unknown_files:
        chosen_path = unknown_files[0][0]
        chosen_format = "unknown"

    if chosen_path is None:
        # All files are REELS — no YouTube video found
        cleanup_list = [f.name for f in video_files]
        for vf in video_files:
            cleanup(vf)
        raise GoogleDriveError(
            f"No YouTube-format video (16:9) found in folder. "
            f"All files appear to be REELS format. "
            f"Files found: {cleanup_list}"
        )

    # Size check
    size = chosen_path.stat().st_size
    if size > max_bytes:
        cleanup(chosen_path)
        raise DriveFileTooLarge(
            f"Selected video is {size:,} bytes; ceiling is "
            f"{max_bytes:,} bytes."
        )

    # Clean up non-selected files
    for vf in video_files:
        if vf != chosen_path:
            cleanup(vf)

    return FolderPickResult(
        local_path=chosen_path,
        file_name=chosen_path.name,
        file_size_bytes=size,
        format=chosen_format,
        all_files=all_names,
    )


# ─── Multi-video fan-out enumeration (project: youtube-drive-folder-fanout) ──

@dataclass(frozen=True)
class DriveFolderVideoRef:
    """One video discovered by ``iter_drive_folder_videos``.

    Returned per video file so the batch fan-out can insert one
    ``upload_jobs`` row per ref. Sibling of :class:`FolderPickResult` /
    :class:`VideoCandidate`, but unfiltered — verticals are kept (the
    new pipeline routes them to YouTube Shorts), unknown-aspect files
    are kept (worker decides), only oversized + non-video files are
    dropped.

    Attributes:
        local_path: where the file lives on disk after gdown finished.
        file_name: bare filename (``video.mp4``), suitable for the
            ``upload_jobs.file_name`` column.
        file_size_bytes: actual on-disk size; the fan-out endpoint puts
            this in the row at queue-time (already known, unlike the
            single-file gdrive path that backfills it during download).
        parent_subfolder: the name of the subfolder inside the Drive
            root this file came from, or ``None`` if it sat directly in
            the root. Used purely for human-readable batch display
            (``"Episode 3/clip.mp4"`` vs ``"clip.mp4"``); not a
            functional key.
        drive_file_id: the Drive id of THIS file (from gdown's folder
            listing) -- the file's identity across re-posts of the same
            folder (``upload_jobs.source_file_id``). ``None`` when the
            listing could not be read (logged at WARNING by
            :func:`iter_drive_folder_videos`); such a file can never be
            recognised as already published.
    """

    local_path: Path
    file_name: str
    file_size_bytes: int
    parent_subfolder: str | None
    drive_file_id: str | None = None


SEM_CODIGO = "(sem código)"
_CODIGO_TOKEN = re.compile(r"[A-Z]{2,4}\d{3,6}")


def codigos_no_nome(nome: str) -> list[str]:
    """The property codes written in a file / folder name: tokens split on any separator ("YT ONE11066.mp4",
    "REELS_one11066 v2.mov", "ONE11066-final.mp4"), upper-cased."""
    return [t.upper() for t in re.split(r"[^A-Za-z0-9]+", str(nome or "")) if _CODIGO_TOKEN.fullmatch(t.upper())]


def conferir_codigo(nomes: Iterable[str], esperado: str, *, nome_pasta: str | None = None) -> list[str]:
    """The pre-upload conferência (owner 2026-12-15): EVERY video file name must carry `esperado`, and the folder NAME,
    when it carries a code, must carry it too. Returns what was FOUND instead (sorted foreign codes, `SEM_CODIGO` for a
    video naming no code) -- empty = the folder is this property's. Non-video files are not judged; a folder with no
    video at all is not judged here (the fan-out reports it empty)."""
    esperado = (esperado or "").strip().upper()
    achados: set[str] = set()
    if nome_pasta:
        codigos = codigos_no_nome(nome_pasta)
        if codigos and esperado not in codigos:
            achados.update(codigos)
    for nome in nomes:
        base = Path(str(nome)).name
        if Path(base).suffix.lower() not in ACCEPTED_VIDEO_EXTENSIONS:
            continue
        codigos = codigos_no_nome(Path(base).stem)
        if esperado in codigos:
            continue
        achados.update(codigos or [SEM_CODIGO])
    return sorted(achados)


@dataclass(frozen=True)
class ListagemPasta:
    """A Drive folder listed WITHOUT downloading: its name (None when the listing did not tell) and file names."""

    nome: str | None
    arquivos: list[str]


def listar_pasta(folder_url: str, target_dir: Path) -> ListagemPasta:
    """List a Drive folder (gdown `skip_download=True`: nothing is fetched). Raises `GoogleDriveError` when unreadable."""
    folder_id = parse_folder_id(folder_url)
    try:
        import gdown
    except ImportError as exc:
        raise GoogleDriveError("gdown isn't installed. `pip install gdown` and retry.") from exc
    target_dir.mkdir(parents=True, exist_ok=True)
    try:
        itens = gdown.download_folder(id=folder_id, output=str(target_dir), quiet=True, skip_download=True) or []
    except Exception as exc:
        raise GoogleDriveError(f"folder listing failed for folder_id={folder_id}: {type(exc).__name__}") from exc
    nome, arquivos = None, []
    raiz = target_dir.resolve()
    for item in itens:
        local = getattr(item, "local_path", None)
        if not local:
            continue
        try:
            partes = Path(local).resolve().relative_to(raiz).parts
        except ValueError:
            partes = Path(local).parts
        if len(partes) >= 2 and nome is None:
            nome = partes[0]
        arquivos.append(partes[-1])
    return ListagemPasta(nome=nome, arquivos=arquivos)


def _list_folder_file_ids(gdown: Any, *, folder_id: str, output: str) -> dict[str, str]:
    """``{normalised local path: Drive file id}`` for every file of the folder, from gdown's listing
    (``skip_download=True``: the same walk ``download_folder`` downloads from, nothing fetched). gdown's download
    returns paths only, so this is the one place a downloaded file is tied back to its Drive id.

    Never raises: an unreadable listing (older gdown, a Drive hiccup) is logged at WARNING and yields ``{}`` --
    the files are still uploaded, they simply cannot be recognised as already published."""
    try:
        listed = gdown.download_folder(id=folder_id, output=output, quiet=True, skip_download=True)
    except Exception as exc:  # the download right after surfaces a real access problem; ids are best-effort
        logger.warning("iter_drive_folder_videos: Drive listing (file ids) unavailable for folder_id=%s (%s)",
                       folder_id, type(exc).__name__)
        return {}
    ids: dict[str, str] = {}
    for item in listed or []:
        file_id, local_path = getattr(item, "id", None), getattr(item, "local_path", None)
        if file_id and local_path:
            ids[os.path.normpath(str(local_path))] = str(file_id)
    if listed and not ids:
        logger.warning("iter_drive_folder_videos: Drive listing for folder_id=%s carried no file ids", folder_id)
    return ids


def iter_drive_folder_videos(
    *,
    folder_url: str,
    target_dir: Path,
    recurse_one_level: bool = True,
    max_bytes: int = DEFAULT_MAX_BYTES,
    expected_product_code: str | None = None,
) -> list[DriveFolderVideoRef]:
    """Download a Drive folder + enumerate every video file inside.

    The fan-out twin of :func:`pick_youtube_video` — returns *every*
    video (no silent filtering of verticals) so the batch endpoint can
    create one upload job per file.

    Strategy:
      1. ``gdown.download_folder`` materializes everything (one level of
         subfolders preserved as subdirs).
      2. Walk the result; for each video file:
         - drop non-video extensions silently;
         - drop files past one-level depth + clean them up
           (when ``recurse_one_level`` is True — the default + only
           supported mode today);
         - drop files past ``max_bytes`` + clean them up (oversized
           sibling rule, mirrors :func:`list_youtube_candidates`);
         - keep the rest with a ``parent_subfolder`` annotation for
           display.

    ``expected_product_code`` (the property the folder was posted for): a video file NAME not carrying it
    (:func:`conferir_codigo`) refuses the folder with :class:`DriveFolderCodeMismatch` -- checked on the
    listing BEFORE anything is downloaded, and again on the downloaded names (an unreadable listing).

    Raises:
        :class:`InvalidDriveURL` — folder URL doesn't parse.
        :class:`GoogleDriveError` — gdown not installed, gdown returned
            nothing (usually a sharing-permissions issue), or the folder
            had no accepted videos at all.

    Caller owns cleanup of the returned refs' local files (matches the
    :func:`list_youtube_candidates` contract).
    """
    folder_id = parse_folder_id(folder_url)
    target_dir.mkdir(parents=True, exist_ok=True)

    try:
        import gdown
    except ImportError as exc:
        raise GoogleDriveError(
            "gdown isn't installed. `pip install gdown` and retry."
        ) from exc

    file_ids = _list_folder_file_ids(gdown, folder_id=folder_id, output=str(target_dir))
    if expected_product_code and file_ids:
        divergentes = conferir_codigo(file_ids.keys(), expected_product_code)
        if divergentes:
            raise DriveFolderCodeMismatch(expected_product_code.upper(), divergentes)
    try:
        downloaded_paths = gdown.download_folder(
            id=folder_id,
            output=str(target_dir),
            quiet=True,
        )
    except Exception as exc:
        raise GoogleDriveError(
            f"folder download failed for folder_id={folder_id}: {exc}"
        ) from exc

    if not downloaded_paths:
        raise DriveFolderEmpty(
            f"gdown returned no files for folder_id={folder_id} — "
            "usually a permissions issue (not publicly shared)."
        )

    target_resolved = target_dir.resolve()
    refs: list[DriveFolderVideoRef] = []

    for path_str in downloaded_paths:
        path = Path(path_str)
        if not path.exists():
            # gdown sometimes lists a path it didn't actually write
            # (interrupted partial — best to skip silently).
            continue
        if path.suffix.lower() not in ACCEPTED_VIDEO_EXTENSIONS:
            # Non-video bystander (image / pdf / docx etc.) — leave on
            # disk (caller's tmp area gets swept), just don't queue it.
            continue

        # Depth relative to target_dir:
        #   target_dir/<root_folder>/file.mp4        → parts=(root,file), depth=2
        #   target_dir/<root_folder>/<sub>/file.mp4  → parts=(root,sub,file), depth=3
        # gdown wraps everything under <root_folder>; we treat depth=2
        # as "directly in the root folder" (no real subfolder), depth=3
        # as "one subfolder deep", deeper than 3 = past the one-level
        # recursion contract.
        try:
            relative = path.resolve().relative_to(target_resolved)
        except ValueError:
            # gdown returned an absolute path outside target_dir —
            # treat as top-level by filename only.
            relative = Path(path.name)

        parts = relative.parts
        depth = len(parts)

        if recurse_one_level and depth > 3:
            logger.debug(
                "iter_drive_folder_videos: skipping %s — depth %d past "
                "one-level recursion contract",
                path, depth,
            )
            cleanup(path)
            continue

        parent_subfolder: str | None = None
        if depth >= 3:
            # parts[-2] is the immediate subfolder name; parts[0] is the
            # gdown-wrapper root-folder dir we ignore.
            parent_subfolder = parts[-2]

        size = path.stat().st_size
        if size > max_bytes:
            logger.info(
                "iter_drive_folder_videos: dropping oversized %s (%d bytes > %d cap)",
                path.name, size, max_bytes,
            )
            cleanup(path)
            continue

        refs.append(
            DriveFolderVideoRef(
                local_path=path,
                file_name=path.name,
                file_size_bytes=size,
                parent_subfolder=parent_subfolder,
                drive_file_id=file_ids.get(os.path.normpath(path_str)),
            )
        )

    if expected_product_code:
        divergentes = conferir_codigo([r.file_name for r in refs], expected_product_code)
        if divergentes:
            for r in refs:
                cleanup(r.local_path)
            raise DriveFolderCodeMismatch(expected_product_code.upper(), divergentes)

    if not refs:
        raise DriveFolderEmpty(
            f"No accepted video files found in folder_id={folder_id} "
            f"(at most one subfolder deep). Accepted extensions: "
            f"{sorted(ACCEPTED_VIDEO_EXTENSIONS)}"
        )

    return refs

