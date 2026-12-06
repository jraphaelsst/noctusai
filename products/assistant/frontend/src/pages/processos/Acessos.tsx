/**
 * `/processos/acessos` -- who follows each process. Dono and admins see every process; a corretor only the ones he is in, and
 * only the Status. Granting/revoking is a command; revoking takes effect on that user's very next read (server-side sync
 * projection), and the row leaves this list the instant it is clicked (optimistic, rolled back on a refusal).
 */
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";

import { toastErro } from "@/processos/errors";
import { processoKeys, useEquipe, useLista, useParticipantes, useRodar } from "@/processos/hooks";
import type { Participante } from "@/processos/types";
import { Btn, Card, Chip, Estados, Field, INPUT, Meta, Vazio } from "@/processos/components/ui";

const PAPEL: Record<string, string> = { dono: "Dono", admin: "Admin", corretor: "Corretor" };

export default function Acessos() {
  const [sp, setSp] = useSearchParams();
  const lista = useLista({ filtro: "todos", etapa: "", q: "" });
  const equipe = useEquipe(true);
  const processoId = sp.get("processo") ?? (lista.data?.data[0]?.processo_id ?? null);
  const parts = useParticipantes(processoId);
  const { run, isPending } = useRodar(processoId ?? "");
  const qc = useQueryClient();
  const [novo, setNovo] = useState("");

  const ativos = (parts.data ?? []).filter((p) => p.ativo && !p.implicito && p.papel === "corretor");
  const disponiveis = (equipe.data ?? []).filter((m) => m.corretor && m.ativo && !ativos.some((p) => p.user_id === m.user_id));

  function remover(p: Participante) {
    if (!processoId) return;
    const key = processoKeys.participantes(processoId);
    const antes = qc.getQueryData<Participante[]>(key);
    qc.setQueryData<Participante[]>(key, (old) => old?.filter((x) => x.user_id !== p.user_id));
    run("acesso_revogado", { user_id: p.user_id }, { sucesso: `Acesso de ${p.nome} removido.`, onError: () => qc.setQueryData(key, antes) });
  }
  function conceder(e: React.FormEvent) {
    e.preventDefault();
    if (!processoId || !novo) return;
    const m = disponiveis.find((x) => x.user_id === novo);
    run("acesso_concedido", { user_id: novo }, { sucesso: `${m?.nome ?? "O corretor"} agora acompanha este processo.`, onSuccess: () => setNovo("") });
  }

  return (
    <div className="mx-auto w-full max-w-3xl space-y-4">
      <h1 className="text-2xl font-bold">Acessos</h1>
      <Card as="div">
        <Estados q={lista} isEmpty={(d) => d.data.length === 0} skeletonRows={1} vazio={<Vazio>Nenhum processo ainda. Registre uma proposta para dar acesso a um corretor.</Vazio>}>
          {(d) => (
            <Field id="acc-proc" label="Processo">
              <select id="acc-proc" className={INPUT} value={processoId ?? ""} onChange={(e) => setSp({ processo: e.target.value }, { replace: true })}>
                {d.data.map((p) => <option key={p.processo_id} value={p.processo_id}>{p.imovel.titulo} · {p.imovel.codigo}{"corretor" in p ? ` · ${p.corretor.nome}` : ""}</option>)}
              </select>
            </Field>
          )}
        </Estados>
        <h2 className="text-base font-semibold">Corretores que acompanham este processo</h2>
        <Meta>Dono e admins veem todos os processos. Corretores só veem os processos em que estão aqui, e só a aba Status. Remover tem efeito na hora.</Meta>
        {processoId ? (
          <Estados q={parts} isEmpty={() => ativos.length === 0} skeletonRows={1} vazio={<Vazio>Nenhum corretor acompanha este processo ainda.</Vazio>}>
            {() => (
              <ul className="space-y-2" data-testid="participantes">
                {ativos.map((p) => (
                  <li key={p.user_id} className="flex items-center justify-between gap-2 rounded-md border border-border p-3 text-sm">
                    <span>{p.nome} <Chip>{PAPEL[p.papel]}</Chip>{p.registrou_proposta ? <Meta>registrou a proposta</Meta> : null}</span>
                    <Btn type="button" variant="destructive" busy={isPending} onClick={() => remover(p)} aria-label={`Remover acesso de ${p.nome}`}>Remover acesso</Btn>
                  </li>
                ))}
              </ul>
            )}
          </Estados>
        ) : null}
        {processoId && disponiveis.length ? (
          <form onSubmit={conceder} className="flex flex-col gap-2 sm:flex-row sm:items-end">
            <div className="flex-1">
              <Field id="acc-novo" label="Corretor">
                <select id="acc-novo" className={INPUT} value={novo} onChange={(e) => setNovo(e.target.value)}>
                  <option value="">Escolha o corretor</option>
                  {disponiveis.map((m) => <option key={m.user_id} value={m.user_id}>{m.nome}</option>)}
                </select>
              </Field>
            </div>
            <Btn type="submit" variant="primary" disabled={!novo} busy={isPending}>Dar acesso</Btn>
          </form>
        ) : null}
      </Card>

      <Card aria-labelledby="papeis-h">
        <h2 id="papeis-h" className="text-base font-semibold">Papéis no sistema</h2>
        <Meta>Só o Gilson concede ou retira papéis; por segurança isso exige o código do celular e não é feito por esta tela.</Meta>
        <Estados q={equipe} isEmpty={(d) => d.length === 0} skeletonRows={1} vazio={null}>
          {(d) => (
            <table className="w-full text-sm">
              <thead><tr className="text-left text-muted-foreground"><th scope="col" className="py-1">Pessoa</th><th scope="col" className="py-1">Papel</th></tr></thead>
              <tbody>{d.map((m) => <tr key={m.user_id} className="border-t border-border"><td className="py-2">{m.nome}</td><td className="py-2">{PAPEL[m.papel]}{m.ativo ? "" : " (inativo)"}</td></tr>)}</tbody>
            </table>
          )}
        </Estados>
      </Card>
    </div>
  );
}
