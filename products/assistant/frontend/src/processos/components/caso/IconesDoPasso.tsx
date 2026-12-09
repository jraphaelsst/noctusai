/**
 * The two small icons of a sale's "Detalhes": the calendar beside "Próxima data" and the pencil beside "Próximo passo". Both use the existing
 * command `proxima_acao_definida` (REV6 § 5): the date and the free wording change independently and only for THIS sale. The standard steps
 * (`passos_possiveis`) stay the same for everyone, are never hidden or unlocked by this, and a standard step of the stage takes the wording back.
 */
import { useId, useState, type ReactNode } from "react";
import { CalendarDays, Pencil } from "lucide-react";
import { toast } from "sonner";

import { falhaDoUsuario } from "../../errors";
import { fData, hojeIso } from "../../format";
import { useComando } from "../../hooks";
import { Gaveta } from "../Gaveta";
import { Alerta, Field, INPUT, Meta, TEXTAREA, campoProps, IconeDeFato, comIcone } from "../ui";
import type { Caso } from "./modelo";

export const EVENTO_PROXIMA_ACAO = "proxima_acao_definida";
export const PASSO_MAX = 300;
const TEXTO_DA_PROPOSTA = "Prazo da proposta";      // the proposal phase asks for a text; this is the one that means "no wording of mine"

/** What the command carries: the date and the wording, each resent unchanged when the other is the one being edited. */
export function corpoDaProximaAcao(caso: Caso, responsavelId: string | null | undefined, prazo: string | null, texto: string): Record<string, unknown> {
  if (caso.fase === "proposta") return { trilha: "proposta", prazo, responsavel_user_id: responsavelId, texto: texto || TEXTO_DA_PROPOSTA };
  return { trilha: caso.trilha ?? "proposta", prazo, ...(texto ? { texto } : {}) };
}

