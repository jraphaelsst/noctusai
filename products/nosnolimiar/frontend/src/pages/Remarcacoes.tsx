/**
 * `/pacientes/remarcacoes` -- the patients' requests to reschedule: what waits for the clinic first, then what waits for
 * the patient, then the answered ones. The WhatsApp notice is neutral: it carries no name, hour nor content.
 */
import * as React from "react";
import { phoneDigits, useConfirm, zonedIso } from "@noctusai/lib";
import {
  fieldProps, QueryStates, WORK_INPUT, WORK_SECONDARY_TRIGGER, WORK_TEXTAREA, WorkAlert, WorkButton, WorkCard, WorkDrawer, WorkEmpty, WorkField, WorkHeader,
  WorkScreen, WorkTag, type WorkTone,
} from "@noctusai/lib/components";
import { useIsOrgAdmin } from "@noctusai/lib/design-system";
import { Link } from "react-router-dom";
import { toast } from "sonner";

import { useFuso, useQuando } from "@/hooks/useClinica";
import { usePedidos, useResponderPedido } from "@/hooks/usePortalAdmin";
import { clientsHooks, patientPath } from "@/lib/crm";
import { codigoDe, textoDaFalha, type EstadoDoPedido, type Pedido } from "@/lib/portalAdmin";

const ESTADO: Record<EstadoDoPedido, { rotulo: string; tom: WorkTone }> = {
  aguardando_clinica: { rotulo: "Esperando você", tom: "warn" },
  aguardando_paciente: { rotulo: "Esperando a paciente", tom: "info" },
  confirmada: { rotulo: "Confirmado", tom: "ok" },
  recusada: { rotulo: "Recusado", tom: "muted" },
  cancelada: { rotulo: "Cancelado", tom: "muted" },
};
const RESOLVIDOS_VISIVEIS = 5;
const TEXTO_NEUTRO = "Olá! Há uma novidade para você no Entre Sessões. Quando puder, entre para ver.";

type Gaveta = "marcar" | "propor" | "recusar";
const GAVETA: Record<Gaveta, { titulo: string; botao: string; acao: "confirm" | "propose" | "decline"; feito: string }> = {
  marcar: { titulo: "Marcar horário", botao: "Confirmar horário", acao: "confirm", feito: "Horário confirmado." },
  propor: { titulo: "Propor outro horário", botao: "Enviar proposta", acao: "propose", feito: "Proposta enviada." },
  recusar: { titulo: "Recusar pedido", botao: "Recusar pedido", acao: "decline", feito: "Pedido recusado." },
};

function AvisarNoWhatsApp({ pedido }: { pedido: Pedido }) {
  const paciente = clientsHooks.useClient(pedido.client_id);
  if (!paciente.data) return null;
  const numero = phoneDigits(paciente.data.phone);
  if (!numero) return <p className="text-sm text-muted-foreground">Sem telefone no cadastro para avisar.</p>;
  return (
    <a
      href={`https://wa.me/${numero}?text=${encodeURIComponent(TEXTO_NEUTRO)}`}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={`Avisar ${pedido.client_name} no WhatsApp (abre em outra aba)`}
      className={WORK_SECONDARY_TRIGGER}
    >
      Avisar no WhatsApp
    </a>
  );
}

