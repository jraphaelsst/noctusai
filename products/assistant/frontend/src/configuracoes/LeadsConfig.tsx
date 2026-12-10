/**
 * "Configurações > Leads" (owner only): who distributes and who works the leads (each switch saves the moment it is flipped: a switch
 * that LOOKS on must BE on), and the module's configuration (closing reasons + the default responsible) as a draft with ONE "Salvar":
 * the screen says when there are unsaved changes. Every field of the stored configuration this screen does not edit goes back untouched.
 */
import { useMemo, useState } from "react";
import {
  MutedText, QueryStates, UnsavedChangesNotice, useUnsavedChanges, WorkAlert, WorkBox, WorkButton, WorkField, WorkHeading, WORK_INPUT,
} from "@noctusai/lib/components";
import { Switch } from "@noctusai/lib/design-system";
import { ArrowDown, ArrowUp, Plus, Trash2 } from "lucide-react";

import { useConfiguracaoLead, useCorretores } from "@/leads/hooks";
import type { ConfiguracaoLead, Corretor } from "@/leads/types";
import { chaveDoRotulo, conteudoLeads, type MembroLead, type MotivoLead, type PapelLead } from "./api";
import { MENSAGEM_DESATUALIZADO, useEquipeLeads, useRascunho, useSalvarConfiguracaoLeads, useSalvarPapeis } from "./hooks";

const PAPEIS: { papel: PapelLead; rotulo: string; dica: string }[] = [
  { papel: "coordenacao", rotulo: "Coordenação", dica: "distribui os leads" },
  { papel: "gerencia", rotulo: "Gerência", dica: "trabalha os leads" },
];

function Equipe() {
  const equipe = useEquipeLeads();
  const salvar = useSalvarPapeis();
  return (
    <WorkBox aria-labelledby="cfg-leads-equipe" className="space-y-4">
      <div>
        <WorkHeading id="cfg-leads-equipe">Equipe dos leads</WorkHeading>
        <MutedText>Ligue ou desligue. A mudança vale na hora.</MutedText>
      </div>
      {salvar.falha ? <WorkAlert>{salvar.falha.desatualizado ? MENSAGEM_DESATUALIZADO : salvar.falha.mensagem}</WorkAlert> : null}
      <QueryStates q={equipe} empty={<MutedText>Ninguém na equipe ainda.</MutedText>} isEmpty={(d) => d.length === 0}>
        {(membros) => (
          <ul className="divide-y divide-border" data-testid="cfg-leads-equipe">
            {membros.map((m) => <Membro key={m.user_id} m={m} ocupado={salvar.pendente === m.user_id}
              alternar={(papel, ligado) => {
                const atuais = m.papeis.filter((p): p is PapelLead => p === "coordenacao" || p === "gerencia");
                const papeis = ligado ? [...new Set([...atuais, papel])] : atuais.filter((p) => p !== papel);
                salvar.salvar("papeis", { userId: m.user_id, papeis: PAPEIS.map((x) => x.papel).filter((p) => papeis.includes(p)) });
              }} />)}
          </ul>
        )}
      </QueryStates>
    </WorkBox>
  );
}

function Membro({ m, ocupado, alternar }: { m: MembroLead; ocupado: boolean; alternar: (papel: PapelLead, ligado: boolean) => void }) {
  const nome = m.nome || "Sem nome";
  return (
    <li className="flex flex-wrap items-center justify-between gap-3 py-3" aria-busy={ocupado || undefined}>
      <span className="text-base font-semibold text-foreground">{nome}{m.papeis.includes("dono") ? <span className="ml-2 text-sm font-normal text-muted-foreground">(dono)</span> : null}</span>
      <div className="flex flex-wrap gap-6">
        {PAPEIS.map(({ papel, rotulo, dica }) => {
          const id = `cfg-${papel}-${m.user_id}`;
          return (
            <div key={papel} className="flex items-center gap-2">
              <Switch id={id} checked={m.papeis.includes(papel)} disabled={ocupado} aria-label={`${rotulo} — ${nome}`}
                onCheckedChange={(v) => alternar(papel, v)} />
              <label htmlFor={id} className="text-base text-foreground">{rotulo} <span className="text-sm text-muted-foreground">({dica})</span></label>
            </div>
          );
        })}
      </div>
    </li>
  );
}

interface Rascunho { motivos: MotivoLead[]; responsavel: string }
const rascunhoDe = (cfg: ConfiguracaoLead): Rascunho => ({
  motivos: cfg.motivos.map((x) => ({ chave: x.chave, rotulo: x.rotulo ?? "" })),
  responsavel: cfg.entrada?.responsavel_id ?? "",
});

