/**
 * Test adapter of the ficha seam: answers from the `imovel_ficha` golden for the property it was recorded with, "unknown" for any other.
 * The goldens number their ids per file, so the captador's id is re-pointed at the same-named person of the `corretores` golden (the roster
 * the form lists): the only thing changed, and only the id.
 */
import type { FichaApi, ImovelFicha } from "../ficha";
import { dados } from "./goldens";

export function fichaApi(): { api: FichaApi; pedidos: string[] } {
  const pedidos: string[] = [];
  const gravado = dados<ImovelFicha>("imovel_ficha");
  const roster = dados<{ id: string; nome: string }[]>("corretores");
  const id = gravado.captador ? roster.find((c) => c.nome === gravado.captador!.nome)?.id ?? gravado.captador.id : null;
  const resposta: ImovelFicha = gravado.captador && id ? { ...gravado, captador: { ...gravado.captador, id }, sugerido: id } : gravado;
  const api: FichaApi = {
    imovel: async (codigo) => {
      pedidos.push(codigo);
      return codigo === gravado.codigo ? resposta : { conhecido: false, codigo: null, titulo: null, captador: null };
    },
  };
  return { api, pedidos };
}
