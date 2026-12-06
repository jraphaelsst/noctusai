/**
 * The 6-front progress indicator (Sinal, Documentos, Contrato, Financiamento|Escritura, Registro, Encerramento):
 * full = concluída, half = em andamento, empty = não iniciada. Every staff list item and the ficha carry it.
 */
import type { ReguaItem } from "../types";
import { cx } from "./ui";

const ORDEM = ["sinal", "docs", "ccv", "fin", "registro", "encerramento"];
const ROTULO: Record<string, string> = { sinal: "Sinal", docs: "Documentos", ccv: "Contrato", fin: "Financiamento", esc: "Escritura", registro: "Registro", encerramento: "Encerramento" };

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
