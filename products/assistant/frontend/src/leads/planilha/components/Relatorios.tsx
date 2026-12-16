/**
 * "Relatórios": the reports already made, newest first (the weekly and monthly ones come by themselves when the owner turns them on in
 * Configurações), each opening on its own page; and the drawer of "Gerar personalizado", which asks only for the dates -- the filters are
 * optional and folded.
 */
import { useId, useState } from "react";
import { useNavigate } from "react-router-dom";
import { DateField } from "@noctusai/lib/inputs";
import { RecusaDoFormulario, StagePill, WorkCell, WorkList, WorkListHead, WorkRow } from "@noctusai/lib/components";
import { focarPrimeiroInvalido } from "@noctusai/lib/form-refusal";

import { SEED_GRANDE } from "@/processos/components/ComposicaoForm";
import { Gaveta } from "@/processos/components/Gaveta";
import { Btn, Field, INPUT, Meta, campoProps } from "@/processos/components/ui";
import { fDataHora, hojeIso } from "@/processos/format";
import { Estados } from "../../components/Estados";
import { useGerarRelatorio, useOpcoes, useRelatorios } from "../hooks";
import { KINDS, PLANOS, TEMPERATURAS, TIPOS, TRANSACOES, filtrosEmPalavras, limites, pares, periodoEmPalavras, tituloDoRelatorio } from "../palavras";
import { useRecusaDeCampo } from "../recusa";
import type { FiltrosRelatorio, ItemRelatorio, Opcoes, PedidoRelatorio } from "../types";
import { Escolha, emUso } from "./Escolha";

const PASSO = 20;
const LIMITE_SERVIDOR = 100;

function Linha({ r, opcoes }: { r: ItemRelatorio; opcoes: Opcoes | undefined }) {
  return (
    <WorkRow to={`/leads/relatorios/${r.id}`} compact>
      <WorkCell col={1}><b className="ws-ellipsis">{tituloDoRelatorio(r)}</b><small className="ws-ellipsis block">{filtrosEmPalavras(r.filtros, opcoes) ?? "Todos os leads"}</small></WorkCell>
      <WorkCell col={2} className="ws-ellipsis">{periodoEmPalavras(r.periodo_inicio, r.periodo_fim)}</WorkCell>
      <WorkCell col={4}><StagePill color={KINDS[r.kind].cor} label={KINDS[r.kind].rotulo} /></WorkCell>
      <WorkCell col={5}>{r.origem === "agendado" ? "Automático" : "Pedido"}</WorkCell>
      <WorkCell col={6}><span className="ws-link font-semibold">Abrir</span></WorkCell>
      <WorkCell col={7} className="ws-num text-[15px]">{fDataHora(r.gerado_em)}</WorkCell>
    </WorkRow>
  );
}

export function Relatorios({ gerando, aoFecharGerar }: { gerando: boolean; aoFecharGerar: () => void }) {
  const [limite, setLimite] = useState(PASSO);
  const lista = useRelatorios(limite);
  const opcoes = useOpcoes();
  return (
    <div aria-busy={lista.isRefreshing || undefined}>
      <p className="mb-3.5 text-lg">O fechamento dos leads, já somado: canais, corretores, visitas, propostas e vendas.</p>
      <Estados q={lista} skeletonRows={5} isEmpty={(x) => x.data.length === 0}
        vazio={<div className="px-4 py-12 text-center text-muted-foreground" data-testid="relatorios-vazio">Nenhum relatório ainda. Toque em “Gerar personalizado” para fazer o primeiro.</div>}>
        {(x) => (
          <>
            <WorkListHead compact><span>Relatório</span><span>Período</span><span>Tipo</span><span>Como foi feito</span><span /><span className="ws-num">Feito em</span></WorkListHead>
            <WorkList data-testid="lista-relatorios">{x.data.map((r) => <Linha key={r.id} r={r} opcoes={opcoes.data} />)}</WorkList>
            {x.total > x.data.length && limite < LIMITE_SERVIDOR ? <Btn type="button" variant="outline" className="mt-3 w-full" busy={lista.isRefreshing} onClick={() => setLimite((l) => Math.min(l + PASSO, LIMITE_SERVIDOR))}>Mostrar mais relatórios</Btn> : null}
            {x.total > x.data.length && limite >= LIMITE_SERVIDOR ? <Meta className="mt-3">Aqui aparecem os {LIMITE_SERVIDOR} mais novos. Para um período antigo, gere um personalizado.</Meta> : null}
          </>
        )}
      </Estados>
      {gerando ? <GavetaGerar aoFechar={aoFecharGerar} /> : null}
    </div>
  );
}

const CAMPOS = ["de", "ate", "canal_id", "atendente_id", "corretor_id", "transacao", "temperatura", "tipo_lead", "plano", "imovel"] as const;
type Campo = (typeof CAMPOS)[number];
type Rascunho = Record<Campo, string>;

/** Only the filters that were chosen go; the property codes are typed separated by a comma. */
export function pedidoDe(r: Rascunho): PedidoRelatorio {
  const f: Record<string, unknown> = {};
  for (const k of ["canal_id", "atendente_id", "corretor_id"] as const) if (r[k]) f[k] = [r[k]];
  for (const k of ["transacao", "temperatura", "tipo_lead", "plano"] as const) if (r[k]) f[k] = r[k];
  const imoveis = r.imovel.split(/[,;\s]+/).filter(Boolean);
  if (imoveis.length) f.imovel = imoveis;
  return { de: r.de, ate: r.ate, filtros: f as FiltrosRelatorio };
}

