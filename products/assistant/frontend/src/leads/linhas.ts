/**
 * What a command answer (the whole case) does to the LISTS of "Leads", with no read in between: the row takes the new situation, the
 * task, the broker and the deadline in place (the server's order here is by the time the case reached the top, which a command does
 * not change), and leaves any list it no longer belongs to: an ended lead in "Todos" or a case with no task in "Minhas tarefas", a
 * lead whose situation no longer matches the stage filter or whose broker no longer matches the broker filter. A lead that now belongs
 * to a complete, unsearched "Todos" / "Encerrados" read (a reopened one) is put in. The board draws from the same rows, so a column
 * appears when its first card enters and goes away with its last. Situation counters move with it; the rest is the settle refetch.
 */
import type { CasoLead, ItemLead, ListaLeads, ParamsLista } from "./types";

const encerrado = (s: string): boolean => s === "encerrado";

/** The commands a list row may offer (the card menu), read off the case's own `acoes`: the server decides, the screen only filters by what a row can show. */
export const ACOES_NA_LINHA = ["encerrar"] as const;
export const acoesDaLinha = (c: CasoLead): string[] => c.acoes.map((a) => a.comando).filter((x) => (ACOES_NA_LINHA as readonly string[]).includes(x));

export const linhaDoCaso = (row: ItemLead | undefined, c: CasoLead): ItemLead => ({
  ...row,
  id: c.id, cliente: { nome: c.cliente.nome }, imovel: c.imovel, entrou_em: c.entrou_em,
  situacao: c.situacao, rotulo: c.rotulo, tarefa: c.tarefa, corretor: c.corretor, volta_em: c.volta_em, atrasado_dias: c.atrasado_dias, visitas: c.visitas, encerramento: c.encerramento, acoes: acoesDaLinha(c),
});

/** Does this lead belong to the read `p` selects? ("Minhas tarefas" depends on the viewer's role, so only "leaving" is decided here.) */
function pertence(p: ParamsLista, row: ItemLead): boolean {
  if (p.situacao && row.situacao !== p.situacao) return false;
  if (p.corretor && row.corretor?.id !== p.corretor) return false;
  if (p.aba === "encerrados") return encerrado(row.situacao);
  if (encerrado(row.situacao)) return false;
  return p.aba === "todos" ? true : row.tarefa !== null;
}

export function aplicarNaListaLeads(old: ListaLeads | undefined, p: ParamsLista | undefined, c: CasoLead): ListaLeads | undefined {
  if (!old || !p || !Array.isArray(old.itens)) return old;
  const antes = old.itens.find((x) => x.id === c.id);
  const depois = linhaDoCaso(antes, c);
  const completa = !old.cursor;
  // "Todos" and "Encerrados" come newest-first by the moment the case reached the top (its entry, or its latest re-entry). A partial page is
  // a PREFIX of that order: a lead newer than the page's last row is inside it for certain, an older one is beyond it (left to the settle
  // refetch). The page rows carry the entry moment only, which is the same key unless a row re-entered: that case is also corrected by the refetch.
  const topo = c.reentrada_em ?? c.entrou_em;
  const ultima = old.itens[old.itens.length - 1];
  const naPagina = completa || ((p.aba === "todos" || p.aba === "encerrados") && !!ultima && topo > ultima.entrou_em);
  const entra = !antes && naPagina && !p.q.trim() && p.aba !== "tarefas" && pertence(p, depois);
  if (!antes && !entra) return old;
  const fica = !antes || pertence(p, depois);
  const lugar = old.itens.findIndex((x) => x.entrou_em < topo);
  const itens = !fica ? old.itens.filter((x) => x.id !== c.id) : antes ? old.itens.map((x) => (x.id === c.id ? depois : x)) : [...old.itens.slice(0, lugar < 0 ? old.itens.length : lugar), depois, ...old.itens.slice(lugar < 0 ? old.itens.length : lugar)];

  const s = { ...old.contagens.situacoes };
  const abas = { ...old.contagens.abas };
  if (antes && antes.situacao !== depois.situacao) {
    s[antes.situacao] = Math.max(0, (s[antes.situacao] ?? 0) - 1);
    s[depois.situacao] = (s[depois.situacao] ?? 0) + 1;
    if (encerrado(antes.situacao) !== encerrado(depois.situacao)) {
      abas.encerrados = Math.max(0, abas.encerrados + (encerrado(depois.situacao) ? 1 : -1));
      abas.todos = Math.max(0, abas.todos + (encerrado(depois.situacao) ? -1 : 1));
    }
  }
  if (!antes) {
    // The lead was not in this read and now enters it (an ended lead entering "Encerrados", a reopened one entering "Todos"): the read's counters take it
    // in too, or the board would draw a card its header does not count. Where it came from is the other side of the open/ended line.
    s[depois.situacao] = (s[depois.situacao] ?? 0) + 1;
    if (encerrado(depois.situacao)) { abas.encerrados += 1; abas.todos = Math.max(0, abas.todos - 1); }
    else { abas.todos += 1; abas.encerrados = Math.max(0, abas.encerrados - 1); s.encerrado = Math.max(0, (s.encerrado ?? 0) - 1); }
  }
  if (p.aba === "tarefas" && antes && !fica) abas.tarefas = Math.max(0, abas.tarefas - 1);
  return { ...old, itens, contagens: { abas, situacoes: s } };
}
