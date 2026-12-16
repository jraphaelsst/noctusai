/**
 * "Quem compra e quem vende": each person of the sale linked to their Social Wiring lead (owner decision 2026-12-16: SW is where the people
 * live). A person is ADDED to a side by choosing them from the org's leads (name, phone, e-mail, CPF or RG); the link is a fact of the sale.
 * Once linked, what the team already did in SW for that person (documents, certidões) counts in the checklist below.
 * The search, the masking and every refusal come from the server; nothing here decides who a person is.
 */
import { useId, useState } from "react";
import { Search } from "lucide-react";

import { falhaDoUsuario } from "../../errors";
import { fData } from "../../format";
import { useBuscaLeads, usePartesLeads, useVinculoDaParte } from "../../hooks";
import type { CandidatoLead, LadoDaVenda, ParteVinculada, PessoaDoLead } from "../../types";
import { Gaveta } from "../Gaveta";
import { Alerta, Btn, Chip, Estados, INPUT, Meta, campoProps, cx, useDebounced } from "../ui";

const NOME_DO_LADO: Record<LadoDaVenda, { titulo: string; um: string }> = { comprador: { titulo: "Compradores", um: "comprador" }, vendedor: { titulo: "Vendedores", um: "vendedor" } };
const nomeDe = (p: { nome: string | null }) => p.nome ?? "Pessoa sem nome";
/** The masked bits that tell two people with the same name apart. */
const detalhes = (p: PessoaDoLead) => [p.cpf ? `CPF ${p.cpf}` : null, p.telefone, p.email, p.corretor ? `corretor ${p.corretor}` : null,
  p.lead_em ? `lead de ${fData(p.lead_em)}` : null].filter(Boolean).join(" · ");

/** What the drawer is doing: adding a person to a side, or swapping one already there. */
interface Alvo { lado: LadoDaVenda; troca: ParteVinculada | null }

function Candidato({ c, marcado, onEscolher }: { c: CandidatoLead; marcado: boolean; onEscolher: () => void }) {
  const jaNaVenda = !!c.lado_nesta_venda;
  return (
    <li>
      <button type="button" aria-pressed={marcado} disabled={jaNaVenda} onClick={onEscolher}
        className={cx("flex min-h-[60px] w-full items-center justify-between gap-3 rounded-[11px] border bg-background px-4 py-[13px] text-left transition hover:bg-muted disabled:opacity-60 focus-visible:outline-3 focus-visible:outline-offset-[-3px] focus-visible:outline-primary/55", marcado ? "border-primary" : "border-border")}>
        <span className="min-w-0"><strong className="block truncate font-semibold">{nomeDe(c)}</strong>
          <span className="text-sm text-muted-foreground">{detalhes(c) || "Sem outros dados no Social Wiring"}</span></span>
        {jaNaVenda ? <Chip tone="warn">Já é {NOME_DO_LADO[c.lado_nesta_venda!].um}</Chip> : null}
      </button>
    </li>
  );
}

function Pessoa({ p, onTrocar, onTirar, ocupado }: { p: ParteVinculada; onTrocar: () => void; onTirar: () => void; ocupado: boolean }) {
  return (
    <li className="flex flex-wrap items-center justify-between gap-3 py-2.5" data-testid="parte-vinculada">
      <span className="min-w-0"><span className="block break-words font-medium">Lead no Social Wiring: {p.encontrado ? nomeDe(p) : "cadastro não encontrado"}</span>
        <Meta>{[detalhes(p), p.por ? `ligado por ${p.por}${p.em ? ` em ${fData(p.em)}` : ""}` : null].filter(Boolean).join(" · ")}</Meta></span>
      <span className="flex flex-wrap gap-2">
        <Btn type="button" variant="outline" onClick={onTrocar} aria-label={`Trocar o lead de ${nomeDe(p)}`}>Trocar</Btn>
        <Btn type="button" variant="outline" busy={ocupado} onClick={onTirar} aria-label={`Tirar ${nomeDe(p)} da venda`}>Tirar</Btn>
      </span>
    </li>
  );
}

