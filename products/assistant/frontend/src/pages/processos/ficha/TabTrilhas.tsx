/**
 * "Trilhas" tab (and "Proposta" while the process is still a proposal). After the accept, the fronts run in PARALLEL; each
 * card shows its sub-step, next action and blockers, and opens into: sub-step, the catalog's typed fields, next action and
 * the front's comments. Everything the user can do comes from the server's `acoes_permitidas` / `pode.*`, never re-derived.
 */
import { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";
import { DateField, MaskedInput, MoneyInput, digitsOnly, toE164 } from "@noctusai/lib/inputs";

import { fData, hojeIso, PRAZO_LABEL } from "@/processos/format";
import { useCatalogo, useComentarios, useEquipe, useRodar } from "@/processos/hooks";
import type { CampoCatalogo, ProcessoFicha, TrilhaCatalogo, TrilhaFicha } from "@/processos/types";
import { PropostaPanel } from "@/processos/components/PropostaPanel";
import { Btn, Card, Chip, Field, INPUT, Meta, TEXTAREA, cx } from "@/processos/components/ui";
import { ComentarioForm, ComentarioLista } from "./TabComentarios";
import { EvidenciaTrilha } from "./EvidenciaTrilha";

const ROTULO: Record<string, string> = { sinal: "Sinal", docs: "Documentos e certidões", ccv: "Contrato de compra e venda", fin: "Financiamento", esc: "Escritura", registro: "Registro", encerramento: "Encerramento" };

function CampoInput({ c, valor, onChange, id }: { c: CampoCatalogo; valor: unknown; onChange: (v: unknown) => void; id: string }) {
  switch (c.tipo) {
    case "money": return <MoneyInput id={id} label={c.rotulo} value={typeof valor === "number" ? valor : null} onChange={onChange} />;
    case "date": return <DateField id={id} label={c.rotulo} value={typeof valor === "string" ? valor : ""} onChange={onChange} />;
    case "select":
      return (
        <Field id={id} label={c.rotulo}>
          <select id={id} className={INPUT} value={String(valor ?? "")} onChange={(e) => onChange(e.target.value || null)}>
            <option value="">não informado</option>
            {(c.opcoes ?? []).map((o) => <option key={o} value={o}>{o}</option>)}
          </select>
        </Field>
      );
    case "boolean":
      return <label className="flex min-h-11 items-center gap-2 text-sm"><input type="checkbox" className="h-4 w-4" checked={valor === true} onChange={(e) => onChange(e.target.checked)} />{c.rotulo}</label>;
    case "number":
      return <Field id={id} label={c.rotulo}><input id={id} inputMode="numeric" className={INPUT} value={valor == null ? "" : String(valor)} onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value.replace(/\D/g, "")))} /></Field>;
    case "phone":
      return <MaskedInput id={id} label={c.rotulo} kind="tel" value={digitsOnly(typeof valor === "string" ? valor : "").replace(/^55(?=\d{10,11}$)/, "")} onChange={(d) => onChange(toE164(d) ?? (d || null))} />;
    case "cpf":
    case "cnpj":
      return <MaskedInput id={id} label={c.rotulo} kind={c.tipo} value={digitsOnly(typeof valor === "string" ? valor : "")} onChange={(d) => onChange(d || null)} />;
    case "checklist": return null; // TODO(NOC-REMEDIATE[ui-checklist-campo]): the documentos checklist by parte arrives with the catalog's checklist items (post-MVP)
    default:
      return <Field id={id} label={c.rotulo}><input id={id} className={INPUT} value={String(valor ?? "")} onChange={(e) => onChange(e.target.value || null)} /></Field>;
  }
}

