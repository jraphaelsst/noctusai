/**
 * ONE reading model of a case for every tab. The staff reads `GET /{id}` (ficha), the corretor reads `GET /{id}/status` (the
 * didactic view the server allows him); the tabs never branch on which one it was, they read `Caso`. Nothing here is invented:
 * every word and number comes from the server's answer (or the catalogue, for the fields of a stage).
 */
import { brl, fData, nomeDoBanco } from "../../format";
import { codigoDe } from "../../status";
import type {
  Agora, AnuncioPendente, Catalogo, CampoCatalogo, Composicao, Fase, Passo, ProcessoFicha, ProcessoStatus, RespostaRodada,
} from "../../types";
import { linhasDoPagamento } from "../../valores";
import { tarefasDaEtapa, type TarefaVista } from "./tarefas";

export interface EtapaVista {
  trilha: string;
  rotulo: string;
  estado: "concluida" | "em_andamento" | "nao_iniciada";
  situacao: string | null;
  explicacao: string | null;
  campos: [string, string][];
  /** The stage's short task list with each task done / now / later, from the track status (see `tarefas.ts`). */
  tarefas: TarefaVista[];
  /** What the stage is waiting for (the server's own words). */
  falta: string | null;
}
export interface RodadaVista {
  n: number;
  lado: string;
  /** `null` = the server does not show this value (a corretor sees "previsão" only). */
  valor: number | null;
  quando: string;
  resposta: RespostaRodada;
  quem: string | null;
  validade: string | null;
  /** The financing bank of this round (`null` = cash, or the server does not show it). */
  banco: string | null;
}
export interface Fim { frase: string; rotuloMotivo: string | null; motivo: string | null }

export interface Caso {
  id: string;
  /** `true` = the staff view (ficha); `false` = the corretor's didactic view. */
  staff: boolean;
  titulo: string;
  /** `null` = a sale registered without a property (a partner sale): the page offers to attach it. */
  codigo: string | null;
  comprador: string | null;
  corretor: string | null;
  valor: number | null;
  /** "Financiado" / "À vista" / null. */
  pagamento: string | null;
  fase: Fase | null;
  /** The words of the status pill. */
  situacao: string;
  /** The code the whole module colours by (see `status.tsx`). */
  statusCodigo: string;
  /** `etapa_principal.trilha` of the sale (staff view): addresses "Definir prazo". */
  trilha?: string | null;
  fechado: boolean;
  fim: Fim | null;
  agora: Agora | null | undefined;
  /** One line that says why the next step is that one (server words). */
  porque: string | null;
  passos: Passo[];
  etapas: EtapaVista[];
  rodadas: RodadaVista[];
  validade: string | null;
  naoVistos: number;
  valorTabela: number | null;
  composicaoInicial: Composicao | null;
  /** Sinal, Entrada, FGTS and the financing balance of the agreed (else the latest) proposal, as `[label, text]`; empty when the server does not carry it. */
  valoresDoPagamento: [string, string][];
  /** The clerk of a cash sale as the server says it (`null` = none chosen); `podeEscrevente` = this person may set it on this sale. */
  corretorParceiro?: string | null;
  escrevente?: { codigo: string; rotulo: string; nome: string | null } | null;
  podeEscrevente?: boolean;
  podeVincularImovel?: boolean;
  /** The owner's archiving: what the server says (`pode.arquivar` / `pode.desarquivar`), never inferred from the role. */
  arquivado?: boolean;
  podeArquivar?: boolean;
  podeDesarquivar?: boolean;
  /** Staff: the property's ad action still owed (server `anuncio`). */
  anuncio?: AnuncioPendente | null;
  /** The financing bank ("Agente financeiro") of the latest proposal; `null` for a cash sale or when the server does not carry it. */
  banco: string | null;
  /** The stage the case is in now (opens first in "Etapas"). */
  etapaAtual: string | null;
  /** Other proposals on the same property that accepting this one would dismiss (server `concorrentes`; 0 when unknown). */
  concorrentes: number;
  /** The next action of the stage (or of the proposal phase) as the staff ficha carries it: the date, and the person's own wording when `livre`. */
  proximaAcao?: { texto: string; prazo: string | null; livre: boolean } | null;
}

