/**
 * The withdrawal / handover-to-the-owner drawer: WHO takes the key (a corretor of the house, a partner corretor, the
 * owner, a new owner -- picked from the lists or typed in once), what for, the termo's exact words (the same text the
 * PDF prints) and the signature drawn on screen. "Confirmar" records the move with the signed termo; the key's page
 * and every list update from the server's answer.
 */
import { useMemo, useState } from "react";

import { ChoicePill, WORK_INPUT, WorkAlert, WorkDrawer, WorkField, useDebouncedValue } from "@noctusai/lib/components";

import { AssinaturaCanvas } from "@/components/chaveiro/AssinaturaCanvas";
import {
  PORTADOR_ROTULO,
  type AcaoAssinada,
  type Chave,
  type PortadorRef,
  type TipoPortador,
  useMovimentoAssinado,
  usePortadores,
  useTermoPrevia,
} from "@/hooks/useChaveiro";
import { useLeadCorretores } from "@/hooks/useLeadsCorretores";
import { mensagemErroServidor } from "@/lib/erroServidor";

const NOVA = "__nova__";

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
  const [corretorId, setCorretorId] = useState("");
  const [portadorId, setPortadorId] = useState("");
  const [nome, setNome] = useState("");
  const [cpf, setCpf] = useState("");
  const [telefone, setTelefone] = useState("");
  const [creci, setCreci] = useState("");
  const [finalidade, setFinalidade] = useState("");
  const [assinatura, setAssinatura] = useState<string | null>(null);

  const corretores = useLeadCorretores();
  const portadores = usePortadores(aberto && tipo !== "corretor");
  const mov = useMovimentoAssinado(chave.referencia);

  const daLista = (portadores.data ?? []).filter((p) => p.tipo === tipo);
  const pessoaNova = tipo !== "corretor" && (portadorId === NOVA || (portadorId === "" && daLista.length === 0));

  const portador: PortadorRef | null = useMemo(() => {
    if (tipo === "corretor") return corretorId ? { tipo, corretor_id: corretorId } : null;
    if (!pessoaNova) return portadorId ? { tipo, portador_id: portadorId } : null;
    if (nome.trim().length < 2) return null;
    return {
      tipo,
      novo: {
        tipo,
        nome: nome.trim(),
        cpf: cpf.trim() || undefined,
        telefone: telefone.trim() || undefined,
        creci: tipo === "corretor_parceiro" ? creci.trim() || undefined : undefined,
      },
    };
  }, [tipo, corretorId, portadorId, pessoaNova, nome, cpf, telefone, creci]);

  const portadorDebounced = useDebouncedValue(portador, 400);
  const finalidadeDebounced = useDebouncedValue(finalidade, 400);
  const previa = useTermoPrevia(chave.referencia, acao, aberto ? portadorDebounced : null, finalidadeDebounced);

  const dirty = !!(corretorId || portadorId || nome || cpf || finalidade || assinatura);
  const pronto = !!portador && !!assinatura;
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
              <ChoicePill key={t} pressed={tipo === t} onClick={() => { setTipo(t); setPortadorId(""); setCorretorId(""); }}>
                {PORTADOR_ROTULO[t]}
              </ChoicePill>
            ))}
          </div>
        </fieldset>

        {tipo === "corretor" ? (
          <WorkField id="chave-corretor" label="Corretor">
            <select id="chave-corretor" className={WORK_INPUT} value={corretorId} onChange={(e) => setCorretorId(e.target.value)}>
              <option value="">{corretores.data ? "Escolha o corretor" : "Carregando corretores…"}</option>
              {(corretores.data ?? []).filter((c) => c.ativo).map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
            </select>
          </WorkField>
        ) : (
          <>
            {daLista.length > 0 && (
              <WorkField id="chave-portador" label={PORTADOR_ROTULO[tipo]}>
                <select id="chave-portador" className={WORK_INPUT} value={portadorId} onChange={(e) => setPortadorId(e.target.value)}>
                  <option value="">Escolha a pessoa</option>
                  {daLista.map((p) => (
                    <option key={p.id} value={p.id}>{p.nome}{p.cpf_mascarado ? ` — CPF ${p.cpf_mascarado}` : ""}</option>
                  ))}
                  <option value={NOVA}>+ Cadastrar outra pessoa</option>
                </select>
              </WorkField>
            )}
            {pessoaNova && (
              <>
                <WorkField id="chave-nome" label="Nome completo">
                  <input id="chave-nome" className={WORK_INPUT} value={nome} maxLength={120} onChange={(e) => setNome(e.target.value)} autoComplete="off" />
                </WorkField>
                <WorkField id="chave-cpf" label="CPF" hint="Sai no termo. Nas listas aparece mascarado.">
                  <input id="chave-cpf" className={WORK_INPUT} value={cpf} inputMode="numeric" maxLength={14} onChange={(e) => setCpf(e.target.value)} autoComplete="off" />
                </WorkField>
                <WorkField id="chave-telefone" label="Telefone">
                  <input id="chave-telefone" className={WORK_INPUT} value={telefone} inputMode="tel" maxLength={32} onChange={(e) => setTelefone(e.target.value)} autoComplete="off" />
                </WorkField>
                {tipo === "corretor_parceiro" && (
                  <WorkField id="chave-creci" label="CRECI">
                    <input id="chave-creci" className={WORK_INPUT} value={creci} maxLength={30} onChange={(e) => setCreci(e.target.value)} autoComplete="off" />
                  </WorkField>
                )}
              </>
            )}
          </>
        )}

        <WorkField id="chave-finalidade" label="Para quê (opcional)" hint="Ex.: visita com cliente, vistoria, avaliação.">
          <input id="chave-finalidade" className={WORK_INPUT} value={finalidade} maxLength={200} onChange={(e) => setFinalidade(e.target.value)} />
        </WorkField>

        <section aria-label="Termo" className="grid gap-2 rounded-md border border-border bg-muted/40 p-3" data-testid="termo-previa">
          {!portador ? (
            <p className="text-sm text-muted-foreground">Escolha quem fica com a chave para ver o termo.</p>
          ) : previa.showSkeleton ? (
            <p className="text-sm text-muted-foreground">Montando o termo…</p>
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
