/**
 * "Escrevente responsável" of a CASH sale: who handles the deed. The options come from `GET /catalogo` (`escreventes`), never from
 * this code; "Outro" opens a box for the name. It is optional everywhere: the proposal saves without it and the sale's page can set
 * or change it later (command `escrevente_definido`, refused by the server for a financed sale).
 */
import { useId, useState } from "react";

import { falhaDoUsuario } from "../errors";
import { useComando } from "../hooks";
import type { Catalogo } from "../types";
import { Escolhas } from "./ComposicaoForm";
import { Gaveta } from "./Gaveta";
import { Alerta, Field, INPUT, campoProps, cx } from "./ui";

export interface EscreventeState { codigo: string; nome: string }
export const escreventeVazio = (): EscreventeState => ({ codigo: "", nome: "" });
/** The wire value (`null` = none chosen). */
export const toEscrevente = (s: EscreventeState) => (s.codigo ? { codigo: s.codigo, ...(s.codigo === "outro" ? { nome: s.nome.trim() } : {}) } : null);
export const erroDoEscrevente = (s: EscreventeState): string | null => (s.codigo === "outro" && !s.nome.trim() ? "Digite o nome do escrevente." : null);

export function EscreventeCampos({ id, value, onChange, catalogo, erro }: { id: string; value: EscreventeState; onChange: (v: EscreventeState) => void; catalogo: Catalogo; erro?: string | null }) {
  return (
    <div className="space-y-3" data-testid="escrevente">
      <Escolhas id={`${id}-escrevente`} legenda="Escrevente responsável" dica="Opcional. Pode escolher depois, na página da venda." botoes value={value.codigo}
        onChange={(v) => onChange({ codigo: v, nome: v === "outro" ? value.nome : "" })} opcoes={catalogo.escreventes ?? []} />
      {value.codigo === "outro" ? (
        <Field id={`${id}-escrevente-nome`} label="Nome do escrevente" erro={erro ?? undefined}>
          <input {...campoProps(`${id}-escrevente-nome`, erro ?? undefined)} className={INPUT} value={value.nome} maxLength={120} autoComplete="off" onChange={(e) => onChange({ ...value, nome: e.target.value })} />
        </Field>
      ) : null}
    </div>
  );
}

/** The sale's page: shows the clerk and lets the team set or change it. */
export function DefinirEscrevente({ processoId, catalogo, atual, onFeito, className }: {
  processoId: string; catalogo: Catalogo; atual: { codigo: string; nome: string | null } | null; onFeito?: (mensagem: string) => void; className?: string;
}) {
  const [aberta, setAberta] = useState(false);
  const inicial = (): EscreventeState => ({ codigo: atual?.codigo ?? "", nome: atual?.nome ?? "" });
  const [valor, setValor] = useState<EscreventeState>(inicial);
  const [erro, setErro] = useState<string | null>(null);
  const comando = useComando(processoId);
  const formId = `escr-${useId().replace(/:/g, "")}`;
  const sujo = valor.codigo !== (atual?.codigo ?? "") || valor.nome !== (atual?.nome ?? "");

  function salvar() {
    const falta = erroDoEscrevente(valor);
    if (falta) return setErro(falta);
    setErro(null);
    comando.mutate({ evento: "escrevente_definido", payload: valor.codigo ? (toEscrevente(valor) as Record<string, unknown>) : { codigo: null } }, {
      onSuccess: () => { setAberta(false); onFeito?.("Escrevente salvo."); },
      onError: (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui salvar agora. Tente de novo em instantes."),
    });
  }
  return (
    <>
      <button type="button" onClick={() => { setValor(inicial()); setAberta(true); }}
        className={cx("min-h-[46px] rounded-[11px] border border-border bg-background px-[18px] font-semibold transition hover:brightness-95 active:scale-[0.97] focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55", className)}>
        {atual ? "Trocar o escrevente" : "Definir o escrevente"}
      </button>
      <Gaveta aberta={aberta} aoFechar={() => { setAberta(false); setErro(null); }} titulo="Escrevente responsável" sujo={sujo} formId={formId} principal="Salvar" ocupado={comando.isPending}>
        <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); salvar(); }}>
          {erro && valor.codigo !== "outro" ? <Alerta>{erro}</Alerta> : null}
          <EscreventeCampos id={formId} value={valor} onChange={setValor} catalogo={catalogo} erro={valor.codigo === "outro" ? erro : null} />
        </form>
      </Gaveta>
    </>
  );
}