/** Why a case that is no longer running ended, in words. The server's `desfecho` wins; the state is the fallback for older servers. */
const FIM_POR_ESTADO: Record<string, { frase: string; motivo: string | null }> = {
  recusada: { frase: "A proposta foi recusada.", motivo: "Motivo da recusa" },
  desistida: { frase: "O comprador desistiu da proposta.", motivo: "Motivo da desistência" },
  preterida: { frase: "Outra proposta foi aceita para este imóvel.", motivo: null },
  cancelado: { frase: "A venda foi cancelada.", motivo: "Motivo do cancelamento" },
  encerrado: { frase: "A venda foi concluída.", motivo: null },
};
export function comoTerminou(f: Pick<ProcessoFicha, "fase" | "estado" | "agora" | "cancelamento" | "desfecho">): Fim | null {
  if (f.fase !== "encerrado" && f.fase !== "cancelado") return null;
  if (f.desfecho) return { frase: f.desfecho.frase, rotuloMotivo: f.desfecho.motivo_rotulo, motivo: f.desfecho.motivo };
  const dessaVez = FIM_POR_ESTADO[f.estado ?? ""] ?? FIM_POR_ESTADO[f.fase]!;
  return {
    frase: f.agora?.frase || dessaVez.frase,
    rotuloMotivo: dessaVez.motivo ?? (f.fase === "cancelado" && !f.estado ? "Motivo do cancelamento" : null),
    motivo: f.cancelamento?.motivo ?? null,
  };
}

/** A stage field in words: the label and the wire type come from `GET /catalogo` (`trilhas[].campos`); nothing is guessed from the key. */
export function campoEmPalavras(def: CampoCatalogo, v: unknown, fDataHora: (s: string) => string): string | null {
  if (v === null || v === undefined || v === "") return null;
  switch (def.tipo) {
    case "booleano": return v ? "Sim" : "Não";
    case "valor": return typeof v === "number" ? brl(v) : null;
    case "data": return fData(String(v));
    case "instante": return fDataHora(String(v));
    case "enum": return def.opcoes?.find((o) => o.valor === v)?.rotulo ?? null;
    default: return String(v);
  }
}

const FASE_TEXTO: Record<string, string> = { proposta: "Proposta", em_andamento: "Em venda", encerrado: "Encerrado", cancelado: "Cancelado" };

type ComBanco = { saldo?: { via?: string }; banco?: string | null; banco_texto?: string | null };
/** The financing bank of a composition in words; `null` for cash (nothing is shown) or when the server does not carry it. */
function bancoDe(c: ComBanco | null | undefined, catalogo: Catalogo | undefined, jaFinanciado = false): string | null {
  if (!c) return null;
  const financiado = jaFinanciado || c.saldo?.via === "financiamento_bancario";
  return financiado ? nomeDoBanco(c.banco, c.banco_texto, catalogo?.bancos) : null;
}
/** The corretor's view: the agreed terms once accepted (`valores`), before that the latest round that shows a bank. */
function bancoDoStatus(status: ProcessoStatus, catalogo: Catalogo | undefined): string | null {
  const v = status.valores;
  const aceito = v ? bancoDe({ banco: v.banco ?? v.composicao?.banco, banco_texto: v.banco_texto ?? v.composicao?.banco_texto, saldo: v.composicao?.saldo }, catalogo, v.banco != null) : null;
  if (aceito) return aceito;
  const ultima = [...(status.propostas ?? [])].sort((a, b) => b.rodada_n - a.rodada_n)[0];
  return ultima ? bancoDe({ banco: ultima.banco ?? ultima.composicao?.banco, banco_texto: ultima.banco_texto ?? ultima.composicao?.banco_texto, saldo: ultima.composicao?.saldo }, catalogo, ultima.banco != null) : null;
}

/** The next action that "Próxima data" / "Próximo passo" read: the proposal phase's own, else the one of the main stage. */
function proximaAcaoDe(f: ProcessoFicha): Caso["proximaAcao"] {
  const pa = f.fase === "proposta" ? f.proposta?.proxima_acao : f.trilhas?.[f.etapa_principal?.trilha ?? ""]?.proxima_acao;
  return pa ? { texto: pa.texto, prazo: pa.prazo ?? null, livre: !!pa.livre } : null;
}

