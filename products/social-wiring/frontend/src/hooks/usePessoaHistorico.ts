/**
 * usePessoaHistorico — `GET /api/clientes/{id}/historico`: the person's leads (intention + stage), atendimentos and negociações,
 * each negociação with the person's role in it. Read-only. No `placeholderData` (one person's data never shows under another's name).
 */
import { useQuery } from "@tanstack/react-query";
import { api } from "@noctusai/seed/infra";

import { pessoaKey } from "@/hooks/usePessoa";
import type { LeadIntencao } from "@/hooks/useLeadFunil";

export interface PessoaHistorico {
  cliente_id: string;
  leads: {
    lead_id: string;
    intencao: LeadIntencao;
    estagio: string;
    rotulo_estagio: string;
    origem: string | null;
    imovel_codigo: string | null;
    data: string | null;
  }[];
  atendimentos: {
    atendimento_id: string;
    titulo: string | null;
    etapa: string | null;
    status: string | null;
    imovel_codigo: string | null;
    lado: string | null;
  }[];
  negociacoes: {
    processo_id: string;
    papeis: ("comprador" | "vendedor" | "conjuge" | "procurador" | "representante_legal" | "anuente" | "interveniente")[];
    imovel_codigo: string | null;
    etapa: string | null;
    estado: string | null;
    data: string | null;
  }[];
}

export function usePessoaHistorico(clienteId: string | undefined) {
  return useQuery({
    queryKey: [...pessoaKey(clienteId ?? "__none__"), "historico"],
    queryFn: () => api.get<PessoaHistorico>(`/api/clientes/${encodeURIComponent(clienteId as string)}/historico`),
    enabled: !!clienteId,
  });
}
