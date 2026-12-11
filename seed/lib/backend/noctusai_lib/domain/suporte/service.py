"""Suporte business rules: who may see/do what, the lifecycle, the events, the bell notices.

Pure orchestration over a `SuporteStore` (Fake in tests, Supabase in prod). The router is a thin HTTP shell.
Org scoping happens HERE, before a row is shown: a ticket of another org (or of a colleague, for a plain member)
is `404 chamado_nao_encontrado` -- never 403, so existence does not leak.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Mapping, Optional

from . import config as cfg
from .lifecycle import (
    CATEGORIA_PADRAO, EV_ASSUMIDO, EV_AGUARDANDO, EV_AVALIADO, EV_CLIENTE_RESPONDEU, EV_FECHADO,
    EV_PRIORIDADE, EV_RECATEGORIZADO, EV_REABERTO, EV_RESOLVIDO, EV_RESPONDIDO, SuporteErro, exigir_transicao,
)
from .store import SuporteStore

logger = logging.getLogger(__name__)

ADMIN_ORG_ROLES = frozenset({"owner", "admin"})
NAO_ENCONTRADO = SuporteErro(404, "chamado_nao_encontrado", "Chamado não encontrado.")


@dataclass(frozen=True)
class Ator:
    """The caller. `org_id` is the EFFECTIVE org of the token, never a request parameter."""

    user_id: str
    org_id: str
    nome: str = ""
    email: Optional[str] = None
    org_role: Optional[str] = None

    @property
    def admin_da_org(self) -> bool:
        return (self.org_role or "") in ADMIN_ORG_ROLES

    @property
    def kind(self) -> str:
        return "admin_org" if self.admin_da_org else "membro"


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _parse(ts: Any) -> Optional[datetime]:
    if not ts:
        return None
    if isinstance(ts, datetime):
        return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
    s = str(ts).replace("Z", "+00:00").replace(" ", "T")
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


class SuporteService:
    def __init__(self, store: SuporteStore, *, produto: str, clock: Callable[[], datetime] = _agora) -> None:
        self.store, self.produto, self._clock = store, produto, clock

    # -- notifications: never block, never silent ---------------------------------------------------------------
    def _avisar(self, *, user_ids: list[str], titulo: str, chamado: Mapping[str, Any], org_id: Optional[str] = None) -> None:
        # Text carries NEVER the ticket's content: number / product / category only (spec §9).
        meta = {"chamado_id": str(chamado["id"]), "numero": chamado.get("numero"), "link": "/chamados"}
        try:
            if not user_ids:
                logger.warning("suporte: chamado %s sem destinatário de aviso", chamado.get("numero"))
                return
            self.store.notificar(user_ids=user_ids, titulo=titulo, mensagem="Abra o chamado para ver os detalhes.",
                                 metadata=meta, org_id=org_id)
        except Exception:  # noqa: BLE001 -- the ticket is already saved; a failed notice must be LOUD, not fatal
            logger.exception("suporte: falha ao avisar sobre o chamado %s (org=%s)", chamado.get("numero"), chamado.get("org_id"))

    def _destinatarios_equipe(self, chamado: Mapping[str, Any]) -> list[str]:
        if not cfg.NOTIFICAR_TODOS_ADMINS_PLATAFORMA and chamado.get("atribuido_a"):
            return [str(chamado["atribuido_a"])]
        return self.store.ids_admins_plataforma()

    # -- visibility -------------------------------------------------------------------------------------------
    def _visivel(self, ator: Ator, chamado: Optional[Mapping[str, Any]]) -> Mapping[str, Any]:
        if chamado is None or str(chamado["org_id"]) != str(ator.org_id):
            raise NAO_ENCONTRADO
        if str(chamado["autor_id"]) == str(ator.user_id) or ator.admin_da_org:
            return chamado
        raise NAO_ENCONTRADO

    def _do_autor(self, ator: Ator, chamado: Mapping[str, Any]) -> None:
        if str(chamado["autor_id"]) != str(ator.user_id):
            raise SuporteErro(403, "somente_autor", "Só quem abriu o chamado pode fazer isso.")

    # -- member operations -------------------------------------------------------------------------------------
    def abrir(self, ator: Ator, *, titulo: str, descricao: str, categoria: Optional[str], pagina_atual: Optional[str],
              conversa_id: Optional[str], origem: Optional[str]) -> dict:
        # Link the bubble conversation only when it exists AND is this member's own (an unsent chat never reached the backend;
        # a foreign id must never attach someone else's transcript to a ticket). Otherwise the ticket is simply a direct one.
        if conversa_id and not self.store.conversa_do_autor(str(conversa_id), org_id=ator.org_id, user_id=ator.user_id):
            conversa_id = None
        origem = origem or ("pedido_na_conversa" if conversa_id else "botao_direto")
        if not conversa_id and origem != "botao_direto":
            origem = "botao_direto"
        linha = {
            "org_id": ator.org_id, "autor_id": ator.user_id, "autor_nome": ator.nome, "autor_email": ator.email,
            "produto": self.produto, "titulo": titulo, "descricao": descricao, "origem": origem,
            "categoria": categoria or CATEGORIA_PADRAO, "pagina_atual": pagina_atual,
            "conversa_id": str(conversa_id) if conversa_id else None,
        }
        chamado = self.store.criar(ator.org_id, linha, actor_id=ator.user_id, actor_kind=ator.kind,
                                   data={"intent": "chamado_aberto", "origem": origem, "produto": self.produto,
                                         "categoria": linha["categoria"]})
        self._avisar(
            user_ids=self.store.ids_admins_plataforma(),
            titulo=f"Novo chamado nº {chamado['numero']} · {self.produto} · {chamado['categoria']}", chamado=chamado,
        )
        return chamado

    def listar(self, ator: Ator, *, escopo: str, estado: Optional[str], limit: int, offset: int) -> tuple[list[dict], int]:
        if escopo == "org":
            if not ator.admin_da_org:
                raise SuporteErro(403, "apenas_admin_da_organizacao", "Só administradores da organização veem os chamados de todos.")
            return self.store.listar(org_id=ator.org_id, estado=estado, limit=limit, offset=offset)
        return self.store.listar(org_id=ator.org_id, autor_id=ator.user_id, estado=estado, limit=limit, offset=offset)

    def detalhe(self, ator: Ator, chamado_id: str) -> dict:
        chamado = dict(self._visivel(ator, self.store.obter(chamado_id)))
        chamado["mensagens"] = self.store.mensagens(chamado_id, incluir_internas=False)
        chamado["eventos"] = self.store.eventos(chamado)
        return chamado

    def mensagem_do_cliente(self, ator: Ator, chamado_id: str, conteudo: str) -> dict:
        chamado = self._visivel(ator, self.store.obter(chamado_id))
        self._do_autor(ator, chamado)
        estado = chamado["estado"]
        if estado == "fechado":
            raise SuporteErro(409, "chamado_encerrado", "Este chamado está encerrado. Abra um novo chamado.")
        if estado == "resolvido":
            raise SuporteErro(409, "chamado_resolvido_reabra", "Este chamado foi resolvido. Reabra-o para responder.")
        msg = self.store.adicionar_mensagem(chamado_id, autor_tipo="membro", autor_id=ator.user_id,
                                            autor_nome=ator.nome, conteudo=conteudo, interna=False)
        if estado == "aguardando_cliente":
            atual = self.store.transicionar(chamado, para="em_atendimento", event_type=EV_CLIENTE_RESPONDEU,
                                            actor_id=ator.user_id, actor_kind=ator.kind)
            self._avisar(user_ids=self._destinatarios_equipe(atual), titulo=f"Cliente respondeu no chamado nº {atual['numero']}", chamado=atual)
        elif estado == "em_atendimento":
            self.store.transicionar(chamado, para="em_atendimento", event_type=EV_CLIENTE_RESPONDEU,
                                    actor_id=ator.user_id, actor_kind=ator.kind)
            self._avisar(user_ids=self._destinatarios_equipe(chamado), titulo=f"Cliente respondeu no chamado nº {chamado['numero']}", chamado=chamado)
        return msg

    def cancelar(self, ator: Ator, chamado_id: str) -> dict:
        chamado = self._visivel(ator, self.store.obter(chamado_id))
        self._do_autor(ator, chamado)
        exigir_transicao(chamado["estado"], "fechado")
        if chamado["estado"] != "aberto":
            raise SuporteErro(409, "transicao_invalida", "Só um chamado ainda não atendido pode ser cancelado.")
        return self.store.transicionar(
            chamado, para="fechado", event_type=EV_FECHADO, actor_id=ator.user_id, actor_kind=ator.kind,
            data={"motivo_fechamento": "cancelado", "motivo_resolucao": "cancelado_pelo_autor"},
            campos={"motivo_fechamento": "cancelado", "motivo_resolucao": "cancelado_pelo_autor"})

    def reabrir(self, ator: Ator, chamado_id: str) -> dict:
        chamado = self._visivel(ator, self.store.obter(chamado_id))
        self._do_autor(ator, chamado)
        exigir_transicao(chamado["estado"], "em_atendimento")
        if chamado["estado"] != "resolvido":
            raise SuporteErro(409, "transicao_invalida", "Só um chamado resolvido pode ser reaberto.")
        resolvido_em = _parse(chamado.get("resolvido_em"))
        if resolvido_em is None or self._clock() - resolvido_em > timedelta(days=cfg.PRAZO_REABERTURA_DIAS):
            raise SuporteErro(409, "prazo_reabertura_expirado", f"O prazo de {cfg.PRAZO_REABERTURA_DIAS} dias para reabrir acabou. Abra um novo chamado.")
        atual = self.store.transicionar(chamado, para="em_atendimento", event_type=EV_REABERTO, actor_id=ator.user_id,
                                        actor_kind=ator.kind, campos={"motivo_resolucao": None, "resolvido_em": None})
        self._avisar(user_ids=self._destinatarios_equipe(atual), titulo=f"Cliente reabriu o chamado nº {atual['numero']}", chamado=atual)
        return atual

    def avaliar(self, ator: Ator, chamado_id: str, *, nota: int, comentario: Optional[str]) -> dict:
        chamado = self._visivel(ator, self.store.obter(chamado_id))
        self._do_autor(ator, chamado)
        if chamado["estado"] not in ("resolvido", "fechado"):
            raise SuporteErro(409, "ainda_nao_resolvido", "Você pode avaliar quando o chamado for resolvido.")
        atual = self.store.transicionar(
            chamado, para=chamado["estado"], event_type=EV_AVALIADO, actor_id=ator.user_id, actor_kind=ator.kind,
            data={"nota": nota}, campos={"nota": nota, "comentario_avaliacao": comentario, "avaliado_em": self._clock().isoformat()})
        if atual["estado"] == "resolvido":
            atual = self.store.transicionar(atual, para="fechado", event_type=EV_FECHADO, actor_id=ator.user_id,
                                            actor_kind=ator.kind, data={"motivo_fechamento": "avaliado"},
                                            campos={"motivo_fechamento": "avaliado"})
        return atual

    # -- platform-team operations ------------------------------------------------------------------------------
    def _equipe(self, chamado_id: str) -> dict:
        chamado = self.store.obter(chamado_id)
        if chamado is None:
            raise NAO_ENCONTRADO
        return chamado

    def equipe_listar(self, **filtros: Any) -> tuple[list[dict], int]:
        return self.store.listar(**filtros)

    def equipe_detalhe(self, chamado_id: str) -> dict:
        chamado = self._equipe(chamado_id)
        chamado["mensagens"] = self.store.mensagens(chamado_id, incluir_internas=True)
        chamado["eventos"] = self.store.eventos(chamado)
        chamado["conversa"] = self.store.conversa(chamado["conversa_id"]) if chamado.get("conversa_id") else []
        return chamado

    def assumir(self, equipe_id: str, chamado_id: str) -> dict:
        chamado = self._equipe(chamado_id)
        exigir_transicao(chamado["estado"], "em_atendimento")
        if chamado["estado"] != "aberto":
            raise SuporteErro(409, "transicao_invalida", "O chamado já está em atendimento.")
        return self.store.transicionar(chamado, para="em_atendimento", event_type=EV_ASSUMIDO, actor_id=equipe_id,
                                       actor_kind="equipe_noctus", campos={"atribuido_a": equipe_id})

    def equipe_mensagem(self, equipe: Ator, chamado_id: str, *, conteudo: str, interna: bool) -> dict:
        chamado = self._equipe(chamado_id)
        if interna:
            return self.store.adicionar_mensagem(chamado_id, autor_tipo="equipe", autor_id=equipe.user_id,
                                                 autor_nome=equipe.nome, conteudo=conteudo, interna=True)
        if chamado["estado"] in ("resolvido", "fechado"):
            raise SuporteErro(409, "chamado_encerrado", "O chamado está encerrado. Reabra-o antes de responder.")
        if chamado["estado"] == "aberto":
            chamado = self.assumir(equipe.user_id, chamado_id)
        msg = self.store.adicionar_mensagem(chamado_id, autor_tipo="equipe", autor_id=equipe.user_id,
                                            autor_nome=equipe.nome, conteudo=conteudo, interna=False)
        atual = self.store.transicionar(chamado, para=chamado["estado"], event_type=EV_RESPONDIDO, actor_id=equipe.user_id,
                                        actor_kind="equipe_noctus")
        self._avisar(user_ids=[atual["autor_id"]], titulo=f"A equipe NoctusAI respondeu seu chamado nº {atual['numero']}",
                     chamado=atual, org_id=atual["org_id"])
        return msg

    def aguardar_cliente(self, equipe: Ator, chamado_id: str, conteudo: Optional[str]) -> dict:
        chamado = self._equipe(chamado_id)
        exigir_transicao(chamado["estado"], "aguardando_cliente")
        if conteudo:
            self.store.adicionar_mensagem(chamado_id, autor_tipo="equipe", autor_id=equipe.user_id,
                                          autor_nome=equipe.nome, conteudo=conteudo, interna=False)
        atual = self.store.transicionar(chamado, para="aguardando_cliente", event_type=EV_AGUARDANDO,
                                        actor_id=equipe.user_id, actor_kind="equipe_noctus")
        self._avisar(user_ids=[atual["autor_id"]], titulo=f"A equipe NoctusAI respondeu seu chamado nº {atual['numero']}",
                     chamado=atual, org_id=atual["org_id"])
        return atual

    def resolver(self, equipe: Ator, chamado_id: str, *, motivo_resolucao: str, conteudo: Optional[str]) -> dict:
        chamado = self._equipe(chamado_id)
        exigir_transicao(chamado["estado"], "resolvido")
        if conteudo:
            self.store.adicionar_mensagem(chamado_id, autor_tipo="equipe", autor_id=equipe.user_id,
                                          autor_nome=equipe.nome, conteudo=conteudo, interna=False)
        atual = self.store.transicionar(
            chamado, para="resolvido", event_type=EV_RESOLVIDO, actor_id=equipe.user_id, actor_kind="equipe_noctus",
            data={"motivo_resolucao": motivo_resolucao},
            campos={"motivo_resolucao": motivo_resolucao, "resolvido_em": self._clock().isoformat()})
        self._avisar(user_ids=[atual["autor_id"]], titulo=f"Seu chamado nº {atual['numero']} foi resolvido. Conte como foi.",
                     chamado=atual, org_id=atual["org_id"])
        return atual

    def fechar(self, equipe: Ator, chamado_id: str, motivo_resolucao: Optional[str]) -> dict:
        chamado = self._equipe(chamado_id)
        exigir_transicao(chamado["estado"], "fechado")
        if chamado["estado"] == "aberto":
            if motivo_resolucao not in ("duplicado", "fora_de_escopo"):
                raise SuporteErro(422, "motivo_obrigatorio", "Informe o motivo: duplicado ou fora de escopo.")
            campos = {"motivo_resolucao": motivo_resolucao, "motivo_fechamento": "cancelado"}
            data = dict(campos)
        else:
            campos = {"motivo_fechamento": "prazo_sem_reabertura"}
            data = dict(campos)
        return self.store.transicionar(chamado, para="fechado", event_type=EV_FECHADO, actor_id=equipe.user_id,
                                       actor_kind="equipe_noctus", data=data, campos=campos)

    def triar(self, equipe: Ator, chamado_id: str, *, categoria: Optional[str], prioridade: Optional[str]) -> dict:
        chamado = self._equipe(chamado_id)
        atual = chamado
        if categoria and categoria != chamado["categoria"]:
            atual = self.store.transicionar(atual, para=atual["estado"], event_type=EV_RECATEGORIZADO,
                                            actor_id=equipe.user_id, actor_kind="equipe_noctus",
                                            data={"de": chamado["categoria"], "para": categoria}, campos={"categoria": categoria})
        if prioridade and prioridade != chamado["prioridade"]:
            atual = self.store.transicionar(atual, para=atual["estado"], event_type=EV_PRIORIDADE,
                                            actor_id=equipe.user_id, actor_kind="equipe_noctus",
                                            data={"de": chamado["prioridade"], "para": prioridade}, campos={"prioridade": prioridade})
        return atual
