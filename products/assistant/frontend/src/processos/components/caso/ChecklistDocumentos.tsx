/**
 * The top of "Documentos": what the sale needs, one row each, ticked ("Recebido") when the case's own stages say it is done and
 * "Ainda falta" otherwise. It reads the SAME task states as "Etapas" (`tarefas.ts`, from the track status), so the two tabs cannot
 * disagree; the files themselves are listed below it.
 */
import { Check } from "lucide-react";

import { Meta, cx } from "../ui";
import type { EtapaVista } from "./modelo";

export interface ItemDoChecklist { chave: string; rotulo: string; ok: boolean }

/** Pure: the rows of the checklist. `comProposta` = the case has at least one round of proposal. */
export function itensDoChecklist(etapas: EtapaVista[], comProposta: boolean): ItemDoChecklist[] {
  const feita = (trilha: string, k: number) => etapas.find((e) => e.trilha === trilha)?.tarefas[k]?.estado === "feita";
  return [
    { chave: "proposta", rotulo: "Proposta", ok: comProposta },
    { chave: "comprador", rotulo: "Documentos do comprador, do vendedor e do imóvel", ok: feita("documentos", 0) },
    { chave: "certidoes", rotulo: "Certidões (agora no contrato)", ok: feita("contrato", 0) },
    { chave: "contrato", rotulo: "Contrato de compra e venda", ok: feita("contrato", 1) },
    { chave: "sinal", rotulo: "Comprovante do sinal", ok: feita("sinal", 0) },
  ];
}

export function ChecklistDocumentos({ etapas, comProposta }: { etapas: EtapaVista[]; comProposta: boolean }) {
  return (
    <ul aria-label="O que a venda precisa" data-testid="checklist-documentos" className="divide-y divide-border">
      {itensDoChecklist(etapas, comProposta).map((i) => (
        <li key={i.chave} data-ok={i.ok || undefined} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
          <span aria-hidden="true" className={cx("grid h-7 w-7 flex-none place-items-center rounded-full border-2", i.ok ? "border-[#16874b] bg-[#16874b] text-white" : "border-border")}>
            {i.ok ? <Check className="h-4 w-4" /> : null}
          </span>
          <div><b className="block font-bold">{i.rotulo}</b><Meta>{i.ok ? "Recebido" : "Ainda falta"}</Meta></div>
        </li>
      ))}
    </ul>
  );
}
