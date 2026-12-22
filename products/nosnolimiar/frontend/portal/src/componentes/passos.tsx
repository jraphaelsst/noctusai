import { useId, type ReactNode } from "react";
import type { Levar, RegistroInput } from "../dados/tipos";
import { DESPERTOU, EMOCOES, LEVAR, PASSOS, PERGUNTAS } from "../textos/oficiais";
import { escrita as t, leitura, passo7 } from "../textos/pendentes";

/** What the seven steps edit. Texts are never `null` here: an empty field is an empty string. */
export type Valores = Required<Omit<RegistroInput, "question_id" | "bring">> & { question_id: string | null; bring: Levar | null };

export const LIMITES = { happened: 1500, mind: 1500, did: 1500, extra: 1500, answer: 2000 } as const;
type CampoTexto = keyof typeof LIMITES;

interface PassoProps {
  valores: Valores;
  mudar: (campos: RegistroInput) => void;
  erro?: string;
}

function AreaDeTexto({ campo, rotulo, valores, mudar, erro, exemplo, placeholder }: PassoProps & { campo: CampoTexto; rotulo: string; exemplo?: string; placeholder?: string }) {
  const id = useId();
  const texto = valores[campo];
  const restam = LIMITES[campo] - texto.length;
  const perto = restam <= 150;
  const descricao = [exemplo && `${id}-exemplo`, perto && `${id}-limite`, erro && `${id}-erro`].filter(Boolean).join(" ") || undefined;
  return (
    <div className="campo">
      {exemplo && (
        <figure className="exemplo" id={`${id}-exemplo`}>
          <figcaption>{t.exemplo}</figcaption>
          <p>{exemplo}</p>
        </figure>
      )}
      <label htmlFor={id}>{rotulo}</label>
      <textarea
        id={id}
        rows={7}
        maxLength={LIMITES[campo]}
        value={texto}
        placeholder={placeholder}
        aria-invalid={erro ? true : undefined}
        aria-describedby={descricao}
        autoComplete="off"
        onChange={(e) => mudar({ [campo]: e.target.value })}
      />
      {perto && <p id={`${id}-limite`} className="ajuda" role="status">{t.limite(restam)}</p>}
      {erro && <p id={`${id}-erro`} className="erro" role="alert">{erro}</p>}
    </div>
  );
}

function Opcoes({ legenda, children, erro, compactas }: { legenda: string; children: ReactNode; erro?: string; compactas?: boolean }) {
  const id = useId();
  return (
    <fieldset className="opcoes" aria-describedby={erro ? id : undefined}>
      <legend className="so-leitor">{legenda}</legend>
      <div className={compactas ? "opcoes__lista opcoes__lista--compacta" : "opcoes__lista"}>{children}</div>
      {erro && <p id={id} className="erro" role="alert">{erro}</p>}
    </fieldset>
  );
}

function Opcao({ tipo, nome, marcada, aoMudar, children }: { tipo: "radio" | "checkbox"; nome: string; marcada: boolean; aoMudar: () => void; children: string }) {
  return (
    <label className="opcao">
      <input type={tipo} name={nome} checked={marcada} onChange={aoMudar} />
      <span>{children}</span>
    </label>
  );
}

const alternar = (lista: string[], id: string) => (lista.includes(id) ? lista.filter((x) => x !== id) : [...lista, id]);

export const NUMERO_DE_PASSOS = 7;

export function Passo({ numero, ...p }: PassoProps & { numero: number }) {
  const { valores, mudar, erro } = p;
  switch (numero) {
    case 1:
      return <AreaDeTexto {...p} campo="happened" rotulo={t.campo} exemplo={PASSOS[1].exemplo} />;
    case 2:
      return <AreaDeTexto {...p} campo="mind" rotulo={t.campo} exemplo={PASSOS[2].exemplo} />;
    case 3:
      return (
        <Opcoes legenda={PASSOS[3].titulo} compactas>
          {EMOCOES.map((e) => (
            <Opcao key={e.id} tipo="checkbox" nome="emocoes" marcada={valores.emotions.includes(e.id)} aoMudar={() => mudar({ emotions: alternar(valores.emotions, e.id) })}>
              {e.rotulo}
            </Opcao>
          ))}
        </Opcoes>
      );
    case 4:
      return <AreaDeTexto {...p} campo="did" rotulo={t.campo} exemplo={PASSOS[4].exemplo} />;
    case 5:
      return (
        <>
          <p><strong>{PASSOS[5].escolha}</strong></p>
          <Opcoes legenda={PASSOS[5].escolha} erro={erro}>
            {PERGUNTAS.map((q) => (
              <Opcao key={q.id} tipo="radio" nome="pergunta" marcada={valores.question_id === q.id} aoMudar={() => mudar({ question_id: q.id })}>
                {q.texto}
              </Opcao>
            ))}
          </Opcoes>
          {valores.question_id && <AreaDeTexto {...p} erro={undefined} campo="answer" rotulo={t.resposta} />}
        </>
      );
    case 6:
      return (
        <>
          <Opcoes legenda={PASSOS[6].titulo}>
            {DESPERTOU.map((d) => (
              <Opcao key={d.id} tipo="checkbox" nome="despertou" marcada={valores.awakened_ids.includes(d.id)} aoMudar={() => mudar({ awakened_ids: alternar(valores.awakened_ids, d.id) })}>
                {d.texto}
              </Opcao>
            ))}
          </Opcoes>
          <AreaDeTexto {...p} campo="extra" rotulo={PASSOS[6].extra} placeholder={PASSOS[6].extraPlaceholder} />
        </>
      );
    default:
      return (
        <Opcoes legenda={PASSOS[7].titulo} erro={erro}>
          {LEVAR.map((l) => (
            <Opcao key={l.id} tipo="radio" nome="levar" marcada={valores.bring === l.id} aoMudar={() => mudar({ bring: l.id })}>
              {l.rotulo}
            </Opcao>
          ))}
        </Opcoes>
      );
  }
}

export const orientacaoDoPasso = (n: number): string =>
  n === 7 ? passo7.orientacao : PASSOS[n as 1 | 2 | 3 | 4 | 5 | 6].orientacao;

/** Shown once, before the first concluded entry: who reads this. */
export function AntesDeEscrever({ aoSeguir, aoVoltar }: { aoSeguir: () => void; aoVoltar: () => void }) {
  return (
    <div className="pilha">
      {leitura.paragrafos.map((p) => <p key={p}>{p}</p>)}
      <button type="button" className="botao" onClick={aoSeguir}>{leitura.entendi}</button>
      <button type="button" className="botao botao--texto" onClick={aoVoltar}>{leitura.agoraNao}</button>
    </div>
  );
}
