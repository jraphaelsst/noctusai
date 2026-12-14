/**
 * Pieces shared by the tabs of a case: the words of the closed enumerations, files (open one, the list, "Enviar arquivo"), the
 * contract versions, who follows the case and the history. Labels and states come from the server.
 */
import { useRef, useState } from "react";
import { Upload } from "lucide-react";
import { toast } from "sonner";
import { UploadErro, useUploadDocumento } from "@noctusai/lib";

import { getProcessosApi } from "../api";
import { falhaDoUsuario } from "../errors";
import { fData, fDataHora, fTamanho } from "../format";
import { useAnexarDocumento, useDocumentos, useFicha, useGerarMinuta, useHistorico, useMinuta, useParticipantes } from "../hooks";
import { newKey } from "../api";
import { toProcessoError } from "../errors";
import type { Documento, FaltaMinuta } from "../types";
import { ACEITOS, ACCEPT_ATTR, EnviarContrato, MAX_BYTES, MENSAGEM_TIPO } from "./EnviarContrato";
import { SEED_GRANDE } from "./ComposicaoForm";
import { Alerta, Btn, Chip, Estados, Meta, Vazio } from "./ui";

/** Closed enumerations of the wire, in words. A test fails if a golden carries a value missing here. */
export const LADO: Record<string, string> = { comprador: "Comprador", vendedor: "Vendedor" };
export const RESPOSTA: Record<string, string> = { aceita: "aceita", recusada: "recusada", contraproposta: "com contraproposta", expirada: "expirada", desistiu: "o comprador desistiu" };
export const PAPEL: Record<string, string> = { dono: "Dono", admin: "Administração", corretor: "Corretor" };