export function montarCaso(ficha: ProcessoFicha | undefined, status: ProcessoStatus | undefined, catalogo: Catalogo | undefined, fDataHora: (s: string) => string): Caso | null {
  if (ficha) {
    const fim = comoTerminou(ficha);
    const etapas: EtapaVista[] = (ficha.regua ?? []).map((e) => {
      const t = ficha.trilhas?.[e.trilha];
      const defs = catalogo?.trilhas.find((x) => x.chave === e.trilha)?.campos ?? [];
      const tarefas = tarefasDaEtapa(e.trilha, e.estado, e.subetapa?.codigo);
      return {
        trilha: e.trilha, rotulo: e.rotulo, estado: e.estado, situacao: e.subetapa?.rotulo ?? null, explicacao: null, tarefas,
        campos: defs.map((d) => [d.rotulo, campoEmPalavras(d, t?.campos?.[d.chave], fDataHora)] as const).filter((x): x is [string, string] => !!x[1]),
        falta: t?.bloqueios?.length ? t.bloqueios.flatMap((b) => b.faltando).join(" ") : null,
      };
    });
    const ultima = ficha.proposta?.ultima ?? null;
    return {
      id: ficha.processo_id, staff: true, titulo: ficha.imovel.titulo, codigo: ficha.imovel.codigo, comprador: ficha.comprador.nome,
      corretor: ficha.corretor.nome, valor: ficha.valor_proposto_centavos,
      pagamento: ficha.modalidade ? (ficha.modalidade === "financiado" ? "Financiado" : "À vista") : null,
      fase: ficha.fase, trilha: ficha.etapa_principal?.trilha ?? null,
      situacao: ficha.status?.rotulo ?? (fim ? (ficha.desfecho?.rotulo ?? FASE_TEXTO[ficha.fase] ?? "—") : (FASE_TEXTO[ficha.fase] ?? "—")),
      statusCodigo: ficha.status?.codigo ?? (ficha.desfecho ? ({ cancelado: "cancelada", encerrado: "concluida" } as Record<string, string>)[ficha.desfecho.codigo] ?? ficha.desfecho.codigo : codigoDe({ fase: ficha.fase, estado: ficha.estado, trilha: ficha.etapa_principal?.trilha })),
      fechado: !!fim, fim, agora: ficha.agora,
      porque: fim ? null : ficha.etapa_principal?.subetapa?.rotulo ? `${ficha.etapa_principal.rotulo}: ${ficha.etapa_principal.subetapa.rotulo}.` : ficha.etapa_principal?.rotulo ? `${ficha.etapa_principal.rotulo}.` : null,
      passos: ficha.passos_possiveis ?? [], etapas,
      rodadas: (ficha.proposta?.rodadas ?? []).map((r) => ({ n: r.rodada_n, lado: r.lado, valor: r.composicao.valor_proposto_centavos, quando: r.criado_em, resposta: r.resposta, quem: r.criado_por?.nome ?? null, validade: r.validade ?? null, banco: bancoDe(r.composicao, catalogo) })),
      validade: ficha.proposta?.validade ?? ultima?.validade ?? null,
      naoVistos: ficha.nao_vistos, valorTabela: ficha.imovel.valor_tabela_centavos, composicaoInicial: ultima?.composicao ?? null,
      valoresDoPagamento: (ficha.proposta?.composicao_aceita ?? ultima?.composicao) ? linhasDoPagamento((ficha.proposta?.composicao_aceita ?? ultima?.composicao)!, catalogo).map((l) => [l.rotulo, l.quando ? `${l.valor} · ${l.quando}` : l.valor] as [string, string]) : [],
      banco: bancoDe(ficha.proposta?.composicao_aceita ?? ultima?.composicao, catalogo),
      etapaAtual: ficha.regua?.find((e) => e.estado === "em_andamento")?.trilha ?? null,
      concorrentes: ficha.concorrentes?.length ?? 0,
      proximaAcao: proximaAcaoDe(ficha),
      corretorParceiro: ficha.corretor_parceiro ?? null, escrevente: ficha.escrevente ?? null, podeEscrevente: !!ficha.pode?.definir_escrevente, podeVincularImovel: !!ficha.pode?.vincular_imovel,
      arquivado: !!ficha.arquivado, podeArquivar: !!ficha.pode?.arquivar, podeDesarquivar: !!ficha.pode?.desarquivar,
      anuncio: ficha.anuncio ?? null,
    };
  }
  if (status) {
    const estado = (e: string): EtapaVista["estado"] => (e === "concluida" ? "concluida" : e === "em_andamento" ? "em_andamento" : "nao_iniciada");
    return {
      id: status.processo_id, staff: false, titulo: status.imovel.titulo, codigo: status.imovel.codigo, comprador: null, corretor: null, valor: null, pagamento: null,
      fase: null, situacao: status.status?.rotulo ?? status.etapa_didatica.rotulo, statusCodigo: status.status?.codigo ?? codigoDe({ trilha: status.passos.find((p) => p.estado === "em_andamento")?.trilha }), fechado: false, fim: null, agora: status.agora,
      porque: status.etapa_didatica.explicacao || null,
      passos: status.passos_possiveis ?? [],
      etapas: status.passos.map((p) => ({ trilha: p.trilha, rotulo: p.rotulo_leigo, estado: estado(p.estado), situacao: p.subetapa_didatica, explicacao: p.explicacao || null, campos: [], tarefas: [], falta: null })),
      rodadas: (status.propostas ?? []).map((r) => ({ n: r.rodada_n, lado: r.lado, valor: r.valor_centavos, quando: r.criado_em, resposta: r.resposta, quem: null, validade: null, banco: bancoDe({ banco: r.banco ?? r.composicao?.banco, banco_texto: r.banco_texto ?? r.composicao?.banco_texto, saldo: r.composicao?.saldo }, catalogo, r.banco != null) })),
      validade: null, naoVistos: status.nao_vistos, valorTabela: null, composicaoInicial: null, valoresDoPagamento: [], banco: bancoDoStatus(status, catalogo),
      etapaAtual: status.passos.find((p) => p.estado === "em_andamento")?.trilha ?? null, concorrentes: 0,
    };
  }
  return null;
}

