"""The outbound leg as one object: plan the captures, drain the queue, and what the owner's screen reads and does."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from noctusai_lib.domain.outbox import HandlerRegistry, OutboxService
from noctusai_lib.domain.outbox.store import T_EVENTS, T_MENSAGENS, OutboxStore
from noctusai_lib.domain.outbox.types import EVENT_MORTA, Mensagem
from noctusai_lib.integrations.vista.outbox_handler import DESTINO_VISTA, OP_CLIENTES_ATUALIZAR, AdapterForOrg
from noctusai_lib.primitives.exceptions import AppException

from app.modules.leads.services import vista_clientes_sync as entrada
from app.modules.vista_saida import comparacao, formatos, plano, registro
from app.modules.vista_saida.entrega import PREFIXO_DIVERGENCIA, PREFIXO_DUPLICADO, SaidaHandler, SimulacaoHandler, marcador

logger = logging.getLogger(__name__)

LIMITE_MARCAS = 300
LIMITE_ENVIOS = 20

#: what the screen calls each state of a queued item
SIMULADO, NA_FILA, TENTANDO, ENVIADO, PARADO, ESPERANDO, FALHOU = (
    "simulado", "na_fila", "tentando_de_novo", "enviado", "parado", "esperando_pessoa", "falhou")
SITUACOES = (SIMULADO, NA_FILA, TENTANDO, ENVIADO, PARADO, ESPERANDO, FALHOU)
ENVIAR_NOSSO, MANTER_VISTA = "enviar_nosso", "manter_vista"
ESCOLHAS_VALOR = (ENVIAR_NOSSO, MANTER_VISTA)
ESCOLHAS_CADASTRO = (registro.MESMA_PESSOA, registro.OUTRA_PESSOA)
#: the screen's summary of the read-only comparison covers this many days
DIAS_RESUMO = 7


class Ponte:
    """`client` = the schema-scoped service-role client. `adapter_for_org` = the org's Vista adapter (Fake in tests)."""

    def __init__(self, client: Any, *, store: Optional[OutboxStore] = None, adapter_for_org: Optional[AdapterForOrg] = None,
                 clock: Optional[Callable[[], datetime]] = None, notificar: Optional[Callable[..., Any]] = None) -> None:
        from app.services.vista_credenciais import adapter_da_org

        self.client = client
        self.adapter_for_org = adapter_for_org or adapter_da_org
        self._notificar = notificar or _notificar_donos
        self._clock = clock
        self.store = store or registro.store_do_outbox(client)
        self.outbox = OutboxService(
            self.store, registro.OUTBOX_CFG,
            HandlerRegistry([SaidaHandler(client, self.adapter_for_org), SimulacaoHandler()]),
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

    def conferir(self, org_ids: Any, desde: str) -> dict[str, int]:
        """After a drain: record every delivery that stopped, and tell the owners about those and about clients left without their broker."""
        total = {"falharam": 0, "sem_corretor": 0}
        for org_id in org_ids:
            falhas = self._registrar_paradas(org_id)
            sem = (self.client.table(registro.T_VERIFICACOES).select("id").eq("org_id", org_id).eq("momento", registro.MOMENTO_ENTREGA)
                   .eq("corretor", registro.CORRETOR_NAO_CONFIRMADO).gte("ocorrido_em", desde).limit(200).execute().data or [])
            if falhas or sem:
                self._notificar(org_id, falhas, len(sem))
            total["falharam"] += falhas
            total["sem_corretor"] += len(sem)
        return {k: v for k, v in total.items() if v}

    def _registrar_paradas(self, org_id: str) -> int:
        """One fact per time a message died (a re-send that dies again is a new one). Divergences have their own record and queue."""
        novas = 0
        mortas = [Mensagem.from_row(r) for r in self.store.tables.select(
            T_MENSAGENS, org_id, eq={"destino": DESTINO_VISTA, "status": "morta"}, order=[("created_at", True)], limit=200)]
        for m in mortas:
            erro = m.ultimo_erro or ""
            if erro.startswith(PREFIXO_DIVERGENCIA):
                continue
            vezes = len(self.store.tables.select(T_EVENTS, org_id, eq={"mensagem_id": m.id, "evento": EVENT_MORTA}))
            fatos = (self.client.table(registro.T_VERIFICACOES).select("id").eq("org_id", org_id).eq("mensagem_id", m.id)
                     .eq("momento", registro.MOMENTO_ENTREGA).in_("resultado", [registro.FALHA, registro.DUVIDOSO]).execute().data or [])
            if len(fatos) >= max(vezes, 1):
                continue
            duvida = erro.startswith(PREFIXO_DUPLICADO)
            registro.registrar_verificacao(
                self.client, org_id, registro.MOMENTO_ENTREGA, registro.DUVIDOSO if duvida else registro.FALHA, motivo=_motivo(m), cliente_id=m.payload.get("cliente_id"),
                lead_id=m.payload.get("lead_id"), mensagem_id=m.id, vista_codigo=m.payload.get("codigo") or (m.resposta or {}).get("codigo"))
            novas += 1
        return novas

    # -- the read-only comparison --------------------------------------------------------------------------------------

    def comparar(self, org_id: str, *, dias: int = comparacao.DIAS_PADRAO, limite: int = comparacao.LIMITE_PADRAO) -> dict[str, Any]:
        """Reads Vista, writes only our facts. Works in every state of the switch."""
        return asyncio.run(comparacao.comparar(self.client, self.adapter_for_org(org_id), org_id, dias=dias, limite=limite, agora=self._agora()))

    def _agora(self) -> datetime:
        return self._clock() if self._clock else datetime.now(timezone.utc)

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
                "aguardando_preparo": len(registro.mudancas_abertas(self.client, org_id=org_id)), "parcial": len(linhas) == 1000,
                "corretor_padrao": cfg["corretor_padrao_vista"], "corretor_existente": cfg["corretor_existente"],
                "verificacoes": self._contar_verificacoes(org_id), "comparacao": self._comparacao(org_id)}

    def _contar_verificacoes(self, org_id: str) -> dict[str, int]:
        """The last 1000 deliveries by what was found in Vista afterwards."""
        fatos = (self.client.table(registro.T_VERIFICACOES).select("resultado, corretor").eq("org_id", org_id).eq("momento", registro.MOMENTO_ENTREGA)
                 .order("ocorrido_em", desc=True).limit(1000).execute().data or [])
        conta = {r: sum(f["resultado"] == r for f in fatos) for r in (registro.CRIADO, registro.JA_EXISTIA, registro.DUVIDOSO, registro.FALHA)}
        return {**conta, **{f"corretor_{c}": sum(f.get("corretor") == c for f in fatos) for c in registro.VERIFICACAO_CORRETOR}}

    def _comparacao(self, org_id: str) -> dict[str, Any]:
        linhas = comparacao.ultimas(self.client, org_id, dias=DIAS_RESUMO, agora=self._agora())
        return {**comparacao.resumir(linhas), "leads": len(linhas), "dias": DIAS_RESUMO, "ultima_em": max((str(r["ocorrido_em"]) for r in linhas), default=None)}

    def itens(self, org_id: str, situacao_: Optional[str], limit: int) -> list[dict[str, Any]]:
        modo = registro.ler_modo(self.client, org_id)
        linhas = [Mensagem.from_row(r) for r in self.store.tables.select(T_MENSAGENS, org_id, order=[("created_at", True)], limit=1000)]
        escolhidas = [(m, s) for m in linhas if (s := situacao(m, modo)) and (situacao_ is None or s == situacao_)][:limit]
        nomes = self._nomes(org_id, {str(m.payload["cliente_id"]) for m, _ in escolhidas if m.payload.get("cliente_id")})
        fatos = self._fatos_dos(org_id, [m for m, _ in escolhidas])
        return [self._item(m, s, nomes, fatos) for m, s in escolhidas]

    def _fatos_dos(self, org_id: str, mensagens: list[Mensagem]) -> dict[str, dict]:
        """`{message id | "lead:<id>": latest fact}`: what the delivery did, and what the comparison found about the same lead."""
        out: dict[str, dict] = {}
        buscas = ((registro.MOMENTO_ENTREGA, "mensagem_id", [m.id for m in mensagens], ""),
                  (registro.MOMENTO_COMPARACAO, "lead_id", [str(m.payload["lead_id"]) for m in mensagens if m.payload.get("lead_id")], "lead:"))
        for momento, coluna, ids, prefixo in buscas:
            for i in range(0, len(ids), 100):
                for r in (self.client.table(registro.T_VERIFICACOES).select(f"mensagem_id, corretor, motivo, {comparacao.COLUNAS_FATO}").eq("org_id", org_id)
                          .eq("momento", momento).in_(coluna, ids[i:i + 100]).order("ocorrido_em", desc=True).limit(1000).execute().data or []):
                    out.setdefault(prefixo + str(r[coluna]), r)
        return out

    def _nomes(self, org_id: str, ids: set[str]) -> dict[str, str]:
        if not ids:
            return {}
        rows = self.client.table("clientes").select("id, nome, nome_completo").eq("org_id", org_id).in_("id", sorted(ids)).execute().data or []
        return {str(r["id"]): r.get("nome_completo") or r.get("nome") or "" for r in rows}

    def _item(self, m: Mensagem, s: str, nomes: dict[str, str], fatos: dict[str, dict]) -> dict[str, Any]:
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
                      for k, r in (("nome", "Nome"), ("fone", "Telefone"), ("anuncio", "Imóvel"), ("veiculo", "Veículo de captação"), ("interesse", "Interesse"),
                                    ("corretor", "Corretor (código no Vista)")) if p.get(k)]
        fato, achado = fatos.get(m.id), fatos.get(f"lead:{p.get('lead_id')}")
        return {
            "id": m.id, "tipo": "cliente" if cliente else "lead", "situacao": s, "cliente_id": p.get("cliente_id"), "lead_id": p.get("lead_id"),
            "nome": nomes.get(str(p.get("cliente_id"))) or p.get("nome") or "", "codigo_vista": p.get("codigo") or (m.resposta or {}).get("codigo"),
            "campos": campos, "tentativas": m.tentativas, "criado_em": m.created_at, "erro": None if s in (ENVIADO, SIMULADO) else _erro_para_pessoa(m),
            "decisao": None if s != ESPERANDO else "valor" if cliente else "cadastro",
            "verificacao": fato and {"resultado": fato["resultado"], "corretor": fato.get("corretor"), "motivo": fato.get("motivo"), "em": fato["ocorrido_em"]},
            "comparacao": achado and {
                "resultado": achado["resultado"], "origem": achado.get("origem_vista"), "veiculo": achado.get("veiculo_vista"), "codigo_vista": achado.get("vista_codigo"),
                "corretores": achado.get("corretores_vista") or [], "imovel": achado.get("imovel_vista"), "imovel_confere": comparacao.imovel_confere(achado),
                "minutos": achado.get("minutos_diferenca"), "vista_data": achado.get("vista_data"), "em": achado["ocorrido_em"]},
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
        if (escolha in ESCOLHAS_VALOR) != (m.operacao == OP_CLIENTES_ATUALIZAR):
            raise AppException("escolha_nao_serve", "Esta resposta não serve para este item. Atualize a tela.", status_code=409)
        if escolha in ESCOLHAS_CADASTRO:
            return self._decidir_cadastro(m, escolha, ator_id)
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

    def _decidir_cadastro(self, m: Mensagem, escolha: str, ator_id: str) -> dict[str, Any]:
        """Is the client Vista already had this person? Either answer goes back through the queue: "same" links them, "other" closes the
        item with nothing written. Neither changes that client in Vista."""
        registro.registrar_verificacao(
            self.client, m.org_id, registro.MOMENTO_DECISAO, escolha, cliente_id=m.payload.get("cliente_id"), lead_id=m.payload.get("lead_id"), mensagem_id=m.id,
            ator_id=ator_id, vista_codigo=(m.resposta or {}).get("codigo"))
        return self._unico(self.outbox.reenfileirar(m.org_id, m.id, autor=ator_id, motivo=f"Cadastro conferido: {escolha}"))

    def _unico(self, m: Mensagem) -> dict[str, Any]:
        s = situacao(m, registro.ler_modo(self.client, m.org_id)) or PARADO
        nomes = self._nomes(m.org_id, {str(m.payload["cliente_id"])} if m.payload.get("cliente_id") else set())
        return self._item(m, s, nomes, self._fatos_dos(m.org_id, [m]))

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
        return ESPERANDO if (m.ultimo_erro or "").startswith((PREFIXO_DIVERGENCIA, PREFIXO_DUPLICADO)) else FALHOU
    if m.status == "nao_suportado":
        return FALHOU
    if m.status == "retido" or modo != registro.LIGADA:
        return PARADO
    return TENTANDO if m.status == "falhou" else NA_FILA


def _erro_para_pessoa(m: Mensagem) -> Optional[str]:
    erro = m.ultimo_erro or ""
    if not erro:
        return None
    for prefixo in (PREFIXO_DIVERGENCIA, PREFIXO_DUPLICADO):
        if erro.startswith(prefixo):
            return erro[len(prefixo):][:1].upper() + erro[len(prefixo) + 1:] + "."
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




#: the reason codes of a delivery that stopped (`vista_saida_verificacoes.motivo`): ours, never Vista's text
_MOTIVOS = (("resultado_incerto", "sem_resposta_clara"), ("duplicidade", "telefone_em_outro_cadastro"), ("não configurada", "sem_conexao"),
            ("vistaconfigerror", "sem_conexao"), ("permissiondenied", "sem_permissao"), ("notfound", "nao_encontrado"),
            ("ratelimited", "vista_lento"), ("timeout", "vista_lento"), ("retrylater", "vista_lento"))


def _motivo(m: Mensagem) -> str:
    erro = (m.ultimo_erro or "").lower()
    if erro.startswith(PREFIXO_DUPLICADO):
        return "cadastro_com_mesmo_telefone"
    return next((codigo for trecho, codigo in _MOTIVOS if trecho in erro), "recusado")


def _notificar_donos(org_id: str, falharam: int, sem_corretor: int) -> None:
    """One in-app notice per run to the org's owners and admins (the path `lead_novo` uses). Counts only; never raises."""
    try:
        from noctusai_lib.domain.notifications import notify_org_admins

        from app.database import get_core_client

        partes = [t for n, t in ((falharam, f"{falharam} não entrou(aram) ou precisa(m) de conferência"), (sem_corretor, f"{sem_corretor} ficou(aram) sem o corretor padrão")) if n]
        notify_org_admins(get_core_client(), org_id=org_id, kind="vista_saida_falha", title="Envio ao Vista precisa de atenção",
                          message=f"{'; '.join(partes)}. Veja em Configurações, Vista CRM.", produto="social-wiring", link="/configuracoes/chaves-api", entidade=None)
    except Exception:  # noqa: BLE001 -- the facts are the record
        logger.exception("vista saida: the in-app notice failed for org=%s", org_id)
