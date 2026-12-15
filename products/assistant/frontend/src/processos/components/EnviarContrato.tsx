/**
 * "Enviar contrato": ONE action for the contract file. The user picks the file; the screen uploads it, confirms it and registers
 * the new contract version (`POST /{id}/minuta/versoes`). A contract made outside the system passes the same document gate as a generated
 * one (owner decision 2026-12-14): while a document is missing the button waits and says so. The three server calls are an implementation detail the user never sees.
 * Used by the big button (when the next step is blocked only by the missing file) and by "Enviar nova versão do contrato".
 */
import { useRef, useState } from "react";
import { Upload } from "lucide-react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { UploadErro, useUploadDocumento } from "@noctusai/lib";

import { falhaDoUsuario } from "../errors";
import { useAnexarDocumento, useNovaVersaoContrato, useProntidaoMinuta } from "../hooks";
import { SEED_GRANDE } from "./ComposicaoForm";
import { Alerta, Btn, Meta, cx } from "./ui";

export const ACEITOS = ["application/pdf", "image/jpeg", "image/png", "image/webp", "image/heic", "application/msword", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"];
export const MAX_BYTES = 50 * 1024 * 1024;
export const ACCEPT_ATTR = ".pdf,.jpg,.jpeg,.png,.webp,.heic,.doc,.docx";
export const MENSAGEM_TIPO = "Este tipo de arquivo não pode ser enviado. Use PDF, foto (JPG, PNG, HEIC) ou Word.";

export function EnviarContrato({ processoId, rotulo, destaque, explicacao, onFeito, variante = "primary" }: {
  processoId: string;
  rotulo: string;
  destaque?: boolean;
  explicacao?: string;
  /** The parent that stays mounted shows the sentence too: this button can disappear once the case moves on. */
  onFeito?: (mensagem: string) => void;
  variante?: "primary" | "outline";
}) {
  const anexar = useAnexarDocumento(processoId);
  const nova = useNovaVersaoContrato(processoId);
  const prontidao = useProntidaoMinuta(processoId);
  const faltam = prontidao.data?.documentos_faltando.length ?? 0;
  const input = useRef<HTMLInputElement>(null);
  const [feito, setFeito] = useState<string | null>(null);
  const [erroVersao, setErroVersao] = useState<string | null>(null);
  const [registrando, setRegistrando] = useState(false);

  const envio = useUploadDocumento(
    (file: File) => anexar.mutateAsync({ file, meta: { parte: "venda", tipo: "contrato", trilha: "contrato" } }),
    { aceitos: ACEITOS, maxBytes: MAX_BYTES, mensagemTipo: () => MENSAGEM_TIPO },
  );

  async function escolhido(f: File) {
    setFeito(null);
    setErroVersao(null);
    const r = await envio.enviar(f);
    if (!r.ok) return;
    setRegistrando(true);
    nova.mutate({ documentoId: r.valor.documento_id }, {
      onSuccess: () => {
        setRegistrando(false);
        const msg = `Pronto: “${f.name}” é a nova versão do contrato.`;
        setFeito(msg);
        toast.success(msg);
        onFeito?.(msg);
      },
      onError: (e) => {
        setRegistrando(false);
        setErroVersao(falhaDoUsuario(e)?.mensagem ?? "O arquivo foi enviado, mas não consegui registrar a versão do contrato. Tente de novo.");
      },
    });
  }

  return (
    <div className="space-y-3">
      <input ref={input} type="file" className="sr-only" tabIndex={-1} aria-label={`Escolher o arquivo: ${rotulo}`} accept={ACCEPT_ATTR}
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          if (f) void escolhido(f);
        }} />
      <Btn type="button" variant={variante} className={cx(destaque ? "min-h-16 w-full text-xl font-bold sm:w-auto" : "w-full sm:w-auto")}
        busy={envio.enviando || registrando} disabled={faltam > 0} onClick={() => input.current?.click()}>
        <Upload className="mr-2 h-5 w-5" aria-hidden="true" />{rotulo}
      </Btn>
      {faltam > 0 ? (
        <Meta data-testid="contrato-espera-documentos">{faltam === 1 ? "Falta 1 documento" : `Faltam ${faltam} documentos`} para o contrato entrar no sistema.{" "}
          <Link to={`/processos/${processoId}/documentos`} className="ws-link font-semibold">Ver quais</Link></Meta>
      ) : <>
        {explicacao ? <Meta>{explicacao}</Meta> : null}
        <Meta>PDF, foto ou Word, até 50 MB.</Meta>
      </>}
      {envio.enviando || registrando ? <p role="status" className="text-lg">Enviando…</p> : null}
      {feito ? <p role="status" className="text-lg font-medium">{feito}</p> : null}
      {erroVersao ? <Alerta>{erroVersao}</Alerta> : null}
      <div className={SEED_GRANDE}><UploadErro erro={envio.erro} onDismiss={envio.limpar} /></div>
    </div>
  );
}
