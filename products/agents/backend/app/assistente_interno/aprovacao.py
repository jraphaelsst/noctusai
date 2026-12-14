"""The deferred-approval payload of a Bia write proposal (CONTRACT §4.4 / §6.1).

Bia never writes: ``propor_nota`` / ``propor_lembrete`` freeze a closed ``tool_input`` and a hash that binds user,
organisation, conversation and content; the BFF recomputes the hash before showing the card and the human approves it.
The visibility of a note is NOT an argument: the server hard-codes it, so the model cannot widen who sees a note."""
from __future__ import annotations

import hashlib
import json
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictStr, ValidationError, field_validator

__all__ = [
    "ArgsLembrete", "ArgsMelhoria", "ArgsNota", "ArgumentosInvalidos", "TEMAS_MELHORIA", "VALIDADE_MIN",
    "args_canonicos", "payload_sha256",
]

VALIDADE_MIN = 15
LEMBRETE_MAX_DIAS = 90
TEMAS_MELHORIA = ("etapa_parada", "duvida_recorrente", "falta_atalho", "resposta_incorreta", "outro")


class ArgumentosInvalidos(ValueError):
    def __init__(self, campos: list[str]) -> None:
        super().__init__(", ".join(campos))
        self.campos = campos


class _Fechado(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ArgsNota(_Fechado):
    processo_id: UUID
    texto: StrictStr = Field(min_length=1, max_length=2000)

    @field_validator("texto")
    @classmethod
    def _nao_vazio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("texto vazio")
        return v


class ArgsLembrete(_Fechado):
    texto: StrictStr = Field(min_length=1, max_length=500)
    quando: datetime
    processo_id: UUID | None = None

    @field_validator("quando")
    @classmethod
    def _futuro(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("quando sem fuso")
        agora = datetime.now(timezone.utc)
        if v <= agora or v > agora + timedelta(days=LEMBRETE_MAX_DIAS):
            raise ValueError("quando fora da janela (futuro, ate 90 dias)")
        return v.astimezone(timezone.utc)


class ArgsMelhoria(_Fechado):
    tema: Literal["etapa_parada", "duvida_recorrente", "falta_atalho", "resposta_incorreta", "outro"]
    processo_id: UUID | None = None
    observacao: StrictStr = Field(min_length=1, max_length=280)


def validar(modelo: type[_Fechado], bruto: Any) -> Any:
    try:
        return modelo.model_validate(bruto)
    except ValidationError as exc:
        raise ArgumentosInvalidos(sorted({".".join(str(p) for p in e["loc"]) or "args" for e in exc.errors()})) from exc


def args_canonicos(acao: str, args: _Fechado) -> dict[str, Any]:
    """The ``args`` object that goes into the hash and the frozen ``tool_input`` (strings in NFC)."""
    if acao == "nota":
        a = args  # type: ignore[assignment]
        return {"processo_id": str(a.processo_id), "texto": unicodedata.normalize("NFC", a.texto)}  # type: ignore[attr-defined]
    if acao == "lembrete":
        a = args  # type: ignore[assignment]
        return {
            "processo_id": str(a.processo_id) if a.processo_id else None,  # type: ignore[attr-defined]
            "quando": a.quando.strftime("%Y-%m-%dT%H:%M:%SZ"),  # type: ignore[attr-defined]
            "texto": unicodedata.normalize("NFC", a.texto),  # type: ignore[attr-defined]
        }
    raise ValueError(f"unknown action {acao!r}")


def _nfc(valor: Any) -> Any:
    if isinstance(valor, str):
        return unicodedata.normalize("NFC", valor)
    if isinstance(valor, dict):
        return {_nfc(k): _nfc(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_nfc(v) for v in valor]
    return valor


def payload_sha256(*, acao: str, args: dict[str, Any], conversa_id: UUID, org_id: UUID, usuario_id: UUID) -> str:
    """sha256 of the canonical JSON (UTF-8, sorted keys, no spaces, NFC) of ``{acao, args, conversa_id, org_id, usuario_id, v}``."""
    corpo = _nfc({
        "acao": acao, "args": args, "conversa_id": str(conversa_id), "org_id": str(org_id),
        "usuario_id": str(usuario_id), "v": 1,
    })
    canonico = json.dumps(corpo, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()
