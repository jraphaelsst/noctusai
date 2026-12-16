"""Captured changes -> outbox messages (or a recorded reason why nothing is sent).

THE RULES
  - The value sent is the one the client has NOW; the value we compare Vista against is the oldest one captured (what we last knew).
  - A value that came from Vista is never sent back, nor is one whose origin we cannot name (a background job filled it from a lead,
    and that lead may have come from a portal that also feeds Vista).
  - A cleared field is not sent: emptying the agency's record by remote is not something this version does.
  - The address is one block: changing any part sends all the parts we hold, so Vista never ends with our number on its street.
  - `conhecidos` = every value Vista may legitimately still hold (what we last knew, plus what earlier undelivered messages carried). Any
    other value found at delivery means somebody changed it there, and a person decides.
"""
from __future__ import annotations

import hashlib
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from noctusai_lib.domain.outbox import OutboxService
from noctusai_lib.domain.outbox.errors import OutboxError
from noctusai_lib.domain.outbox.store import T_MENSAGENS, OutboxStore
from noctusai_lib.domain.outbox.types import STATUS_ENTREGUE, STATUS_MORTA, Mensagem
from noctusai_lib.integrations.vista.outbox_handler import DESTINO_VISTA, OP_CLIENTE_CRIAR_VIA_LEAD, OP_CLIENTES_ATUALIZAR

from app.modules.leads.services import vista_clientes_sync as entrada
from app.modules.vista_saida import formatos, registro

logger = logging.getLogger(__name__)

CANAL = "social-wiring"
AUTOR = "social-wiring"
MOTIVO_CLIENTE = "Cadastro alterado no social-wiring"
MOTIVO_LEAD = "Lead cadastrado no social-wiring"
MENSAGEM_LEAD = "Lead cadastrado pela equipe no social-wiring."
INTERESSE = {"venda": "Venda", "locacao": "Locação"}
#: A lead from one of these reaches Vista by itself (the portals and the agency's site post to it): sending it would duplicate it.
CATEGORIA_PORTAL = "portal"
SLUGS_ALIMENTAM_VISTA = frozenset({"site"})
#: the inbound sync updates the client and then its link; a fill this close to the link's last sync is that sync's own write.
JANELA_SYNC = timedelta(minutes=3)

COLUNAS_CLIENTE = ",".join(dict.fromkeys(
    ["id", *entrada.CAMPOS_EXPORTAVEIS, *(entrada.PROVENIENCIA[c][0] for c in entrada.CAMPOS_EXPORTAVEIS if c in entrada.PROVENIENCIA)]))
BLOCO = entrada.BLOCO_ENDERECO


def planejar_org(client: Any, svc: OutboxService, store: OutboxStore, org_id: str, marcas: list[dict]) -> dict[str, int]:
    """Process `marcas` (unprocessed captures of one org). Returns `{resultado: captures closed}`."""
    contagem: dict[str, int] = defaultdict(int)

    def fechar(ids: list[str], resultado: str, detalhe: Optional[dict] = None) -> None:
        registro.concluir_mudancas(client, org_id, ids, resultado, detalhe)
        contagem[resultado] += len(ids)

    grupos: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for m in marcas:
        if m["tipo"] == registro.TIPO_LEAD:
            fechar([str(m["id"])], *_planejar_lead(client, svc, org_id, m))
        else:
            grupos[(str(m["cliente_id"]), m["modo"])].append(m)
    for (cliente_id, modo), grupo in grupos.items():
        fechar([str(m["id"]) for m in grupo], *_planejar_cliente(client, svc, store, org_id, cliente_id, modo, grupo))
    return dict(contagem)


# ─── clients ─────────────────────────────────────────────────────────────


