/**
 * "Acesso da paciente": who can enter the patients' app for this record. The invite link exists only here, only once:
 * it is never cached, and leaving the tab drops it. Buttons are for admins (UX only, the server enforces).
 */
import * as React from "react";
import { useConfirm, type Client } from "@noctusai/lib";
import { fieldProps, WORK_INPUT, WorkAlert, WorkButton, WorkCard, WorkField, WorkReadError, WorkSkeleton, WorkTag, type WorkTone } from "@noctusai/lib/components";
import { useIsOrgAdmin } from "@noctusai/lib/design-system";
import { Copy } from "lucide-react";
import { toast } from "sonner";

import { Janela } from "@/components/Janela";
import { useQuando } from "@/hooks/useClinica";
import { useAcaoDoAcesso, useAcesso, useApagarTudo, useCancelarConvite, useCriarConvite, type AcaoDoAcesso } from "@/hooks/usePortalAdmin";
import { textoDaFalhaDeAcesso, type Convite, type EstadoDoAcesso } from "@/lib/portalAdmin";

const ESTADO: Record<EstadoDoAcesso, { rotulo: string; tom: WorkTone }> = {
  sem_acesso: { rotulo: "Sem acesso", tom: "muted" },
  convidada: { rotulo: "Convite enviado", tom: "info" },
  aguardando_confirmacao: { rotulo: "Esperando sua confirmação", tom: "warn" },
  ativa: { rotulo: "Acesso ativo", tom: "ok" },
  suspensa: { rotulo: "Acesso suspenso", tom: "err" },
};

function LinkDoConvite({ convite, quando }: { convite: Convite; quando: (iso: string) => string }) {
  const ref = React.useRef<HTMLInputElement>(null);
  const [copia, setCopia] = React.useState<"" | "ok" | "manual">("");
  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(convite.url);
      setCopia("ok");
    } catch {
      // No clipboard permission: select it so she can copy by hand, and say so.
      ref.current?.select();
      setCopia("manual");
    }
  };
  return (
    <div className="space-y-3 rounded-lg border border-border bg-muted/40 p-4">
      <WorkField id="convite-link" label="Link de convite" hint={`Copie agora: este link só aparece agora. Serve para uma conta e vale 72 horas, até ${quando(convite.expires_at)}.`}>
        <input ref={ref} {...fieldProps("convite-link", null, "hint")} readOnly value={convite.url} onFocus={(e) => e.currentTarget.select()} className={WORK_INPUT} />
      </WorkField>
      <WorkButton type="button" variant="primary" onClick={() => void copiar()}>
        <Copy className="mr-2 h-5 w-5" aria-hidden="true" />
        Copiar link
      </WorkButton>
      <p role="status" className="text-sm text-muted-foreground">
        {copia === "ok" ? "Link copiado. Envie só para a própria paciente." : copia === "manual" ? "Não consegui copiar. O link está selecionado: copie por aqui." : ""}
      </p>
    </div>
  );
}

function ApagarTudo({ client, onClose }: { client: Client; onClose: () => void }) {
  const apagar = useApagarTudo(client.id);
  const [palavra, setPalavra] = React.useState("");
  const pode = palavra.trim().toUpperCase() === "APAGAR";
  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    if (!pode) return;
    apagar.mutate(undefined, {
      onSuccess: () => {
        toast.success("Anotações e acesso apagados.");
        onClose();
      },
    });
  };
  return (
    <Janela onClose={onClose} title="Apagar anotações e acesso" semFechar>
      <form onSubmit={enviar} className="space-y-4">
        <p>
          Isto apaga para sempre todas as anotações de {client.name}, a foto e o acesso dela ao Entre Sessões. Não dá para desfazer. O cadastro, as
          sessões e o financeiro continuam.
        </p>
        <p>O login dela (e-mail e senha) continua existindo, mas não abre mais nada aqui.</p>
        <WorkField id="apagar-palavra" label="Digite APAGAR para continuar">
          <input {...fieldProps("apagar-palavra")} value={palavra} onChange={(e) => setPalavra(e.target.value)} autoComplete="off" className={WORK_INPUT} />
        </WorkField>
        {apagar.isError && <WorkAlert>{textoDaFalhaDeAcesso(apagar.error, "Não foi possível apagar. Tente de novo.")}</WorkAlert>}
        <div className="flex flex-wrap gap-2.5">
          <WorkButton type="submit" variant="outline" busy={apagar.isPending} disabled={!pode || apagar.isPending} className="border-destructive font-bold">
            Apagar para sempre
          </WorkButton>
          <WorkButton type="button" variant="outline" onClick={onClose}>
            Cancelar
          </WorkButton>
        </div>
      </form>
    </Janela>
  );
}

