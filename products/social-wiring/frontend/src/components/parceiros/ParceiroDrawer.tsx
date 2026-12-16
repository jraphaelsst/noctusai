/**
 * Register / edit a partner corretor (the shared `ParceiroCampos` form). A CPF that is already someone's answers
 * 409 `PESSOA_JA_CADASTRADA`: the drawer names that person (and says when they are archived) instead of a generic
 * error, so the user corrects the CPF or uses the existing registration.
 */
import { useState } from "react";

import { RecusaDoFormulario, WorkAlert, WorkButton, WorkDrawer } from "@noctusai/lib/components";
import { useRecusaDoFormulario } from "@noctusai/lib/form-refusal";

import { ParceiroCampos } from "@/components/parceiros/ParceiroCampos";
import {
  PARCEIRO_VAZIO,
  type CorretorParceiro,
  type ParceiroNovo,
  type ParceiroPatch,
  parceiroCompleto,
  pessoaJaCadastrada,
  useArquivarParceiro,
  useCriarParceiro,
  useEditarParceiro,
} from "@/hooks/useParceiros";
import { mensagemErroServidor } from "@/lib/erroServidor";

function inicial(p: CorretorParceiro | null): ParceiroNovo {
  if (!p) return PARCEIRO_VAZIO;
  return {
    nome: p.nome, cpf: "", rg: "", email: p.email ?? "", telefone: p.telefone ?? "",
    imobiliaria: p.imobiliaria?.nome ?? "", imobiliaria_cnpj: p.imobiliaria_cnpj ?? "", creci: p.creci ?? "",
  };
}

/** Only what changed (a blank CPF / RG keeps the stored one). */
function patchDe(antes: ParceiroNovo, depois: ParceiroNovo): ParceiroPatch {
  const patch: ParceiroPatch = {};
  for (const k of Object.keys(depois) as (keyof ParceiroNovo)[]) {
    const v = (depois[k] ?? "").trim();
    if ((k === "cpf" || k === "rg") && !v) continue;
    if (v !== (antes[k] ?? "").trim()) patch[k] = v;
  }
  return patch;
}

export function ParceiroDrawer({ parceiro, aoFechar }: { parceiro: CorretorParceiro | null; aoFechar: () => void }) {
  const edicao = !!parceiro;
  const antes = inicial(parceiro);
  const [valor, setValor] = useState<ParceiroNovo>(antes);
  const criar = useCriarParceiro();
  const editar = useEditarParceiro();
  const arquivar = useArquivarParceiro();
  const mutacao = edicao ? editar : criar;
  const recusa = useRecusaDoFormulario({ mensagemPadrao: "Não foi possível salvar o corretor parceiro." });
  const [erroBruto, setErroBruto] = useState<unknown>(null);
  const patch = patchDe(antes, valor);
  const formId = "parceiro-form";

  const enviar = (e: React.FormEvent) => {
    e.preventDefault();
    recusa.limpar();
    setErroBruto(null);
    const onError = (err: unknown) => { setErroBruto(err); recusa.registrar(err); };
    if (parceiro) editar.mutate({ id: parceiro.id, patch }, { onSuccess: aoFechar, onError });
    else criar.mutate(valor, { onSuccess: aoFechar, onError });
  };

  const existente = pessoaJaCadastrada(erroBruto);
  return (
    <WorkDrawer
      open
      onClose={aoFechar}
      title={edicao ? "Editar corretor parceiro" : "Cadastrar corretor parceiro"}
      description="Corretor de outra imobiliária. Cadastrado uma vez, usado no chaveiro e nos demais módulos."
      dirty={Object.keys(patch).length > 0}
      formId={formId}
      primary={edicao ? "Salvar" : "Cadastrar"}
      busy={mutacao.isPending}
      blocked={edicao ? Object.keys(patch).length === 0 : !parceiroCompleto(valor)}
    >
      <form id={formId} onSubmit={enviar} className="grid gap-[18px]" data-testid="form-parceiro">
        <ParceiroCampos
          idPrefixo="parceiro"
          valor={valor}
          onChange={setValor}
          edicao={parceiro ? { cpfMascarado: parceiro.cpf_mascarado, rgMascarado: parceiro.rg_mascarado } : undefined}
        />
        {existente ? (
          <WorkAlert>
            Este CPF já é de {existente.nome}{existente.cpf_mascarado ? ` (CPF ${existente.cpf_mascarado})` : ""}
            {existente.arquivado ? ", que está arquivado(a): reative-o(a) na lista (mostrar arquivados)." : ", já cadastrado(a)."}
          </WorkAlert>
        ) : (
          <RecusaDoFormulario recusa={recusa.recusa} />
        )}
        {parceiro ? (
          <div className="grid gap-2 border-t border-border pt-4" data-testid="parceiro-arquivo">
            <p className="text-sm text-muted-foreground">
              {parceiro.arquivado_em ? "Arquivado(a): fora das listas de escolha." : "Arquivar tira o nome das listas de escolha (o histórico continua)."}
            </p>
            <div>
              <WorkButton
                type="button"
                variant="outline"
                busy={arquivar.isPending}
                onClick={() => arquivar.mutate(
                  { id: parceiro.id, acao: parceiro.arquivado_em ? "reativar" : "arquivar" }, { onSuccess: aoFechar })}
              >
                {parceiro.arquivado_em ? "Reativar" : "Arquivar"}
              </WorkButton>
            </div>
            {arquivar.isError ? (
              <WorkAlert>{mensagemErroServidor(arquivar.error, "Não foi possível alterar o arquivamento.")}</WorkAlert>
            ) : null}
          </div>
        ) : null}
      </form>
    </WorkDrawer>
  );
}
