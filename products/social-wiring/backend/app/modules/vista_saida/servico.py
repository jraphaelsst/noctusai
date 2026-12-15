"""The outbound leg as one object: plan the captures, drain the queue, and what the owner's screen reads and does."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Callable, Optional

from noctusai_lib.domain.outbox import HandlerRegistry, OutboxService
from noctusai_lib.domain.outbox.store import T_MENSAGENS, OutboxStore
from noctusai_lib.domain.outbox.types import Mensagem
from noctusai_lib.integrations.vista.outbox_handler import DESTINO_VISTA, OP_CLIENTES_ATUALIZAR, AdapterForOrg
from noctusai_lib.primitives.exceptions import AppException

from app.modules.leads.services import vista_clientes_sync as entrada
from app.modules.vista_saida import formatos, plano, registro
from app.modules.vista_saida.entrega import PREFIXO_DIVERGENCIA, SaidaHandler, SimulacaoHandler, marcador

logger = logging.getLogger(__name__)

LIMITE_MARCAS = 300
LIMITE_ENVIOS = 20

#: what the screen calls each state of a queued item
SIMULADO, NA_FILA, TENTANDO, ENVIADO, PARADO, ESPERANDO, FALHOU = (
    "simulado", "na_fila", "tentando_de_novo", "enviado", "parado", "esperando_pessoa", "falhou")
SITUACOES = (SIMULADO, NA_FILA, TENTANDO, ENVIADO, PARADO, ESPERANDO, FALHOU)
ENVIAR_NOSSO, MANTER_VISTA = "enviar_nosso", "manter_vista"
ESCOLHAS = (ENVIAR_NOSSO, MANTER_VISTA)


class Ponte:
    """`client` = the schema-scoped service-role client. `adapter_for_org` = the org's Vista adapter (Fake in tests)."""

    def __init__(self, client: Any, *, store: Optional[OutboxStore] = None, adapter_for_org: Optional[AdapterForOrg] = None,
                 clock: Optional[Callable[[], datetime]] = None) -> None:
        from app.services.vista_credenciais import adapter_da_org

        self.client = client
        self.store = store or registro.store_do_outbox(client)
        self.outbox = OutboxService(
            self.store, registro.OUTBOX_CFG,
            HandlerRegistry([SaidaHandler(client, self.store, adapter_for_org or adapter_da_org), SimulacaoHandler()]),
            switch=self._ligado, clock=clock)

    def _ligado(self, org_id: str, destino: str, _operacao: str) -> bool:
        # read every time (not cached): an owner who turns it off mid-drain stops the very next message
        return destino == DESTINO_VISTA and registro.ler_modo(self.client, org_id) == registro.LIGADA

    # -- worker --------------------------------------------------------------------------------------------------------

    def planejar(self, ativas: dict[str, str]) -> dict[str, int]:
        por_org: dict[str, list[dict]] = {}
        for m in registro.mudancas_abertas(self.client, limite=LIMITE_MARCAS):
            por_org.setdefault(str(m["org_id"]), []).append(m)
        total: dict[str, int] = {}
        for org_id, marcas in por_org.items():
            if org_id not in ativas:
                # turned off with captures still open (the switch closes them; this is the race between both)
                registro.concluir_mudancas(self.client, org_id, [str(m["id"]) for m in marcas], "envio_mudou")
                continue
            try:
                for k, n in plano.planejar_org(self.client, self.outbox, self.store, org_id, marcas).items():
                    total[k] = total.get(k, 0) + n
            except Exception as exc:  # noqa: BLE001 -- one org's failure must not stop the others; its captures stay open for the next tick
                logger.error("vista saida: planning org %s failed: %s", org_id, type(exc).__name__, exc_info=True)
        return total

    def ha_vencidas(self, ativas: dict[str, str], agora: datetime) -> bool:
        """One read per sending org before the claim: an empty queue must not cost an RPC that writes."""
        for org_id, modo in ativas.items():
            if modo != registro.LIGADA:
                continue
            for r in self.store.tables.select(T_MENSAGENS, org_id, eq={"destino": DESTINO_VISTA}, in_={"status": ["pendente", "falhou"]}, limit=200):
                quando = plano._quando(r.get("proxima_tentativa_em"))
                if quando is None or quando <= agora:
                    return True
        return False

    async def drenar(self) -> dict[str, int]:
        r = await self.outbox.drenar(limite=LIMITE_ENVIOS, destinos=[DESTINO_VISTA])
        return {k: v for k, v in vars(r).items() if isinstance(v, int) and v}

    # -- the switch ----------------------------------------------------------------------------------------------------

    def mudar_modo(self, org_id: str, modo: str, ator_id: Optional[str]) -> str:
        """Change the switch. Captures still open belong to the old state and are closed: turning it on never sends what happened before."""
        anterior = registro.gravar_modo(self.client, org_id, modo, ator_id)
        if anterior == modo:
            return modo
        abertas = registro.mudancas_abertas(self.client, org_id=org_id, limite=1000)
        while abertas:
            registro.concluir_mudancas(self.client, org_id, [str(m["id"]) for m in abertas[:200]], "envio_mudou")
            abertas = abertas[200:]
        if modo == registro.LIGADA:
            self.outbox.liberar_retidas(org_id, DESTINO_VISTA, autor=ator_id or "proprietário")
        return modo

    # -- the owner's screen --------------------------------------------------------------------------------------------

    def resumo(self, org_id: str) -> dict[str, Any]:
        cfg = registro.ler_config(self.client, org_id)
        linhas = self.store.tables.select(T_MENSAGENS, org_id, order=[("created_at", True)], limit=1000)
        contagem = {s: 0 for s in SITUACOES}
        for r in linhas:
            s = situacao(Mensagem.from_row(r), cfg["modo"])
            if s:
                contagem[s] += 1
        fechadas = (self.client.table(registro.T_MUDANCAS).select("resultado").eq("org_id", org_id).not_.is_("processada_em", "null")
                    .order("processada_em", desc=True).limit(1000).execute().data or [])
        nao_enviadas: dict[str, int] = {}
        for r in fechadas:
            if r["resultado"] not in ("enfileirada", "simulada"):
                nao_enviadas[r["resultado"]] = nao_enviadas.get(r["resultado"], 0) + 1
        return {"modo": cfg["modo"], "alterado_em": cfg["updated_at"], "contagem": contagem, "nao_enviadas": nao_enviadas,
                "aguardando_preparo": len(registro.mudancas_abertas(self.client, org_id=org_id)), "parcial": len(linhas) == 1000}

    def itens(self, org_id: str, situacao_: Optional[str], limit: int) -> list[dict[str, Any]]:
        modo = registro.ler_modo(self.client, org_id)
        linhas = [Mensagem.from_row(r) for r in self.store.tables.select(T_MENSAGENS, org_id, order=[("created_at", True)], limit=1000)]
        escolhidas = [(m, s) for m in linhas if (s := situacao(m, modo)) and (situacao_ is None or s == situacao_)][:limit]
        nomes = self._nomes(org_id, {str(m.payload["cliente_id"]) for m, _ in escolhidas if m.payload.get("cliente_id")})
        return [self._item(m, s, nomes) for m, s in escolhidas]

    def _nomes(self, org_id: str, ids: set[str]) -> dict[str, str]:
        if not ids:
            return {}
        rows = self.client.table("clientes").select("id, nome, nome_completo").eq("org_id", org_id).in_("id", sorted(ids)).execute().data or []
        return {str(r["id"]): r.get("nome_completo") or r.get("nome") or "" for r in rows}

    def _item(self, m: Mensagem, s: str, nomes: dict[str, str]) -> dict[str, Any]:
        p = m.payload
        cliente = m.operacao == OP_CLIENTES_ATUALIZAR
        divergentes = {a["campo"]: a for a in self._divergencias(m)} if s == ESPERANDO else {}
        if cliente:
            enviaveis = p.get("campos") or {}
            campos = [{"campo": a["coluna"], "rotulo": formatos.ROTULOS[a["coluna"]], "valor": a.get("valor"),
                       "valor_vista": divergentes.get(a["coluna"], {}).get("valor_vista"), "divergente": a["coluna"] in divergentes}
                      for a in p.get("alteracoes") or [] if entrada.CAMPOS_EXPORTAVEIS[a["coluna"]] in enviaveis or a["coluna"] in divergentes]
        else:
            campos = [{"campo": k, "rotulo": r, "valor": p[k], "valor_vista": None, "divergente": False}
                      for k, r in (("nome", "Nome"), ("fone", "Celular"), ("email", "E-mail"), ("anuncio", "Imóvel"), ("veiculo", "Canal")) if p.get(k)]
        return {
            "id": m.id, "tipo": "cliente" if cliente else "lead", "situacao": s, "cliente_id": p.get("cliente_id"), "lead_id": p.get("lead_id"),
            "nome": nomes.get(str(p.get("cliente_id"))) or p.get("nome") or "", "codigo_vista": p.get("codigo") or (m.resposta or {}).get("codigo"),
            "campos": campos, "tentativas": m.tentativas, "criado_em": m.created_at, "erro": None if s in (ENVIADO, SIMULADO) else _erro_para_pessoa(m),
            "pode_duplicar": s == FALHOU and not cliente and (m.ultimo_erro or "").startswith("resultado_incerto"),
        }

    def _divergencias(self, m: Mensagem) -> list[dict]:
        return (self.client.table(entrada.T_AVISOS).select("id, campo, valor_nosso, valor_vista").eq("org_id", m.org_id).eq("tipo", entrada.TIPO_DIVERGENTE)
                .eq("status", entrada.ST_PENDENTE).eq("vista_codigo", str(m.payload.get("codigo"))).eq("cliente_id", str(m.payload.get("cliente_id"))).limit(200).execute().data or [])

    def tentar_de_novo(self, org_id: str, mensagem_id: str, ator_id: str) -> dict[str, Any]:
        m = self._exigir(org_id, mensagem_id, FALHOU)
        novo = self.outbox.reenfileirar(org_id, m.id, autor=ator_id, motivo="Novo envio pedido na tela de configurações")
        registro.registrar_evento(self.client, org_id, registro.EV_REENVIO, cliente_id=m.payload.get("cliente_id"), lead_id=m.payload.get("lead_id"),
                                  mensagem_id=m.id, ator_id=ator_id)
        return self._unico(novo)

    def decidir(self, org_id: str, mensagem_id: str, escolha: str, ator_id: str) -> dict[str, Any]:
        """A person settles a divergence. Either way the message goes back to the queue: with OUR value accepted over the one seen, or with
        Vista's value now in our record -- and then it finds nothing left to send."""
        m = self._exigir(org_id, mensagem_id, ESPERANDO)
        avisos = [a for a in self._divergencias(m) if a["campo"] in {x["coluna"] for x in m.payload["alteracoes"]}]
        cliente_id = str(m.payload["cliente_id"])
        if escolha == MANTER_VISTA:
            valores = {a["campo"]: entrada.normalizar(a["campo"], a["valor_vista"]) for a in avisos}
            ilegiveis = [formatos.ROTULOS[a["campo"]] for a in avisos if valores[a["campo"]] is None and not entrada.vazio(a["valor_vista"])]
            if ilegiveis:
                raise AppException("valor_do_vista_ilegivel", f"O valor do Vista em {', '.join(ilegiveis)} não pôde ser lido. Corrija no cadastro do cliente.", status_code=409)
            if valores:
                entrada._aplicar(self.client, org_id, cliente_id, valores)  # type: ignore[arg-type]
        nota = marcador(m.id) if escolha == ENVIAR_NOSSO else "vista_saida: mantido o valor do Vista"
        for a in avisos:
            entrada.resolver_aviso(self.client, org_id, a["id"], "resolvida", ator_id, nota)  # type: ignore[arg-type]
        registro.registrar_evento(self.client, org_id, registro.EV_DECISAO, cliente_id=cliente_id, mensagem_id=m.id, ator_id=ator_id, escolha=escolha,
                                  campos=[a["campo"] for a in avisos])
        return self._unico(self.outbox.reenfileirar(org_id, m.id, autor=ator_id, motivo=f"Divergência decidida: {escolha}"))

    def _unico(self, m: Mensagem) -> dict[str, Any]:
        s = situacao(m, registro.ler_modo(self.client, m.org_id)) or PARADO
        return self._item(m, s, self._nomes(m.org_id, {str(m.payload["cliente_id"])} if m.payload.get("cliente_id") else set()))

    def _exigir(self, org_id: str, mensagem_id: str, esperada: str) -> Mensagem:
        m = self.outbox.obter(org_id, mensagem_id)
        if situacao(m, registro.ler_modo(self.client, org_id)) != esperada:
            raise AppException("item_mudou", "Este item mudou de situação. Atualize a tela.", status_code=409)
        return m


