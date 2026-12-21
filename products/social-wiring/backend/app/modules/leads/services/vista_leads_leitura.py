"""Leads that are born in Vista (Laís, the portals, Instagram, referrals) also land here. READ-ONLY on Vista (owner 2026-12-21).

Nothing changes for Laís, the portals or Senseys: this asks `/clientes/listar` for the clients created since a stored date and writes each
new one as ONE lead of ours. It never writes to Vista. Off by default per org (`vista_leads_config.ativa`); a dry run works in any state.

  Vista client ──┬─ already read before ....................... skipped (`vista_leads_eventos`, one `cliente_lido` fact per client)
                 ├─ our own test record / only an owner ....... recorded, no lead
                 ├─ created there by our outbound leg ......... recorded, no lead (the lead is already here)
                 ├─ `[Senseys] ...` and the Meta lead is here .. recorded as matched, no second lead
                 ├─ `[Senseys] ...` and it is NOT here ......... after a day of waiting, imported: a loss on our side, counted
                 └─ everything else ........................... one lead, `external_source='vista'`, `external_lead_id=Codigo`

SILENT, by construction:
  * `create_lead(notificar=False)`: no owner notice. Julia only acts on her own contacts and is never called from here.
  * no funil card: migration 441 makes `spawn_funil_card_on_lead` skip `external_source='vista'`; no pré-venda case either, unless the org
    itself lists one of these channels in the case intake (`entrada.fontes`).
  * never an outbound candidate: `vista_saida.registro` is not called, and NO `vista_cliente_links` row is written (a link arms the outbound
    trigger on `clientes`). Who is who is kept in our own fact.

PEOPLE: the same writer as every other lead (`clientes_service.attach_lead_now`), which joins on the EXACT normalised phone. Several people of
ours for one Vista client open the existing `match_ambiguo` notice (`vista_cliente_avisos`); nobody is merged.

WINDOW: `DataCadastro` is a date and is not a delta: every run reads again the last `SOBREPOSICAO_DIAS` days before the cursor, and what was
read is skipped by code. A client who RETURNS keeps the old date, so that new contact is not seen here (INTEGRATIONS/vista.md § 6e has the
measured way to catch it).
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from datetime import date, timedelta
from typing import Any, Optional
from uuid import UUID, uuid4, uuid5

from noctusai_lib.domain.fact_log import FactLogConfig, SubjectColumn
from noctusai_lib.primitives.accents import fold_accents
from noctusai_lib.primitives.phone import normalize_phone
from noctusai_lib.primitives.postgrest_errors import is_unique_violation
from noctusai_lib.primitives.timeutil import now_utc, platform_tz

from app.modules.leads.importer.resolvers import resolve_origem
from app.modules.leads.services import dimensions_service, leads_service
from app.modules.leads.services import vista_clientes_sync as pessoas_vista
from app.services import clientes_service, table_reads

logger = logging.getLogger(__name__)

EXTERNAL_SOURCE = "vista"
META = "meta-lead-ads"
T_CONFIG = "vista_leads_config"
T_EVENTOS = "vista_leads_eventos"

PAGE_SIZE = 50
MAX_PAGINAS = 60
SOBREPOSICAO_DIAS = 3
#: Senseys creates the client in Vista at the same moment Meta tells us: one that is not here yet gets a day before it counts as lost.
ESPERA_SENSEYS_DIAS = 1
DIAS_MAX = 120
#: leads written per run; the rest waits for the next one (the cursor stays)
LIMITE_PADRAO, LIMITE_MAX = 100, 500

IMPORTADO, SENSEYS_AQUI, SENSEYS_PERDIDO, NOSSO, TESTE, SO_PROPRIETARIO, EXCLUIDO_AQUI = RESULTADOS = (
    "importado", "senseys_ja_aqui", "senseys_perdido", "criado_por_nos", "teste", "so_proprietario", "excluido_aqui",
)
EV_LIDO, EV_RODADA, EV_CONFIG = TIPOS = ("cliente_lido", "rodada", "config_alterada")

#: One append-only log (seed FACT LOG; migration 441 embeds this render): what became of each client, each run, each switch change.
#: Codes, channel labels, ids and counts. Never a name or a contact.
EVENTOS_LOG = FactLogConfig(
    schema="social_wiring", table=T_EVENTOS, subject=(SubjectColumn("cliente_id"), SubjectColumn("lead_id")), probe_row=(("tipo", "'rodada'"),),
)
EVENTOS_COLUMNS: tuple[str, ...] = (
    "tipo text NOT NULL CHECK (tipo IN ('cliente_lido', 'rodada', 'config_alterada'))",
    "vista_codigo text",
    "vista_data date",
    "resultado text CHECK (resultado IS NULL OR resultado IN ('importado', 'senseys_ja_aqui', 'senseys_perdido', 'criado_por_nos', 'teste', "
    "'so_proprietario', 'excluido_aqui'))",
    "lead_id uuid",
    "cliente_id uuid",
    "veiculo text",
    "fonte text",
    "contato_invalido boolean NOT NULL DEFAULT false",
    "ambiguo boolean NOT NULL DEFAULT false",
    "ativa boolean",
    "desde date",
    "ator_id uuid",
    "resumo jsonb NOT NULL DEFAULT '{}'::jsonb",
    "ocorrido_em timestamptz NOT NULL DEFAULT now()",
    "CONSTRAINT vista_leads_eventos_lido CHECK (tipo <> 'cliente_lido' OR (vista_codigo IS NOT NULL AND resultado IS NOT NULL))",
)

#: only what a lead needs (LGPD minimisation): no address, document, birth date or free text.
CAMPOS: list[Any] = [
    "Codigo", "Nome", "DataCadastro", "VeiculoCaptacao", "Cliente", "Proprietario", "Celular", "FonePrincipal", "FoneResidencial",
    "FoneComercial", "EmailResidencial", "EmailComercial", {"CorretorCliente": ["Codigo", "Nome"]},
]
_FONES = ("Celular", "FonePrincipal", "FoneResidencial", "FoneComercial")

#: Vista's label (folded to letters and digits) -> our channel. A label that is not here goes through the org's own aliases; unknown to both
#: = no channel, kept raw, `needs_review`, counted. Never guessed.
FONTE_DO_ROTULO: dict[str, str] = {
    "grupozaplais": "zap", "propwebsitelais": "site", "imovelweblais": "imovel-web", "whatsapplais": "whatsapp", "propemaillais": "email",
    "imovelweb": "imovel-web", "instagramjosi": "instagram-josi", "instagram": "instagram", "indicacao": "indicacao", "whatsapp": "whatsapp",
    "casamineira": "casa-mineira", "portalloft": "loft",
}
FONTE_SENSEYS = "senseys"
_CODIGO_ONE = re.compile(r"\b(ONE\d{3,6})\b", re.IGNORECASE)


def _t(client: Any, nome: str) -> Any:
    return client.table(nome)


def _agora() -> str:
    return now_utc().isoformat()


def _hoje() -> date:
    return now_utc().astimezone(platform_tz()).date()


# ─── the switch ──────────────────────────────────────────────────────────


def ler_config(client: Any, org_id: Any) -> dict[str, Any]:
    rows = _t(client, T_CONFIG).select("ativa, desde, cursor_em, ultima_execucao_em, updated_at").eq("org_id", str(org_id)).limit(1).execute().data or []
    return {"ativa": False, "desde": None, "cursor_em": None, "ultima_execucao_em": None, "updated_at": None, **(rows[0] if rows else {})}


def orgs_ativas(client: Any) -> list[str]:
    return [str(r["org_id"]) for r in _t(client, T_CONFIG).select("org_id").eq("ativa", True).limit(1000).execute().data or []]


def salvar_config(client: Any, org_id: Any, *, ativa: bool, desde: Optional[date] = None, ator_id: Any = None) -> dict[str, Any]:
    """Turn the reading on or off. `desde` = the first `DataCadastro` to bring (default: the day it is first turned on). Changing it sends the
    cursor back to it; what was already read is not read twice."""
    hoje = _hoje()
    if desde is not None and not (hoje - timedelta(days=DIAS_MAX) <= desde <= hoje):
        raise ValueError(f"desde must be within the last {DIAS_MAX} days")
    atual = ler_config(client, org_id)
    novo = desde.isoformat() if desde else (atual["desde"] or (hoje.isoformat() if ativa else None))
    patch: dict[str, Any] = {"ativa": ativa, "desde": novo, "updated_by": str(ator_id) if ator_id else None, "updated_at": _agora()}
    if novo != atual["desde"]:
        patch["cursor_em"] = None
    _t(client, T_CONFIG).upsert({"org_id": str(org_id), **patch}, on_conflict="org_id").execute()
    _fato(client, org_id, EV_CONFIG, ativa=ativa, desde=novo, ator_id=patch["updated_by"])
    return ler_config(client, org_id)


def _fato(client: Any, org_id: Any, tipo: str, **campos: Any) -> None:
    _t(client, T_EVENTOS).insert({"id": str(uuid4()), "org_id": str(org_id), "tipo": tipo, "ocorrido_em": _agora(), **campos}).execute()


# ─── Vista, read ─────────────────────────────────────────────────────────


async def _ler_janela(adapter: Any, inicio: date) -> tuple[list[dict], int, bool]:
    """`(clients, pages, complete)` created on or after `inicio`, once each. Ordered by `Codigo`: by `DataCadastro` Vista repeats rows."""
    vistos: dict[str, dict] = {}
    pagina, paginas = 1, 1
    while pagina <= min(paginas, MAX_PAGINAS):
        linhas, pag = await adapter.list_clientes(
            page=pagina, page_size=PAGE_SIZE, fields=CAMPOS, filter_={"DataCadastro": [">=", inicio.isoformat()]}, order={"Codigo": "desc"})
        for linha in linhas:
            if linha.get("Codigo"):
                vistos.setdefault(str(linha["Codigo"]), linha)
        paginas = int((pag or {}).get("paginas") or 1)
        pagina += 1
    return list(vistos.values()), pagina - 1, paginas <= MAX_PAGINAS


# ─── one client, understood ──────────────────────────────────────────────


def chave_do_rotulo(rotulo: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", fold_accents(str(rotulo or "")).lower())


def _sim(v: Any) -> bool:
    return str(v or "").strip().lower() in ("sim", "s", "true", "1")


def _so_digitos(v: Any) -> str:
    """The national digits of a number too malformed to normalise (Meta writes the `+55` even on those)."""
    t = str(v or "").strip()
    d = re.sub(r"\D", "", t).lstrip("0")
    return d[2:] if d.startswith("55") and (t.startswith("+") or len(d) > 11) else d


def _corretores(item: dict) -> list[tuple[str, Optional[str]]]:
    rel = item.get("CorretorCliente")
    linhas = list(rel.values()) if isinstance(rel, dict) and not rel.get("Codigo") else ([rel] if isinstance(rel, dict) else rel or [])
    return [(str(c["Codigo"]), pessoas_vista._txt(c.get("Nome"))) for c in linhas if isinstance(c, dict) and c.get("Codigo")]


def interpretar(item: dict) -> dict[str, Any]:
    rotulo = pessoas_vista._txt(item.get("VeiculoCaptacao"))
    chave = chave_do_rotulo(rotulo)
    base = pessoas_vista.mapear_cliente(item)
    ref = _CODIGO_ONE.search(rotulo or "")
    return {
        **base, "nome": base["valores"].get("nome_completo"), "data": pessoas_vista._data(item.get("DataCadastro")), "rotulo": rotulo, "chave": chave,
        "senseys": "senseys" in chave, "teste": "testenoctusai" in chave,
        "so_proprietario": _sim(item.get("Proprietario")) and not _sim(item.get("Cliente")),
        "imovel": ref.group(1).upper() if ref else None, "corretores": _corretores(item),
        "fones_lidos": [t for f in _FONES if (t := pessoas_vista._txt(item.get(f)))],
    }


def _contato(i: dict, pessoa: Optional[dict]) -> tuple[Optional[str], bool]:
    """`(contact to store, usable)`. The phone the person is already known by comes first, so the attach finds that person."""
    validos = [n for t in i["fones_lidos"] if (n := normalize_phone(t))]
    if pessoa:
        conhecidos = {pessoa.get("chave_canonica"), normalize_phone(pessoa.get("celular"))}
        validos.sort(key=lambda n: n not in conhecidos)
    if validos:
        return validos[0], True
    if i["emails"]:
        return sorted(i["emails"])[0], True
    return (i["fones_lidos"] or [None])[0], False


class _Contexto:
    """What one run needs to know about the org, read in batches."""

    def __init__(self, client: Any, org_id: UUID, itens: list[dict]) -> None:
        self.client, self.org_id = client, org_id
        codigos = [i["codigo"] for i in itens]
        lidos = lambda tabela, coluna, ids, sel="*": table_reads.in_batched_rows(client, tabela, org_id, coluna, ids, select=sel)  # noqa: E731
        self.lidos = {str(r["vista_codigo"]) for r in lidos(T_EVENTOS, "vista_codigo", codigos, "id,vista_codigo,tipo") if r["tipo"] == EV_LIDO}
        self.novos = [i for i in itens if i["codigo"] not in self.lidos]
        abertos = [i["codigo"] for i in self.novos]
        self.leads = {str(r["external_lead_id"]): r for r in lidos("leads", "external_lead_id", abertos) if r.get("external_source") == EXTERNAL_SOURCE}
        self.excluidos = {str(r["origem_id"]) for r in lidos("cliente_origens_excluidas", "origem_id", [lead_id(org_id, c) for c in abertos], "id,origem_id")}
        self.nossos = self._criados_por_nos(lidos, abertos)
        self.candidatos, self.pessoas = pessoas_vista._candidatos(client, org_id, self.novos) if self.novos else ({}, {})
        fones = sorted({t for i in self.novos if i["senseys"] for t in i["telefones"]})
        self.fones_meta = {str(r["contato_norm"]) for r in lidos("leads", "contato_norm", fones, "id,contato_norm,external_source") if r.get("external_source") == META}
        self._ilegiveis: Optional[set[str]] = None
        self.fontes = {str(r["slug"]): str(r["id"]) for r in dimensions_service.list_sources(client, org_id)}
        self.apelidos, _ = dimensions_service.build_resolution_maps(client, org_id)
        self.corretores = {str(r["vista_codigo"]): str(r["id"]) for r in dimensions_service.list_corretores(client, org_id) if r.get("vista_codigo")}

    def _criados_por_nos(self, lidos: Any, codigos: list[str]) -> set[str]:
        """Clients our outbound leg created from a lead of ours: linked to a person who has a real (not simulated) lead sending."""
        ligados = {str(r["vista_codigo"]): str(r["cliente_id"]) for r in lidos(pessoas_vista.T_LINKS, "vista_codigo", codigos, "id,vista_codigo,cliente_id")}
        enviados = {str(r["cliente_id"]) for r in lidos("vista_saida_mudancas", "cliente_id", sorted(set(ligados.values())), "id,cliente_id,tipo,modo")
                    if r["tipo"] == "lead" and r["modo"] == "ligada"}
        return {c for c, pessoa in ligados.items() if pessoa in enviados}

    def meta_esta_aqui(self, i: dict) -> bool:
        if i["telefones"] & self.fones_meta:
            return True
        if i["telefones"]:
            return False
        if self._ilegiveis is None:  # the same unreadable number typed in the form reached both sides
            rows = (_t(self.client, "leads").select("id, contato").eq("org_id", str(self.org_id)).eq("external_source", META).is_("contato_norm", "null")
                    .order("created_at", desc=True).limit(500).execute().data or [])
            self._ilegiveis = {d for r in rows if (d := _so_digitos(r.get("contato")))}
        return any(_so_digitos(t) in self._ilegiveis for t in i["fones_lidos"])

    def fonte(self, i: dict) -> tuple[Optional[str], Optional[str], bool]:
        """`(slug, source id, known)`. `email` has no canonical row: it is created on the first real write."""
        slug = FONTE_SENSEYS if i["senseys"] else FONTE_DO_ROTULO.get(i["chave"])
        if slug and (slug in self.fontes or slug == "email"):
            return slug, self.fontes.get(slug), True
        origem_id, _ = resolve_origem(i["rotulo"], self.apelidos)
        if origem_id:
            return next((s for s, k in self.fontes.items() if k == str(origem_id)), None), str(origem_id), True
        return None, None, False

    def garantir_email(self) -> str:
        if "email" not in self.fontes:
            row = dimensions_service.create_source(self.client, self.org_id, slug="email", label="E-mail", categoria="direto")
            self.fontes[str(row["slug"])] = str(row["id"])
        return self.fontes["email"]


def lead_id(org_id: Any, codigo: str) -> str:
    """Fixed per (org, Vista client): a repeated run writes the same row, and a person deleted here stays deleted."""
    return str(uuid5(UUID(str(org_id)), f"vista-lead:{codigo}"))


# ─── the run ─────────────────────────────────────────────────────────────


def _relatorio(dry_run: bool, inicio: date) -> dict[str, Any]:
    return {
        "dry_run": dry_run, "janela_desde": inicio.isoformat(), "paginas": 0, "lidos": 0, "ja_lidos": 0, "novos": 0,
        "resultado": dict.fromkeys(RESULTADOS, 0), "aguardando_senseys": 0, "adiados": 0,
        "por_fonte": {}, "rotulos_desconhecidos": {}, "pessoas": {"nova": 0, "existente": 0, "ambigua": 0},
        "contato_invalido": 0, "sem_corretor": 0, "corretor_desconhecido": 0, "sem_pessoa": 0, "erros": 0, "status": "ok",
    }


async def ler(client: Any, adapter: Any, org_id: UUID, desde: Optional[date] = None) -> tuple[date, list[dict], int, bool]:
    """The Vista half: `(window start, clients, pages, complete)`."""
    cfg = ler_config(client, org_id)
    inicio = desde or date.fromisoformat(str(cfg["desde"] or _hoje())[:10])
    if desde is None and cfg["cursor_em"]:
        inicio = max(inicio, date.fromisoformat(str(cfg["cursor_em"])[:10]) - timedelta(days=SOBREPOSICAO_DIAS))
    linhas, paginas, completo = await _ler_janela(adapter, inicio)
    return inicio, linhas, paginas, completo


def processar(client: Any, org_id: UUID, leitura: tuple[date, list[dict], int, bool], *, dry_run: bool = True, limite: int = LIMITE_PADRAO) -> dict[str, Any]:
    """The social-wiring half. Returns counts only (channel labels and codes of ours, never a name or a contact)."""
    inicio, linhas, paginas, completo = leitura
    limite = max(1, min(int(limite), LIMITE_MAX))
    rel = _relatorio(dry_run, inicio)
    # oldest first, so a person's leads are attached in the order they happened
    itens = sorted((interpretar(l) for l in linhas), key=lambda i: (i["data"] or "", len(i["codigo"]), i["codigo"]))
    ctx = _Contexto(client, org_id, itens)
    rel.update(paginas=paginas, lidos=len(itens), ja_lidos=len(ctx.lidos), novos=len(ctx.novos))
    fontes: Counter = Counter()
    desconhecidos: Counter = Counter()
    avisos = pessoas_vista._avisos_abertos(client, org_id) if not dry_run else set()
    corte = (_hoje() - timedelta(days=ESPERA_SENSEYS_DIAS)).isoformat()
    escritos = 0
    for i in ctx.novos:
        resultado = _decidir(ctx, i)
        if resultado == SENSEYS_PERDIDO and (i["data"] or "") >= corte:
            rel["aguardando_senseys"] += 1
            continue
        importa = resultado in (IMPORTADO, SENSEYS_PERDIDO)
        if importa and not dry_run and escritos >= limite:
            rel["adiados"] += 1
            continue
        fato: dict[str, Any] = {"vista_codigo": i["codigo"], "vista_data": i["data"], "resultado": resultado, "veiculo": (i["rotulo"] or "")[:120] or None}
        try:
            if importa:
                escritos += 1
                fato.update(_importar(ctx, i, rel, fontes, desconhecidos, avisos, dry_run=dry_run))
            if not dry_run:
                _fato(client, org_id, EV_LIDO, **fato)
        except Exception as exc:  # noqa: BLE001 -- one client must not stop the others; not recorded as read, so the next run retries it
            if is_unique_violation(exc):  # another run read the same client at the same time
                rel["ja_lidos"] += 1
                continue
            rel["erros"] += 1
            logger.error("vista leads: client %s (org %s) failed: %s", i["codigo"], org_id, type(exc).__name__, exc_info=True)
            continue
        rel["resultado"][resultado] += 1
    rel["por_fonte"], rel["rotulos_desconhecidos"] = dict(fontes), dict(desconhecidos.most_common(20))
    if not completo:
        rel["status"] = "janela_grande_demais"
    elif rel["erros"]:
        rel["status"] = "ok_com_erros"
    if not dry_run:
        agora = _agora()
        patch: dict[str, Any] = {"ultima_execucao_em": agora}
        if completo and not rel["adiados"] and not rel["erros"]:
            patch["cursor_em"] = _hoje().isoformat()
        _t(client, T_CONFIG).update(patch).eq("org_id", str(org_id)).execute()
        _fato(client, org_id, EV_RODADA, resumo=rel)
    logger.info("vista leads org=%s dry=%s: read=%d new=%d %s", org_id, dry_run, rel["lidos"], rel["novos"], rel["resultado"])
    return rel


def _decidir(ctx: _Contexto, i: dict) -> str:
    if i["teste"]:
        return TESTE
    if lead_id(ctx.org_id, i["codigo"]) in ctx.excluidos:
        return EXCLUIDO_AQUI
    if i["so_proprietario"]:
        return SO_PROPRIETARIO
    if i["codigo"] in ctx.nossos:
        return NOSSO
    if i["senseys"]:
        return SENSEYS_AQUI if ctx.meta_esta_aqui(i) else SENSEYS_PERDIDO
    return IMPORTADO


def _importar(ctx: _Contexto, i: dict, rel: dict, fontes: Counter, desconhecidos: Counter, avisos: set, *, dry_run: bool) -> dict[str, Any]:
    """Write (or only count) the lead of one client. Returns what its fact says."""
    ids = ctx.candidatos.get(i["codigo"], {})
    pessoa = ctx.pessoas.get(next(iter(ids))) if len(ids) == 1 else None
    contato, usavel = _contato(i, pessoa)
    slug, origem_id, conhecida = ctx.fonte(i)
    corretor = next(((ctx.corretores[c], n) for c, n in i["corretores"] if c in ctx.corretores), None)
    saida: dict[str, Any] = {"fonte": slug, "contato_invalido": not usavel, "ambiguo": len(ids) > 1}
    if not dry_run:
        if slug == "email" and origem_id is None:
            origem_id = ctx.garantir_email()
        lead = ctx.leads.get(i["codigo"]) or _criar(ctx, i, contato, origem_id, conhecida, corretor)
        if len(ids) > 1:
            pessoas_vista._abrir(ctx.client, ctx.org_id, avisos, {
                "tipo": pessoas_vista.TIPO_AMBIGUO, "vista_codigo": i["codigo"], "cliente_id": None, "candidatos": sorted(ids)})
        cliente = lead.get("cliente_id") or clientes_service.attach_lead_now(ctx.client, ctx.org_id, lead)
        if not cliente:
            rel["sem_pessoa"] += 1  # logged by the attach; the person sweep takes it
        elif not lead.get("cliente_id"):  # migration 433 fills it from the card, and these leads have none
            _t(ctx.client, "leads").update({"cliente_id": str(cliente)}).eq("org_id", str(ctx.org_id)).eq("id", str(lead["id"])).execute()
        saida.update(lead_id=str(lead["id"]), cliente_id=str(cliente) if cliente else None)
    fontes[slug or "desconhecida"] += 1
    if not conhecida:
        desconhecidos[(i["rotulo"] or "(vazio)")[:60]] += 1
    rel["pessoas"]["ambigua" if len(ids) > 1 else "existente" if ids else "nova"] += 1
    rel["contato_invalido"] += not usavel
    rel["sem_corretor"] += not i["corretores"]
    rel["corretor_desconhecido"] += bool(i["corretores"]) and corretor is None
    return saida


def _criar(ctx: _Contexto, i: dict, contato: Optional[str], origem_id: Optional[str], conhecida: bool, corretor: Optional[tuple]) -> dict:
    payload: dict[str, Any] = {
        "id": lead_id(ctx.org_id, i["codigo"]), "external_source": EXTERNAL_SOURCE, "external_lead_id": i["codigo"],
        "data_entrada": i["data"] or _hoje().isoformat(), "cliente_nome": i["nome"], "contato": contato, "origem_id": origem_id, "origem_raw": i["rotulo"],
        "needs_review": not conhecida, "corretor_id": corretor[0] if corretor else None,
        "corretor_raw": corretor[1] if corretor else (i["corretores"][0][1] if i["corretores"] else None),
    }
    if i["imovel"]:
        payload["codigo_imovel"] = i["imovel"]
    return leads_service.create_lead(ctx.client, ctx.org_id, payload, notificar=False)


def executar(client: Any, adapter: Any, org_id: UUID, *, dry_run: bool = True, desde: Optional[date] = None, limite: int = LIMITE_PADRAO) -> dict[str, Any]:
    """One run, from sync code. A real run needs the reading turned on and always follows the stored window."""
    from app.modules.leads.services.ad_lead_intake_service import rodar_coro_sync

    if not dry_run:
        if not ler_config(client, org_id)["ativa"]:
            raise LeituraDesligada("the reading of Vista leads is off for this org")
        desde = None
    return processar(client, org_id, rodar_coro_sync(ler(client, adapter, org_id, desde)), dry_run=dry_run, limite=limite)


class LeituraDesligada(Exception):
    """A real run was asked for an org whose reading is off."""


def resumo(client: Any, org_id: UUID) -> dict[str, Any]:
    rodadas = (_t(client, T_EVENTOS).select("ocorrido_em, resumo").eq("org_id", str(org_id)).eq("tipo", EV_RODADA)
               .order("ocorrido_em", desc=True).limit(10).execute().data or [])
    return {"config": ler_config(client, org_id), "rodadas": rodadas}


__all__ = [
    "EVENTOS_COLUMNS", "EVENTOS_LOG", "EXTERNAL_SOURCE", "FONTE_DO_ROTULO", "LeituraDesligada", "RESULTADOS", "executar", "interpretar", "lead_id",
    "ler", "ler_config", "orgs_ativas", "processar", "resumo", "salvar_config",
]
