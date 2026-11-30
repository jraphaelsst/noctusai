"""MK escrow + recovery: no human error can lose the master keys.

Every secret of the keys file (each ``mk`` and ``indice`` ring version) is split K-of-N (default 2-of-3) and the N
shares are spread over independent `ShareStore` locations so that:

* NO single location holds K shares (each holds at most K-1) -- one leak never rebuilds a key;
* the Supabase database NEVER holds a share (a ``supabase`` location is refused); it holds only the escrow record
  (``cripto_custodia``: K, N, which location holds which share index, and the secret's VERIFIER -- an HMAC of a
  constant under the secret, not the secret);
* the READABLE locations alone hold at least K shares -- the monthly drill can prove recoverability without the owner.

Operations:

* :meth:`Custodia.custodiar` / :meth:`custodiar_pendentes` -- split + distribute + verify (bootstrap);
* :meth:`Custodia.recuperar` / :meth:`recuperar_arquivo_chaves` -- rebuild from any K shares, checked against the
  stored verifier (a wrong / corrupt / K-1 reconstruction is refused, never returned);
* :meth:`Custodia.verificar` -- the drill: every share present, every K-subset reconstructs to the verifier; the
  report carries no key material and ``alertar`` when anything is off (schedule monthly);
* :meth:`Custodia.rotacionar_mk` + :meth:`concluir_rotacao_mk` -- the REFRESH path for a compromised MK: new MK
  escrowed and verified FIRST (so a crash can never leave the new MK only in memory), the keys file handed off,
  then every org KEK re-wrapped and the old MK's escrow retired. A LOST key cannot be refreshed -- escrow is what
  prevents loss.
"""
from __future__ import annotations

import itertools
import logging
import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Callable, Iterable, Optional, Sequence

from noctusai_lib.security.key_ring import fingerprint, generate_ring_secret

from .chaves import PAPEIS, ChavesMestras, gravar_arquivo_chaves, montar_arquivo_chaves, verificador
from .erros import CustodiaErro, RecuperacaoFalhou
from .motor import FieldCrypto
from .partilhas import ENV_K, ENV_N, Parte, ShareStore, combinar, dividir
from .store import CustodiaRegistro, KeyStore

logger = logging.getLogger(__name__)

PROVEDORES_PROIBIDOS = frozenset({"supabase"})


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class SegredoRecuperado:
    papel: str
    versao: str
    segredo: str = field(repr=False)


@dataclass(frozen=True)
class LocalRelatorio:
    nome: str
    provedor: str
    verificavel: bool
    esperadas: tuple[int, ...]
    presentes: tuple[int, ...]
    faltando: tuple[int, ...]
    erro: Optional[str] = None


@dataclass(frozen=True)
class VersaoRelatorio:
    papel: str
    versao: str
    k: int
    n: int
    locais: tuple[LocalRelatorio, ...]
    partes_validas: int
    combinacoes_ok: int
    combinacoes_falharam: int
    reconstruivel: bool

    @property
    def ok(self) -> bool:
        return (self.reconstruivel and self.combinacoes_falharam == 0
                and not any(loc.faltando or loc.erro for loc in self.locais))


@dataclass(frozen=True)
class RelatorioCustodia:
    verificado_em: datetime
    versoes: tuple[VersaoRelatorio, ...]
    sem_custodia: tuple[tuple[str, str], ...] = ()

    @property
    def ok(self) -> bool:
        return bool(self.versoes) and all(v.ok for v in self.versoes) and not self.sem_custodia

    @property
    def alertar(self) -> bool:
        return not self.ok

    def resumo(self) -> dict:
        """JSON-able, no key material (for the alert / the ops log)."""
        return {
            "ok": self.ok,
            "verificado_em": self.verificado_em.isoformat(),
            "sem_custodia": [list(x) for x in self.sem_custodia],
            "versoes": [
                {"papel": v.papel, "versao": v.versao, "k": v.k, "n": v.n, "ok": v.ok,
                 "reconstruivel": v.reconstruivel, "partes_validas": v.partes_validas,
                 "combinacoes_ok": v.combinacoes_ok, "combinacoes_falharam": v.combinacoes_falharam,
                 "faltando": {loc.nome: list(loc.faltando) for loc in v.locais if loc.faltando},
                 "erros": {loc.nome: loc.erro for loc in v.locais if loc.erro},
                 "nao_verificaveis": [loc.nome for loc in v.locais if not loc.verificavel]}
                for v in self.versoes
            ],
        }


