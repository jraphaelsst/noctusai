"""processo_venda domain core: FOLD the stream into a `Processo`, and DECIDE a command into events. Pure (no I/O).

The state of a process is the fold of its stream `processo_venda/<id>` (the log IS the truth, SPEC D2/§7): every fact that
changes it is an immutable, intent-named event whose payload carries structured values and ids only -- never free text or
personal data (those live in mutable tables and the event holds their uuid). The structure (machines, guards, fields) is the
real-estate PACK (`noctusai_lib.domain.real_estate.processo_venda`), data not code; this module adds what the pack cannot say:
role rules, the negotiation ladder, payment composition (D22/D23/D29), the NF rule (D19/D34) and the derived views' inputs.

`decide` returns a `Decisao` (events + text bodies to store + notices to send); the service appends it with the idempotency key
and the optimistic version. A rule broken is a `DomainError` (the contract's § 7 taxonomy), never a bare exception.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Iterable, Mapping, Optional

from noctusai_lib.domain.event_store import StoredEvent
from noctusai_lib.domain.real_estate import processo_venda as pack
from noctusai_lib.domain.record_access import Participant, fold_participants
from noctusai_lib.domain.state_machine import Code

from . import catalog
from . import envolvidos as envolvidos_mod
from .atendimentos import Atendimento
from .errors import DomainError, conflict, forbidden, invalid

PAPEL_PARTICIPANTE = "corretor"
GRANT_AVALIAR = pack.GRANT_AVALIAR_PROPOSTA
GRANT_APROVAR_MINUTA = pack.GRANT_APROVAR_MINUTA
GRANT_RESPONSAVEL = "processos.responsavel"   # rev8: the one user responsible for every step of an accepted sale (org-level default, data)
GRANT_POS_VENDA = "processos.pos_venda"       # rev8: the one user responsible once the keys were handed over (the post-sale responsible)
GRANT_DONO = "processos.dono"      # rev6: lifts an org admin to `dono` in this module (identidade.resolver_papel)
#: org-level settings stored as grants: they say WHO a role is for the module, not what a user may do, so `/eu` does not list them
GRANT_AVISOS_IMPLANTACAO = "processos.avisos_implantacao"   # implantacao mode: its holder(s) receive EVERY notice instead of the intended recipient (org-level setting, data)
GRANTS_DE_CONFIGURACAO = frozenset({GRANT_RESPONSAVEL, GRANT_POS_VENDA, GRANT_AVISOS_IMPLANTACAO})

# --------------------------------------------------------------------------- caller + context


@dataclass(frozen=True)
class Caller:
    """The authenticated user as SW resolved it (never as the BFF asserted it): `papel` from `noctus_users` (owner->dono,
    admin->admin, member->corretor), `grants` from the permission grants, `aal2` from a VERIFIED forwarded JWT (only a step-up command reads it: none today -- contract approval no longer asks for it, 2026-12-08; `pasta/exportar` will)."""

    user_id: str
    org_id: str
    papel: str
    grants: frozenset[str] = frozenset()
    aal2: bool = False

    @property
    def is_dono(self) -> bool:
        return self.papel == "dono"

    @property
    def is_staff(self) -> bool:
        return self.papel in ("dono", "admin")

    @property
    def pode_aprovar_minuta(self) -> bool:
        return self.is_dono or GRANT_APROVAR_MINUTA in self.grants

    def grants_do_dominio(self) -> set[str]:
        out = set(self.grants)
        if self.is_staff:
            out.add(GRANT_AVALIAR)
        if self.is_dono:
            out.add(GRANT_APROVAR_MINUTA)
        return out


#: The link of the sale to its card_hub atendimento: the first one, and each correction (a null `atendimento_id` = the team took it off).
ATENDIMENTO_VINCULADO, ATENDIMENTO_CORRIGIDO = "atendimento_vinculado", "vinculo_do_atendimento_corrigido"
EVENTOS_DO_ATENDIMENTO = (ATENDIMENTO_VINCULADO, ATENDIMENTO_CORRIGIDO)
#: Each person of the sale linked to their Social Wiring lead (`clientes` row; owner 2026-12-16): a person added to a side, and each swap/removal.
PARTE_VINCULADA, PARTE_CORRIGIDA = "parte_vinculada_ao_lead", "vinculo_da_parte_corrigido"
EVENTOS_DA_PARTE = (PARTE_VINCULADA, PARTE_CORRIGIDA)
#: Everyone else of the sale (owner 2026-12-16, `envolvidos`): the spouse of a party IN THIS SALE, and an empresa on a side / a procurador /
#: a representante legal / an anuente / an interveniente.
CONJUGE_VINCULADO, CONJUGE_CORRIGIDO = envolvidos_mod.CONJUGE_VINCULADO, envolvidos_mod.CONJUGE_CORRIGIDO
PARTICIPANTE_VINCULADO, PARTICIPANTE_CORRIGIDO = envolvidos_mod.PARTICIPANTE_VINCULADO, envolvidos_mod.PARTICIPANTE_CORRIGIDO
EVENTOS_DOS_ENVOLVIDOS = envolvidos_mod.EVENTOS


@dataclass
class Ctx:
    """What `decide` needs besides the state: the clock, who owns the org, the imovel, ITBI rules, a deterministic id source."""

    hoje: date
    agora: datetime
    comando_id: str                      # the Idempotency-Key: every id derived from it makes a retried command a no-op
    donos: tuple[str, ...] = ()          # the org's owner user ids (Gilson): the default responsavel of "avaliar proposta"
    aprovadores: tuple[str, ...] = ()    # every active user holding `minuta.aprovar` (either one may approve a contract): who is told it waits
    imovel: Optional[dict[str, Any]] = None
    regras_itbi: Mapping[str, int] = field(default_factory=dict)
    corretores_da_org: frozenset[str] = frozenset()   # user ids with the corretor role (grant validation)
    outro_aceito_no_imovel: bool = False
    atendimento: Optional[Atendimento] = None         # the card_hub atendimento the command names, read IN the caller's org (None = not found there)
    pessoa_sw: Optional[Any] = None                   # the SW person (`leads_das_partes.PessoaSW`) a party link names, read IN the caller's org
    empresa_sw: Optional[Any] = None                  # the SW company (`leads_das_partes.EmpresaSW`) a participant link names, read IN the caller's org
    _n: int = 0

    def novo_id(self, nome: str) -> str:
        return str(uuid.uuid5(uuid.UUID(self.comando_id), nome))


@dataclass
class TextoNovo:
    id: str
    tipo: str
    texto: str


@dataclass
class AvisoPedido:
    chave: str
    destinatarios: tuple[str, ...]
    codigo_imovel: Optional[str] = None
    etapa: Optional[str] = None
    inclui_ator: bool = False       # the actor gets it too (an action owed, e.g. taking the property off the ads, is not news of his own act)


@dataclass
class Decisao:
    eventos: list[tuple[str, dict[str, Any]]] = field(default_factory=list)   # (event_type, data)
    textos: list[TextoNovo] = field(default_factory=list)
    avisos: list[AvisoPedido] = field(default_factory=list)
    comentario: Optional[dict[str, Any]] = None                                  # row for processo_comentarios
    preterir_concorrentes: bool = False
    congelar_aliquota: bool = False                                              # NF emitted: freeze the month's NF tax rate (D36)
    extra: dict[str, Any] = field(default_factory=dict)


# --------------------------------------------------------------------------- state (the fold)


@dataclass
class TrilhaEstado:
    chave: str
    estado: str
    campos: dict[str, Any] = field(default_factory=dict)
    proxima_acao: Optional[dict[str, Any]] = None
    itbi_pago: bool = False
    inicial: Optional[str] = None      # rev10: the state the track OPENED on (a sale opened before rev10 opened on the old first step)


@dataclass
class Rodada:
    n: int
    lado: str
    composicao: dict[str, Any]
    validade: Optional[str]
    criado_em: str
    criado_por: Optional[str]
    resposta: Optional[str] = None
    respondida_em: Optional[str] = None
    banco_texto_id: Optional[str] = None     # rev8: the free-text bank when `banco` is `outro` (a text row, never inside the composition)


@dataclass
class EventoVisto:
    seq: int
    tipo: str
    em: str
    ator_id: Optional[str]
    ator_kind: str
    data: dict[str, Any]


@dataclass
class Processo:
    id: str
    org_id: str
    versao: int = 0
    estado: Optional[str] = None
    modalidade: Optional[str] = None
    imovel_codigo: Optional[str] = None
    corretor_user_id: Optional[str] = None
    forma: Optional[str] = None
    comprador_texto_id: Optional[str] = None
    criado_em: Optional[str] = None
    atualizado_em: Optional[str] = None
    rodadas: list[Rodada] = field(default_factory=list)
    trilhas: dict[str, TrilhaEstado] = field(default_factory=dict)
    proxima_acao_proposta: Optional[dict[str, Any]] = None
    composicao_final: Optional[dict[str, Any]] = None
    banco_texto_id_final: Optional[str] = None
    cancelamento: Optional[dict[str, Any]] = None
    encerramento: Optional[dict[str, Any]] = None
    arquivado: bool = False                       # migration 409: out of every list/metric, property freed; the state above is untouched
    ocupa_imovel: bool = False                    # holds its property (accepted / reopened, until cancelled / refused / withdrawn / retired): what unarchiving restores
    caso_id: Optional[str] = None                 # the lead's case the proposal came from (`proposta_registrada.caso_id`)
    atendimento: Optional[dict[str, Any]] = None  # the card_hub atendimento in force: {atendimento_id, contrato_id, como, em, por} (`atendimento_vinculado` / its correction)
    atendimento_decidido: bool = False            # a link was recorded at least once: from then on only the team changes it (never again by itself)
    envolvidos: list[dict[str, Any]] = field(default_factory=list)   # everyone of the sale and their role (`envolvidos.aplicar`): parties, spouses, ...
    anuncio_pendente: Optional[str] = None        # the property's ad action still owed (`retirar` | `reativar` | None): the last `anuncio_pendencia_definida`
    anuncio_fora: bool = False                    # the ad was taken off (a recorded "Feito" of `retirar`, not yet put back)
    anuncio_desde: Optional[int] = None           # the event (version) that recorded the action still owed
    corretor_parceiro_texto_id: Optional[str] = None      # the outside broker who shares the sale (a typed name, never a user)
    escrevente: Optional[dict[str, Any]] = None   # {codigo, nome_texto_id}: the clerk of a CASH sale (`proposta_registrada` / `escrevente_definido`); dropped when the form turns financed
    arquivamento: Optional[dict[str, Any]] = None  # {motivo_texto_id, em, por} of the archiving in force
    etapa_manual: Optional[dict[str, Any]] = None  # the board position a person chose (see `etapa_exibida`): {para, de, derivada, motivo_texto_id, em, por}
    participantes: dict[str, Participant] = field(default_factory=dict)
    eventos: list[EventoVisto] = field(default_factory=list)
    minuta_versoes: list[dict[str, Any]] = field(default_factory=list)   # [{n, em, por}] -- the versions live in the stream
    minuta_vigente: Optional[dict[str, Any]] = None                       # {n, em, por}: the version the approval pointed at
    padrao: Optional[str] = None     # READ SIDE, never folded: the org's default responsible (the holder of GRANT_RESPONSAVEL), set by the service on load
    pos_venda: Optional[str] = None  # READ SIDE: the org's post-sale responsible (the holder of GRANT_POS_VENDA)
    ativos: Optional[frozenset[str]] = None   # READ SIDE: the org's ACTIVE members (None = not checked); an inactive person is never a responsible

    @property
    def existe(self) -> bool:
        return self.versao > 0

    @property
    def partes_leads(self) -> dict[str, list[dict[str, Any]]]:
        """{lado: [{cliente_id, lead_id, como, em, por}]}: the PEOPLE on each side, linked to their SW lead (a view of `envolvidos`)."""
        return envolvidos_mod.partes_por_lado(self.envolvidos)

    @property
    def fase(self) -> Optional[str]:
        return catalog.fase_do_estado(self.estado)

    @property
    def terminal(self) -> bool:
        return self.estado in catalog.ESTADOS_TERMINAIS

    def eh_participante(self, user_id: str) -> bool:
        p = self.participantes.get(str(user_id))
        return p is not None and p.active

    @property
    def valor_proposto_centavos(self) -> Optional[int]:
        if self.composicao_final:
            return self.composicao_final.get("valor_proposto_centavos")
        return self.rodadas[-1].composicao.get("valor_proposto_centavos") if self.rodadas else None


def _apply(p: Processo, e: StoredEvent) -> None:
    if e.event_type == pack.ETAPA_MOVIDA_EVENT:
        p.versao, p.atualizado_em = e.version, e.occurred_at
        p.eventos.append(EventoVisto(e.version, e.event_type, e.occurred_at, (e.metadata or {}).get("actor_id"), (e.metadata or {}).get("actor_kind", "user"), dict(e.data)))
        d = e.data
        p.etapa_manual = {"para": d["para_etapa"], "de": d["de_etapa"], "derivada": etapa_principal(p)["trilha"], "motivo_texto_id": d.get("motivo_texto_id"),
                          "em": e.occurred_at, "por": d.get("por") or (e.metadata or {}).get("actor_id")}
        return
    _apply_evento(p, e)
    m = p.etapa_manual
    if m is not None and (p.estado != "em_andamento" or etapa_principal(p)["trilha"] != m["derivada"]):
        p.etapa_manual = None           # the sale moved by its own (the real stage changed) or ended: the card goes back to where the work is


def _apply_evento(p: Processo, e: StoredEvent) -> None:
    t, d = e.event_type, e.data
    p.versao = e.version
    p.atualizado_em = e.occurred_at
    ator = (e.metadata or {}).get("actor_id")
    p.eventos.append(EventoVisto(e.version, t, e.occurred_at, ator, (e.metadata or {}).get("actor_kind", "user"), dict(d)))
    if t == "proposta_registrada":
        p.estado, p.imovel_codigo, p.corretor_user_id = d["para"], d.get("imovel_codigo"), d["corretor_user_id"]
        p.forma, p.comprador_texto_id, p.criado_em = d.get("forma"), d.get("comprador_texto_id"), e.occurred_at
        p.rodadas = [Rodada(1, "comprador", d["composicao"], d.get("validade"), e.occurred_at, ator, banco_texto_id=d.get("banco_texto_id"))]
        p.proxima_acao_proposta = d.get("proxima_acao")
        p.escrevente = d.get("escrevente") or None
        p.corretor_parceiro_texto_id = d.get("corretor_parceiro_texto_id")
        p.caso_id = d.get("caso_id")                         # None only for a processo registered before the lead became required
        return
    if t == "imovel_vinculado":
        p.imovel_codigo = d["imovel_codigo"]
        return
    if t in EVENTOS_DO_ATENDIMENTO:
        p.atendimento_decidido = True
        p.atendimento = {"atendimento_id": d["atendimento_id"], "contrato_id": d.get("contrato_id"), "como": d["como"], "em": e.occurred_at,
                         "por": ator} if d.get("atendimento_id") else None
        return
    if envolvidos_mod.aplicar(p.envolvidos, t, d, e.occurred_at, ator):
        return
    if t == pack.ANUNCIO_PENDENCIA_DEFINIDA:              # the ad action owed changed (recorded with the event that changed it)
        p.anuncio_pendente, p.anuncio_desde = d.get("acao"), (e.version if d.get("acao") else None)
        return
    if t in (pack.ANUNCIO_RETIRADO, pack.ANUNCIO_REATIVADO):   # the "Feito" of the ad notice: who/when ride on the event's own metadata
        p.anuncio_pendente, p.anuncio_fora, p.anuncio_desde = None, t == pack.ANUNCIO_RETIRADO, None
        return
    if t == "escrevente_definido":
        p.escrevente = {"codigo": d["codigo"], "nome_texto_id": d.get("nome_texto_id")} if d.get("codigo") else None
        return
    if t == "contrato_versao_gerada":
        p.minuta_versoes.append({"n": int(d["versao_n"]), "em": e.occurred_at, "por": ator, "documento_id": d.get("documento_id"),
                                 "origem": d.get("origem") or ("arquivo" if d.get("documento_id") else "redigida")})
        return
    if t == "minuta_aprovada" and d.get("versao_n") is not None:
        p.minuta_vigente = {"n": int(d["versao_n"]), "em": e.occurred_at, "por": ator}
    if d.get("trilha"):
        _apply_trilha(p, t, d)
        return
    if t in ("contraproposta_do_vendedor_registrada", "contraproposta_do_comprador_registrada", "proposta_renovada"):
        if p.rodadas:
            ultima = p.rodadas[-1]
            if ultima.resposta is None:
                ultima.resposta, ultima.respondida_em = "contraproposta" if t != "proposta_renovada" else "expirada", e.occurred_at
        p.rodadas.append(Rodada(len(p.rodadas) + 1, d["lado"], d["composicao"], d.get("validade"), e.occurred_at, ator, banco_texto_id=d.get("banco_texto_id")))
        if d.get("forma"):
            p.forma = d["forma"]
            if p.forma != "a_vista":
                p.escrevente = None                 # a financed sale has no clerk of ours: the form switch drops it
    elif t == "proposta_expirada" and p.rodadas:
        p.rodadas[-1].resposta, p.rodadas[-1].respondida_em = "expirada", e.occurred_at
    elif t == "proposta_aceita":
        p.ocupa_imovel = True
        p.modalidade, p.composicao_final = d["modalidade"], d["composicao"]
        if d["modalidade"] != "a_vista":
            p.escrevente = None
        p.banco_texto_id_final = d.get("banco_texto_id") or (p.rodadas[-1].banco_texto_id if p.rodadas else None)    # accepted as offered: the round's own
        if p.rodadas:
            p.rodadas[-1].resposta, p.rodadas[-1].respondida_em = "aceita", e.occurred_at
        for chave, estado in (d.get("trilhas") or {}).items():
            p.trilhas[chave] = TrilhaEstado(chave, estado, inicial=estado)
    elif t in ("proposta_recusada", "proposta_desistida", "proposta_preterida", "processo_cancelado"):
        p.ocupa_imovel = False
        resposta = {"proposta_recusada": "recusada", "proposta_desistida": "desistiu"}.get(t)
        if resposta and p.rodadas:
            p.rodadas[-1].resposta, p.rodadas[-1].respondida_em = resposta, e.occurred_at
        p.cancelamento = {"motivo_texto_id": d.get("motivo_texto_id"), "motivo_codigo": d.get("motivo_codigo"), "em": e.occurred_at, "por": ator}
    elif t == "processo_encerrado":
        p.encerramento = {"sem_nota_fiscal": bool(d.get("sem_nota_fiscal")), "motivo_texto_id": d.get("motivo_texto_id"), "em": e.occurred_at, "por": ator}
    elif t == "processo_reaberto":
        p.ocupa_imovel = True
        p.encerramento = p.cancelamento = None
    elif t == "processo_arquivado":
        p.arquivado, p.arquivamento = True, {"motivo_texto_id": d.get("motivo_texto_id"), "em": e.occurred_at, "por": ator}
        return
    elif t == "processo_desarquivado":
        p.arquivado, p.arquivamento = False, None
        return
    elif t in ("proxima_acao_removida", "dados_da_parte_confirmados") or t.startswith(("acesso_", "comentario_", "financeiro_", "documento_")):
        return
    if "para" in d:
        p.estado = d["para"]
    if t in ("proposta_avaliacao_iniciada", "proposta_avaliada", "proposta_devolvida_ao_corretor", "proposta_reenviada",
             "proposta_renovada", "contraproposta_do_vendedor_registrada", "contraproposta_do_comprador_registrada", "proposta_aceita"):
        p.proxima_acao_proposta = d.get("proxima_acao")        # `proposta_aceita` carries None: the acceptance closes the proposal's own next action


def _apply_trilha(p: Processo, t: str, d: dict[str, Any]) -> None:
    chave = d["trilha"]
    if t == "proxima_acao_definida" and chave == "proposta":
        p.proxima_acao_proposta = d.get("proxima_acao")
        return
    if t == "proxima_acao_removida" and chave == "proposta":
        p.proxima_acao_proposta = None
        return
    tr = p.trilhas.get(chave)
    if tr is None:
        return
    for k, v in (d.get("campos") or {}).items():
        if v is None:
            tr.campos.pop(k, None)
        else:
            tr.campos[k] = v
    if "para" in d:
        tr.estado = d["para"]
        if tr.proxima_acao and tr.proxima_acao.get("livre"):          # a standard step: the standard wording comes back, the date stays
            tr.proxima_acao = {k: v for k, v in tr.proxima_acao.items() if k != "livre"} | {"texto_id": None}
    if t == "itbi_pago":
        tr.itbi_pago = True
    if t == "proxima_acao_definida":
        tr.proxima_acao = d.get("proxima_acao")
    elif t == "proxima_acao_removida":
        tr.proxima_acao = None


def fold(org_id: str, processo_id: str, events: Iterable[StoredEvent]) -> Processo:
    evs = list(events)
    p = Processo(id=str(processo_id), org_id=str(org_id))
    for e in evs:
        _apply(p, e)
    p.participantes = fold_participants(evs)
    return p


# --------------------------------------------------------------------------- derived rules


def fatos(p: Processo, *, sem_nf_autorizado: bool = False) -> set[str]:
    """The named guard facts of the pack, resolved from the state (the pack only names them).

    Two kinds: PRECONDITIONS (`ccv_assinado`, `itbi_pago`...: the step shows blocked with a sentence of what is missing) and APPLICABILITY facts
    (`pack.GUARDAS_DE_APLICABILIDADE`: whether the step exists at all for this sale: the step is hidden when they fail)."""
    out: set[str] = set()
    ccv = p.trilhas.get("contrato")
    if ccv and ccv.estado in ("assinado", "certificado_enviado"):
        out.add("ccv_assinado")
    fin, esc = p.trilhas.get("financiamento"), p.trilhas.get("escritura")
    tipos = {e.tipo for e in p.eventos}
    banco_assinou = fin is not None and "contrato_banco_assinado" in tipos
    escritura_ok = esc is not None and esc.estado in _ESCRITURA_ASSINADA
    if banco_assinou or (fin and fin.estado == "assinado") or escritura_ok:
        out.add("contrato_banco_ou_escritura_assinado")
    if any(t.itbi_pago for t in (fin, esc) if t):
        out.add("itbi_pago")
        out.add("itbi_ja_pago")
    else:
        out.add("itbi_a_fazer")
    (out.add("assinatura_do_banco_feita") if banco_assinou else out.add("assinatura_do_banco_pendente"))
    reg = p.trilhas.get("registro")
    pelo_banco = _registro_pelo_banco(p)
    if fin is None or (reg and reg.estado in _REGISTRO_FEITO) or pelo_banco:
        out.add("registro_concluido_ou_nao_financiado")
    if fin is not None or escritura_ok:
        out.add("pagamento_ou_escritura_assinada")
    if fin is not None and not pelo_banco:
        out.add("registro_pela_one")
    if pelo_banco:
        out.add("registro_pelo_banco")
    # the papers go back to the bank only in a financed sale where WE did the registry; they are picked up first
    if fin is not None and not pelo_banco:
        out.add("devolve_ao_banco")
        if reg and reg.estado in ("registro_retirado", "compradores_avisados_do_registro"):
            out.add("registro_retirado_ou_dispensado")
    else:
        out.add("sem_devolucao_ao_banco")
    if ccv is not None and ccv.inicial == "certidoes_a_emitir":
        out.add("fluxo_novo_de_certidoes")
    else:
        out.add("fluxo_antigo_de_certidoes")
    enc = p.trilhas.get("encerramento")
    if (enc and enc.estado in ("nota_fiscal_emitida", "encerramento_concluido")) or sem_nf_autorizado:
        out.add("todas_as_trilhas_concluidas")
    return out


#: States of the cash deed track from the signature on, and of the registry from "registered" on (rev10 added the pick-up and the buyers told).
_ESCRITURA_ASSINADA = ("escritura_assinada", "escritura_devolvida", "compradores_avisados_da_escritura")
_REGISTRO_FEITO = ("registro_concluido", "registro_retirado", "compradores_avisados_do_registro", "registro_com_o_banco")


def _registro_pelo_banco(p: Processo) -> bool:
    """A bank with a digital registry that does the ITBI and the registry itself after the signature: only Itau digital (owner, 2026-12-08).
    The choice is the `registro_via` field of the financing track; the bank is the accepted composition's."""
    fin = p.trilhas.get("financiamento")
    if fin is None:
        return False
    banco = (p.composicao_final or {}).get("banco") or fin.campos.get("banco")
    return banco == "itau" and fin.campos.get("registro_via") == "digital"


