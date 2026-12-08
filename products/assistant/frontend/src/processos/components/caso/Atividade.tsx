/**
 * "Atividade": two boxes side by side. "Recados": the notes people left (who, when, what) and a one-line composer under them.
 * "Histórico": what happened to the case, newest first. A note is drawn the instant it is sent (see `useComentar`).
 */
import { useState } from "react";

import { falhaDoUsuario } from "../../errors";
import { useComentar, useComentarios, useEu, useHistorico } from "../../hooks";
import type { LinhaTempoPublica } from "../../types";
import { Av } from "../pv";
import { Alerta, Btn, Estados, ListSkeleton, cx } from "../ui";

const dia = (iso: string) => { const d = new Date(iso); return Number.isNaN(d.getTime()) ? "—" : new Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo", day: "2-digit", month: "2-digit" }).format(d); };
const Caixa = ({ children, className, ...rest }: React.HTMLAttributes<HTMLElement>) => <section className={cx("ws-shadow rounded-2xl border border-border p-5 max-[600px]:p-4", className)} {...rest}>{children}</section>;

export function Atividade({ processoId, staff, linhaPublica }: { processoId: string; staff: boolean; linhaPublica: LinhaTempoPublica[] }) {
  const comentarios = useComentarios(processoId);
  const historico = useHistorico(processoId, staff);
  const eu = useEu();
  const [limite, setLimite] = useState(20);
  const [texto, setTexto] = useState("");
  const [vis, setVis] = useState<"equipe" | "status">("equipe");
  const [erro, setErro] = useState<string | null>(null);
  const [ok, setOk] = useState(false);
  const { comentar, isPending } = useComentar(processoId, { nome: eu.data?.nome ?? "Você", papel: eu.data?.papel ?? "corretor" });
  const id = "recado-texto";

  const recados = [...(comentarios.data ?? [])].sort((a, b) => (a.em < b.em ? -1 : 1));
  const feitos = staff
    ? (historico.data ?? []).map((h) => ({ chave: `h-${h.seq}`, quando: h.quando, quem: "sistema" in h.ator ? "Sistema" : h.ator.nome, texto: h.titulo, extra: h.motivo ? `Motivo: ${h.motivo}` : null }))
    : linhaPublica.map((l) => ({ chave: `h-${l.seq}`, quando: l.quando, quem: l.quem.nome, texto: l.texto_publico, extra: null as string | null }));
  const carregando = (comentarios.showSkeleton || (staff && historico.showSkeleton)) && !recados.length && !feitos.length;

  return (
    <div className="grid items-start gap-6 [grid-template-columns:minmax(0,1.7fr)_minmax(0,1fr)] max-[860px]:grid-cols-1">
      <Caixa aria-labelledby="rec-h">
        <h2 id="rec-h" className="mb-3 text-lg font-semibold">Recados</h2>
        {carregando ? <ListSkeleton rows={2} /> : (
          <Estados q={comentarios} isEmpty={() => recados.length === 0} skeletonRows={2} vazio={<p className="text-sm text-muted-foreground">Nenhum recado ainda.</p>}>
            {() => (
              <ul data-testid="recados">
                {recados.map((c) => (
                  <li key={c.comentario_id} className="flex items-center gap-3 border-b border-border py-3 last:border-0">
                    <Av id={c.autor.user_id} nome={c.autor.nome} />
                    <div className="min-w-0 flex-1">
                      <b className="font-semibold">{c.autor.nome}</b> <span className="text-sm text-muted-foreground">{dia(c.em)}{staff ? ` · ${c.visibilidade === "equipe" ? "só a equipe" : "o corretor também lê"}` : ""}</span>
                      <div className="whitespace-pre-wrap [overflow-wrap:anywhere]">{c.texto}</div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Estados>
        )}
        <form
          noValidate
          aria-label="Novo recado"
          className="mt-3.5"
          onSubmit={(e) => {
            e.preventDefault();
            if (!texto.trim()) { setErro("Escreva o recado antes de enviar."); document.getElementById(id)?.focus(); return; }
            setErro(null);
            setOk(false);
            const enviado = texto.trim();
            setTexto("");
            comentar({ texto: enviado, trilha: null, visibilidade: staff ? vis : "status" }, {
              onSuccess: () => setOk(true),
              onError: (err) => { setTexto(enviado); setErro(falhaDoUsuario(err)?.mensagem ?? "Não foi possível enviar o recado."); },
            });
          }}
        >
          <div className="flex flex-wrap items-center gap-2.5">
            <input id={id} aria-label="Escreva um recado" placeholder="Escreva um recado" aria-invalid={erro ? true : undefined} aria-describedby={erro ? `${id}-erro` : undefined} maxLength={2000} value={texto}
              onChange={(e) => { setTexto(e.target.value); setErro(null); }}
              className="min-h-[46px] min-w-0 flex-[1_1_220px] rounded-[11px] border border-border bg-background px-3.5 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55" />
            <Btn type="submit" variant="primary" busy={isPending}>Enviar</Btn>
          </div>
          {erro ? <Alerta id={`${id}-erro`} className="mt-2">{erro}</Alerta> : null}
          {staff ? (
            <fieldset className="mt-2 flex flex-wrap gap-x-5">
              <legend className="sr-only">Quem pode ler</legend>
              {([["equipe", "Só a equipe"], ["status", "A equipe e o corretor"]] as const).map(([v, l]) => (
                <label key={v} className="flex min-h-11 items-center gap-2 text-[15px] text-muted-foreground">
                  <input type="radio" name="recado-vis" className="h-5 w-5" checked={vis === v} onChange={() => setVis(v)} />{l}
                </label>
              ))}
            </fieldset>
          ) : null}
          {ok ? <p role="status" className="mt-1 text-sm font-medium text-muted-foreground">Recado enviado.</p> : null}
        </form>
      </Caixa>

      <Caixa aria-labelledby="his-h">
        <h2 id="his-h" className="mb-3 text-lg font-semibold">Histórico</h2>
        {feitos.length === 0 ? <p className="text-sm text-muted-foreground">Nada por aqui ainda.</p> : (
          <ol data-testid="historico">
            {feitos.slice(0, limite).map((i) => (
              <li key={i.chave} className="border-b border-border py-3 last:border-0">
                <b className="block font-semibold">{i.texto}</b>
                <div className="text-sm text-muted-foreground">{dia(i.quando)}, {i.quem}</div>
                {i.extra ? <div>{i.extra}</div> : null}
              </li>
            ))}
          </ol>
        )}
        {feitos.length > limite ? (
          <button type="button" onClick={() => setLimite((l) => l + 30)} className="ws-link min-h-11 font-semibold underline">Mostrar mais ({feitos.length - limite})</button>
        ) : null}
      </Caixa>
    </div>
  );
}
