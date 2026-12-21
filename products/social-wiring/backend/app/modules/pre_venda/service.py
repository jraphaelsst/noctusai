"""`PreVendaServico` -- the application service behind `/api/assistant/pre-venda` (blocking; the router runs it in a thread).

Load -> visibility (404) -> command known (404) -> module on (403) -> role (403) -> idempotent replay -> validate (422) -> version (409) -> DECIDE
(domain, pure) -> APPEND (event store, optimistic) -> bodies (idempotent upserts, also on a replayed append) -> refreshed case body.
Lists read the projection (one read, no per-row lookups: people, brokers and properties are fetched once per page); a command decides on the folded
stream. The role comes from the trusted rows (membership + `pre_venda_papeis`), never from what the BFF says. Nobody is notified by any command.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional

from pydantic import ValidationError

from noctusai_lib.api.auth._blocking import run_parallel
from noctusai_lib.domain.event_store import ANY_VERSION, NewEvent
from noctusai_lib.primitives.accents import fold_accents

from app.modules.condominios.nomes import titulo_do_caso

from . import acoes, catalogo as cat, domain, ficha, schemas
from .domain import Caller, Caso, Ctx
from .errors import conflito, erro, invalido, lista_422, nao_encontrado, proibido
from .fontes import Fontes
from .repo import PreVendaRepo

logger = logging.getLogger(__name__)


def corpo_hash(metodo: str, caminho: str, corpo: Any, user_id: str) -> str:
    """What a key is bound to: who sent it, to which route, with which body (a key reused for anything else is a 422)."""
    return hashlib.sha256(f"{user_id} {metodo} {caminho}\n{json.dumps(corpo, sort_keys=True, separators=(',', ':'), default=str)}".encode()).hexdigest()


def chave_efetiva(org_id: str, user_id: str, chave: str) -> str:
    """uuid5(uuid5(org, user), key): two users sending the same raw key get different effective keys."""
    return str(uuid.uuid5(uuid.uuid5(uuid.UUID(org_id), str(user_id)), chave))


@dataclass
class Resultado:
    status: int
    data: Any
    replayed: bool = False


def dobrar(texto: Any) -> str:
    return fold_accents(str(texto or "")).casefold()


def _dm(v: Any) -> str:
    d = domain.parse_dia(v)
    return d.strftime("%d/%m") if d else "?"


def _t(v: Any) -> Optional[str]:
    """An instant as ISO 8601 with offset (the Fake store and PostgREST spell them differently; the contract says one way)."""
    d = domain.parse_dt(v)
    return d.isoformat() if d else None


#: two instants closer than this are "the same moment" in the history: the real store stamps recorded_at a few ms after occurred_at
_MESMO_MOMENTO_S = 60


def _registrado_em(e: dict[str, Any]) -> Optional[str]:
    """The moment a history line was RECORDED, only when it differs from the moment it HAPPENED (a back-filled visit / a lead typed in late):
    the screen then says both ("Visita em 02/12 15:00 · registrada em 14/12"). None = the same moment, nothing extra to say."""
    em, reg = domain.parse_dt(e.get("em")), domain.parse_dt(e.get("registrado_em"))
    if em is None or reg is None or abs((reg - em).total_seconds()) < _MESMO_MOMENTO_S:
        return None
    return reg.isoformat()


def _cursor(cursor: Optional[str]) -> int:
    try:
        return int(base64.urlsafe_b64decode(cursor.encode()).decode().removeprefix("o:")) if cursor else 0
    except (ValueError, UnicodeError):
        raise invalido("campo_invalido", "Cursor inválido.") from None


def _proximo(inicio: int, limite: int, total: int) -> Optional[str]:
    prox = inicio + limite
    return base64.urlsafe_b64encode(f"o:{prox}".encode()).decode() if prox < total else None


def _juntos(*fns: Callable[[], Any]) -> list[Any]:
    """Independent reads run at the same time: the wait is the slowest trip, not their sum (skill noc-fast-responses). The first error is raised.
    The seed's `run_parallel`: the request's context travels with each thunk, so the request memo and the db timing see every trip."""
    return run_parallel(*fns)


class PreVendaServico:
    def __init__(self, *, store: Any, repo: PreVendaRepo, identidade: Any, fontes: Fontes, clock: Optional[Callable[[], datetime]] = None,
                 processos_repo: Any = None, caixas: Any = None, guardar_da_venda: Optional[Callable[[str, str, str], Any]] = None) -> None:
        self.store, self.repo, self.identidade, self.fontes = store, repo, identidade, fontes
        #: the sale's document metadata (`processo_documentos`): where a lead's files are carried, by reference, once it becomes a sale
        self.processos_repo = processos_repo
        #: the owner boxes (`processos.caixas.Caixas`) and the sale's own filing policy `(org, processo, user)`; None = not wired, files stay put
        self.caixas, self.guardar_da_venda = caixas, guardar_da_venda
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    # ------------------------------------------------------------------ plumbing

    def carregar(self, org_id: str, caso_id: str) -> Caso:
        try:
            caso_id = str(uuid.UUID(str(caso_id)))
        except (ValueError, AttributeError):
            return Caso(id=str(caso_id), org_id=org_id)
        return domain.fold(org_id, caso_id, self.store.load(org_id, cat.STREAM, caso_id).events)

    def config(self, org_id: str) -> tuple[int, schemas.ConfigConteudo, bool]:
        row = self.repo.ler_config(org_id)
        if row is None:
            return 0, schemas.ConfigConteudo(), False
        try:
            return int(row["versao"]), schemas.ConfigConteudo.model_validate(row["conteudo"]), True
        except ValidationError:
            logger.error("pre_venda: stored configuration v%s of org %s no longer validates -- treated as OFF", row["versao"], org_id)
            return int(row["versao"]), schemas.ConfigConteudo(), True

    def montar_caller(self, org_id: str, user_id: str, membro: dict[str, Any]) -> Caller:
        guardados, pessoas = _juntos(lambda: self.repo.ler_papeis(org_id, user_id), lambda: self.identidade.pessoas(org_id, [user_id]))
        return self.caller_de(org_id, user_id, membro, guardados, pessoas)

    @staticmethod
    def caller_de(org_id: str, user_id: str, membro: dict[str, Any], guardados: Any, pessoas: dict[str, Any]) -> Caller:
        """The caller from what the door already read (the membership, the stored roles, the person): the door reads all three at once."""
        base = {"dono": cat.DONO, "admin": cat.ADMIN}.get(str(membro.get("papel")))
        papeis = set(guardados) | ({base} if base else set())
        nome = (pessoas.get(user_id) or {}).get("nome")
        return Caller(user_id=user_id, org_id=org_id, papeis=frozenset(papeis), nome=nome)

    def _nomes(self, org_id: str, ids: set[str]) -> dict[str, Optional[str]]:
        pessoas = self.identidade.pessoas(org_id, sorted(i for i in ids if i)) if ids else {}
        return {i: v.get("nome") for i, v in pessoas.items()}

    def _membros(self, org_id: str) -> frozenset[str]:
        return frozenset(m["user_id"] for m in self.identidade.equipe(org_id) if m.get("papel") in ("dono", "admin", "corretor"))

    def _ctx(self, caller: Caller, chave: str, cfg_versao: int, cfg: schemas.ConfigConteudo, corretores: list[dict[str, Any]]) -> Ctx:
        return Ctx(agora=self.clock(), config_versao=cfg_versao, comando_id=chave, motivos_validos=tuple(m.chave for m in cfg.motivos),
                   corretores_validos=frozenset(c["id"] for c in corretores if c.get("ativo", True)))

    def _replay(self, caller: Caller, chave: str, h: str) -> Optional[Resultado]:
        return self._replay_de(self.repo.ler_idempotencia(caller.org_id, caller.user_id, chave), h)

    @staticmethod
    def _replay_de(prior: Optional[dict[str, Any]], h: str) -> Optional[Resultado]:
        if prior is None:
            return None
        if prior["body_hash"] != h:
            raise invalido("idempotency_key_reuse")
        return Resultado(int(prior["status"]), prior["resposta"], replayed=True)

    def _guardar(self, caller: Caller, chave: str, h: str, res: Resultado) -> None:
        self.repo.gravar_idempotencia(caller.org_id, caller.user_id, chave, h, res.status, res.data)

    def _so_equipe(self, caller: Caller) -> None:
        if not caller.ve_tudo:
            raise nao_encontrado()

    # ------------------------------------------------------------------ identity and configuration

    def eu(self, caller: Caller) -> dict[str, Any]:
        _, cfg, existe = self.config(caller.org_id)
        return {"user_id": caller.user_id, "nome": caller.nome, "papeis": sorted(caller.papeis), "ativo": bool(existe and cfg.ativo)}

    def _config_resposta(self, org_id: str) -> dict[str, Any]:
        versao, cfg, existe = self.config(org_id)
        papeis = self.repo.listar_papeis(org_id)
        tem = lambda p: any(p in v for v in papeis.values())  # noqa: E731
        return {"versao": versao, "ativo": bool(existe and cfg.ativo), "validos": bool(existe and tem(cat.CO) and tem(cat.GE)),
                "entrada": cfg.entrada.model_dump(mode="json"), "motivos": [m.model_dump(mode="json") for m in cfg.motivos],
                "situacoes": cat.situacoes_catalogo(cfg.rotulos.situacoes), "criterios": cat.criterios_catalogo(), "rotulos": cfg.rotulos.model_dump(mode="json")}

    def ler_configuracao(self, caller: Caller) -> dict[str, Any]:
        self._so_equipe(caller)
        return self._config_resposta(caller.org_id)

    def publicar_configuracao(self, caller: Caller, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        if not caller.is_dono:
            raise proibido()
        if (r := self._replay(caller, chave, h)) is not None:
            return r
        try:
            entrada = schemas.ConfigIn.model_validate(corpo)
            conteudo = schemas.ConfigConteudo.model_validate(entrada.conteudo)
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        if conteudo.entrada.responsavel_id is not None and str(conteudo.entrada.responsavel_id) not in {c["id"] for c in self.fontes.corretores(caller.org_id) if c.get("ativo", True)}:
            raise lista_422([{"loc": ["conteudo", "entrada", "responsavel_id"], "msg": "Escolha uma pessoa ativa da lista de corretores.", "type": "value_error"}])
        atual, _, _ = self.config(caller.org_id)
        if entrada.versao_base != atual:
            raise conflito("versao_desatualizada", versao_atual=atual)
        if not self.repo.gravar_config(caller.org_id, atual + 1, conteudo.model_dump(mode="json"), caller.user_id):
            raise conflito("versao_desatualizada", versao_atual=self.config(caller.org_id)[0])
        res = Resultado(200, self._config_resposta(caller.org_id))
        self._guardar(caller, chave, h, res)
        return res

    # ------------------------------------------------------------------ team

    def equipe(self, caller: Caller) -> list[dict[str, Any]]:
        self._so_equipe(caller)
        guardados = self.repo.listar_papeis(caller.org_id)
        out = []
        for m in self.identidade.equipe(caller.org_id):
            base = {"dono": cat.DONO, "admin": cat.ADMIN}.get(str(m.get("papel")))
            papeis = set(guardados.get(m["user_id"], ())) | ({base} if base else set())
            out.append({"user_id": m["user_id"], "nome": m.get("nome"), "papeis": sorted(papeis)})
        return out

    def definir_papeis(self, caller: Caller, user_id: str, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        if not caller.is_dono:
            raise proibido()
        if (r := self._replay(caller, chave, h)) is not None:
            return r
        try:
            body = schemas.PapeisIn.model_validate(corpo)
            uid = str(uuid.UUID(str(user_id)))
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        except ValueError:
            raise invalido("participante_invalido") from None
        if uid not in self._membros(caller.org_id):
            raise invalido("participante_invalido")
        self.repo.gravar_papeis(caller.org_id, uid, sorted(set(body.papeis)), caller.user_id)
        alvo = next(m for m in self.equipe(caller) if m["user_id"] == uid)
        res = Resultado(200, alvo)
        self._guardar(caller, chave, h, res)
        return res

    # ------------------------------------------------------------------ brokers

    def corretores(self, caller: Caller) -> list[dict[str, Any]]:
        self._so_equipe(caller)
        return [{"id": c["id"], "nome": c["nome"]} for c in self.fontes.corretores(caller.org_id) if c.get("ativo", True)]

    # ------------------------------------------------------------------ lead sources and the hand-made lead

    def origens(self, caller: Caller) -> list[dict[str, Any]]:
        """The active sources of the org for the "where did it come from?" choice: portals and Meta first, then the rest in the org's own order."""
        self._so_equipe(caller)
        ativas = [o for o in self.fontes.origens(caller.org_id) if o.get("ativo", True)]

        def destaque(o: dict[str, Any]) -> int:
            return 0 if (o.get("categoria") in cat.ORIGENS_EM_DESTAQUE_CATEGORIAS or str(o["slug"]).startswith(cat.ORIGENS_EM_DESTAQUE_PREFIXOS)) else 1

        ativas.sort(key=lambda o: (destaque(o), o.get("ordem") or 0, str(o.get("label") or "")))
        return [{"slug": o["slug"], "label": o.get("label"), "categoria": o.get("categoria"), "destaque": destaque(o) == 0} for o in ativas]

    def criar_lead(self, caller: Caller, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        """Add a lead by hand and open its case at once (contract section 5a). Independent of the intake switch and source list."""
        self._so_equipe(caller)
        _, cfg, existe = self.config(caller.org_id)
        if not (existe and cfg.ativo):
            raise proibido("modulo_desligado")
        if not domain.pode_criar_lead(caller):
            raise proibido()
        if (r := self._replay(caller, chave, h)) is not None:
            return r
        try:
            body = schemas.LeadNovoIn.model_validate(corpo)
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False)),
                            {"telefone": "Digite o telefone com DDD."}) from None
        org = caller.org_id
        origens, roster = _juntos(lambda: self.fontes.origens(org), lambda: self.fontes.corretores(org))
        origem = next((o for o in origens if o["slug"] == body.origem and o.get("ativo", True)), None)
        if origem is None:
            raise invalido("origem_invalida", "Escolha de onde o lead veio, na lista.")
        corretor = str(body.corretor_id) if body.corretor_id else None
        if corretor and corretor not in {c["id"] for c in roster if c.get("ativo", True)}:
            raise invalido("corretor_invalido")
        codigo = None
        if body.imovel_codigo:
            codigo = self.fontes.resolver_imovel(org, body.imovel_codigo)
            if codigo is None:
                raise invalido("imovel_invalido", "Não encontrei esse imóvel pelo código.")
        agora = self.clock()
        # "Chegou em": the REAL arrival of a lead typed in late (default now). It is the case's entry, the event's occurred_at and the lead's
        # arrival day (every lead metric's cohort); the lead row's created_at and the event's recorded_at stay the recording moment.
        chegou = agora if body.chegou_em is None else domain.momento_real(
            body.chegou_em, agora, "chegou_em", "O lead não pode ter chegado no futuro. Confira o dia e a hora.",
            "A data de chegada não pode ser de mais de um ano atrás.")
        lead_id = str(uuid.uuid5(uuid.UUID(chave), "lead"))          # one key, one lead: two concurrent submits land on the same row
        lead = self.fontes.criar_lead(org, lead_id, {"nome": body.nome, "telefone": body.telefone, "origem_id": origem["id"], "origem_slug": origem["slug"],
                                                     "imovel_codigo": codigo, "corretor_id": corretor, "data_entrada": domain.hoje_de(chegou).isoformat(),
                                                     "criado_em": agora})
        cliente = (lead or {}).get("cliente_id")
        if not cliente:
            logger.error("pre_venda: hand-made lead %s saved but its person could not be attached (org %s)", lead_id, org)
            raise erro(503, "servico_indisponivel")
        cliente = str(cliente)
        versao_cfg = self.config(org)[0]
        caso_id = self.repo.caso_do_lead(org, lead_id) or str(uuid.uuid5(uuid.UUID(org), lead_id))
        meta = {"actor_id": caller.user_id, "actor_kind": "user", "source": "manual", "correlation_id": chave}
        reentrada = False
        aberto = self.repo.caso_aberto_da_pessoa(org, cliente)
        if aberto and str(aberto["caso_id"]) != caso_id:
            reentrada, caso_id = True, str(aberto["caso_id"])
        elif not aberto:
            anterior = self.repo.ultimo_caso_encerrado_da_pessoa(org, cliente)
            dados = {"lead_id": lead_id, "cliente_id": cliente, "fonte": origem["slug"], "imovel_codigo": codigo, "entrou_em": chegou.isoformat(),
                     "config_versao": versao_cfg, "cadastro": "manual"}
            if corretor:
                dados["corretor_id"] = corretor
            if anterior:
                dados["caso_anterior_id"] = str(anterior["caso_id"])
            ev = NewEvent("lead_recebido", dados, event_id=str(uuid.uuid5(uuid.UUID(caso_id), "lead_recebido")), metadata=meta, occurred_at=chegou.isoformat())
            eventos = [ev]
            if corretor:                          # who registers the lead already chose the broker: that IS the designation, never asked again
                eventos.append(NewEvent("corretor_designado", {"corretor_id": corretor, "config_versao": versao_cfg,
                                                               "volta_em": (domain.hoje_de(agora) + timedelta(days=1)).isoformat()},
                                        event_id=str(uuid.uuid5(uuid.UUID(caso_id), "corretor_designado")), metadata=meta, occurred_at=chegou.isoformat()))
            out = self.store.append(org, cat.STREAM, caso_id, eventos, expected_version=0)
            if out.status == "refused" and out.code == "projection_failed":       # lost a race to another case of the same person: this lead is a re-entry
                outro = self.repo.caso_aberto_da_pessoa(org, cliente)
                if outro:
                    reentrada, caso_id = True, str(outro["caso_id"])
                else:
                    raise erro(503, "servico_indisponivel")
            elif out.status not in ("ok", "replayed"):
                logger.error("pre_venda: manual case append refused org=%s lead=%s status=%s code=%s", org, lead_id, out.status, out.code)
                raise erro(503, "servico_indisponivel")
        if reentrada:
            ev = NewEvent("reentrada_registrada", {"lead_id": lead_id, "config_versao": versao_cfg, "cadastro": "manual"},
                          event_id=str(uuid.uuid5(uuid.UUID(caso_id), lead_id)), metadata=meta, occurred_at=chegou.isoformat())
            out = self.store.append(org, cat.STREAM, caso_id, [ev], expected_version=ANY_VERSION)
            if out.status not in ("ok", "replayed"):
                logger.error("pre_venda: manual re-entry refused org=%s case=%s code=%s", org, caso_id, out.code)
                raise erro(503, "servico_indisponivel")
        caso = self.carregar(org, caso_id)
        res = Resultado(200 if reentrada else 201, {"caso_id": caso_id, "lead_id": lead_id, "cliente_id": cliente, "reentrada": reentrada, "situacao": caso.situacao,
                                                   "origem": {"slug": origem["slug"], "label": origem.get("label")}, "caso": self._corpo_caso(caller, caso)})
        self._guardar(caller, chave, h, res)
        return res

    # ------------------------------------------------------------------ shared item parts

    def _encerramento(self, tipo: Optional[str], chave: Optional[str], motivos: dict[str, str]) -> Optional[dict[str, Any]]:
        if not tipo:
            return None
        return {"tipo": tipo, "motivo_chave": chave, "motivo": (motivos.get(chave) or chave) if chave else None}

    def _imovel(self, codigo: Optional[str], imoveis: dict[str, dict[str, Any]]) -> Optional[dict[str, Any]]:
        if not codigo:
            return None
        i = imoveis.get(codigo)
        # a launch name with no Vista record is shown as the property's NAME: no reference, no error
        return {"codigo": codigo, "titulo": titulo_do_caso(codigo, i), "valor_centavos": (i or {}).get("valor_centavos"),
                "referencia": ficha.referencia_do_imovel(codigo, i)}

    def imovel_ficha(self, caller: Caller, codigo: str) -> dict[str, Any]:
        """What a form may suggest once a property is named: its name, reference and captador. Reads only what the intake already stored."""
        self._so_equipe(caller)
        org = caller.org_id
        canonico = self.fontes.resolver_imovel(org, codigo)
        if canonico is None:
            return {"conhecido": False, "codigo": None, "titulo": None, "captador": None}
        imoveis, linhas, roster = _juntos(lambda: self.fontes.imoveis(org, [canonico]), lambda: self.fontes.corretores_dos_imoveis(org, [canonico.strip().upper()]),
                                          lambda: self.fontes.corretores(org))
        row = imoveis.get(canonico)
        ativos = {c["id"]: c["nome"] for c in roster if c.get("ativo", True)}
        cap = ficha.captador_do_imovel(row, linhas.get(canonico.strip().upper(), []), ativos)
        return {"conhecido": row is not None, "codigo": canonico, "titulo": (row or {}).get("titulo"), "captador": cap, "sugerido": ficha.sugerivel(cap)}

    # ------------------------------------------------------------------ the case body

    def _texto_evento(self, e: dict[str, Any], corretores: dict[str, str], corpos: dict[str, dict[str, Any]], rot: dict[str, str], motivos: dict[str, str]) -> str:
        t, d = e["tipo"], e["data"]
        texto = lambda k: (corpos.get(d.get(k) or "") or {}).get("texto")  # noqa: E731
        if t == "lead_recebido":
            if d.get("cadastro") == "manual":
                return "Lead cadastrado à mão"
            return "Lead recebido, a conferir" if d.get("situacao_inicial") == "conferir" else "Lead recebido"
        if t == "reentrada_registrada":
            return "O cliente entrou em contato de novo"
        if t == "corretor_designado":
            nome = corretores.get(d.get("corretor_id") or "") or "corretor"
            return f"Corretor escolhido: {nome}" if d.get("volta_em") else f"Corretor trocado para {nome}"
        if t == "visita_marcada":
            return f"Visita marcada para {_dm(d.get('data'))} às {d['hora']}" if d.get("hora") else f"Visita marcada para {_dm(d.get('data'))}"
        if t == "visita_feita":
            return "A visita aconteceu"
        if t == "visita_nao_aconteceu":
            return "A visita não aconteceu"
        if t == "conversa_continuada":
            passo = texto("proximo_passo_id")
            return f"Continua conversando. Próximo passo: {passo}. Volta em {_dm(d.get('volta_em'))}" if passo else f"Continua conversando. Volta em {_dm(d.get('volta_em'))}"
        if t == "cliente_sem_resposta":
            return "O cliente não responde"
        if t == "cliente_respondeu":
            return "O cliente respondeu"
        if t == "adiado":
            return f"Adiado para {_dm(d.get('volta_em'))}"
        if t == "retorno_remarcado":
            return f"Próxima data mudada para {_dm(d.get('volta_em'))}"
        if t == "proximo_passo_escrito":
            return f"Próximo passo escrito: {texto('passo_id') or ''}".strip()
        if t == "proximo_passo_limpo":
            return "Próximo passo voltou ao padrão"
        if t == "situacao_conferida":
            return f"Situação conferida: {rot.get(d.get('situacao') or '') or cat.ROTULOS_SITUACAO.get(d.get('situacao') or '', '?')}"
        if t == "caso_encerrado":
            motivo = texto("motivo_id") or motivos.get(d.get("motivo_chave") or "") or d.get("motivo_chave")
            return f"Encerrado: {motivo}" if motivo else "Encerrado"
        if t == "caso_reaberto":
            return "Reaberto"
        if t == "credito_pedido":
            return "Crédito pedido: aguardando a aprovação"
        if t == "credito_aprovado":
            return f"Crédito aprovado no app do banco do cliente, em {_dm(d.get('aprovado_em'))}" if d.get("origem") == "banco" else f"Crédito aprovado conosco, em {_dm(d.get('aprovado_em'))}"
        if t == "credito_recusado":
            return {"tentar_de_novo": f"Crédito recusado. Vai tentar de novo em {_dm(d.get('volta_em'))}", "pagar_a_vista": "Crédito recusado. O cliente vai pagar à vista"}.get(
                d.get("proximo") or "", "Crédito recusado")
        if t == "proposta_vinculada":
            return "Proposta feita"
        if t == "anotacao_registrada":
            return f"Anotação: {texto('nota_id') or ''}".strip()
        if t == "perfil_atualizado":
            return "Perfil atualizado"
        if t == "cliente_unificado":
            return "Pessoa unificada com outro cadastro"
        if t == "pessoa_removida":
            return "Pessoa removida"
        if t == "documento_anexado":
            from app.modules.processos.documentos_etapas import categorias_do_lead
            rotulo = (categorias_do_lead().get(d.get("categoria") or "") or {}).get("rotulo")
            return f"Documento recebido: {rotulo}" if rotulo else "Documento recebido"
        return t

    def _corpo_caso(self, caller: Caller, caso: Caso, previo: Optional[tuple[Any, Any]] = None) -> dict[str, Any]:
        """`previo` = (config triple, roster) the caller already read in this request: they are not read twice."""
        org = caller.org_id
        triple, roster = previo if previo else (None, None)
        versao, cfg, existe = triple if triple else (None, None, None)
        lidos = _juntos(
            (lambda: self.config(org)) if previo is None else (lambda: (versao, cfg, existe)), lambda: self.repo.ler_dossie(org, caso.id),
            lambda: self.fontes.ficha(org, [caso.cliente_id] if caso.cliente_id else [], caso.lead_ids,
                                      [caso.imovel_codigo.strip().upper()] if caso.imovel_codigo else []),
            (lambda: self.fontes.corretores(org)) if previo is None else (lambda: roster),
            lambda: self.fontes.imoveis(org, [c for c in dict.fromkeys([caso.imovel_codigo, caso.visita_imovel, *caso.visitados]) if c]),
            lambda: self._nomes(org, {e["ator_id"] or "" for e in caso.eventos}))
        (versao, cfg, existe), dossie, extra, roster, imoveis, atores = lidos
        pessoas, leads, rotulos, do_imovel = extra["pessoas"], extra["leads"], extra["rotulos"], extra["do_imovel"]
        pessoa = pessoas.get(caso.cliente_id or "", {})
        nomes_corretor = {c["id"]: c["nome"] for c in roster}
        rot, hoje = cfg.rotulos.situacoes, domain.hoje_de(self.clock())
        motivos = {m.chave: (m.rotulo or m.chave) for m in cfg.motivos}
        ctx = self._ctx(caller, str(uuid.uuid4()), versao, cfg, roster)
        lista_acoes = acoes.montar(caso, caller, ctx, [(m.chave, m.rotulo or m.chave) for m in cfg.motivos],
                                   [(c["id"], c["nome"]) for c in roster if c.get("ativo", True)], rot) if (existe and cfg.ativo) else []
        imovel = self._imovel(caso.imovel_codigo, imoveis)
        corpos = dossie["corpos"]
        historico = [{"quando": _t(e["em"]), "registrado_em": _registrado_em(e), "autor": "Sistema" if e["ator_kind"] == "system" else (atores.get(e["ator_id"] or "") or None),
                      "texto": self._texto_evento(e, nomes_corretor, corpos, rot, motivos)} for e in reversed(caso.eventos)]
        passo = (corpos.get(caso.proximo_passo_id or "") or {}).get("texto") if caso.situacao == "conversando" else None
        livre = (corpos.get(caso.passo_livre_id or "") or {}).get("texto") if caso.passo_livre_id and domain._acompanhavel(caso) else None
        ativos = {c["id"]: c["nome"] for c in roster if c.get("ativo", True)}
        imovel_row = imoveis.get(caso.imovel_codigo or "")
        campanha = ficha.perfil_da_campanha((ficha.lead_mais_novo(leads) or {}).get("qualificacao_form"), caso.imovel_codigo, imovel_row)
        captador = ficha.captador_do_imovel(imovel_row, do_imovel.get((caso.imovel_codigo or "").strip().upper(), []), ativos)
        tarefa = domain.tarefa_de(caso.situacao, caso.volta_em, hoje, bool(caso.credito_aprovado_origem))
        encerramento = self._encerramento(caso.encerramento, caso.motivo_chave, motivos)
        if encerramento is not None:
            encerramento["motivo_texto"] = (corpos.get(caso.motivo_id or "") or {}).get("texto")
        corretor = {"id": caso.corretor_id, "nome": nomes_corretor.get(caso.corretor_id or "")} if caso.corretor_id else None
        return {
            "id": caso.id, "versao": caso.versao, "cliente": {"nome": pessoa.get("nome"), "telefone": pessoa.get("telefone")},
            "origem": {"fonte": caso.fonte, "rotulo": ficha.nome_da_origem(caso.fonte, rotulos)}, "imovel": imovel,
            "situacao": caso.situacao, "rotulo": rot.get(caso.situacao) or cat.ROTULOS_SITUACAO[caso.situacao],
            "tarefa": (livre or tarefa) if tarefa else None, "corretor": corretor, "volta_em": caso.volta_em,
            "atrasado_dias": domain.atraso_dias(caso.situacao, caso.volta_em, hoje), "visitas": caso.visitas, "visita_em": caso.visita_em,
            "visita_hora": caso.visita_hora,
            "visita_imovel": self._imovel(caso.visita_imovel, imoveis),
            # the properties whose visit happened: each one can become its own proposal (a lead may have several at the same time)
            "visitados": [self._imovel(c, imoveis) for c in caso.visitados],
            "entrou_em": _t(caso.entrou_em), "situacao_desde": _t(caso.situacao_desde), "reentradas": caso.reentradas, "reentrada_em": _t(caso.reentrada_em),
            "terminal": caso.terminal, "encerramento": encerramento, "caso_anterior_id": caso.caso_anterior_id, "proximo_passo": passo, "perfil": dossie["criterios"],
            "perfil_campanha": {k: v for k, v in campanha.items() if k not in dossie["criterios"]},
            "passo_livre": livre, "passo_padrao": cat.TAREFA_DA_SITUACAO.get(caso.situacao) if domain._acompanhavel(caso) else None,
            "captador": captador, "responsavel": ficha.responsavel_do_caso(caso.corretor_id, caso.aberto, str(cfg.entrada.responsavel_id) if cfg.entrada.responsavel_id else None, ativos),
            "forma_pagamento": caso.forma_pagamento,
            "credito": {"aprovado": bool(caso.credito_aprovado_origem), "origem": caso.credito_aprovado_origem, "aprovado_em": caso.credito_aprovado_em, "recusas": caso.credito_recusas,
                        "banco": caso.banco, "usa_fgts": caso.usa_fgts, "clt": caso.clt},
            "historico": historico, "acoes": lista_acoes, "processos": list(caso.processos),
            "proposta_sugerida": {"cliente_id": caso.cliente_id, "cliente_nome": pessoa.get("nome"), "imovel_codigo": caso.imovel_codigo,
                                  "imovel_titulo": (imovel or {}).get("titulo"), "valor_centavos": (imovel or {}).get("valor_centavos"),
                                  "corretor_id": caso.corretor_id, "corretor_nome": nomes_corretor.get(caso.corretor_id or "")},
        }

    def _visivel(self, caller: Caller, caso_id: str) -> Caso:
        caso = self.carregar(caller.org_id, caso_id)
        if not domain.pode_ver(caller, caso):
            raise nao_encontrado()
        return caso

    def ler(self, caller: Caller, caso_id: str) -> dict[str, Any]:
        return self._corpo_caso(caller, self._visivel(caller, caso_id))

    # ------------------------------------------------------------------ list

    def lista(self, caller: Caller, *, aba: str, q: Optional[str], situacao: Optional[str], corretor: Optional[str], limite: int, cursor: Optional[str]) -> dict[str, Any]:
        self._so_equipe(caller)
        if aba not in cat.ABAS or (situacao is not None and situacao not in cat.SITUACOES):
            raise invalido("campo_invalido", "Filtro inválido.")
        if corretor is not None:
            try:
                corretor = str(uuid.UUID(corretor))
            except ValueError:
                raise invalido("campo_invalido", "Filtro inválido.") from None
        inicio = _cursor(cursor)
        (versao, cfg, _), todas, roster = _juntos(lambda: self.config(caller.org_id), lambda: self.repo.listar_casos(caller.org_id), lambda: self.fontes.corretores(caller.org_id))
        hoje = domain.hoje_de(self.clock())

        def e_tarefa(r: dict[str, Any]) -> bool:
            return domain.e_tarefa_de(caller, r["situacao"], r.get("volta_em"), hoje)

        def na_aba(r: dict[str, Any], a: str) -> bool:
            return e_tarefa(r) if a == "tarefas" else (r["situacao"] == "encerrado") if a == "encerrados" else r["situacao"] != "encerrado"

        contagens = {"abas": {a: sum(1 for r in todas if na_aba(r, a)) for a in cat.ABAS},
                     "situacoes": {s: sum(1 for r in todas if r["situacao"] == s) for s in cat.SITUACOES}}
        sel = [r for r in todas if na_aba(r, aba) and (situacao is None or r["situacao"] == situacao) and (corretor is None or str(r.get("corretor_id") or "") == corretor)]
        nomes_corretor = {c["id"]: c["nome"] for c in roster}
        busca = dobrar(q) if q and q.strip() else None
        pessoas = self.fontes.pessoas(caller.org_id, [r["cliente_id"] for r in sel if r.get("cliente_id")]) if busca else {}
        if busca:
            digitos = schemas.so_digitos(busca)
            sel = [r for r in sel if busca in dobrar((pessoas.get(r.get("cliente_id") or "") or {}).get("nome")) or busca in dobrar(r.get("imovel_codigo"))
                   or busca in dobrar(nomes_corretor.get(str(r.get("corretor_id") or "")))
                   or (digitos and digitos in schemas.so_digitos((pessoas.get(r.get("cliente_id") or "") or {}).get("telefone") or ""))]
        if aba == "tarefas":
            sel.sort(key=lambda r: (-domain.atraso_dias(r["situacao"], r.get("volta_em"), hoje), str(r["entrou_em"])))
        pagina = sel[inicio:inicio + limite]
        pessoas_pagina, imoveis, livres = _juntos(
            lambda: pessoas if busca else self.fontes.pessoas(caller.org_id, [r["cliente_id"] for r in pagina if r.get("cliente_id")]),
            lambda: self.fontes.imoveis(caller.org_id, [r["imovel_codigo"] for r in pagina if r.get("imovel_codigo")]),
            lambda: self.repo.ler_corpos(caller.org_id, [str(r["passo_livre_id"]) for r in pagina if r.get("passo_livre_id")]))   # one read for the whole page
        pessoas = pessoas_pagina
        rot = cfg.rotulos.situacoes
        motivos = {m.chave: (m.rotulo or m.chave) for m in cfg.motivos}
        ctx = self._ctx(caller, str(uuid.uuid4()), versao, cfg, roster)
        itens = []
        for r in pagina:
            cid = str(r["corretor_id"]) if r.get("corretor_id") else None
            itens.append({"id": str(r["caso_id"]), "cliente": {"nome": (pessoas.get(r.get("cliente_id") or "") or {}).get("nome")},
                          "imovel": self._imovel(r.get("imovel_codigo"), imoveis), "situacao": r["situacao"],
                          "rotulo": rot.get(r["situacao"]) or cat.ROTULOS_SITUACAO[r["situacao"]], "tarefa": self._tarefa_da_linha(r, livres, hoje),
                          "corretor": {"id": cid, "nome": nomes_corretor.get(cid)} if cid else None,
                          "volta_em": domain.parse_dia(r.get("volta_em")).isoformat() if domain.parse_dia(r.get("volta_em")) else None,
                          "atrasado_dias": domain.atraso_dias(r["situacao"], r.get("volta_em"), hoje), "visitas": int(r.get("visitas") or 0),
                          "entrou_em": _t(r["entrou_em"]), "encerramento": self._encerramento(r.get("encerramento"), r.get("motivo_chave"), motivos),
                          "acoes": acoes.da_linha(r, caller, ctx) if cfg.ativo else []})
        return {"itens": itens, "contagens": contagens, "cursor": _proximo(inicio, limite, len(sel))}

    @staticmethod
    def _tarefa_da_linha(r: dict[str, Any], livres: dict[str, dict[str, Any]], hoje: Any) -> Optional[str]:
        """The task wording of a row: the free next step of THAT case when it is written (and the case has a task today), else the standard one."""
        tarefa = domain.tarefa_de(r["situacao"], r.get("volta_em"), hoje, bool(r.get("credito_aprovado_origem")))
        return ((livres.get(str(r.get("passo_livre_id") or "")) or {}).get("texto") or tarefa) if tarefa else None

    # ------------------------------------------------------------------ numbers

    def numeros(self, caller: Caller) -> dict[str, Any]:
        self._so_equipe(caller)
        (versao, cfg, _), rows, roster = _juntos(lambda: self.config(caller.org_id), lambda: self.repo.listar_casos(caller.org_id), lambda: self.fontes.corretores(caller.org_id))
        hoje = domain.hoje_de(self.clock())
        rot = cfg.rotulos.situacoes
        motivos = {m.chave: (m.rotulo or m.chave) for m in cfg.motivos}
        nomes = {c["id"]: c["nome"] for c in roster}

        def dias_desde(v: Any) -> int:
            d = domain.parse_dt(v)
            return max(0, (hoje - domain.hoje_de(d)).days) if d else 0

        por_situacao = []
        for s in cat.SITUACOES:
            grupo = [r for r in rows if r["situacao"] == s]
            por_situacao.append({"situacao": s, "rotulo": rot.get(s) or cat.ROTULOS_SITUACAO[s], "total": len(grupo),
                                 "mais_antigo_dias": max((dias_desde(r["situacao_desde"]) for r in grupo), default=None)})
        corretores: dict[str, dict[str, Any]] = {}
        for r in rows:
            if r.get("corretor_id"):
                c = corretores.setdefault(str(r["corretor_id"]), {"corretor_id": str(r["corretor_id"]), "nome": nomes.get(str(r["corretor_id"])), "leads": 0, "visitas": 0, "propostas": 0})
                c["leads"] += 1
                c["visitas"] += int(r.get("visitas") or 0)
                c["propostas"] += 1 if r["situacao"] == "proposta" else 0
        encerr: dict[Optional[str], int] = {}
        for r in rows:
            if r.get("encerramento") == "descartado":
                encerr[r.get("motivo_chave")] = encerr.get(r.get("motivo_chave"), 0) + 1
        return {
            "totais": {"chegaram": len(rows), "em_andamento": sum(1 for r in rows if r["situacao"] not in ("encerrado", "proposta")),
                       "visitas_feitas": sum(int(r.get("visitas") or 0) for r in rows), "propostas": sum(1 for r in rows if r["situacao"] == "proposta")},
            "por_situacao": por_situacao,
            "por_corretor": sorted(corretores.values(), key=lambda c: (-c["leads"], str(c["nome"]))),
            "encerramentos": sorted(({"motivo_chave": k, "motivo": motivos.get(k, k) if k else "Sem motivo", "total": n} for k, n in encerr.items()),
                                    key=lambda m: (-m["total"], str(m["motivo_chave"]))),
            "silencio": {"ficaram_sem_resposta": sum(1 for r in rows if int(r.get("sem_resposta_n") or 0) > 0),
                         "responderam_depois": sum(1 for r in rows if int(r.get("respondeu_n") or 0) > 0)},
        }

    # ------------------------------------------------------------------ commands

    def comando(self, caller: Caller, caso_id: str, comando: str, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        self._so_equipe(caller)
        if comando not in cat.COMANDOS:
            raise nao_encontrado("comando_desconhecido")
        caso, (versao_cfg, cfg, existe), anterior, roster = _juntos(                   # four independent reads at once
            lambda: self._visivel(caller, caso_id), lambda: self.config(caller.org_id),
            lambda: self.repo.ler_idempotencia(caller.org_id, caller.user_id, chave), lambda: self.fontes.corretores(caller.org_id))
        if not (existe and cfg.ativo):
            raise proibido("modulo_desligado")
        if not domain.pode_no_caso(caller, comando, caso):
            raise proibido()
        if (r := self._replay_de(anterior, h)) is not None:
            return r
        try:
            body = schemas.MODELOS[comando].model_validate(corpo).model_dump()
        except ValidationError as exc:
            raise lista_422(json.loads(exc.json(include_url=False, include_context=False))) from None
        esperado = body.pop("expected_version", None)
        if esperado is None:
            raise invalido("expected_version_obrigatorio")
        if esperado != caso.versao:
            raise conflito("versao_desatualizada", versao_atual=caso.versao)
        if comando == "marcar_visita" and body.get("imovel_codigo"):
            canonico = self.fontes.resolver_imovel(caller.org_id, body["imovel_codigo"])
            if canonico is None:
                raise invalido("imovel_invalido", "Não encontrei esse imóvel pelo código.")
            body["imovel_codigo"] = canonico
        ctx = self._ctx(caller, chave, versao_cfg, cfg, roster)
        dec = domain.decidir(comando, body, caso, ctx)
        meta = {"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave}
        # occurred_at = when it HAPPENED (a back-filled visit: its real moment); recorded_at is stamped by the store, always the server's now
        ocorreu = dec.ocorrido_em or ctx.agora.isoformat()
        eventos = [NewEvent(t, d, event_id=str(uuid.uuid5(uuid.UUID(chave), f"ev{i}")), metadata=meta, occurred_at=ocorreu) for i, (t, d) in enumerate(dec.eventos)]
        out = self.store.append(caller.org_id, cat.STREAM, caso.id, eventos, expected_version=caso.versao)
        if out.status == "conflict":
            raise conflito("versao_desatualizada", versao_atual=out.current_version)
        if out.status == "refused":
            if out.code == "projection_failed":
                raise conflito("transicao_invalida")          # the one-open-case-per-person index said no
            logger.error("pre_venda: append refused org=%s code=%s", caller.org_id, out.code)
            raise erro(422 if out.code in ("invalid_data", "invalid_event") else 503, "campo_invalido" if out.code in ("invalid_data", "invalid_event") else "servico_indisponivel")
        escritas = [(lambda t=tipo, i=corpo_id, x=texto: self.repo.gravar_corpo(caller.org_id, caso.id, t, i, x, caller.user_id)) for tipo, corpo_id, texto in dec.corpos]
        if dec.mesclar_criterios is not None:                  # idempotent upserts (also on a replayed append), together
            escritas.append(lambda: self.repo.mesclar_criterios(caller.org_id, caso.id, dec.mesclar_criterios, caller.user_id))
        if escritas:
            _juntos(*escritas)
        if comando == "registrar_proposta" and self.processos_repo is not None:     # the lead's files go with it (by reference, idempotent)
            from .documentos import levar_ao_processo
            levar_ao_processo(store=self.store, processos_repo=self.processos_repo, docs_repo=self.repo, org_id=caller.org_id,
                              caso=self.carregar(caller.org_id, caso.id), processo_id=str(body["processo_id"]), actor_id=caller.user_id,
                              correlation_id=chave)
            if self.guardar_da_venda is not None:                                   # the property is known now: its papers go to its box
                self.guardar_da_venda(caller.org_id, str(body["processo_id"]), caller.user_id)
        res = Resultado(200, self._corpo_caso(caller, self.carregar(caller.org_id, caso.id), ((versao_cfg, cfg, existe), roster)))
        self._guardar(caller, chave, h, res)
        return res
