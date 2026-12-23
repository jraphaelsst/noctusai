"""Companion containers: compose services that run ANOTHER service's image (same image, second process).

`social-wiring-criacao` runs `noctus-social-wiring`; `nosnolimiar-portal` (the patients' site) runs `noctus-nosnolimiar`. A
deploy that swaps only the product's own container leaves its companion on the old code, against a database and a sibling
that already moved. So whoever recreates, verifies or rolls back a product takes its companions along.

DERIVED, never listed: a companion of `<product>` is any service whose `image:` repository is `noctus-<product>` and whose
service name is not `<product>`. On the deploy host the truth is the compose file `compose up` will read there.

KB § PATTERNS/devops/containerization.md § 3.5
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

_IMAGE_SLUG_RE = re.compile(r"(?:^|/)noctus-([a-z0-9][a-z0-9-]*)(?=[:@]|$)")


@dataclass(frozen=True)
class Companion:
    service: str
    container: str


def image_product(spec: dict) -> str | None:
    """`ghcr.io/x/noctus-social-wiring:${TAG:-latest}` -> `social-wiring`; None when the image is not a noctus one."""
    m = _IMAGE_SLUG_RE.search(str((spec or {}).get("image") or ""))
    return m.group(1) if m else None


def companions_of(compose_text: str, product: str) -> list[Companion]:
    """Raises ValueError on text that is not a compose file (an unreadable roster is not an empty one)."""
    import yaml

    try:
        data = yaml.safe_load(compose_text)
    except yaml.YAMLError as exc:
        raise ValueError(f"compose file does not parse: {exc}") from exc
    services = data.get("services") if isinstance(data, dict) else None
    if not isinstance(services, dict) or not services:
        raise ValueError("compose file declares no services")
    return [Companion(name, str((spec or {}).get("container_name") or f"noctus-{name}"))
            for name, spec in sorted(services.items()) if name != product and image_product(spec) == product]


def on_host(runner: Callable[[list[str]], tuple[int, str, str]], compose_path: str,
            product: str) -> tuple[list[Companion], str | None]:
    """(companions, error). The error is a REFUSAL for the caller: without the roster nobody can promise that no container
    stays on the old image."""
    rc, text, err = runner(["cat", compose_path])
    if rc != 0:
        return [], f"could not read {compose_path} on the host (rc={rc}: {(err or '').strip()[:160]})"
    try:
        return companions_of(text, product), None
    except ValueError as exc:
        return [], f"{compose_path}: {exc}"


__all__ = ["Companion", "companions_of", "image_product", "on_host"]
