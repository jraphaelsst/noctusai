/**
 * The sections of a case below the AGORA card: Etapas (one vertical list, each opens to its data, files and buttons),
 * Contrato e documentos (one "Enviar arquivo"), Recados, and the closed ones (Quem acompanha, Histórico, Financeiro).
 * Labels and states come from the server; a stage is "feita / agora / depois" in words AND a mark, never colour alone.
 */
import { useRef, useState, type ReactNode } from "react";
import { Check, Circle, CircleDot, Upload } from "lucide-react";
import { UploadErro, useUploadDocumento } from "@noctusai/lib";

import { getProcessosApi } from "../api";
import { falhaDoUsuario } from "../errors";
import { brl, fData, fDataHora, fTamanho } from "../format";
import {
  useAnexarDocumento, useComentar, useComentarios, useDocumentos, useEu, useHistorico, useMinuta, useNovaVersaoContrato, useParticipantes,
} from "../hooks";
import type { Catalogo, Composicao, Documento, Passo, ProcessoFicha, ReguaItem, Rodada } from "../types";
import FinanceiroCard from "./FinanceiroCard";
import { PassoBotao } from "./Passos";
import { SEED_GRANDE } from "./ComposicaoForm";
import { Alerta, Btn, Chip, Estados, Field, Meta, TEXTAREA, Vazio, campoProps, cx } from "./ui";

