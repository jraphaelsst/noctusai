/**
 * `/leads/:id/<aba>` -- ONE lead as a record page: the header (way back, client, situation, "Mais opções", the four-step bar) and the
 * tabs Resumo | Cliente | Documentos | Histórico as real URLs (Documentos: the minimum documentation per lead stage + the upload). Resumo is ONE tinted card with the single question of the situation, beside a small
 * facts box. What each person can answer comes from the server's `acoes`; the role from GET /eu. "Virou proposta" opens the existing
 * Nova proposta form pre-filled from `proposta_sugerida`; only after that process really exists does it link it to the lead.
 */
import { useCallback, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { SectionTabsPage, WorkScreen, type SectionTab } from "@noctusai/lib/components";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";

import { PAGE, ListSkeleton, Meta, useAoAbrir } from "@/processos/components/ui";
import { Aviso } from "@/leads/components/Aviso";
import { ClienteLead, CabecalhoLead, HistoricoLead, ResumoLead } from "@/leads/components/Caso";
import { DocumentosLead } from "@/leads/components/DocumentosLead";
import { Estados } from "@/leads/components/Estados";
import { GavetaDaAcao } from "@/leads/components/Gavetas";
import { ProximoPasso } from "@/leads/components/ProximoPasso";
import { VendedoresDoLead } from "@/leads/components/VendedoresDoLead";
import { PARAMS_TAREFAS, ehEquipe, leadKeys, useCasoLead, useConfiguracaoLead, useEuLead, useListaLeads, useRodarLead } from "@/leads/hooks";
import type { CasoLead, CreditoLead, FormaPagamento, ImovelDaProposta } from "@/leads/types";

export function voltarPara(): string {
  try { return `/leads/${window.sessionStorage.getItem("leads.aba") || "tarefas"}`; } catch { return "/leads/tarefas"; }
}

/** The state the Nova proposta form receives to pre-fill itself and to link the process back to this lead. */
/** `forma`: how the person pays as the lead knows it (sent with the link so the server can tell a cash proposal from a financed one); `credito`: the approval to carry into the proposal. */
export interface EstadoProposta { lead: { id: string; nome: string; telefone: string | null; sugerida: CasoLead["proposta_sugerida"]; forma?: FormaPagamento | null; credito?: CreditoLead | null } }

/** Which property a proposal starts with: the one asked for (a visited property's button), else the only visited one; `perguntar` (or no property recorded for a visit) = the form asks. */
export function sugeridaDaProposta(c: CasoLead, imovel?: ImovelDaProposta): CasoLead["proposta_sugerida"] {
  const base = c.proposta_sugerida;
  if (!base) return base;
  const visitados = c.visitados ?? [];
  const escolhido = imovel ?? (c.situacao === "visitou" ? (visitados.length === 1 ? visitados[0] : "perguntar") : c.situacao === "proposta" ? "perguntar" : undefined);
  if (!escolhido) return base;
  if (escolhido === "perguntar") return { ...base, imovel_codigo: null, imovel_titulo: null, valor_centavos: null };
  return { ...base, imovel_codigo: escolhido.codigo, imovel_titulo: escolhido.titulo, valor_centavos: escolhido.valor_centavos };
}

export default function LeadFicha() {
  const { id = "" } = useParams();
  const { state } = useLocation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const eu = useEuLead();
  const equipe = ehEquipe(eu.data);
  const caso = useCasoLead(id, equipe);
  const configuracao = useConfiguracaoLead(equipe);
  const tarefas = useListaLeads(PARAMS_TAREFAS, equipe);
  const rodar = useRodarLead(id);
  const [aberta, setAberta] = useState<{ comando: string; inicial?: string } | null>(null);
  const [aviso, setAviso] = useState<string | null>((state as { mensagem?: string } | null)?.mensagem ?? null);
  const nome = caso.data?.cliente.nome ?? "";
  useAoAbrir(nome || "Lead");
  useBreadcrumbTrail([{ label: "Leads", href: voltarPara() }, { label: nome || "Lead" }]);
  const sumir = useCallback(() => setAviso(null), []);

  if (eu.showSkeleton) return <div className={PAGE}><ListSkeleton rows={3} /></div>;
  if (eu.data && !equipe)
    return <WorkScreen><div className={PAGE} data-testid="sem-acesso"><h1 className="text-xl font-semibold">Você não tem acesso a esta página</h1><Meta>Leads é da equipe de atendimento.</Meta><Link to="/" className="ws-link inline-flex min-h-11 items-center font-semibold">Voltar ao início</Link></div></WorkScreen>;

  const proximoDaLista = (tarefas.data?.itens ?? []).find((i) => i.id !== id && i.tarefa !== null);
  const verProximo = proximoDaLista
    ? { aoVer: () => { setAviso(null); navigate(`/leads/${proximoDaLista.id}`); } }
    : null;
  const feito = (mensagem: string) => { setAviso(mensagem); void qc.invalidateQueries({ queryKey: leadKeys.lists() }); };
  const abrir = (comando: string, inicial?: string) => { rodar.limpar(); setAberta({ comando, inicial }); };

  return (
    <WorkScreen aria-busy={caso.isRefreshing || undefined}>
      <Estados q={caso} skeletonRows={3} vazio={null}>
        {(c) => {
          const ativo = eu.data?.ativo ?? false;
          const irParaProposta = (forma?: FormaPagamento, imovel?: ImovelDaProposta) => navigate("/processos/novo", { state: { lead: { id: c.id, nome: c.cliente.nome, telefone: c.cliente.telefone, sugerida: sugeridaDaProposta(c, imovel), forma: forma ?? c.forma_pagamento ?? null, credito: c.credito ?? null } } satisfies EstadoProposta });
          const escolher = (comando: string) => (comando === "registrar_proposta" ? irParaProposta() : abrir(comando));
          const acaoAberta = aberta ? c.acoes.find((a) => a.comando === aberta.comando) : undefined;
          const pode = (cmd: string) => ativo && c.acoes.some((a) => a.comando === cmd);
          const abas: SectionTab[] = [
            { key: "resumo", label: "Resumo", render: () => (
              <ResumoLead caso={c} aoAbrir={ativo ? abrir : undefined}>
                <ProximoPasso caso={c} ativo={ativo} rodar={rodar} aoAbrir={abrir} aoProposta={irParaProposta} aoFeito={feito} falhaAqui={!aberta} />
                <VendedoresDoLead casoId={c.id} ativo={ativo} />
              </ResumoLead>
            ) },
            { key: "cliente", label: "Cliente", render: () => <ClienteLead caso={c} configuracao={configuracao.data} aoEditar={pode("salvar_perfil") ? () => abrir("salvar_perfil") : null} /> },
            { key: "documentos", label: "Documentos", render: () => <DocumentosLead casoId={c.id} /> },
            { key: "historico", label: "Histórico", render: () => <HistoricoLead caso={c} aoAnotar={pode("anotar") ? () => abrir("anotar") : null} /> },
          ];
          return (
            <>
              <SectionTabsPage
                basePath={`/leads/${id}`}
                title="Seções do lead"
                variant="underline"
                className="space-y-5"
                header={<CabecalhoLead caso={c} voltar={voltarPara()} aoEscolher={escolher} comMenu={ativo} />}
                sections={abas}
              />
              {aberta && acaoAberta ? <GavetaDaAcao caso={c} acao={acaoAberta} rodar={rodar} inicial={aberta.inicial} aoProposta={irParaProposta} aoAbrir={abrir} aoFechar={() => { setAberta(null); rodar.limpar(); }} aoFeito={feito} /> : null}
              {aviso ? <Aviso texto={aviso} aoSumir={sumir} proximo={verProximo} /> : null}
            </>
          );
        }}
      </Estados>
    </WorkScreen>
  );
}
