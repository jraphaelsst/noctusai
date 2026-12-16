/** A labelled select of the forms here: a first "nothing" option, the ones in use, and the current one even when it was switched off. */
import { Field, INPUT, campoProps } from "@/processos/components/ui";
import type { Opcao } from "../types";

export const emUso = (lista: Opcao[] | undefined, atual: string): [string, string][] =>
  (lista ?? []).filter((o) => o.ativo || o.id === atual).map((o) => [o.id, o.ativo ? o.label : `${o.label} (desligado)`]);

export function Escolha({ id, rotulo, valor, aoMudar, opcoes, vazio, dica, erro }: {
  id: string; rotulo: string; valor: string; aoMudar: (v: string) => void; opcoes: readonly (readonly [string, string])[]; vazio?: string; dica?: string; erro?: string | null;
}) {
  return (
    <Field id={id} label={rotulo} hint={dica} erro={erro}>
      <select {...campoProps(id, erro, dica)} className={INPUT} value={valor} onChange={(e) => aoMudar(e.target.value)}>
        {vazio !== undefined ? <option value="">{vazio}</option> : null}
        {opcoes.map(([v, r]) => <option key={v} value={v}>{r}</option>)}
      </select>
    </Field>
  );
}
