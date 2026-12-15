/**
 * "Configurações > Relatórios" (owner only): which reports are made by themselves and who gets them. Each switch saves the moment it is
 * flipped (a switch that LOOKS on must BE on); the e-mail list is a draft with ONE "Salvar". Under each way of sending, the screen says what
 * the server says it would REALLY do today: a dry run or an e-mail service that is not connected is never shown as if it were sending.
 */
import { useState, type ReactNode } from "react";
import { MutedText, QueryStates, RecusaDoFormulario, ToneDot, UnsavedChangesNotice, useUnsavedChanges, WorkAlert, WorkBox, WorkButton, WorkField, WorkHeading, WORK_INPUT, fieldProps } from "@noctusai/lib/components";
import { Switch } from "@noctusai/lib/design-system";
import { Plus, Trash2 } from "lucide-react";

import { useConfiguracaoRelatorios, useSalvarConfiguracaoRelatorios } from "@/leads/planilha/hooks";
import { useRecusaDeCampo } from "@/leads/planilha/recusa";
import type { ConfigRelatorios, ConfiguracaoRelatorios, EntregaRelatorios } from "@/leads/planilha/types";
import { falhaDoUsuario } from "@/processos/errors";
import { plural } from "@/processos/format";
import { useRascunho } from "./hooks";

type Chave = "semanal_ativo" | "mensal_ativo" | "entregar_whatsapp" | "entregar_email";

function estadoDoWhatsapp(e: EntregaRelatorios["whatsapp"]): { tom: "ok" | "warn"; texto: string; detalhe: string } {
  const quem = e.destinatarios === null ? "Não consegui ler quem recebe." : e.destinatarios === 0 ? "Hoje não há ninguém na lista de quem recebe."
    : `${plural(e.destinatarios, "pessoa na lista", "pessoas na lista")}${e.implantacao ? " (só o grupo de implantação, por enquanto)" : ""}.`;
  const semFone = e.sem_telefone ? ` ${plural(e.sem_telefone, "está sem telefone e não recebe", "estão sem telefone e não recebem")}.` : "";
  return e.estado === "simulado"
    ? { tom: "warn", texto: "Ainda em teste: ninguém recebe", detalhe: `O sistema anota o envio, mas a mensagem não sai. ${quem}${semFone}` }
    : { tom: e.destinatarios ? "ok" : "warn", texto: e.destinatarios ? "Enviando de verdade" : "Ninguém vai receber", detalhe: `${quem}${semFone}` };
}

function Chaves({ c }: { c: ConfiguracaoRelatorios }) {
  const salvar = useSalvarConfiguracaoRelatorios();
  const falha = salvar.isError ? falhaDoUsuario(salvar.error)?.mensagem : null;
  const chave = (k: Chave, rotulo: string, dica: ReactNode) => (
    <li className="flex items-start gap-4 py-3">
      <Switch id={`rl-${k}`} checked={c.data[k]} disabled={salvar.isPending} aria-describedby={`rl-${k}-dica`} onCheckedChange={(v) => salvar.mutate({ [k]: v })} />
      <div className="min-w-0"><label htmlFor={`rl-${k}`} className="text-base font-semibold text-foreground">{rotulo}</label><div id={`rl-${k}-dica`} className="text-sm text-muted-foreground">{dica}</div></div>
    </li>
  );
  const zap = estadoDoWhatsapp(c.entrega.whatsapp);
  const semEmail = c.entrega.email.estado === "nao_configurado";
  const nadaChega = (c.data.semanal_ativo || c.data.mensal_ativo) && !c.data.entregar_whatsapp && !c.data.entregar_email;
  return (
    <WorkBox aria-labelledby="rl-chaves" className="space-y-4" aria-busy={salvar.isPending || undefined}>
      <div><WorkHeading id="rl-chaves">Relatórios dos leads</WorkHeading><MutedText>Ligue ou desligue. A mudança vale na hora.</MutedText></div>
      {falha ? <WorkAlert>{falha}</WorkAlert> : null}
      <ul className="divide-y divide-border">
        {chave("semanal_ativo", "Relatório da semana", "Toda segunda-feira às 7h, com a semana que passou.")}
        {chave("mensal_ativo", "Relatório do mês", "Todo dia 1º às 7h, com o mês que passou.")}
        {chave("entregar_whatsapp", "Avisar pelo WhatsApp", <span className="mt-1 grid justify-items-start gap-1" data-testid="estado-whatsapp"><ToneDot tone={zap.tom}>{zap.texto}</ToneDot><span>{zap.detalhe}</span></span>)}
        {chave("entregar_email", "Mandar por e-mail", <span className="mt-1 grid justify-items-start gap-1" data-testid="estado-email">
          <ToneDot tone={semEmail ? "warn" : "ok"}>{semEmail ? "Ainda não funciona: nada é enviado" : "Pronto para enviar"}</ToneDot>
          <span>{semEmail ? "O serviço de e-mail do sistema ainda não está ligado. Você já pode deixar a lista pronta." : c.data.emails.length ? `Vai para ${plural(c.data.emails.length, "endereço", "endereços")} da lista abaixo.` : "A lista abaixo está vazia: ninguém vai receber."}</span>
        </span>)}
      </ul>
      {nadaChega ? <MutedText>Com os dois envios desligados, os relatórios são feitos e ficam guardados em Leads, na aba Relatórios.</MutedText> : null}
    </WorkBox>
  );
}

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CAMPOS = ["emails"] as const;

