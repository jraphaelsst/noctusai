/**
 * `/processos/:id` -- ONE page, no tabs, in the order a person asks: (1) which property, who buys, for how much; (2) "O que fazer
 * agora" with ONE big button (the others under "Outras opções"); (3) Etapas; (4) contract versions + documents; (5) Recados;
 * (6) closed sections. Buttons, labels and what each asks for come from the server's `passos_possiveis`; the role from GET /eu.
 * A corretor reads the same page from `/status` (the didactic view the server allows him).
 */
import { useEffect, useRef, useState } from "react";
import { useLocation, useParams } from "react-router-dom";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";

import { brl, fData, fDataHora, hojeIso } from "@/processos/format";
import { useCatalogo, useFicha, useStatus, useVisto, usePapel } from "@/processos/hooks";
import type { Agora, Passo, ProcessoFicha as Ficha } from "@/processos/types";
import { Arquivos, Etapas, FinanceiroSecao, Historico, QuemAcompanha, Recados, Secao } from "@/processos/components/CasoSecoes";
import { PassoBotao } from "@/processos/components/Passos";
import { Card, Chip, Estados, ListSkeleton, Meta, PAGE, cx, useAoAbrir } from "@/processos/components/ui";

/**
 * Why a case that is no longer running ended, in words, and what the reason is called. The phase alone ("cancelado") hides it: a
 * refused proposal, one the buyer gave up, one that lost to another offer and a sale that was called off are four different things.
 * The server's own sentence (`agora.frase`) wins; the state is the fallback.
 */
const FIM_POR_ESTADO: Record<string, { frase: string; motivo: string | null }> = {
  recusada: { frase: "A proposta foi recusada.", motivo: "Motivo da recusa" },
  desistida: { frase: "O comprador desistiu da proposta.", motivo: "Motivo da desistência" },
  preterida: { frase: "Outra proposta foi aceita para este imóvel.", motivo: null },
  cancelado: { frase: "A venda foi cancelada.", motivo: "Motivo do cancelamento" },
  encerrado: { frase: "A venda foi concluída.", motivo: null },
};
export function comoTerminou(f: Pick<Ficha, "fase" | "estado" | "agora" | "cancelamento" | "desfecho">): { frase: string; rotuloMotivo: string | null; motivo: string | null } | null {
  if (f.fase !== "encerrado" && f.fase !== "cancelado") return null;
  // rev7 server: it says how the case ended; print exactly that.
  if (f.desfecho) return { frase: f.desfecho.frase, rotuloMotivo: f.desfecho.motivo_rotulo, motivo: f.desfecho.motivo };
  const dessaVez = FIM_POR_ESTADO[f.estado ?? ""] ?? FIM_POR_ESTADO[f.fase]!;
  return {
    frase: f.agora?.frase || dessaVez.frase,
    rotuloMotivo: dessaVez.motivo ?? (f.fase === "cancelado" && !f.estado ? "Motivo do cancelamento" : null),
    motivo: f.cancelamento?.motivo ?? null,
  };
}

/** A step the big button turns into "Enviar contrato" (blocked only for the missing file): it IS an action, so it may stay main. */
const PEDE_ARQUIVO = (p: Passo) => !!p.bloqueado && (p.comando === "minuta_enviada_para_aprovacao" || p.comando === "minuta_aprovada");

/**
 * The main button is the server's `principal` step (at most one; else the first that is not dangerous). If that one is blocked, the first step that is NOT blocked
 * takes the big button and `faltando` says what the blocked one is waiting for (never a card with no action and no reason).
 * A blocked contract step stays main only when the missing thing is its file: its button then reads "Enviar contrato".
 */
function separar(passos: Passo[]): { principal: Passo | null; outros: Passo[]; faltando: string | null } {
  const sugerido = passos.find((p) => p.tipo === "principal") ?? passos.find((p) => p.tipo !== "perigo") ?? passos[0] ?? null;
  let principal = sugerido;
  let faltando: string | null = null;
  if (sugerido?.bloqueado && !PEDE_ARQUIVO(sugerido)) {
    faltando = `${sugerido.rotulo}: ${sugerido.bloqueado}`;
    principal = passos.find((p) => !p.bloqueado && p.tipo !== "perigo") ?? passos.find((p) => !p.bloqueado) ?? null;
  }
  return { principal, outros: passos.filter((p) => p !== principal), faltando };
}