// ---- where each step lives ---------------------------------------------------------------------------------------
/** Answers that stay in "Mais ações" even on the Negociação tab: the row there is accept / counter / refuse only. */
const FORA_DA_LINHA = new Set(["proposta_expirada", "proposta_desistida"]);

/**
 * Whose turn it is: the party that did NOT make the last offer. When both counters are offered, only that side's is the "Fazer
 * contraproposta" button; the other one stays in "Mais ações".
 */
export function contraForaDaVez(caso: Caso, passos: Passo[]): string | null {
  const contras = passos.filter((p) => p.comando.startsWith("contraproposta_"));
  if (contras.length < 2 || caso.rodadas.length === 0) return null;
  const ultima = caso.rodadas.reduce((a, b) => (b.n > a.n ? b : a));
  const fora = ultima.lado === "comprador" ? "contraproposta_do_comprador_registrada" : ultima.lado === "vendedor" ? "contraproposta_do_vendedor_registrada" : null;
  return fora && contras.some((p) => p.comando === fora) ? fora : null;
}
/** A step of the negotiation (offers, counters, refusal) lives in the "Negociação" tab. */
export const ehNegociacao = (p: Passo): boolean => !p.trilha && (p.comando.startsWith("proposta_") || p.comando.startsWith("contraproposta_"));

/** A step the big button turns into "Enviar contrato" (blocked only for the missing file): it IS an action, so it may stay main. */
const PEDE_ARQUIVO = (p: Passo) => !!p.bloqueado && (p.comando === "minuta_enviada_para_aprovacao" || p.comando === "minuta_aprovada");

/**
 * The main button is the server's `principal` step (at most one; else the first that is not dangerous). If that one is blocked, the first
 * step that is NOT blocked takes the button and `faltando` says what the blocked one is waiting for (never a button with no action and
 * no reason). A blocked contract step stays main only when the missing thing is its file: its button then reads "Enviar contrato".
 */
export function separar(passos: Passo[]): { principal: Passo | null; outros: Passo[]; faltando: string | null } {
  const sugerido = passos.find((p) => p.tipo === "principal") ?? passos.find((p) => p.tipo !== "perigo") ?? passos[0] ?? null;
  let principal = sugerido;
  let faltando: string | null = null;
  if (sugerido?.bloqueado && !PEDE_ARQUIVO(sugerido)) {
    faltando = `${sugerido.rotulo}: ${sugerido.bloqueado}`;
    principal = passos.find((p) => !p.bloqueado && p.tipo !== "perigo") ?? passos.find((p) => !p.bloqueado) ?? null;
  }
  return { principal, outros: passos.filter((p) => p !== principal), faltando };
}

export type AbaCaso = "resumo" | "negociacao" | "etapas" | "documentos" | "atividade" | "financeiro";

/**
 * Splits the server's steps between the big button, the quiet "Mais ações" menu and the surface of the tab that is open:
 *  - the tab's own surface shows its steps (negotiation steps in "Negociação", the selected stage's in "Etapas");
 *  - the big button is the main step unless the tab already shows it;
 *  - EVERYTHING else is in the menu, on every tab. So no step is ever out of reach.
 */
export function distribuir(caso: Caso, aba: AbaCaso, etapaSelecionada: string | null) {
  const { principal, outros, faltando } = separar(caso.passos);
  // Resumo: the main step, and while a proposal is open its answers (accept / counter); Negociação: all the answers, "Recusar" too.
  const foraDaVez = contraForaDaVez(caso, caso.passos);
  const naAba = (p: Passo) => (aba === "resumo" ? p === principal || (ehNegociacao(p) && p.tipo !== "perigo" && !FORA_DA_LINHA.has(p.comando) && p.comando !== foraDaVez) : aba === "negociacao" ? ehNegociacao(p) && !FORA_DA_LINHA.has(p.comando) && p.comando !== foraDaVez : aba === "etapas" ? !!p.trilha && p.trilha === etapaSelecionada : false);
  const doTab = caso.passos.filter(naAba);
  const principalNoCabecalho = principal && !naAba(principal) ? principal : null;
  const ordem = (p: Passo) => (p.tipo === "perigo" ? 2 : p.tipo === "principal" ? 0 : 1);
  const menu = outros.filter((p) => !naAba(p)).sort((a, b) => ordem(a) - ordem(b));
  return { principal: principalNoCabecalho, principalGeral: principal, menu, doTab, faltando };
}