def _planejar_cliente(
    client: Any, svc: OutboxService, store: OutboxStore, org_id: str, cliente_id: str, modo: str, marcas: list[dict],
) -> tuple[str, dict]:
    pessoa = (client.table("clientes").select(COLUNAS_CLIENTE).eq("org_id", org_id).eq("id", cliente_id).limit(1).execute().data or [None])[0]
    if pessoa is None:
        return "registro_removido", {}
    links = client.table(entrada.T_LINKS).select("vista_codigo, campos_preenchidos, ultima_sync_em").eq("org_id", org_id).eq("cliente_id", cliente_id).limit(50).execute().data or []
    if not links:
        return "sem_vinculo", {}
    marcas = sorted(marcas, key=lambda m: str(m["created_at"]))
    base: dict[str, Any] = {}
    for m in marcas:
        for coluna in m.get("campos") or []:
            if coluna in entrada.CAMPOS_EXPORTAVEIS:
                base.setdefault(coluna, (m.get("antes") or {}).get(coluna))

    enviar: list[str] = []
    motivos: dict[str, str] = {}
    for coluna, antes in base.items():
        motivo = _porque_nao(coluna, pessoa, antes, [m for m in marcas if coluna in (m.get("campos") or [])], links)
        if motivo:
            motivos[coluna] = motivo
        else:
            enviar.append(coluna)
    if not enviar:
        unicos = set(motivos.values())
        # one answer when there is one; several different reasons: the first that is not "nothing changed"
        principal = unicos.pop() if len(unicos) == 1 else next(v for v in motivos.values() if v != "sem_mudanca")
        return principal, {"campos": motivos}

    colunas = [c for c in enviar if c not in BLOCO] + (list(BLOCO) if set(enviar) & set(BLOCO) else [])
    ids = [str(m["id"]) for m in marcas]
    for link in links:
        codigo = str(link["vista_codigo"])
        alteracoes = [{"coluna": c, "valor": entrada._txt(pessoa.get(c)), "conhecidos": [_json(base[c] if c in base else pessoa.get(c))]} for c in colunas]
        if modo == registro.LIGADA:
            anteriores = mensagens_do_cliente(store, org_id, cliente_id, codigo)
            _herdar_conhecidos(anteriores, alteracoes)
        campos = {entrada.CAMPOS_EXPORTAVEIS[a["coluna"]]: formatos.para_vista(a["coluna"], a["valor"]) for a in alteracoes if not entrada.vazio(a["valor"])}
        _enfileirar(svc, org_id, modo, OP_CLIENTES_ATUALIZAR, {
            "cliente_id": cliente_id, "codigo": codigo, "alteracoes": alteracoes, "campos": {k: v for k, v in campos.items() if v}, "canal": CANAL,
        }, idem_key=f"vista_saida:cliente:{cliente_id}:{codigo}:{_hash(ids)}", motivo=MOTIVO_CLIENTE, ref=ref_cliente(cliente_id, codigo))
        if modo == registro.LIGADA:
            _liberar_substituidas(svc, org_id, anteriores, {a["coluna"] for a in alteracoes})
    return ("enfileirada" if modo == registro.LIGADA else "simulada"), {"campos": {**motivos, **{c: "enviar" for c in enviar}}, "codigos": [str(l["vista_codigo"]) for l in links]}


def _porque_nao(coluna: str, pessoa: dict, antes: Any, marcas: list[dict], links: list[dict]) -> Optional[str]:
    """Why this changed column is NOT sent, or None when it is."""
    valor = pessoa.get(coluna)
    if formatos.igual(coluna, valor, antes):
        return "sem_mudanca"
    if entrada.vazio(valor) and coluna not in BLOCO:
        return "campo_vazio"
    if coluna in BLOCO and all(entrada.vazio(pessoa.get(c)) for c in BLOCO):
        return "campo_vazio"
    if coluna in entrada.PROVENIENCIA:
        origem = pessoa.get(entrada.PROVENIENCIA[coluna][0])
        if origem == entrada.ORIGEM:
            return "veio_do_vista"
        if not origem:
            return "origem_desconhecida"
    elif entrada.vazio(antes):  # nome_completo / celular carry no origin: only a person's own edit of an empty field is certain
        if any(_do_sync(coluna, marcas[-1], l) for l in links):
            return "veio_do_vista"
        if marcas[-1].get("automatico"):
            return "origem_desconhecida"
    if not entrada.vazio(valor) and formatos.para_vista(coluna, valor) is None:
        return "valor_nao_enviavel"
    return None


def _do_sync(coluna: str, marca: dict, link: dict) -> bool:
    if coluna not in (link.get("campos_preenchidos") or []):
        return False
    sync, quando = _quando(link.get("ultima_sync_em")), _quando(marca.get("created_at"))
    return bool(sync and quando and abs(sync - quando) <= JANELA_SYNC)


def ref_cliente(cliente_id: str, codigo: str) -> str:
    return f"cliente:{cliente_id}:{codigo}"


def mensagens_do_cliente(store: OutboxStore, org_id: str, cliente_id: str, codigo: str, *, limite: int = 50) -> list[Mensagem]:
    """This client's latest update messages to Vista, newest first."""
    linhas = store.tables.select(T_MENSAGENS, org_id, eq={"destino": DESTINO_VISTA, "origem_evento_ref": ref_cliente(cliente_id, codigo)},
                                 order=[("created_at", True)], limit=limite)
    return [Mensagem.from_row(r) for r in linhas]