#: Sub-states of the closing track in which the KEYS are handed over: that step belongs to the case's corretor (rev8).
SUBETAPAS_DO_CORRETOR = frozenset({"vendedor_pago", "chaves_agendadas"})


def responsavel_atual(p: Processo) -> Optional[str]:
    """DERIVED on read (never written), so existing cases need no backfill. NO ORPHAN CASES: every case in every state has a responsible, the
    first ACTIVE person of its chain (an inactive one, or one who left the org, never counts; the chain always ends in the post-sale responsible):
      - ended case (concluida, recusada, desistida, preterida, cancelada): the post-sale responsible;
      - proposal phase: the responsible of its next action, else the case's corretor, else the post-sale responsible;
      - accepted sale: the org's default responsible (she also issues the invoice, so "keys delivered, invoice pending" is hers); the key handover
        itself (`vendedor_pago`, `chaves_agendadas`, keys not yet delivered) is the case's corretor;
      - accepted sale once BOTH `chaves_entregues` and `nota_fiscal_emitida` happened (in any order): the post-sale responsible. An invoice issued
        before the keys stays with the default responsible until the handover.
    None only when the post-sale responsible itself is not configured / not active: a configuration error, refused loudly by the commands that
    would orphan a case and flagged by `GET /configuracao` and `meta`."""
    if p.terminal or not p.estado:
        cadeia: list[Optional[str]] = [p.pos_venda]
    elif p.fase == "proposta":
        a = p.proxima_acao_proposta
        cadeia = [str(a["responsavel_user_id"]) if a and a.get("responsavel_user_id") else None, p.corretor_user_id, p.pos_venda]
    elif {"chaves_entregues", "nota_fiscal_emitida"} <= {e.tipo for e in p.eventos}:
        cadeia = [p.pos_venda]
    else:
        ep = etapa_principal(p)
        if ep["trilha"] == "encerramento" and ep["subetapa"]["codigo"] in SUBETAPAS_DO_CORRETOR and not any(e.tipo == "chaves_entregues" for e in p.eventos):
            cadeia = [p.corretor_user_id, p.pos_venda]
        else:
            cadeia = [p.padrao, p.pos_venda]
    for u in cadeia:
        if u and (p.ativos is None or u in p.ativos):
            return u
    return None


