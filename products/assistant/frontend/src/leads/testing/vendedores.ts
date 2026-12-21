/**
 * Test adapter of the "Vendedores" seam: every read and answer is a golden of the SW suite (`vendedores_*`). Writes are RECORDED, so a test
 * compares the body the screen built with the golden request.
 */
import type { VendedorCorpo, VendedoresApi, VendedoresDoLead } from "../vendedores";
import { dados, recusa } from "./goldens";

export interface EscritaVendedor { acao: "registrar" | "editar" | "tirar" | "importar"; id?: string; corpo?: VendedorCorpo; key: string }

export function vendedoresApi(leitura: string, respostas: Partial<Record<EscritaVendedor["acao"], string>> = {}): { api: VendedoresApi; escritas: EscritaVendedor[] } {
  const escritas: EscritaVendedor[] = [];
  let agora = dados<VendedoresDoLead>(leitura);
  const responder = async (e: EscritaVendedor) => {
    escritas.push(e);
    const nome = respostas[e.acao];
    if (!nome) throw new Error(`no golden chosen for ${e.acao}`);
    if (nome.startsWith("err_")) throw recusa(nome);
    return (agora = dados<VendedoresDoLead>(nome));
  };
  const api: VendedoresApi = {
    ler: async () => agora,
    registrar: (_c, corpo, key) => responder({ acao: "registrar", corpo, key }),
    editar: (_c, id, corpo, key) => responder({ acao: "editar", id, corpo, key }),
    tirar: (_c, id, key) => responder({ acao: "tirar", id, key }),
    importar: (_c, key) => responder({ acao: "importar", key }),
  };
  return { api, escritas };
}