function Configuracao({ cfg, corretores }: { cfg: ConfiguracaoLead; corretores: Corretor[] }) {
  const salvo = useMemo(() => rascunhoDe(cfg), [cfg]);
  const [rascunho, setRascunho] = useRascunho(salvo);
  const { dirty } = useUnsavedChanges(rascunho, salvo);
  const salvar = useSalvarConfiguracaoLeads();
  const [novo, setNovo] = useState("");
  const [aviso, setAviso] = useState<string | null>(null);

  const mudarMotivos = (motivos: MotivoLead[]) => setRascunho((r) => ({ ...r, motivos }));
  const mover = (i: number, d: -1 | 1) => {
    const m = [...rascunho.motivos];
    [m[i], m[i + d]] = [m[i + d], m[i]];
    mudarMotivos(m);
  };
  const adicionar = () => {
    const rotulo = novo.trim();
    if (!rotulo) return;
    mudarMotivos([...rascunho.motivos, { chave: chaveDoRotulo(rotulo, new Set(rascunho.motivos.map((x) => x.chave))), rotulo }]);
    setNovo("");
  };
  const enviar = () => {
    setAviso(null);
    if (rascunho.motivos.some((x) => !x.rotulo.trim())) { setAviso("Todo motivo precisa de um nome."); return; }
    const conteudo = conteudoLeads(cfg, rascunho.motivos.map((x) => ({ chave: x.chave, rotulo: x.rotulo.trim() })), rascunho.responsavel || null);
    if (!conteudo) { setAviso("Não foi possível ler toda a configuração. Recarregue a página e tente de novo."); return; }
    salvar.salvar("configuracao", { versao_base: cfg.versao, conteudo });
  };
  const ativos = corretores.some((c) => c.id === rascunho.responsavel) || !rascunho.responsavel;

  return (
    <WorkBox aria-labelledby="cfg-leads-config" className="space-y-5">
      <WorkHeading id="cfg-leads-config">Atendimento dos leads</WorkHeading>

      <WorkField id="cfg-responsavel" label="Responsável padrão" hint="Quem fica com o lead até a coordenação passar para um corretor.">
        <select id="cfg-responsavel" className={WORK_INPUT} value={rascunho.responsavel}
          onChange={(e) => setRascunho((r) => ({ ...r, responsavel: e.target.value }))}>
          <option value="">Ninguém</option>
          {!ativos ? <option value={rascunho.responsavel}>Pessoa que não está mais ativa</option> : null}
          {corretores.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
        </select>
      </WorkField>

      <div className="space-y-3">
        <div>
          <p className="text-base font-medium text-foreground">Motivos para encerrar um lead</p>
          <MutedText>Aparecem nesta ordem quando alguém encerra um lead. Mudar o nome não muda os leads já encerrados.</MutedText>
        </div>
        <ol className="space-y-2" data-testid="cfg-motivos">
          {rascunho.motivos.map((mo, i) => (
            <li key={mo.chave} className="flex items-center gap-2">
              <input aria-label={`Nome do motivo ${i + 1}`} className={WORK_INPUT} value={mo.rotulo} maxLength={120}
                onChange={(e) => mudarMotivos(rascunho.motivos.map((x, j) => (j === i ? { ...x, rotulo: e.target.value } : x)))} />
              <WorkButton type="button" variant="outline" aria-label={`Subir ${mo.rotulo || "motivo"}`} disabled={i === 0} onClick={() => mover(i, -1)}><ArrowUp className="h-5 w-5" /></WorkButton>
              <WorkButton type="button" variant="outline" aria-label={`Descer ${mo.rotulo || "motivo"}`} disabled={i === rascunho.motivos.length - 1} onClick={() => mover(i, 1)}><ArrowDown className="h-5 w-5" /></WorkButton>
              <WorkButton type="button" variant="outline" aria-label={`Tirar ${mo.rotulo || "motivo"}`} onClick={() => mudarMotivos(rascunho.motivos.filter((_, j) => j !== i))}><Trash2 className="h-5 w-5" /></WorkButton>
            </li>
          ))}
        </ol>
        <div className="flex items-end gap-2">
          <WorkField id="cfg-novo-motivo" label="Novo motivo">
            <input id="cfg-novo-motivo" className={WORK_INPUT} value={novo} maxLength={120} placeholder="Ex.: Achou caro"
              onChange={(e) => setNovo(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); adicionar(); } }} />
          </WorkField>
          <WorkButton type="button" variant="outline" onClick={adicionar} disabled={!novo.trim()}><Plus className="mr-1 h-5 w-5" />Adicionar</WorkButton>
        </div>
      </div>

      {aviso ? <WorkAlert>{aviso}</WorkAlert> : null}
      {salvar.falha ? <WorkAlert>{salvar.falha.desatualizado ? MENSAGEM_DESATUALIZADO : salvar.falha.mensagem}</WorkAlert> : null}
      <div className="flex flex-wrap items-center gap-3">
        <WorkButton type="button" variant="primary" busy={salvar.isPending} disabled={!dirty} onClick={enviar}>Salvar</WorkButton>
        {dirty ? <WorkButton type="button" variant="outline" onClick={() => setRascunho(salvo)}>Desfazer</WorkButton> : null}
        <UnsavedChangesNotice dirty={dirty} />
      </div>
    </WorkBox>
  );
}

export default function LeadsConfig() {
  const cfg = useConfiguracaoLead();
  const corretores = useCorretores();
  return (
    <div className="space-y-5" data-testid="configuracoes-leads">
      <Equipe />
      <QueryStates q={cfg} empty={null}>
        {(c) => (
          <QueryStates q={corretores} empty={null}>
            {(lista) => <Configuracao cfg={c} corretores={lista} />}
          </QueryStates>
        )}
      </QueryStates>
    </div>
  );
}
