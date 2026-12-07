/**
 * `/processos` -- the home of the module. A title, ONE big "Nova proposta", ONE search box, three filters, and a card per case:
 * the property, "Agora: <what we are waiting for>", "Com: <who>", the deadline in words (red + the word "atrasado" only if late).
 * Opening a case is one click; the card itself is the link. Everything shown comes from the server (`agora`, `com_quem`, `prazo`).
 */
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronRight, Plus, Search } from "lucide-react";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";

import { fData, plural } from "@/processos/format";
import { useEu, useLista } from "@/processos/hooks";
import type { FiltroLista, ProcessoItem } from "@/processos/types";
import { Chip, Estados, INPUT, PAGE, Pill, Vazio, cx, useAoAbrir } from "@/processos/components/ui";

const FILTROS: { chave: FiltroLista; rotulo: string }[] = [
  { chave: "comigo", rotulo: "Para eu fazer" },
  // "todos" is the wire value: the server lists the cases still running and hides the closed ones, so the button says exactly that.
  { chave: "todos", rotulo: "Em andamento" },
  { chave: "encerrados", rotulo: "Encerrados" },
];
const PASSO = 30;

function useDebounced<T>(value: T, ms = 300): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

/** The deadline in words. */
function prazoEmPalavras(prazo: string | null | undefined, situacao?: string): string {
  if (!prazo) return "sem prazo marcado";
  if (situacao === "atrasado") return `o prazo era ${fData(prazo)}`;
  if (situacao === "vence_hoje") return "vence hoje";
  return `até ${fData(prazo)}`;
}

function Cartao({ item }: { item: ProcessoItem }) {
  const completa = item.visao === "completa" ? item : null;
  const agora = item.agora ?? null;
  const frase = agora?.frase ?? (completa ? completa.etapa_principal.rotulo : item.visao === "status" ? item.etapa_didatica.rotulo : "");
  const atrasado = completa?.prazo_situacao === "atrasado";
  const n = item.nao_vistos;
  return (
    <li>
      <Link
        to={`/processos/${item.processo_id}`}
        className={cx(
          "flex min-h-16 items-start gap-3 rounded-xl border-2 bg-card p-5 hover:bg-accent focus-visible:outline-hidden focus-visible:ring-4 focus-visible:ring-ring",
          atrasado ? "border-destructive" : "border-foreground/30",
        )}
      >
        <span className="min-w-0 flex-1 space-y-1.5">
          <span className="block text-xl font-bold">{item.imovel.titulo}</span>
          {completa ? <span className="block text-base text-foreground/80">Comprador: {completa.comprador_nome}</span> : null}
          <span className="block"><strong>Agora:</strong> {frase}</span>
          {agora?.com_quem ? <span className="block"><strong>Com:</strong> {agora.com_quem.nome}</span> : null}
          {agora ? (
            <span className={cx("block", atrasado && "font-semibold")}>
              {atrasado ? <Chip tone="err">Atrasado</Chip> : null} {prazoEmPalavras(agora.prazo, completa?.prazo_situacao)}
            </span>
          ) : null}
          {n ? <span className="block"><Chip tone="info">{plural(n, "novidade", "novidades")}</Chip></span> : null}
        </span>
        <ChevronRight className="mt-1 h-6 w-6 shrink-0" aria-hidden="true" />
      </Link>
    </li>
  );
}

export default function ProcessosLista() {
  useAoAbrir("Processos");
  useBreadcrumbTrail([{ label: "Processos" }]);
  const eu = useEu();
  const staff = !!eu.data && eu.data.papel !== "corretor";
  // "Para eu fazer" is a staff filter (the server refuses it to a corretor): he starts on "Todos" and does not see that button.
  const [escolhido, setFiltro] = useState<FiltroLista | null>(null);
  const filtro: FiltroLista = escolhido ?? (staff ? "comigo" : "todos");
  const filtros = staff ? FILTROS : FILTROS.filter((f) => f.chave !== "comigo");
  const [busca, setBusca] = useState("");
  const [limite, setLimite] = useState(PASSO);
  const q = useDebounced(busca);
  const lista = useLista({ filtro, q, limite }, !!eu.data || eu.isError); // the filter depends on who is asking

  return (
    <div className={PAGE} aria-busy={lista.isRefreshing || undefined}>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-bold">Processos</h1>
        <Link
          to="/processos/novo"
          className="inline-flex min-h-14 items-center gap-2 rounded-lg bg-primary px-6 text-xl font-bold text-primary-foreground hover:bg-primary/90 focus-visible:outline-hidden focus-visible:ring-4 focus-visible:ring-ring focus-visible:ring-offset-2"
        >
          <Plus className="h-6 w-6" aria-hidden="true" />
          Nova proposta
        </Link>
      </div>

      <div>
        <label htmlFor="proc-busca" className="mb-1.5 block text-lg font-semibold">Procurar um processo</label>
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-3.5 h-5 w-5" aria-hidden="true" />
          <input id="proc-busca" type="search" value={busca} onChange={(e) => { setBusca(e.target.value); setLimite(PASSO); }} className={cx(INPUT, "pl-11")}
            placeholder="Nome do imóvel, código ou comprador" autoComplete="off" />
        </div>
      </div>

      <div role="group" aria-label="Quais processos mostrar" className="flex flex-wrap gap-3">
        {filtros.map((f) => <Pill key={f.chave} pressed={filtro === f.chave} onClick={() => { setFiltro(f.chave); setLimite(PASSO); }}>{f.rotulo}</Pill>)}
      </div>

      <Estados
        q={lista}
        isEmpty={(d) => d.data.length === 0}
        vazio={
          <Vazio>
            {q
              ? `Nenhum processo encontrado para “${q}”. Confira o que digitou ou escolha “Em andamento” ou “Encerrados”.`
              : filtro === "comigo"
                ? "Nada para você fazer agora. Escolha “Em andamento” para ver todos os processos que estão rodando."
                : filtro === "encerrados"
                  ? "Nenhum processo encerrado ainda."
                  : "Ainda não há processos. Toque em “Nova proposta” para começar."}
          </Vazio>
        }
      >
        {(d) => (
          <>
            <ul className="space-y-3" data-testid="lista-processos">
              {d.data.map((p) => <Cartao key={p.processo_id} item={p} />)}
            </ul>
            {d.total > d.data.length ? (
              <button type="button" onClick={() => setLimite((l) => l + PASSO)}
                className="min-h-12 w-full rounded-lg border-2 border-foreground/40 px-5 text-lg font-medium hover:bg-accent focus-visible:outline-hidden focus-visible:ring-4 focus-visible:ring-ring">
                Mostrar mais processos
              </button>
            ) : null}
          </>
        )}
      </Estados>
    </div>
  );
}
