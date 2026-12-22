/**
 * "Anotações da paciente": the entries she concluded, read-only and as plain text (never markdown nor HTML). Only who was
 * authorized may read, and every read is recorded on the server: a 403 is said in words, never shown as an empty list.
 */
import { QueryStates, WorkCard, WorkEmpty, WorkTag } from "@noctusai/lib/components";

import { useQuando } from "@/hooks/useClinica";
import { useDiario } from "@/hooks/usePortalAdmin";
import { DESPERTOU, EMOCOES, LEVAR, rotulo, textoDaFalha, type Anotacao } from "@/lib/portalAdmin";

function Resposta({ pergunta, children }: { pergunta: string; children: React.ReactNode }) {
  if (!children) return null;
  return (
    <div>
      <dt className="text-sm font-medium text-muted-foreground">{pergunta}</dt>
      <dd className="whitespace-pre-wrap [overflow-wrap:anywhere]">{children}</dd>
    </div>
  );
}

function Cartao({ a, quando }: { a: Anotacao; quando: (iso: string) => string }) {
  return (
    <WorkCard as="article" data-testid={`anotacao-${a.id}`}>
      <div className="flex flex-wrap items-center gap-3">
        <h3 className="text-lg font-semibold">{quando(a.concluded_at ?? a.created_at)}</h3>
        {a.edited_at && <WorkTag tone="info">Editada em {quando(a.edited_at)}</WorkTag>}
      </div>
      <dl className="space-y-4">
        <Resposta pergunta="O que aconteceu?">{a.happened}</Resposta>
        <Resposta pergunta="O que veio à sua mente?">{a.mind}</Resposta>
        <Resposta pergunta="Qual emoção veio junto?">{a.emotions.map((e) => rotulo(EMOCOES, e)).join(", ")}</Resposta>
        <Resposta pergunta="O que você fez?">{a.did}</Resposta>
        <Resposta pergunta={a.question_text ?? "Pergunta"}>{a.answer}</Resposta>
        <Resposta pergunta="O que essa pergunta despertou em você?">{a.awakened_ids.map((d) => rotulo(DESPERTOU, d)).join("\n")}</Resposta>
        <Resposta pergunta="O que mais ela quis registrar">{a.extra}</Resposta>
        <Resposta pergunta="Quer conversar sobre isso na próxima sessão?">{a.bring && rotulo(LEVAR, a.bring)}</Resposta>
      </dl>
    </WorkCard>
  );
}

export function Anotacoes({ clientId }: { clientId: string }) {
  const diario = useDiario(clientId);
  const quando = useQuando();
  const apagadas = (diario.data?.changes ?? []).filter((c) => c.kind === "apagada");
  return (
    <div className="space-y-4" data-testid="anotacoes-da-paciente">
      <p className="text-sm text-muted-foreground">Só o que ela concluiu aparece aqui. Cada leitura fica registrada.</p>
      <QueryStates
        q={diario}
        isEmpty={(d) => d.entries.length === 0 && apagadas.length === 0}
        empty={<WorkEmpty>Ela ainda não concluiu nenhuma anotação. Quando concluir, aparece aqui.</WorkEmpty>}
        renderError={() =>
          diario.semPermissao ? (
            <WorkCard as="div" data-testid="anotacoes-sem-permissao">
              <p className="font-semibold">{textoDaFalha(diario.error)}</p>
              <p>Quem administra a conta define isso em Configurações, “Quem lê as anotações”.</p>
            </WorkCard>
          ) : undefined
        }
      >
        {(d) => (
          <>
            {d.entries.map((a) => <Cartao key={a.id} a={a} quando={quando} />)}
            {apagadas.length > 0 && (
              <ul className="space-y-1 rounded-lg border border-dashed border-border p-4 text-muted-foreground">
                {apagadas.map((c) => <li key={`${c.entry_id}-${c.occurred_at}`}>Uma anotação foi apagada em {quando(c.occurred_at)}.</li>)}
              </ul>
            )}
          </>
        )}
      </QueryStates>
    </div>
  );
}
