"""Projection check: a demand's `situacao` must equal its LATEST event's `situacao_para` (the row is a projection of the log).

`reconcile(demandas, eventos)` is the pure fold (used by tests over the Fake and over rows read from a real Postgres);
`sql.reconcile_sql(cfg, schema)` is the same check as one read-only query for `noctus.dev.projection_reconcile`.
A demand with no event at all is drift too: every demand is born by its `criada` event in the same transaction.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Optional


@dataclass(frozen=True)
class Drift:
    demanda_id: str
    situacao: str
    situacao_evento: Optional[str]


def reconcile(demandas: Iterable[Mapping[str, Any]], eventos: Iterable[Mapping[str, Any]]) -> list[Drift]:
    latest: dict[str, tuple[int, str]] = {}
    for ev in eventos:
        key, seq = str(ev["demanda_id"]), int(ev["seq"])
        if key not in latest or seq > latest[key][0]:
            latest[key] = (seq, ev["situacao_para"])
    out: list[Drift] = []
    for d in demandas:
        last = latest.get(str(d["id"]))
        para = last[1] if last else None
        if para != d["situacao"]:
            out.append(Drift(str(d["id"]), d["situacao"], para))
    return out


__all__ = ["Drift", "reconcile"]
