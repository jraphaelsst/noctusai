/**
 * "O que cada etapa pede": the documents of the sale, stage by stage (Nova, Em negociação, Documentos, Contrato, Sinal, Financiamento, Escritura,
 * Em qualquer etapa). One row per document: Recebido / Ainda falta / Não se aplica, an upload on the row, and the way to say "não se aplica" or
 * "recebido" (an e-mail has no file). What is missing is shown on its stage and WARNS on the step; it never blocks one.
 * The rows come from the server (`ficha.documentos_por_etapa`): nothing here decides what a stage asks.
 * A row the linked atendimento already holds says so and asks for nothing (owner decision 2026-12-14: one place for the documents).
 * So does a row the people linked to their Social Wiring lead already have there (2026-12-16), with the file to open from here.
 * An upload goes to its owner's own record (the person, the company or the property, 2026-12-18). While the owner is not known it stays here,
 * counts all the same, and says "sem dono definido"; linking the party files it by itself.
 * A certidão older than 30 days (owner rule 2026-12-16), wherever it is, counts for nothing: the row says "Certidão vencida em dd/mm/aaaa — refazer".
 * Every upload says WHO SHOULD HAVE COLLECTED the document (pre-filled with the case's broker: one click; or "o escritório") and, optionally,
 * who handed it over and how -- the same form and fields as the lead's documents (`QuemEntregou`).
 */
import { useEffect, useRef, useState } from "react";
import { Check, Upload } from "lucide-react";
import { toast } from "sonner";
import { UploadErro, useUploadDocumento } from "@noctusai/lib";

import { falhaDoUsuario } from "../../errors";
import { getProcessosApi } from "../../api";
import { useAnexarDocumento, useColetaDocumentos, useDocumentosDoAtendimento, useDocumentosDosLeads, useMarcarDocumento } from "../../hooks";
import type { DocumentoDoLead, DocumentosDoAtendimento, DocumentosDosLeads, EtapaDocumentos, ItemDocumento, SituacaoDocumento } from "../../types";
import type { MarcaDocumentoBody } from "../../api";
import { ACEITOS, ACCEPT_ATTR, MAX_BYTES, MENSAGEM_TIPO } from "../EnviarContrato";
import { camposDaOrigem, origemInicial, QuemEntregou, type Origem } from "../QuemEntregou";
import { Alerta, Btn, Chip, Meta } from "../ui";
import { idDaLinha, textoVencida } from "./PreparoDaMinuta";

type NoCard = DocumentosDoAtendimento["linhas"][number];
type NoLead = DocumentosDosLeads["linhas"][number];
/** Held whole by the atendimento, and nothing on the sale says otherwise. */
const vemDoCard = (i: ItemDocumento, c: NoCard | undefined) => !!c?.completo && i.situacao !== "nao_se_aplica" && !i.documento_ids.length;

/** Who holds the file in SW, in words: "lead Fulana" / "leads Fulana e Beltrano" / "cadastro do imóvel". */
const deQuem = (l: NoLead) => {
  if (l.documentos.length && l.documentos.every((d) => d.origem === "imovel")) return "cadastro do imóvel";
  const nomes = [...new Set(l.documentos.filter((d) => d.origem !== "imovel").map((d) => d.pessoa ?? "sem nome"))];
  return `${nomes.length > 1 ? "leads" : "lead"} ${nomes.join(" e ")}`;
};

function AbrirDoLead({ processoId, d }: { processoId: string; d: DocumentoDoLead }) {
  const [abrindo, setAbrindo] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const rotulo = d.nome ?? d.tipo;
  async function abrir() {
    setAbrindo(true);
    setErro(null);
    try {
      const { url } = await getProcessosApi().documentoDoLeadAcesso(processoId, d.origem, d.documento_id);
      window.open(url, "_blank", "noopener,noreferrer");
    } catch (e) {
      setErro(falhaDoUsuario(e)?.mensagem ?? "Não foi possível abrir o arquivo.");
    } finally {
      setAbrindo(false);
    }
  }
  return (
    <span className="space-y-2">
      <Btn type="button" variant="outline" busy={abrindo} onClick={() => void abrir()} aria-label={`Abrir ${rotulo} (Social Wiring)`}>Abrir</Btn>
      {erro ? <Alerta>{erro}</Alerta> : null}
    </span>
  );
}

