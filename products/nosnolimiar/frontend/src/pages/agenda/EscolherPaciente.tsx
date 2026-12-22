/** Pick the patient of an hour: search the existing ones, or register a new one right here (the same create as the list). */
import * as React from "react";
import { isValidPhone, normalizePhone } from "@noctusai/lib";
import { fieldProps, useDebouncedValue, WORK_INPUT, WorkAlert, WorkButton, WorkField } from "@noctusai/lib/components";

import { clientsHooks } from "@/lib/crm";
import { textoDaFalha } from "@/lib/portalAdmin";

export interface Escolhida {
  id: string;
  name: string;
}
const MAX = 8;

function NovaPaciente({ inicial, onCriada, onVoltar }: { inicial: string; onCriada: (p: Escolhida) => void; onVoltar: () => void }) {
  const criar = clientsHooks.useCreateClient();
  const [nome, setNome] = React.useState(inicial);
  const [telefone, setTelefone] = React.useState("");
  const [tentou, setTentou] = React.useState(false);
  const semNome = tentou && !nome.trim() ? "Escreva o nome." : null;
  const foneRuim = tentou && telefone.trim() && !isValidPhone(telefone) ? "Confira o número, com DDD." : null;
  const salvar = () => {
    setTentou(true);
    if (!nome.trim() || (telefone.trim() && !isValidPhone(telefone))) return;
    const phone = telefone.trim() ? normalizePhone(telefone) : null;
    criar.mutate({ name: nome.trim(), ...(phone ? { phone } : {}) }, { onSuccess: (c) => onCriada({ id: c.id, name: c.name }) });
  };
  // Enter registers the patient; it must not submit the hour's own form around this one.
  const noEnter = (e: React.KeyboardEvent) => {
    if (e.key !== "Enter") return;
    e.preventDefault();
    salvar();
  };
  return (
    <div className="grid gap-4 rounded-lg border border-border p-4">
      <WorkField id="nova-nome" label="Nome da paciente" error={semNome}>
        <input {...fieldProps("nova-nome", semNome)} value={nome} onChange={(e) => setNome(e.target.value)} onKeyDown={noEnter} autoComplete="off" className={WORK_INPUT} />
      </WorkField>
      <WorkField id="nova-fone" label="WhatsApp (opcional)" error={foneRuim}>
        <input {...fieldProps("nova-fone", foneRuim)} type="tel" inputMode="tel" value={telefone} onChange={(e) => setTelefone(e.target.value)} onKeyDown={noEnter} autoComplete="off" className={WORK_INPUT} />
      </WorkField>
      {criar.isError && <WorkAlert>{textoDaFalha(criar.error, "Não foi possível cadastrar. Tente de novo.")}</WorkAlert>}
      <div className="flex flex-wrap gap-2.5">
        <WorkButton type="button" variant="outline" busy={criar.isPending} onClick={salvar}>Cadastrar e escolher</WorkButton>
        <WorkButton type="button" variant="outline" onClick={onVoltar}>Voltar à busca</WorkButton>
      </div>
    </div>
  );
}

export function EscolherPaciente({ valor, onEscolher, erro }: { valor: Escolhida | null; onEscolher: (p: Escolhida | null) => void; erro?: string | null }) {
  const [busca, setBusca] = React.useState("");
  const [nova, setNova] = React.useState(false);
  const q = useDebouncedValue(busca.trim());
  const lista = clientsHooks.useClientsList(q ? { q } : {});
  if (valor) {
    return (
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-4">
        <p>Paciente: <strong>{valor.name}</strong></p>
        <WorkButton type="button" variant="outline" onClick={() => onEscolher(null)}>Trocar</WorkButton>
      </div>
    );
  }
  if (nova) return <NovaPaciente inicial={busca.trim()} onCriada={onEscolher} onVoltar={() => setNova(false)} />;
  const achadas = lista.data ?? [];
  return (
    <div className="grid gap-3">
      <WorkField id="paciente-busca" label="Paciente" hint="Busque pelo nome ou telefone." error={erro}>
        <input {...fieldProps("paciente-busca", erro, "hint")} type="search" value={busca} onChange={(e) => setBusca(e.target.value)} onKeyDown={(e) => e.key === "Enter" && e.preventDefault()} autoComplete="off" className={WORK_INPUT} />
      </WorkField>
      {lista.showSkeleton ? (
        <p role="status" className="text-muted-foreground">Buscando…</p>
      ) : lista.isError && !lista.data ? (
        <WorkAlert onRefresh={() => void lista.refetch()} refreshLabel="Tentar de novo">Não consegui buscar as pacientes.</WorkAlert>
      ) : achadas.length === 0 ? (
        <p role="status" className="text-muted-foreground">{q ? "Ninguém com esse nome." : "Nenhuma paciente cadastrada ainda."}</p>
      ) : (
        <ul className="grid gap-1.5" aria-label="Pacientes encontradas">
          {achadas.slice(0, MAX).map((c) => (
            <li key={c.id}>
              <button type="button" onClick={() => onEscolher({ id: c.id, name: c.name })} className="min-h-11 w-full rounded-md border border-border px-3 text-left hover:bg-accent focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">
                {c.name}
              </button>
            </li>
          ))}
          {achadas.length > MAX && <li className="text-sm text-muted-foreground">Há mais. Escreva o nome para encontrar.</li>}
        </ul>
      )}
      <div><WorkButton type="button" variant="outline" onClick={() => setNova(true)}>Nova paciente</WorkButton></div>
    </div>
  );
}
