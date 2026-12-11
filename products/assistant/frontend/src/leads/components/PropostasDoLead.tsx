/**
 * The proposals of ONE lead: the same client may have several deals going at the same time, each one tied to its property. One row per process:
 * the property, where the process stands, and the link to it. The row reads the process's own status (the same read the process page uses, one
 * cache entry); while it loads the row says so, and a person who may not read that process still gets the link.
 */
import { Link } from "react-router-dom";

import { useStatus } from "@/processos/hooks";
import { Meta } from "@/processos/components/ui";

function Linha({ id, n, varios }: { id: string; n: number; varios: boolean }) {
  const s = useStatus(id);
  const nome = varios ? `Ver o processo ${n}` : "Ver o processo";
  return (
    <li className="flex flex-wrap items-baseline gap-x-3 gap-y-1" data-testid="proposta-do-lead">
      {s.data ? (
        <>
          <strong className="font-semibold [overflow-wrap:anywhere]">{s.data.imovel.titulo || s.data.imovel.codigo || "Imóvel ainda não escolhido"}</strong>
          <span className="text-muted-foreground">{s.data.etapa_didatica.rotulo}</span>
        </>
      ) : s.showSkeleton ? <Meta>Carregando a proposta...</Meta> : <Meta>Proposta {varios ? n : ""}</Meta>}
      <Link to={`/processos/${id}`} className="ws-link inline-flex min-h-11 items-center font-semibold">{nome}</Link>
    </li>
  );
}

export function PropostasDoLead({ processos }: { processos: string[] }) {
  return (
    <section aria-label="Propostas deste lead" className="mt-3.5">
      {processos.length > 1 ? <p className="font-semibold">{processos.length} propostas ao mesmo tempo</p> : null}
      <ul className="grid gap-1">
        {processos.map((p, k) => <Linha key={p} id={p} n={k + 1} varios={processos.length > 1} />)}
      </ul>
    </section>
  );
}
