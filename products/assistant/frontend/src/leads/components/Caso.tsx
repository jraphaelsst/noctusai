/**
 * The pieces of ONE lead's page, all from the work-screen kit: the header (way back, client, situation, "Mais opções", the four-step
 * bar), the "Resumo" (the next-step card beside a small facts box), "Cliente" (who and what they look for) and "Histórico". Nothing here
 * is a new look: it is the same record page as a sale.
 */
import { useEffect, useRef, useState } from "react";
import { CalendarDays, MoreHorizontal, Pencil } from "lucide-react";
import { BackLink, DetailColumns, DetailTitle, FactsBox, StageBar, WORK_SECONDARY_TRIGGER, WorkBox } from "@noctusai/lib/components";

import { Btn, Meta, cx } from "@/processos/components/ui";
import { fData, fDataHora, plural } from "@/processos/format";
import type { Acao, CasoLead, ConfiguracaoLead } from "../types";
import { fTelefone } from "../datas";
import { comoChegou, podeIcone } from "../ficha";
import { PASSOS, PilulaSituacao, infoDe } from "../status";
import { perguntaDe } from "./ProximoPasso";

/** What "Mais opções" may hold: only what the card of the situation does NOT already ask (the answers live on the card). */
const MENU_ROTULO: Record<string, string> = { designar: "Trocar o corretor", tentar_depois: "Mudar a data", encerrar: "Encerrar", anotar: "Anotar", reabrir: "Reabrir" };

export function itensDoMenu(c: CasoLead): { comando: string; rotulo: string }[] {
  // The card with its answers revealed ("Já tenho notícia" included): the menu never repeats any of them, and never reveals them early.
  const doCartao = new Set(perguntaDe(c, true).respostas.map((r) => (r.tipo === "proposta" ? "registrar_proposta" : r.comando)));
  const itens = c.acoes
    .filter((a: Acao) => a.comando in MENU_ROTULO && !doCartao.has(a.comando) && !(a.comando === "designar" && c.situacao === "novo"))
    .map((a) => ({ comando: a.comando, rotulo: MENU_ROTULO[a.comando]! }));
  // A lead that already became a proposal may need another one: the card offers none.
  if (c.situacao === "proposta" && c.acoes.some((a) => a.comando === "registrar_proposta")) itens.push({ comando: "registrar_proposta", rotulo: "Fazer outra proposta" });
  return itens;
}

function MaisOpcoes({ itens, aoEscolher }: { itens: { comando: string; rotulo: string }[]; aoEscolher: (comando: string) => void }) {
  const [aberto, setAberto] = useState(false);
  const raiz = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: MouseEvent) => { if (!raiz.current?.contains(e.target as Node)) setAberto(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setAberto(false); };
    document.addEventListener("mousedown", fora);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", fora); document.removeEventListener("keydown", esc); };
  }, [aberto]);
  if (!itens.length) return null;
  return (
    <div ref={raiz} className="relative">
      <button type="button" aria-expanded={aberto} aria-haspopup="true" aria-controls="mais-opcoes" onClick={() => setAberto((x) => !x)} className={WORK_SECONDARY_TRIGGER}>
        <MoreHorizontal className="h-4 w-4" aria-hidden="true" />Mais opções
      </button>
      <div id="mais-opcoes" hidden={!aberto} className="ws-shadow absolute right-0 z-30 mt-2 w-72 max-w-[calc(100vw-2rem)] space-y-0.5 rounded-xl border border-border bg-popover p-1.5 text-popover-foreground">
        {itens.map((i) => (
          <button key={i.comando} type="button" onClick={() => { setAberto(false); aoEscolher(i.comando); }}
            className="flex min-h-[46px] w-full items-center rounded-lg px-3 text-left font-semibold hover:bg-muted focus-visible:outline-3 focus-visible:outline-offset-[-3px] focus-visible:outline-primary/55">
            {i.rotulo}
          </button>
        ))}
      </div>
    </div>
  );
}

/** The four steps as the kit's stage bar: done = full, now = half and bold, next = empty. A closed lead has none on. */
function Etapas({ c }: { c: CasoLead }) {
  const passo = infoDe(c.situacao).passo;
  const ultima = passo === PASSOS.length - 1;
  return (
    <StageBar label="Etapas do atendimento" stages={PASSOS.map(([rotulo, cor], k) => ({
      key: rotulo,
      label: rotulo,
      color: cor,
      fill: passo === null ? 0 : k < passo || (ultima && k === passo) ? 100 : k === passo ? 50 : 0,
      current: passo === k,
      srWord: passo === null ? undefined : k < passo ? "feita" : k === passo ? "agora" : "depois",
    }))} />
  );
}

