/** `progresso` from the server (rev8), else drawn from the `regua` every row already carries. The bar itself is `BarraSeis` (see `pv.tsx`). */
import type { ProcessoItem, Progresso } from "../types";

export function progressoDe(item: ProcessoItem): Progresso | null {
  if (item.progresso) return item.progresso;
  const regua = (item as { regua?: { trilha: string; rotulo: string; estado: Progresso["etapas"][number]["estado"] }[] }).regua;
  if (!regua?.length) return null;
  return { feitas: regua.filter((e) => e.estado === "concluida").length, total: regua.length, etapas: regua.map((e) => ({ trilha: e.trilha, rotulo: e.rotulo, estado: e.estado })) };
}