function TrilhaCard({ ficha, chave, trilha, cat }: { ficha: ProcessoFicha; chave: string; trilha: TrilhaFicha; cat?: TrilhaCatalogo }) {
  const [aberta, setAberta] = useState(false);
  const { run, isPending } = useRodar(ficha.processo_id);
  const equipe = useEquipe(aberta);
  const comentarios = useComentarios(ficha.processo_id, aberta);
  const [sub, setSub] = useState(trilha.subetapa?.codigo ?? "");
  const [motivo, setMotivo] = useState("");
  const [campos, setCampos] = useState<Record<string, unknown>>(trilha.campos ?? {});
  const [nx, setNx] = useState({ resp: trilha.proxima_acao?.responsavel.user_id ?? "", prazo: trilha.proxima_acao?.prazo ?? "", texto: trilha.proxima_acao?.texto ?? "" });
  const [erroNx, setErroNx] = useState<string | null>(null);
  const [erroMotivo, setErroMotivo] = useState<string | null>(null);

  const concluida = trilha.estado === "concluida";
  const subs = cat?.subetapas ?? [];
  const idxAtual = subs.findIndex((s) => s.codigo === trilha.subetapa?.codigo);
  const idxNovo = subs.findIndex((s) => s.codigo === sub);
  const volta = sub !== (trilha.subetapa?.codigo ?? "") && (sub === "" || idxNovo <= idxAtual);
  const podeEditar = trilha.acoes_permitidas.includes("campos_da_trilha_atualizados");
  const podeProxima = trilha.acoes_permitidas.includes("proxima_acao_definida");
  const doFront = (comentarios.data ?? []).filter((c) => c.trilha === chave);

  const salvarFrente = (e: React.FormEvent) => {
    e.preventDefault();
    const mudados = Object.fromEntries(Object.entries(campos).filter(([k, v]) => v !== (trilha.campos ?? {})[k]));
    if (sub !== (trilha.subetapa?.codigo ?? "")) {
      if (volta) {
        if (!motivo.trim()) return setErroMotivo("Escreva o motivo da correção.");
        return run("subetapa_corrigida", { trilha: chave, subetapa: sub, motivo: motivo.trim() }, { sucesso: "Etapa corrigida.", onSuccess: () => setMotivo("") });
      }
      const edge = subs[idxNovo]?.evento;
      return run(edge, { trilha: chave, ...(Object.keys(mudados).length ? { data: mudados } : {}) }, { sucesso: `${cat?.rotulo ?? ROTULO[chave]} atualizada.` });
    }
    if (Object.keys(mudados).length) run("campos_da_trilha_atualizados", { trilha: chave, campos: mudados }, { sucesso: "Campos salvos." });
  };
  const salvarProxima = (e: React.FormEvent) => {
    e.preventDefault();
    if (!nx.resp || !nx.texto.trim()) return setErroNx("Escolha o responsável e escreva o que precisa ser feito.");
    setErroNx(null);
    run("proxima_acao_definida", { trilha: chave, responsavel_user_id: nx.resp, texto: nx.texto.trim(), ...(nx.prazo ? { prazo: nx.prazo } : {}) }, { sucesso: "Próxima ação salva." });
  };

  return (
    <Card aria-labelledby={`h-${chave}`}>
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 id={`h-${chave}`} className="text-base font-semibold">{cat?.rotulo ?? ROTULO[chave] ?? chave}</h3>
          <p className={cx("text-sm", concluida ? "text-green-700 dark:text-green-400" : "text-muted-foreground")}>
            {concluida ? "concluída" : trilha.subetapa?.rotulo ?? "ainda não começou"}
          </p>
        </div>
        <Btn type="button" variant="ghost" aria-expanded={aberta} onClick={() => setAberta(!aberta)}>
          {aberta ? "Fechar" : "Abrir campos"}
          {aberta ? <ChevronUp className="ml-1 h-4 w-4" aria-hidden="true" /> : <ChevronDown className="ml-1 h-4 w-4" aria-hidden="true" />}
        </Btn>
      </div>
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
        <dt className="text-muted-foreground">Próxima ação</dt>
        <dd>{trilha.proxima_acao && !concluida ? trilha.proxima_acao.texto : <span className="text-muted-foreground">{concluida ? "nada pendente" : "sem próxima ação definida"}</span>}</dd>
        {trilha.proxima_acao && !concluida ? (
          <>
            <dt className="text-muted-foreground">Com</dt>
            <dd><b>{trilha.proxima_acao.responsavel.nome}</b> · {trilha.proxima_acao.prazo ? fData(trilha.proxima_acao.prazo) : "sem prazo"}
              {trilha.prazo_situacao === "atrasado" || trilha.prazo_situacao === "vence_hoje" ? <span className="ml-1 font-medium text-destructive">{PRAZO_LABEL[trilha.prazo_situacao]}</span> : null}</dd>
          </>
        ) : null}
      </dl>
      <EvidenciaTrilha processoId={ficha.processo_id} chave={chave} trilha={trilha} podeEditar={podeEditar} />
      {trilha.bloqueios.map((b) => <p key={b.guarda} className="rounded-md bg-amber-500/10 p-2 text-sm">Bloqueado até: {b.faltando.join(", ")}.</p>)}

      {aberta ? (
        <div className="space-y-4 border-t border-border pt-3">
          {podeEditar ? (
            <form onSubmit={salvarFrente} noValidate className="space-y-3" aria-label={`Atualizar ${cat?.rotulo ?? chave}`}>
              <Field id={`sub-${chave}`} label="Subetapa">
                <select id={`sub-${chave}`} className={INPUT} value={sub} onChange={(e) => setSub(e.target.value)}>
                  <option value="">não iniciada</option>
                  {subs.map((s) => <option key={s.codigo} value={s.codigo}>{s.rotulo}</option>)}
                </select>
              </Field>
              {volta ? (
                <Field id={`mot-${chave}`} label="Motivo da correção" hint="Voltar uma etapa fica registrado no histórico.">
                  <input id={`mot-${chave}`} className={INPUT} value={motivo} aria-invalid={erroMotivo ? true : undefined} onChange={(e) => { setMotivo(e.target.value); setErroMotivo(null); }} />
                  {erroMotivo ? <p role="alert" className="text-xs text-destructive">{erroMotivo}</p> : null}
                </Field>
              ) : null}
              <div className="grid gap-3 sm:grid-cols-2">
                {(cat?.campos ?? []).map((c) => <CampoInput key={c.chave} c={c} id={`f-${chave}-${c.chave}`} valor={campos[c.chave]} onChange={(v) => setCampos((o) => ({ ...o, [c.chave]: v }))} />)}
              </div>
              <Btn type="submit" variant="primary" busy={isPending}>Salvar {(cat?.rotulo ?? ROTULO[chave] ?? "").toLowerCase()}</Btn>
            </form>
          ) : null}

          {podeProxima ? (
            <form onSubmit={salvarProxima} noValidate className="space-y-3" aria-label="Próxima ação">
              <h4 className="text-sm font-semibold">Próxima ação</h4>
              <div className="grid gap-3 sm:grid-cols-2">
                <Field id={`nx-r-${chave}`} label="Responsável">
                  <select id={`nx-r-${chave}`} className={INPUT} value={nx.resp} onChange={(e) => setNx({ ...nx, resp: e.target.value })}>
                    <option value="">Escolha</option>
                    {(equipe.data ?? []).filter((m) => m.ativo).map((m) => <option key={m.user_id} value={m.user_id}>{m.nome}</option>)}
                  </select>
                </Field>
                <DateField id={`nx-p-${chave}`} label="Prazo" value={nx.prazo} onChange={(v) => setNx({ ...nx, prazo: v })} min={hojeIso()} />
              </div>
              <Field id={`nx-t-${chave}`} label="O que precisa ser feito">
                <input id={`nx-t-${chave}`} className={INPUT} maxLength={300} value={nx.texto} onChange={(e) => setNx({ ...nx, texto: e.target.value })} />
              </Field>
              {erroNx ? <p role="alert" className="text-xs text-destructive">{erroNx}</p> : null}
              <div className="flex flex-wrap gap-2">
                <Btn type="submit" variant="primary" busy={isPending}>Salvar próxima ação</Btn>
                {trilha.proxima_acao ? <Btn type="button" variant="outline" onClick={() => run("proxima_acao_removida", { trilha: chave }, { sucesso: "Próxima ação removida." })}>Remover próxima ação</Btn> : null}
              </div>
            </form>
          ) : null}

          <div className="space-y-2">
            <h4 className="text-sm font-semibold">Comentários desta frente <Chip>{doFront.length}</Chip></h4>
            <ComentarioLista itens={doFront} />
            <ComentarioForm processoId={ficha.processo_id} trilha={chave} staff />
          </div>
        </div>
      ) : null}
    </Card>
  );
}

