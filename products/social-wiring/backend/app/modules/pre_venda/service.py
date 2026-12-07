"""`PreVendaServico` -- the application service behind `/api/assistant/pre-venda` (blocking; the router runs it in a thread).

Load -> visibility (404) -> command known (404) -> module on (403) -> role (403) -> idempotent replay -> validate (422) -> version (409) -> DECIDE
(domain, pure) -> APPEND (event store, optimistic) -> bodies (idempotent upserts, also on a replayed append) -> refreshed case body.
Lists read the projection; a command decides on the folded stream. The role comes from the trusted rows (membership + `pre_venda_papeis`),
never from what the BFF says.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from pydantic import ValidationError

from noctusai_lib.domain.event_store import NewEvent
from noctusai_lib.primitives.accents import fold_accents

from . import acoes, catalogo as cat, domain, schemas
from .domain import Caller, Caso, Ctx
from .errors import conflito, erro, invalido, lista_422, nao_encontrado, proibido
from .fontes import Fontes
from .repo import PreVendaRepo

logger = logging.getLogger(__name__)

ROTULO_EVENTO = {
    "lead_recebido": "Atendimento aberto", "reentrada_registrada": "Cliente voltou a entrar em contato", "contato_registrado": "Contato registrado",
    "perfil_atualizado": "Perfil atualizado", "etapa_definida": "Etapa definida", "encaminhado_ao_coordenador": "Encaminhado ao coordenador",
    "devolvido_ao_primeiro_contato": "Devolvido ao primeiro contato", "corretor_designado": "Corretor designado", "corretor_aceitou": "Corretor aceitou",
    "corretor_recusou": "Corretor recusou", "lead_devolvido": "Corretor devolveu o atendimento", "visita_agendada": "Visita agendada",
    "visita_resultado_registrado": "Resultado da visita registrado", "descarte_sugerido": "Descarte sugerido", "descarte_confirmado": "Descarte confirmado",
    "descarte_recusado": "Descarte recusado", "caso_reaberto": "Atendimento reaberto", "proposta_vinculada": "Proposta vinculada",
    "proposta_desfeita": "Proposta desfeita", "contato_classificado": "Contato classificado", "cliente_cobrou_retorno": "Cliente cobrou retorno",
    "cliente_unificado": "Pessoa unificada com outro cadastro", "pessoa_removida": "Pessoa removida",
}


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


class PreVendaServico:
    def __init__(self, *, store: Any, repo: PreVendaRepo, identidade: Any, fontes: Fontes, clock: Optional[Callable[[], datetime]] = None) -> None:
        self.store, self.repo, self.identidade, self.fontes = store, repo, identidade, fontes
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
        base = {"dono": cat.DONO, "admin": cat.ADMIN, "corretor": cat.CORRETOR}.get(str(membro.get("papel")))
        papeis = set(self.repo.ler_papeis(org_id, user_id)) | ({base} if base else set())
        nome = (self.identidade.pessoas(org_id, [user_id]).get(user_id) or {}).get("nome")
        return Caller(user_id=user_id, org_id=org_id, papeis=frozenset(papeis), nome=nome)

    def _nomes(self, org_id: str, ids: set[str]) -> dict[str, Optional[str]]:
        pessoas = self.identidade.pessoas(org_id, sorted(i for i in ids if i)) if ids else {}
        return {i: v.get("nome") for i, v in pessoas.items()}

    def _membros(self, org_id: str) -> frozenset[str]:
        return frozenset(m["user_id"] for m in self.identidade.equipe(org_id) if m.get("papel") in ("dono", "admin", "corretor"))

    def _ctx(self, caller: Caller, chave: str, cfg_versao: int, cfg: schemas.ConfigConteudo) -> Ctx:
        return Ctx(agora=self.clock(), config_versao=cfg_versao, comando_id=chave, motivos_validos=tuple(m.chave for m in cfg.motivos),
                   membros_validos=self._membros(caller.org_id), prazo_nutrir_dias=cfg.prazos.retorno_nutrir_dias)

    def _replay(self, caller: Caller, chave: str, h: str) -> Optional[Resultado]:
        prior = self.repo.ler_idempotencia(caller.org_id, caller.user_id, chave)
        if prior is None:
            return None
        if prior["body_hash"] != h:
            raise invalido("idempotency_key_reuse")
        return Resultado(int(prior["status"]), prior["resposta"], replayed=True)

    def _guardar(self, caller: Caller, chave: str, h: str, res: Resultado) -> None:
        self.repo.gravar_idempotencia(caller.org_id, caller.user_id, chave, h, res.status, res.data)

    # ------------------------------------------------------------------ identity and configuration

    def eu(self, caller: Caller) -> dict[str, Any]:
        _, cfg, existe = self.config(caller.org_id)
        return {"user_id": caller.user_id, "nome": caller.nome, "papeis": sorted(caller.papeis), "ativo": bool(existe and cfg.ativo)}

    def _config_resposta(self, org_id: str) -> dict[str, Any]:
        versao, cfg, existe = self.config(org_id)
        papeis = self.repo.listar_papeis(org_id)
        tem = lambda p: any(p in v for v in papeis.values())  # noqa: E731
        rot = cfg.rotulos
        return {"versao": versao, "ativo": bool(existe and cfg.ativo), "validos": bool(existe and tem(cat.PC) and tem(cat.CO)),
                "entrada": cfg.entrada.model_dump(mode="json"), "roteiros": [r.model_dump(mode="json") for r in cfg.roteiros],
                "motivos": [m.model_dump(mode="json") for m in cfg.motivos], "prazos": cfg.prazos.model_dump(mode="json"),
                "documentos_visita": [d.model_dump(mode="json") for d in cfg.documentos_visita],
                "etapas": cat.etapas_catalogo(rot.etapas), "com_quem": cat.com_quem_catalogo(rot.com_quem),
                "tipos_contato": [{"chave": t, "rotulo": cat.ROTULOS_TIPO[t]} for t in cat.TIPOS_CONTATO], "criterios": cat.criterios_catalogo(),
                "rotulos": rot.model_dump(mode="json")}

    def ler_configuracao(self, caller: Caller) -> dict[str, Any]:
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
        if not caller.pode_ver_equipe:
            raise proibido()
        guardados = self.repo.listar_papeis(caller.org_id)
        out = []
        for m in self.identidade.equipe(caller.org_id):
            base = {"dono": cat.DONO, "admin": cat.ADMIN, "corretor": cat.CORRETOR}.get(str(m.get("papel")))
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

    # ------------------------------------------------------------------ the case body

    def _corpo_caso(self, caller: Caller, caso: Caso) -> dict[str, Any]:
        versao, cfg, existe = self.config(caller.org_id)
        dossie = self.repo.ler_dossie(caller.org_id, caso.id)
        pessoa = self.fontes.pessoas(caller.org_id, [caso.cliente_id] if caso.cliente_id else []).get(caso.cliente_id or "", {})
        nomes = self._nomes(caller.org_id, {caso.corretor_user_id or ""} | {e["ator_id"] or "" for e in caso.eventos})
        rot = cfg.rotulos
        resumo = dossie["corpos"].get(caso.resumo_id or "")
        descarte = None
        if caso.descarte:
            descarte = {"desfecho": caso.descarte["desfecho"], "sugerido_em": caso.descarte["em"],
                        "motivo": (dossie["corpos"].get(caso.descarte.get("motivo_id") or "") or {}).get("texto") or caso.descarte.get("motivo_chave")}
        agora = self.clock()
        ctx = self._ctx(caller, str(uuid.uuid4()), versao, cfg)
        motivos = [(m.chave, m.rotulo or m.chave) for m in cfg.motivos]
        lista_acoes = acoes.montar(caso, caller, ctx, motivos, rot.etapas) if (existe and cfg.ativo) else []
        veja_atraso = caller.ve_tudo
        sit = domain.situacao(caso)
        roteiro = next((r for r in ([x for x in cfg.roteiros if x.chave == f"{sit}.{caso.fonte}"] + [x for x in cfg.roteiros if x.chave == sit])), None)
        sugestao = None
        if roteiro is not None:
            nome = pessoa.get("nome")
            sugestao = {"chave": roteiro.chave, "titulo": roteiro.titulo, "quando_usar": roteiro.quando_usar, "proxima_acao": roteiro.proxima_acao,
                        "mensagens": [domain.preencher(m, nome, caso.imovel_codigo, caller.nome) for m in roteiro.mensagens]}
        return {
            "id": caso.id, "versao": caso.versao, "cliente": {"nome": pessoa.get("nome"), "telefone": pessoa.get("telefone")},
            "origem": {"fonte": caso.fonte, "rotulo": caso.fonte}, "imovel": {"codigo": caso.imovel_codigo} if caso.imovel_codigo else None,
            "etapa": caso.etapa, "etapa_rotulo": rot.etapas.get(caso.etapa) or cat.ROTULOS_ETAPA[caso.etapa],
            "com_quem": caso.com_quem, "com_quem_rotulo": rot.com_quem.get(caso.com_quem) or cat.ROTULOS_COM_QUEM[caso.com_quem],
            "tipo_contato": caso.tipo_contato, "temperatura": caso.temperatura,
            "corretor": {"user_id": caso.corretor_user_id, "nome": nomes.get(caso.corretor_user_id or "")} if caso.corretor_user_id else None,
            "responsavel_nome": nomes.get(caso.corretor_user_id or "") if caso.corretor_user_id else None,
            "entrou_em": caso.entrou_em, "etapa_desde": caso.etapa_desde, "posse_desde": caso.posse_desde, "primeiro_contato_em": caso.primeiro_contato_em,
            "retorno_em": caso.retorno_em, "reentradas": caso.reentradas, "reentrada_em": caso.reentrada_em, "urgente": caso.cobranca_desde is not None,
            "cobranca_desde": caso.cobranca_desde, "atrasado": bool(veja_atraso and domain.atrasado(caso, agora, cfg.prazos.model_dump())),
            "descarte_pendente": descarte, "terminal": caso.terminal, "encerramento": caso.encerramento, "caso_anterior_id": caso.caso_anterior_id,
            "dossie": {"criterios": dossie["criterios"], "resumo": resumo},
            "faltando": domain.faltando(dossie["criterios"], caso.etapa if caso.etapa in cat.QUALIFICACAO else "qualificado"),
            "oferecer_descarte": caso.ultimo_resultado == "numero_errado" and not caso.descarte and not caso.terminal,
            "roteiro_sugerido": sugestao, "acoes": lista_acoes, "processos": list(caso.processos),
        }

    def _visivel(self, caller: Caller, caso_id: str) -> Caso:
        caso = self.carregar(caller.org_id, caso_id)
        if not domain.pode_ver(caller, caso):
            raise nao_encontrado()
        return caso

    def ler(self, caller: Caller, caso_id: str) -> dict[str, Any]:
        return self._corpo_caso(caller, self._visivel(caller, caso_id))

    # ------------------------------------------------------------------ list

    @staticmethod
    def _filas(r: dict[str, Any], uid: str) -> set[str]:
        tipo = r.get("tipo_contato")
        comprador = tipo in (None, "comprador")
        pend = bool(r.get("descarte_pendente"))
        f = {"todos"}
        if r.get("corretor_user_id") == uid:
            f.add("minha")
        if pend:
            f.add("descarte")
        if comprador and not pend:
            if r["com_quem"] == "primeiro_contato":
                f.add("contato")
            if r["com_quem"] == "coordenacao" or r.get("cobranca_desde"):
                f.add("coordenacao")
            if r["com_quem"] in ("corretor_pendente", "corretor"):
                f.add("corretores")
        f |= {"parceria": {"parcerias"}, "proprietario": {"proprietarios"}, "fornecedor": {"outros"}, "outro": {"outros"}}.get(tipo or "", set())
        return f

    def lista(self, caller: Caller, *, fila: str, q: Optional[str], etapa: Optional[str], situacao: str, limite: int, cursor: Optional[str]) -> dict[str, Any]:
        if fila not in cat.FILAS or situacao not in cat.SITUACOES or (etapa is not None and etapa not in cat.ETAPAS):
            raise invalido("campo_invalido", "Filtro inválido.")
        try:
            inicio = int(base64.urlsafe_b64decode(cursor.encode()).decode().removeprefix("o:")) if cursor else 0
        except (ValueError, UnicodeError):
            raise invalido("campo_invalido", "Cursor inválido.") from None
        versao, cfg, _ = self.config(caller.org_id)
        todas = self.repo.listar_casos(caller.org_id, ve_tudo=caller.ve_tudo, primeiro_contato=cat.PC in caller.papeis, corretor_id=caller.user_id, situacao="todos")
        abertas = [r for r in todas if not r["terminal"]]
        contagens = {f: sum(1 for r in abertas if f in self._filas(r, caller.user_id)) for f in cat.FILAS}
        sel = [r for r in todas if fila in self._filas(r, caller.user_id) and (situacao == "todos" or r["terminal"] == (situacao == "encerrados"))
               and (etapa is None or r["etapa"] == etapa)]
        busca = dobrar(q) if q and q.strip() else None
        ids = [r["cliente_id"] for r in sel if r.get("cliente_id")] if busca else []
        pessoas = self.fontes.pessoas(caller.org_id, ids) if busca else {}
        if busca:
            digitos = schemas.so_digitos(busca)
            sel = [r for r in sel if busca in dobrar((pessoas.get(r.get("cliente_id") or "") or {}).get("nome")) or busca in dobrar(r.get("imovel_codigo"))
                   or (digitos and digitos in schemas.so_digitos((pessoas.get(r.get("cliente_id") or "") or {}).get("telefone") or ""))]
        pagina = sel[inicio:inicio + limite]
        if not busca:
            pessoas = self.fontes.pessoas(caller.org_id, [r["cliente_id"] for r in pagina if r.get("cliente_id")])
        nomes = self._nomes(caller.org_id, {r.get("corretor_user_id") or "" for r in pagina})
        agora = self.clock()
        itens = []
        for r in pagina:
            c = Caso(id=r["caso_id"], org_id=caller.org_id, existe=True, com_quem=r["com_quem"], etapa=r["etapa"], entrou_em=str(r["entrou_em"]),
                     posse_desde=str(r["posse_desde"]), primeiro_contato_em=r.get("primeiro_contato_em"), terminal=r["terminal"])
            itens.append({"id": r["caso_id"], "nome": (pessoas.get(r.get("cliente_id") or "") or {}).get("nome"), "imovel_codigo": r.get("imovel_codigo"),
                          "etapa": r["etapa"], "com_quem": r["com_quem"],
                          "responsavel_nome": nomes.get(r.get("corretor_user_id") or "") or cfg.rotulos.com_quem.get(r["com_quem"]) or cat.ROTULOS_COM_QUEM[r["com_quem"]],
                          "entrou_em": str(r["entrou_em"]), "atrasado": bool(caller.ve_tudo and domain.atrasado(c, agora, cfg.prazos.model_dump())),
                          "reentrada": int(r.get("reentradas") or 0) > 0, "urgente": r.get("cobranca_desde") is not None, "tipo_contato": r.get("tipo_contato"),
                          "temperatura": r.get("temperatura")})
        prox = inicio + limite
        return {"itens": itens, "contagens": contagens,
                "cursor": base64.urlsafe_b64encode(f"o:{prox}".encode()).decode() if prox < len(sel) else None}

    # ------------------------------------------------------------------ conversation (S1: actions only)

    def conversa(self, caller: Caller, caso_id: str, cursor: Optional[str], limite: int) -> dict[str, Any]:
        caso = self._visivel(caller, caso_id)
        try:
            inicio = int(base64.urlsafe_b64decode(cursor.encode()).decode().removeprefix("o:")) if cursor else 0
        except (ValueError, UnicodeError):
            raise invalido("campo_invalido", "Cursor inválido.") from None
        pagina = caso.eventos[inicio:inicio + limite]
        nomes = self._nomes(caller.org_id, {e["ator_id"] or "" for e in pagina})
        itens = []
        for e in pagina:
            texto = ROTULO_EVENTO.get(e["tipo"], e["tipo"])
            d = e["data"]
            detalhe = d.get("resultado") or d.get("para") or d.get("desfecho")
            if detalhe:
                texto = f"{texto}: {detalhe}"
            itens.append({"tipo": "acao", "quando": e["em"], "texto": texto,
                          "autor": "Sistema" if e["ator_kind"] == "system" else (nomes.get(e["ator_id"] or "") or None)})
        prox = inicio + limite
        return {"itens": itens, "cursor": base64.urlsafe_b64encode(f"o:{prox}".encode()).decode() if prox < len(caso.eventos) else None}

    # ------------------------------------------------------------------ commands

    def comando(self, caller: Caller, caso_id: str, comando: str, corpo: dict[str, Any], chave: str, h: str) -> Resultado:
        caso = self._visivel(caller, caso_id)
        if comando not in cat.COMANDOS:
            raise nao_encontrado("comando_desconhecido")
        versao_cfg, cfg, existe = self.config(caller.org_id)
        if not (existe and cfg.ativo):
            raise proibido("modulo_desligado")
        if not domain.pode_comando(caller, caso, comando):
            raise proibido()
        if (r := self._replay(caller, chave, h)) is not None:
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
        ctx = self._ctx(caller, chave, versao_cfg, cfg)
        criterios = self.repo.ler_dossie(caller.org_id, caso.id)["criterios"] if comando == "definir_etapa" else None
        dec = domain.decidir(comando, body, caso, caller, ctx, criterios)
        meta = {"actor_id": caller.user_id, "actor_kind": "user", "correlation_id": chave}
        agora = ctx.agora.isoformat()
        eventos = [NewEvent(t, d, event_id=str(uuid.uuid5(uuid.UUID(chave), f"ev{i}")), metadata=meta, occurred_at=agora) for i, (t, d) in enumerate(dec.eventos)]
        out = self.store.append(caller.org_id, cat.STREAM, caso.id, eventos, expected_version=caso.versao)
        if out.status == "conflict":
            raise conflito("versao_desatualizada", versao_atual=out.current_version)
        if out.status == "refused":
            if out.code == "projection_failed":
                raise conflito("transicao_invalida")          # the one-open-case-per-person index said no
            logger.error("pre_venda: append refused org=%s code=%s", caller.org_id, out.code)
            raise erro(422 if out.code in ("invalid_data", "invalid_event") else 503, "campo_invalido" if out.code in ("invalid_data", "invalid_event") else "servico_indisponivel")
        for tipo, corpo_id, texto in dec.corpos:               # idempotent upserts: also run on a replayed append
            self.repo.gravar_corpo(caller.org_id, caso.id, tipo, corpo_id, texto, caller.user_id)
        if dec.mesclar_criterios is not None:
            self.repo.mesclar_criterios(caller.org_id, caso.id, dec.mesclar_criterios, caller.user_id)
        res = Resultado(200, self._corpo_caso(caller, self.carregar(caller.org_id, caso.id)))
        self._guardar(caller, chave, h, res)
        return res