def aguarda_aprovacao_do_contrato(p: Processo) -> bool:
    ccv = p.trilhas.get("contrato")
    return bool(not p.terminal and ccv and ccv.estado == "aguardando_aprovacao")


def prazo_de(proxima: Optional[Mapping[str, Any]]) -> Optional[date]:
    if not proxima or not proxima.get("prazo"):
        return None
    return date.fromisoformat(proxima["prazo"])


def prazo_situacao(proxima: Optional[Mapping[str, Any]], hoje: date) -> str:
    pz = prazo_de(proxima)
    if pz is None:
        return "sem_prazo"
    return "atrasado" if pz < hoje else ("vence_hoje" if pz == hoje else "no_prazo")


def acoes_do_caso(p: "Processo") -> list[Mapping[str, Any]]:
    """Every next action a case carries (tracks + the proposal's). The list's late counter and the dashboard's buckets both read THIS."""
    if p.terminal:           # a closed or cancelled sale owes nothing: a track state that gained a next step (rev10) is not a pending task
        return []
    return [t.proxima_acao for t in p.trilhas.values() if t.proxima_acao] + ([p.proxima_acao_proposta] if p.proxima_acao_proposta else [])


def caso_atrasado(p: "Processo", hoje: date) -> bool:
    return not p.terminal and any(prazo_situacao(a, hoje) == "atrasado" for a in acoes_do_caso(p))


DIAS_PROXIMOS = 7      # "proximos" = the nearest deadline falls in the 7 days after today


def balde_de_prazo(p: "Processo", hoje: date) -> str:
    """Where an OPEN case sits in the per-person deadline table: atrasados (the list's own late rule) > hoje > proximos (1..7 days) > depois
    (further) > sem_prazo (no next action carries a deadline). One bucket per case, so the buckets of a person sum to his open cases."""
    if caso_atrasado(p, hoje):
        return "atrasados"
    prazos = [pz for pz in (prazo_de(a) for a in acoes_do_caso(p)) if pz is not None]
    if not prazos:
        return "sem_prazo"
    primeiro = min(prazos)
    return "hoje" if primeiro == hoje else ("proximos" if (primeiro - hoje).days <= DIAS_PROXIMOS else "depois")


def etapa_principal(p: Processo) -> dict[str, Any]:
    """DERIVED, never written (contract § 4): the first unfinished track in order, ties by the nearest next-action due date."""
    if p.estado in ("encerrado", "cancelado", "recusada", "desistida", "preterida"):
        chave = "encerrado" if p.estado == "encerrado" else "cancelado"
        return {"trilha": chave, "rotulo": catalog.humanizar(chave), "subetapa": {"codigo": p.estado, "rotulo": catalog.humanizar(p.estado)}}
    if p.fase == "proposta":
        return {"trilha": "proposta", "rotulo": catalog.rotulo_trilha("proposta"), "subetapa": {"codigo": p.estado, "rotulo": catalog.humanizar(p.estado)}}
    estados = {k: t.estado for k, t in p.trilhas.items()}
    prazos = {k: prazo_de(t.proxima_acao) for k, t in p.trilhas.items()}
    chave = pack.etapa_principal(estados, prazos)
    if chave == "sinal" and sinal_so_na_assinatura(p):
        # rev7 L9: a down payment due AT the signing cannot be what we wait for while the contract is not signed -- lead with the next track
        resto = {k: v for k, v in estados.items() if k != "sinal"}
        chave = pack.etapa_principal(resto, prazos) or chave
    if chave is None:   # every track finished (waiting for the closing)
        return {"trilha": "encerramento", "rotulo": catalog.rotulo_trilha("encerramento"), "subetapa": {"codigo": "concluida", "rotulo": "Concluída"}}
    est = p.trilhas[chave].estado
    return {"trilha": chave, "rotulo": catalog.rotulo_trilha(chave), "subetapa": {"codigo": est, "rotulo": catalog.humanizar(est)}}


def etapa_exibida(p: Processo) -> dict[str, Any]:
    """The stage the BOARD, the list, the chip and the metrics show. It is the derived one (`etapa_principal`, the real work) unless a person moved
    the card by hand (`etapa_movida_manualmente`) and the move still holds. THE RULE: a manual position holds while the sale is running and its
    REAL stage is the one it was when the card was moved; it is released (the card goes back to where the work is) the moment the real stage
    changes by itself, the sale ends, or the card is moved again (which replaces it). Deadlines, comments, documents and the sub-steps inside the
    real stage never release it. It overrides ONLY what is shown: tracks, rulers, tasks, notices, responsibles and deadlines keep reading the
    real stage (`etapa_principal`), so a skipped stage's tasks stay pending and nothing is marked done."""
    real = etapa_principal(p)
    m = p.etapa_manual
    if m is None or p.estado != "em_andamento" or m["para"] not in p.trilhas:
        return real
    est = p.trilhas[m["para"]].estado
    return {"trilha": m["para"], "rotulo": catalog.rotulo_trilha(m["para"]), "subetapa": {"codigo": est, "rotulo": catalog.humanizar(est)}, "manual": True}


def sinal_so_na_assinatura(p: Processo) -> bool:
    """True while the accepted terms put the down payment due AT the signing and the purchase contract is not signed yet."""
    sinal = ((p.composicao_final or {}).get("sinal") or {})
    ccv = p.trilhas.get("contrato")
    return sinal.get("vencimento") == "na_assinatura" and ccv is not None and ccv.estado not in ("assinado", "certificado_enviado") and "sinal" in p.trilhas


