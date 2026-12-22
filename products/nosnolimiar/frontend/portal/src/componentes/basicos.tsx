import { useEffect, useId, useRef, type InputHTMLAttributes, type ReactNode } from "react";
import { CircleAlert } from "lucide-react";
import { Skeleton } from "@noctusai/lib/design-system/ui/Skeleton";
import { mensagemDeErro } from "../infra/api";
import { APP, geral } from "../textos/pendentes";
import { CONTATO, SEGURANCA } from "../textos/oficiais";

/** Sets a FIXED page title. Never pass a name, a date or anything she wrote. */
export function useTituloDaPagina(nome: string): void {
  useEffect(() => {
    document.title = `${nome} · ${APP}`;
  }, [nome]);
}

export function Marca({ grande = false }: { grande?: boolean }) {
  return <span className={grande ? "marca marca--grande" : "marca"}>{APP}</span>;
}

/** Official urgency paragraph. On every screen, no exception. */
export function Seguranca() {
  return (
    <section className="seguranca" aria-label={geral.textoDeSeguranca}>
      <p>
        {SEGURANCA.antes}
        <a href="tel:192">192</a>
        {SEGURANCA.meio}
        <a href="tel:188">188</a>
        {SEGURANCA.depois}
      </p>
    </section>
  );
}

export function Carregando({ linhas = 3 }: { linhas?: number }) {
  return (
    <div className="pilha" role="status" aria-label={geral.carregando}>
      {Array.from({ length: linhas }, (_, i) => (
        <Skeleton key={i} className="esqueleto" />
      ))}
    </div>
  );
}

export function Atualizando({ ativo }: { ativo: boolean }) {
  return <span className="so-leitor" role="status">{ativo ? geral.atualizando : ""}</span>;
}

/** A load that failed: what happened and a way to try again. Goes BEFORE any "empty" text. */
export function Falha({ erro, aoTentar, tentando }: { erro: unknown; aoTentar: () => void; tentando?: boolean }) {
  return (
    <div className="alerta" role="alert">
      <CircleAlert aria-hidden="true" />
      <div className="pilha pilha--curta">
        <p><strong>{geral.falhaCarregar}</strong> {mensagemDeErro(erro)}</p>
        <button type="button" className="botao botao--contorno botao--menor" onClick={aoTentar} disabled={tentando}>
          {tentando ? geral.tentando : geral.tentarDeNovo}
        </button>
      </div>
    </div>
  );
}

/** An action that was refused. Takes focus so a screen reader and a small screen both land on it. */
export function Recusa({ children, id }: { children: ReactNode; id?: string }) {
  const caixa = useRef<HTMLDivElement>(null);
  useEffect(() => {
    caixa.current?.scrollIntoView?.({ block: "nearest" });
  }, [children]);
  return (
    <div ref={caixa} id={id} className="alerta" role="alert">
      <CircleAlert aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}

export function RecusaDe({ erro }: { erro: unknown }) {
  return erro ? <Recusa>{mensagemDeErro(erro)}</Recusa> : null;
}

interface CampoProps extends InputHTMLAttributes<HTMLInputElement> {
  rotulo: string;
  ajuda?: string;
  erro?: string;
}

export function Campo({ rotulo, ajuda, erro, registro, ...resto }: CampoProps & { registro?: object }) {
  const id = useId();
  const descricao = [ajuda && `${id}-ajuda`, erro && `${id}-erro`].filter(Boolean).join(" ") || undefined;
  return (
    <div className="campo">
      <label htmlFor={id}>{rotulo}</label>
      <input id={id} aria-invalid={erro ? true : undefined} aria-describedby={descricao} {...resto} {...registro} />
      {ajuda && <p id={`${id}-ajuda`} className="ajuda">{ajuda}</p>}
      {erro && <p id={`${id}-erro`} className="erro" role="alert">{erro}</p>}
    </div>
  );
}

export function linkWhatsApp(mensagem?: string): string {
  return `https://wa.me/${CONTATO.codigo}${mensagem ? `?text=${encodeURIComponent(mensagem)}` : ""}`;
}

export function FalarComMonica() {
  return (
    <a className="botao botao--contorno" href={linkWhatsApp()} target="_blank" rel="noopener noreferrer">
      {geral.falarComMonica}
    </a>
  );
}

/** Page heading that takes focus when the screen changes, so nobody is left at the old place. */
export function Titulo({ children, focar = false }: { children: ReactNode; focar?: boolean }) {
  const titulo = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (focar) titulo.current?.focus();
  }, [focar]);
  return <h1 ref={titulo} tabIndex={-1} className="titulo">{children}</h1>;
}
