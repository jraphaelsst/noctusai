/**
 * "Documentos" of a lead: the company's minimum documentation template per lead stage (Primeiro contato, Antes da visita, Depois da visita:
 * crédito, Proposta) with what is still missing, so the office asks the broker for exactly that; and the upload of ONE file on its row.
 * The office uploads on a broker's behalf (most brokers send the files by WhatsApp / e-mail): every upload says WHO SHOULD HAVE COLLECTED it
 * (pre-filled with the lead's broker: one click; or "o escritório") and, optionally, who handed it over and how. A missing document warns,
 * it never blocks a step. The rows, the stage and the permission come from the server (`GET /{id}/documentos`); nothing here decides them.
 */
import { useRef, useState } from "react";
import { Check, Upload } from "lucide-react";
import { toast } from "sonner";
import { UploadErro, useUploadDocumento } from "@noctusai/lib";

import { ACEITOS, ACCEPT_ATTR, MAX_BYTES, MENSAGEM_TIPO } from "@/processos/components/EnviarContrato";
import { Alerta, Btn, Chip, Meta } from "@/processos/components/ui";
import { camposDaOrigem, origemInicial, QuemEntregou, type Origem } from "@/processos/components/QuemEntregou";
import type { ItemDocumento } from "@/processos/types";

import { useCorretores, useDocumentosLead, useEnviarDocumentoLead } from "../hooks";
import type { Corretor, DocumentosLead as Dados } from "../types";
import { Estados } from "./Estados";

function Linha({ casoId, item, origem, podeEnviar }: { casoId: string; item: ItemDocumento; origem: Origem; podeEnviar: boolean }) {
  const input = useRef<HTMLInputElement>(null);
  const enviar = useEnviarDocumentoLead(casoId);
  const envio = useUploadDocumento(
    (file: File) => enviar.mutateAsync({ file, envio: { categoria: item.chave, ...camposDaOrigem(origem) } }),
    { aceitos: ACEITOS, maxBytes: MAX_BYTES, mensagemTipo: () => MENSAGEM_TIPO },
  );
  async function escolhido(f: File) {
    const r = await envio.enviar(f);
    if (r.ok) toast.success(`Pronto: “${f.name}” foi guardado em “${item.rotulo}”.`);
  }
  const ok = item.situacao === "recebido";
  return (
    <li data-situacao={item.situacao} data-chave={item.chave} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
      <div className="flex min-w-0 items-start gap-3">
        <span aria-hidden="true" className={`grid h-7 w-7 flex-none place-items-center rounded-full border-2 ${ok ? "border-[#16874b] bg-[#16874b] text-white" : "border-border"}`}>
          {ok ? <Check className="h-4 w-4" /> : null}
        </span>
        <div className="min-w-0">
          <b className="block break-words font-bold">{item.rotulo}</b>
          <Meta>{ok ? (item.dado ? "Já está no cadastro" : "Recebido") : item.dado ? "Ainda não está no cadastro" : "Ainda falta"}{item.opcional && !ok ? " (se houver)" : ""}</Meta>
        </div>
      </div>
      {!item.dado && podeEnviar ? (
        <div className="flex flex-wrap items-center gap-2">
          <input ref={input} type="file" accept={ACCEPT_ATTR} className="sr-only" aria-label={`Escolher o arquivo: ${item.rotulo}`}
                 onChange={(e) => { const f = e.target.files?.[0]; if (f) void escolhido(f); e.target.value = ""; }} />
          <Btn type="button" variant="outline" busy={envio.enviando} disabled={!origem.responsavel} onClick={() => input.current?.click()} aria-label={`Enviar arquivo: ${item.rotulo}`}>
            <Upload className="mr-1 h-4 w-4" aria-hidden="true" />Enviar
          </Btn>
        </div>
      ) : null}
      {envio.erro ? <div className="basis-full"><UploadErro erro={envio.erro} /></div> : null}
    </li>
  );
}

export function PainelDocumentosLead({ casoId, dados, corretores }: { casoId: string; dados: Dados; corretores: Corretor[] }) {
  const [origem, setOrigem] = useState<Origem>(origemInicial(dados.corretor_id));
  const faltam = dados.etapas.reduce((n, e) => n + e.faltando, 0);
  return (
    <div data-testid="documentos-lead" className="space-y-6">
      {faltam > 0 ? <Alerta>Faltam {faltam} {faltam === 1 ? "item" : "itens"} do mínimo da empresa. Peça ao corretor exatamente o que está em “Ainda falta”. Nada disso impede o próximo passo.</Alerta> : null}
      {dados.pode_enviar ? <QuemEntregou origem={origem} corretores={corretores} aoMudar={setOrigem} canais={dados.canais} />
        : <Meta>Você pode ver os documentos deste lead, mas não enviar nesta etapa.</Meta>}
      {dados.etapas.filter((e) => e.itens.length > 0).map((e) => (
        <section key={e.etapa} aria-labelledby={`dl-${e.etapa}`} data-etapa={e.etapa} className="space-y-3">
          <h3 id={`dl-${e.etapa}`} className="flex flex-wrap items-center gap-2 text-base font-semibold">
            {e.rotulo}
            {e.etapa === dados.etapa_atual ? <Chip tone="info">Etapa atual</Chip> : null}
            {e.faltando > 0 ? <Chip tone="warn">Faltam {e.faltando}</Chip> : <Chip tone="ok">Em dia</Chip>}
          </h3>
          <ul aria-label={`Documentos: ${e.rotulo}`} className="divide-y divide-border">
            {e.itens.map((i) => <Linha key={`${i.chave}:${i.parte}`} casoId={casoId} item={i} origem={origem} podeEnviar={dados.pode_enviar} />)}
          </ul>
        </section>
      ))}
    </div>
  );
}

export function DocumentosLead({ casoId }: { casoId: string }) {
  const q = useDocumentosLead(casoId);
  const corretores = useCorretores();
  return <Estados q={q} skeletonRows={4} vazio={null}>{(d) => <PainelDocumentosLead casoId={casoId} dados={d} corretores={corretores.data ?? []} />}</Estados>;
}
