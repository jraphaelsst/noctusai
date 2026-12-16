/**
 * "Cadastrar chave": the imóvel code (filled in when opened from the imóvel page), what the key opens, an optional
 * description and how many identical copies -- each copy is its own key with its own label. On success the new
 * keys appear in the lists at once (the server's answer is written into the cache).
 */
import { useState } from "react";

import { WORK_INPUT, WorkAlert, WorkDrawer, WorkField } from "@noctusai/lib/components";

import { TIPO_ROTULO, type Chave, type TipoChave, useCriarChaves } from "@/hooks/useChaveiro";
import { mensagemErroServidor } from "@/lib/erroServidor";

export function NovaChaveDrawer({ aberto, aoFechar, codigoInicial = "", aoCriar }: {
  aberto: boolean;
  aoFechar: () => void;
  codigoInicial?: string;
  aoCriar?: (chaves: Chave[]) => void;
}) {
  const [codigo, setCodigo] = useState(codigoInicial);
  const [tipo, setTipo] = useState<TipoChave>("porta");
  const [descricao, setDescricao] = useState("");
  const [quantidade, setQuantidade] = useState(1);
  const criar = useCriarChaves();
  const formId = "nova-chave";

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    criar.mutate(
      { codigo_imovel: codigo.trim().toUpperCase(), tipo, descricao: descricao.trim() || undefined, quantidade },
      { onSuccess: (r) => { aoCriar?.(r.chaves); aoFechar(); } },
    );
  };

  return (
    <WorkDrawer
      open={aberto}
      onClose={aoFechar}
      title="Cadastrar chave"
      description="Cada cópia vira uma chave com etiqueta própria."
      dirty={!!descricao || codigo !== codigoInicial}
      formId={formId}
      primary={quantidade > 1 ? `Cadastrar ${quantidade} chaves` : "Cadastrar chave"}
      busy={criar.isPending}
      blocked={!codigo.trim()}
    >
      <form id={formId} onSubmit={enviar} className="grid gap-[18px]" data-testid="form-nova-chave">
        <WorkField id="nova-chave-codigo" label="Código do imóvel">
          <input id="nova-chave-codigo" className={WORK_INPUT} value={codigo} maxLength={40} placeholder="Ex.: ONE10520"
            onChange={(e) => setCodigo(e.target.value)} readOnly={!!codigoInicial} autoComplete="off" />
        </WorkField>
        <WorkField id="nova-chave-tipo" label="O que a chave abre">
          <select id="nova-chave-tipo" className={WORK_INPUT} value={tipo} onChange={(e) => setTipo(e.target.value as TipoChave)}>
            {(Object.keys(TIPO_ROTULO) as TipoChave[]).map((t) => <option key={t} value={t}>{TIPO_ROTULO[t]}</option>)}
          </select>
        </WorkField>
        <WorkField id="nova-chave-descricao" label="Descrição (opcional)" hint="Ex.: portão da garagem, apto 101, controle do portão.">
          <input id="nova-chave-descricao" className={WORK_INPUT} value={descricao} maxLength={200} onChange={(e) => setDescricao(e.target.value)} />
        </WorkField>
        <WorkField id="nova-chave-quantidade" label="Quantas cópias iguais">
          <input id="nova-chave-quantidade" type="number" min={1} max={20} className={WORK_INPUT} value={quantidade}
            onChange={(e) => setQuantidade(Math.min(20, Math.max(1, Number(e.target.value) || 1)))} />
        </WorkField>
        {criar.isError ? <WorkAlert>{mensagemErroServidor(criar.error, "Não foi possível cadastrar a chave.")}</WorkAlert> : null}
      </form>
    </WorkDrawer>
  );
}
