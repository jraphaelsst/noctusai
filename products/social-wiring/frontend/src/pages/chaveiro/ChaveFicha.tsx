/**
 * `/chaveiro/:ref` — one key (also what the QR on its label opens): where it is, with whom since when, the actions
 * its situation allows (Retirar / Devolver / Entregar ao proprietário / Receber / Perdida / Encontrada / Baixar),
 * the label to print, and the full history -- every move with who, when, and the signed termo when there is one.
 */
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";
import {
  BackLink,
  DetailTitle,
  FactsBox,
  QueryStates,
  StagePill,
  WORK_INPUT,
  WORK_PAGE,
  WorkAlert,
  WorkBox,
  WorkButton,
  WorkDialog,
  WorkField,
  WorkHeading,
  WorkScreen,
  useOnOpen,
} from "@noctusai/lib/components";

import { MovimentoAssinadoDrawer } from "@/components/chaveiro/MovimentoAssinadoDrawer";
import {
  PORTADOR_ROTULO,
  STATUS_COR,
  type AcaoAssinada,
  type ChaveDetalhe,
  type TipoEvento,
  type VerboSimples,
  abrirPdf,
  desdeQuando,
  urlEtiquetas,
  urlTermo,
  useChave,
  useMovimentoSimples,
} from "@/hooks/useChaveiro";
import { mensagemErroServidor } from "@/lib/erroServidor";

const SIMPLES: Partial<Record<TipoEvento, { verbo: VerboSimples; rotulo: string; pergunta: string }>> = {
  chave_devolvida: { verbo: "devolver", rotulo: "Devolver ao escritório", pergunta: "A chave voltou para o escritório?" },
  chave_recebida_do_proprietario: { verbo: "receber", rotulo: "Recebida do proprietário", pergunta: "O proprietário trouxe a chave de volta?" },
  chave_perdida: { verbo: "perder", rotulo: "Marcar como perdida", pergunta: "Marcar a chave como perdida?" },
  chave_encontrada: { verbo: "encontrar", rotulo: "Encontrada", pergunta: "A chave foi encontrada e está no escritório?" },
  chave_baixada: { verbo: "baixar", rotulo: "Dar baixa", pergunta: "Dar baixa na chave? Ela sai do chaveiro (ex.: fechadura trocada)." },
};
const ASSINADAS: Partial<Record<TipoEvento, { acao: AcaoAssinada; rotulo: string }>> = {
  chave_retirada: { acao: "retirar", rotulo: "Retirar" },
  chave_entregue_ao_proprietario: { acao: "entregar_proprietario", rotulo: "Entregar ao proprietário" },
};