def proxima_acao_mais_urgente(p: Processo) -> Optional[tuple[str, dict[str, Any]]]:
    """`(trilha, proxima_acao)` of the most urgent open next action (earliest prazo; no prazo last)."""
    if p.terminal:
        return None
    candidatas = [(k, t.proxima_acao) for k, t in p.trilhas.items() if t.proxima_acao and t.estado not in pack.trilha(k).estados_finais]
    if p.proxima_acao_proposta and p.fase == "proposta":
        candidatas.append(("proposta", p.proxima_acao_proposta))
    if not candidatas:
        return None
    return min(candidatas, key=lambda kv: (prazo_de(kv[1]) is None, prazo_de(kv[1]) or date.max, kv[0]))


# --------------------------------------------------------------------------- composition (D22/D23/D29)

_VENCIMENTOS = set(pack.SINAL_VENCIMENTOS)
_MARCOS = set(pack.MARCOS_DA_ENTRADA)
_ORDEM_MARCOS = {m: i for i, m in enumerate(pack.MARCOS_DA_ENTRADA)}


def _data_ok(v: Any) -> bool:
    return pack.validar_campo(pack.CampoDef("d", "data"), v)


def validar_composicao(comp: Mapping[str, Any], *, forma: Optional[str] = None, exige_texto_do_banco: bool = True,
                       exige_credito: bool = True, credito_anterior: Optional[str] = None) -> dict[str, Any]:
    """Validate + normalise a payment composition (integer cents). Raises the contract's 422s:
    `composicao_nao_confere` (D23 sum check), `entrada_apos_financiamento` (D29), `campo_invalido`."""
    comp = {**comp, "banco": catalog.banco_canonico(comp.get("banco"))}      # legacy `bb` is read as `banco_do_brasil`
    valor = comp["valor_proposto_centavos"]
    sinal = dict(comp["sinal"])
    entradas = [dict(e) for e in comp.get("entradas") or []]
    fgts = comp.get("fgts_centavos") or 0
    permuta = comp.get("permuta_centavos") or 0
    saldo = dict(comp["saldo"])
    via = saldo["via"]
    if via not in ("financiamento_bancario", "escritura"):
        raise invalid("campo_invalido", "Valor inválido para saldo.via.", chave="saldo.via")
    if valor <= 0:
        raise invalid("campo_invalido", "Valor inválido para valor_proposto_centavos.", chave="valor_proposto_centavos")
    if sinal.get("vencimento") not in _VENCIMENTOS:
        raise invalid("campo_invalido", "Valor inválido para sinal.vencimento.", chave="sinal.vencimento")
    if (sinal["vencimento"] == "data") != (sinal.get("data") is not None) or (sinal.get("data") is not None and not _data_ok(sinal["data"])):
        raise invalid("campo_invalido", "A data do sinal é obrigatória (e só vale) quando o vencimento é uma data.", chave="sinal.data")
    for i, e in enumerate(entradas):
        for k in ("dias", "apos"):
            if e.get(k) is None:
                e.pop(k, None)                    # an absent key and a null are the same on the wire: only `dias_corridos` stores them
        if e.get("marco") not in _MARCOS:
            raise invalid("campo_invalido", "Valor inválido para entrada.marco.", chave=f"entradas[{i}].marco")
        if e["marco"] == "dias_corridos" and e.get("apos") == pack.FINANCIAMENTO_MARCO:
            raise invalid("entrada_apos_financiamento", entrada_indice=i)      # counted from the bank contract: it falls after it (D29)
        # Boleto + deed exist only in a cash sale. (The bank-contract marco in a cash sale was never refused here and stays so: old rounds.)
        if via == "financiamento_bancario" and e["marco"] in pack.MARCOS_SO_SEM_FINANCIAMENTO:
            raise invalid("campo_invalido", "Essa opção de pagamento não existe nesse tipo de venda.", chave=f"entradas[{i}].marco")
        if e["marco"] == "dias_corridos":
            if not (isinstance(e.get("dias"), int) and not isinstance(e["dias"], bool) and e["dias"] >= 1):
                raise invalid("campo_invalido", "Informe em quantos dias corridos a parcela é paga (1 ou mais).", chave=f"entradas[{i}].dias")
            if e.get("apos") not in pack.MARCOS_DE_EVENTO or (via == "financiamento_bancario" and e["apos"] in pack.MARCOS_SO_SEM_FINANCIAMENTO):
                raise invalid("campo_invalido", "Informe a partir de quando os dias contam.", chave=f"entradas[{i}].apos")
            if e.get("data") is not None:
                raise invalid("campo_invalido", "A data da entrada só vale quando o marco é uma data.", chave=f"entradas[{i}].data")
        elif "dias" in e or "apos" in e:
            raise invalid("campo_invalido", "Dias e a partir de quando só valem em dias corridos.", chave=f"entradas[{i}].dias")
        if (e["marco"] == "data") != (e.get("data") is not None) or (e.get("data") is not None and not _data_ok(e["data"])):
            raise invalid("campo_invalido", "A data da entrada é obrigatória (e só vale) quando o marco é uma data.", chave=f"entradas[{i}].data")
        if e["valor_centavos"] <= 0:
            raise invalid("campo_invalido", "Valor inválido para entrada.valor_centavos.", chave=f"entradas[{i}].valor_centavos")
    soma = sinal["valor_centavos"] + sum(e["valor_centavos"] for e in entradas) + fgts + permuta + saldo["valor_centavos"]
    if soma != valor:
        raise invalid("composicao_nao_confere", esperado=valor, soma=soma, diferenca_centavos=valor - soma)
    assinatura = comp.get("assinatura_financiamento_data")
    if assinatura is not None and not _data_ok(assinatura):
        raise invalid("campo_invalido", "Valor inválido para assinatura_financiamento_data.", chave="assinatura_financiamento_data")
    financiado = via == "financiamento_bancario"
    if financiado:
        # The bank contract has the force of a deed: nothing is paid after it (D29). A milestone entrada is by definition at or
        # before it; a DATED entrada must not fall after the scheduled signing when that date is known.
        for i, e in enumerate(entradas):
            if e["marco"] == "data" and assinatura is not None and e["data"] > assinatura:
                raise invalid("entrada_apos_financiamento", entrada_indice=i)
        if comp.get("banco") not in catalog.BANCOS:
            raise invalid("campo_invalido", "Informe o banco do financiamento.", chave="banco")
        if comp.get("banco") == "outro" and exige_texto_do_banco and not comp.get("banco_texto"):
            raise invalid("campo_invalido", "Informe qual é o banco.", chave="banco_texto")
        # rev9: the credit comes BEFORE the proposal. A round that carries none inherits the previous round's; none at all is refused
        # (`exige_credito` is False only for an OLD round being accepted as stored: old events are never re-validated).
        credito = comp.get("credito_aprovado_origem") or credito_anterior
        if credito is not None and credito not in catalog.ORIGENS_CREDITO:
            raise invalid("campo_invalido", "A origem do crédito não é uma das opções.", chave="credito_aprovado_origem")
        if credito is None and exige_credito:
            raise invalid("credito_aprovado_obrigatorio",
                          "Financiamento só entra como proposta com o crédito já aprovado. Informe se foi no aplicativo do banco ou pela One.",
                          chave="credito_aprovado_origem")
        # Optional (nothing reads it): validated against the catalogue only when sent.
        if comp.get("origem_financiamento") is not None and comp["origem_financiamento"] not in catalog.ORIGENS_FINANCIAMENTO:
            raise invalid("campo_invalido", "A origem do financiamento não é uma das opções.", chave="origem_financiamento")
    else:
        if comp.get("banco") or comp.get("origem_financiamento") or comp.get("banco_texto"):
            raise invalid("campo_invalido", "Banco e origem só valem com financiamento.", chave="banco")
        if comp.get("credito_aprovado_origem") is not None:
            raise invalid("campo_invalido", "A origem do crédito só vale com financiamento.", chave="credito_aprovado_origem")
        if assinatura is not None:
            raise invalid("campo_invalido", "A data de assinatura do financiamento só vale com financiamento.", chave="assinatura_financiamento_data")
    if forma is not None and (forma in pack.MODALIDADES_FINANCIAMENTO) != financiado:
        raise invalid("campo_invalido", "A forma de pagamento não combina com o saldo informado.", chave="saldo.via")
    out = {"valor_proposto_centavos": valor, "sinal": sinal, "entradas": entradas, "fgts_centavos": fgts, "saldo": saldo}
    if comp.get("usa_fgts") is True and fgts == 0:
        out["usa_fgts"] = True            # "FGTS: Sim, valor a definir". With a value the amount says it; false is the default: neither is stored.
    if permuta:
        out["permuta_centavos"] = permuta
    elif comp.get("tem_permuta") is True:
        out["tem_permuta"] = True         # "Permuta: Sim, valor a definir", the same shape as the FGTS
    if financiado and comp.get("comprador_clt") is not None:
        out["comprador_clt"] = comp["comprador_clt"]
    for k in ("banco", "origem_financiamento", "assinatura_financiamento_data"):
        if comp.get(k) is not None:
            out[k] = comp[k]
    if financiado and (comp.get("credito_aprovado_origem") or credito_anterior):
        out["credito_aprovado_origem"] = comp.get("credito_aprovado_origem") or credito_anterior
    return out


def _credito_da_ultima_rodada(p: Processo) -> Optional[str]:
    """The credit origin the previous round carried (a counter-offer that carries none inherits it); None for old rounds."""
    return (p.rodadas[-1].composicao.get("credito_aprovado_origem") if p.rodadas else None)


def usa_fgts(comp: Optional[Mapping[str, Any]]) -> bool:
    """Whether a composition says the buyer uses FGTS: an amount, or the explicit "sim" without one yet. Old events carry neither key."""
    c = comp or {}
    return bool(c.get("usa_fgts")) or (c.get("fgts_centavos") or 0) > 0


def tem_permuta(comp: Optional[Mapping[str, Any]], modalidade: Optional[str] = None) -> bool:
    """Whether the deal is a swap: a value for the property given in exchange, the explicit "sim" without one, or the `permuta` modality."""
    c = comp or {}
    return modalidade == "permuta" or bool(c.get("tem_permuta")) or (c.get("permuta_centavos") or 0) > 0


def forma_da_composicao(comp: Mapping[str, Any], atual: Optional[str]) -> Optional[str]:
    """The form of payment a composition implies (rev7 L1): the proposal's own when it already agrees with `saldo.via`, else the
    canonical one of the side the balance is on (financed -> `financiado`, deed -> `a_vista`). Counters need no second answer."""
    via = (comp.get("saldo") or {}).get("via")
    if via not in ("financiamento_bancario", "escritura"):
        return atual                                       # validar_composicao refuses it in words
    financiado = via == "financiamento_bancario"
    if atual in pack.MODALIDADES and (atual in pack.MODALIDADES_FINANCIAMENTO) == financiado:
        return atual
    return "financiado" if financiado else "a_vista"


def _sem_texto_livre(comp: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in comp.items() if k != "banco_texto"}


# --------------------------------------------------------------------------- authorization per event

