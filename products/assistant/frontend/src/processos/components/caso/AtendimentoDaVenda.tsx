/**
 * The card_hub atendimento a sale is linked to, where the contract's readiness is shown (owner decision 2026-12-14). The link is a fact of
 * the sale: the server makes it alone only when exactly one atendimento fits; here the team sees it, picks one, changes it or takes it off.
 * Candidates, the reason one cannot be picked and the refusals come from the server.
 */
import { useId, useState } from "react";
import { Search } from "lucide-react";

import { falhaDoUsuario } from "../../errors";
import { fData } from "../../format";
import { useAtendimentosDaVenda, useComando } from "../../hooks";
import type { AtendimentoCandidato } from "../../types";
import { Gaveta } from "../Gaveta";
import { Alerta, Btn, Chip, Estados, INPUT, Meta, campoProps, cx, useDebounced } from "../ui";

const nomeDe = (a: { cliente_nome: string | null }) => a.cliente_nome ?? "Cliente sem nome";
/** One choice = the atendimento, and the contract when the card has more than one. */
interface Escolha { atendimento: AtendimentoCandidato; contratoId: string | null }

function Candidato({ a, escolha, onEscolher }: { a: AtendimentoCandidato; escolha: Escolha | null; onEscolher: (e: Escolha) => void }) {
  const marcado = escolha?.atendimento.atendimento_id === a.atendimento_id;
  return (
    <li className="space-y-2">
      <button type="button" aria-pressed={marcado} disabled={!a.pode_escolher} onClick={() => onEscolher({ atendimento: a, contratoId: null })}
        className={cx("flex min-h-[60px] w-full items-center justify-between gap-3 rounded-[11px] border bg-background px-4 py-[13px] text-left transition hover:bg-muted disabled:opacity-60 focus-visible:outline-3 focus-visible:outline-offset-[-3px] focus-visible:outline-primary/55", marcado ? "border-primary" : "border-border")}>
        <span className="min-w-0"><strong className="block truncate font-semibold">{nomeDe(a)}</strong>
          <span className="text-sm text-muted-foreground">{[a.imoveis.join(", ") || "Sem imóvel", a.criado_em ? `aberto em ${fData(a.criado_em)}` : null, a.arquivado ? "arquivado" : null].filter(Boolean).join(" · ")}</span></span>
        {a.do_imovel ? <Chip tone="ok">Deste imóvel</Chip> : !a.pode_escolher ? <Chip tone="warn">Trata de outro imóvel</Chip> : null}
      </button>
      {marcado && a.contratos.length > 1 ? (
        <fieldset className="space-y-1 pl-4">
          <legend className="text-sm font-medium">De qual contrato?</legend>
          {a.contratos.map((c) => (
            <label key={c.contrato_id} className="flex min-h-[46px] items-center gap-3">
              <input type="radio" name={`contrato-${a.atendimento_id}`} checked={escolha?.contratoId === c.contrato_id} onChange={() => onEscolher({ atendimento: a, contratoId: c.contrato_id })} />
              <span>{c.titulo ?? "Contrato"}{c.criado_em ? ` · ${fData(c.criado_em)}` : ""}</span>
            </label>
          ))}
        </fieldset>
      ) : null}
    </li>
  );
}

export function AtendimentoDaVenda({ processoId }: { processoId: string }) {
  const atual = useAtendimentosDaVenda(processoId);
  const [aberta, setAberta] = useState(false);
  const [busca, setBusca] = useState("");
  const [escolha, setEscolha] = useState<Escolha | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const termo = useDebounced(busca.trim());
  const lista = useAtendimentosDaVenda(processoId, termo.length >= 3 ? termo : "", aberta);
  const comando = useComando(processoId);
  const formId = `atd-${useId().replace(/:/g, "")}`;
  const fechar = () => { setAberta(false); setBusca(""); setEscolha(null); setErro(null); };

  function gravar(payload: { atendimento_id: string | null; contrato_id?: string | null }, corrige: boolean) {
    setErro(null);
    comando.mutate({ evento: corrige ? "vinculo_do_atendimento_corrigido" : "atendimento_vinculado", payload }, {
      onSuccess: fechar,
      onError: (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui guardar agora. Tente de novo em instantes."),
    });
  }
  const faltaContrato = !!escolha && escolha.atendimento.contratos.length > 1 && !escolha.contratoId;

  return (
    <Estados q={atual} skeletonRows={1} vazio={null}>
      {(d) => {
        const v = d.vinculo;
        return (
          <div className="space-y-2" data-testid="atendimento-da-venda">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="min-w-0"><strong className="block font-medium">Atendimento desta venda</strong>
                <Meta>{v ? `${nomeDe(v)}${v.como === "automatico" ? " · ligado pelo sistema" : ""}` : d.total > 0
                  ? "Nenhum ligado. Escolha de qual atendimento vêm os dados e os documentos." : "Nenhum ligado. O contrato usa só o que está nesta venda."}</Meta></span>
              <Btn type="button" variant="outline" onClick={() => setAberta(true)}>{v ? "Trocar" : "Escolher atendimento"}</Btn>
            </div>
            <Gaveta aberta={aberta} aoFechar={fechar} titulo="Qual é o atendimento desta venda?" sujo={!!escolha} formId={formId} principal="Ligar à venda"
              descricao="Os dados e os documentos que já estão no atendimento completam o contrato. Nada precisa ser enviado de novo."
              ocupado={comando.isPending} bloquear={!escolha || faltaContrato}>
              <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); if (escolha && !faltaContrato) gravar({ atendimento_id: escolha.atendimento.atendimento_id, contrato_id: escolha.contratoId }, !!v); }}>
                {erro ? <Alerta>{erro}</Alerta> : null}
                <div className="relative">
                  <Search className="pointer-events-none absolute left-3 top-3 h-5 w-5 text-muted-foreground" aria-hidden="true" />
                  <input {...campoProps(`${formId}-busca`, undefined)} aria-label="Procurar pelo nome do cliente" placeholder="Digite o nome do cliente" className={cx(INPUT, "pl-10")} value={busca} onChange={(e) => setBusca(e.target.value)} autoComplete="off" />
                </div>
                <Estados q={lista} skeletonRows={2} isEmpty={(x) => x.candidatos.length === 0} vazio={<Meta>{termo.length >= 3 ? `Nenhum atendimento encontrado para “${termo}”.` : "Nenhum atendimento deste lead ou deste imóvel. Procure pelo nome do cliente."}</Meta>}>
                  {(x) => <ul className="grid gap-3" aria-label="Atendimentos encontrados">{x.candidatos.map((a) => <Candidato key={a.atendimento_id} a={a} escolha={escolha} onEscolher={setEscolha} />)}</ul>}
                </Estados>
                {v ? <Btn type="button" variant="outline" busy={comando.isPending} onClick={() => gravar({ atendimento_id: null }, true)}>Tirar a ligação com {nomeDe(v)}</Btn> : null}
              </form>
            </Gaveta>
          </div>
        );
      }}
    </Estados>
  );
}
