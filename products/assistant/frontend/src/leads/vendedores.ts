/**
 * "Vendedores": who SELLS the property the lead came for -- its owner(s) and each one's spouse (contract `pre-venda-CONTRACT.md` section 5d).
 * The seller belongs to the property, not to the lead: registered once, every lead of that property shows it. Its OWN seam and hooks file.
 * Every write answers with the whole block, written into the cache at once. CPF and RG only ever arrive masked: a form sends one only when a
 * person typed a new one.
 */
import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCacheWriteMutation } from "@noctusai/lib/cache-writes";

import { api } from "@/lib/api";
import { falhaDoUsuario, type Falha } from "../processos/errors";
import { useKeyFor, withSignals, type WithSignals } from "../processos/hooks";
import type { RegimeDeBens } from "../processos/types";
import { leadKeys } from "./hooks";

export type EstadoCivil = "solteiro" | "casado" | "divorciado" | "viuvo" | "separado_judicialmente" | "uniao_estavel";
export interface EnderecoVendedor { cep: string | null; logradouro: string | null; numero: string | null; complemento: string | null; bairro: string | null; cidade: string | null; uf: string | null }
export interface PessoaVendedor {
  id: string; nome: string | null; telefone: string | null; outros_telefones: string[]; email: string | null;
  /** Masked (`***725`): never the document's number. */
  cpf: string | null; rg: string | null; rg_orgao_expedidor: string | null; data_nascimento: string | null;
  estado_civil: EstadoCivil | null; regime_bens: RegimeDeBens | null; profissao: string | null; nacionalidade: string | null;
  endereco: EnderecoVendedor; falta: string[];
}
interface NoImovel {
  origem: "manual" | "matricula" | "atendimento" | "venda" | "vista" | null; pode_tirar: boolean; do_vista: boolean; observacoes: string | null; veiculo_captacao: string | null;
}
export type VendedorPessoa = PessoaVendedor & NoImovel & { tipo: "pessoa"; cnpj: null; conjuge: PessoaVendedor | null };
export interface VendedorEmpresa extends NoImovel {
  tipo: "empresa"; id: string; nome: string | null; cnpj: string | null; telefone: string | null; outros_telefones: string[]; email: string | null; conjuge: null; falta: string[];
}
export type Vendedor = VendedorPessoa | VendedorEmpresa;
export type RespostaDoVista = "lendo" | "ok" | "sem_proprietario" | "nao_publicado" | "nao_encontrado" | "ambiguo" | "incompleto" | "erro";
export interface VendedoresDoLead {
  imovel: { codigo: string; titulo: string | null } | null;
  /** The property is in our catalog: only then a seller can be registered. */
  no_catalogo: boolean;
  vendedores: Vendedor[];
  vista: { status: RespostaDoVista; tentado_em: string | null; importado_em: string | null } | null;
  pode_editar: boolean;
  /** Only on a write: the fields a document already answered, kept until an admin confirms the change. */
  pendentes?: string[];
}
/** Only the keys sent change; `null` clears. */
export interface PessoaCorpo {
  nome?: string; celular?: string | null; email?: string | null; cpf?: string; rg?: string; rg_orgao_expedidor?: string | null; data_nascimento?: string | null;
  estado_civil?: string | null; regime_bens?: string | null; profissao?: string | null; nacionalidade?: string | null; endereco?: Partial<EnderecoVendedor>;
}
export interface VendedorCorpo extends PessoaCorpo { observacoes?: string | null; conjuge?: PessoaCorpo }

export interface VendedoresApi {
  ler(caso: string): Promise<VendedoresDoLead>;
  registrar(caso: string, corpo: VendedorCorpo, key: string): Promise<VendedoresDoLead>;
  editar(caso: string, id: string, corpo: VendedorCorpo, key: string): Promise<VendedoresDoLead>;
  tirar(caso: string, id: string, key: string): Promise<VendedoresDoLead>;
  importar(caso: string, key: string): Promise<VendedoresDoLead>;
}

type Resposta = { data: VendedoresDoLead };
const url = (caso: string, resto = "") => `/api/pre-venda/${caso}/vendedores${resto}`;
const com = (key: string) => ({ headers: { "Idempotency-Key": key } });
export class HttpVendedoresApi implements VendedoresApi {
  ler = async (caso: string) => (await api.get<Resposta>(url(caso))).data;
  registrar = async (caso: string, corpo: VendedorCorpo, key: string) => (await api.post<Resposta>(url(caso), corpo, com(key))).data;
  editar = async (caso: string, id: string, corpo: VendedorCorpo, key: string) => (await api.put<Resposta>(url(caso, `/${id}`), corpo, com(key))).data;
  tirar = async (caso: string, id: string, key: string) => (await api.post<Resposta>(url(caso, `/${id}/desvincular`), {}, com(key))).data;
  importar = async (caso: string, key: string) => (await api.post<Resposta>(url(caso, "/importar"), {}, com(key))).data;
}

