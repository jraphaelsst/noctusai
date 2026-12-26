"""`ProcessoServico` -- the application service behind `/api/assistant/processos` (blocking; the router runs it in a thread).

Load -> authorize -> (idempotent replay) -> validate -> check version -> DECIDE (domain, pure) -> store text bodies -> APPEND
(event store, optimistic) -> policies (competitors, NF rate freeze) -> notices -> refreshed view. A refusal is a `DomainError`
(contract § 7). Authorization reads the SOURCE OF TRUTH: the role from `org_memberships`, the participation from the folded
stream (a revoke is effective on the very next read, AC6) -- never a projection, never `user_metadata`, never what the BFF says.
"""
from __future__ import annotations

import base64
from collections import Counter
import hashlib
import json
import logging
import uuid
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Optional
from zoneinfo import ZoneInfo

from pydantic import ValidationError

from noctusai_lib.api.auth._blocking import run_parallel
from noctusai_lib.domain.event_store import ANY_VERSION, NewEvent
from noctusai_lib.domain.real_estate import processo_venda as pack
from noctusai_lib.primitives.accents import fold_accents

from . import catalog, domain, metricas, passos, views
from .avisos import AvisoService
from .domain import AvisoPedido, Caller, Ctx, Decisao, Processo
from .errors import DomainError, conflict, forbidden, invalid, lista_422
from .identidade import Identidade, resolver_papel
from .repo import ProcessoRepo
from .vinculo_lead import VinculoDoLead
from .atendimentos import Atendimento, Atendimentos
from . import vinculo_automatico
from . import schemas

logger = logging.getLogger(__name__)

MAX_CANDIDATOS = 30    # atendimentos a screen lists at once; `total` says how many there are
STREAM = pack.PROCESSO_VENDA_STREAM_TYPE
TZ = ZoneInfo("America/Sao_Paulo")
MAX_FOLD = 200   # the list reads (and folds) at most this many cases per request, in ceil(200/repo.LOTE) = 2 batch trips -- never one trip per case
_SEM_LEITURA = object()      # `_calcular` was not handed the org's rate row: it reads it itself
SITUACOES = ("abertos", "encerrados", "todos")
_ENCERRAM = frozenset({"proposta_recusada", "proposta_desistida", "processo_cancelado", "processo_encerrado"})   # the commands that end a case


def dobrar(texto: Any) -> str:
    """Search key (rev7 L10): case and accents ignored ("jose d" finds "José D'Ávila")."""
    return fold_accents(str(texto or "")).casefold()


@dataclass
class Resultado:
    status: int
    data: dict[str, Any]
    replayed: bool = False


def corpo_hash(metodo: str, caminho: str, corpo: Any, user_id: str) -> str:
    """What a key is bound to: who sent it, to which route, with which body (a key reused for anything else is a 422)."""
    return hashlib.sha256(f"{user_id} {metodo} {caminho}\n{json.dumps(corpo, sort_keys=True, separators=(',', ':'), default=str)}".encode()).hexdigest()


def chave_efetiva(org_id: str, user_id: str, chave: str) -> str:
    """The idempotency key a user's request really carries: uuid5(uuid5(org, user), key). Two users sending the same raw key get two
    different effective keys, so neither the ledger row nor any derived event id can collide across users."""
    return str(uuid.uuid5(uuid.uuid5(uuid.UUID(org_id), str(user_id)), chave))


def _erros_422(exc: ValidationError) -> Exception:
    return lista_422(json.loads(exc.json(include_url=False, include_context=False)))   # FastAPI's own list shape


