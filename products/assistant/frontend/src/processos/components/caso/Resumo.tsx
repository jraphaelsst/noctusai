/**
 * "Resumo": what to do next, in a sentence, and who has it. On the left the next step (a card tinted in the module's blue, or green
 * when the sale is done) and the last three things that happened; on the right the facts of the deal. One column on a phone.
 */

import { DetailColumns, FactsBox, NextStepCard, WorkBox } from "@noctusai/lib/components";

import { fData } from "../../format";
import { useHistorico } from "../../hooks";
import { Av, Prazo } from "../pv";
import { DefinirResponsavel } from "../DefinirResponsavel";
import { DefinirEscrevente } from "../Escrevente";
import { VincularImovel } from "../VincularImovel";
import { useIconesDoPasso } from "./IconesDoPasso";
import type { LinhaTempoPublica, Passo } from "../../types";
import { Respostas } from "./Negociacao";
import type { PassoCtx } from "./Cabecalho";
import type { Caso } from "./modelo";

const reais = (c: number) => new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(c / 100);
const dia = (iso: string) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? "—" : new Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo", day: "2-digit", month: "2-digit" }).format(d); };


function Ultimas({ caso, linhaPublica }: { caso: Caso; linhaPublica: LinhaTempoPublica[] }) {
  const historico = useHistorico(caso.id, caso.staff);
  const itens = caso.staff
    ? (historico.data ?? []).slice(0, 3).map((h) => ({ k: h.seq, quando: h.quando, quem: "sistema" in h.ator ? "Sistema" : h.ator.nome, texto: h.titulo }))
    : linhaPublica.slice(0, 3).map((l) => ({ k: l.seq, quando: l.quando, quem: l.quem.nome, texto: l.texto_publico }));
  if (!itens.length) return null;
  return (
    <WorkBox aria-labelledby="ult-h">
      <h2 id="ult-h" className="mb-3 text-lg font-semibold">Últimas novidades</h2>
      <ul>
        {itens.map((i) => (
          <li key={i.k} className="border-b border-border py-3 last:border-0">
            <b className="block font-semibold">{i.texto}</b>
            <div className="text-sm text-muted-foreground">{dia(i.quando)}, {i.quem}</div>
          </li>
        ))}
      </ul>
    </WorkBox>
  );
}

export function Resumo({ caso, faltando, linhaPublica, passos, ctx }: { caso: Caso; faltando: string | null; linhaPublica: LinhaTempoPublica[]; passos: Passo[]; ctx: PassoCtx }) {
  const agora = caso.agora;
  const concluida = caso.statusCodigo === "concluida";
  const quem = agora?.com_quem;
  const faltaPrazo = caso.staff && !caso.fechado && !!agora;
  const icones = useIconesDoPasso(caso, ctx.onFeito);
  const fatos: [string, React.ReactNode][] = [
    ["Comprador", caso.comprador],
    ["Valor", caso.valor != null ? reais(caso.valor) : null],
    ["Valor anunciado", caso.valorTabela != null ? reais(caso.valorTabela) : null],
    ["Pagamento", caso.pagamento],
    ["Banco (agente financeiro)", caso.banco],
    ...(caso.escrevente ? ([["Escrevente", caso.escrevente.nome ?? caso.escrevente.rotulo]] as [string, React.ReactNode][]) : []),
    ["Corretor parceiro", caso.corretorParceiro ?? null],
    ...caso.valoresDoPagamento,
    ["Responsável", quem?.nome ?? null],
    ...icones.fatos,
    ["Corretor", caso.corretor],
    ["Código", caso.codigo ?? "Sem imóvel vinculado"],
    ...(caso.validade && !caso.fechado && caso.fase === "proposta" ? ([["A proposta vale até", fData(caso.validade)]] as [string, React.ReactNode][]) : []),
  ];
  return (
    <DetailColumns data-testid="agora">
      <div className="grid gap-6">
        <NextStepCard id="prox-h" tint={concluida ? "#16874b" : "hsl(var(--primary))"} eyebrow={caso.fechado ? "Situação" : "Próximo passo"} title={caso.fim?.frase ?? agora?.frase ?? "Nada para fazer por enquanto."}>
          {caso.fim?.rotuloMotivo && caso.fim.motivo ? <p className="mb-3.5"><strong className="font-semibold">{caso.fim.rotuloMotivo}:</strong> {caso.fim.motivo}</p> : null}
          {agora ? (
            <div className="ws-person flex-wrap">
              {quem ? <><Av id={quem.user_id} nome={quem.nome} /><b>Com {quem.nome}</b></> : null}
              <span className="whitespace-nowrap text-[15px]"><Prazo prazo={agora.prazo} encerrado={caso.fechado} /></span>
            </div>
          ) : null}
          {faltando && !caso.fechado ? <p className="mt-3.5 rounded-xl bg-background/80 px-3 py-2"><strong className="font-semibold">Ainda não dá para continuar:</strong> {faltando}</p> : null}
          {passos.length || faltaPrazo ? (
            <div className="mt-5 flex flex-wrap items-start gap-x-2.5 gap-y-2.5 max-[600px]:flex-col max-[600px]:items-stretch">
              {passos.length ? <Respostas passos={passos} caso={caso} ctx={ctx} /> : null}
              {faltaPrazo ? <DefinirResponsavel processoId={caso.id} trilha={caso.fase === "proposta" ? "proposta" : (caso.trilha ?? "proposta")} responsavelId={quem?.user_id} responsavel={quem?.nome} prazoAtual={agora?.prazo} onFeito={ctx.onFeito} /> : null}
            </div>
          ) : null}
        </NextStepCard>
        {caso.podeEscrevente && ctx.catalogo ? (
          <div data-testid="escrevente-da-venda"><DefinirEscrevente processoId={caso.id} catalogo={ctx.catalogo} atual={caso.escrevente ?? null} onFeito={ctx.onFeito} /></div>
        ) : null}
        {caso.podeVincularImovel ? (
          <div data-testid="vincular-imovel-da-venda"><VincularImovel processoId={caso.id} onFeito={ctx.onFeito} /></div>
        ) : null}
        <Ultimas caso={caso} linhaPublica={linhaPublica} />
      </div>
      <FactsBox id="det-h" title="Detalhes" facts={fatos} />
      {icones.gavetas}
    </DetailColumns>
  );
}
