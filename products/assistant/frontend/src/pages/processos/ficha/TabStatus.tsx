/**
 * "Status" -- the plain-language view (the ONLY read a corretor has of a case, and a tab for staff). Deterministic pt-BR from
 * the server (`/status`): no party names, documents, internal comments or internal values. The corretor can add a comment
 * (visible in the Status or staff-only) and register the counterparty's return on the negotiation. Future dates are
 * forecasts ("previsão"), never promises (D35).
 */
import { fData, fDataHora, brl, vn } from "@/processos/format";
import { useStatus } from "@/processos/hooks";
import type { ProcessoStatus } from "@/processos/types";
import { AcoesProposta } from "@/processos/components/PropostaPanel";
import { Card, Chip, Estados, Meta, cx } from "@/processos/components/ui";
import { ComentarioForm } from "./TabComentarios";

const ESTADO_LABEL: Record<string, string> = { concluida: "concluída", em_andamento: "em andamento", nao_iniciada: "ainda não começou" };

function Passos({ s }: { s: ProcessoStatus }) {
  const atual = s.etapa_didatica.rotulo;
  return (
    <ol className="space-y-2" aria-label="As etapas">
      {s.passos.map((p) => (
        <li key={p.trilha} className={cx("rounded-md border p-3", p.estado === "em_andamento" ? "border-primary/50" : "border-border")}>
          <div className="flex items-center gap-2 font-medium">
            {p.rotulo_leigo}
            {p.estado === "em_andamento" ? <Chip tone="info">agora</Chip> : null}
          </div>
          <Meta>{ESTADO_LABEL[p.estado] ?? p.estado}{p.subetapa_didatica ? ` · ${p.subetapa_didatica}` : ""}</Meta>
          {p.explicacao ? <Meta>{p.explicacao}</Meta> : null}
        </li>
      ))}
      <li className="sr-only">Etapa principal: {atual}</li>
    </ol>
  );
}

export function StatusView({ s, corretor }: { s: ProcessoStatus; corretor: boolean }) {
  const eventos = s.linha_do_tempo;
  const proximo = s.proximos_passos[0];
  const rodadas = s.propostas ?? [];
  return (
    <div className="space-y-4">
      <Card aria-labelledby="onde-h">
        <h2 id="onde-h" className="text-base font-semibold">Onde estamos</h2>
        <p className="text-lg">{s.etapa_didatica.explicacao || s.etapa_didatica.rotulo}</p>
        {proximo ? (
          <>
            <p className="text-sm"><b>Próximo passo:</b> {proximo.texto_publico}</p>
            <Meta>
              Com {proximo.responsavel_rotulo} · {proximo.prazo ? `até ${fData(proximo.prazo)}` : "sem prazo"}
              {s.proximos_passos.length > 1 ? ` · e mais ${s.proximos_passos.length - 1} ${s.proximos_passos.length > 2 ? "coisas" : "coisa"} andando ao mesmo tempo` : ""}
            </Meta>
          </>
        ) : null}
        {s.o_que_falta.length ? <ul className="list-disc pl-5 text-sm">{s.o_que_falta.map((t) => <li key={t}>{t}</li>)}</ul> : null}
        <Meta>
          Previsão das chaves e do encerramento: <b>{s.previsao.data ? `${fData(s.previsao.data)} (previsão)` : s.previsao.texto || "ainda sem previsão"}</b> (aproximada)
          {corretor ? ". Use para programar o recebimento da sua comissão." : "."}
        </Meta>
      </Card>

      <Card aria-labelledby="etapas-h">
        <h2 id="etapas-h" className="text-base font-semibold">As etapas</h2>
        <Meta>Depois do aceite algumas andam ao mesmo tempo. “Agora” marca a etapa principal.</Meta>
        <Passos s={s} />
      </Card>

      {rodadas.length ? (
        <Card aria-labelledby="neg-h">
          <h2 id="neg-h" className="text-base font-semibold">Proposta <Chip>{rodadas.length} {rodadas.length === 1 ? "versão" : "versões"}</Chip></h2>
          <ol className="space-y-1 text-sm">
            {rodadas.map((r) => (
              <li key={r.rodada_n}>
                <b>{vn(r.rodada_n)}</b> · {fData(r.criado_em)} · {r.lado}{r.valor_centavos != null ? ` · ${brl(r.valor_centavos)}` : ""} · {r.resposta ?? "aguardando resposta"}
              </li>
            ))}
          </ol>
        </Card>
      ) : null}
      {corretor && s.passos.some((p) => p.trilha === "proposta" && p.estado !== "concluida") ? (
        <Card as="div"><AcoesProposta processoId={s.processo_id} ultima={null} n={rodadas.length} tabela={null} ehCorretor /></Card>
      ) : null}

      <Card aria-labelledby="tl-h">
        <h2 id="tl-h" className="text-base font-semibold">O que já aconteceu</h2>
        {eventos.length === 0 ? <Meta>Ainda não há novidades neste processo.</Meta> : (
          <ul className="space-y-2" data-testid="linha-do-tempo">
            {eventos.map((e) => (
              <li key={e.seq} className="text-sm">
                <Meta>{fDataHora(e.quando)} · {e.quem.nome}</Meta>
                {e.texto_publico}
              </li>
            ))}
          </ul>
        )}
        <Meta>{corretor ? "Aqui aparecem só papéis (comprador, vendedor): sem nomes das partes, documentos ou comentários internos." : "O corretor vê esta aba."}</Meta>
      </Card>

      <Card as="div">
        <ComentarioForm processoId={s.processo_id} trilha={null} staff={!corretor} />
      </Card>
    </div>
  );
}

export default function TabStatus({ processoId, corretor }: { processoId: string; corretor: boolean }) {
  const q = useStatus(processoId);
  return <Estados q={q} vazio={null} titleLoad="Não foi possível carregar o status.">{(s) => <StatusView s={s} corretor={corretor} />}</Estados>;
}
