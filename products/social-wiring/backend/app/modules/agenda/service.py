"""Agenda + Tarefas domain service — every public method is ONE intent = ONE ``repo.aplicar`` call.

The link rule (Google Calendar ⇄ Google Tasks behaviour the owner asked for):
- an event created in a calendar with ``criar_tarefas`` gets its task in the owner's default list;
- a task WITH a date gets its event in the owner's default calendar (all-day when it has no time);
- they stay consistent: title/notes/date/time edits flow both ways, completing the task marks the event
  ``concluido_em``, deleting either deletes the other, clearing the task's date removes its event.
Both rows, the push-outbox rows for every active Google mirror and the ``agenda_eventos`` intent rows commit
in the same unit of work. Reminders are (re)planned through the ``NotificationScheduler`` seam after commit.
"""
from __future__ import annotations

import contextvars
import uuid
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable, Literal, Optional

from app.modules.agenda import lembretes as lem
from app.modules.agenda import recorrencia as rec
from app.modules.agenda.repo import AgendaRepo, agora as _agora_iso, novo_id

NS_SYNC = uuid.UUID("6f1d2c8a-4b0e-4d8e-9a51-0b7c1a2e3f40")

#: set by the Google pull while it applies a remote change: that mirror already has it, so no echo push to it
_VINCULO_DE_ORIGEM: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("agenda_vinculo_de_origem", default=None)

Escopo = Literal["todos", "este", "seguintes"]

CAMPOS_COMPROMISSO = (
    "titulo", "descricao", "local", "cor", "inicio", "fim", "dia_inteiro", "fuso", "rrule", "visibilidade",
    "disponibilidade", "lembretes", "conferencia_url", "conferencia_meet", "status", "calendario_id",
)
CAMPOS_TAREFA = (
    "titulo", "notas", "data", "hora", "fuso", "duracao_minutos", "favorita", "lembretes", "lista_id", "pai_id",
)


class AgendaErro(Exception):
    def __init__(self, status: int, detalhe: str) -> None:
        super().__init__(detalhe)
        self.status = status
        self.detalhe = detalhe


@dataclass(frozen=True)
class Ator:
    tipo: Literal["usuario", "agente", "sistema"]
    id: Optional[str]

    @property
    def origem(self) -> str:
        return {"usuario": "plataforma", "agente": "agente", "sistema": "sistema"}[self.tipo]

    @property
    def user_id(self) -> Optional[str]:
        return self.id if self.tipo == "usuario" else None


def id_sync(vinculo_id: str, compromisso_id: str) -> str:
    return str(uuid.uuid5(NS_SYNC, f"{vinculo_id}:{compromisso_id}"))


def _json(v: Any) -> Any:
    if isinstance(v, datetime):
        return rec.iso(v)
    if isinstance(v, (date, time)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, list):
        return [_json(x) for x in v]
    if isinstance(v, dict):
        return {k: _json(x) for k, x in v.items()}
    return v


class UnidadeDeTrabalho:
    """Collects the ops of ONE intent; ``commit`` sends them in a single ``agenda_aplicar``."""

    def __init__(self, svc: "AgendaService", org_id: str, ator: Ator, origem: Optional[str] = None) -> None:
        self.svc, self.org, self.ator = svc, str(org_id), ator
        self.origem = origem or ator.origem
        self.ops: list[dict] = []
        self.replanejar: list[tuple[str, str]] = []  # (entidade, id)

    def inserir(self, tabela: str, linha: dict) -> dict:
        linha = {"org_id": self.org, **linha}
        self.ops.append({"op": "inserir", "tabela": tabela, "linha": _json(linha)})
        return linha

    def atualizar(self, tabela: str, linha: dict, versao_esperada: Optional[int] = None) -> None:
        op = {"op": "atualizar", "tabela": tabela, "linha": _json({"org_id": self.org, **linha})}
        if versao_esperada is not None:
            op["versao_esperada"] = versao_esperada
        self.ops.append(op)

    def upsert(self, tabela: str, linha: dict) -> None:
        self.ops.append({"op": "upsert", "tabela": tabela, "linha": _json({"org_id": self.org, **linha})})

    def excluir(self, tabela: str, id_: str) -> None:
        self.ops.append({"op": "excluir", "tabela": tabela, "linha": {"org_id": self.org, "id": str(id_)}})

    def log(self, entidade: str, entidade_id: str, intencao: str, dados: Optional[dict] = None) -> None:
        self.inserir(
            "agenda_eventos",
            {
                "id": novo_id(),
                "entidade": entidade,
                "entidade_id": str(entidade_id),
                "intencao": intencao,
                "origem": self.origem,
                "ator_tipo": self.ator.tipo,
                "ator_id": self.ator.id,
                "dados": dados or {},
            },
        )

    def commit(self) -> None:
        self.svc.repo.aplicar(self.org, self.ops)
        for entidade, id_ in self.replanejar:
            self.svc.replanejar_lembretes(self.org, entidade, id_)