function Emails({ salvos }: { salvos: ConfigRelatorios["emails"] }) {
  const [lista, setLista] = useRascunho(salvos);
  const { dirty } = useUnsavedChanges(lista, salvos);
  const salvar = useSalvarConfiguracaoRelatorios();
  const recusa = useRecusaDeCampo(CAMPOS);
  const [novo, setNovo] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const adicionar = () => {
    const e = novo.trim().toLowerCase();
    if (!e) return;
    if (!EMAIL.test(e)) { setErro("Este e-mail não parece certo. Exemplo: nome@empresa.com.br"); return; }
    if (!lista.includes(e)) setLista((l) => [...l, e]);
    setNovo(""); setErro(null); recusa.limpar();
  };
  const enviar = () => {
    // an address typed and not added yet would be lost without a word
    if (novo.trim()) { setErro("Toque em Adicionar para pôr este e-mail na lista, ou apague o que está escrito."); return; }
    recusa.limpar();
    salvar.mutate({ emails: lista }, { onError: recusa.registrar });
  };
  const mensagem = erro ?? recusa.campos.emails ?? null;
  return (
    <WorkBox aria-labelledby="rl-emails" className="space-y-4">
      <WorkHeading id="rl-emails">Quem recebe por e-mail</WorkHeading>
      <RecusaDoFormulario recusa={recusa.topo} id="falha-emails" />
      {lista.length ? (
        <ul className="space-y-2" data-testid="lista-emails">
          {lista.map((e) => (
            <li key={e} className="flex items-center justify-between gap-3 border-b border-border pb-2 last:border-0">
              <span className="min-w-0 [overflow-wrap:anywhere]">{e}</span>
              <WorkButton type="button" variant="outline" aria-label={`Tirar ${e}`} onClick={() => setLista((l) => l.filter((x) => x !== e))}><Trash2 className="h-5 w-5" /></WorkButton>
            </li>
          ))}
        </ul>
      ) : <MutedText>Nenhum e-mail na lista.</MutedText>}
      <div className="flex flex-wrap items-end gap-2">
        <WorkField id="rl-novo-email" label="Novo e-mail" error={mensagem}>
          <input {...fieldProps("rl-novo-email", mensagem)} type="email" className={WORK_INPUT} value={novo} maxLength={200} autoComplete="off"
            onChange={(e) => { setNovo(e.target.value); setErro(null); }} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); adicionar(); } }} />
        </WorkField>
        <WorkButton type="button" variant="outline" onClick={adicionar} disabled={!novo.trim()}><Plus className="mr-1 h-5 w-5" />Adicionar</WorkButton>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <WorkButton type="button" variant="primary" busy={salvar.isPending} disabled={!dirty} onClick={enviar}>Salvar lista</WorkButton>
        {dirty ? <WorkButton type="button" variant="outline" onClick={() => { setLista(salvos); recusa.limpar(); }}>Desfazer</WorkButton> : null}
        <UnsavedChangesNotice dirty={dirty} />
      </div>
    </WorkBox>
  );
}

export default function RelatoriosLeadsConfig() {
  const q = useConfiguracaoRelatorios();
  return <div className="space-y-5" data-testid="configuracoes-relatorios"><QueryStates q={q} empty={null}>{(c) => <><Chaves c={c} /><Emails salvos={c.data.emails} /></>}</QueryStates></div>;
}