/** The ad title and, apart from it, the Vista reference (a launch name has none: it is just the name). */
export function ImovelDoTitulo({ imovel }: { imovel: CasoLead["imovel"] }) {
  if (!imovel) return <>Sem imóvel</>;
  return <>{imovel.referencia ? <span className="mr-2 inline-block rounded-md bg-muted px-1.5 py-0.5 text-sm font-semibold tabular-nums text-foreground" data-testid="referencia">{imovel.referencia}</span> : null}{imovel.titulo}</>;
}

export function CabecalhoLead({ caso, voltar, aoEscolher, comMenu, children }: { caso: CasoLead; voltar: string; aoEscolher: (comando: string) => void; comMenu: boolean; children?: React.ReactNode }) {
  return (
    <header data-testid="cabecalho">
      <BackLink to={voltar}>← Voltar para a lista</BackLink>
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <DetailTitle title={caso.cliente.nome} subtitle={<ImovelDoTitulo imovel={caso.imovel} />} />
        <div className="flex flex-wrap items-center gap-3">
          <PilulaSituacao situacao={caso.situacao} rotulo={caso.rotulo} grande />
          <MaisOpcoes itens={comMenu ? itensDoMenu(caso) : []} aoEscolher={aoEscolher} />
        </div>
      </div>
      {children}
      <Etapas c={caso} />
    </header>
  );
}

/** The phone as two plain links: they only open the phone or WhatsApp on the person's device; nothing is ever sent from here. */
export function Contato({ telefone }: { telefone: string | null }) {
  const bonito = fTelefone(telefone);
  if (!telefone || !bonito) return null;
  const digitos = telefone.replace(/\D/g, "");
  const link = "ws-link inline-flex min-h-11 items-center font-semibold";
  return (
    <span className="block">
      <span className="tabular-nums">{bonito}</span>
      <span className="mt-0.5 flex flex-wrap justify-end gap-x-4 text-[15px] font-normal">
        <a href={`tel:${telefone}`} className={link}>Ligar</a>
        <a href={`https://wa.me/${digitos}`} target="_blank" rel="noopener noreferrer" className={link}>WhatsApp<span className="sr-only"> (abre o aplicativo)</span></a>
      </span>
    </span>
  );
}

/** A small icon button beside a fact of "Detalhes": discreet, a 46 px target that does not grow the row, always with a name for screen readers. */
function IconeDeFato({ nome, aoClicar, children }: { nome: string; aoClicar: () => void; children: React.ReactNode }) {
  return (
    <button type="button" aria-label={nome} title={nome} onClick={aoClicar}
      className="-my-3 ml-1 inline-flex h-[46px] w-[46px] shrink-0 items-center justify-center rounded-lg text-muted-foreground hover:bg-muted hover:text-foreground focus-visible:outline-3 focus-visible:outline-offset-[-3px] focus-visible:outline-primary/55">
      {children}
    </button>
  );
}

const comIcone = (texto: React.ReactNode, icone: React.ReactNode) => <span className="inline-flex items-center justify-end">{texto}{icone}</span>;

export function ResumoLead({ caso, children, aoAbrir }: { caso: CasoLead; children: React.ReactNode; aoAbrir?: (comando: string) => void }) {
  const aberto = caso.situacao !== "proposta" && caso.situacao !== "encerrado";
  const remarca = !!aoAbrir && podeIcone(caso, "remarcar");
  const escreve = !!aoAbrir && podeIcone(caso, "definir_passo");
  const data = aberto && caso.volta_em ? fData(caso.volta_em) : null;
  const passo = caso.passo_livre ?? (escreve ? caso.passo_padrao ?? null : null);
  const fatos: [string, React.ReactNode][] = [
    ["Corretor", caso.corretor?.nome ?? null],
    ["Responsável", !caso.corretor && caso.responsavel ? caso.responsavel.nome : null],
    ["Captador", caso.captador ? (caso.captador.origem === "padrao" ? `${caso.captador.nome} (padrão)` : caso.captador.nome) : null],
    ["Referência", caso.imovel?.referencia ?? null],
    ["Imóvel", caso.imovel ? caso.imovel.titulo : null],
    ["Próxima data", data ? (remarca ? comIcone(data, <IconeDeFato nome="Mudar a próxima data" aoClicar={() => aoAbrir!("remarcar")}><CalendarDays className="h-4 w-4" aria-hidden="true" /></IconeDeFato>) : data) : null],
    ["Próximo passo", passo ? (escreve ? comIcone(passo, <IconeDeFato nome="Escrever o próximo passo" aoClicar={() => aoAbrir!("definir_passo")}><Pencil className="h-4 w-4" aria-hidden="true" /></IconeDeFato>) : passo) : null],
    ["Visita", caso.visita_em && caso.situacao === "visita_marcada" ? fData(caso.visita_em) : null],
    ["Visitas feitas", caso.visitas > 0 ? String(caso.visitas) : null],
    ["Telefone", <Contato key="tel" telefone={caso.cliente.telefone} />],
  ];
  return (
    <DetailColumns data-testid="agora">
      <div className="grid gap-6">{children}</div>
      <FactsBox id="det-h" title="Detalhes" facts={fatos.filter(([, v]) => !!v)} />
    </DetailColumns>
  );
}

