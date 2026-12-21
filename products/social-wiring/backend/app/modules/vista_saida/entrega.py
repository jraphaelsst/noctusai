"""Delivery to Vista: read what Vista holds now, send only what is still ours to send, stop when somebody changed it there.

`VistaDeliveryHandler` (seed) owns the write and its verdict. This wrapper owns the decision to write:
  1. a field whose value changed here again is not sent (a newer capture carries it);
  2. a field Vista already holds is not sent (that is also how an attempt with an unknown outcome is reconciled on retry);
  3. a field holding a value we did not know means somebody changed it in Vista: nothing is written over it, a divergence opens for a person;
  4. an unknown outcome of the PUT is checked once by reading again; still unknown => a person, never a second blind write.

A NEW LEAD is created through the route that refuses duplicates, never through `POST /lead` first (that one merges into any client with a
similar phone and overwrites its source label), and nothing is believed until it is read back (`_lead`, `_corretor`).

RULE 3 IS THE TECH LEAD'S DEFAULT, NOT AN OWNER ANSWER (2026-12-14). The owner's 2026-11-04 rule "Vista wins" keeps governing changes that
originate in Vista (the inbound sync). `resposta` / events / logs carry field NAMES only, never a value.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping, Optional
from uuid import uuid4

from noctusai_lib.domain.outbox.types import RESULTADO_ENTREGUE, RESULTADO_INCERTO, DeliveryResult, Mensagem
from noctusai_lib.integrations import rate_limit
from noctusai_lib.integrations.documents.name import chave_nome, nomes_compativeis
from noctusai_lib.integrations.vista import ClienteVista, VistaCRMAdapter
from noctusai_lib.integrations.vista.client import VistaError
from noctusai_lib.integrations.vista.observacoes import _limpo
from noctusai_lib.integrations.vista.outbox_handler import (
    DESTINO_VISTA, OP_CLIENTE_CRIAR, OP_CLIENTES_ATUALIZAR, AdapterForOrg, classificar_leitura, vista_outbox_handler,
)

from app.modules.leads.services import vista_clientes_sync as entrada
from app.modules.vista_saida import formatos, registro
from app.modules.vista_saida.plano import COLUNAS_CLIENTE, MENSAGEM_LEAD

logger = logging.getLogger(__name__)

PREFIXO_DIVERGENCIA = "divergencia: "
#: Vista already has this phone and nothing proves it is the same person: somebody says so before anything is linked
PREFIXO_DUPLICADO = "cadastro_duplicado: "
OPERACOES = (OP_CLIENTES_ATUALIZAR, OP_CLIENTE_CRIAR)
BLOCO = set(entrada.BLOCO_ENDERECO)


def marcador(mensagem_id: str) -> str:
    """The note on an aviso that says: a person chose OUR value over the one written in it, for this message only."""
    return f"vista_saida:enviar_nosso:{mensagem_id}"


class SimulacaoHandler:
    """The destination of simulated messages. Its switch is always off, so nothing reaches `entregar`; if something ever did, it refuses."""

    destino = registro.DESTINO_SIMULACAO

    def suporta(self, operacao: str) -> bool:
        return operacao in OPERACOES

    async def entregar(self, mensagem: Mensagem) -> DeliveryResult:
        return DeliveryResult.definitivo("mensagem de simulação: nunca é enviada ao Vista")


class SaidaHandler:
    """`DeliveryHandler` for `vista`, people only. An imóvel operation is refused here: those have their own path and switch."""

    destino = DESTINO_VISTA

    def __init__(self, client: Any, adapter_for_org: AdapterForOrg) -> None:
        self._client = client
        self._adapter_for_org = adapter_for_org
        self._vista = vista_outbox_handler(adapter_for_org, fonte="NoctusAI", retry_seguro=(OP_CLIENTE_CRIAR,))

    def suporta(self, operacao: str) -> bool:
        return operacao in OPERACOES

    async def entregar(self, mensagem: Mensagem) -> DeliveryResult:
        client = self._client
        if not self._ligado(mensagem.org_id):  # the outbox asks the switch too; this one holds for any other caller
            return DeliveryResult.transitorio("o envio ao Vista não está ligado")
        if mensagem.operacao == OP_CLIENTES_ATUALIZAR:
            r = await self._cliente(client, mensagem)
        else:
            r = await self._lead(client, mensagem)
        return DeliveryResult(r.resultado, resposta=_sem_valores(r.resposta), erro=_limpo(r.erro) or None, retry_after_s=r.retry_after_s)

    # -- client update -------------------------------------------------------------------------------------------------

    async def _cliente(self, client: Any, m: Mensagem) -> DeliveryResult:
        p = m.payload
        cliente_id, codigo, alteracoes = str(p["cliente_id"]), str(p["codigo"]), list(p["alteracoes"])
        pessoa = (client.table("clientes").select(COLUNAS_CLIENTE).eq("org_id", m.org_id).eq("id", cliente_id).limit(1).execute().data or [None])[0]
        ligado = client.table(entrada.T_LINKS).select("id").eq("org_id", m.org_id).eq("cliente_id", cliente_id).eq("vista_codigo", codigo).limit(1).execute().data
        if pessoa is None or not ligado:
            return DeliveryResult.entregue({"codigo": codigo, "enviados": [], "nao_enviado": "cliente_removido" if pessoa is None else "vinculo_removido"})

        novas = [a for a in alteracoes if not formatos.igual(a["coluna"], a.get("valor"), pessoa.get(a["coluna"]))]
        substituidos = {a["coluna"] for a in novas}
        if substituidos & BLOCO:
            substituidos |= {a["coluna"] for a in alteracoes} & BLOCO
        valem = [a for a in alteracoes if a["coluna"] not in substituidos]
        if not valem:
            return DeliveryResult.entregue({"codigo": codigo, "enviados": [], "substituidos": sorted(substituidos)})

        try:
            adapter = self._adapter_for_org(m.org_id)
            atual = await adapter.get_cliente(codigo, fields=list(formatos.CAMPOS_LIDOS))
        except (VistaError, ValueError, rate_limit.RetryLater) as exc:
            return classificar_leitura(exc)

        aceitos = self._aceitos(client, m)
        faltam = [a for a in valem if not _ja_la(a, atual)]
        presos = {a["coluna"] for a in faltam if _mudou_no_vista(a, atual, aceitos.get(a["coluna"], []))}
        if presos & BLOCO:  # the address is decided whole: one street with another street's number is nobody's address
            presos |= {a["coluna"] for a in faltam} & BLOCO
        conflitos = [a for a in faltam if a["coluna"] in presos]
        enviar = [a for a in faltam if a["coluna"] not in presos and not entrada.vazio(a.get("valor"))]
        resposta: dict[str, Any] = {
            "codigo": codigo, "enviados": sorted(a["coluna"] for a in enviar), "ja_no_vista": sorted(a["coluna"] for a in valem if a not in faltam),
            "substituidos": sorted(substituidos), "divergentes": sorted(a["coluna"] for a in conflitos),
        }
        if enviar:
            r = await self._gravar(adapter, m, codigo, enviar)
            if r.resultado != RESULTADO_ENTREGUE:
                # what was refused is nobody's divergence yet: the retry reads Vista again and decides from what it finds then
                return DeliveryResult(r.resultado, resposta={**resposta, "enviados": []}, erro=r.erro, retry_after_s=r.retry_after_s)
            resposta.update({k: v for k, v in (r.resposta or {}).items() if k == "confirmado_por"})
        self._fechar_avisos(client, m, {a["coluna"] for a in valem} - {a["coluna"] for a in conflitos}, codigo)
        if not conflitos:
            return DeliveryResult.entregue(resposta)
        self._abrir_avisos(client, m, conflitos, atual, cliente_id, codigo)
        nomes = ", ".join(formatos.ROTULOS[a["coluna"]] for a in conflitos)
        return DeliveryResult.definitivo(f"{PREFIXO_DIVERGENCIA}o Vista tem outro valor em {nomes}", resposta)

    async def _gravar(self, adapter: VistaCRMAdapter, m: Mensagem, codigo: str, enviar: list[dict]) -> DeliveryResult:
        campos = {entrada.CAMPOS_EXPORTAVEIS[a["coluna"]]: formatos.para_vista(a["coluna"], a["valor"]) for a in enviar}
        rotulos = {entrada.CAMPOS_EXPORTAVEIS[a["coluna"]]: formatos.ROTULOS[a["coluna"]] for a in enviar}
        r = await self._vista.entregar(Mensagem(**{**m.__dict__, "payload": {"codigo": codigo, "campos": campos, "rotulos": rotulos, "canal": m.payload.get("canal")}}))
        if r.resultado != RESULTADO_INCERTO:
            return r
        try:
            depois = await adapter.get_cliente(codigo, fields=list(formatos.CAMPOS_LIDOS))
        except (VistaError, ValueError, rate_limit.RetryLater) as exc:
            logger.warning("vista saida %s: the PUT outcome is unknown and the check read failed (%s)", m.id, type(exc).__name__)
            return r
        if all(_ja_la(a, depois) for a in enviar):
            return DeliveryResult.entregue({"codigo": codigo, "confirmado_por": "releitura"})
        return r

    # -- divergences ---------------------------------------------------------------------------------------------------

    def _avisos(self, client: Any, m: Mensagem, status: str) -> list[dict]:
        return (client.table(entrada.T_AVISOS).select("id, campo, valor_vista, nota").eq("org_id", m.org_id).eq("tipo", entrada.TIPO_DIVERGENTE)
                .eq("status", status).eq("vista_codigo", str(m.payload["codigo"])).eq("cliente_id", str(m.payload["cliente_id"])).limit(200).execute().data or [])

    def _aceitos(self, client: Any, m: Mensagem) -> dict[str, list[Any]]:
        """`{column: [Vista values]}` a person already saw and chose to replace, for this message."""
        saida: dict[str, list[Any]] = {}
        for a in self._avisos(client, m, "resolvida"):
            if a.get("nota") == marcador(m.id):
                saida.setdefault(a["campo"], []).append(a.get("valor_vista"))
        return saida

    def _abrir_avisos(self, client: Any, m: Mensagem, conflitos: list[dict], atual: dict, cliente_id: str, codigo: str) -> None:
        abertos = {a["campo"]: a for a in self._avisos(client, m, entrada.ST_PENDENTE)}
        for a in conflitos:
            coluna = a["coluna"]
            valores = {"valor_nosso": entrada._txt(a.get("valor")), "valor_vista": formatos.valor_no_vista(coluna, atual)}
            if coluna in abertos:
                client.table(entrada.T_AVISOS).update(valores).eq("org_id", m.org_id).eq("id", abertos[coluna]["id"]).execute()
            else:
                client.table(entrada.T_AVISOS).insert({
                    "id": str(uuid4()), "org_id": m.org_id, "tipo": entrada.TIPO_DIVERGENTE, "status": entrada.ST_PENDENTE, "vista_codigo": codigo,
                    "cliente_id": cliente_id, "campo": coluna, "created_at": datetime.now(timezone.utc).isoformat(), **valores,
                }).execute()
        registro.registrar_evento(client, m.org_id, registro.EV_DIVERGENCIA, cliente_id=cliente_id, mensagem_id=m.id, campos=[a["coluna"] for a in conflitos])

    def _fechar_avisos(self, client: Any, m: Mensagem, colunas: set[str], codigo: str) -> None:
        """Both sides now hold the same value: an open divergence on that field is over."""
        ids = [a["id"] for a in self._avisos(client, m, entrada.ST_PENDENTE) if a["campo"] in colunas]
        if ids:
            client.table(entrada.T_AVISOS).update({"status": "resolvida", "nota": "vista_saida: valor igual nos dois sistemas",
                                                   "resolvido_em": datetime.now(timezone.utc).isoformat()}).eq("org_id", m.org_id).in_("id", ids).execute()

    # -- new lead ------------------------------------------------------------------------------------------------------

    async def _lead(self, client: Any, m: Mensagem) -> DeliveryResult:
        """Create the client, read it back, name the broker, record what is really there.

        Vista refuses a phone it already has, so a re-send after an unknown outcome is safe: it comes back as `existente`."""
        p = m.payload
        r = await self._vista.entregar(m)
        if r.resultado != RESULTADO_ENTREGUE:
            return r
        codigo, existente = str((r.resposta or {}).get("cliente_codigo") or ""), bool((r.resposta or {}).get("existente"))
        if not codigo:
            return DeliveryResult.definitivo(f"{PREFIXO_DUPLICADO}o Vista já tem este telefone e não disse em qual cadastro")
        adapter = self._adapter_for_org(m.org_id)
        try:
            ficha = await adapter.ficha_cliente(codigo)
        except (VistaError, ValueError, rate_limit.RetryLater) as exc:
            return classificar_leitura(exc)  # nothing is lost: the re-send is refused as a duplicate and lands on the same client
        resposta: dict[str, Any] = {"codigo": codigo, "ja_existia_no_vista": existente}
        if existente:
            decisao = self._decisao(client, m)
            if decisao == registro.OUTRA_PESSOA:
                return DeliveryResult.entregue({**resposta, "nao_enviado": registro.OUTRA_PESSOA})
            if decisao != registro.MESMA_PESSOA and not self._ja_ligados(client, m, codigo) and not mesma_pessoa(p, ficha):
                return DeliveryResult.definitivo(f"{PREFIXO_DUPLICADO}o Vista já tem um cadastro com este telefone em outro nome", resposta)
        nosso = not existente or _criado_por_nos(m, ficha)
        motivo = None
        if nosso:
            corretor, motivo = await self._corretor(adapter, m, ficha)
        else:
            corretor = registro.CORRETOR_MANTIDO  # `corretor_existente` = manter: the brokers of a client Vista already had are not ours to change
        try:
            vinculo = self._vincular(client, m, codigo)
        except Exception as exc:  # noqa: BLE001 -- the client IS in Vista: a failed link must not undo that. Loud, with ids.
            logger.error("vista saida: lead %s reached Vista as client %s but the link was not stored: %s", p.get("lead_id"), codigo, type(exc).__name__, exc_info=True)
            vinculo = "falhou"
        resultado = registro.CRIADO if nosso else registro.JA_EXISTIA
        registro.registrar_verificacao(
            client, m.org_id, registro.MOMENTO_ENTREGA, resultado, corretor=corretor, motivo=motivo, cliente_id=p.get("cliente_id"), lead_id=p.get("lead_id"),
            mensagem_id=m.id, vista_codigo=codigo, corretor_previsto=p.get("corretor"), imovel_nosso=p.get("anuncio"))
        return DeliveryResult.entregue({**resposta, "vinculo": vinculo, "verificacao": resultado, "corretor": corretor, "motivo": motivo})

    async def _corretor(self, adapter: VistaCRMAdapter, m: Mensagem, ficha: ClienteVista) -> tuple[str, Optional[str]]:
        """Put the org's default broker on the client WE just created. `(outcome, reason when it is not confirmed)`.

        Vista has no route that gives a first broker to a client: the edit route answers "Ok" and changes nothing. `POST /lead` naming a
        broker does it, but it lands on ANY client with a similar phone and overwrites that client's source label. So it is sent only when
        ours is the one client sharing the phone's last digits, and only the read-back afterwards counts as proof."""
        p, alvo = m.payload, str(m.payload.get("corretor") or "")
        if not alvo:
            return registro.CORRETOR_SEM_PADRAO, None
        if alvo in ficha.corretores:
            return registro.CORRETOR_CONFIRMADO, None
        try:
            parecidos = {str(c["Codigo"]) for c in await adapter.buscar_clientes(fone=p["fone"], limite=10)}
            if parecidos != {ficha.codigo}:
                return registro.CORRETOR_NAO_CONFIRMADO, "telefone_parecido" if parecidos - {ficha.codigo} else "cadastro_nao_achado_na_busca"
            if not self._ligado(m.org_id):
                return registro.CORRETOR_NAO_CONFIRMADO, "envio_desligado"
            lead = {"nome": p["nome"], "fone": p["fone"], "mensagem": MENSAGEM_LEAD, "veiculo": p["veiculo"], "corretor": alvo,
                    **{k: p[k] for k in ("anuncio", "interesse") if p.get(k)}}
            try:
                caiu_em = (await adapter.enviar_lead(lead)).cliente_codigo
            except (VistaError, rate_limit.RetryLater) as exc:  # never sent twice: the read below says whether it landed
                logger.warning("vista saida %s: naming the broker had no clear answer (%s)", m.id, type(exc).__name__)
                caiu_em = ficha.codigo
            if caiu_em and caiu_em != ficha.codigo:
                logger.error("vista saida %s: the broker of client %s was asked for but Vista answered with client %s", m.id, ficha.codigo, caiu_em)
                return registro.CORRETOR_NAO_CONFIRMADO, "caiu_em_outro_cadastro"
            depois = await adapter.ficha_cliente(ficha.codigo)
        except (VistaError, ValueError, rate_limit.RetryLater) as exc:
            logger.warning("vista saida %s: the broker could not be checked (%s)", m.id, type(exc).__name__)
            return registro.CORRETOR_NAO_CONFIRMADO, "leitura_falhou"
        return (registro.CORRETOR_CONFIRMADO, None) if alvo in depois.corretores else (registro.CORRETOR_NAO_CONFIRMADO, "vista_nao_atribuiu")

    def _ligado(self, org_id: str) -> bool:
        return registro.ler_modo(self._client, org_id) == registro.LIGADA

    def _decisao(self, client: Any, m: Mensagem) -> Optional[str]:
        """What a person said about the client Vista already had with this phone."""
        linhas = (client.table(registro.T_VERIFICACOES).select("resultado").eq("org_id", m.org_id).eq("mensagem_id", m.id)
                  .eq("momento", registro.MOMENTO_DECISAO).order("ocorrido_em", desc=True).limit(1).execute().data or [])
        return linhas[0]["resultado"] if linhas else None

    def _ja_ligados(self, client: Any, m: Mensagem, codigo: str) -> bool:
        cliente_id = m.payload.get("cliente_id")
        return bool(cliente_id and client.table(entrada.T_LINKS).select("id").eq("org_id", m.org_id).eq("cliente_id", str(cliente_id))
                    .eq("vista_codigo", codigo).limit(1).execute().data)

    def _vincular(self, client: Any, m: Mensagem, codigo: str) -> str:
        cliente_id = m.payload.get("cliente_id")
        if not cliente_id:
            return "sem_pessoa"
        org = m.org_id
        donos = client.table(entrada.T_LINKS).select("cliente_id").eq("org_id", org).eq("vista_codigo", codigo).limit(1).execute().data or []
        ids = {"cliente_id": cliente_id, "lead_id": m.payload.get("lead_id"), "mensagem_id": m.id}
        if donos and str(donos[0]["cliente_id"]) == str(cliente_id):
            return "ja_existia"
        if donos:
            abertos = entrada._avisos_abertos(client, org)  # type: ignore[arg-type]
            entrada._abrir(client, org, abertos, {  # type: ignore[arg-type]
                "tipo": entrada.TIPO_AMBIGUO, "vista_codigo": codigo, "cliente_id": None, "candidatos": sorted({str(cliente_id), str(donos[0]["cliente_id"])})})
            registro.registrar_evento(client, org, registro.EV_VINCULO_CONFLITO, **ids)
            return "codigo_de_outra_pessoa"
        entrada._gravar_link(client, org, None, codigo, str(cliente_id), "telefone", {}, [])  # type: ignore[arg-type]
        registro.registrar_evento(client, org, registro.EV_VINCULO, **ids)
        return "criado"


