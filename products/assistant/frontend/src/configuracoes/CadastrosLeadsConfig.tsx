/**
 * "Configurações > Canais e atendentes" (owner only): where leads come from and who answers them first. Nothing is erased: one that is not used
 * any more is switched off, and the old leads keep it. "Nomes que não reconheci" are the spellings of the old spreadsheet that point to nobody
 * yet: saying which one they are fixes every lead typed that way at once.
 */
import { useId, useState } from "react";
import { MutedText, QueryStates, RecusaDoFormulario, WORK_INPUT, WorkAlert, WorkBox, WorkButton, WorkDrawer, WorkField, WorkHeading, fieldProps } from "@noctusai/lib/components";
import { Switch } from "@noctusai/lib/design-system";
import { Plus, X } from "lucide-react";

import { Aviso } from "@/leads/components/Aviso";
import { useCadastro, useCadastroAcao } from "@/leads/planilha/hooks";
import { useRecusaDeCampo } from "@/leads/planilha/recusa";
import type { Cadastro, ItemCadastro, ListaCadastro } from "@/leads/planilha/types";
import { falhaDoUsuario } from "@/processos/errors";
import { plural } from "@/processos/format";

const TEXTOS = {
  canais: { titulo: "Canais", dica: "De onde os leads vêm: site, portais, placa, indicação…", novo: "Novo canal", um: "canal", exemplo: "Ex.: Placa na rua" },
  atendentes: { titulo: "Atendentes", dica: "Quem faz o primeiro contato com o lead.", novo: "Novo atendente", um: "atendente", exemplo: "Ex.: Ana" },
} as const;
const NOME = ["nome"] as const;
const TEXTO = ["texto"] as const;

/** One field in the side drawer: renaming an item, or one more way its name is written. */
function GavetaUmCampo({ qual, item, modo, aoFechar, aoFeito }: { qual: Cadastro; item: ItemCadastro; modo: "nome" | "apelido"; aoFechar: () => void; aoFeito: (t: string) => void }) {
  const formId = `cad-${useId().replace(/:/g, "")}`;
  const acao = useCadastroAcao(qual);
  const recusa = useRecusaDeCampo(modo === "nome" ? NOME : TEXTO);
  const inicial = modo === "nome" ? item.nome : "";
  const [v, setV] = useState(inicial);
  const [erro, setErro] = useState<string | null>(null);
  const mensagem = erro ?? recusa.campos.nome ?? recusa.campos.texto ?? null;
  const enviar = () => {
    const t = v.trim();
    if (!t) { setErro(modo === "nome" ? "Digite o nome." : "Digite como o nome aparece."); return; }
    if (modo === "nome" && t === item.nome) { aoFechar(); return; }
    recusa.limpar();
    acao.mutate(modo === "nome" ? { acao: "editar", id: item.id, mudancas: { nome: t } } : { acao: "apelido", texto: t, itemId: item.id }, {
      onSuccess: (r) => { aoFechar(); aoFeito(modo === "nome" ? "Nome mudado." : ligados(r.leads, r.item.nome)); },
      onError: recusa.registrar,
    });
  };
  return (
    <WorkDrawer open onClose={aoFechar} title={modo === "nome" ? `Mudar o nome de ${item.nome}` : `Outro jeito de escrever ${item.nome}`} dirty={v !== inicial} formId={formId} primary="Salvar" cancel="Cancelar" busy={acao.isPending}
      description={modo === "nome" ? "O nome novo aparece em todos os leads, os antigos também." : "Os leads escritos desse jeito passam a contar aqui."}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <RecusaDoFormulario recusa={recusa.topo} id="falha-cadastro" />
        <WorkField id="cad-campo" label={modo === "nome" ? "Nome" : "Como aparece na planilha"} error={mensagem}>
          <input {...fieldProps("cad-campo", mensagem)} className={WORK_INPUT} value={v} maxLength={modo === "nome" ? 80 : 120} autoComplete="off" onChange={(e) => { setV(e.target.value); setErro(null); recusa.limpar(); }} />
        </WorkField>
      </form>
    </WorkDrawer>
  );
}

const ligados = (n: number | undefined, nome: string): string => (n ? `${plural(n, "lead agora conta", "leads agora contam")} em ${nome}.` : `Guardado em ${nome}.`);

function Item({ qual, item, aoAbrir }: { qual: Cadastro; item: ItemCadastro; aoAbrir: (modo: "nome" | "apelido") => void }) {
  const acao = useCadastroAcao(qual);
  const falha = acao.isError ? falhaDoUsuario(acao.error)?.mensagem : null;
  const id = `cad-${item.id}`;
  return (
    <li className="grid gap-2 py-3" data-testid="cadastro-item" aria-busy={acao.isPending || undefined}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className={item.ativo ? "text-base font-semibold" : "text-base text-muted-foreground"}>{item.nome}{item.ativo ? "" : " (desligado)"}</span>
        <div className="flex flex-wrap items-center gap-3">
          <Switch id={id} checked={item.ativo} disabled={acao.isPending} aria-label={`Em uso: ${item.nome}`} onCheckedChange={(ativo) => acao.mutate({ acao: "editar", id: item.id, mudancas: { ativo } })} />
          <WorkButton type="button" variant="outline" aria-label={`Mudar o nome de ${item.nome}`} onClick={() => aoAbrir("nome")}>Mudar nome</WorkButton>
          <WorkButton type="button" variant="outline" aria-label={`Outro jeito de escrever ${item.nome}`} onClick={() => aoAbrir("apelido")}>Outro jeito de escrever</WorkButton>
        </div>
      </div>
      {item.apelidos.length ? (
        <div className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
          Também escrito:
          {item.apelidos.map((a) => (
            <span key={a.id} className="inline-flex items-center gap-1 rounded-full border border-border pl-3 text-foreground">{a.texto}
              <button type="button" disabled={acao.isPending} aria-label={`Tirar ${a.texto} de ${item.nome}`} onClick={() => acao.mutate({ acao: "tirar_apelido", apelidoId: a.id })}
                className="grid h-11 w-11 place-items-center rounded-full hover:bg-muted focus-visible:outline-3 focus-visible:outline-offset-[-3px] focus-visible:outline-primary/55"><X className="h-4 w-4" aria-hidden="true" /></button>
            </span>
          ))}
        </div>
      ) : null}
      {falha ? <WorkAlert>{falha}</WorkAlert> : null}
    </li>
  );
}