function EncerrarCancelar({ ficha, dono }: { ficha: ProcessoFicha; dono: boolean }) {
  const { run, isPending } = useRodar(ficha.processo_id);
  const [motivoC, setMotivoC] = useState("");
  const [motivoNf, setMotivoNf] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const todasConcluidas = ficha.regua.every((r) => r.estado === "concluida");
  return (
    <div className="space-y-3">
      {ficha.pode.encerrar ? (
        <Card as="div" className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm">{todasConcluidas ? "Todas as frentes concluídas." : "Falta concluir as frentes para encerrar."}</p>
          <Btn type="button" variant="primary" onClick={() => run("processo_encerrado", {}, { sucesso: "Processo encerrado." })} busy={isPending}>Encerrar processo</Btn>
        </Card>
      ) : null}
      {dono && ficha.fase === "em_andamento" ? (
        <details className="rounded-lg border border-border p-3">
          <summary className="min-h-11 cursor-pointer text-sm font-medium leading-[2.75rem]">Encerrar sem a nota fiscal (só você)</summary>
          <form noValidate className="space-y-2" onSubmit={(e) => { e.preventDefault(); if (motivoNf.trim().length < 10) return setErro("Escreva o motivo (pelo menos 10 letras)."); setErro(null); run("processo_encerrado", { sem_nota_fiscal: true, motivo: motivoNf.trim() }, { sucesso: "Processo encerrado sem nota fiscal." }); }}>
            <Meta>Para encerrar, a nota fiscal precisa estar emitida. Você pode encerrar sem ela escrevendo o motivo; fica registrado no Histórico.</Meta>
            <Field id="enc-nf" label="Motivo"><input id="enc-nf" className={INPUT} maxLength={160} value={motivoNf} onChange={(e) => setMotivoNf(e.target.value)} /></Field>
            {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
            <Btn type="submit" variant="destructive" busy={isPending}>Encerrar sem nota fiscal</Btn>
          </form>
        </details>
      ) : null}
      {ficha.fase === "em_andamento" ? (
        <details className="rounded-lg border border-border p-3">
          <summary className="min-h-11 cursor-pointer text-sm font-medium leading-[2.75rem]">Cancelar o processo (desistência ou outro motivo)</summary>
          <form noValidate className="space-y-2" onSubmit={(e) => { e.preventDefault(); if (!motivoC.trim()) return setErro("Escreva o motivo do cancelamento."); setErro(null); run("processo_cancelado", { motivo: motivoC.trim() }, { sucesso: "Processo cancelado." }); }}>
            <Field id="canc-m" label="Motivo"><textarea id="canc-m" className={TEXTAREA} rows={2} value={motivoC} onChange={(e) => setMotivoC(e.target.value)} /></Field>
            {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
            <Btn type="submit" variant="destructive" busy={isPending}>Cancelar processo</Btn>
          </form>
        </details>
      ) : null}
    </div>
  );
}

export default function TabTrilhas({ ficha, dono }: { ficha: ProcessoFicha; dono: boolean }) {
  const catalogo = useCatalogo();
  const emProposta = ficha.fase === "proposta";
  const terminal = ficha.fase === "encerrado" || ficha.fase === "cancelado";
  return (
    <div className="space-y-4">
      {terminal ? (
        <Card as="div">
          <h2 className="text-base font-semibold">{ficha.fase === "encerrado" ? "Processo encerrado" : "Processo cancelado"}</h2>
          {ficha.cancelamento ? <p className="text-sm">{ficha.cancelamento.motivo}</p> : <p className="text-sm">Todas as frentes foram concluídas. A pasta do processo pode ser baixada em Documentos.</p>}
          {ficha.cancelamento ? <Meta>{fData(ficha.cancelamento.em)}</Meta> : null}
        </Card>
      ) : null}
      {(emProposta || terminal) ? <PropostaPanel ficha={ficha} podeAgir={emProposta} /> : null}
      {emProposta ? (
        <TrilhaProposta ficha={ficha} />
      ) : (
        <>
          <p className="text-xs text-muted-foreground">Depois do aceite, várias frentes andam <b>ao mesmo tempo</b>. A etapa principal é a primeira, na ordem, que ainda não terminou.</p>
          {!terminal ? <EncerrarCancelar ficha={ficha} dono={dono} /> : null}
          {!emProposta && !terminal ? <PropostaPanel ficha={ficha} podeAgir={false} /> : null}
          <div className="space-y-3">
            {ficha.regua.map((r) => (
              <TrilhaCard key={r.trilha} ficha={ficha} chave={r.trilha} trilha={ficha.trilhas[r.trilha]} cat={catalogo.data?.trilhas.find((t) => t.chave === r.trilha)} />
            ))}
          </div>
        </>
      )}
    </div>
  );
}

/** While the process is a proposal, the "front" is the proposal itself: its next action and comments. */
function TrilhaProposta({ ficha }: { ficha: ProcessoFicha }) {
  const comentarios = useComentarios(ficha.processo_id);
  const doFront = (comentarios.data ?? []).filter((c) => c.trilha === "proposta");
  return (
    <Card aria-labelledby="com-prop">
      <h2 id="com-prop" className="text-base font-semibold">Comentários da proposta <Chip>{doFront.length}</Chip></h2>
      <ComentarioLista itens={doFront} />
      <ComentarioForm processoId={ficha.processo_id} trilha="proposta" staff />
    </Card>
  );
}
