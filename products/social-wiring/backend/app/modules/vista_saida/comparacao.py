"""READ-ONLY comparison: is the lead that reached us also in Vista, who put it there, and when?

Owner 2026-12-21: nothing is sent to Vista yet, because Laís and Senseys already create the records there; first our side is validated. So
this asks Vista about each lead we WOULD send and records what it finds next to what we would have sent. It writes nothing in Vista (it
only calls the adapter's reads) and it does not depend on the switch: the owner may run it with the sending off.

What is recorded (`vista_saida_verificacoes`, `momento='comparacao'`) are codes, labels, field names and times. Never a name or a contact.

Limits of Vista's own data: a client carries only a DATE of creation. The minute exists only in its history entries, which the Senseys
integration does not write, so `minutos_diferenca` is empty for those leads and `vista_data` is all there is.
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from statistics import median
from typing import Any, Iterable, Optional

from noctusai_lib.integrations import rate_limit
from noctusai_lib.integrations.vista import ClienteVista, VistaCRMAdapter
from noctusai_lib.integrations.vista.client import VistaError
from noctusai_lib.primitives.timeutil import platform_tz

from app.modules.vista_saida import registro
from app.modules.vista_saida.entrega import mesma_pessoa, mesmo_telefone
from app.modules.vista_saida.plano import COLUNAS_LEAD, Previsao, prever_lead

logger = logging.getLogger(__name__)

DIAS_PADRAO, DIAS_MAX = 3, 30
#: ~2.5 s per lead against the live Vista (measured 2026-12-21: 20 leads in ~55 s); above 25 a web request would time out
LIMITE_PADRAO, LIMITE_MAX = 20, 25
LIMITE_DIARIO = 100
#: a lead compared this recently is not asked about again (one found is never asked again)
REPETIR_APOS = timedelta(hours=12)
#: the other systems need a moment: a lead younger than this is left for the next run
IDADE_MINIMA = timedelta(minutes=15)
#: a history entry further from the lead's arrival than this belongs to another contact of the same person
JANELA_HISTORICO = timedelta(days=3)
MAX_FICHAS = 5
FALHAS_SEGUIDAS = 3
_REFERENCIA = re.compile(r"\b[A-Z]{2,4}\d{3,6}\b")


@dataclass(frozen=True)
class Achado:
    resultado: str
    ficha: Optional[ClienteVista] = None


async def comparar(
    client: Any, adapter: VistaCRMAdapter, org_id: str, *, dias: int = DIAS_PADRAO, limite: int = LIMITE_PADRAO, agora: Optional[datetime] = None,
) -> dict[str, Any]:
    """Compare up to `limite` leads of the last `dias` days. Returns counts and codes only; call again while `restantes` > 0."""
    agora = agora or datetime.now(timezone.utc)
    org_id = str(org_id)
    cfg = registro.ler_config(client, org_id)
    leads = (client.table("leads").select(f"{COLUNAS_LEAD}, import_batch_id, meta_lead_id").eq("org_id", org_id)
             # a lead copied FROM Vista would always be "found" there. `neq` alone would also drop the leads with no source at all
             .or_(f"external_source.is.null,external_source.neq.{registro.FONTE_VISTA}")
             .gte("created_at", (agora - timedelta(days=dias)).isoformat()).order("created_at", desc=True).limit(1000).execute().data or [])
    leads = [l for l in leads if l.get("external_source") != registro.FONTE_VISTA]  # same rule as the query, which the test double cannot apply
    vistos = _ja_comparados(client, org_id, agora - timedelta(days=dias), agora)
    portas = _portas(client, org_id, [str(l["id"]) for l in leads])
    nossos = {str(r["vista_codigo"]) for r in _fatos(client, org_id, registro.MOMENTO_ENTREGA, colunas="vista_codigo, resultado")
              if r["resultado"] == registro.CRIADO and r.get("vista_codigo")}
    fora: Counter = Counter()
    lidos: dict = {}
    fila: list[tuple[dict, Previsao]] = []
    for lead in leads:
        chegou = registro.instante(lead["created_at"])
        if lead.get("import_batch_id"):
            fora["planilha"] += 1
        elif str(lead["id"]) in vistos:
            fora["ja_comparado"] += 1
        elif chegou and agora - chegou < IDADE_MINIMA:
            fora["recente_demais"] += 1
        else:
            p = prever_lead(client, org_id, lead, porta=portas.get(str(lead["id"])), corretor=cfg["corretor_padrao_vista"], lidos=lidos)
            if p.motivo:
                fora[p.motivo] += 1
            else:
                fila.append((lead, p))
    linhas: list[dict] = []
    erros: Counter = Counter()
    seguidas = 0
    for lead, p in fila[:limite]:
        try:
            linha = _linha(lead, p, await _achar(adapter, p), nossos)
        except (VistaError, ValueError, rate_limit.RetryLater) as exc:
            erros[type(exc).__name__] += 1
            seguidas += 1
            logger.warning("vista saida comparacao: lead %s could not be compared (%s)", lead["id"], type(exc).__name__)
            if seguidas >= FALHAS_SEGUIDAS:
                break
            continue
        seguidas = 0
        registro.registrar_verificacao(client, org_id, registro.MOMENTO_COMPARACAO, **linha)
        linhas.append(linha)
    return {**resumir(linhas), "comparados": len(linhas), "fora": dict(fora), "erros": dict(erros), "restantes": len(fila) - len(linhas), "dias": dias}


async def _achar(adapter: VistaCRMAdapter, p: Previsao) -> Achado:
    """The client holding this exact phone. Several: the one with a compatible name wins; none compatible is a doubt, not a find."""
    fone = p.campos["FonePrincipal"]
    fichas = []
    for c in (await adapter.buscar_clientes(fone=fone, limite=MAX_FICHAS)):
        ficha = await adapter.ficha_cliente(str(c["Codigo"]), historico=True)
        if mesmo_telefone(fone, ficha):
            fichas.append(ficha)
    if not fichas:
        return Achado(registro.NAO_ENCONTRADO)
    iguais = [f for f in fichas if mesma_pessoa({"nome": p.campos["Nome"], "fone": fone}, f)]
    return Achado(registro.ENCONTRADO if iguais else registro.DUVIDOSO, max(iguais or fichas, key=lambda f: f.data_cadastro or ""))


def _linha(lead: dict, p: Previsao, achado: Achado, nossos: set[str]) -> dict[str, Any]:
    chegou = registro.instante(lead["created_at"])
    linha: dict[str, Any] = {
        "resultado": achado.resultado, "lead_id": str(lead["id"]), "cliente_id": str(lead["cliente_id"]) if lead.get("cliente_id") else None,
        "imovel_nosso": p.imovel, "chegou_em": chegou.isoformat() if chegou else None,
        "rota_prevista": p.nomes()["rota"], "campos_previstos": sorted(p.campos), "corretor_previsto": p.corretor,
    }
    f = achado.ficha
    if f is None:
        return linha
    entradas = [(abs(em - chegou), em, h) for h in f.historico if h.quando and chegou for em in [h.quando.replace(tzinfo=platform_tz())]]
    perto = min((e for e in entradas if e[0] <= JANELA_HISTORICO), key=lambda e: e[0], default=None)
    veiculo = (perto and perto[2].veiculo) or f.veiculo
    ref = (perto and perto[2].imovel) or next(iter(_REFERENCIA.findall((veiculo or "").upper())), None)
    linha.update(
        vista_codigo=f.codigo, veiculo_vista=(veiculo or "")[:120] or None, origem_vista=_origem(f.codigo, veiculo, nossos), corretores_vista=list(f.corretores),
        imovel_vista=ref, vista_data=f.data_cadastro)
    if perto:
        linha.update(vista_em=perto[1].isoformat(), minutos_diferenca=round((perto[1] - chegou).total_seconds() / 60))
    return linha


def _origem(codigo: str, veiculo: Optional[str], nossos: set[str]) -> str:
    v = (veiculo or "").lower()
    if codigo in nossos:
        return "nosso"
    if not v:
        return "sem_rotulo"
    return "senseys" if "senseys" in v else "lais" if "lais" in v or "laís" in v else "outro"


# ─── what is already known ───────────────────────────────────────────────


def _fatos(client: Any, org_id: str, momento: str, *, colunas: str, desde: Optional[datetime] = None) -> list[dict]:
    q = client.table(registro.T_VERIFICACOES).select(colunas).eq("org_id", org_id).eq("momento", momento)
    if desde is not None:
        q = q.gte("ocorrido_em", desde.isoformat())
    return list(q.order("ocorrido_em", desc=True).limit(1000).execute().data or [])


def _ja_comparados(client: Any, org_id: str, desde: datetime, agora: datetime) -> set[str]:
    out: set[str] = set()
    for r in _fatos(client, org_id, registro.MOMENTO_COMPARACAO, colunas="lead_id, resultado, ocorrido_em", desde=desde):
        em = registro.instante(r["ocorrido_em"])
        if r["resultado"] == registro.ENCONTRADO or (em and agora - em < REPETIR_APOS):
            out.add(str(r["lead_id"]))
    return out


def _portas(client: Any, org_id: str, ids: list[str]) -> dict[str, Optional[str]]:
    out: dict[str, Optional[str]] = {}
    for i in range(0, len(ids), 100):
        for r in client.table(registro.T_MUDANCAS).select("lead_id, porta").eq("org_id", org_id).in_("lead_id", ids[i:i + 100]).execute().data or []:
            out[str(r["lead_id"])] = r.get("porta")
    return out


COLUNAS_FATO = ("lead_id, resultado, origem_vista, veiculo_vista, corretores_vista, imovel_nosso, imovel_vista, minutos_diferenca, vista_data, "
                "vista_codigo, ocorrido_em")


def ultimas(client: Any, org_id: str, *, dias: int, agora: Optional[datetime] = None) -> list[dict]:
    """The latest comparison of each lead in the period, newest first."""
    vistos: dict[str, dict] = {}
    for r in _fatos(client, org_id, registro.MOMENTO_COMPARACAO, colunas=COLUNAS_FATO, desde=(agora or datetime.now(timezone.utc)) - timedelta(days=dias)):
        vistos.setdefault(str(r["lead_id"]), r)
    return list(vistos.values())


def resumir(linhas: Iterable[dict]) -> dict[str, Any]:
    """Counts of a set of comparisons: how many are in Vista, who put them there, on which brokers, and how late."""
    linhas = list(linhas)
    achados = [r for r in linhas if r["resultado"] != registro.NAO_ENCONTRADO]
    minutos = [r["minutos_diferenca"] for r in achados if r.get("minutos_diferenca") is not None]
    return {
        "encontrados": sum(r["resultado"] == registro.ENCONTRADO for r in linhas),
        "nao_encontrados": sum(r["resultado"] == registro.NAO_ENCONTRADO for r in linhas),
        "duvidosos": sum(r["resultado"] == registro.DUVIDOSO for r in linhas),
        "por_origem": dict(Counter(r.get("origem_vista") or "sem_rotulo" for r in achados)),
        "por_corretor": dict(Counter(c for r in achados for c in (r.get("corretores_vista") or ["nenhum"]))),
        "imovel_igual": sum(imovel_confere(r) is True for r in achados),
        "imovel_diferente": sum(imovel_confere(r) is False for r in achados),
        "minutos_mediana": round(median(minutos)) if minutos else None,
        "com_hora": len(minutos),
    }


def imovel_confere(r: dict) -> Optional[bool]:
    """None when either side names no imóvel."""
    a, b = r.get("imovel_nosso"), r.get("imovel_vista")
    return None if not a or not b else str(a).strip().upper() == str(b).strip().upper()


__all__ = ["DIAS_MAX", "DIAS_PADRAO", "LIMITE_DIARIO", "LIMITE_MAX", "LIMITE_PADRAO", "comparar", "imovel_confere", "resumir", "ultimas"]
