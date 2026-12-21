"""``noctus.*`` tool umbrella — Noctus-owned MCP tools.

Sub-umbrellas:
  - ``noctus.agents.*`` — agents Studio content tools (``content``: draft-only DB writes of an agent's definition).
  - ``noctus.dev.*`` — developer-experience tools (28 modules; ships today).
  - ``noctus.graph.*`` — queryable knowledge graph (build/query/neighbors/path/explain/report).
  - ``noctus.hound.*`` — code-hygiene orchestrator (runs the absorption
    + fusion + optimization trio together).
  - ``noctus.photo_editing.*`` — Edição de Fotos read tools (list_rejections:
    per-rejected-photo comment/guide-version/model/signed-URLs for an org).
  - ``noctus.seed.*`` — seed-system absorption + capability tools.
  - ``noctus.sw.*`` — social-wiring product tools (``imoveis_sync``: status/run of the Vista imóveis refresh; ``ad_lead_intake``: status/backfill of the ad-lead intake; ``vista_clientes_sync``: status/bounded sync of Vista clientes, fill-empty-only; ``vista_saida_comparar``: read-only comparison of our leads with Vista; ``meta_ads_report``: read-only per-property Meta Ads report, live or app).
  - ``noctus.team.*`` — agno multi-agent dev team tools.
  - ``noctus.transcription.*`` — platform async transcription API client (submit/get/transcribe).
  - ``noctus.youtube.*`` — YouTube channel analytics + action tools (read snapshots,
    report on growth, trigger syncs).
  - ``noctus.business.*`` — product business-logic tools (Phase 4 of
    mcp-server-fastmcp-switch; gated on Tier 1 substrate).

``register_all`` delegates to each sub-umbrella in alphabetical order.
"""

from __future__ import annotations


def register_all(server) -> None:
    """Register every tool under the ``noctus.*`` umbrella."""
    from . import agents, dev, graph, hound, photo_editing, seed, sw, team, transcription, youtube

    agents.register_all(server)
    dev.register_all(server)
    graph.register_all(server)
    hound.register_all(server)
    photo_editing.register_all(server)
    seed.register_all(server)
    sw.register_all(server)
    team.register_all(server)
    transcription.register_all(server)
    youtube.register_all(server)


__all__ = ["register_all"]
