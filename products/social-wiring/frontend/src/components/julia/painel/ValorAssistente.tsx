import { useState } from "react";
import { AlertCircle, Loader2 } from "lucide-react";

import {
  MOTIVOS_NAO_REALIZADA, PERIODOS, duracao, porcento, useAssistantValor, type AssistantValor, type MotivoNaoRealizada,
} from "@/hooks/useAssistantValor";
import { mensagemErroServidor } from "@/lib/erroServidor";

const CARD = "rounded-lg border bg-card p-4";
const ROTULO_MOTIVO: Record<MotivoNaoRealizada, string> = {
  cliente_nao_compareceu: "Cliente não compareceu",
  cliente_desistiu: "Cliente desistiu",
  imovel_indisponivel: "Imóvel indisponível",
  outro: "Outro motivo",
};

function Numeros({ v }: { v: AssistantValor }) {
  const r = v.visitas_resultado;
  const t = v.tempo_primeira_resposta;
  const nenhum = v.leads_qualificados.total + r.confirmadas + t.n === 0;
  return (
    <div className="space-y-3">
      {nenhum && (
        <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground" data-testid="valor-vazio">
          Nenhum resultado registrado neste período.
        </p>
      )}
      <div className="grid gap-3 sm:grid-cols-3">
        <div className={CARD} data-testid="valor-leads">
          <p className="text-sm text-muted-foreground">Leads qualificados</p>
          <p className="text-2xl font-bold">{v.leads_qualificados.total}</p>
          <p className="text-xs text-muted-foreground">
            {v.leads_qualificados.estagio_minimo} pelo estágio mínimo · {v.leads_qualificados.lead_pronto} prontos
          </p>
        </div>
        <div className={CARD} data-testid="valor-visitas">
          <p className="text-sm text-muted-foreground">Visitas confirmadas → realizadas</p>
          <p className="text-2xl font-bold">{r.confirmadas} → {r.realizadas}</p>
          <p className="text-sm" data-testid="valor-taxa">Comparecimento: {porcento(r.taxa_comparecimento)}</p>
          <p className="text-xs text-muted-foreground">{r.pendentes} ainda sem resultado</p>
        </div>
        <div className={CARD} data-testid="valor-primeira-resposta">
          <p className="text-sm text-muted-foreground">Tempo até a primeira resposta</p>
          <p className="text-2xl font-bold" data-testid="valor-mediana">{duracao(t.mediana_corrido_s)}</p>
          <p className="text-xs text-muted-foreground">
            Em horário útil: {duracao(t.mediana_util_s)} · {t.por_agente} pela Julia · {t.por_humano} por uma pessoa
          </p>
        </div>
      </div>
      <div className={CARD} data-testid="valor-nao-realizadas">
        <p className="text-sm text-muted-foreground">Visitas não realizadas ({r.nao_realizadas.total})</p>
        {r.nao_realizadas.total === 0 ? (
          <p className="text-sm">Nenhuma visita não realizada.</p>
        ) : (
          <ul className="mt-1 grid gap-1 text-sm sm:grid-cols-2">
            {MOTIVOS_NAO_REALIZADA.map((m) => (
              <li key={m} data-testid={`motivo-${m}`}>{ROTULO_MOTIVO[m]}: {r.nao_realizadas.por_motivo[m] ?? 0}</li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

/** Painel › "Valor do Assistente": the value metric of migration 423 for a rolling period. */
export function ValorAssistente({ dias: diasProp, onDias }: { dias?: number; onDias?: (d: number) => void } = {}) {
  const [diasLocal, setDiasLocal] = useState<number>(30);
  const dias = diasProp ?? diasLocal;
  const setDias = onDias ?? setDiasLocal;
  const q = useAssistantValor(dias);
  const proibido = (q.error as { status?: number } | null)?.status === 403;
  return (
    <section aria-labelledby="painel-valor" className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="painel-valor" className="text-lg font-semibold">Valor do Assistente</h2>
        <div className="flex items-center gap-3">
          {q.isRefreshing && (
            <span className="flex items-center gap-1 text-xs text-muted-foreground" data-testid="valor-refreshing">
              <Loader2 className="h-3 w-3 animate-spin" /> Atualizando…
            </span>
          )}
          <select aria-label="Período" value={dias} onChange={(e) => setDias(Number(e.target.value))}
            className="h-9 rounded-md border bg-background px-2 text-sm">
            {PERIODOS.map((p) => <option key={p.dias} value={p.dias}>{p.rotulo}</option>)}
          </select>
        </div>
      </div>
      {q.showSkeleton && <div className="h-40 animate-pulse rounded-lg bg-muted" data-testid="valor-skeleton" />}
      {q.isError && !q.data && (proibido ? (
        <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground" data-testid="valor-proibido">
          Estes números são visíveis apenas para administradores da organização.
        </p>
      ) : (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-destructive/40 p-4 text-sm text-destructive" data-testid="valor-erro">
          <AlertCircle className="h-4 w-4" /> {mensagemErroServidor(q.error, "Não foi possível carregar o valor do Assistente.")}
        </div>
      ))}
      {q.data && <Numeros v={q.data} />}
    </section>
  );
}