const ACEITOS = ["application/pdf", "image/jpeg", "image/png", "image/heic", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"];
const MAX = 50 * 1024 * 1024;

/** A native, keyboard-friendly disclosure. Children mount only once it has been opened (so closed sections cost nothing). */
export function Secao({ titulo, children, aberta, id }: { titulo: string; children: ReactNode; aberta?: boolean; id?: string }) {
  const [visto, setVisto] = useState(!!aberta);
  return (
    <details id={id} open={aberta} onToggle={(e) => (e.currentTarget as HTMLDetailsElement).open && setVisto(true)} className="rounded-xl border-2 border-foreground/30 bg-card">
      <summary className="min-h-14 cursor-pointer rounded-xl px-5 text-xl font-bold py-3.5 focus-visible:outline-hidden focus-visible:ring-4 focus-visible:ring-ring">{titulo}</summary>
      {visto ? <div className="space-y-4 px-5 pb-5">{children}</div> : null}
    </details>
  );
}

const humanizar = (chave: string): string => {
  const t = chave.replace(/_centavos$/, "").replace(/_/g, " ");
  return t.charAt(0).toUpperCase() + t.slice(1);
};
function valorEmPalavras(chave: string, v: unknown): string | null {
  if (v === null || v === undefined || v === "") return null;
  if (typeof v === "boolean") return v ? "Sim" : "Não";
  if (typeof v === "number") return chave.endsWith("_centavos") ? brl(v) : String(v);
  if (typeof v === "string") return /^\d{4}-\d{2}-\d{2}/.test(v) ? fData(v) : v;
  return null;
}

const LADO: Record<string, string> = { comprador: "Comprador", vendedor: "Vendedor", gilson: "ONE" };
const RESPOSTA: Record<string, string> = { aceita: "aceita", recusada: "recusada", contraproposta: "com contraproposta", expirada: "expirada", desistiu: "o comprador desistiu" };

function Rodadas({ rodadas }: { rodadas: Rodada[] }) {
  return (
    <ol className="space-y-2">
      {rodadas.map((r) => (
        <li key={r.rodada_n} className="rounded-lg border border-border p-3">
          <strong>Proposta {r.rodada_n}</strong> do {LADO[r.lado]?.toLowerCase() ?? r.lado}: {brl(r.composicao.valor_proposto_centavos)}
          <Meta>{fDataHora(r.criado_em)} · {r.resposta ? `Resposta: ${RESPOSTA[r.resposta] ?? r.resposta}` : "Ainda sem resposta"}</Meta>
        </li>
      ))}
    </ol>
  );
}

const MARCA = {
  concluida: { icone: Check, texto: "Feita" },
  em_andamento: { icone: CircleDot, texto: "Agora" },
  nao_iniciada: { icone: Circle, texto: "Depois" },
} as const;

export function Etapas({ ficha, processoId, passos, catalogo, composicaoInicial }: {
  ficha: ProcessoFicha;
  processoId: string;
  /** Buttons that belong to a stage (already without the one shown in AGORA). */
  passos: Passo[];
  catalogo?: Catalogo;
  composicaoInicial: Composicao | null;
}) {
  const docs = useDocumentos(processoId);
  const rodadas = ficha.proposta?.rodadas ?? [];
  const regua: ReguaItem[] = ficha.regua ?? [];
  if (!regua.length && !rodadas.length) return null;
  return (
    <section aria-labelledby="etapas-h" className="space-y-3">
      <h2 id="etapas-h" className="text-2xl font-bold">Etapas</h2>
      <ol className="space-y-3">
        {rodadas.length ? (
          <li>
            <details className="rounded-xl border-2 border-foreground/30 bg-card" open={ficha.fase === "proposta"}>
              <summary className="min-h-14 cursor-pointer px-5 text-xl font-semibold py-3.5">Proposta</summary>
              <div className="px-5 pb-5"><Rodadas rodadas={rodadas} /></div>
            </details>
          </li>
        ) : null}
        {regua.map((e) => {
          const m = MARCA[e.estado] ?? MARCA.nao_iniciada;
          const Icone = m.icone;
          const t = ficha.trilhas?.[e.trilha];
          const campos = Object.entries(t?.campos ?? {}).map(([k, v]) => [humanizar(k), valorEmPalavras(k, v)] as const).filter(([, v]) => v);
          const arquivos = (docs.data ?? []).filter((d) => d.trilha === e.trilha);
          const meus = passos.filter((p) => p.trilha === e.trilha);
          return (
            <li key={e.trilha}>
              <details className={cx("rounded-xl border-2 bg-card", e.estado === "em_andamento" ? "border-primary" : "border-foreground/30")} open={e.estado === "em_andamento"}>
                <summary className="flex min-h-14 cursor-pointer items-center gap-3 px-5 text-xl font-semibold">
                  <Icone className="h-6 w-6 shrink-0" aria-hidden="true" />
                  <span className="flex-1">{e.rotulo}</span>
                  <span className="text-lg font-medium">{m.texto}</span>
                </summary>
                <div className="space-y-4 px-5 pb-5">
                  {e.subetapa ? <p><strong>Situação:</strong> {e.subetapa.rotulo}</p> : null}
                  {t?.bloqueios?.length ? <Meta>{t.bloqueios.map((b) => (b.faltando.length ? `Falta: ${b.faltando.join(", ")}.` : "")).filter(Boolean).join(" ")}</Meta> : null}
                  {campos.length ? (
                    <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-2">
                      {campos.map(([k, v]) => <div key={k}><dt className="text-base font-semibold">{k}</dt><dd>{v}</dd></div>)}
                    </dl>
                  ) : null}
                  {arquivos.length ? <ListaArquivos itens={arquivos} processoId={processoId} /> : null}
                  {meus.map((p) => <PassoBotao key={p.comando} passo={p} processoId={processoId} prefixo={`e-${e.trilha}-${p.comando}`} catalogo={catalogo} composicaoInicial={composicaoInicial} />)}
                  {!campos.length && !arquivos.length && !meus.length && !e.subetapa ? <Meta>Ainda não há nada nesta etapa.</Meta> : null}
                </div>
              </details>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

function VerArquivo({ processoId, documentoId, nome }: { processoId: string; documentoId: string; nome: string }) {
  const [abrindo, setAbrindo] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  async function ver() {
    setAbrindo(true);
    setErro(null);
    try {
      const { url } = await getProcessosApi().documentoAcesso(processoId, documentoId);
      window.open(url, "_blank", "noopener,noreferrer");
    } catch (e) {
      setErro(falhaDoUsuario(e)?.mensagem ?? "Não foi possível abrir o arquivo.");
    } finally {
      setAbrindo(false);
    }
  }
  return (
    <span className="space-y-2">
      <Btn type="button" variant="outline" busy={abrindo} onClick={() => void ver()} aria-label={`Abrir ${nome}`}>Abrir</Btn>
      {erro ? <Alerta>{erro}</Alerta> : null}
    </span>
  );
}

function ListaArquivos({ itens, processoId }: { itens: Documento[]; processoId: string }) {
  return (
    <ul className="space-y-2" data-testid="lista-documentos">
      {itens.map((d) => (
        <li key={d.documento_id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-3">
          <span className="min-w-0"><span className="block break-words font-semibold">{d.nome}</span><Meta>{fTamanho(d.tamanho_bytes)} · enviado em {fData(d.criado_em)}</Meta></span>
          <VerArquivo processoId={processoId} documentoId={d.documento_id} nome={d.nome} />
        </li>
      ))}
    </ul>
  );
}

/** Contract versions (files) + all documents + ONE "Enviar arquivo"; the stage suggests where the file belongs. */
export function Arquivos({ processoId, etapaAtual, comContrato }: { processoId: string; etapaAtual: string | null; comContrato: boolean }) {
  const docs = useDocumentos(processoId);
  const minuta = useMinuta(processoId, comContrato);
  const anexar = useAnexarDocumento(processoId);
  const nova = useNovaVersaoContrato(processoId);
  const input = useRef<HTMLInputElement>(null);
  const [feito, setFeito] = useState<string | null>(null);
  const [erroVersao, setErroVersao] = useState<string | null>(null);
  const comoContrato = useRef(false);

  const envio = useUploadDocumento(
    (file: File, contrato: boolean) => {
      const trilha = contrato ? "contrato" : etapaAtual;
      return anexar.mutateAsync({ file, meta: { parte: "venda", tipo: trilha === "documentos" ? "certidao" : "pessoal", ...(trilha ? { trilha } : {}) } });
    },
    { aceitos: ACEITOS, maxBytes: MAX, mensagemTipo: () => "Este tipo de arquivo não pode ser enviado. Use PDF, foto (JPG, PNG, HEIC) ou Word (DOCX)." },
  );

  async function escolhido(f: File) {
    const contrato = comoContrato.current;
    setFeito(null);
    setErroVersao(null);
    const r = await envio.enviar(f, contrato);
    if (!r.ok) return;
    if (!contrato) return setFeito(`Pronto: “${f.name}” foi guardado${etapaAtual ? " nesta etapa" : ""}.`);
    nova.mutate({ documentoId: r.valor.documento_id }, {
      onSuccess: () => setFeito(`Pronto: “${f.name}” é a nova versão do contrato.`),
      onError: (e) => setErroVersao(falhaDoUsuario(e)?.mensagem ?? "O arquivo foi enviado, mas não consegui criar a nova versão do contrato. Tente de novo."),
    });
  }

  return (
    <div className="space-y-5">
      {comContrato ? (
        <div className="space-y-3">
          <h3 className="text-xl font-semibold">Versões do contrato</h3>
          <Estados q={minuta} isEmpty={(m) => m.versoes.length === 0} skeletonRows={1} vazio={<Vazio>Ainda não há versão do contrato. Envie o arquivo com “Enviar nova versão do contrato”.</Vazio>}>
            {(m) => (
              <ul className="space-y-2" data-testid="versoes-contrato">
                {m.versoes.map((v) => (
                  <li key={v.versao_n} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-3">
                    <span><strong>Versão {v.versao_n}</strong>{m.vigente?.versao_n === v.versao_n ? <> <Chip tone="ok">Valendo</Chip></> : null}<Meta>{v.nome} · {fDataHora(v.criada_em)}</Meta></span>
                    <VerArquivo processoId={processoId} documentoId={v.documento_id} nome={v.nome} />
                  </li>
                ))}
              </ul>
            )}
          </Estados>
        </div>
      ) : null}

      <div className="space-y-3">
        {comContrato ? <h3 className="text-xl font-semibold">Documentos</h3> : null}
        <Estados q={docs} isEmpty={(d) => d.length === 0} skeletonRows={1} vazio={<Vazio>Nenhum arquivo ainda. Toque em “Enviar arquivo” para juntar o primeiro.</Vazio>}>
          {(d) => <ListaArquivos itens={d} processoId={processoId} />}
        </Estados>
      </div>

      <div className="space-y-3">
        <input ref={input} id="arquivo-novo" type="file" className="sr-only" tabIndex={-1} aria-label="Escolher arquivo"
          accept=".pdf,.jpg,.jpeg,.png,.heic,.docx"
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (f) void escolhido(f);
          }} />
        <div className="flex flex-wrap gap-3">
          <Btn type="button" variant="primary" busy={envio.enviando} onClick={() => { comoContrato.current = false; setTimeout(() => input.current?.click(), 0); }}>
            <Upload className="mr-2 h-5 w-5" aria-hidden="true" />Enviar arquivo
          </Btn>
          {comContrato ? (
            <Btn type="button" variant="outline" busy={envio.enviando} onClick={() => { comoContrato.current = true; setTimeout(() => input.current?.click(), 0); }}>
              Enviar nova versão do contrato
            </Btn>
          ) : null}
        </div>
        <Meta>PDF, foto ou Word, até 50 MB.{etapaAtual ? " O arquivo é guardado na etapa em que o processo está." : ""}</Meta>
        {envio.enviando ? <p role="status" className="text-lg">Enviando…</p> : null}
        {feito ? <p role="status" className="text-lg font-medium">{feito}</p> : null}
        {erroVersao ? <Alerta>{erroVersao}</Alerta> : null}
        <div className={SEED_GRANDE}><UploadErro erro={envio.erro} onDismiss={envio.limpar} /></div>
      </div>
    </div>
  );
}

export function Recados({ processoId, staff }: { processoId: string; staff: boolean }) {
  const q = useComentarios(processoId);
  const eu = useEu();
  const [texto, setTexto] = useState("");
  const [vis, setVis] = useState<"equipe" | "status">("equipe");
  const [erro, setErro] = useState<string | null>(null);
  const [ok, setOk] = useState(false);
  const { comentar, isPending } = useComentar(processoId, { nome: eu.data?.nome ?? "Você", papel: eu.data?.papel ?? "corretor" });
  const id = "recado-texto";
  return (
    <section aria-labelledby="recados-h" className="space-y-4">
      <h2 id="recados-h" className="text-2xl font-bold">Recados</h2>
      <Estados q={q} isEmpty={(d) => d.length === 0} skeletonRows={1} vazio={<Vazio>Nenhum recado ainda.</Vazio>}>
        {(d) => (
          <ul className="space-y-2">
            {d.map((c) => (
              <li key={c.comentario_id} className="rounded-lg border border-border p-3">
                <Meta>{fDataHora(c.em)} · {c.autor.nome}{staff ? (c.visibilidade === "equipe" ? " · só a equipe" : " · o corretor também lê") : ""}</Meta>
                <p className="whitespace-pre-wrap">{c.texto}</p>
              </li>
            ))}
          </ul>
        )}
      </Estados>
      <form
        noValidate
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          if (!texto.trim()) { setErro("Escreva o recado antes de enviar."); document.getElementById(id)?.focus(); return; }
          setErro(null);
          setOk(false);
          const enviado = texto.trim();
          setTexto("");
          comentar({ texto: enviado, trilha: null, visibilidade: staff ? vis : "status" }, {
            onSuccess: () => setOk(true),
            onError: (err) => { setTexto(enviado); setErro(falhaDoUsuario(err)?.mensagem ?? "Não foi possível enviar o recado."); },
          });
        }}
      >
        <Field id={id} label="Escrever um recado" erro={erro}>
          <textarea {...campoProps(id, erro)} className={TEXTAREA} rows={3} maxLength={2000} value={texto} onChange={(e) => { setTexto(e.target.value); setErro(null); }} />
        </Field>
        {staff ? (
          <fieldset className="space-y-1">
            <legend className="text-lg font-semibold">Quem pode ler</legend>
            {([["equipe", "Só a equipe da ONE"], ["status", "A equipe e o corretor"]] as const).map(([v, l]) => (
              <label key={v} className="mr-8 inline-flex min-h-12 items-center gap-3 text-lg">
                <input type="radio" name="recado-vis" className="h-6 w-6" checked={vis === v} onChange={() => setVis(v)} />{l}
              </label>
            ))}
          </fieldset>
        ) : null}
        <Btn type="submit" variant="primary" busy={isPending}>Enviar recado</Btn>
        {ok ? <p role="status" className="text-lg font-medium">Recado enviado.</p> : null}
      </form>
    </section>
  );
}

const PAPEL: Record<string, string> = { dono: "Dono", admin: "Administração", corretor: "Corretor" };

export function QuemAcompanha({ processoId }: { processoId: string }) {
  const q = useParticipantes(processoId);
  return (
    <Estados q={q} isEmpty={(d) => d.filter((p) => p.ativo).length === 0} skeletonRows={1} vazio={<Vazio>Ninguém além da equipe acompanha este processo.</Vazio>}>
      {(d) => (
        <ul className="space-y-2">
          {d.filter((p) => p.ativo).map((p) => <li key={p.user_id} className="rounded-lg border border-border p-3"><strong>{p.nome}</strong> · {PAPEL[p.papel] ?? p.papel}</li>)}
        </ul>
      )}
    </Estados>
  );
}

export function Historico({ processoId }: { processoId: string }) {
  const q = useHistorico(processoId);
  return (
    <Estados q={q} isEmpty={(d) => d.length === 0} skeletonRows={2} vazio={<Vazio>Ainda não aconteceu nada neste processo.</Vazio>}>
      {(itens) => (
        <ol className="space-y-2" data-testid="historico">
          {itens.map((h) => (
            <li key={h.seq} className="rounded-lg border border-border p-3">
              <Meta>{fDataHora(h.quando)} · {"sistema" in h.ator ? "Sistema" : h.ator.nome}</Meta>
              <p className="font-semibold">{h.titulo}</p>
              {h.motivo ? <p>Motivo: {h.motivo}</p> : null}
            </li>
          ))}
        </ol>
      )}
    </Estados>
  );
}

export const FinanceiroSecao = ({ processoId, base }: { processoId: string; base: number | null }) => (
  <Secao titulo="Financeiro (só o dono vê)"><FinanceiroCard processoId={processoId} baseCentavos={base} /></Secao>
);