function GavetaGerar({ aoFechar }: { aoFechar: () => void }) {
  const formId = `gerar-${useId().replace(/:/g, "")}`;
  const ir = useNavigate();
  const opcoes = useOpcoes();
  const gerar = useGerarRelatorio();
  const recusa = useRecusaDeCampo(CAMPOS);
  const [inicial] = useState<Rascunho>(() => ({ de: limites("mes", hojeIso()).de, ate: hojeIso(), canal_id: "", atendente_id: "", corretor_id: "", transacao: "", temperatura: "", tipo_lead: "", plano: "", imovel: "" }));
  const [r, setR] = useState<Rascunho>(inicial);
  const [invalidas, setInvalidas] = useState<{ de?: boolean; ate?: boolean }>({});
  const [erros, setErros] = useState<Partial<Record<Campo, string>>>({});
  const [filtrar, setFiltrar] = useState(false);
  const erro = (k: Campo) => erros[k] ?? recusa.campos[k];
  const mudar = (k: Campo) => (v: string) => { setR((x) => ({ ...x, [k]: v })); setErros((x) => ({ ...x, de: undefined, ate: undefined })); recusa.limpar(); };

  function enviar() {
    const e: Partial<Record<Campo, string>> = {};
    if (!r.de && !invalidas.de) e.de = "Diga o primeiro dia.";
    if (!r.ate && !invalidas.ate) e.ate = "Diga o último dia.";
    if (r.de && r.ate && r.de > r.ate) e.ate = "O último dia vem antes do primeiro.";
    setErros(e);
    if (Object.keys(e).length || invalidas.de || invalidas.ate) { requestAnimationFrame(() => focarPrimeiroInvalido()); return; }
    recusa.limpar();
    gerar.mutate(pedidoDe(r), {
      onSuccess: (novo) => { aoFechar(); ir(`/leads/relatorios/${novo.id}`); },
      onError: (err) => { if (Object.keys(recusa.registrar(err)).some((k) => k !== "de" && k !== "ate")) setFiltrar(true); },
    });
  }

  const lista = (k: "canal_id" | "atendente_id" | "corretor_id", id: string, rotulo: string, vazio: string, o: Opcoes[keyof Opcoes] | undefined) =>
    <Escolha id={id} rotulo={rotulo} valor={r[k]} aoMudar={mudar(k)} opcoes={emUso(o, r[k])} vazio={vazio} erro={erro(k)} />;
  return (
    <Gaveta aberta aoFechar={aoFechar} titulo="Gerar personalizado" sujo={CAMPOS.some((k) => r[k] !== inicial[k])} formId={formId} principal="Gerar relatório" ocupado={gerar.isPending}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <RecusaDoFormulario recusa={recusa.topo} id="falha-gerar" />
        <div className={`${SEED_GRANDE} grid gap-[18px]`}>
          <DateField id="gr-de" label="Do dia" value={r.de} max={hojeIso()} error={erro("de")} onValidityChange={(i) => setInvalidas((x) => ({ ...x, de: i }))} onChange={mudar("de")} />
          <DateField id="gr-ate" label="Até o dia" value={r.ate} max={hojeIso()} error={erro("ate")} onValidityChange={(i) => setInvalidas((x) => ({ ...x, ate: i }))} onChange={mudar("ate")} />
        </div>
        {filtrar ? (
          <>
            {lista("canal_id", "gr-canal", "Canal", "Todos", opcoes.data?.canais)}
            {lista("atendente_id", "gr-atendente", "Atendente", "Todos", opcoes.data?.atendentes)}
            {lista("corretor_id", "gr-corretor", "Corretor", "Todos", opcoes.data?.corretores)}
            <Escolha id="gr-negocio" rotulo="Negócio" valor={r.transacao} aoMudar={mudar("transacao")} opcoes={pares(TRANSACOES)} vazio="Venda e locação" erro={erro("transacao")} />
            <Escolha id="gr-temperatura" rotulo="Temperatura" valor={r.temperatura} aoMudar={mudar("temperatura")} opcoes={Object.entries(TEMPERATURAS).map(([k, t]) => [k, t.rotulo] as const)} vazio="Todas" erro={erro("temperatura")} />
            <Escolha id="gr-tipo" rotulo="Novos ou retornos" valor={r.tipo_lead} aoMudar={mudar("tipo_lead")} opcoes={pares(TIPOS).filter(([k]) => k !== "desconhecido")} vazio="Todos" erro={erro("tipo_lead")} />
            <Escolha id="gr-plano" rotulo="Tipo do anúncio" valor={r.plano} aoMudar={mudar("plano")} opcoes={pares(PLANOS)} vazio="Todos" erro={erro("plano")} />
            <Field id="gr-imovel" label="Código do imóvel" hint="Pode ser mais de um, separados por vírgula." erro={erro("imovel")}>
              <input {...campoProps("gr-imovel", erro("imovel"), "dica")} className={INPUT} value={r.imovel} autoComplete="off" onChange={(e) => mudar("imovel")(e.target.value)} />
            </Field>
          </>
        ) : <button type="button" onClick={() => setFiltrar(true)} className="min-h-11 justify-self-start font-semibold text-primary underline">Só uma parte dos leads (canal, corretor, imóvel…)</button>}
        <p className="sr-only" aria-live="polite">{gerar.isPending ? "Gerando o relatório" : ""}</p>
      </form>
    </Gaveta>
  );
}