function NaoReconhecidos({ qual, d, aoFeito }: { qual: Cadastro; d: ListaCadastro; aoFeito: (t: string) => void }) {
  const acao = useCadastroAcao(qual);
  const falha = acao.isError ? falhaDoUsuario(acao.error)?.mensagem : null;
  const ativos = d.data.filter((x) => x.ativo);
  if (!d.nao_reconhecidos.length) return null;
  return (
    <div className="space-y-2 rounded-xl bg-muted p-4" data-testid={`nao-reconhecidos-${qual}`}>
      <p className="font-semibold">Nomes que não reconheci</p>
      <MutedText>Vieram da planilha escritos de outro jeito. Escolha quem é; os leads são corrigidos na hora. Se for novo, cadastre abaixo primeiro.</MutedText>
      {falha ? <WorkAlert>{falha}</WorkAlert> : null}
      <ul className="divide-y divide-border">
        {d.nao_reconhecidos.map((n) => (
          <li key={n.texto} className="flex flex-wrap items-center justify-between gap-3 py-2">
            <span><b>{n.texto}</b> <span className="text-sm text-muted-foreground">em {plural(n.leads, "lead", "leads")}</span></span>
            <select aria-label={`Quem é ${n.texto}?`} className={`${WORK_INPUT} max-w-[260px]`} value="" disabled={acao.isPending}
              onChange={(e) => { if (e.target.value) acao.mutate({ acao: "apelido", texto: n.texto, itemId: e.target.value }, { onSuccess: (r) => aoFeito(ligados(r.leads, r.item.nome)) }); }}>
              <option value="">É o mesmo que…</option>
              {ativos.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
            </select>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Lista({ qual }: { qual: Cadastro }) {
  const t = TEXTOS[qual];
  const q = useCadastro(qual);
  const criar = useCadastroAcao(qual);
  const recusa = useRecusaDeCampo(NOME);
  const [novo, setNovo] = useState("");
  const [aberta, setAberta] = useState<{ id: string; modo: "nome" | "apelido" } | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const adicionar = () => {
    const nome = novo.trim();
    if (!nome) return;
    recusa.limpar();
    criar.mutate({ acao: "criar", nome }, { onSuccess: () => { setNovo(""); setAviso(`${nome} adicionado.`); }, onError: recusa.registrar });
  };
  return (
    <WorkBox aria-labelledby={`cad-${qual}`} className="space-y-4" data-testid={`cadastro-${qual}`}>
      <div><WorkHeading id={`cad-${qual}`}>{t.titulo}</WorkHeading><MutedText>{t.dica} Quem não é mais usado, desligue: os leads antigos continuam com o nome.</MutedText></div>
      <QueryStates q={q} empty={null}>
        {(d) => {
          const item = aberta ? d.data.find((x) => x.id === aberta.id) : undefined;
          return (
            <>
              <NaoReconhecidos qual={qual} d={d} aoFeito={setAviso} />
              {d.data.length ? <ul className="divide-y divide-border">{d.data.map((i) => <Item key={i.id} qual={qual} item={i} aoAbrir={(modo) => setAberta({ id: i.id, modo })} />)}</ul> : <MutedText>Nenhum {t.um} ainda.</MutedText>}
              {item && aberta ? <GavetaUmCampo key={`${item.id}-${aberta.modo}`} qual={qual} item={item} modo={aberta.modo} aoFechar={() => setAberta(null)} aoFeito={setAviso} /> : null}
            </>
          );
        }}
      </QueryStates>
      <RecusaDoFormulario recusa={recusa.topo} id={`falha-novo-${qual}`} />
      <div className="flex flex-wrap items-end gap-2">
        <WorkField id={`cad-novo-${qual}`} label={t.novo} error={recusa.campos.nome}>
          <input {...fieldProps(`cad-novo-${qual}`, recusa.campos.nome)} className={WORK_INPUT} value={novo} maxLength={80} placeholder={t.exemplo} autoComplete="off"
            onChange={(e) => { setNovo(e.target.value); recusa.limpar(); }} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); adicionar(); } }} />
        </WorkField>
        <WorkButton type="button" variant="outline" busy={criar.isPending} disabled={!novo.trim()} onClick={adicionar}><Plus className="mr-1 h-5 w-5" />Adicionar</WorkButton>
      </div>
      {aviso ? <Aviso texto={aviso} aoSumir={() => setAviso(null)} /> : null}
    </WorkBox>
  );
}

export default function CadastrosLeadsConfig() {
  return <div className="space-y-5" data-testid="configuracoes-cadastros"><Lista qual="canais" /><Lista qual="atendentes" /></div>;
}