export function PartesDaVenda({ processoId }: { processoId: string }) {
  const partes = usePartesLeads(processoId);
  const [alvo, setAlvo] = useState<Alvo | null>(null);
  const [busca, setBusca] = useState("");
  const [escolha, setEscolha] = useState<PessoaDoLead | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const termo = useDebounced(busca.trim());
  const lista = useBuscaLeads(processoId, termo, !!alvo);
  const vinculo = useVinculoDaParte(processoId);
  const formId = `partes-${useId().replace(/:/g, "")}`;
  const fechar = () => { setAlvo(null); setBusca(""); setEscolha(null); setErro(null); };
  const falhou = (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui guardar agora. Tente de novo em instantes.");

  function ligar(lado: LadoDaVenda, pessoa: PessoaDoLead, troca: ParteVinculada | null) {
    setErro(null);
    vinculo.mutate(troca ? { lado, cliente_id: troca.cliente_id, novo_cliente_id: pessoa.cliente_id, corrige: true } : { lado, cliente_id: pessoa.cliente_id, corrige: false },
      { onSuccess: fechar, onError: falhou });
  }
  const tirar = (lado: LadoDaVenda, p: ParteVinculada) => vinculo.mutate({ lado, cliente_id: p.cliente_id, novo_cliente_id: null, corrige: true }, { onError: falhou });

  return (
    <Estados q={partes} skeletonRows={2} vazio={null}>
      {(d) => (
        <div className="space-y-4" data-testid="partes-da-venda">
          <div><strong className="block font-medium">Quem compra e quem vende</strong>
            <Meta>Ligue cada pessoa ao lead dela no Social Wiring. O que a equipe já tem lá (documentos e certidões) conta nos documentos desta venda.</Meta></div>
          {erro && !alvo ? <Alerta>{erro}</Alerta> : null}
          {(["comprador", "vendedor"] as const).map((lado) => (
            <section key={lado} aria-labelledby={`${formId}-${lado}`} className="space-y-2">
              <h3 id={`${formId}-${lado}`} className="text-base font-semibold">{NOME_DO_LADO[lado].titulo}</h3>
              {d[lado].length ? (
                <ul className="divide-y divide-border">
                  {d[lado].map((p) => <Pessoa key={p.cliente_id} p={p} ocupado={vinculo.isPending} onTrocar={() => setAlvo({ lado, troca: p })} onTirar={() => tirar(lado, p)} />)}
                </ul>
              ) : <Meta>Nenhum {NOME_DO_LADO[lado].um} ligado ainda.</Meta>}
              {lado === "comprador" && !d.comprador.length && d.sugestao_comprador ? (
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-[11px] border border-dashed border-border px-4 py-3" data-testid="sugestao-comprador">
                  <span className="min-w-0"><span className="block font-medium">Lead da proposta: {nomeDe(d.sugestao_comprador)}</span><Meta>{detalhes(d.sugestao_comprador)}</Meta></span>
                  <Btn type="button" busy={vinculo.isPending} onClick={() => ligar("comprador", d.sugestao_comprador!, null)}>Ligar como comprador</Btn>
                </div>
              ) : null}
              <Btn type="button" variant="outline" onClick={() => setAlvo({ lado, troca: null })}>Vincular {NOME_DO_LADO[lado].um} ao lead</Btn>
            </section>
          ))}
          <Gaveta aberta={!!alvo} aoFechar={fechar} formId={formId} principal={alvo?.troca ? "Trocar" : "Ligar à venda"} sujo={!!escolha}
            titulo={alvo ? (alvo.troca ? `Trocar o lead de ${nomeDe(alvo.troca)}` : `Quem é o ${NOME_DO_LADO[alvo.lado].um}?`) : ""}
            descricao="Procure pelo nome, telefone, e-mail, CPF ou RG. Os documentos e as certidões que já estão no Social Wiring passam a contar nesta venda."
            ocupado={vinculo.isPending} bloquear={!escolha}>
            <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); if (alvo && escolha) ligar(alvo.lado, escolha, alvo.troca); }}>
              {erro ? <Alerta>{erro}</Alerta> : null}
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-3 h-5 w-5 text-muted-foreground" aria-hidden="true" />
                <input {...campoProps(`${formId}-busca`, undefined)} aria-label="Procurar o lead" placeholder="Nome, telefone, e-mail, CPF ou RG" className={cx(INPUT, "pl-10")}
                  value={busca} onChange={(e) => { setBusca(e.target.value); setEscolha(null); }} autoComplete="off" />
              </div>
              {termo.length < 3 ? <Meta>Digite pelo menos 3 letras ou números.</Meta> : (
                <Estados q={lista} skeletonRows={2} isEmpty={(x) => x.candidatos.length === 0} vazio={<Meta>Ninguém encontrado para “{termo}”.</Meta>}>
                  {(x) => <ul className="grid gap-3" aria-label="Leads encontrados">{x.candidatos.map((c) => <Candidato key={c.cliente_id} c={c} marcado={escolha?.cliente_id === c.cliente_id} onEscolher={() => setEscolha(c)} />)}</ul>}
                </Estados>
              )}
            </form>
          </Gaveta>
        </div>
      )}
    </Estados>
  );
}