function CartaoAgora({ agora, principal, outros, faltando, processoId, catalogo, composicaoInicial, fechado, aviso, onFeito, valorTabela }: {
  agora: Agora | null | undefined;
  faltando?: string | null;
  principal: Passo | null;
  outros: Passo[];
  processoId: string;
  catalogo?: ReturnType<typeof useCatalogo>["data"];
  composicaoInicial: Parameters<typeof PassoBotao>[0]["composicaoInicial"];
  fechado: string | null;
  /** What just happened (from ANY button on the page, also those inside "Etapas"); kept by the page, which never unmounts. */
  aviso?: string | null;
  onFeito: (mensagem: string) => void;
  valorTabela?: number | null;
}) {
  const atrasado = !!agora?.prazo && agora.prazo < hojeIso();
  return (
    <section aria-labelledby="agora-h" className="space-y-4 rounded-xl border-4 border-primary bg-card p-5" data-testid="agora">
      <h2 id="agora-h" className="text-2xl font-bold">O que fazer agora</h2>
      {aviso ? <p role="status" className="rounded-lg border-2 border-green-700/50 bg-green-600/10 p-3 font-medium">{aviso}{fechado ? "" : " O que vem agora está logo abaixo."}</p> : null}
      <p className="text-xl font-semibold">{fechado ?? agora?.frase ?? "Nada para fazer por enquanto."}</p>
      {agora && !fechado ? (
        <p>
          {agora.com_quem ? <><strong>Com:</strong> {agora.com_quem.nome}. </> : null}
          {agora.prazo ? <>{atrasado ? <Chip tone="err">Atrasado</Chip> : null} <strong>Prazo:</strong> {fData(agora.prazo)}.</> : null}
        </p>
      ) : null}
      {faltando && !fechado ? <p className="rounded-lg border-2 border-foreground/30 p-3 text-lg"><strong>Ainda não dá para continuar:</strong> {faltando}</p> : null}
      {principal ? <PassoBotao key={principal.comando} passo={principal} processoId={processoId} prefixo="agora" destaque catalogo={catalogo} composicaoInicial={composicaoInicial} valorTabela={valorTabela} onFeito={onFeito} /> : null}
      {outros.length ? (
        <details className="rounded-lg border-2 border-foreground/30 p-4">
          <summary className="min-h-12 cursor-pointer text-lg font-semibold py-2.5">Outras opções</summary>
          <div className="mt-3 space-y-5">
            {outros.map((p) => <PassoBotao key={p.comando + (p.trilha ?? "")} passo={p} processoId={processoId} prefixo={`o-${p.comando}`} catalogo={catalogo} composicaoInicial={composicaoInicial} valorTabela={valorTabela} onFeito={onFeito} />)}
          </div>
        </details>
      ) : null}
    </section>
  );
}