def mesmo_telefone(fone: Any, ficha: ClienteVista) -> bool:
    """The whole number, area code included: the last digits alone belong to several people."""
    alvo = entrada.normalizar("celular", fone)
    return bool(alvo) and any(entrada.normalizar("celular", t) == alvo for t in ficha.telefones)


def mesma_pessoa(p: Mapping[str, Any], ficha: ClienteVista) -> bool:
    """Proven by what the record itself holds: the same phone AND a name that can be the same person's. Anything less, a person decides."""
    return mesmo_telefone(p.get("fone"), ficha) and nomes_compativeis_curto(p.get("nome"), ficha.nome)


def nomes_compativeis_curto(a: Any, b: Any) -> bool:
    """`nomes_compativeis`, plus the lead who only gave a first name: on the same phone, "Ana" is "Ana Souza"."""
    if nomes_compativeis(a, b):
        return True
    ka, kb = chave_nome(a).split(), chave_nome(b).split()
    return bool(ka and kb and ka[0] == kb[0] and len(ka[0]) > 2 and 1 in (len(ka), len(kb)))


def _criado_por_nos(m: Mensagem, ficha: ClienteVista) -> bool:
    """An earlier attempt of this message created it and the answer was lost: our label, no broker, and no older than the message."""
    criado = registro.instante(m.created_at)
    return bool(criado and not ficha.corretores and ficha.veiculo == m.payload.get("veiculo") and ficha.data_cadastro
                and ficha.data_cadastro >= (criado - timedelta(days=1)).date().isoformat())


def _mudou_no_vista(alteracao: Mapping[str, Any], registro_vista: dict, aceitos: list[Any]) -> bool:
    """Vista holds a value we never knew. An empty field there is not a conflict: writing into it replaces nobody's value."""
    coluna = alteracao["coluna"]
    la = formatos.valor_no_vista(coluna, registro_vista)
    return not entrada.vazio(la) and not formatos.em(coluna, la, [*alteracao.get("conhecidos", []), *aceitos])


def _ja_la(alteracao: Mapping[str, Any], registro_vista: dict) -> bool:
    return formatos.ja_esta_no_vista(alteracao["coluna"], alteracao.get("valor"), registro_vista)


def _sem_valores(resposta: Optional[Mapping[str, Any]]) -> Optional[dict[str, Any]]:
    """What the outbox keeps of an answer. The note line and the person's contact never go into the append-only event log."""
    if resposta is None:
        return None
    return {k: v for k, v in resposta.items() if k != "nota"}