export function VerArquivo({ processoId, documentoId, nome }: { processoId: string; documentoId: string; nome: string }) {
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

export function ListaArquivos({ itens, processoId }: { itens: Documento[]; processoId: string }) {
  return (
    <ul className="divide-y divide-border" data-testid="lista-documentos">
      {itens.map((d) => (
        <li key={d.documento_id} className="flex flex-wrap items-center justify-between gap-3 py-2.5">
          <span className="min-w-0"><span className="block break-words font-medium">{d.nome}</span><Meta>{fTamanho(d.tamanho_bytes)} · enviado em {fData(d.criado_em)}</Meta></span>
          <VerArquivo processoId={processoId} documentoId={d.documento_id} nome={d.nome} />
        </li>
      ))}
    </ul>
  );
}

/** A version without a file says where its text came from. */
export const ORIGEM_VERSAO: Record<string, string> = { gerada: "Gerada pela plataforma", redigida: "Texto ajustado pela equipe", arquivo: "Arquivo enviado" };

/**
 * 'Gerar minuta' (2026-12-11): the platform writes the next contract version from the case's confirmed data. When data is missing
 * the server answers the list of what is missing (in words, nothing is generated) and the screen shows it as is.
 */
export function GerarMinuta({ processoId, onFeito }: { processoId: string; onFeito?: (mensagem: string) => void }) {
  const ficha = useFicha(processoId);
  const gerar = useGerarMinuta(processoId);
  const [faltando, setFaltando] = useState<FaltaMinuta[] | null>(null);
  const [bloqueios, setBloqueios] = useState<string[]>([]);
  const [erro, setErro] = useState<string | null>(null);
  async function clicar() {
    setFaltando(null);
    setBloqueios([]);
    setErro(null);
    const versao = ficha.data?.versao;
    if (versao === undefined) return;
    try {
      const r = await gerar.mutateAsync({ expectedVersion: versao, key: newKey() });
      const n = (r as { versao_n?: number }).versao_n;
      const msg = n ? `Pronto: a versão ${n} do contrato foi gerada.` : "Pronto: a nova versão do contrato foi gerada.";
      toast.success(msg);
      onFeito?.(msg);
    } catch (e) {
      const err = toProcessoError(e);
      if (err.code === "dados_faltando") {
        setFaltando(Array.isArray(err.extra.faltando) ? (err.extra.faltando as FaltaMinuta[]) : []);
        const b = [...(Array.isArray(err.extra.bloqueios) ? err.extra.bloqueios : []), ...(Array.isArray(err.extra.confirmacoes_pendentes) ? err.extra.confirmacoes_pendentes : [])];
        setBloqueios(b.map((x) => (x as { mensagem?: string }).mensagem ?? "").filter(Boolean));
      } else {
        setErro(falhaDoUsuario(e)?.mensagem ?? "Não foi possível gerar o contrato.");
      }
    }
  }
  return (
    <div className="space-y-2">
      <Btn type="button" busy={gerar.isPending} disabled={ficha.data?.versao === undefined} onClick={() => void clicar()}>Gerar minuta</Btn>
      {faltando ? (
        <div role="alert" className="space-y-1" data-testid="minuta-faltando">
          <p className="text-base font-medium">Para gerar a minuta, ainda falta:</p>
          <ul className="list-disc pl-5">
            {faltando.map((f) => <li key={`${f.campo}-${f.parte_id ?? ""}`}>{f.rotulo}</li>)}
            {bloqueios.map((b) => <li key={b}>{b}</li>)}
          </ul>
        </div>
      ) : null}
      {erro ? <Alerta>{erro}</Alerta> : null}
    </div>
  );
}

/** The contract takes a new file only while it is being written or was sent back (the server answers 409 `minuta_travada` otherwise). */
const ACEITA_VERSAO = new Set(["em_redacao", "devolvido_para_ajuste"]);

/** Contract versions (files) + all documents, each with ONE upload action; the stage suggests where a file belongs. */
export function Arquivos({ processoId, etapaAtual, comContrato, onFeito }: { processoId: string; etapaAtual: string | null; comContrato: boolean; onFeito?: (mensagem: string) => void }) {
  const docs = useDocumentos(processoId);
  const minuta = useMinuta(processoId, comContrato);
  const anexar = useAnexarDocumento(processoId);
  /** A contract version is listed under "Versões do contrato" only, never a second time among the files. */
  const versoes = new Set((minuta.data?.versoes ?? []).map((v) => v.documento_id));
  const nomesDasVersoes = new Set((minuta.data?.versoes ?? []).map((v) => v.nome));
  const forasDoContrato = (d: { documento_id: string; tipo: string; nome: string }) => !versoes.has(d.documento_id) && !(d.tipo === "contrato" && nomesDasVersoes.has(d.nome));
  const input = useRef<HTMLInputElement>(null);
  const [feito, setFeito] = useState<string | null>(null);

  const envio = useUploadDocumento(
    (file: File) => anexar.mutateAsync({ file, meta: { parte: "venda", tipo: etapaAtual === "documentos" ? "certidao" : "pessoal", ...(etapaAtual ? { trilha: etapaAtual } : {}) } }),
    { aceitos: ACEITOS, maxBytes: MAX_BYTES, mensagemTipo: () => MENSAGEM_TIPO },
  );

  async function escolhido(f: File) {
    setFeito(null);
    const r = await envio.enviar(f);
    if (r.ok) {
      const msg = `Pronto: “${f.name}” foi guardado${etapaAtual ? " nesta etapa" : ""}.`;
      setFeito(msg);
      toast.success(msg);
      onFeito?.(msg);
    }
  }

  return (
    <div className="space-y-10">
      {comContrato ? (
        <section aria-labelledby="ctr-h" className="space-y-3">
          <h2 id="ctr-h" className="text-base font-semibold">Versões do contrato</h2>
          <Estados q={minuta} isEmpty={(m) => m.versoes.length === 0} skeletonRows={1} vazio={<Vazio>Ainda não há versão do contrato. Envie o arquivo com “Enviar contrato”.</Vazio>}>
            {(m) => (
              <>
                <ul className="divide-y divide-border" data-testid="versoes-contrato">
                  {m.versoes.map((v) => (
                    <li key={v.versao_n} className="flex flex-wrap items-center justify-between gap-3 py-2.5">
                      <span><strong className="font-medium">Versão {v.versao_n}</strong>{m.vigente?.versao_n === v.versao_n ? <> <Chip tone="ok">Valendo</Chip></> : null}<Meta>{v.nome ?? ORIGEM_VERSAO[v.origem ?? ""] ?? "Texto do contrato"} · {fDataHora(v.criada_em)}</Meta></span>
                      {v.documento_id ? <VerArquivo processoId={processoId} documentoId={v.documento_id} nome={v.nome ?? `Versão ${v.versao_n}`} /> : null}
                    </li>
                  ))}
                </ul>
                {ACEITA_VERSAO.has(m.estado) ? (
                  <div className="flex flex-wrap items-start gap-3">
                    <GerarMinuta processoId={processoId} onFeito={onFeito} />
                    <EnviarContrato processoId={processoId} rotulo={m.versoes.length ? "Enviar nova versão do contrato" : "Enviar contrato"} variante="outline" onFeito={onFeito} />
                  </div>
                ) : null}
              </>
            )}
          </Estados>
        </section>
      ) : null}

      <section aria-labelledby="doc-h" className="space-y-3">
        <h2 id="doc-h" className="text-base font-semibold">Documentos</h2>
        <Estados q={docs} isEmpty={(d) => d.filter(forasDoContrato).length === 0} skeletonRows={1} vazio={null}>
          {(d) => <ListaArquivos itens={d.filter(forasDoContrato)} processoId={processoId} />}
        </Estados>
        <input ref={input} id="arquivo-novo" type="file" className="sr-only" tabIndex={-1} aria-label="Escolher arquivo"
          accept={ACCEPT_ATTR}
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (f) void escolhido(f);
          }} />
        <Btn type="button" variant="outline" busy={envio.enviando} onClick={() => input.current?.click()}>
          <Upload className="mr-2 h-4 w-4" aria-hidden="true" />Enviar arquivo
        </Btn>
        <Meta>PDF, foto ou Word, até 50 MB.{etapaAtual ? " O arquivo é guardado na etapa em que o processo está." : ""}</Meta>
        {envio.enviando ? <p role="status" className="text-base">Enviando…</p> : null}
        {feito ? <p role="status" className="text-base font-medium">{feito}</p> : null}
        <div className={SEED_GRANDE}><UploadErro erro={envio.erro} onDismiss={envio.limpar} /></div>
      </section>
    </div>
  );
}

export function QuemAcompanha({ processoId }: { processoId: string }) {
  const q = useParticipantes(processoId);
  return (
    <Estados q={q} isEmpty={(d) => d.filter((p) => p.ativo).length === 0} skeletonRows={1} vazio={<Vazio>Ninguém além da equipe acompanha este processo.</Vazio>}>
      {(d) => (
        <ul className="divide-y divide-border">
          {d.filter((p) => p.ativo).map((p) => <li key={p.user_id} className="py-2"><strong className="font-medium">{p.nome}</strong> · {PAPEL[p.papel] ?? "—"}</li>)}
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
        <ol className="divide-y divide-border" data-testid="historico">
          {itens.map((h) => (
            <li key={h.seq} className="py-2.5">
              <Meta>{fDataHora(h.quando)} · {"sistema" in h.ator ? "Sistema" : h.ator.nome}</Meta>
              <p className="font-medium">{h.titulo}</p>
              {h.motivo ? <p>Motivo: {h.motivo}</p> : null}
            </li>
          ))}
        </ol>
      )}
    </Estados>
  );
}
