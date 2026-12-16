/**
 * One report on its page: the closing in plain words, the bars by canal / corretor / atendente, what became of the leads, the sales, what is
 * missing in the records, and what happened with the delivery. Every number is the report's own, frozen when it was made; nothing is computed here
 * beyond a bar's length.
 */
import { useState, type ReactNode } from "react";
import { Download } from "lucide-react";
import { Link } from "react-router-dom";
import { BackLink, BarRow, BarsBox, DetailTitle, FactsBox, ToneDot, WorkBox } from "@noctusai/lib/components";
import { saveBlob } from "@noctusai/lib/utils";

import { falhaDoUsuario } from "@/processos/errors";
import { Alerta, Btn, Meta } from "@/processos/components/ui";
import { brl, fData, fDataHora, plural, reais } from "@/processos/format";
import { baixarRelatorio, useOpcoes } from "../hooks";
import { PLANOS, TEMPERATURAS, TRANSACOES, comparar, eventoEmPalavras, filtrosEmPalavras, periodoEmPalavras, tituloDoRelatorio } from "../palavras";
import type { EventoRelatorio, Formato, GrupoFunil, GrupoLeads, Relatorio } from "../types";

const NOME_FORMATO: Record<Formato, string> = { xlsx: "Excel", pdf: "PDF" };

function Baixar({ r }: { r: Relatorio }) {
  const [baixando, setBaixando] = useState<Formato | null>(null);
  const [falha, setFalha] = useState<string | null>(null);
  const baixar = async (f: Formato) => {
    setBaixando(f); setFalha(null);
    try { saveBlob(await baixarRelatorio(r.id, f), `leads-${r.periodo_inicio}-a-${r.periodo_fim}.${f}`); }
    catch (e) { setFalha(falhaDoUsuario(e)?.mensagem ?? "Não consegui baixar o arquivo. Tente de novo."); }
    finally { setBaixando(null); }
  };
  return (
    <div className="grid justify-items-end gap-2 max-sm:justify-items-stretch">
      <div className="flex flex-wrap gap-2.5">
        {(["xlsx", "pdf"] as const).map((f) => (
          <Btn key={f} type="button" variant="outline" busy={baixando === f} disabled={baixando !== null} onClick={() => void baixar(f)}>
            {baixando === f ? null : <Download className="mr-2 h-5 w-5" aria-hidden="true" />}Baixar {NOME_FORMATO[f]}
          </Btn>
        ))}
      </div>
      {falha ? <Alerta>{falha}</Alerta> : null}
    </div>
  );
}

function Barras({ titulo, linhas, cor, vazio = "Nenhum lead neste período." }: { titulo: string; linhas: { chave: string; rotulo: string; n: number }[]; cor: string | ((chave: string) => string); vazio?: string }) {
  const cheias = linhas.filter((l) => l.n > 0);
  const maior = Math.max(1, ...cheias.map((l) => l.n));
  return (
    <BarsBox title={titulo}>
      {cheias.length ? cheias.map((l) => <BarRow key={l.chave} label={l.rotulo} n={l.n} max={maior} color={typeof cor === "string" ? cor : cor(l.chave)} />) : <Meta>{vazio}</Meta>}
    </BarsBox>
  );
}
const deGrupo = (g: GrupoLeads[]) => g.map((x) => ({ chave: x.id ?? "sem", rotulo: x.label, n: x.total }));
const doMapa = (m: Record<string, number>, nomes: Record<string, string>) => [...Object.keys(nomes), "sem_informacao"].map((k) => ({ chave: k, rotulo: nomes[k] ?? "Não informado", n: m[k] ?? 0 }));