function useMarcarVisto(id: string, naoVistos: number | undefined) {
  const visto = useVisto(id);
  const feito = useRef<string | null>(null);
  useEffect(() => {
    if (naoVistos && feito.current !== id) {
      feito.current = id;
      visto.mutate();
    }
    // `visto` is a stable mutation handle; the reading cursor moves once per opened case.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, naoVistos]);
}

export default function ProcessoFicha() {
  const { id = "" } = useParams();
  const papel = usePapel();
  const corretor = papel === "corretor";
  const dono = papel === "dono";
  const ficha = useFicha(id, !!papel && !corretor);
  const status = useStatus(id, corretor);
  const catalogo = useCatalogo();
  // What just happened, from ANY button of the page (also those inside "Etapas", which can leave the list once they go through).
  const [aviso, setAviso] = useState<string | null>((useLocation().state as { mensagem?: string } | null)?.mensagem ?? null);
  const titulo = (corretor ? status.data?.imovel.titulo : ficha.data?.imovel.titulo) ?? "";
  useAoAbrir(titulo || "Processo");
  useBreadcrumbTrail([{ label: "Processos", href: "/processos" }, { label: titulo || "Processo" }]);
  useMarcarVisto(id, (corretor ? status.data?.nao_vistos : ficha.data?.nao_vistos));

  if (!papel) {
    // GET /eu pending (a skeleton, never a guessed role) or failed (the shell's page-level error is the query's; show the same states).
    return <div className={PAGE}><ListSkeleton rows={3} /></div>;
  }

  if (corretor) {
    return (
      <div className={PAGE}>
        <Estados q={status} skeletonRows={3} vazio={null}>
          {(s) => {
            const { principal, outros, faltando } = separar(s.passos_possiveis ?? []);
            return (
              <>
                <header className="space-y-1">
                  <h1 className="text-3xl font-bold">{s.imovel.titulo}</h1>
                  <p>{s.etapa_didatica.rotulo}</p>
                </header>
                <CartaoAgora agora={s.agora} principal={principal} outros={outros} faltando={faltando} processoId={id} catalogo={catalogo.data} composicaoInicial={null} fechado={null} aviso={aviso} onFeito={setAviso} />
                <section aria-labelledby="etapas-h" className="space-y-3">
                  <h2 id="etapas-h" className="text-2xl font-bold">Etapas</h2>
                  <ol className="space-y-2">
                    {s.passos.map((p) => (
                      <li key={p.trilha} className="rounded-xl border-2 border-foreground/30 bg-card p-4">
                        <strong>{p.rotulo_leigo}</strong>: {p.estado === "concluida" ? "feita" : p.estado === "em_andamento" ? "agora" : "depois"}
                        {p.explicacao ? <Meta>{p.explicacao}</Meta> : null}
                      </li>
                    ))}
                  </ol>
                </section>
                <Recados processoId={id} staff={false} />
                <Secao titulo="O que já aconteceu">
                  <ol className="space-y-2">
                    {s.linha_do_tempo.map((l) => <li key={l.seq} className="rounded-lg border border-border p-3"><Meta>{fDataHora(l.quando)} · {l.quem.nome}</Meta><p>{l.texto_publico}</p></li>)}
                  </ol>
                </Secao>
              </>
            );
          }}
        </Estados>
      </div>
    );
  }

  return (
    <div className={PAGE} aria-busy={ficha.isRefreshing || undefined}>
      <Estados q={ficha} skeletonRows={3} vazio={null}>
        {(f) => {
          const passos = f.passos_possiveis ?? [];
          const { principal, outros, faltando } = separar(passos);
          const naEtapa = new Set((f.regua ?? []).map((e) => e.trilha));
          const deEtapa = outros.filter((p) => p.trilha && naEtapa.has(p.trilha));
          const soltos = outros.filter((p) => !(p.trilha && naEtapa.has(p.trilha)));
          const fim = comoTerminou(f);
          const encerrado = fim?.frase ?? null;
          const etapaAtual = f.regua?.find((e) => e.estado === "em_andamento")?.trilha ?? null;
          const composicaoInicial = f.proposta?.ultima?.composicao ?? null;
          return (
            <>
              <header className="space-y-2">
                <h1 className="text-3xl font-bold">{f.imovel.titulo}</h1>
                <p><strong>Comprador:</strong> {f.comprador.nome}</p>
                <p><strong>Valor da proposta:</strong> {brl(f.valor_proposto_centavos)}{f.modalidade ? ` · ${f.modalidade === "financiado" ? "financiamento" : "à vista"}` : ""}</p>
                <p><strong>Corretor:</strong> {f.corretor.nome}</p>
                {fim?.rotuloMotivo && fim.motivo ? <Card as="div"><p><strong>{fim.rotuloMotivo}:</strong> {fim.motivo}</p></Card> : null}
              </header>

              <CartaoAgora agora={f.agora} principal={principal} outros={soltos} faltando={faltando} processoId={id} catalogo={catalogo.data}
                composicaoInicial={composicaoInicial} fechado={encerrado} aviso={aviso} onFeito={setAviso} valorTabela={f.imovel.valor_tabela_centavos} />

              <Etapas ficha={f} processoId={id} passos={deEtapa} catalogo={catalogo.data} composicaoInicial={composicaoInicial} onFeito={setAviso} />

              <section aria-labelledby="arq-h" className="space-y-3">
                <h2 id="arq-h" className="text-2xl font-bold">{f.regua?.some((e) => e.trilha === "contrato") ? "Contrato e documentos" : "Documentos"}</h2>
                <Arquivos processoId={id} etapaAtual={etapaAtual} comContrato={!!f.regua?.some((e) => e.trilha === "contrato")} onFeito={setAviso} />
              </section>

              <Recados processoId={id} staff />

              <div className={cx("space-y-3")}>
                <Secao titulo="Quem acompanha"><QuemAcompanha processoId={id} /></Secao>
                <Secao titulo="Histórico"><Historico processoId={id} /></Secao>
                {dono ? <FinanceiroSecao processoId={id} base={f.valor_proposto_centavos} /> : null}
              </div>
            </>
          );
        }}
      </Estados>
    </div>
  );
}