def _herdar_conhecidos(anteriores: list[Mensagem], alteracoes: list[dict]) -> None:
    """A previous change of the same field that never reached Vista leaves Vista on an older value: that value is still "what we knew"."""
    por_coluna = {a["coluna"]: a for a in alteracoes}
    for m in anteriores:
        nao_enviadas = None if m.status != STATUS_ENTREGUE else set((m.resposta or {}).get("substituidos") or [])
        for a in m.payload.get("alteracoes") or []:
            alvo = por_coluna.get(a["coluna"])
            if alvo is None or (nao_enviadas is not None and a["coluna"] not in nao_enviadas):
                continue
            for v in [*a.get("conhecidos", []), a.get("valor")]:
                if v not in alvo["conhecidos"]:
                    alvo["conhecidos"].append(v)


def _liberar_substituidas(svc: OutboxService, org_id: str, anteriores: list[Mensagem], colunas: set[str]) -> None:
    """An older message that stopped (a divergence, a failure) and whose every field this one replaces goes back to the queue, where it finds
    its values superseded and closes without sending. Otherwise it would wait for a person forever over a value nobody wants any more."""
    for m in anteriores:
        if m.status == STATUS_MORTA and {a["coluna"] for a in m.payload.get("alteracoes") or []} <= colunas:
            svc.reenfileirar(org_id, m.id, autor=AUTOR, motivo="Substituída por uma alteração mais nova")


# ─── leads typed by hand ─────────────────────────────────────────────────


def _planejar_lead(client: Any, svc: OutboxService, org_id: str, marca: dict) -> tuple[str, dict]:
    lead_id, modo = str(marca["lead_id"]), marca["modo"]
    lead = (client.table("leads").select("id, cliente_nome, contato, contato_norm, contato_tipo, codigo_imovel, transacao, origem_id")
            .eq("org_id", org_id).eq("id", lead_id).limit(1).execute().data or [None])[0]
    if lead is None:
        return "registro_removido", {}
    if not lead.get("origem_id"):
        return "sem_canal", {}  # an unnamed channel could be a portal Vista already receives
    canal = (client.table("lead_sources").select("slug, label, categoria").eq("org_id", org_id).eq("id", str(lead["origem_id"])).limit(1).execute().data or [None])[0]
    if canal is None:
        return "sem_canal", {}
    if canal.get("categoria") == CATEGORIA_PORTAL or canal.get("slug") in SLUGS_ALIMENTAM_VISTA:
        return "canal_alimenta_vista", {"canal": canal.get("slug")}
    nome = entrada._txt(lead.get("cliente_nome"))
    if not nome:
        return "sem_nome", {}
    contato = lead.get("contato_norm") or lead.get("contato")
    email = entrada.normalizar("email", contato)
    fone = None if email else formatos.telefone_para_vista(contato)
    if not (email or fone):
        return "sem_contato", {}
    corpo = {"nome": nome, "email": email, "fone": fone, "mensagem": MENSAGEM_LEAD, "veiculo": canal.get("label") or canal["slug"],
             "anuncio": lead.get("codigo_imovel"), "interesse": INTERESSE.get(lead.get("transacao") or "")}
    _enfileirar(svc, org_id, modo, OP_CLIENTE_CRIAR_VIA_LEAD, {
        "lead_id": lead_id, "cliente_id": str(marca["cliente_id"]) if marca.get("cliente_id") else None, **{k: v for k, v in corpo.items() if v},
    }, idem_key=f"vista_saida:lead:{lead_id}", motivo=MOTIVO_LEAD, ref=f"lead:{lead_id}")
    return ("enfileirada" if modo == registro.LIGADA else "simulada"), {"canal": canal.get("slug")}


# ─── shared ──────────────────────────────────────────────────────────────


def _enfileirar(svc: OutboxService, org_id: str, modo: str, operacao: str, payload: dict, *, idem_key: str, motivo: str, ref: str) -> None:
    real = modo == registro.LIGADA
    destino = DESTINO_VISTA if real else registro.DESTINO_SIMULACAO
    try:
        svc.enfileirar(org_id, destino=destino, operacao=operacao, payload=payload, idem_key=idem_key if real else f"sim:{idem_key}",
                       motivo=motivo, autor=AUTOR, origem_evento_ref=ref)
    except OutboxError as exc:
        # the worker died between queueing and closing the capture, and the client changed since: the message that exists re-checks the
        # current value at delivery, and the newer change has its own capture
        if exc.code != "idem_key_divergente":
            raise


def _hash(ids: list[str]) -> str:
    return hashlib.sha256("|".join(sorted(ids)).encode()).hexdigest()[:32]


def _json(v: Any) -> Any:
    return v if v is None or isinstance(v, (str, int, float, bool)) else str(v)


def _quando(v: Any) -> Optional[datetime]:
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
