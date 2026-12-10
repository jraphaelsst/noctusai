/**
 * "Configurações > Processos" (owner only): who is responsible for the steps of an accepted sale, who takes over after the keys, and who
 * may approve the contract. One draft, one "Salvar" (the screen says when there are unsaved changes); only active members of the staff
 * (dono / administrador) can be chosen, as the server requires.
 */
import { useMemo } from "react";
import {
  MutedText, QueryStates, UnsavedChangesNotice, useUnsavedChanges, WorkAlert, WorkBox, WorkButton, WorkField, WorkHeading, WORK_INPUT,
} from "@noctusai/lib/components";
import { Switch } from "@noctusai/lib/design-system";

import { useEquipe } from "@/processos/hooks";
import type { Membro } from "@/processos/types";
import type { ConfiguracaoProcessos, Titular } from "./api";
import { MENSAGEM_DESATUALIZADO, useConfiguracaoProcessos, useRascunho, useSalvarConfiguracaoProcessos } from "./hooks";

interface Rascunho { responsavel_padrao: string; responsavel_pos_venda: string; aprovadores: string[]; avisos_implantacao: string[] }
const rascunhoDe = (c: ConfiguracaoProcessos): Rascunho => ({
  responsavel_padrao: c.responsavel_padrao.user_id ?? "",
  responsavel_pos_venda: c.responsavel_pos_venda.user_id ?? "",
  aprovadores: [...c.aprovadores].sort(),
  avisos_implantacao: [...c.avisos_implantacao].sort(),
});

const PROBLEMA: Record<string, string> = {
  nao_configurado: "Ainda ninguém foi escolhido. Sem essa pessoa os processos ficam parados.",
  mais_de_um_titular: "Hoje há mais de uma pessoa marcada. Escolha só uma.",
  inativo: "A pessoa escolhida não está mais ativa. Escolha outra.",
};

function Escolha({ id, label, hint, titular, valor, pessoas, mudar }: {
  id: string; label: string; hint: string; titular: Titular; valor: string; pessoas: Membro[]; mudar: (v: string) => void;
}) {
  const problema = titular.problema && valor === (titular.user_id ?? "") ? PROBLEMA[titular.problema] ?? null : null;
  return (
    <WorkField id={id} label={label} hint={hint} error={problema}>
      <select id={id} className={WORK_INPUT} value={valor} onChange={(e) => mudar(e.target.value)}>
        {!valor ? <option value="">Escolha uma pessoa</option> : null}
        {pessoas.map((p) => <option key={p.user_id} value={p.user_id}>{p.nome}</option>)}
      </select>
    </WorkField>
  );
}

