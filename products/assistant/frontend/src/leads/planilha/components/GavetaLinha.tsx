/**
 * One line of the leads table in the kit's side drawer: adding one (no `linha`) or changing one. Only the date and the property code are
 * asked for; the rest can stay empty, as in the spreadsheet. A change sends ONLY the fields that changed, so a value the old spreadsheet
 * had is never rewritten by accident. A refusal is written on the field it names and what was typed stays.
 */
import { useEffect, useId, useMemo, useState } from "react";
import { DateField } from "@noctusai/lib/inputs";
import { RecusaDoFormulario } from "@noctusai/lib/components";
import { focarPrimeiroInvalido } from "@noctusai/lib/form-refusal";

import { SEED_GRANDE } from "@/processos/components/ComposicaoForm";
import { Gaveta } from "@/processos/components/Gaveta";
import { Alerta, Field, INPUT, TEXTAREA, campoProps } from "@/processos/components/ui";
import { hojeIso } from "@/processos/format";
import { useOpcoes, useSalvarLinha } from "../hooks";
import { PLANOS, TEMPERATURAS, TIPOS, TRANSACOES, pares } from "../palavras";
import { useRecusaDeCampo } from "../recusa";
import type { CorpoLinha, LinhaLead, TipoLead } from "../types";
import { Escolha, emUso } from "./Escolha";

const CAMPOS = ["data_entrada", "codigo_imovel", "cliente_nome", "contato", "origem_id", "transacao", "atendente_id", "corretor_id", "tipo_lead", "temperatura", "anuncio_tier", "observacoes"] as const;
type Campo = (typeof CAMPOS)[number];
type Rascunho = Record<Campo, string>;

const rascunhoDe = (l: LinhaLead | null): Rascunho => ({
  data_entrada: l?.data_entrada ?? hojeIso(), codigo_imovel: l?.codigo_imovel ?? "", cliente_nome: l?.cliente_nome ?? "", contato: l?.contato ?? "",
  origem_id: l?.origem?.id ?? "", transacao: l?.transacao ?? "", atendente_id: l?.atendente?.id ?? "", corretor_id: l?.corretor?.id ?? "",
  tipo_lead: l?.tipo_lead ?? "novo", temperatura: l?.temperatura ?? "", anuncio_tier: l?.anuncio_tier ?? "", observacoes: l?.observacoes ?? "",
});

/** The body: in an edit only what changed (an emptied field goes as `null`), in a new line only what was filled. */
export function corpoDaLinha(r: Rascunho, antes: Rascunho | null): CorpoLinha {
  const corpo: Record<string, string | null> = {};
  for (const k of CAMPOS) {
    const v = r[k].trim();
    if (antes ? v !== antes[k].trim() : v !== "") corpo[k] = v || null;
  }
  return corpo as CorpoLinha;
}

