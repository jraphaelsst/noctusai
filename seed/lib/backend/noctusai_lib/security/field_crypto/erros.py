"""The field_crypto refusals. Every one is loud: a sensitive value is never returned half-decrypted or as None."""
from __future__ import annotations

from noctusai_lib.primitives.not_configured import IntegrationNotConfigured


class FieldCryptoErro(Exception):
    """Base of every field_crypto refusal."""


class ChavesIndisponiveis(FieldCryptoErro, IntegrationNotConfigured):
    """The master-key material is missing / unreadable / not configured (never a silent plaintext fallback)."""


class CofreNaoEncontrado(FieldCryptoErro):
    """No cofre with that id (or it belongs to another org -- indistinguishable on purpose)."""


class CofreFragmentado(FieldCryptoErro):
    """The cofre's DEK was destroyed (crypto-shredding): its ciphertexts are permanently unreadable."""


class RetencaoLegalAtiva(FieldCryptoErro):
    """`fragmentar` refused: the cofre is under a legal retention period (`retencao_legal_ate` in the future)."""


class AberturaFalhou(FieldCryptoErro):
    """Authenticated decryption failed: wrong key, tampered ciphertext, or the AAD (org/column/row/cofre) differs."""


class FinalidadeNaoPermitida(FieldCryptoErro):
    """`abrir` without a purpose, with a purpose the column registry does not allow, or on an unregistered column."""


class CustodiaErro(FieldCryptoErro):
    """Escrow policy violation (a location could rebuild a secret alone, a Supabase location, K > N, ...)."""


class RecuperacaoFalhou(FieldCryptoErro):
    """Fewer than K shares, or the rebuilt secret does not match the stored verifier (corrupt / foreign shares)."""


__all__ = [
    "AberturaFalhou",
    "ChavesIndisponiveis",
    "CofreFragmentado",
    "CofreNaoEncontrado",
    "CustodiaErro",
    "FieldCryptoErro",
    "FinalidadeNaoPermitida",
    "RecuperacaoFalhou",
    "RetencaoLegalAtiva",
]
