"""rev8: the sales dashboard (`GET /metricas`), computed from the EVENT LOG and nothing else (no history table of its own).

Pure (no I/O): `calcular` takes the folded cases and answers the whole body; the service loads the cases (a bounded number of batch reads).
Every number is a fact read off the events of a case (`Fatos`): when it was received, accepted, ended, how it ended, what each track did.
Days are SAO PAULO days (a case registered at 22:30 local belongs to that day even though UTC says tomorrow).

Definitions (the one sentence of each metric is in `projects/processos-venda-REV6.md` § rev8). A metric with nothing to measure is `null`,
never 0 standing in for "unknown"; a rate with a zero denominator is `null`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from statistics import median
from typing import Any, Callable, Iterable, Mapping, Optional
from zoneinfo import ZoneInfo

from noctusai_lib.domain.real_estate import processo_venda as pack

from app.modules.condominios.nomes import titulo_do_caso

from . import catalog, views
from .domain import Processo, balde_de_prazo, responsavel_atual

TZ = ZoneInfo("America/Sao_Paulo")
PERIODOS = ("30d", "90d", "12m", "tudo")
PADRAO = "90d"
TETO_CASOS = 1000                  # cases read per request (<= 10 batch trips of the log); past it the answer says `meta.truncado`
DIAS_PARADO = 7                     # an open case with no movement for this many days is "parado"
TOP_PARADOS = 10
_INTERNOS = ("acesso_", "financeiro_")    # events that are bookkeeping, not movement of the sale
_ETAPAS_DE_EVENTO = frozenset(t.chave for t in pack.TRILHAS)


def dia(iso: Optional[str]) -> Optional[date]:
    """The Sao Paulo calendar day of an ISO instant (None for a missing one)."""
    if not iso:
        return None
    return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(TZ).date()


def _instante(iso: str) -> datetime:
    return datetime.fromisoformat(str(iso).replace("Z", "+00:00"))


@dataclass(frozen=True)
class Janela:
    de: date
    ate: date

    def tem(self, d: Optional[date]) -> bool:
        return d is not None and self.de <= d <= self.ate

    def meses(self) -> list[str]:
        out, a = [], date(self.de.year, self.de.month, 1)
        while a <= self.ate:
            out.append(f"{a.year:04d}-{a.month:02d}")
            a = date(a.year + (a.month == 12), a.month % 12 + 1, 1)
        return out


def _meses_atras(d: date, n: int) -> date:
    m = d.year * 12 + (d.month - 1) - n
    return date(m // 12, m % 12 + 1, 1)


def janelas(periodo: str, hoje: date, primeiro: Optional[date]) -> tuple[Janela, Optional[Janela]]:
    """`(periodo, anterior)`: 30d/90d = the last N days INCLUDING today, the previous period = the N days right before; 12m = the 12 calendar
    months ending with the current one (the previous = the 12 before); tudo = from the first case on, nothing to compare with."""
    if periodo in ("30d", "90d"):
        n = int(periodo[:-1])
        de = hoje - timedelta(days=n - 1)
        return Janela(de, hoje), Janela(de - timedelta(days=n), de - timedelta(days=1))
    if periodo == "12m":
        de = _meses_atras(hoje, 11)
        return Janela(de, hoje), Janela(_meses_atras(de, 12), de - timedelta(days=1))
    return Janela(min(primeiro or hoje, hoje), hoje), None


@dataclass
class Fatos:
    """What the log says about one case, read once."""
    p: Processo
    recebida: Optional[str] = None            # proposta_registrada
    aceita: Optional[str] = None              # FIRST proposta_aceita (a case is accepted once; reopening does not undo it)
    negociou: bool = False                    # was in em_negociacao / contraproposta at some moment
    contrato_assinado: Optional[str] = None   # the purchase contract track reached `assinado`
    encerrada: Optional[str] = None           # the CURRENT conclusion (None unless the case is encerrado now: a reopened case is not concluded)
    perda: Optional[str] = None               # the CURRENT loss date (recusada / desistida / preterida / cancelado now)
    fim_trilha: dict[str, str] = field(default_factory=dict)   # track -> when it reached its final state (only tracks that are final now)
    ultimo_movimento: Optional[str] = None

    @property
    def valor(self) -> Optional[int]:
        return self.p.valor_proposto_centavos

    @property
    def status(self) -> Optional[dict[str, str]]:
        return views.status_do(self.p)


def fatos(p: Processo) -> Fatos:
    f = Fatos(p=p, recebida=p.criado_em)
    for e in p.eventos:
        d = e.data
        if not e.tipo.startswith(_INTERNOS):
            f.ultimo_movimento = e.em
        trilha = d.get("trilha")
        if trilha:
            if trilha in _ETAPAS_DE_EVENTO and "para" in d:
                if d["para"] in pack.trilha(trilha).estados_finais:
                    f.fim_trilha[trilha] = e.em
                else:
                    f.fim_trilha.pop(trilha, None)
                if trilha == "contrato" and d["para"] == "assinado" and f.contrato_assinado is None:
                    f.contrato_assinado = e.em
            continue
        if e.tipo == "proposta_aceita" and f.aceita is None:
            f.aceita = e.em
        if d.get("para") in ("em_negociacao", "contraproposta"):
            f.negociou = True
    if p.estado == "encerrado" and p.encerramento:
        f.encerrada = p.encerramento.get("em")
    elif p.terminal and p.cancelamento:
        f.perda = p.cancelamento.get("em")
    return f


def estado_em(p: Processo, antes_de: Optional[date]) -> tuple[Optional[str], Optional[int]]:
    """`(estado, valor)` of a case as it stood at the START of `antes_de` (None = now): the same `para` / `composicao` the fold reads, cut at the day."""
    estado, valor = None, None
    for e in p.eventos:
        if antes_de is not None and dia(e.em) >= antes_de:    # type: ignore[operator]
            break
        d = e.data
        if not d.get("trilha") and "para" in d:
            estado = d["para"]
        if isinstance(d.get("composicao"), dict):
            valor = d["composicao"].get("valor_proposto_centavos", valor)
    return estado, valor


def _bps(parte: int, total: int) -> Optional[int]:
    return None if total <= 0 else (parte * 20000 + total) // (2 * total)


def _mediana(valores: Iterable[float], casas: int = 1) -> Optional[float]:
    v = list(valores)
    return round(float(median(v)), casas) if v else None


def _dias(de: str, ate: str) -> float:
    return max(0.0, (_instante(ate) - _instante(de)).total_seconds() / 86400)


def _soma(fs: Iterable[Fatos]) -> int:
    return sum(f.valor or 0 for f in fs)


def _resumo(fs: list[Fatos], j: Janela, *, tabela: Mapping[str, Optional[int]], snapshot: Optional[date]) -> dict[str, Optional[int | float]]:
    """The resumo of ONE window. `snapshot` = the day the "value in ..." numbers are measured at the START of (None = now)."""
    coorte = [f for f in fs if j.tem(dia(f.recebida))]
    coorte_aceitas = [f for f in coorte if f.aceita]
    aceitas = [f for f in fs if f.aceita and j.tem(dia(f.aceita))]
    concluidas = [f for f in fs if f.encerrada and j.tem(dia(f.encerrada))]
    medido = any(d is not None and d <= j.ate for d in (dia(f.recebida) for f in fs))     # a window before the first case measured nothing: null
    neg = vendas = 0
    achou = False
    for f in fs:
        estado, valor = estado_em(f.p, snapshot)
        if estado is None:
            continue
        achou = True
        if estado in ("recebida", "em_avaliacao", "devolvida_ao_corretor", "em_negociacao", "contraproposta"):
            neg += valor or 0
        elif estado == "em_andamento":
            vendas += valor or 0
    descontos = []
    for f in aceitas:
        t = tabela.get(f.p.imovel_codigo or "")
        if t and t > 0 and f.p.composicao_final:
            descontos.append((t - int(f.p.composicao_final.get("valor_proposto_centavos") or 0)) * 10000 / t)
    return {
        "propostas_recebidas": len(coorte) if medido else None,
        "propostas_aceitas": len(aceitas) if medido else None,
        "taxa_aceite_bps": _bps(len(coorte_aceitas), len(coorte)),
        "valor_em_negociacao_centavos": neg if achou else None,
        "valor_em_vendas_centavos": vendas if achou else None,
        "vendas_concluidas": len(concluidas) if medido else None,
        "valor_vendido_centavos": _soma(concluidas) if concluidas else None,
        "dias_ate_aceite_mediana": _mediana(_dias(f.recebida, f.aceita) for f in aceitas if f.recebida and f.aceita),
        "dias_ate_conclusao_mediana": _mediana(_dias(f.aceita, f.encerrada) for f in concluidas if f.aceita and f.encerrada),
        "rodadas_mediana": _mediana(len(f.p.rodadas) for f in aceitas),
        "desconto_sobre_tabela_bps_mediana": (None if not descontos else int(round(median(descontos)))),
    }


def _par(atual: Mapping[str, Any], anterior: Optional[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    return {k: {"valor": v, "anterior": (anterior or {}).get(k)} for k, v in atual.items()}


def _item_status(codigo: str, qtd: int, valor: int) -> dict[str, Any]:
    return {"codigo": codigo, "rotulo": catalog.STATUS_ROTULO[codigo], "quantidade": qtd, "valor_centavos": valor}


def _grupo_de_origem(fs: list[Fatos]) -> dict[str, Any]:
    aceitas = [f for f in fs if f.aceita]
    return {"propostas": len(fs), "aceitas": len(aceitas), "taxa_aceite_bps": _bps(len(aceitas), len(fs)),
            "valor_aceito_centavos": sum(int((f.p.composicao_final or {}).get("valor_proposto_centavos") or 0) for f in aceitas),
            "vendas_concluidas": sum(1 for f in aceitas if f.encerrada)}


def por_origem(coorte: list[Fatos], imoveis: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """The cohort split by whose property it is: `proprio` (a property of ours), `parceiro` (a partner agency's property, with `parceiros` = the same
    numbers per agency) and `sem_imovel` (a sale registered before its property is in the system, e.g. a partnership not yet linked). Each case is
    in exactly one of the three; the agency is read off the property (`parceira`, migration 420), never kept on the case."""
    proprio: list[Fatos] = []
    parceiro: list[Fatos] = []
    sem_imovel: list[Fatos] = []
    por_parceira: dict[str, tuple[str, list[Fatos]]] = {}
    for f in coorte:
        if not f.p.imovel_codigo:
            sem_imovel.append(f)
            continue
        parceira = (imoveis.get(f.p.imovel_codigo) or {}).get("parceira")
        if parceira:
            parceiro.append(f)
            por_parceira.setdefault(str(parceira["id"]), (str(parceira.get("nome") or "Sem nome"), []))[1].append(f)
        else:
            proprio.append(f)
    parceiros = [{"id": pid, "nome": nome, **_grupo_de_origem(grupo)} for pid, (nome, grupo) in por_parceira.items()]
    parceiros.sort(key=lambda g: (-g["valor_aceito_centavos"], -g["propostas"], g["nome"]))
    return {"proprio": _grupo_de_origem(proprio), "parceiro": _grupo_de_origem(parceiro), "sem_imovel": _grupo_de_origem(sem_imovel), "parceiros": parceiros}


def calcular(processos: list[Processo], *, periodo: str, hoje: date, tabela: Mapping[str, Optional[int]], pessoas: Mapping[str, Mapping[str, Any]],
             imoveis: Mapping[str, Mapping[str, Any]], compradores: Callable[[list[str]], Mapping[str, str]]) -> dict[str, Any]:
    """The whole body of `GET /metricas` for the cases given (see the module docstring and § rev8 for each definition)."""
    fs = [fatos(p) for p in processos if p.existe]
    recebidas = [dia(f.recebida) for f in fs if f.recebida]
    j, ant = janelas(periodo, hoje, min((d for d in recebidas if d), default=None))
    atual = _resumo(fs, j, tabela=tabela, snapshot=None)
    anterior = _resumo(fs, ant, tabela=tabela, snapshot=j.de) if ant else None
    resumo = _par(atual, anterior)

    coorte = [f for f in fs if j.tem(dia(f.recebida))]
    funil = [("propostas", "Propostas recebidas", coorte),
             ("em_negociacao", "Em negociação", [f for f in coorte if f.negociou or f.aceita]),
             ("aceitas", "Aceitas", [f for f in coorte if f.aceita]),
             ("contrato_assinado", "Contrato assinado", [f for f in coorte if f.aceita and f.contrato_assinado]),
             ("concluidas", "Concluídas", [f for f in coorte if f.aceita and f.encerrada])]

    abertos = [f for f in fs if not f.p.terminal]
    por_status = {c: [0, 0] for c in catalog.STATUS_ABERTOS}
    for f in abertos:
        s = f.status
        if s and s["codigo"] in por_status:
            por_status[s["codigo"]][0] += 1
            por_status[s["codigo"]][1] += f.valor or 0

    meses = {m: {"mes": m, "recebidas": 0, "aceitas": 0, "concluidas": 0, "valor_aceito_centavos": 0} for m in j.meses()}
    for f in fs:
        for chave, instante in (("recebidas", f.recebida), ("aceitas", f.aceita), ("concluidas", f.encerrada)):
            d = dia(instante)
            if j.tem(d):
                linha = meses[f"{d.year:04d}-{d.month:02d}"]            # type: ignore[union-attr]
                linha[chave] += 1
                if chave == "aceitas":
                    linha["valor_aceito_centavos"] += int((f.p.composicao_final or {}).get("valor_proposto_centavos") or 0)

    etapas = [{"trilha": "proposta", "rotulo": catalog.rotulo_trilha("proposta"),
               "dias_mediana": _mediana(_dias(f.recebida, f.aceita) for f in fs if f.recebida and f.aceita and j.tem(dia(f.aceita))),
               "em_andamento": sum(1 for f in abertos if f.p.fase == "proposta")}]
    for t in pack.TRILHAS:
        feitas = [_dias(f.aceita, f.fim_trilha[t.chave]) for f in fs if f.aceita and t.chave in f.fim_trilha and j.tem(dia(f.fim_trilha[t.chave]))]
        etapas.append({"trilha": t.chave, "rotulo": catalog.rotulo_trilha(t.chave), "dias_mediana": _mediana(feitas),
                       "em_andamento": sum(1 for f in abertos if t.chave in f.p.trilhas and t.chave not in f.fim_trilha)})

    por_corretor: dict[str, dict[str, Any]] = {}
    for f in coorte:
        uid = f.p.corretor_user_id or ""
        c = por_corretor.setdefault(uid, {"user_id": uid or None, "nome": (pessoas.get(uid) or {}).get("nome") or "Sem nome", "propostas": 0,
                                          "aceitas": 0, "valor_aceito_centavos": 0})
        c["propostas"] += 1
        if f.aceita:
            c["aceitas"] += 1
            c["valor_aceito_centavos"] += int((f.p.composicao_final or {}).get("valor_proposto_centavos") or 0)
    corretores = sorted(({**c, "taxa_aceite_bps": _bps(c["aceitas"], c["propostas"])} for c in por_corretor.values()),
                        key=lambda c: (-c["valor_aceito_centavos"], -c["propostas"], c["nome"]))
    corretores = [{k: c[k] for k in ("user_id", "nome", "propostas", "aceitas", "taxa_aceite_bps", "valor_aceito_centavos")} for c in corretores]
    origem = por_origem(coorte, imoveis)

    perdas = []
    for codigo in catalog.PERDAS:
        perdas.append({"codigo": codigo, "rotulo": catalog.STATUS_ROTULO[codigo],
                       "quantidade": sum(1 for f in fs if f.perda and (f.status or {}).get("codigo") == codigo and j.tem(dia(f.perda)))})

    parados = []
    for f in abertos:
        d = dia(f.ultimo_movimento)
        if d is not None and (hoje - d).days >= DIAS_PARADO:
            parados.append((f, (hoje - d).days))
    parados.sort(key=lambda fd: (-fd[1], fd[0].p.id))
    nomes_dos_compradores = compradores(sorted({f.p.comprador_texto_id for f, _ in parados[:TOP_PARADOS] if f.p.comprador_texto_id})) if parados else {}
    parados_out = [{"processo_id": f.p.id, "imovel_titulo": titulo_do_caso(f.p.imovel_codigo, imoveis.get(f.p.imovel_codigo or "")),
                    "comprador_nome": nomes_dos_compradores.get(f.p.comprador_texto_id or ""), "status": f.status, "dias_sem_movimento": n}
                   for f, n in parados[:TOP_PARADOS]]

    prazos: dict[str, dict[str, Any]] = {}
    for f in abertos:                                  # whole org, no row cap: the same open cases the other numbers read
        uid = responsavel_atual(f.p)
        if not uid:
            continue
        linha = prazos.setdefault(uid, {"user_id": uid, "nome": (pessoas.get(uid) or {}).get("nome") or "Sem nome", "atrasados": 0, "hoje": 0,
                                        "proximos": 0, "depois": 0, "sem_prazo": 0, "total": 0})
        linha[balde_de_prazo(f.p, hoje)] += 1
        linha["total"] += 1
    prazos_das_pessoas = sorted(prazos.values(), key=lambda r: (-r["atrasados"], -r["total"], r["nome"]))

    return {
        "periodo": {"chave": periodo, "de": j.de.isoformat(), "ate": j.ate.isoformat()},
        "anterior": {"de": ant.de.isoformat(), "ate": ant.ate.isoformat()} if ant else None,
        "resumo": resumo,
        "funil": [{"codigo": c, "rotulo": r, "quantidade": len(l), "valor_centavos": _soma(l)} for c, r, l in funil],
        "por_status": [_item_status(c, q, v) for c, (q, v) in por_status.items()],
        "por_mes": list(meses.values()),
        "etapas": etapas,
        "corretores": corretores,
        "por_origem": origem,
        "perdas": perdas,
        "parados": parados_out,
        "prazos_das_pessoas": prazos_das_pessoas,
    }