#: `staff`: dono/admin. `corretor_p`: staff OR a participant corretor. `dono`: only the owner. Everything else is staff.
ACESSO_DO_EVENTO: dict[str, str] = {
    "contraproposta_do_vendedor_registrada": "corretor_p", "contraproposta_do_comprador_registrada": "corretor_p",
    "proposta_reenviada": "corretor_p", "comentario_adicionado": "corretor_p", "processo_reaberto": "dono",
    "processo_arquivado": "dono", "processo_desarquivado": "dono", "escrevente_definido": "corretor_p", "imovel_vinculado": "corretor_p",
}


def exige_papel(evento: str, caller: Caller, p: Processo) -> None:
    nivel = ACESSO_DO_EVENTO.get(evento, "staff")
    if caller.is_staff:
        if nivel == "dono" and not caller.is_dono:
            raise forbidden("papel_insuficiente", exige="dono")
        return
    if nivel == "corretor_p":
        if not p.eh_participante(caller.user_id):
            raise forbidden("sem_acesso")
        return
    raise forbidden("papel_insuficiente", exige="staff")


# --------------------------------------------------------------------------- decide


def _meta_proxima(responsavel: Optional[str], codigo: str, prazo: Optional[date]) -> Optional[dict[str, Any]]:
    if not responsavel:
        return None
    return {"responsavel_user_id": responsavel, "codigo": codigo, "prazo": prazo.isoformat() if prazo else None}


def _donos_ou_erro(ctx: Ctx) -> Optional[str]:
    return ctx.donos[0] if ctx.donos else None


def _texto(ctx: Ctx, d: Decisao, nome: str, tipo: str, texto: Optional[str]) -> Optional[str]:
    if texto is None or not str(texto).strip():
        return None
    tid = ctx.novo_id(nome)
    d.textos.append(TextoNovo(tid, tipo, str(texto)))
    return tid


def _check_estado(p: Processo, evento: str) -> None:
    if p.arquivado and evento != "processo_desarquivado":      # an archived case takes ONE command: the way back
        raise conflict("processo_arquivado")
    if evento in ("processo_arquivado", "processo_desarquivado"):      # from ANY state, open or ended
        return
    if p.terminal and evento not in ("comentario_adicionado", "processo_reaberto", *pack.EVENTOS_DO_ANUNCIO):
        raise conflict("processo_encerrado" if p.estado == "encerrado" else "processo_cancelado")


def _edge(machine: Any, estado: Optional[str], evento: str, caller: Caller, fatos_: Iterable[str]) -> str:
    dec = machine.decide(estado, evento, grants=caller.grants_do_dominio(), facts=_so_declaradas(machine, fatos_))
    if dec.allowed:
        return dec.to_state  # type: ignore[return-value]
    if dec.code == Code.MISSING_GRANT:
        raise forbidden("papel_insuficiente", exige=dec.edge.requires if dec.edge else None)
    if dec.code == Code.GUARD_FAILED:
        raise conflict("guarda_nao_satisfeita", guarda=dec.failed_guard, faltando=[dec.failed_guard])
    if dec.code == Code.ILLEGAL_TRANSITION:
        raise conflict("transicao_invalida", de=estado, para=None)
    raise DomainError(404, "comando_desconhecido")


def _so_declaradas(machine: Any, fatos_: Iterable[str]) -> list[str]:
    declared = {g for e in machine.edges for g in e.guards}
    return [f for f in fatos_ if f in declared]


