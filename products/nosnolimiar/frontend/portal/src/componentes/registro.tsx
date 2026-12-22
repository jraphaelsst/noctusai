import { Link } from "react-router-dom";
import { ChevronRight, PencilLine } from "lucide-react";
import type { Registro } from "../dados/tipos";
import { diaCurto, diaLongo, hora } from "../infra/formatos";
import { DESPERTOU, EMOCOES, LEVAR, PERGUNTAS } from "../textos/oficiais";
import { diario as t } from "../textos/pendentes";

export const rotuloEmocao = (id: string) => EMOCOES.find((e) => e.id === id)?.rotulo ?? id;
export const dataDoRegistro = (r: Registro) => r.concluded_at ?? r.created_at;
/** The question as it was when she answered it; the catalogue is the fallback while the draft has no server copy. */
export const textoDaPergunta = (r: Registro) => r.question_text ?? PERGUNTAS.find((p) => p.id === r.question_id)?.texto ?? null;

/** The entry as she left it, with the changes Mônica does not see yet. */
export function versaoNova(r: Registro): Registro {
  if (!r.pending) return r;
  const outraPergunta = "question_id" in r.pending && r.pending.question_id !== r.question_id;
  return { ...r, ...r.pending, question_text: outraPergunta ? null : r.question_text };
}

export function CartaoRegistro({ registro: r }: { registro: Registro }) {
  const rascunho = r.status === "rascunho";
  const quando = diaLongo(dataDoRegistro(r));
  return (
    <Link
      to={rascunho ? `/diario/${r.id}/escrever` : `/diario/${r.id}`}
      className="cartao cartao--link"
      aria-label={`${rascunho ? t.terminar : t.abrir} ${quando}`}
    >
      <div className="pilha pilha--curta">
        <p className="cartao__data">{quando}, {hora(dataDoRegistro(r))}</p>
        <p className="etiquetas">
          {rascunho && <span className="etiqueta"><PencilLine aria-hidden="true" />{t.rascunho}</span>}
          {r.bring === "sim" && !rascunho && <span className="etiqueta etiqueta--vinho">{t.levarSim}</span>}
          {r.bring === "talvez" && !rascunho && <span className="etiqueta etiqueta--atencao">{t.levarTalvez}</span>}
          {r.edited_at && <span className="etiqueta">{t.editado}</span>}
          {r.pending && <span className="etiqueta"><PencilLine aria-hidden="true" />{t.mudancasSoSuas}</span>}
        </p>
        <p className="cartao__trecho">{r.happened?.trim() || t.semTexto}</p>
        {r.emotions.length > 0 && <p className="ajuda">{r.emotions.map(rotuloEmocao).join(", ")}</p>}
      </div>
      <ChevronRight aria-hidden="true" className="cartao__seta" />
    </Link>
  );
}

function Parte({ rotulo, children, destaque }: { rotulo: string; children: string; destaque?: "pergunta" | "resposta" }) {
  return (
    <div className={destaque ? `parte parte--${destaque}` : "parte"}>
      <h2 className="parte__rotulo">{rotulo}</h2>
      {/* Plain text on purpose: what she wrote is never read as markup. */}
      <p className="texto-dela">{children}</p>
    </div>
  );
}

export function CorpoDoRegistro({ registro: r }: { registro: Registro }) {
  const pergunta = textoDaPergunta(r);
  return (
    <div className="pilha">
      {r.happened && <Parte rotulo={t.rotulos.happened}>{r.happened}</Parte>}
      {r.mind && <Parte rotulo={t.rotulos.mind}>{r.mind}</Parte>}
      {r.emotions.length > 0 && <Parte rotulo={t.rotulos.emotions}>{r.emotions.map(rotuloEmocao).join(", ")}</Parte>}
      {r.did && <Parte rotulo={t.rotulos.did}>{r.did}</Parte>}
      {pergunta && <Parte destaque="pergunta" rotulo={t.rotulos.question}>{pergunta}</Parte>}
      {r.answer && <Parte destaque="resposta" rotulo={t.rotulos.answer}>{r.answer}</Parte>}
      {r.awakened_ids.length > 0 && (
        <Parte rotulo={t.rotulos.awakened}>{r.awakened_ids.map((id) => DESPERTOU.find((d) => d.id === id)?.texto ?? id).join("\n")}</Parte>
      )}
      {r.extra && <Parte rotulo={t.rotulos.extra}>{r.extra}</Parte>}
      {r.bring && <Parte rotulo={t.rotulos.bring}>{LEVAR.find((l) => l.id === r.bring)?.rotulo ?? r.bring}</Parte>}
      {r.edited_at && <p className="ajuda">{t.editado}: {diaCurto(r.edited_at)}, {hora(r.edited_at)}</p>}
    </div>
  );
}
