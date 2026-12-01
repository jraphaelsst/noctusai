"""field_crypto -- envelope encryption of sensitive columns + media, with crypto-shredding and MK escrow.

Hierarchy: MK (versioned ring in a docker secret file, outside the DB) -> org KEK (random 256-bit, wrapped by the MK,
``cripto_chaves_org``) -> DEK per cofre (pessoa|conversa|documento, wrapped by the KEK, ``cripto_cofres``) -> field
(``enc:v1:<cofre_id>:<b64(nonce||ct||tag)>``, AES-256-GCM, AAD ``org|schema.table.column|row|cofre``).

Public API (engine :class:`FieldCrypto`, or the module slot in :mod:`.api`):
``selar`` / ``abrir(token, ctx, finalidade)`` · ``indice_cego`` · ``fragmentar`` / ``reaplicar_fragmentacoes`` ·
``selar_bytes`` / ``abrir_bytes`` · ``rewrap_mk`` / ``rotacionar_kek``. Storage: :class:`KeyStore` Protocol +
:class:`FakeKeyStore` + :class:`SupabaseKeyStore` + :func:`make_key_store`. Tables: :func:`field_crypto_migration`.
Column registry (data): :class:`RegistroCampos` / :func:`registro_de_produto`. Escrow: :class:`Custodia` (Shamir
K-of-N over `ShareStore` locations; ``recuperar`` · ``verificar`` drill · ``rotacionar_mk``).

Depth: KB § PATTERNS/security/field-crypto.md.
"""
from __future__ import annotations

from .chaves import (
    ARQUIVO_PADRAO,
    ENV_ARQUIVO_CHAVES,
    SEGREDO_DOCKER,
    ChavesMestras,
    carregar_chaves_mestras,
    gerar_arquivo_chaves,
    gravar_arquivo_chaves,
    montar_arquivo_chaves,
    verificador,
)
from .contexto import PREFIXO_TOKEN, CampoCtx, MidiaCtx, e_selado
from .custodia import Custodia, RelatorioCustodia, ResultadoConclusaoMk, ResultadoRotacaoMk, SegredoRecuperado
from .erros import (
    AberturaFalhou,
    ChavesIndisponiveis,
    CofreFragmentado,
    CofreNaoEncontrado,
    CustodiaErro,
    FieldCryptoErro,
    FinalidadeNaoPermitida,
    RecuperacaoFalhou,
    RetencaoLegalAtiva,
)
from .indice_cego import TIPOS_INDICE, normalizar_para_indice
from .motor import FieldCrypto
from .partilhas import (
    ArquivoShareStore,
    ExportacaoManualShareStore,
    FakeShareStore,
    Parte,
    R2ShareStore,
    ShareStore,
    make_r2_share_store,
    share_stores_do_ambiente,
)
from .registro import (
    CAMINHO_REGISTRO_PRODUTO,
    TIPOS_COFRE,
    CampoSensivel,
    RegistroCampos,
    carregar_registro,
    registro_de_produto,
)
from .sql import field_crypto_migration
from .store import (
    CofreRegistro,
    CustodiaRegistro,
    FakeKeyStore,
    FragmentacaoRegistro,
    KekRegistro,
    KeyStore,
    SupabaseKeyStore,
    make_key_store,
)

__all__ = [
    "ARQUIVO_PADRAO",
    "AberturaFalhou",
    "ArquivoShareStore",
    "CAMINHO_REGISTRO_PRODUTO",
    "CampoCtx",
    "CampoSensivel",
    "ChavesIndisponiveis",
    "ChavesMestras",
    "CofreFragmentado",
    "CofreNaoEncontrado",
    "CofreRegistro",
    "Custodia",
    "CustodiaErro",
    "CustodiaRegistro",
    "ENV_ARQUIVO_CHAVES",
    "ExportacaoManualShareStore",
    "FakeKeyStore",
    "FakeShareStore",
    "FieldCrypto",
    "FieldCryptoErro",
    "FinalidadeNaoPermitida",
    "FragmentacaoRegistro",
    "KekRegistro",
    "KeyStore",
    "MidiaCtx",
    "PREFIXO_TOKEN",
    "Parte",
    "R2ShareStore",
    "RecuperacaoFalhou",
    "RegistroCampos",
    "RelatorioCustodia",
    "ResultadoConclusaoMk",
    "ResultadoRotacaoMk",
    "RetencaoLegalAtiva",
    "SEGREDO_DOCKER",
    "SegredoRecuperado",
    "ShareStore",
    "SupabaseKeyStore",
    "TIPOS_COFRE",
    "TIPOS_INDICE",
    "carregar_chaves_mestras",
    "carregar_registro",
    "e_selado",
    "field_crypto_migration",
    "gerar_arquivo_chaves",
    "gravar_arquivo_chaves",
    "make_key_store",
    "make_r2_share_store",
    "montar_arquivo_chaves",
    "normalizar_para_indice",
    "registro_de_produto",
    "share_stores_do_ambiente",
    "verificador",
]
