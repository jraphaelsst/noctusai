"""`PhotoBox` -- the clients' profile photos in one private bucket: sanitized on the way in, read only through short signed URLs."""
from __future__ import annotations

from typing import Mapping, Optional
from uuid import uuid4

from noctusai_lib.integrations.imaging.sanitize import ImageIngestError, sanitize_image
from noctusai_lib.integrations.storage import StorageBackend
from noctusai_lib.primitives.tasks import run_coro_sync

from .errors import FOTO_INVALIDA, invalid
from .sql import PHOTO_MAX_BYTES

_EXTENSIONS: Mapping[str, str] = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
_URL_TTL_S = 600


class PhotoBox:
    def __init__(self, storage: StorageBackend, bucket: str) -> None:
        self._storage = storage
        self.bucket = bucket

    def put(self, org_id: str, client_id: str, raw: bytes) -> str:
        """Store a photo and return its path. The type comes from the bytes; every metadata block (place, device) is dropped."""
        try:
            image = sanitize_image(raw, max_bytes=PHOTO_MAX_BYTES, allowed=("jpeg", "png", "webp"))
        except ImageIngestError as exc:
            raise invalid("file", "Envie uma foto JPEG, PNG ou WebP de até 5 MB.", FOTO_INVALIDA) from exc
        path = f"{org_id}/{client_id}/{uuid4()}.{_EXTENSIONS[image.mime]}"
        run_coro_sync(lambda: self._storage.put(bucket=self.bucket, key=path, data=image.data, content_type=image.mime))
        return path

    def remove(self, path: Optional[str]) -> None:
        if path:
            run_coro_sync(lambda: self._storage.delete(bucket=self.bucket, key=path))

    def any(self, org_id: str, client_id: str) -> bool:
        return bool(run_coro_sync(lambda: self._storage.list_keys(bucket=self.bucket, prefix=f"{org_id}/{client_id}/")))

    def remove_all(self, org_id: str, client_id: str) -> None:
        """Every photo this client ever stored here, a replaced one that could not be deleted at the time included."""
        while keys := run_coro_sync(lambda: self._storage.list_keys(bucket=self.bucket, prefix=f"{org_id}/{client_id}/")):
            for key in keys:
                if not run_coro_sync(lambda k=key: self._storage.delete(bucket=self.bucket, key=k)):
                    raise RuntimeError("a listed photo could not be deleted")

    def url(self, path: Optional[str]) -> Optional[str]:
        if not path:
            return None
        return run_coro_sync(lambda: self._storage.signed_url(bucket=self.bucket, key=path, expires_in_seconds=_URL_TTL_S))


__all__ = ["PhotoBox"]