class ProcessoServico:
    def __init__(self, *, store: Any, cursor: Any, repo: ProcessoRepo, identidade: Identidade, avisos: AvisoService, lead: VinculoDoLead,
                 atendimentos: Optional[Atendimentos] = None, regras_itbi: Optional[dict[str, int]] = None, clock: Optional[Callable[[], datetime]] = None,
                 leads_sw: Optional[Any] = None, caixas: Optional[Any] = None, ler_no_card: Optional[Callable[[str, str, str, str], None]] = None) -> None:
        self.store, self.cursor, self.repo, self.identidade, self.avisos, self.lead = store, cursor, repo, identidade, avisos, lead
        self.atendimentos = atendimentos             # the card hub side of a sale (None = not wired: no sale is linked by itself)
        self.leads_sw = leads_sw                     # the SW people each party is linked to (`leads_das_partes.LeadsSW`; None = not wired)
        self.caixas = caixas                         # the owner boxes a checklist file is filed in (`caixas.Caixas`; None = not wired: it stays on the sale)
        #: `(org, cliente_id, box document id, tipo)`: asks the card to read a file just filed in a PERSON's box (non-blocking; None = not wired)
        self.ler_no_card = ler_no_card
        self.teto_metricas = metricas.TETO_CASOS     # cases one `GET /metricas` may read (a DI value: tests lower it)
        self.regras_itbi = dict(regras_itbi if regras_itbi is not None else pack.REGRAS_ITBI)
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    # ------------------------------------------------------------------ plumbing

    def hoje(self) -> date:
        return self.clock().astimezone(TZ).date()

    def carregar(self, org_id: str, pid: str) -> Processo:
        try:
            pid = str(uuid.UUID(str(pid)))
        except (ValueError, AttributeError):
            return Processo(id=str(pid), org_id=org_id)
        # The stream, the org's capability rows and its active members are independent reads: one round trip of wall time, not three
        # (the last two are also memoized for the rest of the request).
        carregado, grants, ativos = run_parallel(lambda: self.store.load(org_id, STREAM, pid), lambda: self.repo.listar_permissoes(org_id),
                                                 lambda: self._ativos(org_id))
        p = domain.fold(org_id, pid, carregado.events)
        self.aplicar_responsaveis([p], grants, ativos)
        return p

    def _ativos(self, org_id: str) -> frozenset[str]:
        return self.identidade.ativos(org_id)

    @staticmethod
    def titular_unico(grants: dict[str, frozenset[str]], grant: str) -> Optional[str]:
        """The ONE holder of a configured-user capability. None when nobody holds it, and None (with a warning, never a silent pick) when
        several do -- the screens then show no responsible."""
        titulares = sorted(u for u, g in grants.items() if grant in g)
        if len(titulares) > 1:
            logger.warning("processos: %d holders of %s (%s): none is used until exactly one remains", len(titulares), grant, ",".join(titulares))
        return titulares[0] if len(titulares) == 1 else None

    @classmethod
    def aplicar_responsaveis(cls, procs: list[Processo], grants: dict[str, frozenset[str]], ativos: frozenset[str]) -> None:
        """Set, on each case, the org's default responsible, post-sale responsible and active members (read side; see `domain.responsavel_atual`)."""
        padrao, pos = cls.titular_unico(grants, domain.GRANT_RESPONSAVEL), cls.titular_unico(grants, domain.GRANT_POS_VENDA)
        for p in procs:
            p.padrao, p.pos_venda, p.ativos = padrao, pos, ativos

    @classmethod
    def configuracao(cls, grants: dict[str, frozenset[str]], ativos: frozenset[str]) -> dict[str, Any]:
        """The two org settings this module REQUIRES: the default responsible (accepted sales until the keys) and the post-sale responsible (after
        the keys and every ended case). Each is `{user_id, problema}`; `problema` is None when it is a single, active member."""
        out: dict[str, Any] = {}
        for chave, grant in (("responsavel_padrao", domain.GRANT_RESPONSAVEL), ("responsavel_pos_venda", domain.GRANT_POS_VENDA)):
            titulares = sorted(u for u, g in grants.items() if grant in g)
            uid = titulares[0] if len(titulares) == 1 else None
            problema = ("nao_configurado" if not titulares else "mais_de_um_titular" if len(titulares) > 1 else
                        "inativo" if uid not in ativos else None)
            out[chave] = {"user_id": uid, "capacidade": grant, "problema": problema}
        out["validos"] = all(v["problema"] is None for v in out.values())
        return out

    #: the capabilities the owner sets on the "Configurações" screen (PUT /configuracao); `versao` is computed over exactly these rows
    _GRANTS_DA_TELA = (domain.GRANT_RESPONSAVEL, domain.GRANT_POS_VENDA, domain.GRANT_APROVAR_MINUTA, domain.GRANT_AVISOS_IMPLANTACAO)

    @classmethod
    def versao_da_configuracao(cls, grants: dict[str, frozenset[str]]) -> str:
        """A stable fingerprint of the screen's capability rows: the optimistic-concurrency token of PUT /configuracao (the rows carry no version)."""
        linhas = sorted(f"{u}:{g}" for u, gs in grants.items() for g in gs if g in cls._GRANTS_DA_TELA)
        return hashlib.sha256("\n".join(linhas).encode()).hexdigest()[:16]

    def _configuracao_da_tela(self, grants: dict[str, frozenset[str]], ativos: frozenset[str]) -> dict[str, Any]:
        out = self.configuracao(grants, ativos)
        out["aprovadores"] = sorted(u for u, g in grants.items() if domain.GRANT_APROVAR_MINUTA in g)
        out["avisos_implantacao"] = sorted(u for u, g in grants.items() if domain.GRANT_AVISOS_IMPLANTACAO in g)
        out["versao"] = self.versao_da_configuracao(grants)
        return out

    def ler_configuracao(self, caller: Caller) -> dict[str, Any]:
        if not caller.is_staff:
            raise forbidden("papel_insuficiente", exige="staff")
        return self._configuracao_da_tela(self.repo.listar_permissoes(caller.org_id), self._ativos(caller.org_id))

    def definir_configuracao(self, caller: Caller, corpo: dict[str, Any]) -> dict[str, Any]:
        """PUT /configuracao (owner only): sets who holds each capability of the screen. Each person must be an ACTIVE member of the staff
        (dono/admin): a broker cannot be the responsible nor approve contracts. A stale `versao_base` is a 409 unless the request asks for
        exactly what is already there (a retry of a save that went through is not a conflict). Every change is an event (migration 413)."""
        self._exige_dono(caller)
        try:
            body = schemas.ConfiguracaoIn.model_validate(corpo)
        except ValidationError as exc:
            raise _erros_422(exc) from None
        org = caller.org_id
        grants = self.repo.listar_permissoes(org)
        alvo: dict[str, set[str]] = {}
        if body.responsavel_padrao is not None:
            alvo[domain.GRANT_RESPONSAVEL] = {str(body.responsavel_padrao)}
        if body.responsavel_pos_venda is not None:
            alvo[domain.GRANT_POS_VENDA] = {str(body.responsavel_pos_venda)}
        if body.aprovadores is not None:
            alvo[domain.GRANT_APROVAR_MINUTA] = {str(u) for u in body.aprovadores}
        if body.avisos_implantacao is not None:
            alvo[domain.GRANT_AVISOS_IMPLANTACAO] = {str(u) for u in body.avisos_implantacao}
        atuais = {g: {u for u, gs in grants.items() if g in gs} for g in alvo}
        if body.versao_base != self.versao_da_configuracao(grants) and atuais != alvo:
            raise conflict("versao_desatualizada", detail="As configurações mudaram enquanto você editava. Confira e salve de novo.",
                           versao_atual=self.versao_da_configuracao(grants))
        staff = {m["user_id"] for m in self._equipe(org) if m.get("papel") in ("dono", "admin") and m.get("ativo", True)}
        campos = {domain.GRANT_RESPONSAVEL: "responsavel_padrao", domain.GRANT_POS_VENDA: "responsavel_pos_venda", domain.GRANT_APROVAR_MINUTA: "aprovadores",
              domain.GRANT_AVISOS_IMPLANTACAO: "avisos_implantacao"}
        for g, users in alvo.items():
            if users - staff:
                raise invalid("participante_invalido", detail="Escolha uma pessoa ativa da equipe (dono ou administrador).", campo=campos[g])
        novos = {u: set(gs) for u, gs in grants.items()}
        for g, users in alvo.items():
            if users != atuais[g]:
                self.repo.definir_titulares(org, g, sorted(users), caller.user_id)
            for u in set(novos) | users:
                if u in users:
                    novos.setdefault(u, set()).add(g)
                else:
                    novos[u].discard(g)
        # the response is computed from what was just written: the request-scoped memo of `listar_permissoes` still holds the old rows
        return self._configuracao_da_tela({u: frozenset(gs) for u, gs in novos.items() if gs}, self._ativos(org))

    @staticmethod
    def _exige_responsaveis(p: Processo, evento: str) -> None:
        """A command that would leave a case without a responsible is refused, loudly: ending a case hands it to the post-sale responsible and
        accepting one hands it to the default responsible, so those people must be configured and active."""
        falta = []
        if evento in _ENCERRAM or evento == "proposta_aceita":
            if not p.pos_venda or (p.ativos is not None and p.pos_venda not in p.ativos):
                falta.append("responsavel_pos_venda")
        if evento == "proposta_aceita" and (not p.padrao or (p.ativos is not None and p.padrao not in p.ativos)):
            falta.append("responsavel_padrao")
        if falta:
            raise DomainError(409, "responsaveis_nao_configurados", "Falta definir (ou reativar) o responsável da empresa para esta etapa. Avise o suporte.", faltando=falta)
    def carregar_varios(self, org_id: str, ids: list[str], grants: Optional[dict[str, frozenset[str]]] = None,
                        ativos: Optional[frozenset[str]] = None) -> list[Processo]:
        """Many cases in a bounded number of reads (one batch RPC per `repo.LOTE` ids), straight from the event log: read-your-writes, no
        projection lag. What we give up: the response carries every event of every selected case (<= MAX_FOLD of them)."""
        canon: list[str] = []
        for i in ids:
            try:
                canon.append(str(uuid.UUID(str(i))))
            except (ValueError, AttributeError):
                continue
        streams = self.repo.carregar_streams(org_id, canon)
        out = [domain.fold(org_id, i, streams[i].events) if i in streams else Processo(id=i, org_id=org_id) for i in canon]
        if grants is not None:                  # the caller already read the org's grants (one read for the whole list): set the default responsible
            self.aplicar_responsaveis(out, grants, ativos if ativos is not None else frozenset())
        return out

    def exige_acesso(self, caller: Caller, pid: str) -> Processo:
        """Staff: 404 for an unknown id. Corretor: 403 `sem_acesso` for an unknown id AND for a case he does not participate in
        (no existence oracle)."""
        p = self.carregar(caller.org_id, pid)
        if p.arquivado and not caller.is_dono:       # an archived case exists only for the owner (read-only); for everyone else it is as if it never did
            if caller.is_staff:
                raise DomainError(404, "processo_nao_encontrado")
            raise forbidden("sem_acesso")
        if caller.is_staff:
            if not p.existe:
                raise DomainError(404, "processo_nao_encontrado")
            return p
        if not p.existe or not p.eh_participante(caller.user_id):
            raise forbidden("sem_acesso")
        return p

    @staticmethod
    def exige_gravavel(p: Processo) -> Processo:
        """An archived case is read-only: every write that does not go through `decidir` (financeiro, documents, minuta, read cursor) is refused."""
        if p.arquivado:
            raise conflict("processo_arquivado")
        return p

    def _nomes(self, org_id: str, ids: set[str], grants: Optional[dict[str, frozenset[str]]] = None) -> dict[str, dict[str, Any]]:
        """Names + the papel IN THIS MODULE (an org admin holding `processos.dono` is reported as `dono`)."""
        pessoas = self.identidade.pessoas(org_id, sorted(i for i in ids if i))
        if pessoas:
            grants = grants if grants is not None else self.repo.listar_permissoes(org_id)
            pessoas = {u: {**v, "papel": resolver_papel(v.get("papel"), grants.get(u, frozenset()))} for u, v in pessoas.items()}
        return pessoas

    def _equipe(self, org_id: str) -> list[dict[str, Any]]:
        """Every active member with the papel resolved for this module. One extra read of the org's few capability rows per call
        (what we give up: it is not cached, so a grant is effective on the very next request)."""
        grants = self.repo.listar_permissoes(org_id)
        return [{**m, "papel": resolver_papel(m["papel"], grants.get(m["user_id"], frozenset()))} for m in self.identidade.equipe(org_id)]

    @staticmethod
    def donos_de(equipe: list[dict[str, Any]], grants: dict[str, frozenset[str]]) -> tuple[str, ...]:
        """Who decides in the business: the holders of `processos.dono` first; the org owners only when nobody holds it."""
        donos = [m["user_id"] for m in equipe if m["papel"] == "dono"]
        titulares = [u for u in donos if domain.GRANT_DONO in grants.get(u, frozenset())]
        return tuple(titulares or donos)

    def _ctx(self, caller: Caller, chave: str, *, codigo_imovel: Optional[str] = None, p: Optional[Processo] = None) -> Ctx:
        agora = self.clock()

        alvo = codigo_imovel or (p.imovel_codigo if p is not None else None)       # a link-later names the property it is about to take

        def ocupacao() -> bool:
            if p is None or not alvo:
                return False
            outros = [r["processo_id"] for r in self.repo.listar_indice(caller.org_id, imovel_codigo=alvo) if r["processo_id"] != p.id]
            return any(q.estado in ("em_andamento", "encerrado") for q in self.carregar_varios(caller.org_id, outros))
        # The grants, the members (memberships only: the context carries no names), the property and who holds it are independent reads:
        # at the same time. Nothing here is written, and the decision below still runs after all of them.
        grants, membros, imovel, ocupado = run_parallel(
            lambda: self.repo.listar_permissoes(caller.org_id), lambda: self.identidade.membros(caller.org_id),
            lambda: self.repo.ler_imovel(caller.org_id, codigo_imovel) if codigo_imovel else None, ocupacao)
        equipe = [{**m, "papel": resolver_papel(m["papel"], grants.get(m["user_id"], frozenset()))} for m in membros]
        ativos = {m["user_id"] for m in equipe if m.get("ativo", True)}
        aprovadores = tuple(sorted(u for u, g in grants.items() if domain.GRANT_APROVAR_MINUTA in g and u in ativos))
        return Ctx(hoje=agora.astimezone(TZ).date(), agora=agora, comando_id=chave, aprovadores=aprovadores,
                   donos=self.donos_de(equipe, grants), imovel=imovel, regras_itbi=self.regras_itbi,
                   corretores_da_org=frozenset(m["user_id"] for m in equipe if m["papel"] == "corretor"), outro_aceito_no_imovel=ocupado)

    # ------------------------------------------------------------------ idempotency

    def _replay(self, caller: Caller, chave: str, h: str) -> Optional[Resultado]:
        return self._replay_de(self.repo.ler_idempotencia(caller.org_id, caller.user_id, chave), h)

    def _guardar(self, caller: Caller, chave: str, h: str, res: Resultado) -> None:
        self.repo.gravar_idempotencia(caller.org_id, caller.user_id, chave, h, res.status, res.data)

    # ------------------------------------------------------------------ commands

    def criar(self, caller: Caller, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        if (r := self._replay(caller, chave, h)) is not None:
            return r
        try:
            body = schemas.PropostaRegistradaIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise _erros_422(exc) from None
        schemas.validar_telefone(body.get("comprador_telefone"))
        body["comprador_documento"] = schemas.validar_documento(body.get("comprador_documento"))
        if body.get("corretor_user_id") is not None:
            body["corretor_user_id"] = str(body["corretor_user_id"])
        if body.get("caso_id") is None:                     # every proposal comes from a lead: never a processo without one (owner 2026-12-11)
            raise invalid("lead_obrigatorio")
        body["caso_id"] = caso_id = str(body["caso_id"])
        pid = str(uuid.uuid5(uuid.UUID(chave), "processo"))
        agora = self.clock()
        self.lead.exige(caller.org_id, caso_id, pid, body.get("forma"), agora, chave)       # the lead's own rule, BEFORE the processo exists
        ctx = self._ctx(caller, chave, codigo_imovel=body.get("imovel_codigo"))
        dec = domain.decidir_criacao(body, caller, ctx, pid)
        dec.eventos += self._vinculo_automatico(Processo(id=pid, org_id=caller.org_id, imovel_codigo=dec.eventos[0][1].get("imovel_codigo"), caso_id=caso_id),
                                                refeito=self._ja_gravado(caller.org_id, pid),
                                                identidades={"comprador": vinculo_automatico.Identidade(body.get("comprador_documento"), body.get("comprador_nome"))})
        res = self._aplicar(caller, Processo(id=pid, org_id=caller.org_id), dec, chave, ctx, esperado=0, status=201)
        # the link itself is IN the first event (same append); the lead's timeline mirrors it, idempotently, before the key is stored
        self.lead.espelhar(caller.org_id, caso_id, pid, body.get("forma"), agora, chave, str(uuid.uuid5(uuid.UUID(chave), "ev0")), caller.user_id)
        self._guardar(caller, chave, h, res)
        return res

    def _ja_gravado(self, org_id: str, pid: str) -> Optional[Processo]:
        """The sale as a previous attempt of the SAME create left it (its answer was lost), or None."""
        eventos = self.store.load(org_id, STREAM, pid).events if self.atendimentos is not None else []
        return domain.fold(org_id, pid, eventos) if eventos else None

    def _vinculo_automatico(self, p: Processo, *, refeito: Optional[Processo] = None, identidades: Optional[dict[str, Any]] = None,
                            atendimento: Optional[Atendimento] = None) -> list[tuple[str, dict[str, Any]]]:
        """The links the sale makes BY ITSELF (`vinculo_automatico`), recorded in the SAME append as the command that made them possible. A
        card hub that does not answer never stops a sale: it stays unlinked (the screen says so and the team picks), with the failure in the
        log. `refeito`: a repeated create repeats the events it wrote the first time, whatever the card hub says now. `atendimento`: the one
        the command itself links (the team's pick): only its people are looked at."""
        if refeito is not None:
            return vinculo_automatico.repetidos(refeito)
        return self.vinculos_automaticos(p, identidades=identidades, atendimento=atendimento)

    def vinculos_automaticos(self, p: Processo, *, identidades: Optional[dict[str, Any]] = None,
                             atendimento: Optional[Atendimento] = None) -> list[tuple[str, dict[str, Any]]]:
        """Rule 1 (the atendimento, while nobody decided one) then rule 2 (the people of each side nobody decided), for the sale as it is.
        Never raises: what the card hub could not answer is logged and left for the next moment (or the sweep)."""
        if self.atendimentos is None:
            return []
        org, eventos = p.org_id, []
        alvo = atendimento
        try:
            if alvo is None and p.atendimento:
                alvo = self.atendimentos.por_id(org, p.atendimento["atendimento_id"])
            elif alvo is None and not p.atendimento_decidido and p.imovel_codigo:
                codigo = p.imovel_codigo
                alvo = vinculo_automatico.escolher_atendimento(self._atendimentos_do_lead(p), lambda: self.atendimentos.do_imovel(org, codigo), codigo)
                if alvo is not None:
                    eventos.append(domain.evento_do_vinculo(domain.ATENDIMENTO_VINCULADO, alvo.id, None, vinculo_automatico.COMO, None))
        except Exception:  # noqa: BLE001 -- another module's reads: logged loudly, the sale goes on unlinked and visibly so
            logger.exception("processos: atendimento of processo %s not looked up (org %s)", p.id, org)
            return []
        if alvo is None or (p.atendimento_decidido and not p.atendimento and atendimento is None):
            return eventos
        try:
            pessoas = (lambda ids: self.leads_sw.pessoas(org, ids)) if self.leads_sw is not None else None
            partes, motivos = vinculo_automatico.eventos_das_partes(p, self.atendimentos.partes(org, alvo),
                                                                    identidades if identidades is not None else self._identidades(p), pessoas)
        except Exception:  # noqa: BLE001 -- same: the atendimento link stands, the people wait for the next moment
            logger.exception("processos: parties of processo %s not looked up (org %s)", p.id, org)
            return eventos
        for lado, motivo in motivos.items():
            logger.info("processos: %s of processo %s left for the team (%s)", lado, p.id, motivo)
        return eventos + partes

    def _identidades(self, p: Processo) -> dict[str, Any]:
        """What the sale itself knows of the buyer (the name and document typed on the proposal); the seller side is known from the card."""
        if not p.existe:
            return {}
        t = self.repo.textos_do_processo(p.org_id, p.id, ("comprador_nome", "comprador_documento"))
        return {"comprador": vinculo_automatico.Identidade(cpf=t.get("comprador_documento"), nome=t.get("comprador_nome"))} if t else {}

    def _atendimentos_do_lead(self, p: Processo) -> list[Atendimento]:
        if self.atendimentos is None or not p.caso_id:
            return []
        caso = self.lead.carregar(p.org_id, p.caso_id)
        return self.atendimentos.do_lead(p.org_id, [caso.cliente_id] if caso.cliente_id else [], list(caso.lead_ids))

    def atendimentos_da_venda(self, caller: Caller, pid: str, q: Optional[str] = None) -> dict[str, Any]:
        """The link in force and what the team may pick: the atendimentos of the sale's lead and those about its property (an older sale without a
        lead is found by the property). `q` (a person's name, 3 letters or more) looks in the whole org instead, for an atendimento that has neither
        the lead nor the property. Staff only."""
        p = self._staff(caller, pid)
        v, achados, nome = p.atendimento, {}, dobrar(q).strip()
        if self.atendimentos is not None:
            for a in (self.atendimentos.do_imovel(caller.org_id, p.imovel_codigo) if p.imovel_codigo else []):
                achados[a.id] = a
            for a in (self.atendimentos.por_nome(caller.org_id, nome) if len(nome) >= 3 else []):
                achados[a.id] = a
            for a in self._atendimentos_do_lead(p):                     # the lead's answer wins: it also says "came from the lead"
                achados[a.id] = a
            if v is not None and v["atendimento_id"] not in achados and (atual := self.atendimentos.por_id(caller.org_id, v["atendimento_id"])):
                achados[atual.id] = atual
        atual_id = v["atendimento_id"] if v else None
        lista = sorted((a for a in achados.values() if not nome or nome in dobrar(a.cliente_nome)),
                       key=lambda a: (a.id != atual_id, a.e_de_outro_imovel(p.imovel_codigo), a.arquivado, not a.pelo_lead))
        vinculo = None
        if v is not None:
            a = achados.get(atual_id)
            quem = self._nomes(caller.org_id, {v["por"]}).get(v["por"]) if v["por"] else None
            vinculo = {"atendimento_id": atual_id, "contrato_id": v["contrato_id"], "como": v["como"], "em": v["em"], "por": (quem or {}).get("nome"),
                       "cliente_nome": a.cliente_nome if a else None}
        return {"vinculo": vinculo, "total": len(lista), "candidatos": [{
            "atendimento_id": a.id, "cliente_nome": a.cliente_nome, "imovel_codigo": a.imovel_negociado, "imoveis": list(a.imoveis), "criado_em": a.criado_em,
            "arquivado": a.arquivado, "do_lead": a.pelo_lead, "do_imovel": a.e_do_imovel(p.imovel_codigo),
            "pode_escolher": a.substituida_por is None and not a.e_de_outro_imovel(p.imovel_codigo),
            "contratos": [{"contrato_id": c.id, "titulo": c.titulo, "criado_em": c.criado_em} for c in a.contratos],
        } for a in lista[:MAX_CANDIDATOS]]}

    def _replay_de(self, anterior: Optional[dict[str, Any]], h: str) -> Optional[Resultado]:
        if anterior is None:
            return None
        if anterior["body_hash"] != h:
            raise invalid("idempotency_key_reuse")
        return Resultado(int(anterior["status"]), anterior["resposta"], replayed=True)

    def comando(self, caller: Caller, pid: str, evento: str, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        # The case and the idempotency row are independent reads: at the same time. The row is only LOOKED AT after the access, role, command
        # and responsibles checks have passed (the same order as before: a refusal there wins, and a failing read of the row surfaces at the
        # step it always did).
        def ler_chave() -> tuple[Optional[dict[str, Any]], Optional[BaseException]]:
            try:
                return self.repo.ler_idempotencia(caller.org_id, caller.user_id, chave), None
            except Exception as exc:  # noqa: BLE001 -- carried to the step that used to read it, re-raised there unchanged
                return None, exc
        p, (anterior, erro_chave) = run_parallel(lambda: self.exige_acesso(caller, pid), ler_chave)
        domain.exige_papel(evento, caller, p)
        if evento not in domain.eventos_conhecidos():
            raise DomainError(404, "comando_desconhecido")
        self._exige_responsaveis(p, evento)
        if erro_chave is not None:
            raise erro_chave
        if (r := self._replay_de(anterior, h)) is not None:
            return r
        try:
            body = schemas.modelo_do_comando(evento).model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise _erros_422(exc) from None
        esperado = body.pop("expected_version", None)
        if esperado is None and evento not in schemas.VERSAO_OPCIONAL:
            raise invalid("expected_version_obrigatorio")
        if esperado is not None and esperado != p.versao:
            raise conflict("versao_desatualizada", versao_atual=p.versao)
        if body.get("user_id") is not None:
            body["user_id"] = str(body["user_id"])
        if body.get("responsavel_user_id") is not None:
            body["responsavel_user_id"] = str(body["responsavel_user_id"])
        ctx = self._ctx(caller, chave, p=p, codigo_imovel=body.get("imovel_codigo") if evento == "imovel_vinculado" else None)
        if evento in domain.EVENTOS_DO_ATENDIMENTO and body.get("atendimento_id") is not None and self.atendimentos is not None:
            ctx.atendimento = self.atendimentos.por_id(caller.org_id, str(body["atendimento_id"]))
        if evento in domain.EVENTOS_DA_PARTE and self.leads_sw is not None:
            novo = body.get("cliente_id") if evento == domain.PARTE_VINCULADA else body.get("novo_cliente_id")
            if novo is not None:
                ctx.pessoa_sw = self.leads_sw.pessoas(caller.org_id, [str(novo)]).get(str(novo))
        if evento in domain.EVENTOS_DOS_ENVOLVIDOS and evento not in domain.EVENTOS_DA_PARTE and self.leads_sw is not None:
            if evento in (domain.CONJUGE_VINCULADO, domain.CONJUGE_CORRIGIDO):
                novo, tipo = (body.get("cliente_id") if evento == domain.CONJUGE_VINCULADO else body.get("novo_cliente_id")), "pessoa"
            else:
                novo, tipo = (body.get("id") if evento == domain.PARTICIPANTE_VINCULADO else body.get("novo_id")), body.get("tipo")
            if novo is not None and tipo == "pessoa":
                ctx.pessoa_sw = self.leads_sw.pessoas(caller.org_id, [str(novo)]).get(str(novo))
            elif novo is not None:
                ctx.empresa_sw = self.leads_sw.empresas(caller.org_id, [str(novo)]).get(str(novo))
        dec = domain.decidir(evento, body, p, caller, ctx)
        if evento in ("imovel_vinculado", "proposta_aceita"):           # the property arrived, or time passed: one atendimento may fit now
            dec.eventos += self._vinculo_automatico(replace(p, imovel_codigo=dec.eventos[0][1].get("imovel_codigo") or p.imovel_codigo))
        elif evento in domain.EVENTOS_DO_ATENDIMENTO and ctx.atendimento is not None and any(
                d.get("atendimento_id") == ctx.atendimento.id for t, d in dec.eventos if t in domain.EVENTOS_DO_ATENDIMENTO):
            dec.eventos += self._vinculo_automatico(p, atendimento=ctx.atendimento)       # the team picked the card: its people come along
        if evento == "minuta_aprovada":                       # AFTER the role/grant check (403 first); then the version it points at
            from .minuta import MinutaServico

            MinutaServico(self).antes_de_aprovar(caller, p, body)
        res = self._aplicar(caller, p, dec, chave, ctx, esperado=p.versao if esperado is not None else ANY_VERSION)
        self._registrar_proprietarios(caller, p, dec)
        if any(t == "imovel_vinculado" or t in domain.EVENTOS_DOS_ENVOLVIDOS for t, _ in dec.eventos):
            self.guardar_nas_caixas(caller.org_id, p.id, caller.user_id, movido=True)      # an owner may be known now
        if evento == "processo_arquivado":                    # what was still waiting to go out about this case never goes out (the archiving itself tells nobody)
            self.repo.silenciar_pendentes(caller.org_id, p.id)
        self._guardar(caller, chave, h, res)
        return res

    def _aplicar(self, caller: Caller, p: Processo, dec: Decisao, chave: str, ctx: Ctx, *, esperado: int, status: int = 200) -> Resultado:
        org, pid = caller.org_id, p.id
        antes = [f for f in ((lambda: self.repo.gravar_textos(org, pid, dec.textos, caller.user_id)) if dec.textos else None,
                             (lambda: self.repo.gravar_comentario(org, pid, dec.comentario)) if dec.comentario else None) if f is not None]
        if antes:                                              # both are stored BEFORE the append (the event points at them); together, not one after the other
            run_parallel(*antes)
        meta = {"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave}
        eventos = [NewEvent(t, d, event_id=str(uuid.uuid5(uuid.UUID(chave), f"ev{i}")), metadata=meta) for i, (t, d) in enumerate(dec.eventos)]
        out = self.store.append(org, STREAM, pid, eventos, expected_version=esperado)
        if out.status == "conflict":
            raise conflict("versao_desatualizada", versao_atual=out.current_version)
        replayed = out.status == "replayed"
        if out.status == "refused" and out.code == "projection_failed" and "uq_processo_indice_imovel_ocupado" in (out.detail or ""):
            # lost the race for the property (migration 408): another accept/reopen committed between our read of `ocupado` and our append
            raise conflict("imovel_ja_com_proposta_aceita")
        if out.status == "refused":
            logger.error("processos: append refused org=%s code=%s", org, out.code)
            raise DomainError(422 if out.code in ("invalid_data", "invalid_event") else 503,
                              "campo_invalido" if out.code in ("invalid_data", "invalid_event") else "servico_indisponivel")
        recusadas = self._preterir(caller, pid, eventos[0].event_id) if dec.preterir_concorrentes else []
        if dec.congelar_aliquota:
            self._congelar_aliquota(caller, pid)

        def avisar() -> None:
            if not replayed:                                   # a replayed append already notified once
                self.avisos.preparar(org, pid, eventos[0].event_id, dec.avisos, ator_id=caller.user_id)

        def responder() -> dict[str, Any]:
            novo = self.carregar(org, pid)
            return self._resposta(caller, novo, novo.eventos[-len(eventos):])
        # The notice ledger rows and the refreshed view are independent of each other (the view reads the log, not the ledger): both start
        # after the append and the policies above have finished, and the request answers when both are done.
        data, _ = run_parallel(responder, avisar)           # the deeper chain on the calling thread: a fan-out inside it never parks a pool worker
        if recusadas:
            data["recusadas_automaticamente"] = recusadas
        return Resultado(status, data)

    def _preterir(self, caller: Caller, pid: str, accept_event_id: str) -> list[str]:
        """Policy: accepting one proposal retires every OTHER open one on the same imovel, in the same business operation
        (idempotent: the competitor's event id derives from the accepting event id)."""
        aceito = self.carregar(caller.org_id, pid)
        feitas: list[str] = []
        if not aceito.imovel_codigo:                       # no property, nobody to retire (an unfiltered index read would list the whole org)
            return feitas
        lidos = {q.id: q for q in self.carregar_varios(caller.org_id, [r["processo_id"] for r in self.repo.listar_indice(caller.org_id, imovel_codigo=aceito.imovel_codigo)])}
        abertas = {i: q.estado for i, q in lidos.items()}
        for outro in pack.concorrentes_a_preterir({k: v for k, v in abertas.items() if v}, pid):
            q = lidos[outro]
            ev = NewEvent("proposta_preterida", {"de": q.estado, "para": "preterida", "motivo_codigo": "outra_proposta_aceita", "por_processo_id": pid,
                                                 "proxima_acao": None},
                          event_id=str(uuid.uuid5(uuid.UUID(accept_event_id), f"preterida:{outro}")),
                          metadata={"actor_kind": "system", "correlation_id": accept_event_id, "causation_id": accept_event_id})
            out = self.store.append(caller.org_id, STREAM, outro, [ev], expected_version=q.versao)
            if out.status in ("ok", "replayed"):
                feitas.append(outro)
                if q.corretor_user_id:
                    self.avisos.preparar(caller.org_id, outro, ev.event_id, [AvisoPedido("etapa_mudou", (q.corretor_user_id,), q.imovel_codigo,
                                                                                                       "Outra proposta aceita")], ator_id=caller.user_id)
            else:
                logger.error("processos: competitor %s not retired org=%s status=%s", outro, caller.org_id, out.status)
        return feitas

    def _registrar_proprietarios(self, caller: Caller, p: Processo, dec: Decisao) -> None:
        """Policy (owner 2026-12-18): a seller the command just put in a sale that HAS an imóvel is registered as that imóvel's owner
        (`imovel_proprietarios`, origem `venda`, its event in the same SQL transaction), so the owner's record and the seller's are the same
        link when the next negotiation happens. Only an OPEN sale (not terminal -- concluded / cancelled / refused / withdrawn / superseded
        -- and not archived): a seller of a closed sale no longer owns the house (the hand-over at closing is not modelled here). Idempotent (an owner in force is left as it is). Taking a seller off registers / removes
        nothing. Runs AFTER the sale's append, like the other cross-aggregate policies: a failure here never undoes the sale's fact; it is
        logged at error and the clientes sweep (`proprietarios_service.reconcile_de_vendas`) registers the pair on its next pass."""
        if self.leads_sw is None or p.terminal or p.arquivado:
            return                                        # only an OPEN sale: a seller of a closed / archived sale no longer owns the house
        codigo = next((d.get("imovel_codigo") for t, d in dec.eventos if t == "imovel_vinculado"), None) or p.imovel_codigo
        if not codigo:
            return
        from . import envolvidos as env

        for tipo, id_ in env.vendedores_a_registrar(dec.eventos, p.envolvidos):
            try:
                self.leads_sw.registrar_proprietario(caller.org_id, codigo, tipo, id_, p.id, caller.user_id)
            except Exception:  # noqa: BLE001 -- never undoes the committed sale fact; logged loudly and healed by the sweep
                logger.error("processos: owner not registered org=%s processo=%s tipo=%s (healed by reconcile_de_vendas)",
                             caller.org_id, p.id, tipo, exc_info=True)

    def guardar_nas_caixas(self, org_id: str, pid: str, por: Optional[str], *, movido: bool = False) -> int:
        """Policy (owner 2026-12-18): every confirmed file of the sale whose owner is known is filed in the owner's box (`caixas.destino`); the
        rest stays on the sale, "sem dono definido", until this runs again with the owner linked. Runs after an upload is confirmed, after a
        party / spouse / property is linked and after the lead's files arrive; idempotent. Like every cross-aggregate policy it runs AFTER the
        fact and never undoes it: a file that could not be filed stays on the sale, logged at error, and the next run tries it again.
        Returns how many were filed."""
        if self.caixas is None:
            return 0
        from .caixas import DOCS_DA_VENDA, destino

        feitos = 0
        try:
            soltos = [r for r in self.repo.listar_documentos(org_id, pid) if r["estado"] == "confirmado" and not r.get("caixa_documento_id")]
            if not soltos:
                return 0
            p = domain.fold(org_id, pid, self.store.load(org_id, STREAM, pid).events)
        except Exception:  # noqa: BLE001 -- the upload / the link is already a fact; logged loudly, healed by the next run
            logger.exception("processos: files of processo %s not looked at for their boxes (org %s)", pid, org_id)
            return 0
        for r in soltos:
            d = destino(r, p.envolvidos, p.imovel_codigo)
            if d is None or d.sujeitos is None:
                continue
            try:
                caixa_id = self.caixas.guardar(org_id, DOCS_DA_VENDA, r["documento_id"], d, movido=movido, por=por)
                feitos += 1
            except Exception:  # noqa: BLE001 -- same: the file stays on the sale, readable and counted
                logger.exception("processos: file %s of processo %s not filed in box %s (org %s)", r["documento_id"], pid, d.caixa, org_id)
                continue
            if d.caixa == "pessoa" and self.ler_no_card is not None and caixa_id:
                try:                                                  # the person's card reads it now, not at its next hourly sweep
                    self.ler_no_card(org_id, str(d.sujeitos.cliente_id), str(caixa_id), d.tipo)
                except Exception:  # noqa: BLE001 -- the card's own sweep reads it later; logged loudly
                    logger.exception("processos: card reading of box file %s not started (org %s)", caixa_id, org_id)
        return feitos

    def _congelar_aliquota(self, caller: Caller, pid: str) -> None:
        """D36: the NF tax rate in force the month the NF is issued is the one that counts -- freeze it on the deal."""
        ali = self.repo.ler_aliquota(caller.org_id)
        if ali is not None:
            self.repo.congelar_aliquota(caller.org_id, pid, int(ali["aliquota_bps"]), caller.user_id)
            self.repo.registrar_historico_financeiro(caller.org_id, pid, "aliquota_nf_congelada", None, None, None, caller.user_id)

    # ------------------------------------------------------------------ views

    def _audiencia(self, caller: Caller) -> Optional[tuple[str, ...]]:
        return None if caller.is_staff else views.eventos_publicos()

    def _nao_vistos(self, caller: Caller, pid: str) -> int:
        u = self.cursor.unread(caller.org_id, caller.user_id, STREAM, pid, event_types=self._audiencia(caller))
        return u.unread if u.status == "ok" else 0

    def _resposta(self, caller: Caller, p: Processo, novos: list[Any]) -> dict[str, Any]:
        base = {"processo_id": p.id, "versao": p.versao, "eventos": [{"seq": e.seq, "nome": e.tipo, "em": e.em} for e in novos]}
        if caller.is_staff:
            return {**base, "visao": "ficha", "ficha": self.ficha(caller, p)}
        return {**base, "visao": "status", "status": self.status(caller, p)}

    def _contexto_de_nomes(self, p: Processo) -> set[str]:
        ids = {p.corretor_user_id or "", p.padrao or "", p.pos_venda or ""} | {x for x in p.participantes} | {e.ator_id or "" for e in p.eventos}
        for t in p.trilhas.values():
            if t.proxima_acao:
                ids.add(t.proxima_acao.get("responsavel_user_id") or "")
        if p.proxima_acao_proposta:
            ids.add(p.proxima_acao_proposta.get("responsavel_user_id") or "")
        ids.update(r.criado_por or "" for r in p.rodadas)
        return ids

    def _ocupante(self, caller: Caller, p: Processo) -> Callable[[], Optional[str]]:
        """Who holds this case's property, read LAZILY (only when the accept / reopen step is actually listed: one indexed read, none on the lists)."""
        return lambda: self.repo.imovel_ocupado_por(caller.org_id, p.imovel_codigo, exceto=p.id) if p.imovel_codigo else None

    def _concorrentes(self, caller: Caller, p: Processo) -> list[dict[str, Any]]:
        concorrentes = []
        if not p.imovel_codigo:                            # no property, no competing proposals (an unfiltered index read would list the whole org)
            return concorrentes
        outros = [r["processo_id"] for r in self.repo.listar_indice(caller.org_id, imovel_codigo=p.imovel_codigo) if r["processo_id"] != p.id]
        for q in self.carregar_varios(caller.org_id, outros):
            if q.fase == "proposta":
                concorrentes.append({"processo_id": q.id, "lado_atual": q.rodadas[-1].lado if q.rodadas else None,
                                     "valor_proposto_centavos": q.valor_proposto_centavos})
        return concorrentes

    def ficha(self, caller: Caller, p: Processo) -> dict[str, Any]:
        # Five independent reads of one case, at the same time: the wall time is the longest chain, not the sum.
        nomes, textos, concorrentes, imovel, nao_vistos = run_parallel(
            lambda: self._nomes(caller.org_id, self._contexto_de_nomes(p)),
            lambda: self.repo.ler_textos(caller.org_id, sorted(views.ids_de_texto(p))),
            lambda: self._concorrentes(caller, p),
            lambda: self.repo.ler_imovel(caller.org_id, p.imovel_codigo) if p.imovel_codigo else None,
            lambda: self._nao_vistos(caller, p.id))
        out = views.ficha(p, caller=caller, hoje=self.hoje(), nomes=nomes, textos=textos, imovel=imovel,
                          concorrentes=concorrentes, nao_vistos=nao_vistos)
        out["passos_possiveis"] = passos.passos_possiveis(p, caller, regras_itbi=self.regras_itbi, hoje=self.hoje(), ocupante=self._ocupante(caller, p))
        out["agora"] = passos.agora(p, hoje=self.hoje(), nomes=nomes, mostrar_quem=True)
        return out

    def status(self, caller: Caller, p: Processo) -> dict[str, Any]:
        nomes, textos, comentarios, imovel, nao_vistos = run_parallel(
            lambda: self._nomes(caller.org_id, self._contexto_de_nomes(p)),
            lambda: self.repo.ler_textos(caller.org_id, sorted(views.ids_de_texto(p))),
            lambda: self.repo.listar_comentarios(caller.org_id, p.id),
            lambda: self.repo.ler_imovel(caller.org_id, p.imovel_codigo) if p.imovel_codigo else None,
            lambda: self._nao_vistos(caller, p.id))
        publicos = {c["comentario_id"]: c["texto"] for c in comentarios if c["visibilidade"] == "status"}
        out = views.status(p, caller=caller, hoje=self.hoje(), nomes=nomes, textos=textos, comentarios=publicos,
                           imovel=imovel, nao_vistos=nao_vistos)
        out["passos_possiveis"] = passos.passos_possiveis(p, caller, regras_itbi=self.regras_itbi, hoje=self.hoje(), ocupante=self._ocupante(caller, p))      # limited to what THIS caller may do
        out["agora"] = passos.agora(p, hoje=self.hoje(), nomes=nomes, mostrar_quem=caller.is_staff)
        return out

    def ler_ficha(self, caller: Caller, pid: str) -> dict[str, Any]:
        if not caller.is_staff:
            self.exige_acesso(caller, pid)   # 403 sem_acesso for a stranger, papel_insuficiente for a participant
            raise forbidden("papel_insuficiente", exige="staff")
        return self.ficha(caller, self.exige_acesso(caller, pid))

    def ler_status(self, caller: Caller, pid: str) -> dict[str, Any]:
        return self.status(caller, self.exige_acesso(caller, pid))

    def ler_historico(self, caller: Caller, pid: str, trilha: Optional[str]) -> list[dict[str, Any]]:
        p = self._staff(caller, pid)
        textos, nomes = run_parallel(lambda: self.repo.ler_textos(caller.org_id, sorted(views.ids_de_texto(p))),
                                     lambda: self._nomes(caller.org_id, self._contexto_de_nomes(p)))
        return views.historico(p, nomes=nomes, textos=textos, trilha=trilha)

    def ler_comentarios(self, caller: Caller, pid: str, trilha: Optional[str], visibilidade: Optional[str]) -> list[dict[str, Any]]:
        p = self._staff(caller, pid)
        rows = [c for c in self.repo.listar_comentarios(caller.org_id, p.id) if (trilha is None or c.get("trilha") == trilha)
                and (visibilidade is None or c["visibilidade"] == visibilidade)]
        nomes = self._nomes(caller.org_id, {str(c["autor_user_id"]) for c in rows})
        return [{"comentario_id": c["comentario_id"], "trilha": c.get("trilha"), "texto": c["texto"],
                 "autor": {"user_id": str(c["autor_user_id"]), "nome": (nomes.get(str(c["autor_user_id"])) or {}).get("nome"),
                           "papel": (nomes.get(str(c["autor_user_id"])) or {}).get("papel")},
                 "em": str(c.get("criado_em")), "visibilidade": c["visibilidade"]} for c in rows]

    def ler_propostas(self, caller: Caller, pid: str) -> list[dict[str, Any]]:
        p = self._staff(caller, pid)
        nomes, textos = run_parallel(lambda: self._nomes(caller.org_id, self._contexto_de_nomes(p)),
                                     lambda: self.repo.ler_textos(caller.org_id, sorted({r.banco_texto_id for r in p.rodadas if r.banco_texto_id})))
        return views.propostas(p, nomes, textos)

    def ler_participantes(self, caller: Caller, pid: str) -> list[dict[str, Any]]:
        p = self._staff(caller, pid)
        nomes, equipe = run_parallel(lambda: self._nomes(caller.org_id, self._contexto_de_nomes(p)), lambda: self._equipe(caller.org_id))
        return views.participantes(p, nomes, equipe)

    def _staff(self, caller: Caller, pid: str) -> Processo:
        if not caller.is_staff:
            if self.carregar(caller.org_id, pid).eh_participante(caller.user_id):
                raise forbidden("papel_insuficiente", exige="staff")
            raise forbidden("sem_acesso")
        return self.exige_acesso(caller, pid)

    def eu(self, caller: Caller) -> dict[str, Any]:
        """`GET /eu`: who the SERVER says this user is in this module -- the screen takes its role ONLY from here."""
        pessoa = self.identidade.pessoas(caller.org_id, [caller.user_id]).get(caller.user_id) or {}
        return {"user_id": caller.user_id, "nome": pessoa.get("nome"), "papel": caller.papel, "capacidades": sorted(caller.grants - domain.GRANTS_DE_CONFIGURACAO)}

    def equipe(self, caller: Caller) -> list[dict[str, Any]]:
        if not caller.is_staff:
            raise forbidden("papel_insuficiente", exige="staff")
        return [{**m, "corretor": m["papel"] == "corretor"} for m in self._equipe(caller.org_id)]

    def imoveis(self, caller: Caller, q: str, limite: int) -> list[dict[str, Any]]:
        # A blank `q` is not an error: it lists the first properties for sale (the screen shows them before anyone types); a term narrows.
        return self.repo.buscar_imoveis(caller.org_id, (q or "").strip(), min(max(limite, 1), 20))

    # ------------------------------------------------------------------ list

    def lista(self, caller: Caller, *, filtro: str, etapa: Optional[str], q: Optional[str], limite: int, cursor: Optional[str],
              corretor: Optional[str] = None, situacao: Optional[str] = None, status: Optional[str] = None,
              pessoa: Optional[str] = None) -> dict[str, Any]:
        filtros_staff = {"decisao", "comigo", "atrasados", "nao_vistos", "todos"}
        if filtro not in filtros_staff or (not caller.is_staff and filtro not in ("todos", "nao_vistos")):
            raise invalid("filtro_invalido")
        if filtro == "decisao" and not caller.pode_aprovar_minuta:
            raise invalid("filtro_invalido")
        if corretor is not None:
            try:
                corretor = str(uuid.UUID(corretor))
            except ValueError:
                raise invalid("filtro_invalido") from None
            if not caller.is_staff:
                raise invalid("filtro_invalido")
        if situacao is not None and situacao not in SITUACOES:
            raise invalid("filtro_invalido")
        codigos = [c for c in (status or "").split(",") if c] if status is not None else []
        if status is not None and (not codigos or any(c not in catalog.STATUS_ROTULO for c in codigos)):
            raise invalid("filtro_invalido")
        if pessoa is not None:
            try:
                pessoa = str(uuid.UUID(pessoa))
            except ValueError:
                raise invalid("filtro_invalido") from None
            if not caller.is_staff:
                raise invalid("filtro_invalido")
        if q is not None and len(q) > 80:
            raise invalid("campo_invalido", "A busca aceita até 80 caracteres.", chave="q")
        if caller.is_staff:
            # ONE read each, all at once: the responsibles + the names' papel, who is still an active member, the index page
            # the open set (EVERY open case, stalest first, bounded by ABERTOS_TETO: an old overdue case is never pushed out by newer closed
            # ones) and the MAX_FOLD most recently moved cases (closed ones feed encerrados/todos + the closed counter): one flat run_parallel
            grants, ativos, (abertos, _), recentes = run_parallel(
                lambda: self.repo.listar_permissoes(caller.org_id), lambda: self._ativos(caller.org_id),
                lambda: self.repo.listar_indice_abertos(caller.org_id), lambda: self.repo.listar_indice(caller.org_id, limite=MAX_FOLD))
            ids = list(dict.fromkeys(r["processo_id"] for r in [*abertos, *recentes]))
        else:
            grants = ativos = None
            ids = self.repo.ids_do_participante(caller.org_id, caller.user_id)[:MAX_FOLD]
        todos_ = [p for p in self.carregar_varios(caller.org_id, ids, grants, ativos) if p.existe and (caller.is_staff or p.eh_participante(caller.user_id))]
        encerrados = [p for p in todos_ if p.terminal]
        # rev6 § 1.12: terminal cases are hidden by default; `etapa=encerrado` lists them (and only them). rev7 L7: `situacao=todos` lists
        # open and closed together, `situacao=encerrados|abertos` is the same choice as a parameter of its own (`etapa=encerrado` stays an alias)
        situacao = situacao or ("encerrados" if etapa == "encerrado" else "abertos")
        procs = encerrados if situacao == "encerrados" else (todos_ if situacao == "todos" else [p for p in todos_ if not p.terminal])
        def ler_naovistos() -> dict[str, int]:
            out: dict[str, int] = {}
            for i in range(0, len(procs), 200):
                lote = [p.id for p in procs[i:i + 200]]
                out.update(self.cursor.unread_counts(caller.org_id, caller.user_id, STREAM, lote, event_types=self._audiencia(caller)))
            return out
        # The unread counts and the properties are independent reads. The properties are read for every case in play (a superset of the ones
        # the filters keep: they are only looked up by code), so they need not wait for the filters, which may need the unread counts.
        naovistos, imoveis = run_parallel(ler_naovistos, lambda: self.repo.ler_imoveis(caller.org_id, sorted({p.imovel_codigo for p in procs if p.imovel_codigo})))
        hoje = self.hoje()

        def comigo(p: Processo) -> bool:
            """"Para fazer": the case is with me NOW (the derived responsible), or it waits for the contract approval I may give."""
            if p.terminal:                      # ended cases are with the post-sale responsible but never "to do" (no deadline yet)
                return False
            if domain.aguarda_aprovacao_do_contrato(p):          # the current step is the approval: it is the approver's task, not the responsible's
                return caller.pode_aprovar_minuta
            return domain.responsavel_atual(p) == caller.user_id

        def atrasado(p: Processo) -> bool:
            return domain.caso_atrasado(p, hoje)

        def decisao(p: Processo) -> bool:
            ccv = p.trilhas.get("contrato")
            return bool((ccv and ccv.estado == "aguardando_aprovacao") or (p.estado in ("recebida", "em_avaliacao", "contraproposta")))

        contadores: dict[str, int] = {"nao_vistos": sum(1 for p in procs if naovistos.get(p.id)), "todos": len(procs), "encerrados": len(encerrados)}
        if caller.is_staff:
            contadores.update(comigo=sum(map(comigo, procs)), atrasados=sum(map(atrasado, procs)))
            if caller.pode_aprovar_minuta:
                contadores["decisao"] = sum(map(decisao, procs))
        escolhidos = procs
        if filtro == "comigo":
            escolhidos = [p for p in procs if comigo(p)]
        elif filtro == "atrasados":
            escolhidos = [p for p in procs if atrasado(p)]
        elif filtro == "decisao":
            escolhidos = [p for p in procs if decisao(p)]
        elif filtro == "nao_vistos":
            escolhidos = [p for p in procs if naovistos.get(p.id)]
        if etapa and etapa != "encerrado":
            escolhidos = [p for p in escolhidos if domain.etapa_exibida(p)["trilha"] == etapa]
        if corretor:
            escolhidos = [p for p in escolhidos if p.corretor_user_id == corretor]
        if q:
            termo = dobrar(q)
            textos_all = self.repo.ler_textos(caller.org_id, [p.comprador_texto_id for p in escolhidos if p.comprador_texto_id]) if caller.is_staff else {}
            nomes_q = self._nomes(caller.org_id, {p.corretor_user_id or "" for p in escolhidos}) if caller.is_staff else {}

            def casa(p: Processo) -> bool:
                alvo = [p.imovel_codigo or "", (imoveis.get(p.imovel_codigo) or {}).get("titulo") or ""]
                if caller.is_staff:
                    alvo += [textos_all.get(p.comprador_texto_id or "", ""), (nomes_q.get(p.corretor_user_id or "") or {}).get("nome") or ""]
                return any(termo in dobrar(a) for a in alvo)

            escolhidos = [p for p in escolhidos if casa(p)]
        # rev8 filters, combinable and BEFORE paging (so `total` is truthful). Each facet counts with the OTHER filter applied, not its own.
        sel = set(codigos)
        codigo_de = {p.id: (views.status_do(p) or {}).get("codigo") for p in escolhidos}
        resp_de = {p.id: domain.responsavel_atual(p) for p in escolhidos} if caller.is_staff else {}
        com_pessoa = [p for p in escolhidos if pessoa is None or resp_de.get(p.id) == pessoa]
        com_status = [p for p in escolhidos if not sel or codigo_de[p.id] in sel]
        facetas_status = Counter(codigo_de[p.id] for p in com_pessoa)
        facetas: dict[str, Any] = {"status": [{"codigo": c, "rotulo": catalog.STATUS_ROTULO[c], "quantidade": facetas_status.get(c, 0)}
                                              for c, _ in catalog.STATUS if facetas_status.get(c) or c in sel]}
        if caller.is_staff:
            por_pessoa = Counter(resp_de[p.id] for p in com_status if resp_de.get(p.id))
            if pessoa is not None:
                por_pessoa.setdefault(pessoa, 0)
        no_filtro = {p.id for p in com_pessoa} & {p.id for p in com_status}
        escolhidos = [p for p in escolhidos if p.id in no_filtro]
        escolhidos.sort(key=lambda p: _ordem(p, codigo_de[p.id], staff=caller.is_staff))
        inicio = _decode_cursor(cursor)
        limite = min(max(limite, 1), 100)
        pagina = escolhidos[inicio:inicio + limite]
        proximo = _encode_cursor(inicio + limite) if inicio + limite < len(escolhidos) else None
        linhas: Optional[dict[str, dict[str, Any]]] = None
        aliquota: Any = _SEM_LEITURA
        if caller.is_staff:
            def ler_financeiro() -> Optional[tuple[dict[str, dict[str, Any]], Any]]:
                if not caller.is_dono:
                    return None
                lidas = self.repo.ler_financeiros(caller.org_id, sorted({p.id for p in pagina} | {p.id for p in escolhidos if not p.terminal}))
                return lidas, self._aliquota_se_precisa(caller, lidas)
            # The names, the text bodies and (owner) the money rows + the month's rate are independent reads: at the same time.
            nomes, textos, lido = run_parallel(
                lambda: self._nomes(caller.org_id, (set().union(*(self._contexto_de_nomes(p) for p in pagina)) if pagina else set()) | set(por_pessoa), grants),
                lambda: self.repo.ler_textos(caller.org_id, sorted(set().union(*(views.ids_de_texto(p) for p in pagina)) if pagina else set())),
                ler_financeiro)
            facetas["pessoas"] = sorted(({"user_id": u, "nome": (nomes.get(u) or {}).get("nome"), "quantidade": n} for u, n in por_pessoa.items()),
                                        key=lambda x: (-x["quantidade"], x["nome"] or "", x["user_id"]))
            itens = [{**views.item_staff(p, hoje=hoje, nomes=nomes, textos=textos, imovel=imoveis.get(p.imovel_codigo), nao_vistos=naovistos.get(p.id, 0)),
                      "agora": passos.agora(p, hoje=hoje, nomes=nomes, mostrar_quem=True)} for p in pagina]
            if lido is not None:                # OWNER ONLY: each deal's own commission (null until launched), from the SAME batch read as the totals
                linhas, aliquota = lido
                for it, p in zip(itens, pagina):
                    row = linhas.get(p.id)
                    it["comissao_total_centavos"] = (self._calcular(caller, p, row, aliquota_do_mes=aliquota)["comissao_total_centavos"]
                                                     if row is not None and (row.get("versao_financeiro") or 0) > 0 else None)
        else:
            itens = [{**views.item_corretor(p, imovel=imoveis.get(p.imovel_codigo), nao_vistos=naovistos.get(p.id, 0)),
                      "agora": passos.agora(p, hoje=hoje, nomes={}, mostrar_quem=False)} for p in pagina]
        meta: dict[str, Any] = {"contadores": contadores, "responsaveis_validos": self.configuracao(grants, ativos)["validos"] if grants is not None else None, "nao_vistos_total": sum(naovistos.values()), "proximo_cursor": proximo}
        if caller.is_dono:                      # D30/D36: the totals are OWNER-ONLY (open deals of the current selection)
            meta["financeiro"] = self._totais_financeiros(caller, [p for p in escolhidos if not p.terminal], linhas, aliquota)
        return {"data": itens, "total": len(escolhidos), "meta": meta, "facetas": facetas}

    def metricas(self, caller: Caller, periodo: Optional[str]) -> dict[str, Any]:
        """rev8 `GET /metricas` (staff only; no commission / financeiro figure here). ONE bounded read: the index page(s) of the cases that can matter
        (every open one + the closed ones that moved since the previous period began, newest first, at most `metricas.TETO_CASOS`), ONE batch trip
        per `repo.LOTE` cases of the log itself, then one read each of the imoveis, the people and the buyers' names of the (<= 10) stalled cases.
        Past the ceiling the answer says so (`meta.truncado`): it is never a silently short number."""
        if not caller.is_staff:
            raise forbidden("papel_insuficiente", exige="staff")
        periodo = periodo or metricas.PADRAO
        if periodo not in metricas.PERIODOS:
            raise invalid("filtro_invalido")
        hoje = self.hoje()
        _, ant = metricas.janelas(periodo, hoje, None)
        desde = datetime.combine(ant.de, datetime.min.time(), tzinfo=TZ).isoformat() if ant else None
        linhas, truncado = self.repo.listar_indice_metricas(caller.org_id, desde=desde, teto=self.teto_metricas)
        procs = [p for p in self.carregar_varios(caller.org_id, [r["processo_id"] for r in linhas]) if p.existe]
        imoveis = self.repo.ler_imoveis(caller.org_id, sorted({p.imovel_codigo for p in procs if p.imovel_codigo}))
        pessoas = self._nomes(caller.org_id, {p.corretor_user_id or "" for p in procs} | {domain.responsavel_atual(p) or "" for p in procs})   # same ONE read
        tabela = {c: i.get("valor_tabela_centavos") for c, i in imoveis.items()}
        out = metricas.calcular(procs, periodo=periodo, hoje=hoje, tabela=tabela, pessoas=pessoas, imoveis=imoveis,
                                compradores=lambda ids: self.repo.ler_textos(caller.org_id, ids))     # called ONCE, with the (<= 10) stalled cases' buyers
        out["meta"] = {"casos_analisados": len(procs), "teto": self.teto_metricas, "truncado": truncado, "gerado_em": self.clock().isoformat()}
        return {"data": out}

    def _aliquota_se_precisa(self, caller: Caller, linhas: dict[str, dict[str, Any]]) -> Any:
        return self.repo.ler_aliquota(caller.org_id) if any(r.get("aliquota_nf_congelada_bps") is None for r in linhas.values()) else None

    def _totais_financeiros(self, caller: Caller, abertos: list[Processo], linhas: Optional[dict[str, dict[str, Any]]] = None, aliquota: Any = _SEM_LEITURA) -> dict[str, int]:
        # ONE batch read of the financeiro rows (<= ceil(MAX_FOLD / LOTE) trips; the caller may pass the ones it already read) and ONE read of the org's monthly rate
        tot = {"comissao_total_centavos": 0, "imposto_nf_centavos": 0, "liquido_centavos": 0, "processos_com_financeiro": 0}
        if linhas is None:
            linhas = self.repo.ler_financeiros(caller.org_id, [p.id for p in abertos])
        if aliquota is _SEM_LEITURA:
            aliquota = self._aliquota_se_precisa(caller, linhas)
        for p in abertos:
            row = linhas.get(p.id)
            if row is None:
                continue
            c = self._calcular(caller, p, row, aliquota_do_mes=aliquota)
            tot["comissao_total_centavos"] += c["comissao_total_centavos"]
            tot["imposto_nf_centavos"] += c["imposto_nf_centavos"]
            tot["liquido_centavos"] += c["liquido_centavos"]
            tot["processos_com_financeiro"] += 1
        return tot

    # ------------------------------------------------------------------ reading cursor

    def visto(self, caller: Caller, pid: str, ate_versao: Optional[int]) -> dict[str, Any]:
        p = self.exige_gravavel(self.exige_acesso(caller, pid))
        out = self.cursor.advance(caller.org_id, caller.user_id, STREAM, p.id, p.versao if ate_versao is None else ate_versao)
        if not out.ok:
            raise DomainError(404 if caller.is_staff else 403, "processo_nao_encontrado" if caller.is_staff else "sem_acesso")
        total = self._total_nao_vistos(caller)
        return {"processo_id": p.id, "ultima_versao_vista": out.ultima_versao_vista, "nao_vistos": self._nao_vistos(caller, p.id), "nao_vistos_total": total}

    def _total_nao_vistos(self, caller: Caller) -> int:
        ids = ([r["processo_id"] for r in self.repo.listar_indice_abertos(caller.org_id)[0]] if caller.is_staff   # open cases: one trip, as before
               else self.repo.ids_do_participante(caller.org_id, caller.user_id)[:MAX_FOLD])
        total = 0
        for i in range(0, len(ids), 200):
            total += sum(self.cursor.unread_counts(caller.org_id, caller.user_id, STREAM, ids[i:i + 200], event_types=self._audiencia(caller)).values())
        return total

    # ------------------------------------------------------------------ financeiro (OWNER ONLY, D30/D36/D37)

    @staticmethod
    def _exige_dono(caller: Caller) -> None:
        if not caller.is_dono:
            raise forbidden("papel_insuficiente", exige="dono")

    def _calcular(self, caller: Caller, p: Processo, row: Optional[dict[str, Any]], *, aliquota_do_mes: Any = _SEM_LEITURA) -> dict[str, Any]:
        row = row or {}
        base = p.valor_proposto_centavos or 0
        venda = row.get("comissao_venda_centavos")
        pct = row.get("comissao_venda_pct_bps")
        if venda is None and pct is not None:
            venda = (base * pct + 5000) // 10000
        venda = venda or 0
        fin = row.get("comissao_financiamento_centavos") or 0
        total = venda + fin
        ali = row.get("aliquota_nf_congelada_bps")
        fonte = "congelada" if ali is not None else None
        if ali is None:
            atual = self.repo.ler_aliquota(caller.org_id) if aliquota_do_mes is _SEM_LEITURA else aliquota_do_mes
            ali, fonte = (int(atual["aliquota_bps"]), "do_mes") if atual else (None, None)
        imposto = (total * ali + 5000) // 10000 if ali is not None else 0
        outros = row.get("outros_custos_centavos") or 0
        return {"comissao_venda": {"valor_centavos": venda, "pct_bps": pct}, "comissao_financiamento": {"valor_centavos": fin},
                "outros_custos_centavos": row.get("outros_custos_centavos"), "aliquota_nf": {"bps": ali, "fonte": fonte},
                "outros_custos": row.get("outros_custos_centavos"),
                "imposto_nf_centavos": imposto, "comissao_total_centavos": total, "liquido_centavos": total - imposto - outros}

    def ler_financeiro(self, caller: Caller, pid: str) -> dict[str, Any]:
        self._exige_dono(caller)
        p = self.exige_acesso(caller, pid)
        row = self.repo.ler_financeiro(caller.org_id, p.id)
        return {"processo_id": p.id, **self._calcular(caller, p, row), "atualizado_em": (row or {}).get("atualizado_em"),
                "atualizado_por": (row or {}).get("atualizado_por"), "versao_financeiro": (row or {}).get("versao_financeiro", 0)}

    def gravar_financeiro(self, caller: Caller, pid: str, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        self._exige_dono(caller)
        p = self.exige_gravavel(self.exige_acesso(caller, pid))
        if (r := self._replay(caller, chave, h)) is not None:
            return r
        try:
            body = schemas.FinanceiroIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise _erros_422(exc) from None
        if body.get("outros_custos") is not None:                    # the frontend's name for the same amount (centavos)
            if body.get("outros_custos_centavos") is not None:
                raise invalid("campo_invalido", "Informe outros_custos ou outros_custos_centavos, não os dois.", chave="outros_custos")
            body["outros_custos_centavos"] = body["outros_custos"]
        base = p.valor_proposto_centavos or 0
        venda, pct = body["comissao_venda_centavos"], body["comissao_venda_pct_bps"]
        if venda is not None and pct is not None and abs((base * pct + 5000) // 10000 - venda) > 1:
            raise invalid("campo_invalido", "O valor e o percentual da comissão de venda não conferem.", chave="comissao_venda")
        antes = self.repo.ler_financeiro(caller.org_id, p.id)
        novo = {k: body[k] for k in ("comissao_venda_centavos", "comissao_venda_pct_bps", "comissao_financiamento_centavos", "outros_custos_centavos")}
        gravado = self.repo.gravar_financeiro(caller.org_id, p.id, novo, esperado=body["expected_version"], por=caller.user_id)
        if gravado is None:
            raise conflict("versao_desatualizada", versao_atual=(antes or {}).get("versao_financeiro", 0))
        self.repo.registrar_historico_financeiro(caller.org_id, p.id, "financeiro_atualizado", _so_valores(antes), _so_valores(gravado),
                                                 gravado["versao_financeiro"], caller.user_id)
        # the processo's own log gets an AMOUNT-FREE marker (the history of the deal shows "Financeiro atualizado", nothing else)
        self.store.append(caller.org_id, STREAM, p.id, [NewEvent("financeiro_atualizado", {"versao_financeiro": gravado["versao_financeiro"]},
                          event_id=str(uuid.uuid5(uuid.UUID(chave), "fin")), metadata={"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave})],
                          expected_version=ANY_VERSION)
        res = Resultado(200, {"processo_id": p.id, **self._calcular(caller, p, gravado), "atualizado_em": gravado["atualizado_em"],
                              "atualizado_por": caller.user_id, "versao_financeiro": gravado["versao_financeiro"]})
        self._guardar(caller, chave, h, res)
        return res

    def historico_financeiro(self, caller: Caller, pid: str, limite: int) -> list[dict[str, Any]]:
        self._exige_dono(caller)
        p = self.exige_acesso(caller, pid)
        rows = self.repo.listar_historico_financeiro(caller.org_id, p.id, min(max(limite, 1), 200))
        nomes = self._nomes(caller.org_id, {str(r["quem"]) for r in rows})
        return [{"quando": str(r["quando"]), "quem": {"user_id": str(r["quem"]), "nome": (nomes.get(str(r["quem"])) or {}).get("nome")},
                 "tipo": r["tipo"], "antes": r.get("antes"), "depois": r.get("depois"), "versao": r.get("versao")} for r in rows]

    def ler_aliquota(self, caller: Caller) -> dict[str, Any]:
        self._exige_dono(caller)
        ali = self.repo.ler_aliquota(caller.org_id)
        return {"aliquota_bps": int(ali["aliquota_bps"]) if ali else None, "competencia": str(ali["competencia"]) if ali else None}

    def definir_aliquota(self, caller: Caller, corpo: dict[str, Any]) -> dict[str, Any]:
        """D36: ONE org-level rate, set by the owner at the start of the month; it re-prices every OPEN deal's liquid at read time.
        No rate history is kept (only who/when, D37)."""
        self._exige_dono(caller)
        try:
            body = schemas.AliquotaIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise _erros_422(exc) from None
        competencia = self.hoje().replace(day=1).isoformat()
        self.repo.gravar_aliquota(caller.org_id, body["aliquota_bps"], competencia, caller.user_id)
        self.repo.registrar_historico_financeiro(caller.org_id, None, "aliquota_nf_definida", None, None, None, caller.user_id)
        return {"aliquota_bps": body["aliquota_bps"], "competencia": competencia}

    # ------------------------------------------------------------------ notice preferences

    def ler_preferencias(self, caller: Caller) -> dict[str, Any]:
        sil = set(self.repo.ler_preferencias(caller.org_id, caller.user_id))
        return {"tipos": [{"chave": t["chave"], "rotulo": t["rotulo"], "canais": t["canais"], "silenciado": t["chave"] in sil,
                           "aplica_ao_papel": caller.papel in t["quem_pode_silenciar"]} for t in catalog.TIPOS_AVISO]}

    def gravar_preferencias(self, caller: Caller, corpo: dict[str, Any]) -> dict[str, Any]:
        try:
            body = schemas.PreferenciasIn.model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise _erros_422(exc) from None
        if any(c not in catalog.CHAVES_AVISO for c in body["silenciados"]):
            raise invalid("tipo_aviso_invalido")
        self.repo.gravar_preferencias(caller.org_id, caller.user_id, body["silenciados"])
        return self.ler_preferencias(caller)


def _so_valores(row: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
    if not row:
        return None
    return {k: row.get(k) for k in ("comissao_venda_centavos", "comissao_venda_pct_bps", "comissao_financiamento_centavos", "outros_custos_centavos")}


_RANK_STATUS = {c: i for i, (c, _) in enumerate(catalog.STATUS)}


def _ordem(p: Processo, codigo: Optional[str], *, staff: bool) -> tuple:
    """rev8 default order of every list, applied BEFORE paging: (1) the funnel stage = the row's `status.codigo` in catalogue order (nova,
    em_avaliacao, devolvida, em_negociacao, expirada, documentos ... encerramento); (2) inside a stage the nearest CURRENT deadline first (overdue
    on top), cases with no deadline after; (3) ended cases (concluida and the lost ones) always last, the most recent end first. Tiebreak: last
    movement (newest first), then id. A corretor sees no deadlines: inside a stage his cases go by last movement."""
    mov = _neg(p.atualizado_em)
    if p.terminal:
        fim = (p.cancelamento or p.encerramento or {}).get("em") or p.atualizado_em
        return (99, 0, _neg(fim), mov, p.id)
    urg = domain.proxima_acao_mais_urgente(p) if staff else None
    prazo = domain.prazo_de(urg[1]) if urg else None
    rank = _RANK_STATUS.get(codigo or "", 98)
    return (rank, 0, prazo.toordinal(), mov, p.id) if prazo else (rank, 1, 0, mov, p.id)


def _neg(iso: Optional[str]) -> float:
    try:
        return -datetime.fromisoformat((iso or "").replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def _encode_cursor(n: int) -> str:
    return base64.urlsafe_b64encode(f"o:{n}".encode()).decode()


def _decode_cursor(c: Optional[str]) -> int:
    if not c:
        return 0
    try:
        return max(0, int(base64.urlsafe_b64decode(c.encode()).decode().split(":")[1]))
    except (ValueError, IndexError):
        raise invalid("campo_invalido", "Cursor inválido.", chave="cursor") from None