function useSalvar(caso: Caso, aoFeito: (m: string) => void, aoFechar: () => void) {
  const comando = useComando(caso.id);
  const [erro, setErro] = useState<string | null>(null);
  const responsavelId = caso.agora?.com_quem?.user_id;
  return {
    erro, ocupado: comando.isPending, limpar: () => setErro(null),
    salvar: (prazo: string | null, texto: string, aviso: string) => comando.mutate({ evento: EVENTO_PROXIMA_ACAO, payload: corpoDaProximaAcao(caso, responsavelId, prazo, texto) }, {
      onSuccess: () => { aoFechar(); toast.success(aviso); aoFeito(aviso); },
      onError: (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui salvar agora. Tente de novo em instantes."),
    }),
  };
}

function maisDias(n: number): string {
  const d = new Date(`${hojeIso()}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
const RAPIDOS: [string, number][] = [["Hoje", 0], ["Amanhã", 1], ["Em 3 dias", 3], ["Em 1 semana", 7], ["Em 15 dias", 15]];

function GavetaData({ caso, aoFechar, aoFeito }: { caso: Caso; aoFechar: () => void; aoFeito: (m: string) => void }) {
  const formId = `dat-${useId().replace(/:/g, "")}`;
  const atual = caso.proximaAcao?.prazo ?? caso.agora?.prazo ?? "";
  const [dia, setDia] = useState(atual);
  const s = useSalvar(caso, aoFeito, aoFechar);
  const texto = caso.proximaAcao?.livre ? caso.proximaAcao.texto : "";
  const invalido = !dia ? "Escolha até quando." : dia < hojeIso() ? "A data precisa ser hoje ou uma data futura." : null;
  return (
    <Gaveta aberta aoFechar={aoFechar} titulo="Próxima data desta venda" sujo={dia !== atual} formId={formId} principal="Salvar" ocupado={s.ocupado} bloquear={!dia || dia === atual}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); if (!invalido) s.salvar(dia, texto, "Data salva."); }}>
        {s.erro ? <Alerta>{s.erro}</Alerta> : null}
        <div role="group" aria-label="Datas rápidas" className="flex flex-wrap gap-2">
          {RAPIDOS.map(([l, n]) => (
            <button key={l} type="button" aria-pressed={dia === maisDias(n)} onClick={() => { setDia(maisDias(n)); s.limpar(); }}
              className={`min-h-[46px] rounded-[11px] border px-[18px] font-semibold transition hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55 ${dia === maisDias(n) ? "border-primary bg-primary/[0.13]" : "border-border bg-background"}`}>{l}</button>
          ))}
        </div>
        <Field id={`${formId}-d`} label="Outro dia" erro={dia ? invalido : null}>
          <input {...campoProps(`${formId}-d`, dia ? invalido : null)} type="date" min={hojeIso()} value={dia} onChange={(e) => { setDia(e.target.value); s.limpar(); }} className={INPUT} />
        </Field>
        <Meta>Muda só a data desta venda. Os passos padrão continuam os mesmos.</Meta>
      </form>
    </Gaveta>
  );
}

function GavetaProximoPasso({ caso, aoFechar, aoFeito }: { caso: Caso; aoFechar: () => void; aoFeito: (m: string) => void }) {
  const formId = `pas-${useId().replace(/:/g, "")}`;
  const inicial = caso.proximaAcao?.livre ? caso.proximaAcao.texto : "";
  const [texto, setTexto] = useState(inicial);
  const s = useSalvar(caso, aoFeito, aoFechar);
  const limpo = texto.trim();
  const prazo = caso.proximaAcao?.prazo ?? null;     // the date stays as it is, overdue or not: changing the wording never drops it (the server accepts the same date back)
  const padrao = caso.agora?.frase ?? null;
  return (
    <Gaveta aberta aoFechar={aoFechar} titulo="Próximo passo desta venda" sujo={limpo !== inicial.trim()} formId={formId} principal="Salvar" ocupado={s.ocupado} bloquear={!limpo || limpo === inicial.trim()}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); if (limpo) s.salvar(prazo, limpo, "Próximo passo salvo."); }}>
        {s.erro ? <Alerta>{s.erro}</Alerta> : null}
        <Field id={`${formId}-t`} label="O que fazer a seguir?" hint="Escreva do seu jeito. Vale só para esta venda.">
          <textarea {...campoProps(`${formId}-t`, null, "dica")} className={TEXTAREA} maxLength={PASSO_MAX} value={texto} onChange={(e) => { setTexto(e.target.value); s.limpar(); }} />
        </Field>
        <Meta>Os passos padrão da operação continuam valendo para todas as vendas. Ao concluir um deles, este texto sai e volta o padrão{padrao ? `: “${padrao}”` : ""}.</Meta>
        {inicial ? (
          <button type="button" disabled={s.ocupado} onClick={() => s.salvar(prazo, "", "Voltou ao passo padrão.")}
            className="min-h-[46px] rounded-[11px] border border-border bg-background px-[18px] font-semibold hover:brightness-95 disabled:opacity-60">Voltar ao passo padrão</button>
        ) : null}
      </form>
    </Gaveta>
  );
}

/** The two facts of "Detalhes" with their icons, or plain text when the caller may not change them. */
export function useIconesDoPasso(caso: Caso, aoFeito: (m: string) => void) {
  const [aberta, setAberta] = useState<"data" | "passo" | null>(null);
  const pode = caso.staff && !caso.fechado && !!caso.agora;
  const data = caso.proximaAcao?.prazo ?? caso.agora?.prazo ?? null;
  const livre = caso.proximaAcao?.livre ? caso.proximaAcao.texto : null;
  const passo = livre ?? "Passo padrão";          // the standard wording is the card's own sentence: not repeated beside it
  const fechar = () => setAberta(null);
  const fatos: [string, ReactNode][] = pode ? [
    ["Próxima data", data ? comIcone(fData(data), <IconeDeFato nome="Mudar a próxima data" aoClicar={() => setAberta("data")}><CalendarDays className="h-4 w-4" aria-hidden="true" /></IconeDeFato>) : comIcone("Sem data", <IconeDeFato nome="Mudar a próxima data" aoClicar={() => setAberta("data")}><CalendarDays className="h-4 w-4" aria-hidden="true" /></IconeDeFato>)],
    ["Próximo passo", comIcone(<span data-testid="passo-da-venda">{passo}</span>, <IconeDeFato nome="Escrever o próximo passo" aoClicar={() => setAberta("passo")}><Pencil className="h-4 w-4" aria-hidden="true" /></IconeDeFato>)],
  ] : [];
  const gavetas = aberta === "data" ? <GavetaData caso={caso} aoFechar={fechar} aoFeito={aoFeito} />
    : aberta === "passo" ? <GavetaProximoPasso caso={caso} aoFechar={fechar} aoFeito={aoFeito} /> : null;
  return { fatos, gavetas };
}
