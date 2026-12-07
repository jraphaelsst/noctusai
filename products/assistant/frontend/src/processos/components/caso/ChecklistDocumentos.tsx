/**
 * The top of "Documentos": what the sale needs, one row each, ticked when the server already has it ("Recebido") and "Ainda falta"
 * otherwise. Every row is read from a state the server sends: the proposal from the rounds, the others from the confirmed files of the
 * case (their `tipo`, `parte` and `evidencia`) and the contract from its versions. A row with no server truth is not drawn.
 */
import { Check } from "lucide-react";

import { useDocumentos, useMinuta } from "../../hooks";
import type { Documento } from "../../types";
import { Estados, Meta, cx } from "../ui";

export interface ItemDoChecklist { chave: string; rotulo: string; ok: boolean }

/** Pure: the rows of the checklist from what the server sent. `comProposta` = the case has at least one round; `comVersaoDoContrato` = the contract has a version. */
export function itensDoChecklist(docs: Documento[], comProposta: boolean, comVersaoDoContrato: boolean): ItemDoChecklist[] {
  const prontos = docs.filter((d) => d.estado === "confirmado");
  return [
    { chave: "proposta", rotulo: "Proposta", ok: comProposta },
    { chave: "comprador", rotulo: "Documentos do comprador", ok: prontos.some((d) => d.tipo === "pessoal" || d.parte === "comprador") },
    { chave: "certidoes", rotulo: "Certidões do imóvel", ok: prontos.some((d) => d.tipo === "certidao") },
    { chave: "contrato", rotulo: "Contrato de compra e venda", ok: comVersaoDoContrato || prontos.some((d) => d.tipo === "contrato") },
    { chave: "sinal", rotulo: "Comprovante do sinal", ok: prontos.some((d) => d.evidencia === "sinal_comprovante") },
  ];
}

export function ChecklistDocumentos({ processoId, comProposta, comContrato }: { processoId: string; comProposta: boolean; comContrato: boolean }) {
  const docs = useDocumentos(processoId, true);
  const minuta = useMinuta(processoId, comContrato);
  return (
    <Estados q={docs} skeletonRows={2} isEmpty={() => false} vazio={null}>
      {(d) => (
        <ul aria-label="O que a venda precisa" data-testid="checklist-documentos" className="divide-y divide-border">
          {itensDoChecklist(d, comProposta, (minuta.data?.versoes.length ?? 0) > 0).map((i) => (
            <li key={i.chave} data-ok={i.ok || undefined} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
              <span aria-hidden="true" className={cx("grid h-7 w-7 flex-none place-items-center rounded-full border-2", i.ok ? "border-[#16874b] bg-[#16874b] text-white" : "border-border")}>
                {i.ok ? <Check className="h-4 w-4" /> : null}
              </span>
              <div><b className="block font-semibold">{i.rotulo}</b><Meta>{i.ok ? "Recebido" : "Ainda falta"}</Meta></div>
            </li>
          ))}
        </ul>
      )}
    </Estados>
  );
}
