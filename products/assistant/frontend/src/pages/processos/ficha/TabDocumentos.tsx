/**
 * "Documentos": files live in a PRIVATE bucket; each opening asks the server for a short-lived signed link (<= 60 s, logged,
 * role + participation checked server-side). Uploads go straight to the signed storage URL, then are confirmed (size/hash
 * verified). A refusal is never silent: `<UploadErro>` shows it until the next attempt.
 */
import { useState } from "react";
import { toast } from "sonner";
import { UploadErro, useUploadDocumento } from "@noctusai/lib";

import { fData, fTamanho } from "@/processos/format";
import { toastErro } from "@/processos/errors";
import { getProcessosApi } from "@/processos/api";
import { useAnexarDocumento, useDocumentos, useEquipe } from "@/processos/hooks";
import type { Documento } from "@/processos/types";
import { Btn, Card, Estados, Field, INPUT, Meta, Vazio } from "@/processos/components/ui";

const PARTES: [Documento["parte"], string][] = [["comprador", "Comprador"], ["vendedor", "Vendedor"], ["imovel", "Imóvel"], ["venda", "Venda"]];
const CATEGORIAS = ["Documento pessoal", "Certidão", "Comprovante", "Laudo", "Contrato do banco", "ITBI", "Nota fiscal", "Outro"];
const ACEITOS = ["application/pdf", "image/jpeg", "image/png", "image/heic", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"];
const MAX = 50 * 1024 * 1024;

export default function TabDocumentos({ processoId, podeExportar, encerrado }: { processoId: string; podeExportar: boolean; encerrado: boolean }) {
  const docs = useDocumentos(processoId);
  const anexar = useAnexarDocumento(processoId);
  const equipe = useEquipe(true);
  const quem = (uid: string) => equipe.data?.find((m) => m.user_id === uid)?.nome ?? "—";
  const [parte, setParte] = useState<Documento["parte"]>("comprador");
  const [categoria, setCategoria] = useState(CATEGORIAS[0]);
  const [tipo, setTipo] = useState<Documento["tipo"]>("pessoal");
  const [abrindo, setAbrindo] = useState<string | null>(null);

  const envio = useUploadDocumento(
    (file: File) => anexar.mutateAsync({ file, meta: { parte, tipo, categoria } }),
    { aceitos: ACEITOS, maxBytes: MAX, mensagemTipo: () => "tipo de arquivo não permitido. Envie PDF, JPG, PNG, HEIC ou DOCX." },
  );

  async function ver(d: Documento) {
    setAbrindo(d.documento_id);
    try {
      const { url } = await getProcessosApi().documentoAcesso(processoId, d.documento_id);
      window.open(url, "_blank", "noopener,noreferrer");
    } catch (e) {
      toastErro(e);
    } finally {
      setAbrindo(null);
    }
  }

  return (
    <div className="space-y-4">
      <Card aria-labelledby="docs-h">
        <h2 id="docs-h" className="text-base font-semibold">Documentos</h2>
        <Meta>Arquivos ficam em local privado. Cada abertura gera um link que vale poucos segundos e fica registrado: quem abriu e quando.</Meta>
        <Estados q={docs} isEmpty={(d) => d.length === 0} skeletonRows={2} vazio={<Vazio>Nenhum documento ainda. Envie o primeiro abaixo (matrícula, certidões, comprovantes).</Vazio>}>
          {(d) => (
            <ul className="space-y-2" data-testid="lista-documentos">
              {d.map((x) => (
                <li key={x.documento_id} className="flex items-center justify-between gap-3 rounded-md border border-border p-3">
                  <span className="min-w-0 text-sm">
                    <span className="block truncate font-medium">{x.nome}</span>
                    <Meta>{x.categoria ?? "Sem categoria"} · {PARTES.find(([k]) => k === x.parte)?.[1]} · {fTamanho(x.tamanho_bytes)} · {fData(x.criado_em)} · {quem(x.enviado_por)}</Meta>
                  </span>
                  <Btn type="button" variant="outline" busy={abrindo === x.documento_id} onClick={() => void ver(x)} aria-label={`Ver ${x.nome}`}>Ver</Btn>
                </li>
              ))}
            </ul>
          )}
        </Estados>
      </Card>

      <Card
        as="form"
        aria-labelledby="up-h"
        onSubmit={(e: React.FormEvent) => e.preventDefault()}
      >
        <h2 id="up-h" className="text-base font-semibold">Enviar documento</h2>
        <div className="grid gap-3 sm:grid-cols-3">
          <Field id="up-parte" label="De quem">
            <select id="up-parte" className={INPUT} value={parte} onChange={(e) => setParte(e.target.value as Documento["parte"])}>
              {PARTES.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
            </select>
          </Field>
          <Field id="up-cat" label="Categoria">
            <select id="up-cat" className={INPUT} value={categoria} onChange={(e) => setCategoria(e.target.value)}>
              {CATEGORIAS.map((c) => <option key={c}>{c}</option>)}
            </select>
          </Field>
          <Field id="up-tipo" label="Tipo">
            <select id="up-tipo" className={INPUT} value={tipo} onChange={(e) => setTipo(e.target.value as Documento["tipo"])}>
              <option value="pessoal">Pessoal</option>
              <option value="certidao">Certidão</option>
            </select>
          </Field>
        </div>
        <Field id="up-arquivo" label="Arquivo" hint="PDF, JPG, PNG, HEIC ou DOCX, até 50 MB.">
          <input
            id="up-arquivo"
            type="file"
            accept=".pdf,.jpg,.jpeg,.png,.heic,.docx"
            className={INPUT + " py-2"}
            disabled={envio.enviando}
            onChange={async (e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (!f) return;
              const r = await envio.enviar(f);
              if (r.ok) toast.success(`“${f.name}” enviado.`);
            }}
          />
        </Field>
        {envio.enviando ? <p role="status" className="text-sm text-muted-foreground">Enviando…</p> : null}
        <UploadErro erro={envio.erro} onDismiss={envio.limpar} />
      </Card>

      <Card aria-labelledby="pasta-h">
        <h2 id="pasta-h" className="text-base font-semibold">Pasta do processo</h2>
        {/* NOC-REMEDIATE[ui-zip-export]: "Baixar pasta (.zip)" (POST /pasta/exportar, AAL2 + motivo >=10, poll GET /pasta/{id}, signed link) is out of the overnight MVP; the SW endpoints exist in the contract (§ 5.9). */}
        <Meta>
          {encerrado
            ? `A pasta completa (.zip) em breve. ${podeExportar ? "Só admins e o dono, com motivo e o código do celular." : ""}`
            : "A pasta só pode ser baixada depois do encerramento do processo."}
        </Meta>
        <Btn type="button" variant="outline" disabled>Baixar pasta (.zip) — em breve</Btn>
      </Card>
    </div>
  );
}
