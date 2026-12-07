"""Versioned per-org alert thresholds of the weekly meeting (F1-C2).

The shipped defaults are the rotation rules from the One x Senseys meetings (frequency 1.8 warn / 2.0 red, 14 days in a group,
>= 60% of a group's spend, hook < 20%, no judgement under R$ 20 of spend). An org overrides any of them by appending a new
``ads_meeting_configs`` row (migration 391, append-only; the latest ``version`` wins). The resolved config is fingerprinted
(sha256 of its canonical JSON) and the fingerprint is stamped on every meeting snapshot, so a number is always readable
against the thresholds that produced its alerts.

The shape (named numeric limits + a cadence block, defaults in code, per-org override rows) follows the seed
``content_performance`` config; the alert ENGINE is the brief service's (alerts here read ``ads_kpis`` numbers, not a baseline).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field, fields, replace
from typing import Any, Mapping
from uuid import UUID

_TABLE = "ads_meeting_configs"


class ConfigError(ValueError):
    """An invalid threshold override. ``public`` is the author-written message, safe to return to the caller."""

    def __init__(self, public: str) -> None:
        super().__init__(public)
        self.public = public


@dataclass(frozen=True)
class MeetingConfig:
    #: week = Friday -> Thursday (``date.weekday()``: Monday = 0, Friday = 4); the dates are the ad account's own.
    week_start_weekday: int = 4
    #: rotation alert on the UNIQUE-reach period frequency (never the daily average).
    frequency_warn: float = 1.8
    frequency_red: float = 2.0
    days_in_group_warn: int = 14
    #: a property holding at least this % of its group's spend (only when the group has 2+ properties).
    spend_share_group_pct: float = 60.0
    hook_rate_min_pct: float = 20.0
    #: no-chance-yet guard: under this weekly spend (cents) the CPL / hook / frequency are not judged. R$ 20.
    min_spend_cents: int = 2000
    #: ... or under this many days in the group (0 = off; the product-manager proposed 7, pending the owner).
    min_days_in_group: int = 0
    #: CPL ceiling per property (cents); ``cpl_target_by_code`` overrides it for one code. None = the CPL alert is off for it
    #: (the price band that would pick it is not in the stored data: pending the owner).
    cpl_target_cents: int | None = None
    cpl_target_by_code: Mapping[str, int] = field(default_factory=dict)
    leads_objective: str = "OUTCOME_LEADS"
    #: previous decisions shown in the brief (days back from the meeting).
    decisions_lookback_days: int = 60

    def validate(self) -> "MeetingConfig":
        if not 0 <= self.week_start_weekday <= 6:
            raise ConfigError("week_start_weekday must be 0..6")
        if not 0 < self.frequency_warn <= self.frequency_red:
            raise ConfigError("frequency_warn must be > 0 and <= frequency_red")
        for name in ("days_in_group_warn", "min_spend_cents", "min_days_in_group", "decisions_lookback_days"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                raise ConfigError(f"{name} must be a non-negative integer")
        for name in ("spend_share_group_pct", "hook_rate_min_pct"):
            if not 0 <= float(getattr(self, name)) <= 100:
                raise ConfigError(f"{name} must be 0..100")
        if self.cpl_target_cents is not None and (isinstance(self.cpl_target_cents, bool) or self.cpl_target_cents <= 0):
            raise ConfigError("cpl_target_cents must be positive or null")
        for code, cents in self.cpl_target_by_code.items():
            if not isinstance(code, str) or not code.strip() or isinstance(cents, bool) or not isinstance(cents, int) or cents <= 0:
                raise ConfigError("cpl_target_by_code: {CODE: positive cents}")
        if not self.leads_objective:
            raise ConfigError("leads_objective is required")
        return self

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["cpl_target_by_code"] = {k.upper(): v for k, v in sorted(self.cpl_target_by_code.items())}
        return out

    def fingerprint(self) -> str:
        return hashlib.sha256(json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def cpl_target_for(self, code: str) -> int | None:
        return {k.upper(): v for k, v in self.cpl_target_by_code.items()}.get(code.upper(), self.cpl_target_cents)

    def with_overrides(self, overrides: Mapping[str, Any]) -> "MeetingConfig":
        known = {f.name for f in fields(self)}
        unknown = sorted(set(overrides) - known)
        if unknown:
            raise ConfigError(f"unknown config field(s): {', '.join(unknown)}")
        try:
            return replace(self, **dict(overrides)).validate()
        except ConfigError:
            raise
        except (TypeError, ValueError) as exc:  # a wrong-typed value (e.g. a string where a number goes)
            raise ConfigError("a config value has the wrong type") from exc


DEFAULT_CONFIG = MeetingConfig()


class MeetingConfigStore:
    """``ads_meeting_configs`` over the schema-scoped admin client: append a version, read the latest."""

    def __init__(self, sw_client: Any) -> None:
        self._sw = sw_client

    def latest(self, org_id: UUID) -> tuple[MeetingConfig, int]:
        """``(resolved config, version)``; version 0 = no override row (the shipped defaults)."""
        rows = (
            self._sw.table(_TABLE).select("version,config").eq("org_id", str(org_id)).order("version", desc=True).range(0, 0)
            .execute().data
        )
        if not rows:
            return DEFAULT_CONFIG, 0
        return DEFAULT_CONFIG.with_overrides(rows[0].get("config") or {}), int(rows[0]["version"])

    def append(self, org_id: UUID, overrides: Mapping[str, Any], *, created_by: UUID | None) -> tuple[MeetingConfig, int]:
        """Validate ``overrides`` over the CURRENT resolved config and store the result as the next version (full snapshot of the
        overridden fields: a version is readable alone). Raises ``ConfigError`` on an unknown / invalid field."""
        current, version = self.latest(org_id)
        merged = current.with_overrides(overrides)
        self._sw.table(_TABLE).insert({
            "org_id": str(org_id), "version": version + 1, "config": merged.to_dict(), "fingerprint": merged.fingerprint(),
            "created_by": str(created_by) if created_by else None,
        }).execute()
        return merged, version + 1


__all__ = ["DEFAULT_CONFIG", "ConfigError", "MeetingConfig", "MeetingConfigStore"]
