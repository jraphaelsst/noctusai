/**
 * "Contrato": the minuta with numbered versions (v1, v2, v3... each with date AND time -- several can exist on one day), the
 * working copy, send/approve/return, apontamentos (with recurrence), and a deterministic comparison of ANY two versions.
 * Approving needs the capability + AAL2: the server answers `403 mfa_required` and the seed api client runs the MFA dialog,
 * then retries. The plain-language AI summary is Wave 2 (the disclaimer component is kept so it can land without UI rework).
 */
import { useMemo, useState } from "react";
import { toast } from "sonner";

import { fDataHora, vn } from "@/processos/format";
import { toastErro } from "@/processos/errors";
import { getProcessosApi } from "@/processos/api";
import { useQueryClient } from "@tanstack/react-query";
import { processoKeys, useApontamentos, useKeyFor, useMinuta, useMinutaComando, useMinutaComparacao, useMinutaVersoes } from "@/processos/hooks";
import type { Apontamento, Minuta, MinutaComparacao, QuemPediu } from "@/processos/types";
import { Btn, Card, Chip, Estados, Field, INPUT, Meta, Pill, TEXTAREA, Vazio } from "@/processos/components/ui";

const QUEM: [QuemPediu, string][] = [["comprador", "Comprador"], ["vendedor", "Vendedor"], ["advogado_comprador", "Advogado do comprador"], ["advogado_vendedor", "Advogado do vendedor"], ["interno", "Interno"]];

/** Kept for Wave 2 (the AI summary of the changes): every AI output carries this notice. */
export function AiDisclaimer() {
  // NOC-REMEDIATE[ui-ai-panel]: "Ajuda da IA" (summary of a comparison / clauses to review, `/minuta/ia/*`) is Wave 2; only the notice ships now.
  return <p className="text-xs italic text-muted-foreground">Texto gerado por IA como apoio. Não é aconselhamento jurídico: revise com a equipe antes de usar.</p>;
}

export function ClauseDiff({ cmp }: { cmp: MinutaComparacao }) {
  const alteradas = cmp.clausulas.filter((c) => c.alterada);
  return (
    <div className="space-y-3" data-testid="comparacao">
      <p className="text-sm">{cmp.resumo.clausulas_alteradas === 0 ? "Nenhuma cláusula mudou entre as duas versões." : `${cmp.resumo.clausulas_alteradas} ${cmp.resumo.clausulas_alteradas === 1 ? "cláusula mudou" : "cláusulas mudaram"} de ${vn(cmp.de)} para ${vn(cmp.para)}.`}</p>
      {cmp.resumo.adicionadas.length ? <Meta>Adicionadas: {cmp.resumo.adicionadas.join(", ")}</Meta> : null}
      {cmp.resumo.removidas.length ? <Meta>Removidas: {cmp.resumo.removidas.join(", ")}</Meta> : null}
      {alteradas.map((c) => (
        <div key={c.numero} className="rounded-md border border-border p-3 text-sm">
          <p className="font-medium">Cláusula {c.numero} · {c.titulo}</p>
          <p className="whitespace-pre-wrap leading-relaxed">
            {c.diff.map((p, i) =>
              p.op === "igual" ? <span key={i}>{p.texto}</span>
                : p.op === "inserido" ? <ins key={i} className="rounded bg-green-600/15 text-green-800 no-underline dark:text-green-300">{p.texto}</ins>
                : <del key={i} className="rounded bg-destructive/15 text-destructive">{p.texto}</del>)}
          </p>
        </div>
      ))}
    </div>
  );
}

