/** "Quem lê as anotações": an org admin authorizes, person by person, who may read the patients' entries. */
import { useConfirm } from "@noctusai/lib";
import { WorkAlert, WorkButton, WorkCard, WorkEmpty, WorkReadError, WorkScreen, WorkSkeleton, WorkTag } from "@noctusai/lib/components";
import { toast } from "sonner";

import { useQuando } from "@/hooks/useClinica";
import { useAutorizarLeitura, useLeitoras } from "@/hooks/usePortalAdmin";
import { teamHooks } from "@/lib/crm";
import { codigoDe, textoDaFalha } from "@/lib/portalAdmin";

/** Here `SOMENTE_TERAPEUTA` answers support staff acting on the account: only its own admins choose who reads. */
const textoDaMudanca = (err: unknown) =>
  codigoDe(err) === "SOMENTE_TERAPEUTA" ? "Só quem administra esta conta escolhe quem lê. O suporte não pode mudar isto." : textoDaFalha(err);

export function Leitura({ isAdmin }: { isAdmin: boolean }) {
  const equipe = teamHooks.useTeamRoster(isAdmin);
  const leitoras = useLeitoras(isAdmin);
  const mudar = useAutorizarLeitura();
  const confirm = useConfirm();
  const quando = useQuando();

  if (!isAdmin) {
    return (
      <div className="rounded-lg border border-border bg-card p-4 text-sm text-muted-foreground" data-testid="leitura-acesso-restrito">
        Esta página é restrita a administradores.
      </div>
    );
  }
  if (equipe.showSkeleton || leitoras.showSkeleton) return <WorkSkeleton label="Carregando a equipe" />;
  if (!equipe.data) return <WorkReadError q={equipe} />;
  if (!leitoras.data) return <WorkReadError q={leitoras} />;
  const desde = new Map(leitoras.data.map((l) => [l.user_id, l.granted_at]));

  const trocar = async (userId: string, nome: string, autorizar: boolean) => {
    const ok = await confirm(
      autorizar
        ? { title: `Autorizar ${nome} a ler?`, description: "Ela passa a ler as anotações concluídas de todas as pacientes. Cada leitura fica registrada.", confirmLabel: "Autorizar leitura", cancelLabel: "Voltar" }
        : { title: `Retirar a leitura de ${nome}?`, description: "Ela deixa de ver as anotações agora.", confirmLabel: "Retirar leitura", cancelLabel: "Voltar", tone: "danger" },
    );
    if (ok) mudar.mutate({ userId, autorizar }, { onSuccess: () => toast.success(autorizar ? "Leitura autorizada." : "Leitura retirada.") });
  };

  return (
    <WorkScreen data-testid="leitura-page">
      <p>As anotações das pacientes são íntimas. Administrar a conta não basta para ler: autorize só quem atende.</p>
      {mudar.isError && <WorkAlert>{textoDaMudanca(mudar.error)}</WorkAlert>}
      {equipe.data.length === 0 ? (
        <WorkEmpty>Ninguém na equipe ainda. Convide em Gestão, Equipe.</WorkEmpty>
      ) : (
        <ul className="space-y-3">
          {equipe.data.map((m) => {
            const nome = m.nome || m.email;
            const pode = desde.has(m.id);
            return (
              <li key={m.id} data-testid={`leitora-${m.id}`}>
                <WorkCard as="div" className="flex flex-wrap items-center justify-between gap-3 space-y-0">
                  <div className="min-w-0">
                    <p className="font-semibold">{nome}</p>
                    <p className="text-sm text-muted-foreground [overflow-wrap:anywhere]">{m.email}</p>
                    <div className="mt-2">{pode ? <WorkTag tone="ok">Pode ler desde {quando(desde.get(m.id))}</WorkTag> : <WorkTag>Não lê</WorkTag>}</div>
                  </div>
                  <WorkButton
                    type="button"
                    variant="outline"
                    busy={mudar.isPending && mudar.variables?.userId === m.id}
                    disabled={mudar.isPending}
                    aria-label={pode ? `Retirar leitura de ${nome}` : `Autorizar leitura de ${nome}`}
                    onClick={() => void trocar(m.id, nome, !pode)}
                  >
                    {pode ? "Retirar" : "Autorizar"}
                  </WorkButton>
                </WorkCard>
              </li>
            );
          })}
        </ul>
      )}
    </WorkScreen>
  );
}