def situacao(m: Mensagem, modo: str) -> Optional[str]:
    """The word the screen uses. None = not ours to show."""
    if m.destino == registro.DESTINO_SIMULACAO:
        return SIMULADO
    if m.destino != DESTINO_VISTA:
        return None
    if m.status == "entregue":
        return ENVIADO
    if m.status == "morta":
        return ESPERANDO if (m.ultimo_erro or "").startswith(PREFIXO_DIVERGENCIA) else FALHOU
    if m.status == "nao_suportado":
        return FALHOU
    if m.status == "retido" or modo != registro.LIGADA:
        return PARADO
    return TENTANDO if m.status == "falhou" else NA_FILA


def _erro_para_pessoa(m: Mensagem) -> Optional[str]:
    erro = m.ultimo_erro or ""
    if not erro:
        return None
    if erro.startswith(PREFIXO_DIVERGENCIA):
        return erro[len(PREFIXO_DIVERGENCIA):][:1].upper() + erro[len(PREFIXO_DIVERGENCIA) + 1:] + "."
    if erro.startswith("resultado_incerto"):
        return "O Vista não confirmou se recebeu. Confira lá antes de tentar de novo."
    baixo = erro.lower()
    if "duplicidade" in baixo:
        return "O Vista recusou: há outro cadastro com o mesmo telefone lá."
    if "não configurada" in baixo or "vistaconfigerror" in baixo:
        return "A conexão com o Vista não está configurada."
    if "permissiondenied" in baixo:
        return "A chave do Vista não tem permissão para esta alteração."
    if "notfound" in baixo:
        return "O cadastro não foi encontrado no Vista."
    if "ratelimited" in baixo or "timeout" in baixo or "retrylater" in baixo:
        return "O Vista está lento ou limitando acessos."
    return "O Vista não aceitou a alteração."


