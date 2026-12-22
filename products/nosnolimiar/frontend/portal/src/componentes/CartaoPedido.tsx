import { Link } from "react-router-dom";
import { CircleCheck, CircleX, Clock, MessageCircle } from "lucide-react";
import type { Pedido } from "../dados/tipos";
import { diaEHora } from "../infra/formatos";
import { remarcar as t } from "../textos/pendentes";

const ICONES = { aguardando_clinica: Clock, aguardando_paciente: MessageCircle, confirmada: CircleCheck, recusada: CircleX, cancelada: CircleX } as const;

export function SituacaoDoPedido({ situacao }: { situacao: Pedido["status"] }) {
  const Icone = ICONES[situacao];
  return (
    <p className={situacao === "aguardando_paciente" ? "etiqueta etiqueta--atencao" : "etiqueta"}>
      <Icone aria-hidden="true" />
      {t.situacao[situacao]}
    </p>
  );
}

export function CartaoPedido({ pedido, comLink = false }: { pedido: Pedido; comLink?: boolean }) {
  return (
    <article className="cartao pilha pilha--curta">
      <SituacaoDoPedido situacao={pedido.status} />
      <p>{t.sessaoAtual}: <strong>{diaEHora(pedido.session_starts_at)}</strong></p>
      {pedido.requested_starts_at && <p>{t.voce}: {diaEHora(pedido.requested_starts_at)}</p>}
      {pedido.preference_text && <p className="texto-dela">{t.voce}: {pedido.preference_text}</p>}
      {pedido.proposed_starts_at && <p>{t.contraproposta}: <strong>{diaEHora(pedido.proposed_starts_at)}</strong></p>}
      {pedido.reply_text && <p className="texto-dela">{t.recado}: {pedido.reply_text}</p>}
      {comLink && <Link to={`/remarcar/${pedido.session_id}`} className="botao botao--contorno botao--menor">{t.verPedido}</Link>}
    </article>
  );
}