function Tabela({ titulo, colunas, linhas, vazio, id }: { titulo: string; colunas: string[]; linhas: { chave: string; celulas: ReactNode[] }[]; vazio: string; id: string }) {
  return (
    <WorkBox aria-labelledby={id}>
      <h2 id={id} className="mb-3 text-lg font-semibold">{titulo}</h2>
      {linhas.length ? (
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="text-sm text-muted-foreground"><tr>{colunas.map((c, i) => <th key={c} scope="col" className={`py-1 pr-3 font-normal last:pr-0 ${i ? "text-right" : ""}`}>{c}</th>)}</tr></thead>
            <tbody>
              {linhas.map((l) => (
                <tr key={l.chave} className="border-t border-border">
                  {l.celulas.map((c, i) => i ? <td key={i} className="py-2 pr-3 text-right tabular-nums last:pr-0">{c}</td> : <th key={i} scope="row" className="py-2 pr-3 font-semibold">{c}</th>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <Meta>{vazio}</Meta>}
    </WorkBox>
  );
}
const COLUNAS_CAMINHO = ["Leads", "Visitas", "Propostas", "Vendas"];
const caminho = (g: GrupoFunil[]) => g.map((x) => ({ chave: x.id ?? "sem", celulas: [x.label, x.leads, x.visitas, x.propostas, x.vendas] }));

function Historico({ eventos }: { eventos: EventoRelatorio[] }) {
  const entregas = eventos.filter((e) => e.event_type !== "relatorio_gerado");
  return (
    <WorkBox aria-labelledby="rel-entrega">
      <h2 id="rel-entrega" className="mb-3 text-lg font-semibold">Envio deste relatório</h2>
      <ul className="grid gap-3" data-testid="historico-entrega">
        {eventos.map((e) => {
          const { texto, tom } = eventoEmPalavras(e);
          return (
            <li key={e.id} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-b border-border pb-3 last:border-0 last:pb-0">
              {/* a long sentence wraps inside the box instead of widening the page */}
              <div className="min-w-0 [&>span]:whitespace-normal"><ToneDot tone={tom}>{texto}</ToneDot></div>
              <span className="text-sm text-muted-foreground">{fDataHora(e.occurred_at)}{e.data?.implantacao && e.canal === "whatsapp" ? " · só para o grupo de implantação" : ""}</span>
            </li>
          );
        })}
      </ul>
      {entregas.length ? null : <Meta className="mt-3">Este relatório não foi enviado a ninguém. Para mostrar a alguém, baixe o arquivo.</Meta>}
    </WorkBox>
  );
}

export function RelatorioAberto({ r }: { r: Relatorio }) {
  const opcoes = useOpcoes();
  const { leads, funil, vendas, qualidade, campanhas, comparativos } = r.payload;
  const filtros = filtrosEmPalavras(r.filtros, opcoes.data);
  const linhasDoPeriodo = `/leads/planilha?visao=livre&de=${r.periodo_inicio}&ate=${r.periodo_fim}`;
  const faltas = [
    qualidade.sem_canal ? `${plural(qualidade.sem_canal, "lead está", "leads estão")} sem canal` : "",
    qualidade.sem_atendente ? `${plural(qualidade.sem_atendente, "lead está", "leads estão")} sem atendente` : "",
    qualidade.sem_corretor ? `${plural(qualidade.sem_corretor, "lead está", "leads estão")} sem corretor` : "",
    qualidade.vendas_sem_canal ? `${plural(qualidade.vendas_sem_canal, "venda está", "vendas estão")} sem canal` : "",
  ].filter(Boolean);
  const tempo = vendas.dias_ate_venda;
  return (
    <div className="ws-fade grid grid-cols-1 gap-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <BackLink to="/leads/relatorios">← Todos os relatórios</BackLink>
          <DetailTitle title={tituloDoRelatorio(r)} subtitle={`${periodoEmPalavras(r.periodo_inicio, r.periodo_fim)} · ${r.origem === "agendado" ? "feito sozinho" : "pedido por alguém da equipe"} em ${fDataHora(r.gerado_em)}`} />
          {filtros ? <p className="mt-1.5" data-testid="relatorio-filtros"><b>Só uma parte dos leads.</b> {filtros}</p> : null}
        </div>
        <Baixar r={r} />
      </div>

      <div className="grid items-start gap-6 [grid-template-columns:minmax(0,1.7fr)_minmax(0,1fr)] max-[860px]:grid-cols-1">
        <div className="grid min-w-0 grid-cols-1 gap-6">
          <FactsBox id="rel-resumo" title="Resumo" facts={[
            ["Leads que chegaram", <Link key="l" to={linhasDoPeriodo} className="ws-link">{leads.total}</Link>],
            [`No período anterior (${periodoEmPalavras(comparativos.anterior.de, comparativos.anterior.ate)})`, comparar(leads.total, leads.anterior, leads.var_anterior_pct)],
            [`Um ano antes (${periodoEmPalavras(comparativos.ano_anterior.de, comparativos.ano_anterior.ate)})`, comparar(leads.total, leads.ano_anterior, leads.var_ano_pct)],
            ["Clientes novos e retornos", `${plural(leads.novos, "novo", "novos")}, ${plural(leads.retornos, "retorno", "retornos")}${leads.sem_tipo ? `, ${leads.sem_tipo} sem informação` : ""}`],
            ["Desses leads, fizeram visita", String(funil.total.visitas)],
            ["Desses leads, fizeram proposta", String(funil.total.propostas)],
            ["Vendas fechadas no período", String(vendas.vendas)],
            ["Valor vendido", reais(vendas.valor_centavos)],
            ["Do primeiro contato até a venda", tempo.n && tempo.media !== null ? `${plural(Math.round(tempo.media), "dia", "dias")} em média` : null],
          ]} />
          <Barras titulo="De onde vieram (canal)" linhas={deGrupo(leads.por_canal)} cor="#2251d1" />
          <Barras titulo="Por corretor" linhas={deGrupo(leads.por_corretor)} cor="#0f766e" />
          <Barras titulo="Por atendente" linhas={deGrupo(leads.por_atendente)} cor="#7c3aed" />
          <Tabela id="rel-caminho-canal" titulo="O que aconteceu com os leads, por canal" colunas={["Canal", ...COLUNAS_CAMINHO]} linhas={caminho(funil.por_canal)} vazio="Nenhum lead neste período." />
          <Tabela id="rel-caminho-corretor" titulo="O que aconteceu com os leads, por corretor" colunas={["Corretor", ...COLUNAS_CAMINHO]} linhas={caminho(funil.por_corretor)} vazio="Nenhum lead neste período." />
          <Tabela id="rel-vendas" titulo="Vendas do período" colunas={["Imóvel", "Dia", "Canal", "Corretor", "Valor"]} vazio="Nenhuma venda fechada neste período."
            linhas={vendas.lista.map((v, i) => ({ chave: `${v.imovel_codigo}-${i}`, celulas: [v.imovel_codigo || "Sem código", fData(v.encerrado_em), v.canal || "—", v.corretor || "—", brl(v.valor_centavos)] }))} />
          {vendas.lista_truncada ? <Meta>Aqui aparecem as primeiras vendas. As somas acima contam todas.</Meta> : null}
        </div>
        <div className="grid min-w-0 grid-cols-1 gap-6">
          <Historico eventos={r.eventos ?? []} />
          <Barras titulo="Temperatura" linhas={doMapa(leads.temperatura, Object.fromEntries(Object.entries(TEMPERATURAS).map(([k, t]) => [k, t.rotulo])))} cor={(k) => TEMPERATURAS[k as keyof typeof TEMPERATURAS]?.cor ?? "#8b93a1"} />
          <Barras titulo="Negócio" linhas={doMapa(leads.transacao, TRANSACOES)} cor="#2251d1" />
          <Barras titulo="Tipo do anúncio" linhas={doMapa(leads.plano, PLANOS)} cor="#b45309" />
          <Barras titulo="Imóveis mais procurados" linhas={leads.top_imoveis.map((i) => ({ chave: i.codigo, rotulo: i.codigo, n: i.total }))} cor="#0f766e" vazio="Nenhum imóvel informado." />
          <WorkBox aria-labelledby="rel-campanhas">
            <h2 id="rel-campanhas" className="mb-3 text-lg font-semibold">Gasto com anúncios</h2>
            {campanhas.disponivel ? (
              <ul className="grid gap-2">{campanhas.por_canal.map((c) => <li key={c.label}><b>{c.label}</b>: {brl(c.investimento_centavos)} em {plural(c.leads, "lead", "leads")}{c.cpl_centavos !== null ? `, ${brl(c.cpl_centavos)} por lead` : ""}</li>)}</ul>
            ) : <Meta>O gasto deste período ainda não foi lançado, por isso não dá para dizer quanto custou cada lead.</Meta>}
          </WorkBox>
          {faltas.length ? (
            <WorkBox aria-labelledby="rel-faltas">
              <h2 id="rel-faltas" className="mb-3 text-lg font-semibold">O que falta preencher</h2>
              <ul className="list-disc space-y-1 pl-5">{faltas.map((f) => <li key={f}>{f}</li>)}</ul>
              <Link to={linhasDoPeriodo} className="ws-link mt-3 inline-flex min-h-11 items-center font-semibold">Abrir esses dias na planilha</Link>
            </WorkBox>
          ) : null}
        </div>
      </div>
    </div>
  );
}
