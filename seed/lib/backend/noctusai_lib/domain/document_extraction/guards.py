"""The document-extraction migration emits no named UNIQUE index, named CHECK or trigger guard: its CHECKs are inline closed
enums, its only uniqueness is the budget-alert primary key, and append-only is a privilege (`REVOKE UPDATE, DELETE`), so there is
nothing for the guard-probe gate to probe; declared explicitly so the organ-completeness gate reads it as a decision."""
from __future__ import annotations

from noctusai_lib.domain._organ_common.guards import OrganGuardProbe

__all__ = ["document_extraction_guard_probes"]


def document_extraction_guard_probes(schema: str) -> tuple[OrganGuardProbe, ...]:
    return ()
