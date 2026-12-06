/**
 * The 6-front progress indicator (Sinal, Documentos, Contrato, Financiamento|Escritura, Registro, Encerramento):
 * full = concluída, half = em andamento, empty = não iniciada. The list item may not carry `regua` (additive field):
 * the fallback derives it from `etapa_principal`, which is by definition the FIRST unfinished front -- so everything before
 * it is concluída, it is em andamento, and what comes after is shown as não iniciada (the ficha has the exact state).
 */
import type { EtapaPrincipal, Modalidade, ReguaItem } from "../types";
import { cx } from "./ui";

const ORDEM = ["sinal", "docs", "ccv", "fin", "registro", "encerramento"];
const ROTULO: Record<string, string> = { sinal: "Sinal", docs: "Documentos", ccv: "Contrato", fin: "Financiamento", esc: "Escritura", registro: "Registro", encerramento: "Encerramento" };

export function reguaDeEtapa(etapa: EtapaPrincipal, modalidade: Modalidade | null, fase: string): ReguaItem[] {
  const keys = ORDEM.map((k) => (k === "fin" && modalidade === "a_vista" ? "esc" : k));
  const idx = keys.indexOf(etapa.trilha === "fin" || etapa.trilha === "esc" ? keys[3] : etapa.trilha);
  return keys.map((k, i): ReguaItem => ({
    trilha: k,
    rotulo: ROTULO[k],
    estado: fase === "encerrado" ? "concluida" : fase === "proposta" || fase === "cancelado" || idx === -1 ? "nao_iniciada" : i < idx ? "concluida" : i === idx ? "em_andamento" : "nao_iniciada",
  }));
}

export function Regua({ itens }: { itens: ReguaItem[] }) {
  const done = itens.filter((i) => i.estado === "concluida").length;
  const on = itens.filter((i) => i.estado === "em_andamento").length;
  const label = `Frentes: ${done} de ${itens.length} concluídas${on ? `, ${on} em andamento` : ""}.`;
  return (
    <div role="img" aria-label={label} className="flex gap-1" data-testid="regua">
      {itens.map((i) => (
        <span
          key={i.trilha}
          title={`${i.rotulo}: ${i.estado === "concluida" ? "concluída" : i.estado === "em_andamento" ? "em andamento" : "não iniciada"}`}
          className={cx("relative h-2 flex-1 overflow-hidden rounded-full bg-muted")}
        >
          <span className={cx("absolute inset-y-0 left-0 bg-primary", i.estado === "concluida" ? "w-full" : i.estado === "em_andamento" ? "w-1/2" : "w-0")} />
        </span>
      ))}
    </div>
  );
}
