"""Module-level API over ONE configured engine (house style: a module slot set at app start, read per call).

    from noctusai_lib.security.field_crypto import api as field_crypto
    field_crypto.configure_field_crypto(FieldCrypto(make_key_store(client=admin), carregar_chaves_mestras()))
    token = field_crypto.selar(cpf, CampoCtx(org_id, "social_wiring.pessoas.cpf_enc", row_id, cofre_id))

Unconfigured -> :class:`ChavesIndisponiveis` (an `IntegrationNotConfigured`: fail closed, never plaintext).
"""
from __future__ import annotations

from datetime import datetime
from typing import Iterable, Optional

from .contexto import CampoCtx, MidiaCtx
from .erros import ChavesIndisponiveis
from .motor import FieldCrypto
from .store import CofreRegistro, FragmentacaoRegistro

_MOTOR: Optional[FieldCrypto] = None


def configure_field_crypto(motor: FieldCrypto) -> None:
    global _MOTOR
    _MOTOR = motor


def reset_field_crypto() -> None:
    global _MOTOR
    _MOTOR = None


def motor() -> FieldCrypto:
    if _MOTOR is None:
        raise ChavesIndisponiveis("field_crypto is not configured (call configure_field_crypto at startup)")
    return _MOTOR


def criar_cofre(org_id: str, tipo: str, *, retencao_legal_ate: Optional[datetime] = None,
                titulares: Iterable[tuple[str, str]] = ()) -> CofreRegistro:
    return motor().criar_cofre(org_id, tipo, retencao_legal_ate=retencao_legal_ate, titulares=titulares)


def selar(valor: Optional[str], ctx: CampoCtx) -> Optional[str]:
    return motor().selar(valor, ctx)


def abrir(token: Optional[str], ctx: CampoCtx, finalidade: str) -> Optional[str]:
    return motor().abrir(token, ctx, finalidade)


def indice_cego(org_id: str, tipo: str, valor: object, *, uf: Optional[str] = None) -> str:
    return motor().indice_cego(org_id, tipo, valor, uf=uf)


def fragmentar(cofre_id: str, motivo: str) -> FragmentacaoRegistro:
    return motor().fragmentar(cofre_id, motivo)


def selar_bytes(dados: bytes, ctx: MidiaCtx) -> bytes:
    return motor().selar_bytes(dados, ctx)


def abrir_bytes(blob: bytes, ctx: MidiaCtx, finalidade: str) -> bytes:
    return motor().abrir_bytes(blob, ctx, finalidade)


__all__ = ["abrir", "abrir_bytes", "configure_field_crypto", "criar_cofre", "fragmentar", "indice_cego", "motor",
           "reset_field_crypto", "selar", "selar_bytes"]
