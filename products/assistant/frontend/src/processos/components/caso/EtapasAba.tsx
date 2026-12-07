/**
 * "Etapas": the six stages of the sale in ONE list, top to bottom. Each has a round mark (a tick when done, its number otherwise; a
 * blue edge for the one in progress), its name, what is already recorded (✓ field: value, from the server) and, for the stage in
 * progress, what it is waiting for and the buttons. The stage shown with its buttons is the one in the URL (`?etapa=`, so the bar of
 * stages in the header links straight to a stage), else the one the case is in now.
 */
import { Check } from "lucide-react";

import { useDocumentos } from "../../hooks";
import type { Passo } from "../../types";
import { PassoBotao } from "../Passos";
import { ListaArquivos } from "../CasoSecoes";
import { STATUS } from "../../status";
import { cx } from "../ui";
import { propsDoPasso, type PassoCtx } from "./Cabecalho";
import type { Caso, EtapaVista } from "./modelo";

/** The stage shown: the one in the URL, else the one the case is in, else the first not yet done, else the last. */
export function etapaEscolhida(caso: Caso, pedida: string | null): EtapaVista | null {
  const { etapas } = caso;
  return etapas.find((e) => e.trilha === pedida) ?? etapas.find((e) => e.trilha === caso.etapaAtual) ?? etapas.find((e) => e.estado !== "concluida") ?? etapas.at(-1) ?? null;
}

export function EtapasAba({ caso, etapa, passos, ctx }: { caso: Caso; etapa: EtapaVista | null; passos: Passo[]; ctx: PassoCtx }) {
  const docs = useDocumentos(caso.id, caso.staff);
  const principal = passos.find((p) => p.tipo === "principal") ?? null;
  if (!etapa) {
    const seis = ["documentos", "contrato", "sinal", caso.pagamento === "À vista" ? "escritura" : "financiamento", "registro", "encerramento"];
    return (
      <div className="pv-sombra rounded-2xl border border-border p-5 max-[600px]:p-4" data-testid="etapas">
        <p className="mb-2 text-sm text-muted-foreground">As etapas começam quando a proposta for aceita.</p>
        {seis.map((t, k) => (
          <div key={t} className="flex items-start gap-3 border-b border-border py-3 last:border-0">
            <span aria-hidden="true" className="grid h-7 w-7 flex-none place-items-center rounded-full border-2 border-border font-bold">{k + 1}</span>
            <b>{STATUS[t]!.rotulo}</b>
          </div>
        ))}
      </div>
    );
  }
  return (
    <div className="pv-sombra rounded-2xl border border-border p-5 max-[600px]:p-4" data-testid="etapas">
      {caso.etapas.map((e, k) => {
        const atual = e.trilha === etapa.trilha;
        const arquivos = atual ? (docs.data ?? []).filter((d) => d.trilha === e.trilha) : [];
        return (
          <div key={e.trilha} className="flex items-start gap-3 border-b border-border py-3 last:border-0" data-estado={e.estado} aria-current={e.estado === "em_andamento" ? "step" : undefined}>
            <span aria-hidden="true" className={cx("grid h-7 w-7 flex-none place-items-center rounded-full border-2 font-bold", e.estado === "concluida" ? "border-[#16874b] bg-[#16874b] text-white" : e.estado === "em_andamento" ? "border-primary" : "border-border")}>
              {e.estado === "concluida" ? <Check className="h-4 w-4" /> : k + 1}
            </span>
            <div className="min-w-0 flex-1">
              <b>{STATUS[e.trilha]?.rotulo ?? e.rotulo}<span className="sr-only"> ({{ concluida: "feita", em_andamento: "agora", nao_iniciada: "depois" }[e.estado]})</span></b>
              {e.tarefas.length ? (
                <ul data-testid={`tarefas-${e.trilha}`}>
                  {e.tarefas.map((t) => (
                    <li key={t.rotulo} data-tarefa={t.estado} className={cx("py-[3px]", t.estado !== "agora" && "text-muted-foreground")}>
                      {t.estado === "feita" ? "✓ " : ""}{t.estado === "agora" ? <b className="font-medium">{t.rotulo}<span className="sr-only"> (agora)</span></b> : t.rotulo}
                    </li>
                  ))}
                </ul>
              ) : e.situacao && e.estado !== "nao_iniciada" ? <div className={cx("py-[3px]", e.estado !== "em_andamento" && "text-muted-foreground")}>{e.estado === "concluida" ? "✓ " : ""}{e.situacao}</div> : null}
              {e.campos.map(([rotulo, valor]) => <div key={rotulo} className="py-[3px] text-muted-foreground">✓ {rotulo}: {valor}</div>)}
              {e.falta && e.estado !== "concluida" ? <div className="py-[3px]">{e.falta}</div> : null}
              {arquivos.length ? <div className="mt-2"><ListaArquivos itens={arquivos} processoId={caso.id} /></div> : null}
              {atual && passos.length ? (
                <div className="mt-2 flex flex-wrap items-start gap-3" data-testid="passos-da-etapa">
                  {[...(principal ? [principal] : []), ...passos.filter((p) => p !== principal)].map((p) => (
                    <PassoBotao key={p.comando} passo={p} prefixo={`e-${e.trilha}-${p.comando}`} destaque={p === principal} {...propsDoPasso(caso, ctx)} />
                  ))}
                </div>
              ) : null}
            </div>
          </div>
        );
      })}
    </div>
  );
}
