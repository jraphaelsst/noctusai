"""The weekly One x Senseys meeting: the vocabularies social-wiring declares on the seed ``decisions`` organ (F1-C2).

The seed organ owns no vocabulary (``DecisionsConfig``); this module is the ONE place the meeting's decision kinds,
reasons, parties and trigger metrics are named. A request / a stored decision outside them is refused by the organ.

- parties: who owns a decision -- ``senseys`` (the agency) | ``one`` | ``ambos`` -- plus an optional ROLE slug, never a person
  (owner decision 2026-12-03 default; names would need consent).
- ``pedir_material`` / ``pedir_acesso`` / ``corrigir_cadastro`` are decision kinds: there is no separate material / access table
  (review-pm SC2: a request is a decision with an owner and a due date).
- metrics: ``{metric: better-direction}`` of the numbers a decision can be triggered by; the grade needs the direction.
"""
from __future__ import annotations

from noctusai_lib.domain.decisions import DecisionsConfig

SCHEMA = "social_wiring"

DECISION_KINDS = (
    "manter", "trocar_imovel", "trocar_criativo", "mover_grupo", "pausar", "mudar_verba", "novo_grupo", "testar_formato",
    "pedir_material", "pedir_acesso", "corrigir_cadastro", "acao_comercial",
)
DECISION_REASONS = (
    "frequencia", "custo", "volume_corretor", "concentracao_verba", "vendido", "proposta", "sem_material", "rodizio",
    "promocao", "teste", "sem_chance_ainda", "qualidade_leads", "outro",
)
PARTIES = ("senseys", "one", "ambos")
#: metric -> which direction is better (a lower frequency / CPL / concentration is better; more leads / CTR / hook is better).
METRICS = {
    "cpl_cents": "lower",
    "leads": "higher",
    "frequency_period": "lower",
    "link_ctr_pct": "higher",
    "hook_rate_pct": "higher",
    "group_spend_share_pct": "lower",
}
SUBJECT_KINDS = ("imovel", "grupo", "conta")
SESSION_KIND = "semanal"
SCOPE_KIND = "ad_account"
#: the metric a decision is triggered by when the caller names none, by the reason that motivated it (None = no trigger).
DEFAULT_TRIGGER_BY_REASON = {
    "frequencia": "frequency_period",
    "rodizio": "frequency_period",
    "custo": "cpl_cents",
    "concentracao_verba": "group_spend_share_pct",
}
#: decisions are reviewed one meeting later.
REVIEW_AFTER_DAYS = 7

QUALITY_VALUES = ("bom", "misto", "ruim")
QUALITY_REASONS = ("perfil_errado", "mcmv_faixa", "nao_responde", "agendou_visita", "so_pesquisando", "sem_retorno", "outro")
#: the meeting-view roles: who is in the room (roles, not names).
PARTICIPANT_ROLES = ("gestor_trafego", "marketing", "dono", "corretor", "agencia")


def decisions_config() -> DecisionsConfig:
    return DecisionsConfig(
        schema=SCHEMA, kinds=DECISION_KINDS, reasons=DECISION_REASONS, parties=PARTIES, metrics=METRICS,
        subject_kinds=SUBJECT_KINDS, session_kinds=(SESSION_KIND,), default_review_after_days=REVIEW_AFTER_DAYS,
    )


__all__ = [
    "DECISION_KINDS", "DECISION_REASONS", "DEFAULT_TRIGGER_BY_REASON", "METRICS", "PARTICIPANT_ROLES", "PARTIES", "QUALITY_REASONS",
    "QUALITY_VALUES", "REVIEW_AFTER_DAYS", "SCHEMA", "SCOPE_KIND", "SESSION_KIND", "SUBJECT_KINDS", "decisions_config",
]