export function Acesso({ client }: { client: Client }) {
  const isAdmin = useIsOrgAdmin();
  const confirm = useConfirm();
  const quando = useQuando();
  const acesso = useAcesso(client.id);
  const criar = useCriarConvite(client.id);
  const cancelar = useCancelarConvite(client.id);
  const agir = useAcaoDoAcesso(client.id);
  const [convite, setConvite] = React.useState<Convite | null>(null);
  const [apagando, setApagando] = React.useState(false);

  if (acesso.showSkeleton) return <WorkSkeleton rows={2} label="Carregando o acesso" />;
  if (!acesso.data) return <WorkReadError q={acesso} message="Não consegui carregar o acesso. Confira sua internet e tente de novo." />;
  const a = acesso.data;
  const estado = ESTADO[a.state] ?? { rotulo: a.state, tom: "muted" as const };
  const ocupado = criar.isPending || cancelar.isPending || agir.isPending;
  const falha = [criar, cancelar, agir].find((m) => m.isError)?.error;
  const limpar = () => [criar, cancelar, agir].forEach((m) => m.reset());

  const novoConvite = async () => {
    if (a.state === "convidada" && !(await confirm({ title: "Criar outro link?", description: "O link anterior para de funcionar.", confirmLabel: "Criar outro link", cancelLabel: "Voltar" }))) return;
    limpar();
    criar.mutate(undefined, { onSuccess: setConvite });
  };
  const cancelarConvite = async () => {
    if (!(await confirm({ title: "Cancelar o convite?", description: "O link enviado para de funcionar.", confirmLabel: "Cancelar convite", cancelLabel: "Voltar", tone: "danger" }))) return;
    limpar();
    cancelar.mutate(undefined, { onSuccess: () => setConvite(null) });
  };
  const fazer = async (acao: AcaoDoAcesso, feito: string, pergunta?: { title: string; description: string; confirmLabel: string }) => {
    if (pergunta && !(await confirm({ ...pergunta, cancelLabel: "Voltar", tone: "danger" }))) return;
    limpar();
    agir.mutate(acao, {
      onSuccess: () => {
        setConvite(null);
        toast.success(feito);
      },
    });
  };

  return (
    <div className="space-y-4" data-testid="acesso-da-paciente">
      <WorkCard>
        <div className="flex flex-wrap items-center gap-3">
          <h2 className="text-lg font-semibold">Acesso da paciente</h2>
          <WorkTag tone={estado.tom}>{estado.rotulo}</WorkTag>
        </div>

        {a.state === "sem_acesso" && <p>{client.name} ainda não tem acesso ao Entre Sessões. Crie um link e envie para ela criar a conta.</p>}
        {a.state === "convidada" && (
          <p>
            O convite foi criado e ainda não foi usado.
            {a.invite_expires_at ? ` Vale até ${quando(a.invite_expires_at)}.` : ""} Se ela perdeu o link, crie outro.
          </p>
        )}
        {a.state === "aguardando_confirmacao" && (
          <div className="space-y-2">
            <p>
              A conta <strong className="[overflow-wrap:anywhere]">{a.claimed_email ?? a.email ?? "sem e-mail"}</strong> usou o convite
              {a.claimed_at ? ` em ${quando(a.claimed_at)}` : ""}. Ela ainda não vê nada.
            </p>
            <p className="font-semibold">Confirme com a paciente por outro canal que esta conta é dela.</p>
          </div>
        )}
        {(a.state === "ativa" || a.state === "suspensa") && (
          <dl className="grid gap-2 sm:grid-cols-[max-content_1fr] sm:gap-x-6">
            <dt className="text-muted-foreground">E-mail da conta</dt>
            <dd className="[overflow-wrap:anywhere]">{a.email ?? "—"}</dd>
            <dt className="text-muted-foreground">Conta criada em</dt>
            <dd>{a.linked_at ? quando(a.linked_at) : "—"}</dd>
            <dt className="text-muted-foreground">Último acesso</dt>
            <dd>{a.last_seen_at ? quando(a.last_seen_at) : "—"}</dd>
          </dl>
        )}

        {a.closure_requested_at && (
          <WorkAlert>
            Ela pediu para encerrar a conta em {quando(a.closure_requested_at)}. Fale com ela e, se for isso mesmo, use “Apagar anotações e acesso” abaixo.
          </WorkAlert>
        )}

        {/* Once shown it stays until used or cancelled: a late refetch must not take away a link that cannot be seen again. */}
        {convite && (a.state === "convidada" || a.state === "sem_acesso") && <LinkDoConvite convite={convite} quando={quando} />}
        {falha ? <WorkAlert>{textoDaFalhaDeAcesso(falha)}</WorkAlert> : null}

        {isAdmin ? (
          <div className="flex flex-wrap gap-2.5">
            {a.state === "sem_acesso" && (
              <WorkButton type="button" variant="primary" busy={criar.isPending} disabled={ocupado} onClick={() => void novoConvite()}>
                Criar link de convite
              </WorkButton>
            )}
            {a.state === "convidada" && (
              <>
                <WorkButton type="button" variant="outline" busy={criar.isPending} disabled={ocupado} onClick={() => void novoConvite()}>
                  Criar outro link
                </WorkButton>
                <WorkButton type="button" variant="outline" busy={cancelar.isPending} disabled={ocupado} onClick={() => void cancelarConvite()}>
                  Cancelar convite
                </WorkButton>
              </>
            )}
            {a.state === "aguardando_confirmacao" && (
              <>
                <WorkButton type="button" variant="primary" busy={agir.isPending} disabled={ocupado} onClick={() => void fazer("access/confirm", "Conta confirmada.")}>
                  Confirmar conta
                </WorkButton>
                <WorkButton
                  type="button"
                  variant="outline"
                  disabled={ocupado}
                  onClick={() => void fazer("access/reject", "Conta recusada.", { title: "Recusar esta conta?", description: "Ela perde o vínculo com esta paciente. Depois você pode criar outro convite.", confirmLabel: "Recusar conta" })}
                >
                  Recusar conta
                </WorkButton>
              </>
            )}
            {a.state === "ativa" && (
              <WorkButton
                type="button"
                variant="outline"
                disabled={ocupado}
                onClick={() => void fazer("suspend", "Acesso suspenso.", { title: "Suspender o acesso?", description: "Ela não consegue entrar até você reativar. Nada é apagado.", confirmLabel: "Suspender acesso" })}
              >
                Suspender acesso
              </WorkButton>
            )}
            {a.state === "suspensa" && (
              <WorkButton type="button" variant="primary" busy={agir.isPending} disabled={ocupado} onClick={() => void fazer("reactivate", "Acesso reativado.")}>
                Reativar acesso
              </WorkButton>
            )}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">Só quem administra a conta pode mudar o acesso.</p>
        )}
      </WorkCard>

      {isAdmin && (
        <WorkCard>
          <h2 className="text-lg font-semibold">Apagar os dados do Entre Sessões</h2>
          <p>Use quando a paciente pedir para encerrar. Apaga as anotações, a foto e o acesso. O login dela (e-mail e senha) continua, mas não abre mais nada; o cadastro e o financeiro também continuam.</p>
          <WorkButton type="button" variant="outline" className="border-destructive" onClick={() => setApagando(true)}>
            Apagar anotações e acesso
          </WorkButton>
        </WorkCard>
      )}
      {apagando && <ApagarTudo client={client} onClose={() => { setApagando(false); setConvite(null); }} />}
    </div>
  );
}
