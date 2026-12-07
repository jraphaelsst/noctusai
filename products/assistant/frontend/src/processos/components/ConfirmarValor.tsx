/**
 * "O valor está certo?": the money field fills cents first (typing 400000 gives R$ 4.000,00) and a one-digit slip saves silently.
 * When the offer is far from the property's list price, the screen asks ONE plain question showing both values before it sends.
 * It never blocks: "Sim" sends. The seed mask is untouched (other products use it).
 *
 * Threshold: below half or above one and a half times the list price. A lost or extra digit (x10, /10) is always outside it;
 * a real negotiation (a 30% discount for cash, a premium for a corner unit) is inside it and is never nagged.
 */
import { useEffect, useRef } from "react";

import { brl } from "../format";
import { Btn } from "./ui";

export const LIMITE_INFERIOR = 0.5;
export const LIMITE_SUPERIOR = 1.5;

/** `true` when both values are known and the offer is far from the list price. Unknown list price => never asks. */
export function valorForaDaTabela(valor: number | null | undefined, tabela: number | null | undefined): boolean {
  if (!valor || valor <= 0 || !tabela || tabela <= 0) return false;
  const razao = valor / tabela;
  return razao < LIMITE_INFERIOR || razao > LIMITE_SUPERIOR;
}

export function ConfirmarValor({ valor, tabela, onConfirmar, onCorrigir }: {
  valor: number;
  tabela: number;
  onConfirmar: () => void;
  onCorrigir: () => void;
}) {
  const titulo = useRef<HTMLHeadingElement>(null);
  useEffect(() => { titulo.current?.focus(); }, []);
  return (
    <div role="group" aria-labelledby="confirmar-valor-h" data-testid="confirmar-valor" className="space-y-3 rounded-xl border-4 border-primary bg-card p-4">
      <h3 id="confirmar-valor-h" ref={titulo} tabIndex={-1} className="text-xl font-bold outline-hidden">Confira o valor antes de enviar</h3>
      <p className="text-lg">Você digitou <strong>{brl(valor)}</strong>. O imóvel está na tabela por <strong>{brl(tabela)}</strong>. O valor está certo?</p>
      <div className="flex flex-wrap gap-3">
        <Btn type="button" variant="primary" onClick={onConfirmar}>Sim, o valor está certo</Btn>
        <Btn type="button" variant="outline" onClick={onCorrigir}>Não, quero corrigir</Btn>
      </div>
    </div>
  );
}
