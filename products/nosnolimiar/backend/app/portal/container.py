"""What the patients' container may NOT hold (contract S3), checked by the app itself when it starts in a deploy.

The compose file gives this container a named list of variables. That list is one edit away from `env_file: .env`, and an
image made from the staff container (`docker commit`, the rollback snapshot) carries the staff's variables inside it: in
both cases the site would work and nobody would notice. So the process refuses to start.
"""
from __future__ import annotations

from typing import Mapping

from noctusai_lib.config.deploy_config import is_deploy_context_in

#: opens the WhatsApp credentials at rest; authorises scheduled jobs (they belong to the staff app)
FORBIDDEN_NAMES = frozenset({"ENCRYPTION_KEY", "NOCTUS_SCHEDULERS_ENABLED"})
#: every key, address and secret of every WhatsApp line has this in its name
FORBIDDEN_PART = "WAHA"


def forbidden_in(environ: Mapping[str, str]) -> list[str]:
    """Names only: a value never reaches a log."""
    return sorted(name for name, value in environ.items()
                  if value.strip() and (name.upper() in FORBIDDEN_NAMES or FORBIDDEN_PART in name.upper()))


def refuse_staff_variables(environ: Mapping[str, str]) -> None:
    found = forbidden_in(environ) if is_deploy_context_in(environ) else []
    if found:
        raise RuntimeError(f"Entre Sessões refuses to start: its container received variables of the staff app: {', '.join(found)}")


__all__ = ["FORBIDDEN_NAMES", "FORBIDDEN_PART", "forbidden_in", "refuse_staff_variables"]