const TEXTO: Record<SituacaoDocumento, string> = { recebido: "Recebido", falta: "Ainda falta", nao_se_aplica: "Não se aplica", vencida: "Vencida" };
const PENDENTE: SituacaoDocumento[] = ["falta", "vencida"];
/** The newest expired certidão the atendimento / the SW leads hold for this row, when nothing valid answers it. */
const vencidaFora = (...fontes: (NoCard | undefined)[]) =>
  fontes.flatMap((f) => (f && !f.completo ? f.vencidas ?? [] : [])).sort((a, b) => b.emitida_em.localeCompare(a.emitida_em))[0];

function Linha({ processoId, item, origem, card, lead, semDono }: { processoId: string; item: ItemDocumento; origem: Origem | null; card?: NoCard; lead?: NoLead; semDono?: boolean }) {
  const input = useRef<HTMLInputElement>(null);
  const anexar = useAnexarDocumento(processoId);
  const marcar = useMarcarDocumento(processoId);
  const envio = useUploadDocumento(
    (file: File) => anexar.mutateAsync({ file, meta: { parte: item.parte, tipo: item.tipo, categoria: item.chave, ...(item.trilha ? { trilha: item.trilha } : {}),
                                                     ...(origem ? camposDaOrigem(origem) : {}) } }),
    { aceitos: ACEITOS, maxBytes: MAX_BYTES, mensagemTipo: () => MENSAGEM_TIPO },
  );
  async function escolhido(f: File) {
    const r = await envio.enviar(f);
    if (r.ok) toast.success(`Pronto: “${f.name}” foi guardado em “${item.rotulo}”.`);
  }
  const marca = (situacao: MarcaDocumentoBody["situacao"]) => marcar.mutate({ categoria: item.chave, parte: item.parte, situacao });
  const noCard = vemDoCard(item, card);
  const noLead = !noCard && vemDoCard(item, lead);
  const ok = item.situacao === "recebido" || noCard || noLead;
  const vencida = !noCard && !noLead && PENDENTE.includes(item.situacao) ? item.vencida ?? vencidaFora(card, lead) : undefined;
  return (
    <li id={idDaLinha(item.parte, item.chave)} tabIndex={-1} data-situacao={item.situacao} data-chave={item.chave} data-no-card={noCard || undefined} data-no-lead={noLead || undefined} className="scroll-mt-24 flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
      <div className="flex min-w-0 items-start gap-3">
        <span aria-hidden="true" className={`grid h-7 w-7 flex-none place-items-center rounded-full border-2 ${ok ? "border-[#16874b] bg-[#16874b] text-white" : "border-border"}`}>
          {ok ? <Check className="h-4 w-4" /> : null}
        </span>
        <div className="min-w-0"><b className="block break-words font-bold">{item.rotulo}</b><Meta>{noCard ? "Recebido · no card do atendimento" : noLead && lead ? `Recebido · no Social Wiring (${deQuem(lead)})` : vencida ? textoVencida(vencida) : TEXTO[item.situacao]}{!noCard && !noLead && item.opcional && item.situacao === "falta" ? " (se houver)" : ""}
          {!noCard && !noLead && item.situacao === "falta" && card?.falta_de.length ? ` · no card do atendimento, falta o de ${card.falta_de.join(" e ")}` : ""}
          {!noCard && !noLead && item.situacao === "falta" && lead?.falta_de.length ? ` · no Social Wiring, falta o de ${lead.falta_de.join(" e ")}` : ""}
          {semDono ? " · sem dono definido (vincule a pessoa, a empresa ou o imóvel e o arquivo vai para o cadastro)" : ""}</Meta></div>
      </div>
      {noLead && lead ? <div className="flex flex-wrap items-center gap-2">{lead.documentos.map((d) => <AbrirDoLead key={`${d.origem}:${d.documento_id}`} processoId={processoId} d={d} />)}</div>
        : noCard ? null : <div className="flex flex-wrap items-center gap-2">
        {!item.dado ? (
          <>
            <input ref={input} type="file" accept={ACCEPT_ATTR} className="sr-only" aria-label={`Escolher o arquivo: ${item.rotulo}`} onChange={(e) => { const f = e.target.files?.[0]; if (f) void escolhido(f); e.target.value = ""; }} />
            <Btn type="button" variant="outline" busy={envio.enviando} disabled={!origem} onClick={() => input.current?.click()} aria-label={`Enviar arquivo: ${item.rotulo}`}><Upload className="mr-1 h-4 w-4" aria-hidden="true" />Enviar</Btn>
          </>
        ) : null}
        {item.situacao !== "recebido" && item.dado ? <Btn type="button" variant="outline" onClick={() => marca("recebido")}>Marcar como recebido</Btn> : null}
        {item.situacao !== "nao_se_aplica" ? <Btn type="button" variant="outline" onClick={() => marca("nao_se_aplica")} aria-label={`Não se aplica: ${item.rotulo}`}>Não se aplica</Btn> : null}
        {!PENDENTE.includes(item.situacao) && !item.documento_ids.length ? <Btn type="button" variant="outline" onClick={() => marca("falta")} aria-label={`Voltar para ainda falta: ${item.rotulo}`}>Desfazer</Btn> : null}
      </div>}
      {envio.erro ? <div className="basis-full"><UploadErro erro={envio.erro} /></div> : null}
      {marcar.isError ? <div className="basis-full"><Alerta>Não foi possível registrar. Tente de novo.</Alerta></div> : null}
    </li>
  );
}

