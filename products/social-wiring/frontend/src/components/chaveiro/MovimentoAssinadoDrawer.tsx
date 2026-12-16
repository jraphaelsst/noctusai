/**
 * The withdrawal / handover-to-the-owner drawer: WHO takes the key (`PortadorPicker`: a house corretor, a partner
 * corretor, the owner or a new owner -- owners are SW clientes), what for, the termo's exact words (the same text the
 * PDF prints) and the signature drawn on screen. "Confirmar" records the move with the signed termo; the key's page
 * and every list update from the server's answer.
 */
import { useCallback, useState } from "react";

import { ChoicePill, WORK_INPUT, WorkAlert, WorkDrawer, WorkField, useDebouncedValue } from "@noctusai/lib/components";

import { AssinaturaCanvas } from "@/components/chaveiro/AssinaturaCanvas";
import { type EscolhaPortador, PortadorPicker } from "@/components/chaveiro/PortadorPicker";
import {
  PORTADOR_ROTULO,
  type AcaoAssinada,
  type Chave,
  type TipoPortador,
  pessoaJaCadastrada,
  useMovimentoAssinado,
  useTermoPrevia,
} from "@/hooks/useChaveiro";
import { mensagemErroServidor } from "@/lib/erroServidor";

export function MovimentoAssinadoDrawer({ chave, acao, aberto, aoFechar }: {
  chave: Chave;
  acao: AcaoAssinada;
  aberto: boolean;
  aoFechar: () => void;
}) {
  const tipos: TipoPortador[] = acao === "retirar"
    ? ["corretor", "corretor_parceiro", "proprietario", "novo_proprietario"]
    : ["proprietario", "novo_proprietario"];
  const [tipo, setTipo] = useState<TipoPortador>(tipos[0]);
  const [escolha, setEscolha] = useState<EscolhaPortador>({ ref: null, sujo: false });
  const [finalidade, setFinalidade] = useState("");
  const [assinatura, setAssinatura] = useState<string | null>(null);
  const aoEscolher = useCallback((e: EscolhaPortador) => setEscolha(e), []);

  const mov = useMovimentoAssinado(chave.referencia);
  const portador = escolha.ref;

  const portadorDebounced = useDebouncedValue(portador, 400);
  const finalidadeDebounced = useDebouncedValue(finalidade, 400);
  const previa = useTermoPrevia(chave.referencia, acao, aberto ? portadorDebounced : null, finalidadeDebounced);

  // the preview runs on exactly what will be signed, so it is the one that names an already-registered person
  const existente = pessoaJaCadastrada(previa.error);
  const dirty = !!(escolha.sujo || finalidade || assinatura);
  const pronto = !!portador && !!assinatura && !existente;
  const titulo = acao === "retirar" ? `Retirar a chave ${chave.referencia}` : `Entregar a chave ${chave.referencia} ao proprietário`;
  const formId = `chave-${acao}`;

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    if (!portador || !assinatura) return;
    mov.mutate(
      { acao, portador, finalidade, assinatura_png: assinatura },
      { onSuccess: () => aoFechar() },
    );
  };

  return (
    <WorkDrawer
      open={aberto}
      onClose={aoFechar}
      title={titulo}
      description={`Imóvel ${chave.codigo_imovel} · ${chave.tipo_rotulo}${chave.descricao ? ` · ${chave.descricao}` : ""}`}
      dirty={dirty}
      formId={formId}
      primary={acao === "retirar" ? "Confirmar retirada" : "Confirmar entrega"}
      busy={mov.isPending}
      blocked={!pronto}
    >
      <form id={formId} onSubmit={enviar} className="grid gap-[18px]" data-testid="form-movimento-assinado">
        <fieldset className="grid gap-2">
          <legend className="mb-1 text-base font-semibold">Quem fica com a chave</legend>
          <div className="flex flex-wrap gap-2">
            {tipos.map((t) => (
              <ChoicePill key={t} pressed={tipo === t} onClick={() => setTipo(t)}>
                {PORTADOR_ROTULO[t]}
              </ChoicePill>
            ))}
          </div>
        </fieldset>

        <PortadorPicker tipo={tipo} codigoImovel={chave.codigo_imovel} aberto={aberto} existente={existente} onChange={aoEscolher} />

        <WorkField id="chave-finalidade" label="Para quê (opcional)" hint="Ex.: visita com cliente, vistoria, avaliação.">
          <input id="chave-finalidade" className={WORK_INPUT} value={finalidade} maxLength={200} onChange={(e) => setFinalidade(e.target.value)} />
        </WorkField>

        <section aria-label="Termo" className="grid gap-2 rounded-md border border-border bg-muted/40 p-3" data-testid="termo-previa">
          {!portador ? (
            <p className="text-sm text-muted-foreground">Escolha quem fica com a chave para ver o termo.</p>
          ) : previa.showSkeleton ? (
            <p className="text-sm text-muted-foreground">Montando o termo…</p>
          ) : existente ? (
            <p className="text-sm text-muted-foreground">Confirme a pessoa acima para ver o termo.</p>
          ) : previa.isError && !previa.data ? (
            <p className="text-sm text-destructive">{mensagemErroServidor(previa.error, "Não foi possível montar o termo.")}</p>
          ) : previa.data ? (
            <>
              <h3 className="text-base font-semibold">{previa.data.titulo}</h3>
              {previa.data.paragrafos.map((p, i) => <p key={i} className="text-sm leading-relaxed">{p}</p>)}
            </>
          ) : null}
        </section>

        <AssinaturaCanvas onChange={setAssinatura} rotulo="Assinatura de quem recebe a chave" />

        {mov.isError ? <WorkAlert>{mensagemErroServidor(mov.error, "Não foi possível registrar. Tente de novo.")}</WorkAlert> : null}
      </form>
    </WorkDrawer>
  );
}
