/**
 * Upload from the track step (D26): the proof of a step (comprovante do sinal, laudo, contrato do banco, ITBI, matrícula) is
 * the SAME document row that appears in Documentos -- sent here it is born tied to the track + evidence, never copied.
 * Same flow as the Documentos tab (init -> bytes through the BFF -> confirm); the confirmed row is written into both the
 * documentos list and (settle) the ficha, so the step shows it at once. A refusal stays on screen (`<UploadErro>`).
 */
import { toast } from "sonner";
import { UploadErro, useUploadDocumento } from "@noctusai/lib";

import { useAnexarDocumento } from "@/processos/hooks";
import type { TrilhaFicha } from "@/processos/types";
import type { UploadBody } from "@/processos/api";
import { Meta } from "@/processos/components/ui";

/** Which proofs each front accepts (catalog `evidencias`, each bound to ONE track). */
export const EVIDENCIAS: Record<string, { evidencia: NonNullable<UploadBody["evidencia"]>; rotulo: string; parte: UploadBody["parte"]; categoria: string }[]> = {
  sinal: [{ evidencia: "sinal_comprovante", rotulo: "Comprovante do sinal", parte: "venda", categoria: "Comprovante" }],
  fin: [
    { evidencia: "laudo", rotulo: "Laudo", parte: "imovel", categoria: "Laudo" },
    { evidencia: "contrato_banco", rotulo: "Contrato do banco", parte: "venda", categoria: "Contrato do banco" },
  ],
  esc: [{ evidencia: "itbi_comprovante", rotulo: "Comprovante do ITBI", parte: "venda", categoria: "ITBI" }],
  registro: [{ evidencia: "matricula", rotulo: "Matrícula registrada", parte: "imovel", categoria: "Matrícula" }],
};
const ACEITOS = ["application/pdf", "image/jpeg", "image/png", "image/heic", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"];

function Um({ processoId, trilha, ev, enviados }: {
  processoId: string;
  trilha: string;
  ev: (typeof EVIDENCIAS)[string][number];
  enviados: string[];
}) {
  const anexar = useAnexarDocumento(processoId);
  const envio = useUploadDocumento(
    (file: File) => anexar.mutateAsync({ file, meta: { parte: ev.parte, tipo: "pessoal", categoria: ev.categoria, trilha, evidencia: ev.evidencia } }),
    { aceitos: ACEITOS, maxBytes: 50 * 1024 * 1024, mensagemTipo: () => "tipo de arquivo não permitido. Envie PDF, JPG, PNG, HEIC ou DOCX." },
  );
  const id = `ev-${trilha}-${ev.evidencia}`;
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium">{ev.rotulo}</label>
      {enviados.length ? <Meta>Enviado: {enviados.join(", ")}.</Meta> : <Meta>Ainda não enviado. PDF, JPG, PNG, HEIC ou DOCX, até 50 MB.</Meta>}
      <input
        id={id}
        type="file"
        accept=".pdf,.jpg,.jpeg,.png,.heic,.docx"
        className="block w-full text-sm file:mr-3 file:min-h-11 file:rounded-md file:border file:border-input file:bg-background file:px-3"
        disabled={envio.enviando}
        onChange={async (e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          if (!f) return;
          const r = await envio.enviar(f);
          if (r.ok) toast.success(`“${f.name}” enviado.`);
        }}
      />
      {envio.enviando ? <p role="status" className="text-sm text-muted-foreground">Enviando…</p> : null}
      <UploadErro erro={envio.erro} onDismiss={envio.limpar} />
    </div>
  );
}

export function EvidenciaTrilha({ processoId, chave, trilha, podeEditar }: { processoId: string; chave: string; trilha: TrilhaFicha; podeEditar: boolean }) {
  const itens = EVIDENCIAS[chave];
  if (!itens || !podeEditar) return null;
  return (
    <div className="space-y-3 rounded-md border border-dashed border-border p-3" aria-label={`Anexos desta etapa: ${chave}`}>
      {itens.map((ev) => (
        <Um key={ev.evidencia} processoId={processoId} trilha={chave} ev={ev} enviados={(trilha.documentos ?? []).filter((d) => d.evidencia === ev.evidencia).map((d) => d.nome)} />
      ))}
    </div>
  );
}
