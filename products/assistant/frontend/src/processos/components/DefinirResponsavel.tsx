/**
 * "Definir prazo": one question in a drawer, until when. WHO has the step is not asked: the server says it (the corretor until the
 * keys, the org's default responsible for the sale steps, the post-sale one after the invoice and on ended cases; never a name in
 * this code) and the drawer only shows it as text. The list is ordered by the deadline, so a live case without one never gets its
 * turn until someone sets it here. Quick dates are chips. The command is `proxima_acao_definida` (REV6 § 5): `{trilha, prazo}` for
 * a sale (the responsible is the organisation's and is NEVER sent), and in the proposal phase the current responsible and a text
 * are sent back with the new date because that phase asks for them.
 */
import { useId, useState } from "react";
import { toast } from "sonner";

import { falhaDoUsuario } from "../errors";
import { hojeIso } from "../format";
import { useComando } from "../hooks";
import { Gaveta } from "./Gaveta";
import { Av } from "./pv";
import { Alerta, cx } from "./ui";

/** The server's command (REV6 § 5, `domain._h_proxima_acao`). */
export const EVENTO_RESPONSAVEL = "proxima_acao_definida";

/** The date `n` days from today, as the org's calendar day (YYYY-MM-DD). */
const maisDias = (n: number): string => {
  const d = new Date(`${hojeIso()}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
};
const RAPIDOS: [string, number][] = [["Hoje", 0], ["Amanhã", 1], ["Em 3 dias", 3], ["Em 1 semana", 7], ["Em 15 dias", 15]];

export function DefinirResponsavel({ processoId, trilha, responsavelId, responsavel, prazoAtual, rotulo = "Definir prazo", onFeito, className }: {
  processoId: string;
  /** `ficha.etapa_principal.trilha` of a sale, or "proposta" in the proposal phase. */
  trilha: string;
  /** Proposal phase only: that phase asks the server for a responsible and a text, so the current one is sent back unchanged. */
  responsavelId?: string | null;
  /** Who has the step, as the server says it (shown as text, never chosen here). */
  responsavel?: string | null;
  prazoAtual?: string | null;
  rotulo?: string;
  onFeito?: (mensagem: string) => void;
  className?: string;
}) {
  const [aberta, setAberta] = useState(false);
  const [prazo, setPrazo] = useState<string>(prazoAtual ?? "");
  const [erro, setErro] = useState<string | null>(null);
  const comando = useComando(processoId);
  const formId = `resp-${useId().replace(/:/g, "")}`;
  const sujo = prazo !== (prazoAtual ?? "");

  function enviar() {
    if (!prazo) return setErro("Escolha até quando.");
    if (prazo < hojeIso()) return setErro("O prazo precisa ser hoje ou uma data futura.");
    setErro(null);
    comando.mutate({ evento: EVENTO_RESPONSAVEL, payload: trilha === "proposta" ? { trilha, prazo, responsavel_user_id: responsavelId, texto: "Prazo da proposta" } : { trilha, prazo } }, {
      onSuccess: () => { setAberta(false); const m = "Prazo salvo."; toast.success(m); onFeito?.(m); },
      onError: (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui salvar agora. Tente de novo em instantes."),
    });
  }

  return (
    <>
      <button type="button" onClick={() => setAberta(true)}
        className={cx("min-h-[46px] rounded-[11px] border border-border bg-background px-[18px] font-semibold transition hover:brightness-95 active:scale-[0.97] focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55", className)}>
        {rotulo}
      </button>
      <Gaveta aberta={aberta} aoFechar={() => { setAberta(false); setErro(null); }} titulo="Definir prazo"
        sujo={sujo} formId={formId} principal="Salvar" ocupado={comando.isPending} bloquear={!prazo}>
        <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
          {erro ? <Alerta>{erro}</Alerta> : null}
          {responsavel ? <div className="ws-person"><Av nome={responsavel} /><span>Responsável: <b>{responsavel}</b></span></div> : null}
          <div className="grid gap-[7px] font-semibold">
            <span id={`${formId}-q`}>Até quando?</span>
            <div role="group" aria-labelledby={`${formId}-q`} className="flex flex-wrap gap-2">
              {RAPIDOS.map(([l, n]) => (
                <button key={l} type="button" aria-pressed={prazo === maisDias(n)} onClick={() => setPrazo(maisDias(n))}
                  className={cx("min-h-[46px] rounded-[11px] border px-[18px] font-semibold transition hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55",
                    prazo === maisDias(n) ? "border-primary bg-primary/[0.13]" : "border-border bg-background")}>{l}</button>
              ))}
            </div>
          </div>
        </form>
      </Gaveta>
    </>
  );
}