function Formulario({ cfg, equipe }: { cfg: ConfiguracaoProcessos; equipe: Membro[] }) {
  const salvo = useMemo(() => rascunhoDe(cfg), [cfg]);
  const [rascunho, setRascunho] = useRascunho(salvo);
  const { dirty } = useUnsavedChanges(rascunho, salvo);
  const salvar = useSalvarConfiguracaoProcessos();
  const pessoas = equipe.filter((m) => m.ativo && (m.papel === "dono" || m.papel === "admin"));
  const completo = !!rascunho.responsavel_padrao && !!rascunho.responsavel_pos_venda;

  const enviar = () => salvar.salvar("configuracao", {
    versao_base: cfg.versao,
    responsavel_padrao: rascunho.responsavel_padrao,
    responsavel_pos_venda: rascunho.responsavel_pos_venda,
    aprovadores: rascunho.aprovadores,
    avisos_implantacao: rascunho.avisos_implantacao,
  });

  return (
    <WorkBox aria-labelledby="cfg-processos" className="space-y-5" data-testid="configuracoes-processos">
      <WorkHeading id="cfg-processos">Processos de venda</WorkHeading>
      <Escolha id="cfg-resp-padrao" label="Responsável padrão das etapas" hint="Quem cuida de cada etapa de uma venda aceita, até a entrega das chaves."
        titular={cfg.responsavel_padrao} valor={rascunho.responsavel_padrao} pessoas={pessoas}
        mudar={(v) => setRascunho((r) => ({ ...r, responsavel_padrao: v }))} />
      <Escolha id="cfg-resp-pos" label="Responsável pelo pós-venda" hint="Quem cuida da venda depois da entrega das chaves e dos processos encerrados."
        titular={cfg.responsavel_pos_venda} valor={rascunho.responsavel_pos_venda} pessoas={pessoas}
        mudar={(v) => setRascunho((r) => ({ ...r, responsavel_pos_venda: v }))} />

      <fieldset className="space-y-2">
        <legend className="text-base font-medium text-foreground">Quem pode aprovar o contrato</legend>
        <MutedText>O dono sempre pode aprovar. Marque quem mais pode.</MutedText>
        <ul className="space-y-2" data-testid="cfg-aprovadores">
          {pessoas.map((p) => {
            const id = `cfg-aprova-${p.user_id}`;
            const marcado = rascunho.aprovadores.includes(p.user_id);
            return (
              <li key={p.user_id} className="flex items-center gap-3">
                <Switch id={id} checked={marcado} aria-label={`Pode aprovar o contrato — ${p.nome}`}
                  onCheckedChange={(v) => setRascunho((r) => ({
                    ...r, aprovadores: (v ? [...r.aprovadores, p.user_id] : r.aprovadores.filter((u) => u !== p.user_id)).sort(),
                  }))} />
                <label htmlFor={id} className="text-base text-foreground">{p.nome}</label>
              </li>
            );
          })}
        </ul>
      </fieldset>

      <fieldset className="space-y-2" data-testid="cfg-implantacao">
        <legend className="text-base font-medium text-foreground">Modo implantação</legend>
        <MutedText>
          Enquanto estiver ligado, todos os avisos dos processos vão para as pessoas escolhidas aqui, e não para os responsáveis.
          Use durante a implantação para conferir os avisos. Para desligar, desmarque todas as pessoas.
        </MutedText>
        <p className="text-base font-medium text-foreground" data-testid="cfg-implantacao-estado">
          {rascunho.avisos_implantacao.length ? "Ligado" : "Desligado"}
        </p>
        <ul className="space-y-2">
          {pessoas.map((p) => {
            const id = `cfg-implantacao-${p.user_id}`;
            const marcado = rascunho.avisos_implantacao.includes(p.user_id);
            return (
              <li key={p.user_id} className="flex items-center gap-3">
                <Switch id={id} checked={marcado} aria-label={`Recebe todos os avisos — ${p.nome}`}
                  onCheckedChange={(v) => setRascunho((r) => ({
                    ...r, avisos_implantacao: (v ? [...r.avisos_implantacao, p.user_id] : r.avisos_implantacao.filter((u) => u !== p.user_id)).sort(),
                  }))} />
                <label htmlFor={id} className="text-base text-foreground">{p.nome}</label>
              </li>
            );
          })}
        </ul>
      </fieldset>

      {salvar.falha ? <WorkAlert>{salvar.falha.desatualizado ? MENSAGEM_DESATUALIZADO : salvar.falha.mensagem}</WorkAlert> : null}
      <div className="flex flex-wrap items-center gap-3">
        <WorkButton type="button" variant="primary" busy={salvar.isPending} disabled={!dirty || !completo} onClick={enviar}>Salvar</WorkButton>
        {dirty ? <WorkButton type="button" variant="outline" onClick={() => setRascunho(salvo)}>Desfazer</WorkButton> : null}
        <UnsavedChangesNotice dirty={dirty} />
      </div>
    </WorkBox>
  );
}

export default function ProcessosConfig() {
  const cfg = useConfiguracaoProcessos();
  const equipe = useEquipe();
  return (
    <QueryStates q={cfg} empty={null}>
      {(c) => (
        <QueryStates q={equipe} empty={null}>
          {(e) => <Formulario cfg={c} equipe={e} />}
        </QueryStates>
      )}
    </QueryStates>
  );
}
