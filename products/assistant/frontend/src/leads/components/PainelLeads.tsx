/**
 * "Painel" of Leads, in the kit's painel: four figures (each opens the list it counts) and simple bars. The numbers are the server's
 * `GET /numeros` as sent: where the open leads stand (a bar per situation, each opens the list on that stage), how each broker is
 * doing, why leads ended, and how many went quiet and came back. Nothing is computed here.
 */
import { useNavigate } from "react-router-dom";
import { BarRow, BarsBox, FigureGrid, FigureTile } from "@noctusai/lib/components";

import { Meta } from "@/processos/components/ui";
import { plural } from "@/processos/format";
import { useNumerosLead } from "../hooks";
import type { NumerosLead } from "../types";
import { infoDe } from "../status";
import { Estados } from "./Estados";

function Conteudo({ n }: { n: NumerosLead }) {
  const ir = useNavigate();
  const abertas = n.por_situacao.filter((s) => s.situacao !== "encerrado");
  const maior = Math.max(1, ...abertas.map((s) => s.total));
  const maiorEnc = Math.max(1, ...n.encerramentos.map((e) => e.total));
  return (
    <div className="ws-fade">
      <FigureGrid>
        <FigureTile to="/leads/todos" value={String(n.totais.chegaram)} label="chegaram" />
        <FigureTile to="/leads/todos" value={String(n.totais.em_andamento)} label="em andamento" />
        <FigureTile to="/leads/todos?situacao=visita_marcada" value={String(n.totais.visitas_feitas)} label="visitas feitas" />
        <FigureTile to="/leads/todos?situacao=proposta" value={String(n.totais.propostas)} label="viraram proposta" />
      </FigureGrid>
      <div className="grid items-start gap-6 [grid-template-columns:minmax(0,1.7fr)_minmax(0,1fr)] max-[860px]:grid-cols-1">
        <BarsBox title="Onde estão os leads">
          {abertas.map((s) => (
            <BarRow key={s.situacao} label={s.rotulo || infoDe(s.situacao).rotulo} n={s.total} max={maior} color={infoDe(s.situacao).cor} onOpen={() => ir(`/leads/todos?situacao=${s.situacao}`)} />
          ))}
          {abertas.some((s) => s.mais_antigo_dias) ? <Meta className="mt-2">O mais antigo espera há {Math.max(...abertas.map((s) => s.mais_antigo_dias ?? 0))} dias.</Meta> : null}
        </BarsBox>
        <div className="grid gap-6">
          <BarsBox title="Por corretor">
            {n.por_corretor.length ? (
              <table className="w-full text-left">
                <thead className="text-sm text-muted-foreground"><tr><th scope="col" className="py-1 font-normal">Corretor</th><th scope="col" className="py-1 text-right font-normal">Leads</th><th scope="col" className="py-1 text-right font-normal">Visitas</th><th scope="col" className="py-1 text-right font-normal">Propostas</th></tr></thead>
                <tbody>
                  {n.por_corretor.map((c) => (
                    <tr key={c.corretor_id} className="border-t border-border"><th scope="row" className="py-2 font-semibold">{c.nome}</th><td className="py-2 text-right tabular-nums">{c.leads}</td><td className="py-2 text-right tabular-nums">{c.visitas}</td><td className="py-2 text-right tabular-nums">{c.propostas}</td></tr>
                  ))}
                </tbody>
              </table>
            ) : <Meta>Nenhum lead com corretor ainda.</Meta>}
          </BarsBox>
          <BarsBox title="Por que encerraram">
            {n.encerramentos.length ? n.encerramentos.map((e) => <BarRow key={e.motivo_chave ?? e.rotulo} label={e.rotulo} n={e.total} max={maiorEnc} color="#8b93a1" />) : <Meta>Nenhum lead encerrado.</Meta>}
          </BarsBox>
          <BarsBox title="Clientes que ficaram sem resposta">
            <p>{plural(n.silencio.ficaram_sem_resposta, "ficou sem resposta", "ficaram sem resposta")}. {plural(n.silencio.responderam_depois, "respondeu depois", "responderam depois")}.</p>
          </BarsBox>
        </div>
      </div>
    </div>
  );
}

export function PainelLeads() {
  const q = useNumerosLead();
  return (
    <div aria-busy={q.isRefreshing || undefined}>
      <Estados q={q} skeletonRows={4} vazio={null}>{(n) => <Conteudo n={n} />}</Estados>
    </div>
  );
}