const PERFIL_VAZIO = "Ainda não sabemos. Pergunte ao cliente na próxima conversa.";

export function ClienteLead({ caso, configuracao, aoEditar }: { caso: CasoLead; configuracao: ConfiguracaoLead | undefined; aoEditar: (() => void) | null }) {
  const criterios = configuracao?.criterios ?? [];
  const valor = (k: string, v: string) => criterios.find((c) => c.chave === k)?.opcoes?.find((o) => o.valor === v)?.rotulo ?? v;
  const perfil: [string, string][] = Object.entries(caso.perfil).filter(([, v]) => v).map(([k, v]) => [criterios.find((c) => c.chave === k)?.rotulo ?? k, valor(k, v)]);
  const chegou = comoChegou(caso);
  // What the campaign already tells, in the order of the questions; a person's own answer is never here (the server leaves it out).
  const campanha: [string, string][] = criterios.filter((c) => caso.perfil_campanha?.[c.chave] && !caso.perfil[c.chave]).map((c) => [c.rotulo, caso.perfil_campanha![c.chave]!]);
  return (
    <div className="grid items-start gap-6 md:grid-cols-2" data-testid="aba-cliente">
      <FactsBox id="cli-h" title="Sobre o cliente" facts={[
        ["Nome", caso.cliente.nome],
        ["Telefone", <Contato key="tel" telefone={caso.cliente.telefone} />],
        ["Como chegou", chegou],
        ["Chegou em", fData(caso.entrou_em)],
        ["Voltou", caso.reentradas > 0 ? plural(caso.reentradas, "vez", "vezes") : null],
      ]} />
      <WorkBox aria-labelledby="perfil-h">
        <h2 id="perfil-h" className="mb-3 text-lg font-semibold">O que o cliente procura</h2>
        {perfil.length ? (
          <dl>
            {perfil.map(([k, v]) => (
              <div key={k} className="flex justify-between gap-4 border-b border-border py-[9px] last:border-0"><dt className="text-muted-foreground">{k}</dt><dd className="text-right font-semibold [overflow-wrap:anywhere]">{v}</dd></div>
            ))}
          </dl>
        ) : campanha.length ? null : <Meta>{PERFIL_VAZIO}</Meta>}
        {campanha.length ? (
          <>
            <h3 className="mb-1 mt-4 text-[15px] font-semibold text-muted-foreground">Da campanha</h3>
            <dl data-testid="perfil-campanha">
              {campanha.map(([k, v]) => (
                <div key={k} className="flex justify-between gap-4 border-b border-border py-[9px] last:border-0"><dt className="text-muted-foreground">{k}</dt><dd className="text-right font-semibold [overflow-wrap:anywhere]">{v}</dd></div>
              ))}
            </dl>
          </>
        ) : null}
        {aoEditar ? <Btn type="button" variant="outline" className="mt-4" onClick={aoEditar}>{perfil.length ? "Editar" : "Preencher"}</Btn> : null}
      </WorkBox>
    </div>
  );
}

export function HistoricoLead({ caso, aoAnotar }: { caso: CasoLead; aoAnotar: (() => void) | null }) {
  return (
    <WorkBox aria-labelledby="hist-h">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <h2 id="hist-h" className="text-lg font-semibold">Histórico</h2>
        {aoAnotar ? <Btn type="button" variant="outline" onClick={aoAnotar}>Anotar</Btn> : null}
      </div>
      {caso.historico.length ? (
        <ul data-testid="historico">
          {caso.historico.map((h, k) => (
            <li key={`${h.quando}-${k}`} className={cx("border-b border-border py-3 last:border-0")}>
              <b className="block font-semibold [overflow-wrap:anywhere]">{h.texto}</b>
              <div className="text-sm text-muted-foreground">{fDataHora(h.quando)}, {h.autor}</div>
            </li>
          ))}
        </ul>
      ) : <Meta>Nada registrado ainda.</Meta>}
    </WorkBox>
  );
}
