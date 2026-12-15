/** A refusal of the leads table door names ONE field (`{detail, code, campo}`): the sentence goes next to that field; with no field of this form, at the top. */
import { useCallback, useState } from "react";
import { recusaDoFormulario, type RecusaDeSubmit } from "@noctusai/lib/form-refusal";

import { falhaDoUsuario, toProcessoError } from "@/processos/errors";

export function campoDaRecusa(err: unknown): string | null {
  const { campo } = toProcessoError(err).extra;
  return typeof campo === "string" ? campo : null;
}

/** `topo` = the form-level sentence, or null when a field shows it already. */
export function useRecusaDeCampo(camposDoForm: readonly string[]) {
  const [estado, setEstado] = useState<{ recusa: RecusaDeSubmit; campos: Record<string, string> } | null>(null);
  const registrar = useCallback((err: unknown) => {
    const recusa = recusaDoFormulario(err, { mensagem: falhaDoUsuario(err)?.mensagem });
    const campos: Record<string, string> = {};
    for (const [k, v] of Object.entries(recusa.campos)) if (camposDoForm.includes(k)) campos[k] = v;
    const campo = campoDaRecusa(err);
    if (campo && camposDoForm.includes(campo)) campos[campo] = recusa.mensagem;
    setEstado({ recusa, campos });
    return campos;
  }, [camposDoForm]);
  const limpar = useCallback(() => setEstado(null), []);
  return { registrar, limpar, campos: estado?.campos ?? {}, topo: estado && !Object.keys(estado.campos).length ? estado.recusa : null };
}