function Responder({ pedido, tipo, onClose, onMudou }: { pedido: Pedido; tipo: Gaveta; onClose: () => void; onMudou: (texto: string) => void }) {
  const g = GAVETA[tipo];
  const tz = useFuso();
  const quando = useQuando();
  const responder = useResponderPedido();
  const [dia, setDia] = React.useState("");
  const [hora, setHora] = React.useState("");
  const [recado, setRecado] = React.useState("");
  const [tentou, setTentou] = React.useState(false);
  const pedeHora = tipo !== "recusar";
  const starts_at = pedeHora ? zonedIso(dia, hora, tz) : null;
  const faltaDia = tentou && pedeHora && !dia ? "Escolha o dia." : null;
  const faltaHora = tentou && pedeHora && !hora ? "Escolha a hora." : null;

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    setTentou(true);
    if (pedeHora && !starts_at) return;
    const reply_text = recado.trim();
    responder.mutate(
      { pedido, acao: g.acao, ...(starts_at ? { starts_at } : {}), ...(reply_text ? { reply_text } : {}) },
      {
        onSuccess: () => {
          toast.success(g.feito);
          onClose();
        },
        onError: (err) => {
          // The request itself changed: there is nothing left to answer here.
          if (codigoDe(err) === "ESTADO_INVALIDO") {
            onMudou(textoDaFalha(err));
            onClose();
          }
        },
      },
    );
  };

  return (
    <WorkDrawer
      open
      onClose={onClose}
      title={g.titulo}
      description={`${pedido.client_name}, sessão de ${quando(pedido.session_starts_at)}`}
      dirty={!!(dia || hora || recado)}
      formId="responder-pedido"
      primary={g.botao}
      busy={responder.isPending}
    >
      <form id="responder-pedido" onSubmit={enviar} noValidate className="grid gap-[18px]">
        {pedido.preference_text && <p className="whitespace-pre-wrap">Ela escreveu: “{pedido.preference_text}”</p>}
        {pedeHora && (
          <div className="grid gap-4 sm:grid-cols-2">
            <WorkField id="pedido-dia" label="Dia" error={faltaDia}>
              <input type="date" {...fieldProps("pedido-dia", faltaDia)} value={dia} onChange={(e) => setDia(e.target.value)} className={WORK_INPUT} />
            </WorkField>
            <WorkField id="pedido-hora" label="Hora" error={faltaHora}>
              <input type="time" step={300} {...fieldProps("pedido-hora", faltaHora)} value={hora} onChange={(e) => setHora(e.target.value)} className={WORK_INPUT} />
            </WorkField>
          </div>
        )}
        {tipo !== "marcar" && (
          <WorkField id="pedido-recado" label="Recado para ela (opcional)" hint="Aparece no app dela. Não escreva nada íntimo aqui.">
            <textarea {...fieldProps("pedido-recado", null, "hint")} maxLength={500} value={recado} onChange={(e) => setRecado(e.target.value)} className={WORK_TEXTAREA} />
          </WorkField>
        )}
        {responder.isError && <WorkAlert>{textoDaFalha(responder.error)}</WorkAlert>}
      </form>
    </WorkDrawer>
  );
}

function CartaoDoPedido({ p, isAdmin, onResponder, onConfirmar, ocupado }: {
  p: Pedido;
  isAdmin: boolean;
  onResponder: (tipo: Gaveta) => void;
  onConfirmar: () => void;
  ocupado: boolean;
}) {
  const quando = useQuando();
  const estado = ESTADO[p.status] ?? { rotulo: p.status, tom: "muted" as const };
  return (
    <WorkCard as="article" data-testid={`pedido-${p.id}`}>
      <div className="flex flex-wrap items-center gap-3">
        <h3 className="text-lg font-semibold">
          <Link to={patientPath(p.client_id)} className="ws-link">{p.client_name}</Link>
        </h3>
        <WorkTag tone={estado.tom}>{estado.rotulo}</WorkTag>
      </div>
      <dl className="grid gap-1 sm:grid-cols-[max-content_1fr] sm:gap-x-6 sm:gap-y-2">
        <dt className="text-muted-foreground">Sessão marcada</dt>
        <dd>{quando(p.session_starts_at)}</dd>
        <dt className="text-muted-foreground">Ela pediu</dt>
        <dd className="whitespace-pre-wrap [overflow-wrap:anywhere]">{p.requested_starts_at ? <strong>{quando(p.requested_starts_at)}</strong> : p.preference_text ? `“${p.preference_text}”` : "—"}</dd>
        {p.proposed_starts_at && (
          <>
            <dt className="text-muted-foreground">Você propôs</dt>
            <dd>{quando(p.proposed_starts_at)}</dd>
          </>
        )}
        {p.reply_text && (
          <>
            <dt className="text-muted-foreground">Seu recado</dt>
            <dd className="whitespace-pre-wrap [overflow-wrap:anywhere]">{p.reply_text}</dd>
          </>
        )}
      </dl>
      {p.status === "aguardando_clinica" ? (
        isAdmin ? (
          <div className="flex flex-wrap gap-2.5">
            {p.requested_starts_at ? (
              <WorkButton type="button" variant="primary" busy={ocupado} onClick={onConfirmar}>Confirmar</WorkButton>
            ) : (
              <WorkButton type="button" variant="primary" disabled={ocupado} onClick={() => onResponder("marcar")}>Marcar horário</WorkButton>
            )}
            <WorkButton type="button" variant="outline" disabled={ocupado} onClick={() => onResponder("propor")}>Propor outro horário</WorkButton>
            <WorkButton type="button" variant="outline" disabled={ocupado} onClick={() => onResponder("recusar")}>Recusar</WorkButton>
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">Só quem administra a conta pode responder.</p>
        )
      ) : p.status !== "cancelada" ? (
        <AvisarNoWhatsApp pedido={p} />
      ) : null}
    </WorkCard>
  );
}