@dataclass(frozen=True)
class ResultadoRotacaoMk:
    mk_versao_nova: str
    ativa_em: datetime
    relatorio: RelatorioCustodia
    #: The new keys file -- a SECRET: write it to the docker secret, never log it.
    arquivo_chaves: str = field(repr=False)


@dataclass(frozen=True)
class ResultadoConclusaoMk:
    mk_versao: str
    keks_reembrulhadas: int
    custodias_aposentadas: tuple[str, ...]
    partes_removidas: int


class Custodia:
    def __init__(
        self,
        store: KeyStore,
        locais: Sequence[ShareStore],
        *,
        k: Optional[int] = None,
        n: Optional[int] = None,
        agora: Callable[[], datetime] = _utc_now,
    ) -> None:
        self.store = store
        self.locais = list(locais)
        self.k = int(k if k is not None else os.environ.get(ENV_K, 2))
        self.n = int(n if n is not None else os.environ.get(ENV_N, 3))
        self._agora = agora
        self._colocacao = self._validar()

    # ── policy ───────────────────────────────────────────────────────

    def _validar(self) -> dict[int, str]:
        if not 2 <= self.k <= self.n <= 255:
            raise CustodiaErro(f"escrow needs 2 <= K <= N <= 255 (got K={self.k}, N={self.n})")
        nomes = [loc.nome for loc in self.locais]
        if len(set(nomes)) != len(nomes):
            raise CustodiaErro("share location names must be unique")
        for loc in self.locais:
            if loc.provedor.lower() in PROVEDORES_PROIBIDOS or loc.nome.lower() in PROVEDORES_PROIBIDOS:
                raise CustodiaErro(f"share location {loc.nome}: the Supabase database never holds a share")
        if not self.locais:
            raise CustodiaErro("escrow needs share locations")
        colocacao = {i: self.locais[(i - 1) % len(self.locais)].nome for i in range(1, self.n + 1)}
        por_local: dict[str, int] = {}
        for nome in colocacao.values():
            por_local[nome] = por_local.get(nome, 0) + 1
        excesso = [nome for nome, c in por_local.items() if c >= self.k]
        if excesso:
            raise CustodiaErro(f"location(s) {excesso} would hold >= K={self.k} shares: add locations or raise K")
        legiveis = sum(c for nome, c in por_local.items() if self._local(nome).verificavel)
        if legiveis < self.k:
            raise CustodiaErro(f"readable locations hold only {legiveis} shares < K={self.k}: the drill could not "
                               "prove recoverability")
        return colocacao

    def _local(self, nome: str) -> ShareStore:
        for loc in self.locais:
            if loc.nome == nome:
                return loc
        raise CustodiaErro(f"share location {nome} is not configured")

    # ── escrow ───────────────────────────────────────────────────────

    def custodiar(self, chaves: ChavesMestras, papel: str, versao: str) -> CustodiaRegistro:
        """Split one secret, write every share to its location, record the placement, then prove it (drill)."""
        if papel not in PAPEIS:
            raise CustodiaErro(f"papel must be one of {PAPEIS}")
        nao_gravaveis = [loc.nome for loc in self.locais if not loc.gravavel]
        if nao_gravaveis:
            raise CustodiaErro(f"share location(s) {nao_gravaveis} are read-only")
        segredo = chaves.segredo(papel, versao)
        verif = verificador(segredo)
        for parte in dividir(segredo, papel=papel, versao=versao, k=self.k, n=self.n, verificador=verif):
            self._local(self._colocacao[parte.indice]).gravar(parte)
        registro = CustodiaRegistro(papel=papel, versao=versao, k=self.k, n=self.n, verificador=verif,
                                    locais=dict(self._colocacao), ativa_desde=chaves.ativa_desde(papel, versao),
                                    criado_em=self._agora())
        self.store.gravar_custodia(registro)
        relatorio = self._verificar_versao(registro)
        if not relatorio.ok:
            raise CustodiaErro(f"escrow of {papel} {versao} did not verify: {relatorio}")
        logger.info("field_crypto.custodiar papel=%s versao=%s k=%s n=%s", papel, versao, self.k, self.n)
        return registro

    def custodiar_pendentes(self, chaves: ChavesMestras) -> list[CustodiaRegistro]:
        """Escrow every live ring version that has no escrow record yet (bootstrap / after an index rotation)."""
        feitos = []
        for papel in PAPEIS:
            for versao in chaves.versoes(papel, self._agora()):
                if self.store.custodia(papel, versao) is None:
                    feitos.append(self.custodiar(chaves, papel, versao))
        return feitos

    # ── recovery ─────────────────────────────────────────────────────

    def _registro(self, papel: str, versao: Optional[str]) -> CustodiaRegistro:
        if versao is not None:
            registro = self.store.custodia(papel, versao)
        else:
            vivos = [c for c in self.store.listar_custodias(papel) if c.aposentada_em is None]
            registro = max(vivos, key=lambda c: c.criado_em or datetime.min.replace(tzinfo=timezone.utc)) \
                if vivos else None
        if registro is None:
            raise RecuperacaoFalhou(f"no escrow record for {papel} {versao or '(latest)'}")
        return registro

    def _coletar(self, registro: CustodiaRegistro, extras: Iterable[Parte] = ()) -> list[Parte]:
        por_indice: dict[int, Parte] = {}
        fontes: list[Iterable[Parte]] = [extras]
        for loc in self.locais:
            try:
                fontes.append(loc.ler(registro.papel, registro.versao))
            except Exception as exc:  # noqa: BLE001 - one unreachable location must not stop recovery
                logger.warning("field_crypto share location %s unreadable: %s", loc.nome, exc)
        for fonte in fontes:
            for parte in fonte:
                if (parte.papel, parte.versao, parte.verificador, parte.k) == (
                        registro.papel, registro.versao, registro.verificador, registro.k):
                    por_indice.setdefault(parte.indice, parte)
        return [por_indice[i] for i in sorted(por_indice)]

    def recuperar(self, papel: str = "mk", versao: Optional[str] = None, *,
                  partes_extras: Iterable[Parte] = ()) -> SegredoRecuperado:
        """Rebuild a secret from any K shares (locations + e.g. owner-typed ``partes_extras``), verified against the
        stored verifier. K-1 shares, corrupt or foreign shares -> :class:`RecuperacaoFalhou`."""
        registro = self._registro(papel, versao)
        partes = self._coletar(registro, partes_extras)
        if len(partes) < registro.k:
            raise RecuperacaoFalhou(f"{papel} {registro.versao}: {len(partes)} share(s) found, K={registro.k} needed")
        for combo in itertools.combinations(partes, registro.k):
            segredo = combinar(list(combo))
            if segredo is not None and verificador(segredo) == registro.verificador:
                if fingerprint(segredo) != registro.versao:
                    raise RecuperacaoFalhou("rebuilt secret matches the verifier but not its version id")
                logger.warning("field_crypto.recuperar papel=%s versao=%s (secret rebuilt from escrow)",
                               papel, registro.versao)
                return SegredoRecuperado(papel=papel, versao=registro.versao, segredo=segredo)
        raise RecuperacaoFalhou(f"{papel} {registro.versao}: no K-subset of the shares matches the stored verifier")

    def recuperar_arquivo_chaves(self) -> str:
        """Rebuild the whole keys file (every live escrowed version of both rings) -- the disaster-recovery path."""
        segredos: dict[str, list[tuple[str, datetime]]] = {}
        for papel in PAPEIS:
            for registro in self.store.listar_custodias(papel):
                if registro.aposentada_em is not None:
                    continue
                rec = self.recuperar(papel, registro.versao)
                segredos.setdefault(papel, []).append(
                    (rec.segredo, registro.ativa_desde or registro.criado_em
                     or datetime(1970, 1, 1, tzinfo=timezone.utc)))
        return montar_arquivo_chaves(segredos)

    # ── drill ────────────────────────────────────────────────────────

    def _verificar_versao(self, registro: CustodiaRegistro) -> VersaoRelatorio:
        locais = []
        partes: dict[int, Parte] = {}
        nomes = set(registro.locais.values()) | {loc.nome for loc in self.locais}
        for nome in sorted(nomes):
            esperadas = tuple(sorted(i for i, n in registro.locais.items() if n == nome))
            try:
                loc = self._local(nome)
            except CustodiaErro as exc:
                locais.append(LocalRelatorio(nome, "?", True, esperadas, (), esperadas, erro=str(exc)))
                continue
            if not loc.verificavel:
                locais.append(LocalRelatorio(nome, loc.provedor, False, esperadas, (), ()))
                continue
            try:
                lidas = [p for p in loc.ler(registro.papel, registro.versao)
                         if p.verificador == registro.verificador and p.k == registro.k]
            except Exception as exc:  # noqa: BLE001 - reported, never swallowed
                locais.append(LocalRelatorio(nome, loc.provedor, True, esperadas, (), esperadas, erro=repr(exc)))
                continue
            presentes = tuple(sorted({p.indice for p in lidas}))
            for p in lidas:
                partes.setdefault(p.indice, p)
            locais.append(LocalRelatorio(nome, loc.provedor, True, esperadas, presentes,
                                         tuple(i for i in esperadas if i not in presentes)))
        ok = falhou = 0
        for combo in itertools.combinations([partes[i] for i in sorted(partes)], registro.k):
            segredo = combinar(list(combo))
            if segredo is not None and verificador(segredo) == registro.verificador:
                ok += 1
            else:
                falhou += 1
        return VersaoRelatorio(papel=registro.papel, versao=registro.versao, k=registro.k, n=registro.n,
                               locais=tuple(locais), partes_validas=len(partes), combinacoes_ok=ok,
                               combinacoes_falharam=falhou, reconstruivel=ok > 0)

    def verificar(self, chaves: Optional[ChavesMestras] = None) -> RelatorioCustodia:
        """The custody drill (schedule monthly; alert when ``relatorio.alertar``). With ``chaves`` it also reports
        every live ring version that has NO escrow record."""
        versoes = tuple(self._verificar_versao(r) for r in self.store.listar_custodias()
                        if r.aposentada_em is None)
        sem = ()
        if chaves is not None:
            sem = tuple((p, v) for p in PAPEIS for v in chaves.versoes(p, self._agora())
                        if self.store.custodia(p, v) is None)
        relatorio = RelatorioCustodia(verificado_em=self._agora(), versoes=versoes, sem_custodia=sem)
        if relatorio.alertar:
            logger.error("field_crypto.verificar_custodia FAILED: %s", relatorio.resumo())
        return relatorio

    # ── MK rotation (refresh) ────────────────────────────────────────

    def rotacionar_mk(
        self,
        motor: FieldCrypto,
        *,
        ativacao_apos: timedelta = timedelta(hours=1),
        aposentar_apos: timedelta = timedelta(days=7),
        destino_arquivo: Optional[str] = None,
    ) -> ResultadoRotacaoMk:
        """Phase 1: new MK staged (wraps from ``now + ativacao_apos``), ESCROWED AND VERIFIED, keys file handed off
        (``destino_arquivo`` and/or the returned ``arquivo_chaves`` -> the docker secret of every decrypting
        process). Readers accept the staged MK at once, so distribute the file before it activates, then call
        :meth:`concluir_rotacao_mk`."""
        agora = self._agora()
        segredo = generate_ring_secret()
        novas = motor.chaves.com_rotacao("mk", segredo, now=agora, retire_after=aposentar_apos,
                                         activation_delay=ativacao_apos)
        versao = fingerprint(segredo)
        self.custodiar(novas, "mk", versao)  # escrow FIRST: the new MK is never only in memory
        valor = novas.to_value()
        if destino_arquivo:
            gravar_arquivo_chaves(destino_arquivo, valor)
        motor.trocar_chaves(novas)
        logger.info("field_crypto.rotacionar_mk nova=%s ativa_em=%s", versao, (agora + ativacao_apos).isoformat())
        return ResultadoRotacaoMk(mk_versao_nova=versao, ativa_em=agora + ativacao_apos,
                                  relatorio=self.verificar(novas), arquivo_chaves=valor)

    def concluir_rotacao_mk(self, motor: FieldCrypto) -> ResultadoConclusaoMk:
        """Phase 2 (once the new MK is active everywhere): re-wrap every org KEK under it, then retire the escrow of
        every MK version no KEK uses any more (record retired, shares removed)."""
        versao, _ = motor.chaves.mk_atual(self._agora())
        if self.store.custodia("mk", versao) is None:
            raise CustodiaErro(f"current MK {versao} is not escrowed; refusing to re-wrap onto it")
        movidas = motor.rewrap_mk()
        em_uso = {k.mk_versao for k in self.store.listar_keks()}
        aposentadas, removidas = [], 0
        for registro in self.store.listar_custodias("mk"):
            if registro.versao == versao or registro.aposentada_em is not None or registro.versao in em_uso:
                continue
            self.store.aposentar_custodia("mk", registro.versao, self._agora())
            for loc in self.locais:
                if loc.gravavel:
                    removidas += loc.remover("mk", registro.versao)
            aposentadas.append(registro.versao)
        return ResultadoConclusaoMk(mk_versao=versao, keks_reembrulhadas=movidas,
                                    custodias_aposentadas=tuple(aposentadas), partes_removidas=removidas)


__all__ = [
    "Custodia",
    "LocalRelatorio",
    "PROVEDORES_PROIBIDOS",
    "RelatorioCustodia",
    "ResultadoConclusaoMk",
    "ResultadoRotacaoMk",
    "SegredoRecuperado",
    "VersaoRelatorio",
]
