"""`FieldCrypto` -- the envelope engine: MK (file) -> org KEK (wrapped in DB) -> cofre DEK (wrapped in DB) -> field.

* ``selar`` / ``abrir``: AES-256-GCM under the cofre DEK, AAD = ``org|schema.table.column|row|cofre``.
* ``selar_bytes`` / ``abrir_bytes``: the same for a media object, the storage path in the AAD.
* ``indice_cego``: HMAC-SHA256 (per-org key derived from the index ring, never stored), 16 bytes hex.
* ``fragmentar``: crypto-shredding of one cofre (DEK destroyed + ledger row, one transaction); refused under legal
  retention. ``reaplicar_fragmentacoes``: re-apply the ledger after a backup restore.
* ``rewrap_mk`` / ``rotacionar_kek``: re-wrap only -- field tokens never change.

DEKs and KEKs are cached IN PROCESS ONLY (never Redis) for ``cache_ttl_s`` seconds: that TTL is also the upper bound
for how long a sibling process can still open a cofre another process just shredded.
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Callable, Iterable, Optional

from noctusai_lib.primitives.ttl_cache import TTLCache

from . import aead
from .chaves import ChavesMestras
from .contexto import PREFIXO_MIDIA, CampoCtx, MidiaCtx, codificar, decodificar
from .erros import (
    AberturaFalhou,
    ChavesIndisponiveis,
    CofreFragmentado,
    CofreNaoEncontrado,
    FinalidadeNaoPermitida,
    RetencaoLegalAtiva,
)
from .indice_cego import TAMANHO_INDICE_BYTES, normalizar_para_indice
from .registro import TIPOS_COFRE, RegistroCampos
from .store import CofreRegistro, ConflitoChave, FragmentacaoRegistro, KekRegistro, KeyStore, novo_id

logger = logging.getLogger(__name__)

CACHE_TTL_PADRAO_S = 60.0


def _aad_kek(org_id: str, versao: int) -> str:
    return f"noctus.kek|{org_id}|{versao}"


def _aad_dek(org_id: str, cofre_id: str, tipo: str) -> str:
    return f"noctus.dek|{org_id}|{cofre_id}|{tipo}"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class FieldCrypto:
    def __init__(
        self,
        store: KeyStore,
        chaves: ChavesMestras,
        *,
        registro: Optional[RegistroCampos] = None,
        cache_ttl_s: float = CACHE_TTL_PADRAO_S,
        agora: Callable[[], datetime] = _utc_now,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self.store = store
        self.chaves = chaves
        self.registro = registro
        self._agora = agora
        self._deks: TTLCache[str, tuple[str, bytes]] = TTLCache(cache_ttl_s, max_entries=4096, clock=monotonic)
        self._keks: TTLCache[tuple[str, int], bytes] = TTLCache(cache_ttl_s, max_entries=1024, clock=monotonic)

    # ── key hierarchy ────────────────────────────────────────────────

    def trocar_chaves(self, chaves: ChavesMestras) -> None:
        """Swap the master rings in place (after an MK rotation) and drop every cached key."""
        self.chaves = chaves
        self.invalidar_cache()

    def invalidar_cache(self) -> None:
        self._deks.invalidate()
        self._keks.invalidate()

    def _unwrap_kek(self, kek: KekRegistro) -> bytes:
        mk = self.chaves.mk(kek.mk_versao, self._agora())
        return aead.desembrulhar(mk, kek.kek_wrapped, _aad_kek(kek.org_id, kek.versao))

    def _kek_bytes(self, org_id: str, versao: int) -> bytes:
        def load() -> bytes:
            kek = self.store.kek(org_id, versao)
            if kek is None:
                raise ChavesIndisponiveis(f"org KEK v{versao} not found")
            return self._unwrap_kek(kek)

        return self._keks.get((org_id, versao), load)

    def _kek_ativa(self, org_id: str) -> KekRegistro:
        kek = self.store.kek_ativa(org_id)
        if kek is not None:
            return kek
        mk_versao, mk = self.chaves.mk_atual(self._agora())
        nova = aead.nova_chave()
        try:
            return self.store.inserir_kek(KekRegistro(org_id=org_id, versao=1, mk_versao=mk_versao,
                                                      kek_wrapped=aead.embrulhar(mk, nova, _aad_kek(org_id, 1))))
        except ConflitoChave:
            kek = self.store.kek_ativa(org_id)  # a sibling process created it first
            if kek is None:
                raise
            return kek

    def _dek(self, cofre_id: str, org_id: str) -> bytes:
        def load() -> tuple[str, bytes]:
            cofre = self.store.cofre(cofre_id)
            if cofre is None:
                raise CofreNaoEncontrado(cofre_id)
            if cofre.fragmentado_em is not None or cofre.dek_wrapped is None:
                raise CofreFragmentado(cofre_id)
            kek = self._kek_bytes(cofre.org_id, cofre.kek_versao)
            return cofre.org_id, aead.desembrulhar(kek, cofre.dek_wrapped,
                                                   _aad_dek(cofre.org_id, cofre.id, cofre.tipo))

        dono, dek = self._deks.get(cofre_id, load)
        if dono != org_id:
            # Another org's cofre is indistinguishable from a wrong key.
            raise AberturaFalhou("cofre does not belong to this org")
        return dek

    # ── cofres ───────────────────────────────────────────────────────

    def criar_cofre(
        self,
        org_id: str,
        tipo: str,
        *,
        retencao_legal_ate: Optional[datetime] = None,
        titulares: Iterable[tuple[str, str]] = (),
    ) -> CofreRegistro:
        if tipo not in TIPOS_COFRE:
            raise ValueError(f"cofre tipo must be one of {TIPOS_COFRE}")
        kek = self._kek_ativa(org_id)
        cofre_id = novo_id()
        dek = aead.nova_chave()
        cofre = self.store.inserir_cofre(CofreRegistro(
            id=cofre_id, org_id=org_id, tipo=tipo, kek_versao=kek.versao,
            dek_wrapped=aead.embrulhar(self._kek_bytes(org_id, kek.versao), dek, _aad_dek(org_id, cofre_id, tipo)),
            retencao_legal_ate=retencao_legal_ate,
        ))
        for titular_tipo, titular_id in titulares:
            self.store.vincular_titular(cofre_id, org_id, titular_tipo, str(titular_id))
        return cofre

    # ── fields ───────────────────────────────────────────────────────

    def _checar_coluna(self, coluna: str, finalidade: Optional[str]) -> None:
        if self.registro is None:
            return
        campo = self.registro.campo(coluna)
        if campo is None:
            raise FinalidadeNaoPermitida(f"{coluna} is not in the sensitive-column registry")
        if finalidade is not None and campo.finalidades and finalidade not in campo.finalidades:
            raise FinalidadeNaoPermitida(f"purpose {finalidade!r} is not allowed for {coluna}")

    def selar(self, valor: Optional[str], ctx: CampoCtx) -> Optional[str]:
        if valor is None:
            return None
        if not isinstance(valor, str):
            raise TypeError("selar takes a str (serialize structured values first)")
        self._checar_coluna(ctx.coluna, None)
        dek = self._dek(ctx.cofre_id, ctx.org_id)
        return codificar(ctx.cofre_id, aead.cifrar(dek, valor.encode("utf-8"), ctx.aad()))

    def abrir(self, token: Optional[str], ctx: CampoCtx, finalidade: str) -> Optional[str]:
        if not finalidade or not str(finalidade).strip():
            raise FinalidadeNaoPermitida("abrir requires a purpose (finalidade)")
        if token is None:
            return None
        self._checar_coluna(ctx.coluna, finalidade)
        kid, blob = decodificar(token)
        if kid != ctx.cofre_id:
            raise AberturaFalhou("token belongs to another cofre")
        dek = self._dek(ctx.cofre_id, ctx.org_id)
        valor = aead.decifrar(dek, blob, ctx.aad()).decode("utf-8")
        logger.debug("field_crypto.abrir coluna=%s finalidade=%s", ctx.coluna, finalidade)
        return valor

    # ── media ────────────────────────────────────────────────────────

    def selar_bytes(self, dados: bytes, ctx: MidiaCtx) -> bytes:
        dek = self._dek(ctx.cofre_id, ctx.org_id)
        return PREFIXO_MIDIA + aead.cifrar(dek, bytes(dados), ctx.aad())

    def abrir_bytes(self, blob: bytes, ctx: MidiaCtx, finalidade: str) -> bytes:
        if not finalidade or not str(finalidade).strip():
            raise FinalidadeNaoPermitida("abrir_bytes requires a purpose (finalidade)")
        if not blob.startswith(PREFIXO_MIDIA):
            raise AberturaFalhou("not a field_crypto media object")
        dek = self._dek(ctx.cofre_id, ctx.org_id)
        return aead.decifrar(dek, blob[len(PREFIXO_MIDIA):], ctx.aad())

    # ── blind index ──────────────────────────────────────────────────

    def _hmac(self, chave: bytes, normalizado: str) -> str:
        return aead.hmac_sha256(chave, normalizado.encode("utf-8"))[:TAMANHO_INDICE_BYTES].hex()

    def indice_cego(self, org_id: str, tipo: str, valor: object, *, uf: Optional[str] = None) -> str:
        normalizado = normalizar_para_indice(tipo, valor, uf=uf)
        return self._hmac(self.chaves.chave_indice(org_id, tipo, self._agora()), normalizado)

    def indices_cegos_aceitos(self, org_id: str, tipo: str, valor: object, *, uf: Optional[str] = None) -> list[str]:
        """Every index the value may be stored under while an index-key rotation re-indexes (lookup with ``IN``)."""
        normalizado = normalizar_para_indice(tipo, valor, uf=uf)
        return [self._hmac(k, normalizado) for k in self.chaves.chaves_indice_aceitas(org_id, tipo, self._agora())]

    # ── shredding ────────────────────────────────────────────────────

    def fragmentar(self, cofre_id: str, motivo: str) -> FragmentacaoRegistro:
        if not motivo or not motivo.strip():
            raise ValueError("fragmentar requires a motivo")
        cofre = self.store.cofre(cofre_id)
        if cofre is None:
            raise CofreNaoEncontrado(cofre_id)
        existentes = [f for f in self.store.listar_fragmentacoes() if f.cofre_id == cofre_id]
        if cofre.fragmentado_em is not None and existentes:
            return existentes[0]
        agora = self._agora()
        if cofre.retencao_legal_ate is not None and agora < cofre.retencao_legal_ate:
            raise RetencaoLegalAtiva(f"cofre {cofre_id} is retained until {cofre.retencao_legal_ate.isoformat()}")
        entrada = FragmentacaoRegistro(id=novo_id(), cofre_id=cofre_id, org_id=cofre.org_id,
                                       motivo=motivo.strip(), fragmentado_em=agora)
        self.store.fragmentar(entrada)
        self._deks.invalidate(cofre_id)
        logger.info("field_crypto.fragmentar cofre=%s org=%s", cofre_id, cofre.org_id)
        return entrada

    def reaplicar_fragmentacoes(self, entradas: Iterable[FragmentacaoRegistro]) -> int:
        """After a backup restore: re-shred every cofre the (out-of-band exported) ledger says was shredded.
        Retention is not re-checked -- the shred was legal when it happened. Returns how many cofres it shredded."""
        feitos = 0
        for entrada in entradas:
            if self.store.fragmentar(entrada, reaplicacao=True):
                feitos += 1
            self._deks.invalidate(entrada.cofre_id)
        return feitos

    # ── rotation ─────────────────────────────────────────────────────

    def rewrap_mk(self, org_id: Optional[str] = None) -> int:
        """Re-wrap every KEK not under the current MK (after an MK rotation). Idempotent; returns how many moved."""
        mk_versao, mk = self.chaves.mk_atual(self._agora())
        movidos = 0
        for kek in self.store.listar_keks(org_id):
            if kek.mk_versao == mk_versao:
                continue
            bruta = self._unwrap_kek(kek)
            if self.store.atualizar_kek_wrap(kek.org_id, kek.versao,
                                             aead.embrulhar(mk, bruta, _aad_kek(kek.org_id, kek.versao)),
                                             mk_versao, esperado_mk_versao=kek.mk_versao):
                movidos += 1
        self._keks.invalidate()
        return movidos

    def rotacionar_kek(self, org_id: str) -> int:
        """New KEK version for the org; every live cofre DEK re-wrapped under it; older KEKs retired.
        Returns how many cofres were re-wrapped."""
        atual = self._kek_ativa(org_id)
        nova_versao = max(k.versao for k in self.store.listar_keks(org_id)) + 1
        mk_versao, mk = self.chaves.mk_atual(self._agora())
        nova = aead.nova_chave()
        self.store.inserir_kek(KekRegistro(org_id=org_id, versao=nova_versao, mk_versao=mk_versao,
                                           kek_wrapped=aead.embrulhar(mk, nova, _aad_kek(org_id, nova_versao))))
        movidos = 0
        for cofre in self.store.listar_cofres(org_id):
            if cofre.dek_wrapped is None or cofre.kek_versao == nova_versao:
                continue
            aad = _aad_dek(org_id, cofre.id, cofre.tipo)
            dek = aead.desembrulhar(self._kek_bytes(org_id, cofre.kek_versao), cofre.dek_wrapped, aad)
            if self.store.atualizar_cofre_dek(cofre.id, aead.embrulhar(nova, dek, aad), nova_versao,
                                              esperado_kek_versao=cofre.kek_versao):
                movidos += 1
        agora = self._agora()
        for kek in self.store.listar_keks(org_id):
            if kek.versao != nova_versao and kek.aposentada_em is None:
                self.store.aposentar_kek(org_id, kek.versao, agora)
        self._deks.invalidate()
        logger.info("field_crypto.rotacionar_kek org=%s de=v%s para=v%s cofres=%s", org_id, atual.versao,
                    nova_versao, movidos)
        return movidos


__all__ = ["CACHE_TTL_PADRAO_S", "FieldCrypto"]
