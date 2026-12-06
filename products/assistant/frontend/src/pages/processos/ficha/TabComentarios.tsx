/**
 * Comments: per process and per front. `visibilidade` (D21): `status` = on the Status timeline (corretor + staff), `equipe` =
 * staff only (never in `/status`). The staff default is `equipe`; the corretor chooses either. The comment appears the instant
 * it is sent (optimistic stand-in) and is replaced by the server's row.
 */
import { useState } from "react";
import { toast } from "sonner";

import { fDataHora } from "@/processos/format";
import { toastErro } from "@/processos/errors";
import { useComentar, useComentarios } from "@/processos/hooks";
import type { Comentario, Visibilidade } from "@/processos/types";
import { Btn, Chip, Estados, Field, Meta, TEXTAREA, Vazio } from "@/processos/components/ui";

export function ComentarioLista({ itens }: { itens: Comentario[] }) {
  if (!itens.length) return <Meta>Nenhum comentário ainda.</Meta>;
  return (
    <ul className="space-y-2">
      {itens.map((c) => (
        <li key={c.comentario_id} className="rounded-md border border-border p-3 text-sm">
          <Meta>
            {fDataHora(c.em)} · {c.autor.nome} {c.visibilidade === "equipe" ? <Chip>só equipe</Chip> : <Chip tone="info">visível no Status</Chip>}
          </Meta>
          <p className="whitespace-pre-wrap">{c.texto}</p>
        </li>
      ))}
    </ul>
  );
}

export function ComentarioForm({ processoId, trilha, staff, rotulo = "Comentar" }: { processoId: string; trilha: string | null; staff: boolean; rotulo?: string }) {
  const [texto, setTexto] = useState("");
  const [vis, setVis] = useState<Visibilidade>(staff ? "equipe" : "status");
  const [erro, setErro] = useState<string | null>(null);
  const { comentar, isPending } = useComentar(processoId, { nome: "Você", papel: staff ? "staff" : "corretor" });
  const id = `cm-${processoId}-${trilha ?? "geral"}`;
  return (
    <form
      noValidate
      className="space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (!texto.trim()) return setErro("Escreva o comentário.");
        setErro(null);
        const enviado = texto.trim();
        setTexto("");
        comentar({ texto: enviado, trilha, visibilidade: vis }, {
          onSuccess: () => toast.success("Comentário enviado."),
          onError: (e) => { setTexto(enviado); toastErro(e); },
        });
      }}
    >
      <Field id={id} label={rotulo}>
        <textarea id={id} className={TEXTAREA} rows={2} maxLength={2000} value={texto} aria-invalid={erro ? true : undefined} onChange={(e) => { setTexto(e.target.value); setErro(null); }} />
        {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
      </Field>
      <fieldset className="space-y-1">
        <legend className="text-sm font-medium">Quem vê</legend>
        <div className="flex flex-wrap gap-4">
          <label className="flex min-h-11 items-center gap-2 text-sm"><input type="radio" name={`${id}-vis`} checked={vis === "status"} onChange={() => setVis("status")} className="h-4 w-4" />Visível no Status</label>
          <label className="flex min-h-11 items-center gap-2 text-sm"><input type="radio" name={`${id}-vis`} checked={vis === "equipe"} onChange={() => setVis("equipe")} className="h-4 w-4" />Só equipe ONE</label>
        </div>
      </fieldset>
      <Btn type="submit" variant="primary" busy={isPending}>{rotulo}</Btn>
    </form>
  );
}

export default function TabComentarios({ processoId }: { processoId: string }) {
  const q = useComentarios(processoId);
  return (
    <section className="space-y-3 rounded-lg border border-border bg-card p-4" aria-labelledby="coms-h">
      <h2 id="coms-h" className="text-base font-semibold">Comentários</h2>
      <Meta>Por processo e por frente. Comentários internos nunca aparecem para o corretor.</Meta>
      <Estados q={q} isEmpty={(d) => d.length === 0} vazio={<Vazio>Nenhum comentário ainda. Escreva o primeiro abaixo.</Vazio>} skeletonRows={2}>
        {(d) => <ComentarioLista itens={d} />}
      </Estados>
      <ComentarioForm processoId={processoId} trilha={null} staff />
    </section>
  );
}