function Ficha({ d }: { d: ChaveDetalhe }) {
  const { chave } = d;
  const [assinada, setAssinada] = useState<AcaoAssinada | null>(null);
  const [simples, setSimples] = useState<VerboSimples | null>(null);
  const [observacao, setObservacao] = useState("");
  const [erroPdf, setErroPdf] = useState<string | null>(null);
  const mov = useMovimentoSimples(chave.referencia);
  const pedido = simples ? Object.values(SIMPLES).find((s) => s?.verbo === simples) : undefined;

  const pdf = (path: string) => {
    setErroPdf(null);
    abrirPdf(path).catch((e: Error) => setErroPdf(e.message));
  };

  const confirmarSimples = (e: React.FormEvent) => {
    e.preventDefault();
    if (!simples) return;
    mov.mutate({ verbo: simples, observacao }, { onSuccess: () => { setSimples(null); setObservacao(""); } });
  };

  const fatos: [string, React.ReactNode][] = [
    ["Imóvel", <Link key="i" className="ws-link font-semibold" to={`/imoveis/${encodeURIComponent(chave.codigo_imovel)}`}>{chave.codigo_imovel}</Link>],
    ["O que abre", `${chave.tipo_rotulo}${chave.descricao ? ` · ${chave.descricao}` : ""}`],
    ["Situação", chave.status_rotulo],
  ];
  if (chave.portador_atual) {
    fatos.push(["Com quem", `${chave.portador_atual.nome} (${PORTADOR_ROTULO[chave.portador_atual.tipo]})`]);
    fatos.push(["Desde", desdeQuando(chave.portador_atual.desde)]);
  }

  return (
    <>
      <DetailTitle title={<span className="flex flex-wrap items-center gap-3">{chave.referencia}<StagePill color={STATUS_COR[chave.status]} label={chave.status_rotulo} large /></span>}
        subtitle={`Chave do imóvel ${chave.codigo_imovel}`} />

      <div className="flex flex-wrap gap-2.5" data-testid="chave-acoes">
        {d.acoes.map((a) => {
          const ass = ASSINADAS[a];
          if (ass) return <WorkButton key={a} type="button" variant={a === "chave_retirada" ? "primary" : "outline"} onClick={() => setAssinada(ass.acao)}>{ass.rotulo}</WorkButton>;
          const s = SIMPLES[a];
          return s ? <WorkButton key={a} type="button" variant={a === "chave_devolvida" ? "primary" : "outline"} onClick={() => setSimples(s.verbo)}>{s.rotulo}</WorkButton> : null;
        })}
        <WorkButton type="button" variant="outline" onClick={() => pdf(urlEtiquetas({ ids: [chave.referencia] }))}>Imprimir etiqueta</WorkButton>
      </div>
      {erroPdf ? <WorkAlert>{erroPdf}</WorkAlert> : null}

      <FactsBox id="chave-fatos" title="A chave" facts={fatos} />

      <WorkBox aria-labelledby="chave-historico">
        <WorkHeading id="chave-historico">Histórico</WorkHeading>
        <ol className="mt-3 grid gap-3" data-testid="chave-historico-lista">
          {d.historico.map((e) => (
            <li key={e.id} className="rounded-md border border-border p-3">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <b>{e.rotulo}{e.portador ? ` — ${e.portador.nome}` : ""}</b>
                <small className="text-muted-foreground">{desdeQuando(e.quando)}</small>
              </div>
              {e.portador ? <p className="text-sm text-muted-foreground">{PORTADOR_ROTULO[e.portador.tipo]}</p> : null}
              {e.finalidade ? <p className="text-sm">Para: {e.finalidade}</p> : null}
              {e.observacao ? <p className="text-sm">{e.observacao}</p> : null}
              {e.termo ? (
                <button type="button" className="ws-link mt-1 text-sm font-semibold" onClick={() => pdf(urlTermo(chave.referencia, e.id))}>
                  Ver termo assinado por {e.termo.assinante}
                </button>
              ) : null}
            </li>
          ))}
        </ol>
      </WorkBox>

      {assinada ? <MovimentoAssinadoDrawer chave={chave} acao={assinada} aberto aoFechar={() => setAssinada(null)} /> : null}

      <WorkDialog open={!!simples} onClose={() => setSimples(null)} title={pedido?.pergunta ?? ""}>
        <form onSubmit={confirmarSimples} className="grid gap-4" data-testid="form-movimento-simples">
          <WorkField id="chave-observacao" label="Observação (opcional)">
            <input id="chave-observacao" className={WORK_INPUT} value={observacao} maxLength={500} onChange={(e) => setObservacao(e.target.value)} />
          </WorkField>
          {mov.isError ? <WorkAlert>{mensagemErroServidor(mov.error, "Não foi possível registrar.")}</WorkAlert> : null}
          <div className="flex flex-wrap gap-2.5">
            <WorkButton type="submit" variant="primary" busy={mov.isPending}>Confirmar</WorkButton>
            <WorkButton type="button" variant="outline" onClick={() => setSimples(null)}>Cancelar</WorkButton>
          </div>
        </form>
      </WorkDialog>
    </>
  );
}

export default function ChaveFicha() {
  const { ref } = useParams<{ ref: string }>();
  useOnOpen(ref ? `Chave ${ref}` : "Chave");
  useBreadcrumbTrail([{ label: "Chaveiro", href: "/chaveiro" }, { label: ref ?? "Chave" }]);
  const q = useChave(ref);
  return (
    <WorkScreen>
      <div className={WORK_PAGE}>
        <BackLink to="/chaveiro">Voltar ao chaveiro</BackLink>
        <QueryStates q={q} empty={null}>{(d) => <Ficha d={d} />}</QueryStates>
      </div>
    </WorkScreen>
  );
}