export function Remarcacoes() {
  const isAdmin = useIsOrgAdmin();
  const pedidos = usePedidos();
  const responder = useResponderPedido();
  const confirm = useConfirm();
  const quando = useQuando();
  const [gaveta, setGaveta] = React.useState<{ pedido: Pedido; tipo: Gaveta } | null>(null);
  const [aviso, setAviso] = React.useState<string | null>(null);
  const [todos, setTodos] = React.useState(false);

  const confirmar = async (p: Pedido) => {
    if (!(await confirm({ title: `Mudar a sessão para ${quando(p.requested_starts_at)}?`, description: "A sessão antiga fica como remarcada e a nova entra na agenda.", confirmLabel: "Confirmar horário", cancelLabel: "Voltar" }))) return;
    setAviso(null);
    responder.mutate({ pedido: p, acao: "confirm" }, { onSuccess: () => toast.success("Horário confirmado."), onError: (err) => setAviso(textoDaFalha(err)) });
  };
  const cartao = (p: Pedido) => (
    <CartaoDoPedido
      key={p.id}
      p={p}
      isAdmin={isAdmin}
      ocupado={responder.isPending && responder.variables?.pedido.id === p.id}
      onConfirmar={() => void confirmar(p)}
      onResponder={(tipo) => {
        setAviso(null);
        setGaveta({ pedido: p, tipo });
      }}
    />
  );

  return (
    <WorkScreen data-testid="remarcacoes-page">
      <WorkHeader title="Pedidos de remarcação" />
      {aviso && <WorkAlert>{aviso}</WorkAlert>}
      <QueryStates q={pedidos} empty={null}>
        {(lista) => {
          const com = (...s: EstadoDoPedido[]) => lista.filter((p) => s.includes(p.status));
          const minha = com("aguardando_clinica").sort((a, b) => a.session_starts_at.localeCompare(b.session_starts_at));
          const dela = com("aguardando_paciente");
          const resolvidos = com("confirmada", "recusada", "cancelada").sort((a, b) => b.updated_at.localeCompare(a.updated_at));
          return (
            <>
              <section aria-labelledby="pedidos-minha" className="space-y-3">
                <h2 id="pedidos-minha" className="text-lg font-semibold">Esperando você{minha.length ? ` (${minha.length})` : ""}</h2>
                {minha.length ? minha.map(cartao) : <WorkEmpty>Nenhum pedido esperando você. Quando uma paciente pedir outro horário, aparece aqui.</WorkEmpty>}
              </section>
              {dela.length > 0 && (
                <section aria-labelledby="pedidos-dela" className="space-y-3">
                  <h2 id="pedidos-dela" className="text-lg font-semibold">Esperando a paciente ({dela.length})</h2>
                  {dela.map(cartao)}
                </section>
              )}
              {resolvidos.length > 0 && (
                <section aria-labelledby="pedidos-resolvidos" className="space-y-3">
                  <h2 id="pedidos-resolvidos" className="text-lg font-semibold">Resolvidos</h2>
                  {(todos ? resolvidos : resolvidos.slice(0, RESOLVIDOS_VISIVEIS)).map(cartao)}
                  {!todos && resolvidos.length > RESOLVIDOS_VISIVEIS && (
                    <WorkButton type="button" variant="outline" onClick={() => setTodos(true)}>Ver todos ({resolvidos.length})</WorkButton>
                  )}
                </section>
              )}
            </>
          );
        }}
      </QueryStates>
      {gaveta && <Responder key={`${gaveta.pedido.id}-${gaveta.tipo}`} {...gaveta} onClose={() => setGaveta(null)} onMudou={setAviso} />}
    </WorkScreen>
  );
}