export function ChecklistPorEtapa({ processoId, etapas }: { processoId: string; etapas: EtapaDocumentos[] }) {
  const coleta = useColetaDocumentos(processoId);
  const doCard = useDocumentosDoAtendimento(processoId);
  const doLead = useDocumentosDosLeads(processoId);
  const card = new Map((doCard.data?.linhas ?? []).map((l) => [`${l.chave}:${l.parte}`, l]));
  const lead = new Map((doLead.data?.linhas ?? []).map((l) => [`${l.chave}:${l.parte}`, l]));
  const soltos = new Set(doLead.data?.sem_dono ?? []);
  const fora = (i: ItemDocumento) => vemDoCard(i, card.get(`${i.chave}:${i.parte}`)) || vemDoCard(i, lead.get(`${i.chave}:${i.parte}`));
  const faltando = (e: EtapaDocumentos) => e.itens.filter((i) => PENDENTE.includes(i.situacao) && !i.opcional && !fora(i)).length;
  const [origem, setOrigem] = useState<Origem | null>(null);
  // The pre-filled choice arrives with the roster; until then the upload waits (it must say who should have collected the file).
  useEffect(() => { if (coleta.data && origem === null) setOrigem(origemInicial(coleta.data.corretor_id)); }, [coleta.data, origem]);
  return (
    <div data-testid="checklist-por-etapa" className="space-y-6">
      {coleta.data && origem ? <QuemEntregou origem={origem} corretores={coleta.data.corretores} aoMudar={setOrigem} canais={coleta.data.canais} />
        : coleta.isError ? <Alerta>Não foi possível carregar a lista de corretores. Recarregue a página para enviar documentos.</Alerta> : null}
      {doCard.isError && !doCard.data ? <Alerta>Não consegui ver os documentos do atendimento ligado a esta venda. Alguns itens abaixo podem já estar lá.</Alerta> : null}
      {doLead.isError && !doLead.data ? <Alerta>Não consegui ver os documentos que estão no Social Wiring. Alguns itens abaixo podem já estar lá.</Alerta> : null}
      {etapas.filter((e) => e.itens.length > 0).map((e) => (
        <section key={e.etapa} aria-labelledby={`cl-${e.etapa}`} data-etapa={e.etapa} className="space-y-3">
          <h3 id={`cl-${e.etapa}`} className="flex flex-wrap items-center gap-2 text-base font-semibold">
            {e.rotulo}{faltando(e) > 0 ? <Chip tone="warn">Faltam {faltando(e)}</Chip> : <Chip tone="ok">Em dia</Chip>}
          </h3>
          <ul aria-label={`Documentos: ${e.rotulo}`} className="divide-y divide-border">
            {e.itens.map((i) => <Linha key={`${i.chave}:${i.parte}`} processoId={processoId} item={i} origem={origem} card={card.get(`${i.chave}:${i.parte}`)} lead={lead.get(`${i.chave}:${i.parte}`)} semDono={i.documento_ids.some((d) => soltos.has(d))} />)}
          </ul>
        </section>
      ))}
    </div>
  );
}
