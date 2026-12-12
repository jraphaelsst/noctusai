/**
 * "Quem entregou os documentos": who SHOULD HAVE COLLECTED a document (pre-filled with the case's broker: one click; or "o escritório"),
 * who handed it over and how. ONE form for the lead's documents and the sale's documents, so both record the same four fields
 * (SW `app/modules/documentos_coleta.py`). Shared by every row of a panel: the office files several papers of one delivery at once.
 */
import type { CanalDocumento, CorretorRoster, OrigemDocumento } from "../types";

export const CANAL: Record<CanalDocumento, string> = { whatsapp: "WhatsApp", email: "E-mail", presencial: "Pessoalmente", sistema: "Pelo sistema", outro: "Outro" };
export const ESCRITORIO = "escritorio";

/** What the person picked: `responsavel` is a roster broker id or `ESCRITORIO`. */
export interface Origem { responsavel: string; recebidoDe: string; canal: CanalDocumento | "" }

/** The starting choice: the case's broker when there is one on the roster, else the office. */
export const origemInicial = (corretorId: string | null | undefined): Origem => ({ responsavel: corretorId ?? ESCRITORIO, recebidoDe: "", canal: "" });

/** The four fields the server records, from what the person picked. */
export function camposDaOrigem(o: Origem): OrigemDocumento {
  return {
    responsavel_coleta_tipo: o.responsavel === ESCRITORIO ? "escritorio" : "corretor",
    responsavel_coleta_corretor_id: o.responsavel === ESCRITORIO ? null : o.responsavel,
    recebido_de_corretor_id: o.recebidoDe || null,
    canal: o.canal || null,
  };
}

export function QuemEntregou({ origem, corretores, aoMudar, canais }: { origem: Origem; corretores: CorretorRoster[]; aoMudar: (o: Origem) => void; canais: CanalDocumento[] }) {
  const ativos = corretores.filter((c) => c.ativo !== false);
  return (
    <fieldset className="grid gap-3 rounded-lg border border-border p-3 sm:grid-cols-3" aria-label="Quem entregou os documentos">
      <label className="grid gap-1 text-sm font-semibold">Quem deveria ter coletado
        <select className="min-h-11 rounded-md border border-border bg-background px-2 font-normal" value={origem.responsavel}
                onChange={(e) => aoMudar({ ...origem, responsavel: e.target.value })}>
          {ativos.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
          <option value={ESCRITORIO}>O escritório</option>
        </select>
      </label>
      <label className="grid gap-1 text-sm font-semibold">Quem mandou (se souber)
        <select className="min-h-11 rounded-md border border-border bg-background px-2 font-normal" value={origem.recebidoDe}
                onChange={(e) => aoMudar({ ...origem, recebidoDe: e.target.value })}>
          <option value="">Não sei</option>
          {ativos.map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
        </select>
      </label>
      <label className="grid gap-1 text-sm font-semibold">Por onde chegou
        <select className="min-h-11 rounded-md border border-border bg-background px-2 font-normal" value={origem.canal}
                onChange={(e) => aoMudar({ ...origem, canal: e.target.value as CanalDocumento | "" })}>
          <option value="">Não informar</option>
          {canais.map((c) => <option key={c} value={c}>{CANAL[c]}</option>)}
        </select>
      </label>
    </fieldset>
  );
}