let current: VendedoresApi | null = null;
export const getVendedoresApi = (): VendedoresApi => (current ??= new HttpVendedoresApi());
/** Test seam: swap the adapter (a golden-backed one); `null` restores the real one. */
export const setVendedoresApi = (next: VendedoresApi | null): void => { current = next; };

const raiz = [...leadKeys.all, "vendedores"] as const;
export const vendedoresKey = (caso: string) => [...raiz, caso] as const;

export function useVendedores(caso: string): WithSignals<VendedoresDoLead> {
  return withSignals<VendedoresDoLead>(useQuery<VendedoresDoLead, Error>({
    queryKey: vendedoresKey(caso), queryFn: () => getVendedoresApi().ler(caso), meta: { suppressErrorToast: true }, refetchOnWindowFocus: false,
  }));
}

export type AcaoVendedor = { tipo: "registrar"; corpo: VendedorCorpo } | { tipo: "editar"; id: string; corpo: VendedorCorpo } | { tipo: "tirar"; id: string } | { tipo: "importar" };

/**
 * The one way the block writes. The answer goes into this lead's block AND into every cached lead of the same property (the seller is the
 * property's). A refusal is KEPT in `falha`, next to what was asked. The key is stable for a retry of the same action over the same data.
 */
export function useAgirNosVendedores(caso: string) {
  const qc = useQueryClient();
  const keyFor = useKeyFor();
  const [falha, setFalha] = useState<Falha | null>(null);
  const m = useCacheWriteMutation<VendedoresDoLead, { acao: AcaoVendedor; key: string }>({
    mutationFn: ({ acao, key }) => {
      const a = getVendedoresApi();
      if (acao.tipo === "registrar") return a.registrar(caso, acao.corpo, key);
      if (acao.tipo === "editar") return a.editar(caso, acao.id, acao.corpo, key);
      return acao.tipo === "tirar" ? a.tirar(caso, acao.id, key) : a.importar(caso, key);
    },
    targets: [{ queryKey: raiz, match: "prefix", commit: (old: VendedoresDoLead | undefined, r) => (old && r && old.imovel?.codigo === r.imovel?.codigo ? { ...r, pendentes: undefined } : old) }],
  });
  return {
    ocupado: m.isPending ? m.variables?.acao.tipo ?? null : null,
    falha,
    limpar: () => setFalha(null),
    agir(acao: AcaoVendedor, aoFazer?: (r: VendedoresDoLead) => void) {
      setFalha(null);
      m.mutate({ acao, key: keyFor({ acao, sobre: qc.getQueryData(vendedoresKey(caso)) }) }, { onSuccess: (r) => aoFazer?.(r), onError: (e) => setFalha(falhaDoUsuario(e)) });
    },
  };
}

export const ESTADOS_CIVIS: Record<EstadoCivil, string> = {
  solteiro: "Solteiro(a)", casado: "Casado(a)", uniao_estavel: "União estável", divorciado: "Divorciado(a)", separado_judicialmente: "Separado(a) judicialmente", viuvo: "Viúvo(a)",
};
export const temConjuge = (estado: string | null | undefined): boolean => estado === "casado" || estado === "uniao_estavel";

const FALTA: Record<string, string> = { telefone: "telefone", email: "e-mail", cpf: "CPF", rg: "RG", estado_civil: "estado civil", conjuge: "cônjuge" };
export const faltaEmPalavras = (falta: string[]): string | null => (falta.length ? `Falta: ${falta.map((f) => FALTA[f] ?? f).join(", ")}.` : null);

/** What Vista answered, in one sentence; null when there is nothing to say. */
export function fraseDoVista(d: VendedoresDoLead): string | null {
  switch (d.vista?.status) {
    case "lendo": return "Buscando no Vista. Volte em um minuto.";
    case "sem_proprietario": return "O Vista não tem proprietário neste imóvel.";
    case "nao_publicado": return "O Vista não mostra este imóvel porque ele não está publicado.";
    case "nao_encontrado": return "O Vista não encontrou este imóvel.";
    case "ambiguo": return "O proprietário do Vista parece ser mais de uma pessoa do nosso cadastro. Confira e cadastre aqui a certa.";
    case "incompleto": return "O cadastro do proprietário no Vista está incompleto. Cadastre aqui.";
    case "erro": return "O Vista não respondeu. Tentamos de novo sozinhos.";
    default: return null;
  }
}
