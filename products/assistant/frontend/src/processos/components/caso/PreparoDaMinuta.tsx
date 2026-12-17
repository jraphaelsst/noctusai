/**
 * What the contract still needs, next to "Gerar minuta" (owner decision 2026-12-14): the documents that are not in the system yet, grouped by
 * stage, each leading to its row of the checklist; the missing data, a second list; what stops it; and where the sale and the linked
 * atendimento disagree (both values, the sale's is the one used). Everything comes from the server's readiness.
 */
import { fData } from "../../format";
import type { CertidaoVencida, DiferencaMinuta, DocumentoFaltando, ProntidaoMinuta } from "../../types";
import { Meta } from "../ui";

/** The DOM id of a checklist row: the missing-document list leads to it. */
export const idDaLinha = (parte: string, chave: string) => `doc-${parte}-${chave}`;

function irPara(id: string) {
  const el = document.getElementById(id);
  if (!el) return;
  el.scrollIntoView?.({ block: "center" });
  el.focus();
}

const MOTIVO: Record<DocumentoFaltando["motivo"], string> = {
  sem_arquivo: "", marcado_sem_arquivo: "marcado como recebido, mas sem o arquivo", sem_informacao: "informação ainda não registrada", vencida: "",
};

/** The owner's 30-day rule, in the words of the screen: "Certidão vencida em dd/mm/aaaa — refazer". */
export const textoVencida = (v: CertidaoVencida) => `Certidão vencida em ${fData(v.vencida_em)} — refazer`;

export function DocumentosFaltando({ itens }: { itens: DocumentoFaltando[] }) {
  if (!itens.length) return null;
  const etapas = [...new Map(itens.map((i) => [i.etapa, i.etapa_rotulo])).entries()];
  return (
    <div className="space-y-2" data-testid="minuta-documentos-faltando">
      <p className="text-base font-medium">{itens.length === 1 ? "Ainda falta 1 documento da venda" : `Ainda faltam ${itens.length} documentos da venda`}. O contrato pode ser feito assim mesmo:</p>
      {etapas.map(([etapa, rotulo]) => (
        <div key={etapa}>
          <p className="text-sm font-semibold">{rotulo}</p>
          <ul className="list-disc pl-5">
            {itens.filter((i) => i.etapa === etapa).map((i) => {
              const nota = [i.vencida ? textoVencida(i.vencida) : MOTIVO[i.motivo], i.falta_de?.length ? `no atendimento, falta o de ${i.falta_de.join(" e ")}` : ""].filter(Boolean).join("; ");
              return (
                <li key={`${i.chave}:${i.parte}`}>
                  <button type="button" className="ws-link min-h-[32px] text-left" onClick={() => irPara(idDaLinha(i.parte, i.chave))}>{i.rotulo}</button>
                  {nota ? <span className="text-sm text-muted-foreground"> ({nota})</span> : null}
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </div>
  );
}

export function DadosFaltando({ p }: { p: Pick<ProntidaoMinuta, "faltando" | "bloqueios" | "confirmacoes_pendentes"> }) {
  const avisos = [...p.bloqueios, ...p.confirmacoes_pendentes].map((x) => x.mensagem).filter((m): m is string => !!m);
  if (!p.faltando.length && !avisos.length) return null;
  return (
    <div className="space-y-1" data-testid="minuta-faltando">
      {p.faltando.length ? <>
        <p className="text-base font-medium">Dados que ainda faltam:</p>
        <ul className="list-disc pl-5">{p.faltando.map((f) => <li key={`${f.campo}-${f.parte_id ?? ""}`}>{f.rotulo}</li>)}</ul>
      </> : null}
      {avisos.length ? <>
        <p className="text-base font-medium">Antes de gerar, resolva:</p>
        <ul className="list-disc pl-5">{avisos.map((m) => <li key={m}>{m}</li>)}</ul>
      </> : null}
    </div>
  );
}

const PARTE: Record<DiferencaMinuta["parte"], string> = { comprador: "comprador", vendedor: "vendedor", venda: "" };

export function Diferencas({ itens, aConferir }: { itens: DiferencaMinuta[]; aConferir: string[] }) {
  return (
    <>
      {itens.length ? (
        <div className="space-y-1" data-testid="minuta-diferencas">
          <p className="text-base font-medium">A venda e o atendimento dizem coisas diferentes. O contrato usa o que está na venda:</p>
          <ul className="space-y-2">
            {itens.map((d) => (
              <li key={`${d.parte}-${d.campo}`}>
                <span className="font-medium">{d.rotulo}{PARTE[d.parte] ? ` (${PARTE[d.parte]})` : ""}</span>
                <Meta>Na venda: {d.venda ?? "—"} · No atendimento: {d.atendimento ?? "—"}</Meta>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      {aConferir.length ? (
        <div className="space-y-1" data-testid="minuta-a-conferir">
          <p className="text-base font-medium">Lido pelo sistema no atendimento e ainda não conferido por ninguém:</p>
          <ul className="list-disc pl-5">{aConferir.map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      ) : null}
    </>
  );
}
