/**
 * The drawer behind the pencil next to "Próximo passo": ONE free-text field, no list to choose from. What is written is a note for THIS lead:
 * it replaces the wording of the task on the card, the rows and "Minhas tarefas", but never moves the stage and never hides or unlocks a
 * standard button. Clearing it (or finishing a standard step) brings the standard wording back.
 */
import { useId, useState } from "react";

import { Gaveta } from "@/processos/components/Gaveta";
import { Alerta, Btn, Field, Meta, TEXTAREA, campoProps } from "@/processos/components/ui";
import type { CasoLead } from "../types";
import type { Rodar } from "./Gavetas";

export const PASSO_MAX = 300;

export function GavetaPasso({ caso, rodar, aoFechar, aoFeito }: { caso: CasoLead; rodar: Rodar; aoFechar: () => void; aoFeito: (mensagem: string) => void }) {
  const formId = `pas-${useId().replace(/:/g, "")}`;
  const inicial = caso.passo_livre ?? "";
  const [texto, setTexto] = useState(inicial);
  const limpo = texto.trim();
  const sujo = limpo !== inicial.trim();
  const doServidor = rodar.falha?.campos.texto ?? null;
  const enviar = (valor: string, aviso: string) => rodar.run("definir_passo", { texto: valor }, { onSuccess: () => { aoFechar(); aoFeito(aviso); } });
  return (
    <Gaveta aberta aoFechar={aoFechar} titulo="Próximo passo deste lead" sujo={sujo} formId={formId} principal="Salvar" ocupado={rodar.isPending} bloquear={!sujo || !limpo}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); if (limpo) enviar(limpo, "Próximo passo salvo."); }}>
        {rodar.falha ? <Alerta id="falha-gaveta">{rodar.falha.mensagem}</Alerta> : null}
        <Field id={`${formId}-t`} label="O que fazer a seguir?" hint="Escreva do seu jeito. Vale só para este lead." erro={doServidor}>
          <textarea {...campoProps(`${formId}-t`, doServidor, "dica")} className={TEXTAREA} maxLength={PASSO_MAX} value={texto} onChange={(e) => { setTexto(e.target.value); rodar.limpar(); }} />
        </Field>
        <Meta>Os passos padrão da operação continuam valendo. Ao concluir um deles, este texto sai e volta o padrão{caso.passo_padrao ? `: “${caso.passo_padrao}”` : ""}.</Meta>
        {caso.passo_livre ? <Btn type="button" variant="outline" disabled={rodar.isPending} onClick={() => enviar("", "Voltou ao passo padrão.")}>Voltar ao passo padrão</Btn> : null}
      </form>
    </Gaveta>
  );
}