def decidir(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """Decide ONE command on an EXISTING process (creation is `decidir_criacao`). `body` is already schema-validated."""
    exige_papel(evento, caller, p)
    _check_estado(p, evento)
    handler = _HANDLERS.get(evento)
    if handler is not None:
        return _com_aviso_do_anuncio(p, handler(evento, body, p, caller, ctx), ctx)
    trilha = _trilha_do_evento(evento, body.get("trilha"), p)
    if trilha is None:
        raise DomainError(404, "comando_desconhecido")
    return _com_aviso_do_anuncio(p, _decidir_edge_da_trilha(evento, trilha, body, p, caller, ctx), ctx)


# ---- the property's ad (owner 2026-12-12, phase 1: a notice, done by hand)

#: The "Feito" command of each action owed.
COMANDO_DO_ANUNCIO: dict[str, str] = {"retirar": pack.ANUNCIO_RETIRADO, "reativar": pack.ANUNCIO_REATIVADO}


def _simular_eventos(p: Processo, eventos: list[tuple[str, dict[str, Any]]]) -> Processo:
    """`p` after the decided events, folded by the SAME step as the log (a copy; nothing is written)."""
    import copy

    q = copy.deepcopy(p)
    for i, (t, d) in enumerate(eventos, start=1):
        _apply(q, StoredEvent(0, "", q.org_id, pack.PROCESSO_VENDA_STREAM_TYPE, q.id, p.versao + i, t, 1, dict(d), {}, "", "", 0))
    return q


def segura_o_imovel(p: Processo) -> bool:
    """The sale holds a KNOWN property (accepted / reopened, not released): that property must be off the ads. Archiving does not count -- it
    tells nobody (an archived accepted case keeps whatever its ad was)."""
    return p.ocupa_imovel and bool(p.imovel_codigo)


def _com_aviso_do_anuncio(p: Processo, dec: Decisao, ctx: Ctx) -> Decisao:
    """Policy: when a decision changes the ad action owed (`pack.anuncio_apos`: accepted -> take the property off the ads; the deal fell -> put
    it back), the change is RECORDED in the same append (`anuncio_pendencia_definida`) and, when an action is now owed, the owners are told
    (during implantação, the holders of `processos.avisos_implantacao`, by the notice service). Never the corretor, never a client."""
    if not dec.eventos or any(t in pack.EVENTOS_DO_ANUNCIO for t, _ in dec.eventos):
        return dec
    q = _simular_eventos(p, dec.eventos)
    pendente, _ = pack.anuncio_apos(p.anuncio_pendente, p.anuncio_fora, segurava=segura_o_imovel(p), segura=segura_o_imovel(q))
    if pendente == p.anuncio_pendente:
        return dec
    dec.eventos.append((pack.ANUNCIO_PENDENCIA_DEFINIDA, {"acao": pendente, "imovel_codigo": q.imovel_codigo or p.imovel_codigo}))
    if pendente:
        dec.avisos.append(AvisoPedido(f"anuncio_{pendente}", tuple(ctx.donos), q.imovel_codigo, inclui_ator=True))
    return dec


def _h_anuncio(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """"Feito" on the ad notice: records who/when (the event's metadata) and what was done; only the action actually owed (else 409)."""
    if p.anuncio_pendente is None or COMANDO_DO_ANUNCIO[p.anuncio_pendente] != evento:
        raise conflict("anuncio_sem_pendencia")
    nome, _ = pack.anuncio_feito(p.anuncio_pendente)
    # NOC-REMEDIATE[vista-anuncio-escrita]: phase 2 (here the command would also write the ad state to Vista, site and portals, through the
    # product's Vista API); phase 1 only records that a person did it by hand, until the owner validates the mechanism — 2026-12-12
    return Decisao(eventos=[(nome, {"imovel_codigo": p.imovel_codigo, "acao": p.anuncio_pendente})])


def eventos_conhecidos() -> frozenset[str]:
    nomes = set(_HANDLERS) | {e.event for t in pack.TRILHAS for e in t.machine.edges if e.source is not None}
    return frozenset(nomes)


# ---- creation


def decidir_criacao(body: Mapping[str, Any], caller: Caller, ctx: Ctx, processo_id: str) -> Decisao:
    sem_imovel = not body.get("imovel_codigo")           # partnership sale: the property is not in the system (yet); `imovel_vinculado` attaches it later
    if ctx.imovel is None and not sem_imovel:
        raise invalid("imovel_nao_encontrado")
    codigo_imovel = None if sem_imovel else ctx.imovel["codigo"]
    corretor = caller.user_id
    if body.get("corretor_user_id") and str(body["corretor_user_id"]) != caller.user_id:
        if not caller.is_staff:
            raise forbidden("papel_insuficiente", exige="staff")
        if str(body["corretor_user_id"]) not in ctx.corretores_da_org:
            raise invalid("participante_invalido")
        corretor = str(body["corretor_user_id"])
    forma = body["forma"]
    if forma not in pack.MODALIDADES:
        raise invalid("campo_invalido", "Valor inválido para forma.", chave="forma")
    if body.get("validade") and body["validade"] < ctx.hoje.isoformat():
        raise invalid("campo_invalido", "A validade não pode ficar no passado.", chave="validade")
    comp = validar_composicao(body["composicao"], forma=forma)
    d = Decisao()
    para = pack.PROCESSO.apply(None, "proposta_registrada")
    comprador = _texto(ctx, d, "comprador", "comprador_nome", body["comprador_nome"])
    condicoes = _texto(ctx, d, "condicoes", "condicoes", body.get("condicoes"))
    _texto(ctx, d, "comprador_telefone", "comprador_telefone", body.get("comprador_telefone"))
    _texto(ctx, d, "comprador_documento", "comprador_documento", body.get("comprador_documento"))
    banco_txt = _texto(ctx, d, "banco_texto", "banco_texto", body["composicao"].get("banco_texto")) if comp.get("banco") == "outro" else None
    escrevente = _escrevente(ctx, d, body.get("escrevente"), forma)
    parceiro = _texto(ctx, d, "corretor_parceiro_nome", "corretor_parceiro_nome", (body.get("corretor_parceiro_nome") or "").strip() or None)
    dono = _donos_ou_erro(ctx)
    d.eventos.append(("proposta_registrada", {
        "para": para, "imovel_codigo": codigo_imovel, "sem_imovel": sem_imovel, "corretor_user_id": corretor, "forma": forma,
        "validade": body.get("validade"), "composicao": _sem_texto_livre(comp), "comprador_texto_id": comprador,
        "condicoes_texto_id": condicoes, "banco_texto_id": banco_txt, "origem": "corretor" if not caller.is_staff else "equipe", "escrevente": escrevente,
        **({"corretor_parceiro_texto_id": parceiro} if parceiro else {}),
        "proxima_acao": _meta_proxima(dono, "avaliar_proposta", _mais_dias(ctx.hoje, 1)),
        "caso_id": body["caso_id"],                         # the lead the proposal comes from: IN the first event (one append, one transaction)
    }))
    d.eventos.append(("acesso_concedido", {"user_id": corretor, "papel": PAPEL_PARTICIPANTE}))
    d.avisos.append(AvisoPedido("proposta_registrada", tuple(ctx.donos), codigo_imovel))
    return d


def _escrevente(ctx: Ctx, d: Decisao, valor: Optional[Mapping[str, Any]], forma: Optional[str]) -> Optional[dict[str, Any]]:
    """The clerk of a CASH sale as `{codigo, nome_texto_id}`; None when absent. A financed sale refuses it (never silently dropped)."""
    if not valor or not valor.get("codigo"):
        return None
    if forma != "a_vista":
        raise invalid("escrevente_so_a_vista", "O escrevente só vale para venda à vista. Tire o escrevente ou troque a forma para à vista.", chave="escrevente")
    codigo, nome = str(valor["codigo"]), (valor.get("nome") or "").strip()
    if codigo not in catalog.ESCREVENTES:
        raise invalid("campo_invalido", "Escolha um escrevente da lista.", chave="escrevente.codigo")
    if codigo == "outro" and not nome:
        raise invalid("campo_invalido", "Informe o nome do escrevente.", chave="escrevente.nome")
    if codigo != "outro" and nome:
        raise invalid("campo_invalido", "O nome só vale quando o escrevente é \"Outro\".", chave="escrevente.nome")
    return {"codigo": codigo, "nome_texto_id": _texto(ctx, d, "escrevente_nome", "escrevente_nome", nome) if nome else None}


def _h_escrevente(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    d = Decisao()
    e = _escrevente(ctx, d, body, p.modalidade or p.forma)
    d.eventos.append((evento, {"codigo": e["codigo"], "nome_texto_id": e["nome_texto_id"]} if e else {"codigo": None}))
    return d


def _h_imovel_vinculado(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """Attach the property to a case registered without one. Only a case with NO property (never swapped), and the property must exist in
    the org. A case that already holds its property (accepted / reopened) goes through the same one-sale-per-property guard as accepting."""
    if p.imovel_codigo:
        raise conflict("imovel_ja_vinculado")
    if ctx.imovel is None:
        raise invalid("imovel_nao_encontrado")
    if p.ocupa_imovel and ctx.outro_aceito_no_imovel:
        raise conflict("imovel_ja_com_proposta_aceita")
    d = Decisao()
    d.eventos.append((evento, {"imovel_codigo": ctx.imovel["codigo"]}))
    return d


def evento_do_vinculo(nome: str, atendimento_id: Optional[str], contrato_id: Optional[str], como: str, anterior: Optional[str]) -> tuple[str, dict[str, Any]]:
    """The one shape of the link's fact: ids and an enum, never a person's data."""
    return nome, {"atendimento_id": atendimento_id, "contrato_id": contrato_id, "como": como, "anterior_atendimento_id": anterior}


def _h_atendimento(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """The team says which card_hub atendimento holds this sale's negotiation, corrects it, or (correction with no id) takes the link off."""
    atual = p.atendimento
    if evento == ATENDIMENTO_VINCULADO and atual is not None:
        raise conflict("atendimento_ja_vinculado")
    if evento == ATENDIMENTO_CORRIGIDO and atual is None:
        raise conflict("atendimento_sem_vinculo")
    anterior = atual["atendimento_id"] if atual else None
    if evento == ATENDIMENTO_CORRIGIDO and body.get("atendimento_id") is None:
        return Decisao(eventos=[evento_do_vinculo(evento, None, None, "escolha_da_equipe", anterior)])
    a = ctx.atendimento
    if a is None:                                        # unknown and "of another org" are the same answer
        raise invalid("atendimento_nao_encontrado")
    if a.substituida_por is not None:
        raise invalid("atendimento_unificado")
    if a.e_de_outro_imovel(p.imovel_codigo):
        raise invalid("atendimento_de_outro_imovel")
    contrato = str(body["contrato_id"]) if body.get("contrato_id") else None
    if contrato is not None and contrato not in {c.id for c in a.contratos}:
        raise invalid("contrato_fora_do_atendimento")
    if atual and (anterior, atual["contrato_id"]) == (a.id, contrato):
        raise conflict("atendimento_ja_vinculado")
    return Decisao(eventos=[evento_do_vinculo(evento, a.id, contrato, "escolha_da_equipe", anterior)])


def _h_parte_lead(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """The team says which SW person (`clientes`, the lead's person) each party of the sale is: adds one to a side, swaps one, or (a correction
    with no new person) takes one off. A person is on ONE side at most; a merged person is never chosen (the surviving one is)."""
    from .leads_das_partes import MAX_POR_LADO

    lado = str(body["lado"])
    if evento == PARTE_VINCULADA and body.get("novo_cliente_id"):
        raise invalid("campo_invalido", chave="novo_cliente_id")
    ligados = {v["cliente_id"]: ld for ld, vs in p.partes_leads.items() for v in vs}
    novo = str(body["cliente_id"]) if evento == PARTE_VINCULADA else (str(body["novo_cliente_id"]) if body.get("novo_cliente_id") else None)
    anterior = str(body["cliente_id"]) if evento == PARTE_CORRIGIDA else None
    if anterior is not None and ligados.get(anterior) != lado:
        raise conflict("parte_sem_vinculo")
    if novo is not None:
        if novo in ligados and novo != anterior:
            raise conflict("parte_ja_vinculada", lado=ligados[novo])
        if novo == anterior:
            raise conflict("parte_ja_vinculada", lado=lado)
        pessoa = ctx.pessoa_sw
        if pessoa is None or str(pessoa.cliente_id) != novo:       # unknown and "of another org" are the same answer
            raise invalid("lead_nao_encontrado")
        if pessoa.unificado_para:
            raise invalid("lead_unificado", unificado_para=pessoa.unificado_para)
        conjuge_do_outro = next((e["lado"] for e in p.envolvidos if e["papel"] == "conjuge" and e["id"] == novo and e["lado"] != lado), None)
        if conjuge_do_outro is not None:                           # the spouse of the other side's party is never this side's party
            raise conflict("parte_ja_vinculada", lado=conjuge_do_outro)
        if anterior is None and sum(1 for e in p.envolvidos if e["papel"] == lado) >= MAX_POR_LADO:
            raise invalid("partes_demais", maximo=MAX_POR_LADO)
    # the person's most recent lead at link time travels with the link (the lead the sale came through, kept even if more arrive later)
    lead_id = getattr(ctx.pessoa_sw, "lead_id", None) if novo is not None else None
    if evento == PARTE_VINCULADA:
        return Decisao(eventos=[(evento, {"lado": lado, "cliente_id": novo, "lead_id": lead_id, "como": "escolha_da_equipe"})])
    return Decisao(eventos=[(evento, {"lado": lado, "cliente_id": anterior, "novo_cliente_id": novo, "lead_id": lead_id, "como": "escolha_da_equipe"})])


def _h_conjuge(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """The spouse of a person of a side, IN THIS SALE (`envolvidos.decidir_conjuge`)."""
    return Decisao(eventos=[envolvidos_mod.decidir_conjuge(evento, body, p.envolvidos, ctx.pessoa_sw)])


def _h_participante(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """An empresa on a side, a procurador, a representante legal, an anuente, an interveniente (`envolvidos.decidir_participante`)."""
    from .leads_das_partes import MAX_POR_LADO

    achado = ctx.pessoa_sw if body.get("tipo") == "pessoa" else ctx.empresa_sw
    return Decisao(eventos=[envolvidos_mod.decidir_participante(evento, body, p.envolvidos, achado, max_por_lado=MAX_POR_LADO)])


def _mais_dias(d: date, n: int) -> date:
    from datetime import timedelta

    return d + timedelta(days=n)


# ---- proposal phase handlers


def _h_edge_processo(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    para = _edge(pack.PROCESSO, p.estado, evento, caller, fatos(p))
    d = Decisao()
    data: dict[str, Any] = {"de": p.estado, "para": para}
    if evento == "proposta_devolvida_ao_corretor":
        if not str(body.get("motivo") or "").strip():
            raise invalid("motivo_obrigatorio")
        data["motivo_texto_id"] = _texto(ctx, d, "motivo", "motivo", body["motivo"])
        data["proxima_acao"] = _meta_proxima(p.corretor_user_id, "ajustar_proposta", _mais_dias(ctx.hoje, 2))
        d.avisos.append(AvisoPedido("etapa_mudou", (p.corretor_user_id,) if p.corretor_user_id else (), p.imovel_codigo, "Proposta"))
    elif evento == "proposta_reenviada":
        data["proxima_acao"] = _meta_proxima(_donos_ou_erro(ctx), "avaliar_proposta", _mais_dias(ctx.hoje, 1))
    elif evento in ("proposta_avaliacao_iniciada", "proposta_avaliada"):
        data["proxima_acao"] = None if body.get("proxima_acao_removida", True) else p.proxima_acao_proposta
        if body.get("nota"):
            data["nota_texto_id"] = _texto(ctx, d, "nota", "nota", body["nota"])
    d.eventos.append((evento, data))
    return d


def _h_contraproposta(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    para = _edge(pack.PROCESSO, p.estado, evento, caller, fatos(p))
    forma = body.get("forma") or forma_da_composicao(body["composicao"], p.forma)
    if forma not in pack.MODALIDADES:
        raise invalid("campo_invalido", "Valor inválido para forma.", chave="forma")
    comp = validar_composicao(body["composicao"], forma=forma, credito_anterior=_credito_da_ultima_rodada(p))
    d = Decisao()
    lado = "comprador" if evento.endswith("comprador_registrada") else (body.get("lado") or "vendedor")
    if lado not in ("comprador", "vendedor", "gilson") or (lado == "gilson" and "vendedor" not in evento):
        raise invalid("campo_invalido", "Valor inválido para lado.", chave="lado")
    if body.get("condicoes"):
        _texto(ctx, d, "condicoes", "condicoes", body["condicoes"])
    banco_txt = _texto(ctx, d, "banco_texto", "banco_texto", body["composicao"].get("banco_texto")) if comp.get("banco") == "outro" else None
    d.eventos.append((evento, {
        "de": p.estado, "para": para, "lado": lado, "composicao": _sem_texto_livre(comp), "validade": body.get("validade"), "forma": forma,
        "banco_texto_id": banco_txt,
        "proxima_acao": _meta_proxima(_donos_ou_erro(ctx), "avaliar_contraproposta", _mais_dias(ctx.hoje, 1))}))
    d.avisos.append(AvisoPedido("proposta_registrada", tuple(ctx.donos), p.imovel_codigo))
    return d


def _h_expirada(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    para = _edge(pack.PROCESSO, p.estado, evento, caller, fatos(p))
    return Decisao(eventos=[(evento, {"de": p.estado, "para": para, "proxima_acao": None})])


def _h_renovada(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    para = _edge(pack.PROCESSO, p.estado, evento, caller, fatos(p))
    if body["nova_validade"] < ctx.hoje.isoformat():
        raise invalid("campo_invalido", "A validade não pode ficar no passado.", chave="nova_validade")
    base = p.rodadas[-1].composicao if p.rodadas else None
    comp = (validar_composicao(body["composicao"], forma=forma_da_composicao(body["composicao"], p.forma), credito_anterior=_credito_da_ultima_rodada(p))
            if body.get("composicao") else base)
    lado = p.rodadas[-1].lado if p.rodadas else "comprador"
    return Decisao(eventos=[(evento, {"de": p.estado, "para": para, "lado": lado, "composicao": comp, "validade": body["nova_validade"],
                                       "proxima_acao": _meta_proxima(_donos_ou_erro(ctx), "avaliar_proposta", _mais_dias(ctx.hoje, 1))})])


def _h_aceita(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    para = _edge(pack.PROCESSO, p.estado, evento, caller, fatos(p))
    # Accepting needs no typing: the terms are those of the LAST round and the form of payment is the proposal's (rev6: one button).
    padrao = body.get("composicao") is None
    if padrao and not p.rodadas:
        raise invalid("campo_invalido", "Informe a composição.", chave="composicao")
    modalidade = body.get("modalidade") or forma_da_composicao(body["composicao"] if not padrao else p.rodadas[-1].composicao, p.forma)
    if modalidade not in pack.MODALIDADES:
        raise invalid("campo_invalido", "Valor inválido para modalidade.", chave="modalidade")
    comp = validar_composicao(body["composicao"] if not padrao else p.rodadas[-1].composicao, forma=modalidade, exige_texto_do_banco=not padrao,
                              exige_credito=not padrao, credito_anterior=_credito_da_ultima_rodada(p))
    if ctx.outro_aceito_no_imovel:
        raise conflict("imovel_ja_com_proposta_aceita")
    d = Decisao(preterir_concorrentes=True)
    banco_txt = _texto(ctx, d, "banco_texto", "banco_texto", body["composicao"].get("banco_texto")) if comp.get("banco") == "outro" and not padrao else None
    abertas = {t.chave: t.estado_inicial for t in pack.trilhas_para(modalidade)}
    d.eventos.append((evento, {"de": p.estado, "para": para, "modalidade": modalidade, "composicao": _sem_texto_livre(comp),
                               "banco_texto_id": banco_txt, "trilhas": abertas, "proxima_acao": None}))
    if p.corretor_user_id:
        d.avisos.append(AvisoPedido("etapa_mudou", (p.corretor_user_id,), p.imovel_codigo, "Contrato"))
    return d


def _h_encerra_proposta(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    para = _edge(pack.PROCESSO, p.estado, evento, caller, fatos(p))
    if not str(body.get("motivo") or "").strip():
        raise invalid("motivo_obrigatorio")
    d = Decisao()
    d.eventos.append((evento, {"de": p.estado, "para": para, "motivo_texto_id": _texto(ctx, d, "motivo", "motivo", body["motivo"]),
                               "motivo_codigo": body.get("motivo_codigo"), "proxima_acao": None}))
    if p.corretor_user_id:
        d.avisos.append(AvisoPedido("etapa_mudou", (p.corretor_user_id,), p.imovel_codigo, catalog.humanizar(para)))
    return d


# ---- process-level handlers


def _h_encerrado(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """D19: closing needs the NF emitted; ONLY the Dono may close without it, with a written motivo (>= 10 chars)."""
    sem_nf = bool(body.get("sem_nota_fiscal"))
    motivo = str(body.get("motivo") or "").strip()
    if sem_nf:
        if not caller.is_dono:
            raise conflict("guarda_nao_satisfeita", guarda="nota_fiscal_emitida", faltando=["nota_fiscal_emitida"])
        if len(motivo) < 10:
            raise invalid("motivo_obrigatorio", "Para encerrar sem nota fiscal, escreva o motivo (mínimo 10 caracteres).")
    para = _edge(pack.PROCESSO, p.estado, evento, caller, fatos(p, sem_nf_autorizado=sem_nf))
    d = Decisao()
    data: dict[str, Any] = {"de": p.estado, "para": para, "sem_nota_fiscal": sem_nf}
    if sem_nf:
        data["motivo_texto_id"] = _texto(ctx, d, "motivo", "motivo", motivo)
    if body.get("nota"):
        data["nota_texto_id"] = _texto(ctx, d, "nota", "nota", body["nota"])
    d.eventos.append((evento, data))
    return d


def _h_cancelado(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    if not str(body.get("motivo") or "").strip():
        raise invalid("motivo_obrigatorio")
    d = Decisao()
    para = _edge(pack.PROCESSO, p.estado, evento, caller, {*fatos(p), "tem_motivo"})
    d.eventos.append((evento, {"de": p.estado, "para": para, "motivo_texto_id": _texto(ctx, d, "motivo", "motivo", body["motivo"]),
                               "motivo_codigo": body.get("motivo_codigo")}))
    if p.corretor_user_id:
        d.avisos.append(AvisoPedido("etapa_mudou", (p.corretor_user_id,), p.imovel_codigo, "Cancelado"))
    return d


def _h_reaberto(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    if p.estado not in ("encerrado", "cancelado"):
        raise conflict("transicao_invalida", de=p.estado, para="em_andamento")
    if not p.trilhas:
        raise conflict("transicao_invalida", de=p.estado, para=None)
    if not str(body.get("motivo") or "").strip():
        raise invalid("motivo_obrigatorio")
    if p.estado == "cancelado" and ctx.outro_aceito_no_imovel:         # reopening takes the property back: same guard as accepting (one sale per property)
        raise conflict("imovel_ja_com_proposta_aceita")
    d = Decisao()
    d.eventos.append((evento, {"de": p.estado, "para": "em_andamento", "motivo_texto_id": _texto(ctx, d, "motivo", "motivo", body["motivo"])}))
    return d


def _h_arquivado(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """Archiving: the case leaves every list/metric/search and frees its property, nothing is erased. Owner only (`exige_papel`), any state, NO notice.
    The reason is a text row like every other reason; the event carries its id."""
    if not str(body.get("motivo") or "").strip():
        raise invalid("motivo_obrigatorio")
    d = Decisao()
    d.eventos.append((evento, {"motivo_texto_id": _texto(ctx, d, "motivo", "motivo", body["motivo"])}))
    return d


def _h_desarquivado(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """Unarchiving brings the case back as it was. If it held its property and another sale holds it now, it is refused with the same 409 as
    accepting/reopening (the unique index would refuse it anyway: never dodged)."""
    if not str(body.get("motivo") or "").strip():
        raise invalid("motivo_obrigatorio")
    if p.ocupa_imovel and ctx.outro_aceito_no_imovel:
        raise conflict("imovel_ja_com_proposta_aceita")
    d = Decisao()
    d.eventos.append((evento, {"motivo_texto_id": _texto(ctx, d, "motivo", "motivo", body["motivo"])}))
    return d


def _h_comentario(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    visib = body.get("visibilidade") or "equipe"
    if visib not in ("status", "equipe"):
        raise invalid("campo_invalido", "Valor inválido para visibilidade.", chave="visibilidade")
    trilha = body.get("trilha")
    if trilha is not None and trilha != "proposta" and trilha not in {t.chave for t in pack.TRILHAS}:
        raise invalid("campo_invalido", "Valor inválido para trilha.", chave="trilha")
    cid = ctx.novo_id("comentario")
    d = Decisao(comentario={"comentario_id": cid, "trilha": trilha, "texto": str(body["texto"]), "visibilidade": visib,
                            "autor_user_id": caller.user_id})
    # Two event types so the "unread" audience filter (by TYPE) can tell a team-only note from one on the Status timeline.
    d.eventos.append(("comentario_publicado" if visib == "status" else "comentario_adicionado",
                      {"comentario_id": cid, "trilha_ref": trilha, "visibilidade": visib}))
    return d


def _h_acesso(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    uid = str(body["user_id"])
    if evento == "acesso_concedido":
        if uid not in ctx.corretores_da_org:
            raise invalid("participante_invalido")
        if p.eh_participante(uid):
            raise conflict("participante_ja_existe")
        return Decisao(eventos=[(evento, {"user_id": uid, "papel": PAPEL_PARTICIPANTE})])
    if not p.eh_participante(uid):
        raise invalid("participante_invalido")
    d = Decisao()
    data: dict[str, Any] = {"user_id": uid}
    if body.get("motivo"):
        data["motivo_texto_id"] = _texto(ctx, d, "motivo", "motivo", body["motivo"])
    d.eventos.append((evento, data))
    return d


TEXTO_PADRAO_DA_PROPOSTA = "Prazo da proposta"     # what the screen sends when the person only changes the date of the proposal phase


def _h_proxima_acao(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    chave = body["trilha"]
    _exige_trilha_aberta(p, chave)
    d = Decisao()
    if evento == "proxima_acao_removida":
        d.eventos.append((evento, {"trilha": chave}))
        return d
    prazo = body.get("prazo")
    atual = (p.proxima_acao_proposta if chave == "proposta" else (p.trilhas[chave].proxima_acao if chave in p.trilhas else None)) or {}
    mantem = prazo is not None and prazo == atual.get("prazo")        # the same date that is already there (an overdue one) is kept, not "chosen in the past"
    if prazo is not None and not mantem and (not _data_ok(prazo) or prazo < ctx.hoje.isoformat()):
        raise invalid("prazo_no_passado" if _data_ok(prazo) else "campo_invalido", chave="prazo")
    if chave == "proposta":                      # proposal phase: unchanged, a responsible and a text are asked
        for k in ("responsavel_user_id", "texto"):
            if body.get(k) in (None, ""):
                raise invalid("campo_invalido", "Campo obrigatório.", chave=k)
        quem, texto = str(body["responsavel_user_id"]), body["texto"]
    else:                                        # accepted sale (rev8): the responsible is the org's, derived on read; staff sets ONLY the deadline
        if body.get("responsavel_user_id") is not None:
            raise invalid("campo_invalido", "O responsável das etapas da venda é definido pela empresa; envie só o prazo.", chave="responsavel_user_id")
        quem, texto = None, body.get("texto") or f"Prazo: {catalog.rotulo_trilha(chave)}"
    tid = _texto(ctx, d, "proxima_acao", "proxima_acao", texto)
    proxima = {"responsavel_user_id": quem, "texto_id": tid, "prazo": prazo}
    if body.get("texto") and body["texto"] != TEXTO_PADRAO_DA_PROPOSTA:
        proxima["livre"] = True                  # a person's own wording for THIS sale; a standard step of the track takes it back (`_apply_trilha`)
    d.eventos.append((evento, {"trilha": chave, "proxima_acao": proxima}))
    if quem and quem != caller.user_id:
        d.avisos.append(AvisoPedido("responsavel_mudou", (quem,), p.imovel_codigo, catalog.rotulo_leigo_trilha(chave)))
    return d


def _exige_trilha_aberta(p: Processo, chave: str) -> None:
    if chave == "proposta":
        if p.fase != "proposta":
            raise conflict("transicao_invalida", de=p.estado, para=None)
        return
    if chave not in p.trilhas:
        raise invalid("campo_invalido", "Esta trilha não está aberta neste processo.", chave="trilha")


def _validar_campos(chave: str, campos: Mapping[str, Any], ctx: Ctx, d: Decisao, prefixo: str) -> dict[str, Any]:
    defs = {c.nome: c for c in pack.trilha(chave).campos}
    out: dict[str, Any] = {}
    for nome, valor in campos.items():
        c = defs.get(nome)
        if c is None:
            raise invalid("campo_invalido", f"Campo desconhecido: {nome}.", chave=nome)
        if valor is None:
            out[nome] = None
            continue
        if nome == "banco":
            valor = catalog.banco_canonico(valor)
        if c.tipo == "referencia" and isinstance(valor, str) and not pack.validar_campo(c, valor):
            out[nome] = _texto(ctx, d, f"{prefixo}:{nome}", nome, valor)   # free text -> mutable table, the field holds the id
            if out[nome] is None:
                raise invalid("campo_invalido", chave=nome)
            continue
        if not pack.validar_campo(c, valor):
            raise invalid("campo_invalido", f"Valor inválido para {nome}.", chave=nome)
        out[nome] = valor
    return out


def _h_campos(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    chave = body["trilha"]
    if chave == "proposta" or chave not in p.trilhas:
        raise invalid("campo_invalido", "Esta trilha não está aberta neste processo.", chave="trilha")
    d = Decisao()
    campos = _validar_campos(chave, body["campos"], ctx, d, "campos")
    data: dict[str, Any] = {"trilha": chave, "campos": campos, "schema_v": 1}
    if body.get("texto_publico"):
        data["texto_publico_id"] = _texto(ctx, d, "texto_publico", "texto_publico", body["texto_publico"])
    d.eventos.append((evento, data))
    return d


def _h_correcao(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    chave = body["trilha"]
    if chave not in p.trilhas:
        raise invalid("campo_invalido", "Esta trilha não está aberta neste processo.", chave="trilha")
    if not str(body.get("motivo") or "").strip():
        raise invalid("motivo_obrigatorio")
    if not pack.correcao_valida(chave, body["subetapa"], True):
        raise invalid("campo_invalido", "Subetapa inexistente nesta trilha.", chave="subetapa")
    d = Decisao()
    d.eventos.append((evento, {"trilha": chave, "de": p.trilhas[chave].estado, "para": body["subetapa"],
                               "motivo_texto_id": _texto(ctx, d, "motivo", "motivo", body["motivo"])}))
    return d


def _h_etapa_movida(evento: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    """Drag of a card on the board: moves ONLY the shown stage (`etapa_exibida`). Staff only (`exige_papel`). A running sale only; the target is a
    stage the sale HAS (a cash sale has no financing); a stage with a command of its own (closing needs the invoice, cancelling needs its reason)
    is refused and names that command; going back (to the left of the shown stage) requires a reason, going forward does not."""
    if p.estado != "em_andamento":
        raise conflict("transicao_invalida", de=p.estado, para=None)
    destino = str(body["etapa"])
    if destino in catalog.ETAPAS_COM_COMANDO_PROPRIO:
        comando = catalog.ETAPAS_COM_COMANDO_PROPRIO[destino]
        raise invalid("etapa_so_por_comando", catalog.MENSAGEM_ETAPA_COM_COMANDO[comando], chave="etapa", comando=comando)
    if destino not in p.trilhas:
        raise invalid("etapa_indisponivel", chave="etapa")
    atual = etapa_exibida(p)["trilha"]
    sentido = pack.sentido_da_etapa(atual, destino)
    if sentido == "mesma":
        raise invalid("etapa_ja_atual", chave="etapa")
    motivo = str(body.get("motivo") or "").strip()
    if sentido == "tras" and not motivo:
        raise invalid("motivo_obrigatorio")
    d = Decisao()
    data: dict[str, Any] = {"de_etapa": atual, "para_etapa": destino, "por": caller.user_id}
    if motivo:
        data["motivo_texto_id"] = _texto(ctx, d, "motivo", "motivo", motivo)
    d.eventos.append((evento, data))
    return d


_HANDLERS = {
    pack.ETAPA_MOVIDA_EVENT: _h_etapa_movida,
    "proposta_avaliacao_iniciada": _h_edge_processo, "proposta_avaliada": _h_edge_processo,
    "proposta_devolvida_ao_corretor": _h_edge_processo, "proposta_reenviada": _h_edge_processo,
    "contraproposta_do_vendedor_registrada": _h_contraproposta, "contraproposta_do_comprador_registrada": _h_contraproposta,
    "proposta_expirada": _h_expirada, "proposta_renovada": _h_renovada, "proposta_aceita": _h_aceita,
    "proposta_recusada": _h_encerra_proposta, "proposta_desistida": _h_encerra_proposta,
    "processo_encerrado": _h_encerrado, "processo_cancelado": _h_cancelado, "processo_reaberto": _h_reaberto,
    "processo_arquivado": _h_arquivado, "processo_desarquivado": _h_desarquivado,
    "comentario_adicionado": _h_comentario, "acesso_concedido": _h_acesso, "acesso_revogado": _h_acesso,
    "proxima_acao_definida": _h_proxima_acao, "proxima_acao_removida": _h_proxima_acao, "escrevente_definido": _h_escrevente, "imovel_vinculado": _h_imovel_vinculado,
    ATENDIMENTO_VINCULADO: _h_atendimento, ATENDIMENTO_CORRIGIDO: _h_atendimento,
    PARTE_VINCULADA: _h_parte_lead, PARTE_CORRIGIDA: _h_parte_lead,
    CONJUGE_VINCULADO: _h_conjuge, CONJUGE_CORRIGIDO: _h_conjuge, PARTICIPANTE_VINCULADO: _h_participante, PARTICIPANTE_CORRIGIDO: _h_participante,
    "campos_da_trilha_atualizados": _h_campos, pack.CORRECAO_EVENT: _h_correcao,
    pack.ANUNCIO_RETIRADO: _h_anuncio, pack.ANUNCIO_REATIVADO: _h_anuncio,
}

# --------------------------------------------------------------------------- table-driven track edges


def _trilha_do_evento(evento: str, pedida: Optional[str], p: Processo) -> Optional[str]:
    """The OPEN track whose machine has an edge named `evento` (the ITBI events exist in both T4 variants, which never coexist)."""
    candidatas = [t.chave for t in pack.TRILHAS if any(e.event == evento and e.source is not None for e in t.machine.edges)]
    if not candidatas:
        return None
    if pedida is not None:
        return pedida if pedida in candidatas else None
    abertas = [c for c in candidatas if c in p.trilhas]
    return abertas[0] if abertas else candidatas[0]


#: Per event: the typed fields the edge itself must/may carry (D27 ITBI, D34 NF, registro...), beyond the generic `data`.
_OBRIGATORIOS: dict[str, tuple[str, ...]] = {
    "itbi_guia_emitida": ("itbi_municipio", "itbi_valor", "itbi_data_emissao"),
    "nota_fiscal_emitida": ("nota_fiscal_numero", "nota_fiscal_data_emissao"),
    "registro_protocolado": ("data_entrada_cartorio", "protocolo"),
}


#: The longest term a notary's return may be typed with (a typo guard, not a business rule).
PRAZO_DEVOLUCAO_MAX_DIAS = 365


def _decidir_edge_da_trilha(evento: str, chave: str, body: Mapping[str, Any], p: Processo, caller: Caller, ctx: Ctx) -> Decisao:
    if p.fase != "em_andamento":
        raise conflict("transicao_invalida", de=p.estado, para=None)
    tr = p.trilhas.get(chave)
    if tr is None:
        raise invalid("campo_invalido", "Esta trilha não está aberta neste processo.", chave="trilha")
    trilha = pack.trilha(chave)
    para = _edge(trilha.machine, tr.estado, evento, caller, fatos(p))
    d = Decisao()
    campos = _validar_campos(chave, dict(body.get("data") or {}), ctx, d, evento)
    faltando = [c for c in _OBRIGATORIOS.get(evento, ()) if campos.get(c) in (None, "")]
    if faltando:
        raise invalid("campo_invalido", f"Informe: {', '.join(faltando)}.", chave=faltando[0], faltando=faltando)
    prazo_devolucao = campos.get("escritura_prazo_devolucao_dias") if evento == "escritura_assinada" else None
    if prazo_devolucao is not None and not 1 <= prazo_devolucao <= PRAZO_DEVOLUCAO_MAX_DIAS:
        raise invalid("campo_invalido", f"O prazo de devolução deve ficar entre 1 e {PRAZO_DEVOLUCAO_MAX_DIAS} dias.", chave="escritura_prazo_devolucao_dias")
    if evento == "itbi_guia_emitida":
        municipio_id = campos["itbi_municipio"]
        municipio = next((t.texto for t in d.textos if t.id == municipio_id), None)
        if municipio is None or municipio not in ctx.regras_itbi:
            if body.get("prazo_legal_override") and body.get("motivo"):
                if not _data_ok(body["prazo_legal_override"]):
                    raise invalid("campo_invalido", "Valor inválido para o prazo legal.", chave="prazo_legal_override")
                campos["itbi_prazo_legal"] = body["prazo_legal_override"]
            else:
                raise invalid("campo_invalido", "Município sem regra de prazo do ITBI cadastrada.", chave="itbi_municipio", codigo="municipio_sem_regra_itbi")
        else:
            campos["itbi_prazo_legal"] = pack.prazo_legal_itbi(municipio, campos["itbi_data_emissao"], ctx.regras_itbi)
    data: dict[str, Any] = {"trilha": chave, "de": tr.estado, "para": para}
    if campos:
        data["campos"] = campos
    if body.get("nota"):
        data["nota_texto_id"] = _texto(ctx, d, "nota", "nota", body["nota"])
    if str(body.get("motivo") or "").strip():                      # the reason of a return / of an own deadline: text in the table, id in the event
        data["motivo_texto_id"] = _texto(ctx, d, "motivo", "motivo", body["motivo"])
    if body.get("versao_n") is not None:
        data["versao_n"] = int(body["versao_n"])
    if body.get("documento_ids"):
        data["documento_ids"] = [str(x) for x in body["documento_ids"]]
    d.eventos.append((evento, data))
    if prazo_devolucao is not None:                                # the typed days become the track's deadline, counted from the signing
        tid = _texto(ctx, d, "proxima_acao", "proxima_acao", f"Prazo: {catalog.rotulo_trilha(chave)}")
        d.eventos.append(("proxima_acao_definida", {"trilha": chave, "proxima_acao": {
            "responsavel_user_id": None, "texto_id": tid, "prazo": _mais_dias(ctx.hoje, prazo_devolucao).isoformat()}}))
    d.congelar_aliquota = evento == "nota_fiscal_emitida"
    # `etapa_mudou` goes to the corretor when the DERIVED main stage changes (contract § 9)
    depois = _simular(p, evento, data)
    if p.corretor_user_id and etapa_principal(depois)["trilha"] != etapa_principal(p)["trilha"]:
        d.avisos.append(AvisoPedido("etapa_mudou", (p.corretor_user_id,), p.imovel_codigo, catalog.rotulo_leigo_trilha(etapa_principal(depois)["trilha"])))
    if evento == "minuta_enviada_para_aprovacao":
        d.avisos.append(AvisoPedido("minuta_enviada", tuple(dict.fromkeys((*ctx.aprovadores, *ctx.donos))), p.imovel_codigo))
    elif evento == "minuta_aprovada":
        d.avisos.append(AvisoPedido("minuta_aprovada", tuple(ctx.donos), p.imovel_codigo))
    return d


def _simular(p: Processo, evento: str, data: dict[str, Any]) -> Processo:
    import copy

    q = copy.deepcopy(p)
    _apply_trilha(q, evento, data)
    return q
