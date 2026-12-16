/**
 * `/leads` -- the module. ONE sidebar link (for the team of this module only); the tabs are real URLs (`/leads/tarefas`, `/todos`,
 * `/painel`, `/encerrados` = the board of attendances; `/planilha` = every lead that arrived, one line each; `/relatorios`). A compact header, then the tab; it opens on "Minhas tarefas". Someone who is not in the team sees a calm
 * sentence, never a broken page; with the module off, the existing leads stay readable and a sentence says it is not on yet.
 */
import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { SectionTabsPage, WorkHeader, WorkScreen, type SectionTab } from "@noctusai/lib/components";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";

import { Btn, ListSkeleton, Meta, PAGE, useAoAbrir } from "@/processos/components/ui";
import { ListaLeads } from "@/leads/components/ListaLeads";
import { PainelLeads } from "@/leads/components/PainelLeads";
import { Estados } from "@/leads/components/Estados";
import { Aviso } from "@/leads/components/Aviso";
import { BotaoNovoLead, GavetaNovoLead } from "@/leads/components/NovoLead";
import { podeCriarLead } from "@/leads/novoLead";
import { Relatorios } from "@/leads/planilha/components/Relatorios";
import { TabelaLeads } from "@/leads/planilha/components/TabelaLeads";
import { PARAMS_TAREFAS, ehEquipe, useEuLead, useListaLeads } from "@/leads/hooks";

export default function LeadsLista() {
  useAoAbrir("Leads");
  useBreadcrumbTrail([{ label: "Leads" }]);
  const { pathname, search } = useLocation();
  // The lead page's "Voltar para a lista" returns to the tab the person came from (the tab is the last path segment).
  useEffect(() => {
    const aba = pathname.replace(/\/+$/, "").split("/")[2];
    if (!aba) return;
    try { window.sessionStorage.setItem("leads.aba", aba); } catch { /* storage may be blocked; the link falls back to the first tab */ }
  }, [pathname]);
  const eu = useEuLead();
  const equipe = ehEquipe(eu.data);
  const minhas = useListaLeads(PARAMS_TAREFAS, equipe);
  const aFazer = minhas.data?.contagens.abas.tarefas ?? 0;
  // "Novo lead" of the Processos header lands here with `?novo=1`: the drawer opens at once, and the mark is taken off the address so a reload does not reopen it.
  const navigate = useNavigate();
  const [novoAberto, setNovoAberto] = useState(() => new URLSearchParams(search).has("novo"));
  useEffect(() => {
    if (new URLSearchParams(search).has("novo")) navigate({ pathname, search: "" }, { replace: true });
  }, [search, pathname, navigate]);
  const [cadastrado, setCadastrado] = useState<string | null>(null);
  const sumir = useCallback(() => setCadastrado(null), []);
  // The header's ONE button follows the tab: a line of the spreadsheet, a report, or (on the board) a new attendance.
  const [gaveta, setGaveta] = useState<"planilha" | "relatorios" | null>(null);
  const fecharGaveta = useCallback(() => setGaveta(null), []);

  if (eu.showSkeleton) return <div className={PAGE}><ListSkeleton rows={4} /></div>;
  if (!eu.data) return <div className={PAGE}><Estados q={eu} vazio={null}>{() => null}</Estados></div>;
  if (!equipe)
    return (
      <WorkScreen>
        <div className={PAGE} data-testid="sem-acesso"><h1 className="text-xl font-semibold">Você não tem acesso a Leads</h1><Meta>Esta página é da equipe de atendimento.</Meta><Link to="/" className="ws-link inline-flex min-h-11 items-center font-semibold">Voltar ao início</Link></div>
      </WorkScreen>
    );
  const ativo = eu.data.ativo;

  const abas: SectionTab[] = [
    { key: "tarefas", label: "Minhas tarefas", badge: aFazer > 0 ? <span className="-ml-1 rounded-full bg-primary px-2 text-sm font-normal text-primary-foreground">{aFazer}<span className="sr-only"> para fazer</span></span> : undefined,
      render: () => <ListaLeads aba="tarefas" minhas ativo={ativo} /> },
    { key: "todos", label: "Todos", render: () => <ListaLeads aba="todos" ativo={ativo} /> },
    { key: "painel", label: "Painel", render: () => <PainelLeads /> },
    { key: "encerrados", label: "Encerrados", render: () => <ListaLeads aba="encerrados" ativo={ativo} /> },
    { key: "planilha", label: "Planilha", render: () => <TabelaLeads nova={gaveta === "planilha"} aoFecharNova={fecharGaveta} /> },
    { key: "relatorios", label: "Relatórios", render: () => <Relatorios gerando={gaveta === "relatorios"} aoFecharGerar={fecharGaveta} /> },
  ];

  const aba = pathname.replace(/\/+$/, "").split("/")[2];
  const acao = aba === "planilha" ? <Btn type="button" variant="primary" onClick={() => setGaveta("planilha")}>Adicionar à planilha</Btn>
    : aba === "relatorios" ? <Btn type="button" variant="primary" onClick={() => setGaveta("relatorios")}>Gerar personalizado</Btn>
    : podeCriarLead(eu.data) ? <BotaoNovoLead aoClicar={() => setNovoAberto(true)} /> : undefined;

  return (
    <WorkScreen>
      <SectionTabsPage
        basePath="/leads"
        title="Leads"
        variant="underline"
        className="space-y-5 [&>[role=tabpanel]]:pt-1"
        header={<>
          <WorkHeader title="Leads" action={acao} />
          {!ativo ? <p className="mt-3 rounded-xl bg-muted px-4 py-3" data-testid="modulo-desligado">O módulo Leads ainda não está ligado nesta organização. Os atendimentos que já existem continuam aqui para consulta.</p> : null}
        </>}
        sections={abas}
      />
      {novoAberto && podeCriarLead(eu.data) ? <GavetaNovoLead aoFechar={() => setNovoAberto(false)} aoCriado={(nome) => setCadastrado(`Lead de ${nome} cadastrado.`)} /> : null}
      {cadastrado ? <Aviso texto={cadastrado} aoSumir={sumir} /> : null}
    </WorkScreen>
  );
}
