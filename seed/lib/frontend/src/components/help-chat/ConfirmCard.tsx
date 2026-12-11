/**
 * `<ConfirmCard/>` — the server-drawn confirmation card of an agent turn
 * (`projects/bia-v0/CONTRACT.md` §6.2). The model proposes; the SERVER builds
 * this card; the person decides.
 *
 * What it will and will not do:
 *   - Everything on it is rendered from the frame as received: title, fields,
 *     the full text that will be recorded (plain text — no markdown, no links)
 *     and the expiry. There is no input anywhere: the frozen payload cannot be
 *     edited here, and the `payload_sha256` goes back to the server untouched.
 *   - Two decisions only (approve / refuse), plus "try again" when the server
 *     said the write failed. A double tap is one request (the buttons go off).
 *   - A refusal is never silent: every server refusal shows its pt-BR text in an
 *     alert; a stale / already-decided / changed card stops offering buttons
 *     because no click can make it succeed.
 */
import * as React from "react";

import { cn } from "../../utils";
import { HelpChatTransportError } from "./transport";
import type { AgentCard, CardDecisao, CardResultado } from "./transport";

export interface ConfirmCardProps {
  card: AgentCard;
  /** Missing = this surface cannot decide (the card is shown read-only, saying so). */
  onDecidir?: (card: AgentCard, decisao: CardDecisao) => Promise<CardResultado>;
  /** pt-BR text per error `code` (falls back to the error's own message). */
  errorMessages?: Record<string, string>;
  className?: string;
}

type Fase = "pendente" | "enviando" | "gravada" | "recusada" | "falhou";

/** Codes after which no click on THIS card can succeed. */
const CODIGOS_TERMINAIS = new Set(["confirmacao_expirada", "confirmacao_ja_decidida", "hash_divergente", "confirmacao_nao_encontrada"]);

const TEXTO_VENCIDO = "Esse pedido venceu. Peça de novo.";

function venceu(expiraEm: string, agora: number): boolean {
  const t = Date.parse(expiraEm);
  return Number.isFinite(t) && t <= agora;
}

export function ConfirmCard({ card, onDecidir, errorMessages, className }: ConfirmCardProps) {
  const titleId = React.useId();
  const [fase, setFase] = React.useState<Fase>("pendente");
  const [mensagem, setMensagem] = React.useState<string | null>(null);
  const [erro, setErro] = React.useState<string | null>(null);
  const [encerrado, setEncerrado] = React.useState(false);
  const [agora, setAgora] = React.useState(() => Date.now());
  const inFlight = React.useRef(false);

  // Flip to "venceu" the moment the 15 minutes run out, without a reload.
  React.useEffect(() => {
    const alvo = Date.parse(card.expira_em);
    if (!Number.isFinite(alvo)) return;
    const restante = alvo - Date.now();
    if (restante <= 0) {
      setAgora(Date.now());
      return;
    }
    const t = setTimeout(() => setAgora(Date.now()), Math.min(restante + 50, 2 ** 31 - 1));
    return () => clearTimeout(t);
  }, [card.expira_em]);

  const expirado = venceu(card.expira_em, agora);
  const decidido = fase === "gravada" || fase === "recusada";
  const podeDecidir = !!onDecidir && !decidido && !expirado && !encerrado;

  const decidir = async (decisao: CardDecisao) => {
    if (!onDecidir || inFlight.current) return;
    inFlight.current = true;
    setErro(null);
    setFase("enviando");
    try {
      const r = await onDecidir(card, decisao);
      setFase(r.estado);
      setMensagem(r.mensagem ?? null);
    } catch (err: any) {
      const code = err instanceof HelpChatTransportError ? err.code : undefined;
      setFase(fase === "falhou" || decisao === "reexecutar" ? "falhou" : "pendente");
      setErro((code && errorMessages?.[code]) || err?.message || "Não foi possível concluir. Tente de novo.");
      if (code && CODIGOS_TERMINAIS.has(code)) setEncerrado(true);
    } finally {
      inFlight.current = false;
    }
  };

  const enviando = fase === "enviando";

  return (
    <section
      aria-labelledby={titleId}
      className={cn("mt-2 w-full max-w-[85%] space-y-2 rounded-lg border border-border bg-background p-3 text-sm", className)}
    >
      <h3 id={titleId} className="text-sm font-semibold">
        {card.titulo}
      </h3>

      {card.campos && card.campos.length > 0 && (
        <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
          {card.campos.map((c) => (
            <React.Fragment key={c.rotulo}>
              <dt className="text-muted-foreground">{c.rotulo}</dt>
              <dd className="text-foreground">{c.valor}</dd>
            </React.Fragment>
          ))}
        </dl>
      )}

      <div>
        <p className="text-xs text-muted-foreground">Texto do seu pedido</p>
        {/* Plain text on purpose: what is shown is exactly what will be recorded. */}
        <blockquote className="mt-1 whitespace-pre-wrap rounded-md border-l-2 border-border bg-muted px-3 py-2 text-sm text-foreground">
          {card.texto_integral}
        </blockquote>
      </div>

      {fase === "gravada" && (
        <p role="status" className="text-sm font-medium text-foreground">
          {mensagem ?? "Pronto, registrado."}
        </p>
      )}
      {fase === "recusada" && (
        <p role="status" className="text-sm text-muted-foreground">
          {mensagem ?? "Pedido recusado. Nada foi registrado."}
        </p>
      )}
      {fase === "falhou" && !erro && (
        <p role="alert" className="text-sm text-destructive">
          {mensagem ?? "Não consegui registrar agora."}
        </p>
      )}
      {expirado && !decidido && (
        <p role="status" className="text-sm text-muted-foreground">
          {errorMessages?.confirmacao_expirada ?? TEXTO_VENCIDO}
        </p>
      )}
      {erro && (
        <p role="alert" className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive">
          {erro}
        </p>
      )}
      {!onDecidir && !decidido && (
        <p className="text-xs text-muted-foreground">Este pedido não pode ser respondido aqui.</p>
      )}

      {podeDecidir && fase !== "falhou" && (
        <div className="flex items-center justify-end gap-2">
          <button
            type="button"
            disabled={enviando}
            onClick={() => void decidir("recusar")}
            className="rounded-md px-3 py-2 text-sm text-muted-foreground hover:bg-accent hover:text-accent-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
          >
            Recusar
          </button>
          <button
            type="button"
            disabled={enviando}
            onClick={() => void decidir("aprovar")}
            className="rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
          >
            {enviando ? "Enviando…" : "Aprovar"}
          </button>
        </div>
      )}
      {podeDecidir && fase === "falhou" && (
        <div className="flex items-center justify-end">
          <button
            type="button"
            disabled={enviando}
            onClick={() => void decidir("reexecutar")}
            className="rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
          >
            Tentar de novo
          </button>
        </div>
      )}
    </section>
  );
}