export function GavetaLinha({ linha, aoFechar, aoSalvo }: { linha: LinhaLead | null; aoFechar: () => void; aoSalvo: (mensagem: string) => void }) {
  const formId = `linha-${useId().replace(/:/g, "")}`;
  const opcoes = useOpcoes();
  const salvar = useSalvarLinha();
  const [antes] = useState(() => rascunhoDe(linha));
  const [r, setR] = useState<Rascunho>(antes);
  const [dataInvalida, setDataInvalida] = useState(false);
  const [erros, setErros] = useState<Partial<Record<Campo, string>>>({});
  const [mais, setMais] = useState(() => !!linha && !!(linha.temperatura || linha.anuncio_tier || linha.observacoes));
  const recusa = useRecusaDeCampo(CAMPOS);
  const corpo = useMemo(() => corpoDaLinha(r, linha ? antes : null), [r, antes, linha]);
  const mudou = CAMPOS.some((k) => r[k] !== antes[k]);
  const erro = (k: Campo) => erros[k] ?? recusa.campos[k];
  const mudar = (k: Campo) => (v: string) => { setR((x) => ({ ...x, [k]: v })); setErros((x) => ({ ...x, [k]: undefined })); };
  const temRecusa = Object.keys(recusa.campos).length > 0;
  useEffect(() => { if (temRecusa) requestAnimationFrame(() => focarPrimeiroInvalido()); }, [temRecusa]);

  function enviar() {
    const e: Partial<Record<Campo, string>> = {};
    if (!r.data_entrada && !dataInvalida) e.data_entrada = "Diga o dia em que o lead chegou.";
    // an old line of the spreadsheet may have no code: it can stay without one, but a code is never erased
    if (!r.codigo_imovel.trim() && (!linha || antes.codigo_imovel)) e.codigo_imovel = "Digite o código do imóvel.";
    setErros(e);
    if (Object.keys(e).length || dataInvalida) { requestAnimationFrame(() => focarPrimeiroInvalido()); return; }
    if (linha && !Object.keys(corpo).length) { aoFechar(); return; }
    recusa.limpar();
    salvar.mutate({ id: linha?.id, corpo }, {
      onSuccess: () => { aoFechar(); aoSalvo(linha ? "Lead corrigido." : "Lead adicionado à planilha."); },
      onError: (err) => { const campos = recusa.registrar(err); if (["tipo_lead", "temperatura", "anuncio_tier", "observacoes"].some((k) => campos[k])) setMais(true); },
    });
  }

  const texto = (k: Campo, id: string, rotulo: string, max: number, dica?: string) => (
    <Field id={id} label={rotulo} hint={dica} erro={erro(k)}>
      <input {...campoProps(id, erro(k), dica)} className={INPUT} value={r[k]} maxLength={max} autoComplete="off" onChange={(ev) => mudar(k)(ev.target.value)} />
    </Field>
  );
  const eraNaPlanilha = (atual: unknown, cru: string | null | undefined) => (!atual && cru ? `Na planilha antiga estava “${cru}”.` : undefined);

  return (
    <Gaveta aberta aoFechar={aoFechar} titulo={linha ? "Corrigir lead" : "Adicionar à planilha"} sujo={mudou} formId={formId} principal={linha ? "Salvar" : "Adicionar"} ocupado={salvar.isPending}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <RecusaDoFormulario recusa={recusa.topo} id="falha-linha" />
        <div className={SEED_GRANDE}>
          <DateField id="ln-data" label="Dia em que chegou" value={r.data_entrada} max={hojeIso()} error={erro("data_entrada")} onValidityChange={setDataInvalida} onChange={mudar("data_entrada")} />
        </div>
        {texto("codigo_imovel", "ln-codigo", "Código do imóvel", 60, linha && !antes.codigo_imovel ? "Esta linha não tinha código. Pode deixar em branco." : undefined)}
        {texto("cliente_nome", "ln-nome", "Nome do cliente", 200)}
        {texto("contato", "ln-contato", "Telefone ou e-mail", 120)}
        {opcoes.isError && !opcoes.data ? <Alerta onAtualizar={() => void opcoes.refetch()}>Não consegui carregar os canais e as pessoas.</Alerta> : null}
        <Escolha id="ln-canal" rotulo="Canal (de onde veio)" valor={r.origem_id} aoMudar={mudar("origem_id")} opcoes={emUso(opcoes.data?.canais, r.origem_id)} vazio="Não sei" erro={erro("origem_id")} dica={eraNaPlanilha(linha?.origem, linha?.origem_raw)} />
        <Escolha id="ln-negocio" rotulo="Negócio" valor={r.transacao} aoMudar={mudar("transacao")} opcoes={pares(TRANSACOES)} vazio="Não sei" erro={erro("transacao")} />
        <Escolha id="ln-atendente" rotulo="Atendente" valor={r.atendente_id} aoMudar={mudar("atendente_id")} opcoes={emUso(opcoes.data?.atendentes, r.atendente_id)} vazio="Ninguém ainda" erro={erro("atendente_id")} dica={eraNaPlanilha(linha?.atendente, linha?.atendente_raw)} />
        <Escolha id="ln-corretor" rotulo="Corretor" valor={r.corretor_id} aoMudar={mudar("corretor_id")} opcoes={emUso(opcoes.data?.corretores, r.corretor_id)} vazio="Ninguém ainda" erro={erro("corretor_id")} dica={eraNaPlanilha(linha?.corretor, linha?.corretor_raw)} />
        {mais ? (
          <>
            <Escolha id="ln-tipo" rotulo="É um cliente novo?" valor={r.tipo_lead} aoMudar={(v) => mudar("tipo_lead")(v as TipoLead)} opcoes={pares(TIPOS)} erro={erro("tipo_lead")} />
            <Escolha id="ln-temperatura" rotulo="Temperatura" valor={r.temperatura} aoMudar={mudar("temperatura")} opcoes={Object.entries(TEMPERATURAS).map(([k, t]) => [k, t.rotulo] as const)} vazio="Não sei" erro={erro("temperatura")} />
            <Escolha id="ln-plano" rotulo="Tipo do anúncio" valor={r.anuncio_tier} aoMudar={mudar("anuncio_tier")} opcoes={antes.anuncio_tier && !(antes.anuncio_tier in PLANOS) ? [...pares(PLANOS), [antes.anuncio_tier, antes.anuncio_tier] as const] : pares(PLANOS)} vazio="Não sei" erro={erro("anuncio_tier")} />
            <Field id="ln-obs" label="Observações" erro={erro("observacoes")}>
              <textarea {...campoProps("ln-obs", erro("observacoes"))} className={TEXTAREA} value={r.observacoes} maxLength={2000} onChange={(e) => mudar("observacoes")(e.target.value)} />
            </Field>
          </>
        ) : <button type="button" onClick={() => setMais(true)} className="min-h-11 justify-self-start font-semibold text-primary underline">Mais campos (temperatura, anúncio, observações)</button>}
        <p className="sr-only" aria-live="polite">{salvar.isPending ? "Salvando" : ""}</p>
      </form>
    </Gaveta>
  );
}