class AgendaService:
    def __init__(
        self,
        repo: AgendaRepo,
        scheduler: Optional[lem.NotificationScheduler] = None,
        *,
        relogio: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self.repo = repo
        self.scheduler = scheduler or lem.make_notification_scheduler()
        self.relogio = relogio

    # ── helpers ──────────────────────────────────────────────────────────────
    def uow(self, org_id: str, ator: Ator, origem: Optional[str] = None) -> UnidadeDeTrabalho:
        return UnidadeDeTrabalho(self, org_id, ator, origem)

    def _agora(self) -> str:
        return rec.iso(self.relogio())

    def _exigir(self, tabela: str, org: str, id_: str, nome: str) -> dict:
        row = self.repo.obter(tabela, org, id_)
        if row is None:
            raise AgendaErro(404, f"{nome} não encontrado")
        return row

    @staticmethod
    def _dono_ok(row: dict, ator: Ator) -> bool:
        if row.get("dono_tipo") == "org" or ator.tipo == "sistema":
            return True
        if ator.tipo != "usuario":
            return False
        return str(row.get("dono_user_id")) == str(ator.id)

    def _calendario(self, org: str, ator: Ator, cal_id: str) -> dict:
        cal = self._exigir("agenda_calendarios", org, cal_id, "calendário")
        if not self._dono_ok(cal, ator) or cal.get("arquivado_em"):
            raise AgendaErro(404, "calendário não encontrado")
        return cal

    def _lista(self, org: str, ator: Ator, lista_id: str) -> dict:
        lista = self._exigir("agenda_listas", org, lista_id, "lista")
        if not self._dono_ok(lista, ator) or lista.get("arquivada_em"):
            raise AgendaErro(404, "lista não encontrada")
        return lista

    def _compromisso(self, org: str, ator: Ator, cid: str) -> tuple[dict, dict]:
        c = self._exigir("agenda_compromissos", org, cid, "evento")
        if c.get("excluido_em"):
            raise AgendaErro(404, "evento não encontrado")
        cal = self._calendario(org, ator, c["calendario_id"])
        if c.get("visibilidade") == "privado" and not self._eh_dono_do_privado(c, cal, ator):
            raise AgendaErro(404, "evento não encontrado")
        return c, cal

    @staticmethod
    def _eh_dono_do_privado(c: dict, cal: dict, ator: Ator) -> bool:
        if ator.tipo == "sistema":
            return True
        return ator.tipo == "usuario" and str(ator.id) in {str(c.get("criado_por_id")), str(cal.get("dono_user_id"))}

    def _tarefa(self, org: str, ator: Ator, tid: str) -> tuple[dict, dict]:
        t = self._exigir("agenda_tarefas", org, tid, "tarefa")
        if t.get("excluida_em"):
            raise AgendaErro(404, "tarefa não encontrada")
        return t, self._lista(org, ator, t["lista_id"])

    # ── defaults ─────────────────────────────────────────────────────────────
    def garantir_padroes(self, org: str, ator: Ator) -> None:
        """The org's default calendar + list and (for a user) their own — created on first touch."""
        u = self.uow(org, Ator("sistema", None))
        donos: list[tuple[str, Optional[str]]] = [("org", None)]
        if ator.user_id:
            donos.append(("usuario", ator.user_id))
        for tabela, nomes, entidade, intencao in (
            ("agenda_calendarios", {"org": "Agenda da equipe", "usuario": "Minha agenda"}, "calendario", "calendario_criado"),
            ("agenda_listas", {"org": "Tarefas da equipe", "usuario": "Minhas tarefas"}, "lista", "lista_criada"),
        ):
            for dono_tipo, uid in donos:
                existentes = self.repo.listar(tabela, org, {"dono_tipo": dono_tipo, "dono_user_id": uid, "padrao": True})
                if existentes:
                    continue
                rid = novo_id()
                u.inserir(tabela, {
                    "id": rid, "dono_tipo": dono_tipo, "dono_user_id": uid, "nome": nomes[dono_tipo], "padrao": True,
                    "criado_por_tipo": "sistema", "criado_por_id": None, "versao": 1,
                    **({"cor": "#1a73e8" if dono_tipo == "org" else "#0b8043"} if tabela == "agenda_calendarios" else {}),
                })
                u.log(entidade, rid, intencao, {"padrao": True, "dono_tipo": dono_tipo})
        if u.ops:
            try:
                u.commit()
            except Exception:  # noqa: BLE001 — a concurrent first touch won the unique index; re-read wins
                if not self.repo.listar("agenda_calendarios", org, {"dono_tipo": "org", "padrao": True}):
                    raise

    def _padrao(self, tabela: str, org: str, dono_tipo: str, uid: Optional[str]) -> dict:
        rows = self.repo.listar(tabela, org, {"dono_tipo": dono_tipo, "dono_user_id": uid, "padrao": True})
        if not rows:
            self.garantir_padroes(org, Ator("usuario", uid) if uid else Ator("sistema", None))
            rows = self.repo.listar(tabela, org, {"dono_tipo": dono_tipo, "dono_user_id": uid, "padrao": True})
        return rows[0]

    def _lista_padrao_para(self, org: str, cal: dict) -> dict:
        return self._padrao("agenda_listas", org, cal["dono_tipo"], cal.get("dono_user_id"))

    def _calendario_padrao_para(self, org: str, lista: dict) -> dict:
        return self._padrao("agenda_calendarios", org, lista["dono_tipo"], lista.get("dono_user_id"))

    # ── calendars ────────────────────────────────────────────────────────────
    def listar_calendarios(self, org: str, ator: Ator) -> list[dict]:
        self.garantir_padroes(org, ator)
        rows = self.repo.listar("agenda_calendarios", org, ordem="created_at")
        return [r for r in rows if self._dono_ok(r, ator)]

    def criar_calendario(self, org: str, ator: Ator, dados: dict) -> dict:
        escopo = dados.pop("escopo", "usuario")
        if escopo == "usuario" and not ator.user_id:
            raise AgendaErro(422, "calendário pessoal exige um usuário")
        rid = novo_id()
        u = self.uow(org, ator)
        row = u.inserir("agenda_calendarios", {
            "id": rid, "dono_tipo": "org" if escopo == "org" else "usuario",
            "dono_user_id": None if escopo == "org" else ator.user_id, "padrao": False,
            "criado_por_tipo": ator.tipo, "criado_por_id": ator.id, "versao": 1, **dados,
        })
        u.log("calendario", rid, "calendario_criado", {"nome": dados.get("nome"), "escopo": escopo})
        u.commit()
        return self.repo.obter("agenda_calendarios", org, rid) or row

    def atualizar_calendario(self, org: str, ator: Ator, cal_id: str, mudancas: dict, versao: Optional[int]) -> dict:
        cal = self._calendario(org, ator, cal_id)
        u = self.uow(org, ator)
        u.atualizar("agenda_calendarios", {"id": cal_id, **mudancas, "versao": cal["versao"] + 1, "updated_at": self._agora()},
                    versao_esperada=versao if versao is not None else cal["versao"])
        u.log("calendario", cal_id, "calendario_alterado", {"campos": sorted(mudancas)})
        u.commit()
        return self.repo.obter("agenda_calendarios", org, cal_id)

    def arquivar_calendario(self, org: str, ator: Ator, cal_id: str) -> None:
        cal = self._calendario(org, ator, cal_id)
        if cal.get("padrao"):
            raise AgendaErro(409, "o calendário padrão não pode ser arquivado")
        u = self.uow(org, ator)
        u.atualizar("agenda_calendarios", {"id": cal_id, "arquivado_em": self._agora(), "versao": cal["versao"] + 1},
                    versao_esperada=cal["versao"])
        for v in self.repo.listar("agenda_google_vinculos", org, {"calendario_id": cal_id, "ativo": True}):
            u.atualizar("agenda_google_vinculos", {"id": v["id"], "ativo": False, "updated_at": self._agora()})
        u.log("calendario", cal_id, "calendario_arquivado")
        u.commit()

    # ── events: read ─────────────────────────────────────────────────────────
    def janela(self, org: str, ator: Ator, ini: datetime, fim: datetime, calendario_ids: Optional[list[str]] = None) -> dict:
        if fim <= ini:
            raise AgendaErro(422, "fim deve ser depois de inicio")
        if fim - ini > timedelta(days=62):
            raise AgendaErro(422, "janela máxima de 62 dias")
        cals = {c["id"]: c for c in self.listar_calendarios(org, ator)}
        alvo = [c for c in (calendario_ids or [k for k, c in cals.items() if c.get("visivel", True)]) if c in cals]
        rows = self.repo.compromissos_na_janela(org, alvo, ini, fim)
        rows = [r for r in rows if r.get("visibilidade") != "privado" or self._eh_dono_do_privado(r, cals[r["calendario_id"]], ator)]
        ocorr = rec.expandir(rows, ini, fim)
        ids = list({o.row["id"] for o in ocorr} | {str(o.row.get("serie_id")) for o in ocorr if o.row.get("serie_id")})
        convidados = self.repo.listar("agenda_compromisso_convidados", org, {"compromisso_id": ids}) if ids else []
        tarefas = self.repo.listar("agenda_tarefas", org, {"compromisso_id": ids}) if ids else []
        por_c: dict[str, list] = {}
        for g in convidados:
            por_c.setdefault(str(g["compromisso_id"]), []).append(g)
        tarefa_de = {str(t["compromisso_id"]): t["id"] for t in tarefas}
        itens = []
        for o in ocorr:
            d = o.como_dict()
            base = str(o.row.get("serie_id") or o.row["id"])
            d["convidados"] = por_c.get(str(o.row["id"])) or por_c.get(base, [])
            d["tarefa_id"] = tarefa_de.get(base)
            d["cor_efetiva"] = o.row.get("cor") or cals[o.row["calendario_id"]].get("cor")
            itens.append(d)
        return {"inicio": rec.iso(ini), "fim": rec.iso(fim), "itens": itens}

    def obter_compromisso(self, org: str, ator: Ator, cid: str) -> dict:
        c, _cal = self._compromisso(org, ator, cid)
        c["convidados"] = self.repo.listar("agenda_compromisso_convidados", org, {"compromisso_id": cid})
        tarefas = self.repo.listar("agenda_tarefas", org, {"compromisso_id": str(c.get("serie_id") or cid)})
        c["tarefa_id"] = tarefas[0]["id"] if tarefas else None
        c["google"] = [
            {"vinculo_id": m["vinculo_id"], "google_event_id": m["google_event_id"], "sincronizado_em": m["sincronizado_em"]}
            for m in self.repo.listar("agenda_compromisso_google", org, {"compromisso_id": cid})
        ]
        return c

    # ── events: normalization ────────────────────────────────────────────────
    def _normalizar_tempo(self, d: dict) -> dict:
        try:
            ini, fim = rec.parse_dt(d["inicio"]), rec.parse_dt(d["fim"])
            tz = rec.fuso(d.get("fuso") or "America/Sao_Paulo")
            d["rrule"] = rec.normalizar_rrule(d.get("rrule"))
        except rec.RecorrenciaInvalida as exc:
            raise AgendaErro(422, str(exc)) from exc
        if d.get("dia_inteiro"):
            li = ini.astimezone(tz).date()
            lf_dt = fim.astimezone(tz)
            lf = lf_dt.date() if lf_dt.time() == time(0) and lf_dt.date() > li else lf_dt.date() + timedelta(days=1)
            ini = datetime.combine(li, time(0), tzinfo=tz)
            fim = datetime.combine(max(lf, li + timedelta(days=1)), time(0), tzinfo=tz)
        if fim < ini:
            raise AgendaErro(422, "fim deve ser igual ou depois de inicio")
        d["inicio"], d["fim"] = rec.iso(ini), rec.iso(fim)
        d["termina_em"] = (lambda t: rec.iso(t) if t else None)(rec.termina_em(d))
        return d

    def _pendencias(self, u: UnidadeDeTrabalho, c: dict, operacao: str, enviar_convites: Optional[str],
                    calendario_id: Optional[str] = None, versao: Optional[int] = None) -> None:
        cal_id = calendario_id or c["calendario_id"]
        origem_vinculo = _VINCULO_DE_ORIGEM.get()
        for v in self.repo.listar("agenda_google_vinculos", u.org, {"calendario_id": cal_id, "ativo": True}):
            if v.get("direcao") == "receber" or str(v["id"]) == str(origem_vinculo):
                continue
            u.upsert("agenda_sync_pendencias", {
                "id": id_sync(v["id"], c["id"]), "vinculo_id": v["id"], "compromisso_id": c["id"],
                "operacao": operacao, "versao": versao if versao is not None else c.get("versao", 1),
                "enviar_convites": enviar_convites or v.get("enviar_convites") or "all",
                "status": "pendente", "tentativas": 0, "proxima_tentativa_em": self._agora(), "ultimo_erro": None,
                "updated_at": self._agora(),
            })

    def _gravar_convidados(self, u: UnidadeDeTrabalho, cid: str, convidados: list[dict], atuais: list[dict]) -> bool:
        por_email = {g["email"].lower(): g for g in atuais}
        novos = {g["email"].lower(): g for g in convidados}
        mudou = False
        for email, g in por_email.items():
            if email not in novos:
                u.excluir("agenda_compromisso_convidados", g["id"])
                mudou = True
        for email, g in novos.items():
            if email in por_email:
                atual = por_email[email]
                diff = {k: g[k] for k in ("nome", "user_id", "opcional", "organizador") if k in g and g[k] != atual.get(k)}
                if "resposta" in g and g["resposta"] != atual.get("resposta"):
                    diff["resposta"] = g["resposta"]
                    diff["respondido_em"] = self._agora()
                if diff:
                    u.atualizar("agenda_compromisso_convidados", {"id": atual["id"], **diff, "updated_at": self._agora()})
                    mudou = True
            else:
                u.inserir("agenda_compromisso_convidados", {
                    "id": novo_id(), "compromisso_id": cid, "email": g["email"], "nome": g.get("nome"),
                    "user_id": g.get("user_id"), "resposta": g.get("resposta") or "pendente",
                    "organizador": bool(g.get("organizador")), "opcional": bool(g.get("opcional")),
                })
                mudou = True
        return mudou

    @staticmethod
    def _tarefa_de(c: dict) -> dict:
        tz = rec.fuso(c.get("fuso") or "America/Sao_Paulo")
        ini, fim = rec.parse_dt(c["inicio"]), rec.parse_dt(c["fim"])
        li = ini.astimezone(tz)
        return {
            "titulo": c["titulo"], "notas": c.get("descricao"), "data": li.date().isoformat(),
            "hora": None if c.get("dia_inteiro") else li.time().replace(microsecond=0).isoformat(timespec="minutes"),
            "fuso": c.get("fuso") or "America/Sao_Paulo",
            "duracao_minutos": max(int((fim - ini).total_seconds() // 60), 1) if not c.get("dia_inteiro") else 30,
        }

    @staticmethod
    def _compromisso_de(t: dict) -> dict:
        tz = rec.fuso(t.get("fuso") or "America/Sao_Paulo")
        d = date.fromisoformat(str(t["data"]))
        if t.get("hora"):
            h = time.fromisoformat(str(t["hora"]))
            ini = datetime.combine(d, h, tzinfo=tz)
            return {"titulo": t["titulo"], "descricao": t.get("notas"), "inicio": rec.iso(ini),
                    "fim": rec.iso(ini + timedelta(minutes=int(t.get("duracao_minutos") or 30))),
                    "dia_inteiro": False, "fuso": t.get("fuso") or "America/Sao_Paulo"}
        ini = datetime.combine(d, time(0), tzinfo=tz)
        return {"titulo": t["titulo"], "descricao": t.get("notas"), "inicio": rec.iso(ini),
                "fim": rec.iso(ini + timedelta(days=1)), "dia_inteiro": True, "fuso": t.get("fuso") or "America/Sao_Paulo"}

    # ── events: write ────────────────────────────────────────────────────────
    def criar_compromisso(self, org: str, ator: Ator, dados: dict, *, enviar_convites: Optional[str] = None,
                          origem: Optional[str] = None, criar_tarefa: bool = True) -> dict:
        cal = self._calendario(org, ator, dados["calendario_id"])
        convidados = dados.pop("convidados", None) or []
        d = self._normalizar_tempo({"fuso": cal.get("fuso"), **dados})
        cid = novo_id()
        u = self.uow(org, ator, origem)
        c = u.inserir("agenda_compromissos", {
            "id": cid, **d, "excecoes": [], "criado_por_tipo": "google" if origem == "google" else ator.tipo,
            "criado_por_id": ator.id, "origem": origem or ator.origem, "versao": 1,
            "lembretes": d.get("lembretes") or [],
        })
        self._gravar_convidados(u, cid, convidados, [])
        u.log("compromisso", cid, "compromisso_criado", {"calendario_id": cal["id"], "recorrente": bool(d.get("rrule"))})
        if criar_tarefa and cal.get("criar_tarefas", True):
            lista = self._lista_padrao_para(org, cal)
            tid = novo_id()
            u.inserir("agenda_tarefas", {
                "id": tid, "lista_id": lista["id"], **self._tarefa_de(c), "compromisso_id": cid, "posicao": self._proxima_posicao(org, lista["id"], None),
                "favorita": False, "lembretes": [], "criado_por_tipo": c["criado_por_tipo"], "criado_por_id": ator.id, "versao": 1,
            })
            u.log("tarefa", tid, "tarefa_criada", {"lista_id": lista["id"], "de_compromisso": cid})
            u.log("tarefa", tid, "tarefa_vinculada", {"compromisso_id": cid})
        self._pendencias(u, c, "enviar", enviar_convites)
        u.replanejar.append(("compromisso", cid))
        u.commit()
        return self.obter_compromisso(org, ator, cid)

    def atualizar_compromisso(self, org: str, ator: Ator, cid: str, mudancas: dict, *, escopo: Escopo = "todos",
                              ocorrencia: Optional[str] = None, versao: Optional[int] = None,
                              enviar_convites: Optional[str] = None, origem: Optional[str] = None) -> dict:
        c, cal = self._compromisso(org, ator, cid)
        convidados = mudancas.pop("convidados", None)
        if "calendario_id" in mudancas and mudancas["calendario_id"] != c["calendario_id"]:
            self._calendario(org, ator, mudancas["calendario_id"])
        esperada = versao if versao is not None else c["versao"]
        if c.get("rrule") and escopo != "todos":
            if not ocorrencia:
                raise AgendaErro(422, "informe a ocorrência para editar 'este' ou 'seguintes'")
            orig = rec.parse_dt(ocorrencia)
            if not rec.eh_instancia(c, orig):
                raise AgendaErro(422, "ocorrência inexistente na série")
            return (self._alterar_ocorrencia if escopo == "este" else self._dividir_serie)(
                org, ator, c, orig, mudancas, convidados, esperada, enviar_convites, origem)
        u = self.uow(org, ator, origem)
        novo = {**c, **mudancas}
        so_tempo = set(mudancas) <= {"inicio", "fim"}
        if {"inicio", "fim", "dia_inteiro", "fuso", "rrule"} & set(mudancas):
            if c.get("rrule") and "inicio" in mudancas and "fim" not in mudancas:
                novo["fim"] = rec.iso(rec.parse_dt(mudancas["inicio"]) + (rec.parse_dt(c["fim"]) - rec.parse_dt(c["inicio"])))
            novo = self._normalizar_tempo(novo)
        linha = {k: novo[k] for k in (*CAMPOS_COMPROMISSO, "termina_em", "excecoes") if k in novo and novo[k] != c.get(k)}
        linha.update({"id": cid, "versao": c["versao"] + 1, "updated_at": self._agora()})
        u.atualizar("agenda_compromissos", linha, versao_esperada=esperada)
        novo["versao"] = c["versao"] + 1
        mudou_conv = False
        if convidados is not None:
            mudou_conv = self._gravar_convidados(u, cid, convidados, self.repo.listar("agenda_compromisso_convidados", org, {"compromisso_id": cid}))
            if mudou_conv:
                u.log("compromisso", cid, "convidados_alterados", {"total": len(convidados)})
        u.log("compromisso", cid, "compromisso_movido" if so_tempo else "compromisso_alterado", {"campos": sorted(set(linha) - {"id", "versao", "updated_at"})})
        self._sincronizar_tarefa_do_compromisso(u, org, novo)
        if "calendario_id" in linha:
            self._pendencias(u, c, "excluir", enviar_convites, calendario_id=c["calendario_id"], versao=novo["versao"])
        self._pendencias(u, novo, "enviar", enviar_convites)
        u.replanejar.append(("compromisso", cid))
        u.commit()
        return self.obter_compromisso(org, ator, cid)

    def _sincronizar_tarefa_do_compromisso(self, u: UnidadeDeTrabalho, org: str, c: dict) -> None:
        for t in self.repo.listar("agenda_tarefas", org, {"compromisso_id": c["id"]}):
            alvo = self._tarefa_de(c)
            diff = {k: v for k, v in alvo.items() if str(v) != str(t.get(k)) and not (k == "hora" and _mesma_hora(v, t.get(k)))}
            if c.get("dia_inteiro"):
                diff.pop("duracao_minutos", None)
            if diff:
                u.atualizar("agenda_tarefas", {"id": t["id"], **diff, "versao": t["versao"] + 1, "updated_at": self._agora()},
                            versao_esperada=t["versao"])
                u.log("tarefa", t["id"], "tarefa_alterada", {"campos": sorted(diff), "por_compromisso": c["id"]})
                u.replanejar.append(("tarefa", t["id"]))

    def _alterar_ocorrencia(self, org, ator, serie, orig, mudancas, convidados, esperada, enviar_convites, origem):
        u = self.uow(org, ator, origem)
        dur = rec.parse_dt(serie["fim"]) - rec.parse_dt(serie["inicio"])
        existentes = [r for r in self.repo.listar("agenda_compromissos", org, {"serie_id": serie["id"]})
                      if rec.parse_dt(r["original_inicio"]) == orig]
        if existentes:
            ov = existentes[0]
            novo = self._normalizar_tempo({**ov, **mudancas, "rrule": None})
            linha = {k: novo[k] for k in (*CAMPOS_COMPROMISSO, "termina_em") if k in novo and novo[k] != ov.get(k)}
            u.atualizar("agenda_compromissos", {"id": ov["id"], **linha, "versao": ov["versao"] + 1, "updated_at": self._agora()},
                        versao_esperada=ov["versao"])
            oid, versao_ov = ov["id"], ov["versao"] + 1
        else:
            base = {k: serie.get(k) for k in CAMPOS_COMPROMISSO}
            base.update({"inicio": rec.iso(orig), "fim": rec.iso(orig + dur), "rrule": None})
            novo = self._normalizar_tempo({**base, **mudancas, "rrule": None})
            oid, versao_ov = novo_id(), 1
            u.inserir("agenda_compromissos", {
                "id": oid, **{k: novo.get(k) for k in (*CAMPOS_COMPROMISSO, "termina_em")}, "rrule": None,
                "excecoes": [], "serie_id": serie["id"], "original_inicio": rec.iso(orig),
                "criado_por_tipo": serie["criado_por_tipo"], "criado_por_id": serie.get("criado_por_id"),
                "origem": origem or ator.origem, "versao": 1,
            })
        if convidados is not None:
            self._gravar_convidados(u, oid, convidados, self.repo.listar("agenda_compromisso_convidados", org, {"compromisso_id": oid}))
        u.log("compromisso", serie["id"], "ocorrencia_alterada", {"ocorrencia": rec.iso(orig), "override_id": oid})
        self._pendencias(u, {"id": oid, "calendario_id": serie["calendario_id"], "versao": versao_ov}, "enviar", enviar_convites)
        u.replanejar.append(("compromisso", serie["id"]))
        u.commit()
        return self.obter_compromisso(org, ator, oid)

    def _dividir_serie(self, org, ator, serie, orig, mudancas, convidados, esperada, enviar_convites, origem):
        """'este e os seguintes': the old series ends before ``orig``; a new series starts at it."""
        u = self.uow(org, ator, origem)
        corte = rec.cortar_ate(serie["rrule"], orig)
        antigo = self._normalizar_tempo({**serie, "rrule": corte})
        u.atualizar("agenda_compromissos", {"id": serie["id"], "rrule": antigo["rrule"], "termina_em": antigo["termina_em"],
                                            "versao": serie["versao"] + 1, "updated_at": self._agora()}, versao_esperada=esperada)
        dur = rec.parse_dt(serie["fim"]) - rec.parse_dt(serie["inicio"])
        base = {k: serie.get(k) for k in CAMPOS_COMPROMISSO}
        base.update({"inicio": rec.iso(orig), "fim": rec.iso(orig + dur),
                     "rrule": rec.restante(serie["rrule"], rec.parse_dt(serie["inicio"]), serie.get("fuso") or "UTC", orig)})
        if "inicio" in mudancas and "fim" not in mudancas:
            mudancas["fim"] = rec.iso(rec.parse_dt(mudancas["inicio"]) + dur)
        novo = self._normalizar_tempo({**base, **mudancas})
        nid = novo_id()
        u.inserir("agenda_compromissos", {
            "id": nid, **{k: novo.get(k) for k in (*CAMPOS_COMPROMISSO, "termina_em")},
            "excecoes": [x for x in (serie.get("excecoes") or []) if rec.parse_dt(x) >= orig],
            "criado_por_tipo": serie["criado_por_tipo"], "criado_por_id": serie.get("criado_por_id"),
            "origem": origem or ator.origem, "versao": 1,
        })
        atuais = self.repo.listar("agenda_compromisso_convidados", org, {"compromisso_id": serie["id"]})
        self._gravar_convidados(u, nid, convidados if convidados is not None else atuais, [])
        u.log("compromisso", serie["id"], "serie_dividida", {"a_partir_de": rec.iso(orig), "nova_serie_id": nid})
        u.log("compromisso", nid, "compromisso_criado", {"de_serie": serie["id"]})
        self._pendencias(u, {**serie, "versao": serie["versao"] + 1}, "enviar", enviar_convites)
        self._pendencias(u, {**novo, "id": nid, "versao": 1}, "enviar", enviar_convites)
        u.replanejar += [("compromisso", serie["id"]), ("compromisso", nid)]
        u.commit()
        return self.obter_compromisso(org, ator, nid)

    def excluir_compromisso(self, org: str, ator: Ator, cid: str, *, escopo: Escopo = "todos",
                            ocorrencia: Optional[str] = None, enviar_convites: Optional[str] = None,
                            origem: Optional[str] = None, excluir_tarefa: bool = True) -> None:
        c, _cal = self._compromisso(org, ator, cid)
        u = self.uow(org, ator, origem)
        agora = self._agora()
        if c.get("serie_id") and escopo == "este":
            # deleting an override = cancelling that instance on the series
            serie = self._exigir("agenda_compromissos", org, c["serie_id"], "série")
            u.atualizar("agenda_compromissos", {"id": c["id"], "excluido_em": agora, "versao": c["versao"] + 1})
            u.atualizar("agenda_compromissos", {"id": serie["id"], "excecoes": [*(serie.get("excecoes") or []), c["original_inicio"]],
                                                "versao": serie["versao"] + 1, "updated_at": agora}, versao_esperada=serie["versao"])
            u.log("compromisso", serie["id"], "ocorrencia_excluida", {"ocorrencia": c["original_inicio"]})
            self._pendencias(u, {**serie, "versao": serie["versao"] + 1}, "enviar", enviar_convites)
            u.replanejar.append(("compromisso", serie["id"]))
            u.commit()
            return
        if c.get("rrule") and escopo in ("este", "seguintes"):
            if not ocorrencia:
                raise AgendaErro(422, "informe a ocorrência")
            orig = rec.parse_dt(ocorrencia)
            if not rec.eh_instancia(c, orig):
                raise AgendaErro(422, "ocorrência inexistente na série")
            if escopo == "este":
                u.atualizar("agenda_compromissos", {"id": cid, "excecoes": [*(c.get("excecoes") or []), rec.iso(orig)],
                                                    "versao": c["versao"] + 1, "updated_at": agora}, versao_esperada=c["versao"])
                for ov in self.repo.listar("agenda_compromissos", org, {"serie_id": cid}):
                    if rec.parse_dt(ov["original_inicio"]) == orig:
                        u.atualizar("agenda_compromissos", {"id": ov["id"], "excluido_em": agora, "versao": ov["versao"] + 1})
                u.log("compromisso", cid, "ocorrencia_excluida", {"ocorrencia": rec.iso(orig)})
            else:
                novo = self._normalizar_tempo({**c, "rrule": rec.cortar_ate(c["rrule"], orig)})
                u.atualizar("agenda_compromissos", {"id": cid, "rrule": novo["rrule"], "termina_em": novo["termina_em"],
                                                    "versao": c["versao"] + 1, "updated_at": agora}, versao_esperada=c["versao"])
                for ov in self.repo.listar("agenda_compromissos", org, {"serie_id": cid}):
                    if rec.parse_dt(ov["original_inicio"]) >= orig:
                        u.atualizar("agenda_compromissos", {"id": ov["id"], "excluido_em": agora, "versao": ov["versao"] + 1})
                u.log("compromisso", cid, "serie_dividida", {"terminada_antes_de": rec.iso(orig)})
            self._pendencias(u, {**c, "versao": c["versao"] + 1}, "enviar", enviar_convites)
            u.replanejar.append(("compromisso", cid))
            u.commit()
            return
        self._excluir_compromisso_inteiro(u, org, c, agora, enviar_convites, excluir_tarefa)
        u.commit()

    def _excluir_compromisso_inteiro(self, u, org, c, agora, enviar_convites, excluir_tarefa, pular_tarefa: Optional[str] = None):
        u.atualizar("agenda_compromissos", {"id": c["id"], "excluido_em": agora, "versao": c["versao"] + 1, "updated_at": agora},
                    versao_esperada=c["versao"])
        for ov in self.repo.listar("agenda_compromissos", org, {"serie_id": c["id"]}):
            u.atualizar("agenda_compromissos", {"id": ov["id"], "excluido_em": agora, "versao": ov["versao"] + 1})
        u.log("compromisso", c["id"], "compromisso_excluido")
        for t in self.repo.listar("agenda_tarefas", org, {"compromisso_id": c["id"]}):
            if t["id"] == pular_tarefa:
                continue  # the caller is already writing this task in the same unit of work
            if excluir_tarefa:
                u.atualizar("agenda_tarefas", {"id": t["id"], "excluida_em": agora, "versao": t["versao"] + 1}, versao_esperada=t["versao"])
                u.log("tarefa", t["id"], "tarefa_excluida", {"por_compromisso": c["id"]})
            else:
                u.atualizar("agenda_tarefas", {"id": t["id"], "compromisso_id": None, "versao": t["versao"] + 1}, versao_esperada=t["versao"])
                u.log("tarefa", t["id"], "tarefa_desvinculada", {"compromisso_id": c["id"]})
            u.replanejar.append(("tarefa", t["id"]))
        self._pendencias(u, {**c, "versao": c["versao"] + 1}, "excluir", enviar_convites)
        u.replanejar.append(("compromisso", c["id"]))

    def responder_rsvp(self, org: str, ator: Ator, cid: str, resposta: str, email: Optional[str] = None) -> dict:
        c, _cal = self._compromisso(org, ator, cid)
        convidados = self.repo.listar("agenda_compromisso_convidados", org, {"compromisso_id": cid})
        alvo = next((g for g in convidados if ator.user_id and str(g.get("user_id")) == str(ator.user_id)), None)
        if alvo is None and email:
            alvo = next((g for g in convidados if g["email"].lower() == email.lower()), None)
        if alvo is None:
            raise AgendaErro(403, "você não é convidado deste evento")
        u = self.uow(org, ator)
        u.atualizar("agenda_compromisso_convidados", {"id": alvo["id"], "resposta": resposta, "respondido_em": self._agora(),
                                                      "updated_at": self._agora()})
        u.atualizar("agenda_compromissos", {"id": cid, "versao": c["versao"] + 1, "updated_at": self._agora()}, versao_esperada=c["versao"])
        u.log("convidado", alvo["id"], "rsvp_respondido", {"compromisso_id": cid, "resposta": resposta})
        self._pendencias(u, {**c, "versao": c["versao"] + 1}, "enviar", "none")
        u.replanejar.append(("compromisso", cid))
        u.commit()
        return self.obter_compromisso(org, ator, cid)

    # ── lists ────────────────────────────────────────────────────────────────
    def listar_listas(self, org: str, ator: Ator) -> list[dict]:
        self.garantir_padroes(org, ator)
        return [r for r in self.repo.listar("agenda_listas", org, ordem="posicao") if self._dono_ok(r, ator)]

    def criar_lista(self, org: str, ator: Ator, nome: str, escopo: str) -> dict:
        if escopo == "usuario" and not ator.user_id:
            raise AgendaErro(422, "lista pessoal exige um usuário")
        rid = novo_id()
        u = self.uow(org, ator)
        u.inserir("agenda_listas", {"id": rid, "dono_tipo": escopo, "dono_user_id": ator.user_id if escopo == "usuario" else None,
                                    "nome": nome, "posicao": len(self.repo.listar("agenda_listas", org)), "padrao": False,
                                    "criado_por_tipo": ator.tipo, "criado_por_id": ator.id, "versao": 1})
        u.log("lista", rid, "lista_criada", {"nome": nome, "escopo": escopo})
        u.commit()
        return self.repo.obter("agenda_listas", org, rid)

    def atualizar_lista(self, org: str, ator: Ator, lista_id: str, mudancas: dict) -> dict:
        lista = self._lista(org, ator, lista_id)
        u = self.uow(org, ator)
        u.atualizar("agenda_listas", {"id": lista_id, **mudancas, "versao": lista["versao"] + 1, "updated_at": self._agora()},
                    versao_esperada=lista["versao"])
        u.log("lista", lista_id, "lista_alterada", {"campos": sorted(mudancas)})
        u.commit()
        return self.repo.obter("agenda_listas", org, lista_id)

    def arquivar_lista(self, org: str, ator: Ator, lista_id: str) -> None:
        lista = self._lista(org, ator, lista_id)
        if lista.get("padrao"):
            raise AgendaErro(409, "a lista padrão não pode ser arquivada")
        u = self.uow(org, ator)
        u.atualizar("agenda_listas", {"id": lista_id, "arquivada_em": self._agora(), "versao": lista["versao"] + 1},
                    versao_esperada=lista["versao"])
        u.log("lista", lista_id, "lista_arquivada")
        u.commit()

    # ── tasks ────────────────────────────────────────────────────────────────
    def _proxima_posicao(self, org: str, lista_id: str, pai_id: Optional[str]) -> float:
        irmas = self.repo.listar("agenda_tarefas", org, {"lista_id": lista_id, "pai_id": pai_id})
        return (max((float(t.get("posicao") or 0) for t in irmas), default=0.0)) + 1024.0

    def listar_tarefas(self, org: str, ator: Ator, lista_id: str, incluir_concluidas: bool = False) -> list[dict]:
        self._lista(org, ator, lista_id)
        rows = self.repo.listar("agenda_tarefas", org, {"lista_id": lista_id})
        if not incluir_concluidas:
            rows = [r for r in rows if not r.get("concluida_em")]
        rows.sort(key=lambda r: (r.get("concluida_em") is not None, float(r.get("posicao") or 0)))
        return rows

    def tarefas_por_dia(self, org: str, ator: Ator, de: date, ate: date, incluir_concluidas: bool = True) -> dict:
        if ate < de or (ate - de).days > 62:
            raise AgendaErro(422, "intervalo de datas inválido (máx. 62 dias)")
        listas = {lst["id"] for lst in self.listar_listas(org, ator)}
        dias: dict[str, list] = {}
        sem_data = []
        for t in self.repo.listar("agenda_tarefas", org):
            if t["lista_id"] not in listas or (t.get("concluida_em") and not incluir_concluidas):
                continue
            if not t.get("data"):
                sem_data.append(t)
                continue
            d = date.fromisoformat(str(t["data"]))
            if de <= d <= ate:
                dias.setdefault(d.isoformat(), []).append(t)
        for v in dias.values():
            v.sort(key=lambda t: (t.get("hora") is None, str(t.get("hora") or ""), float(t.get("posicao") or 0)))
        return {"dias": [{"data": k, "tarefas": dias[k]} for k in sorted(dias)], "sem_data": sem_data}

    def obter_tarefa(self, org: str, ator: Ator, tid: str) -> dict:
        t, _ = self._tarefa(org, ator, tid)
        t["subtarefas"] = sorted(self.repo.listar("agenda_tarefas", org, {"pai_id": tid}), key=lambda r: float(r.get("posicao") or 0))
        return t

    def _validar_tarefa(self, d: dict) -> None:
        if d.get("hora") and not d.get("data"):
            raise AgendaErro(422, "hora exige data")

    def criar_tarefa(self, org: str, ator: Ator, dados: dict) -> dict:
        lista = self._lista(org, ator, dados["lista_id"])
        if dados.get("pai_id"):
            pai, _ = self._tarefa(org, ator, dados["pai_id"])
            if pai["lista_id"] != lista["id"]:
                raise AgendaErro(422, "subtarefa deve ficar na lista da tarefa mãe")
        self._validar_tarefa(dados)
        tid = novo_id()
        u = self.uow(org, ator)
        t = u.inserir("agenda_tarefas", {
            "id": tid, "fuso": "America/Sao_Paulo", "duracao_minutos": 30, "favorita": False, "lembretes": [],
            **dados, "posicao": self._proxima_posicao(org, lista["id"], dados.get("pai_id")), "compromisso_id": None,
            "criado_por_tipo": ator.tipo, "criado_por_id": ator.id, "versao": 1,
        })
        u.log("tarefa", tid, "tarefa_criada", {"lista_id": lista["id"], "com_data": bool(dados.get("data"))})
        if t.get("data"):
            self._criar_compromisso_da_tarefa(u, org, ator, t, lista)
        u.replanejar.append(("tarefa", tid))
        u.commit()
        return self.obter_tarefa(org, ator, tid)

    def _criar_compromisso_da_tarefa(self, u, org, ator, t, lista) -> str:
        cal = self._calendario_padrao_para(org, lista)
        cid = novo_id()
        d = self._normalizar_tempo({**self._compromisso_de(t), "calendario_id": cal["id"], "rrule": None})
        c = u.inserir("agenda_compromissos", {
            "id": cid, **d, "excecoes": [], "visibilidade": "padrao", "disponibilidade": "livre" if d["dia_inteiro"] else "ocupado",
            "lembretes": [], "status": "confirmado", "conferencia_meet": False, "concluido_em": t.get("concluida_em"),
            "criado_por_tipo": ator.tipo, "criado_por_id": ator.id, "origem": "tarefa", "versao": 1,
        })
        u.atualizar("agenda_tarefas", {"id": t["id"], "compromisso_id": cid})
        u.log("compromisso", cid, "compromisso_criado", {"calendario_id": cal["id"], "de_tarefa": t["id"]})
        u.log("tarefa", t["id"], "tarefa_vinculada", {"compromisso_id": cid})
        self._pendencias(u, c, "enviar", None)
        return cid

    def atualizar_tarefa(self, org: str, ator: Ator, tid: str, mudancas: dict, versao: Optional[int] = None) -> dict:
        t, lista = self._tarefa(org, ator, tid)
        if "lista_id" in mudancas and mudancas["lista_id"] != t["lista_id"]:
            lista = self._lista(org, ator, mudancas["lista_id"])
            mudancas.setdefault("pai_id", None)
        novo = {**t, **mudancas}
        self._validar_tarefa(novo)
        u = self.uow(org, ator)
        linha = {k: v for k, v in mudancas.items() if str(v) != str(t.get(k))}
        if not linha:
            return self.obter_tarefa(org, ator, tid)
        u.atualizar("agenda_tarefas", {"id": tid, **linha, "versao": t["versao"] + 1, "updated_at": self._agora()},
                    versao_esperada=versao if versao is not None else t["versao"])
        u.log("tarefa", tid, "tarefa_alterada", {"campos": sorted(linha)})
        self._sincronizar_compromisso_da_tarefa(u, org, ator, t, novo, lista)
        u.replanejar.append(("tarefa", tid))
        u.commit()
        return self.obter_tarefa(org, ator, tid)

    def _sincronizar_compromisso_da_tarefa(self, u, org, ator, antes, depois, lista) -> None:
        cid = antes.get("compromisso_id")
        if not depois.get("data"):
            if cid:
                c = self.repo.obter("agenda_compromissos", org, cid)
                if c and not c.get("excluido_em"):
                    self._excluir_compromisso_inteiro(u, org, c, self._agora(), None, excluir_tarefa=False, pular_tarefa=antes["id"])
                    u.log("tarefa", antes["id"], "tarefa_desvinculada", {"compromisso_id": cid})
                u.atualizar("agenda_tarefas", {"id": antes["id"], "compromisso_id": None})
            return
        if not cid:
            self._criar_compromisso_da_tarefa(u, org, ator, depois, lista)
            return
        c = self.repo.obter("agenda_compromissos", org, cid)
        if not c or c.get("excluido_em"):
            self._criar_compromisso_da_tarefa(u, org, ator, depois, lista)
            return
        alvo = self._compromisso_de(depois)
        if c.get("rrule"):
            # a series keeps its own duration/rule; the task only moves its start
            alvo["fim"] = rec.iso(rec.parse_dt(alvo["inicio"]) + (rec.parse_dt(c["fim"]) - rec.parse_dt(c["inicio"])))
        novo = self._normalizar_tempo({**c, **alvo})
        diff = {k: novo[k] for k in ("titulo", "descricao", "inicio", "fim", "dia_inteiro", "fuso", "termina_em") if novo.get(k) != c.get(k)}
        if diff:
            u.atualizar("agenda_compromissos", {"id": cid, **diff, "versao": c["versao"] + 1, "updated_at": self._agora()},
                        versao_esperada=c["versao"])
            u.log("compromisso", cid, "compromisso_alterado", {"campos": sorted(diff), "por_tarefa": antes["id"]})
            self._pendencias(u, {**c, "versao": c["versao"] + 1}, "enviar", None)
            u.replanejar.append(("compromisso", cid))

    def concluir_tarefa(self, org: str, ator: Ator, tid: str, concluida: bool) -> dict:
        t, _ = self._tarefa(org, ator, tid)
        if bool(t.get("concluida_em")) == concluida:
            return self.obter_tarefa(org, ator, tid)
        agora = self._agora() if concluida else None
        u = self.uow(org, ator)
        u.atualizar("agenda_tarefas", {"id": tid, "concluida_em": agora, "versao": t["versao"] + 1, "updated_at": self._agora()},
                    versao_esperada=t["versao"])
        u.log("tarefa", tid, "tarefa_concluida" if concluida else "tarefa_reaberta")
        if concluida:
            for sub in self.repo.listar("agenda_tarefas", org, {"pai_id": tid}):
                if not sub.get("concluida_em"):
                    u.atualizar("agenda_tarefas", {"id": sub["id"], "concluida_em": agora, "versao": sub["versao"] + 1},
                                versao_esperada=sub["versao"])
                    u.log("tarefa", sub["id"], "tarefa_concluida", {"por_mae": tid})
                    u.replanejar.append(("tarefa", sub["id"]))
        if t.get("compromisso_id"):
            c = self.repo.obter("agenda_compromissos", org, t["compromisso_id"])
            if c and not c.get("excluido_em"):
                u.atualizar("agenda_compromissos", {"id": c["id"], "concluido_em": agora, "versao": c["versao"] + 1,
                                                    "updated_at": self._agora()}, versao_esperada=c["versao"])
                u.log("compromisso", c["id"], "compromisso_alterado", {"campos": ["concluido_em"], "por_tarefa": tid})
                self._pendencias(u, {**c, "versao": c["versao"] + 1}, "enviar", "none")
        u.replanejar.append(("tarefa", tid))
        u.commit()
        return self.obter_tarefa(org, ator, tid)

    def reordenar_tarefa(self, org: str, ator: Ator, tid: str, *, depois_de: Optional[str], lista_id: Optional[str] = None,
                         pai_id: Optional[str] = "__manter__") -> dict:
        """Place ``tid`` right after ``depois_de`` (None = first) inside (lista, pai). Fractional position: one row write."""
        t, _ = self._tarefa(org, ator, tid)
        destino = lista_id or t["lista_id"]
        self._lista(org, ator, destino)
        pai = t.get("pai_id") if pai_id == "__manter__" else pai_id
        if pai == tid:
            raise AgendaErro(422, "uma tarefa não pode ser subtarefa de si mesma")
        if pai:
            mae, _ = self._tarefa(org, ator, pai)
            if mae["lista_id"] != destino:
                raise AgendaErro(422, "subtarefa deve ficar na lista da tarefa mãe")
        irmas = sorted((r for r in self.repo.listar("agenda_tarefas", org, {"lista_id": destino, "pai_id": pai}) if r["id"] != tid),
                       key=lambda r: float(r.get("posicao") or 0))
        if depois_de is None:
            pos = (float(irmas[0]["posicao"]) - 1024.0) if irmas else 1024.0
        else:
            idx = next((i for i, r in enumerate(irmas) if r["id"] == depois_de), None)
            if idx is None:
                raise AgendaErro(422, "depois_de não é irmã na lista/nível de destino")
            a = float(irmas[idx]["posicao"])
            pos = (a + float(irmas[idx + 1]["posicao"])) / 2 if idx + 1 < len(irmas) else a + 1024.0
        u = self.uow(org, ator)
        u.atualizar("agenda_tarefas", {"id": tid, "posicao": pos, "lista_id": destino, "pai_id": pai, "versao": t["versao"] + 1,
                                       "updated_at": self._agora()}, versao_esperada=t["versao"])
        u.log("tarefa", tid, "tarefa_reordenada", {"lista_id": destino, "pai_id": pai, "depois_de": depois_de})
        u.commit()
        return self.obter_tarefa(org, ator, tid)

    def excluir_tarefa(self, org: str, ator: Ator, tid: str) -> None:
        t, _ = self._tarefa(org, ator, tid)
        agora = self._agora()
        u = self.uow(org, ator)
        alvo = [t, *self.repo.listar("agenda_tarefas", org, {"pai_id": tid})]
        for x in alvo:
            u.atualizar("agenda_tarefas", {"id": x["id"], "excluida_em": agora, "versao": x["versao"] + 1}, versao_esperada=x["versao"])
            u.log("tarefa", x["id"], "tarefa_excluida")
            u.replanejar.append(("tarefa", x["id"]))
            if x.get("compromisso_id"):
                c = self.repo.obter("agenda_compromissos", org, x["compromisso_id"])
                if c and not c.get("excluido_em"):
                    u.atualizar("agenda_compromissos", {"id": c["id"], "excluido_em": agora, "versao": c["versao"] + 1,
                                                        "updated_at": agora}, versao_esperada=c["versao"])
                    u.log("compromisso", c["id"], "compromisso_excluido", {"por_tarefa": x["id"]})
                    self._pendencias(u, {**c, "versao": c["versao"] + 1}, "excluir", None)
                    u.replanejar.append(("compromisso", c["id"]))
        u.commit()

    # ── reminders ────────────────────────────────────────────────────────────
    def replanejar_lembretes(self, org: str, entidade: str, id_: str) -> None:
        agora = self.relogio()
        if entidade == "compromisso":
            c = self.repo.obter("agenda_compromissos", org, id_)
            if c is None:
                return
            cal = self.repo.obter("agenda_calendarios", org, c["calendario_id"])
            convidados = self.repo.listar("agenda_compromisso_convidados", org, {"compromisso_id": id_})
            overrides = self.repo.listar("agenda_compromissos", org, {"serie_id": id_}) if c.get("rrule") else []
            pedidos = lem.planejar_compromisso(c, lem.principais_do_compromisso(c, convidados, cal), agora, overrides)
            lem.emitir(self.scheduler, f"agenda:compromisso:{id_}:", pedidos)
        else:
            t = self.repo.obter("agenda_tarefas", org, id_)
            if t is None:
                return
            lista = self.repo.obter("agenda_listas", org, t["lista_id"]) or {}
            principais = []
            if t.get("criado_por_tipo") in ("usuario", "agente") and t.get("criado_por_id"):
                principais.append(lem.Principal(t["criado_por_tipo"], str(t["criado_por_id"])))
            if lista.get("dono_tipo") == "usuario" and str(lista.get("dono_user_id")) not in {p.id for p in principais}:
                principais.append(lem.Principal("usuario", str(lista["dono_user_id"])))
            lem.emitir(self.scheduler, f"agenda:tarefa:{id_}:", lem.planejar_tarefa(t, principais, agora))


def _mesma_hora(a: Any, b: Any) -> bool:
    if a is None or b is None:
        return a is b
    return str(a)[:5] == str(b)[:5]


__all__ = ["AgendaErro", "AgendaService", "Ator", "UnidadeDeTrabalho", "_VINCULO_DE_ORIGEM", "id_sync"]