function Acoes({ id, m }: { id: string; m: Minuta }) {
  const cmd = useMinutaComando(id);
  const qc = useQueryClient();
  const keyFor = useKeyFor();
  const [forma, setForma] = useState<null | "redigir" | "devolver" | "assinatura">(null);
  const [num, setNum] = useState(String(m.clausulas[0]?.numero ?? 1));
  const [texto, setTexto] = useState("");
  const [pedido, setPedido] = useState("");
  const [modal, setModal] = useState<"d4sign" | "presencial">("d4sign");
  const [erro, setErro] = useState<string | null>(null);
  const copia = m.copia_de_trabalho;

  const run = (evento: string, payload: Record<string, unknown>, sucesso: string, done?: () => void) =>
    cmd.mutate({ evento, payload, key: keyFor({ evento, payload, v: m.versao_minuta }) }, { onSuccess: () => { toast.success(sucesso); done?.(); }, onError: (e) => toastErro(e, () => void qc.invalidateQueries({ queryKey: processoKeys.minuta(id) })) });

  const botoes = [
    m.pode.redigir && { k: "redigir", l: `Editar a cópia de trabalho ${vn(copia.versao_n)}`, f: () => setForma(forma === "redigir" ? null : "redigir") },
    m.pode.enviar_para_aprovacao && { k: "enviar", l: "Enviar para aprovação", f: () => run("minuta_enviada_para_aprovacao", {}, "Minuta enviada para aprovação.") },
    m.pode.aprovar && { k: "aprovar", l: `Aprovar ${vn(copia.versao_n)} como vigente`, f: () => run("minuta_aprovada", { versao_n: copia.versao_n }, `${vn(copia.versao_n)} aprovada como vigente.`) },
    m.pode.devolver && { k: "devolver", l: "Devolver com apontamentos", f: () => setForma(forma === "devolver" ? null : "devolver") },
    m.pode.enviar_as_partes && { k: "partes", l: "Enviar às partes", f: () => run("minuta_enviada_as_partes", {}, "Minuta enviada às partes.") },
    m.pode.enviar_para_assinatura && { k: "ass", l: "Enviar para assinatura", f: () => setForma(forma === "assinatura" ? null : "assinatura") },
    m.pode.marcar_assinada && { k: "assinada", l: "Marcar como assinada", f: () => run("ccv_assinado", {}, "Contrato marcado como assinado.") },
  ].filter(Boolean) as { k: string; l: string; f: () => void }[];

  if (!botoes.length) return <Meta>{m.assinada ? "O contrato foi assinado e está bloqueado para edição." : m.estado === "aguardando_aprovacao" ? "A cópia está com o aprovador; só ele aprova ou devolve." : "Nenhuma ação disponível para você agora."}</Meta>;
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {botoes.map((b) => <Btn key={b.k} type="button" variant={b.k === "aprovar" ? "primary" : "outline"} busy={cmd.isPending} onClick={b.f}>{b.l}</Btn>)}
      </div>
      {forma === "redigir" ? (
        <form noValidate className="space-y-2" onSubmit={(e) => { e.preventDefault(); if (!texto.trim()) return setErro("Escreva o novo texto da cláusula."); setErro(null); run("minuta_redigida", { clausulas: [{ numero: Number(num), texto }] }, "Cópia de trabalho salva.", () => { setTexto(""); setForma(null); }); }}>
          <Field id="rd-num" label="Cláusula">
            <select id="rd-num" className={INPUT} value={num} onChange={(e) => { setNum(e.target.value); setTexto(m.clausulas.find((c) => String(c.numero) === e.target.value)?.texto ?? ""); }}>
              {m.clausulas.map((c) => <option key={c.numero} value={c.numero}>{c.numero} · {c.titulo}</option>)}
            </select>
          </Field>
          <Field id="rd-txt" label="Texto da cláusula">
            <textarea id="rd-txt" className={TEXTAREA} rows={6} value={texto} aria-invalid={erro ? true : undefined} onChange={(e) => setTexto(e.target.value)} />
            {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
          </Field>
          <Btn type="submit" variant="primary" busy={cmd.isPending}>Salvar cópia de trabalho</Btn>
        </form>
      ) : null}
      {forma === "devolver" ? (
        <form noValidate className="space-y-2" onSubmit={(e) => { e.preventDefault(); if (!pedido.trim()) return setErro("Escreva o que precisa mudar."); setErro(null); run("minuta_devolvida", { apontamentos: [{ clausula: Number(num), pedido: pedido.trim() }] }, "Minuta devolvida com apontamentos.", () => { setPedido(""); setForma(null); }); }}>
          <Field id="dv-num" label="Cláusula">
            <select id="dv-num" className={INPUT} value={num} onChange={(e) => setNum(e.target.value)}>{m.clausulas.map((c) => <option key={c.numero} value={c.numero}>{c.numero} · {c.titulo}</option>)}</select>
          </Field>
          <Field id="dv-ped" label="O que precisa mudar">
            <textarea id="dv-ped" className={TEXTAREA} rows={3} value={pedido} aria-invalid={erro ? true : undefined} onChange={(e) => setPedido(e.target.value)} />
            {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
          </Field>
          <Btn type="submit" variant="destructive" busy={cmd.isPending}>Devolver minuta</Btn>
        </form>
      ) : null}
      {forma === "assinatura" ? (
        <form className="space-y-2" onSubmit={(e) => { e.preventDefault(); run("ccv_enviado_para_assinatura", { modalidade_assinatura: modal }, "Contrato enviado para assinatura.", () => setForma(null)); }}>
          <Field id="as-mod" label="Como será assinado">
            <select id="as-mod" className={INPUT} value={modal} onChange={(e) => setModal(e.target.value as "d4sign" | "presencial")}><option value="d4sign">D4Sign (digital)</option><option value="presencial">Presencial</option></select>
          </Field>
          <Btn type="submit" variant="primary" busy={cmd.isPending}>Enviar para assinatura</Btn>
        </form>
      ) : null}
    </div>
  );
}

function Versoes({ id }: { id: string }) {
  const v = useMinutaVersoes(id);
  const [de, setDe] = useState<number | null>(null);
  const [para, setPara] = useState<number | null>(null);
  const cmp = useMinutaComparacao(id, de, para);
  const [abrindo, setAbrindo] = useState<number | null>(null);
  const abrirPdf = async (n: number) => {
    setAbrindo(n);
    try {
      const { url } = await getProcessosApi().minutaPdf(id, n);
      window.open(url, "_blank", "noopener,noreferrer");
    } catch (e) { toastErro(e); } finally { setAbrindo(null); }
  };
  return (
    <div className="space-y-4">
      <Card aria-labelledby="vers-h">
        <h2 id="vers-h" className="text-base font-semibold">Versões do contrato</h2>
        <Meta>Numeradas v1, v2, v3… com data e hora: pode haver várias no mesmo dia.</Meta>
        <Estados q={v} isEmpty={(d) => d.length === 0} skeletonRows={2} vazio={<Vazio>Nenhuma versão aprovada ou devolvida ainda.</Vazio>}>
          {(d) => (
            <ul className="space-y-2" data-testid="versoes-minuta">
              {d.map((x) => (
                <li key={x.versao_n} className="flex items-center justify-between gap-2 rounded-md border border-border p-3 text-sm">
                  <span>
                    <b>{vn(x.versao_n)} · {fDataHora(x.criada_em)}</b>{" "}
                    <Chip tone={x.estado === "vigente" ? "ok" : x.estado === "devolvida" ? "warn" : "muted"}>{x.estado}</Chip>{" "}
                    {x.assinada ? <Chip tone="info">assinada</Chip> : null}
                    <Meta>Redigida por {x.redigida_por.nome}{x.aprovada_por ? ` · aprovada por ${x.aprovada_por.nome} em ${fDataHora(x.aprovada_em)}` : ""}{x.devolvida_por ? ` · devolvida por ${x.devolvida_por.nome} em ${fDataHora(x.devolvida_em)}` : ""}</Meta>
                  </span>
                  {x.pdf_disponivel ? <Btn type="button" variant="outline" busy={abrindo === x.versao_n} onClick={() => void abrirPdf(x.versao_n)} aria-label={`PDF da ${vn(x.versao_n)}`}>PDF</Btn> : null}
                </li>
              ))}
            </ul>
          )}
        </Estados>
      </Card>
      {(v.data?.length ?? 0) > 1 ? (
        <Card aria-labelledby="cmp-h">
          <h2 id="cmp-h" className="text-base font-semibold">Comparar duas versões</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field id="cmp-de" label="De">
              <select id="cmp-de" className={INPUT} value={de ?? ""} onChange={(e) => setDe(e.target.value ? Number(e.target.value) : null)}>
                <option value="">Escolha</option>{v.data!.map((x) => <option key={x.versao_n} value={x.versao_n}>{vn(x.versao_n)} · {fDataHora(x.criada_em)}</option>)}
              </select>
            </Field>
            <Field id="cmp-para" label="Para">
              <select id="cmp-para" className={INPUT} value={para ?? ""} onChange={(e) => setPara(e.target.value ? Number(e.target.value) : null)}>
                <option value="">Escolha</option>{v.data!.map((x) => <option key={x.versao_n} value={x.versao_n}>{vn(x.versao_n)} · {fDataHora(x.criada_em)}</option>)}
              </select>
            </Field>
          </div>
          {de != null && para != null && de === para ? <p role="alert" className="text-sm text-destructive">Escolha duas versões diferentes.</p> : null}
          {de != null && para != null && de !== para ? <Estados q={cmp} vazio={null} skeletonRows={1}>{(c) => <ClauseDiff cmp={c} />}</Estados> : null}
          <AiDisclaimer />
        </Card>
      ) : null}
    </div>
  );
}

function Apontamentos({ id, m }: { id: string; m: Minuta }) {
  const q = useApontamentos(id);
  const cmd = useMinutaComando(id);
  const qc = useQueryClient();
  const keyFor = useKeyFor();
  const [cl, setCl] = useState(String(m.clausulas[0]?.numero ?? 1));
  const [quem, setQuem] = useState<QuemPediu>("comprador");
  const [pedido, setPedido] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [dec, setDec] = useState<Record<string, { decisao: string; justificativa: string }>>({});
  const run = (evento: string, payload: Record<string, unknown>, sucesso: string, done?: () => void) =>
    cmd.mutate({ evento, payload, key: keyFor({ evento, payload }) }, { onSuccess: () => { toast.success(sucesso); done?.(); }, onError: (e) => toastErro(e, () => void qc.invalidateQueries({ queryKey: processoKeys.minuta(id) })) });
  const decidir = (a: Apontamento) => {
    const d = dec[a.apontamento_id];
    if (!d?.decisao) return toast.error("Escolha a decisão antes de salvar.");
    run("apontamento_decidido", { apontamento_id: a.apontamento_id, decisao: d.decisao, ...(d.justificativa ? { justificativa: d.justificativa } : {}) }, "Decisão registrada.");
  };
  return (
    <div className="space-y-4">
      <Card aria-labelledby="apt-h">
        <h2 id="apt-h" className="text-base font-semibold">Apontamentos</h2>
        <p className="text-sm">Abertos <b>{q.data?.meta.abertos ?? m.apontamentos_abertos}</b> · Reincidentes <b>{q.data?.meta.reincidentes ?? m.apontamentos_reincidentes}</b> · Total <b>{q.data?.meta.total ?? "—"}</b></p>
        <Meta>Reincidente = a mesma cláusula já foi apontada numa versão anterior.</Meta>
        <Estados q={q} isEmpty={(d) => d.data.length === 0} skeletonRows={2} vazio={<Vazio>Nenhum apontamento. Registre os pedidos das partes abaixo.</Vazio>}>
          {(d) => (
            <ul className="space-y-2" data-testid="apontamentos">
              {d.data.map((a) => (
                <li key={a.apontamento_id} className="space-y-2 rounded-md border border-border p-3 text-sm">
                  <p className="font-medium">Cláusula {a.clausula.numero} · {a.clausula.titulo} {a.reincidente ? <Chip tone="warn">reincidente</Chip> : null}</p>
                  <Meta>{QUEM.find(([k]) => k === a.quem_pediu)?.[1]} · versão {vn(a.versao_n_entrada)} · {fDataHora(a.criado_em)} · decide {a.decide.nome}</Meta>
                  <p>{a.pedido}</p>
                  {a.decisao ? <p><Chip tone={a.decisao === "recusado" ? "err" : "ok"}>{a.decisao}</Chip> {a.justificativa}</p> : (
                    <div className="grid gap-2 sm:grid-cols-[auto_1fr_auto]">
                      <label className="sr-only" htmlFor={`dc-${a.apontamento_id}`}>Decisão sobre a cláusula {a.clausula.numero}</label>
                      <select id={`dc-${a.apontamento_id}`} className={INPUT} value={dec[a.apontamento_id]?.decisao ?? ""} onChange={(e) => setDec({ ...dec, [a.apontamento_id]: { justificativa: "", ...dec[a.apontamento_id], decisao: e.target.value } })}>
                        <option value="">Decidir…</option><option value="aceito">Aceito</option><option value="recusado">Recusado</option><option value="ajustado">Ajustado</option>
                      </select>
                      <label className="sr-only" htmlFor={`jt-${a.apontamento_id}`}>Justificativa</label>
                      <input id={`jt-${a.apontamento_id}`} className={INPUT} placeholder="Justificativa (opcional)" value={dec[a.apontamento_id]?.justificativa ?? ""} onChange={(e) => setDec({ ...dec, [a.apontamento_id]: { decisao: "", ...dec[a.apontamento_id], justificativa: e.target.value } })} />
                      <Btn type="button" variant="outline" onClick={() => decidir(a)} busy={cmd.isPending}>Salvar decisão</Btn>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </Estados>
      </Card>
      {!m.assinada ? (
        <Card as="form" aria-labelledby="napt-h" onSubmit={(e: React.FormEvent) => {
          e.preventDefault();
          if (!pedido.trim()) return setErro("Escreva o pedido.");
          setErro(null);
          run("apontamento_registrado", { clausula: Number(cl), quem_pediu: quem, pedido: pedido.trim() }, "Apontamento registrado.", () => setPedido(""));
        }}>
          <h2 id="napt-h" className="text-base font-semibold">Novo apontamento</h2>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field id="ap-cl" label="Cláusula"><select id="ap-cl" className={INPUT} value={cl} onChange={(e) => setCl(e.target.value)}>{m.clausulas.map((c) => <option key={c.numero} value={c.numero}>{c.numero} · {c.titulo}</option>)}</select></Field>
            <Field id="ap-q" label="Quem pediu"><select id="ap-q" className={INPUT} value={quem} onChange={(e) => setQuem(e.target.value as QuemPediu)}>{QUEM.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></Field>
          </div>
          <Field id="ap-p" label="Pedido">
            <textarea id="ap-p" className={TEXTAREA} rows={2} maxLength={2000} value={pedido} aria-invalid={erro ? true : undefined} onChange={(e) => setPedido(e.target.value)} />
            {erro ? <p role="alert" className="text-xs text-destructive">{erro}</p> : null}
          </Field>
          <Btn type="submit" variant="primary" busy={cmd.isPending}>Registrar apontamento</Btn>
        </Card>
      ) : null}
    </div>
  );
}

export default function TabContrato({ processoId, emProposta }: { processoId: string; emProposta: boolean }) {
  const q = useMinuta(processoId, !emProposta);
  const [sub, setSub] = useState<"minuta" | "versoes" | "apontamentos">("minuta");
  const resumo = useMemo(() => q.data?.clausulas.filter((c) => c.alterada).length ?? 0, [q.data]);
  if (emProposta) return <Card as="div"><h2 className="text-base font-semibold">Contrato</h2><p className="text-sm text-muted-foreground">A minuta começa quando a proposta é aceita.</p></Card>;
  return (
    <div className="space-y-4">
      <div role="group" aria-label="Seções do contrato" className="flex flex-wrap gap-2">
        {([["minuta", "Minuta"], ["versoes", "Versões"], ["apontamentos", "Apontamentos"]] as const).map(([k, l]) => <Pill key={k} pressed={sub === k} onClick={() => setSub(k)}>{l}</Pill>)}
      </div>
      <Estados q={q} vazio={null} titleLoad="Não foi possível carregar a minuta.">
        {(m) => sub === "versoes" ? <Versoes id={processoId} /> : sub === "apontamentos" ? <Apontamentos id={processoId} m={m} /> : (
          <Card aria-labelledby="min-h">
            <h2 id="min-h" className="text-base font-semibold">Minuta</h2>
            <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
              <dt className="text-muted-foreground">Versão vigente</dt>
              <dd><b>{m.vigente ? vn(m.vigente.versao_n) : "nenhuma aprovada ainda"}</b>{m.assinada ? " (assinada)" : ""}{m.vigente ? <Meta>Aprovada por {m.vigente.aprovada_por.nome} em {fDataHora(m.vigente.aprovada_em)}</Meta> : null}</dd>
              <dt className="text-muted-foreground">Cópia de trabalho</dt>
              <dd>{vn(m.copia_de_trabalho.versao_n)} · {m.estado.replace(/_/g, " ")}{resumo ? ` · ${resumo} ${resumo === 1 ? "cláusula alterada" : "cláusulas alteradas"}` : ""}</dd>
              <dt className="text-muted-foreground">Rodada com as partes</dt><dd>{m.rodada}</dd>
              <dt className="text-muted-foreground">Apontamentos</dt><dd>{m.apontamentos_abertos} abertos · {m.apontamentos_reincidentes} reincidentes</dd>
              {m.d4sign ? <><dt className="text-muted-foreground">Assinatura</dt><dd>{m.d4sign.estado}</dd></> : null}
            </dl>
            <Acoes id={processoId} m={m} />
            <details className="rounded-md border border-border p-3">
              <summary className="min-h-11 cursor-pointer text-sm font-medium leading-[2.75rem]">Ler as cláusulas ({m.clausulas.length})</summary>
              <ol className="mt-2 space-y-3 text-sm">
                {m.clausulas.map((c) => <li key={c.numero}><p className="font-medium">{c.numero}. {c.titulo} {c.alterada ? <Chip tone="warn">alterada</Chip> : null}</p><p className="whitespace-pre-wrap text-muted-foreground">{c.texto}</p></li>)}
              </ol>
            </details>
          </Card>
        )}
      </Estados>
    </div>
  );
}
