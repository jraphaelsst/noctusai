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
import { useBuscaLeads, useCertidoesSoltas, useComando, usePartesLeads, useVincularCertidaoSolta, useVinculoDaParte } from "../../hooks";
import type { AtendimentoSugerido, CandidatoLead, LadoDaVenda, ParteVinculada, PessoaDoLead } from "../../types";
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
          <span className="block text-sm text-muted-foreground">{detalhes(c) || "Sem outros dados no Social Wiring"}</span>
          <span className="block text-sm text-muted-foreground">{c.atendimentos?.length
            ? `Atendimento: ${c.atendimentos.map((a) => [a.imoveis.join(", ") || "sem imóvel", a.criado_em ? fData(a.criado_em) : null].filter(Boolean).join(" · ")).join("; ")}`
            : "Sem atendimento aberto"}</span></span>
        {jaNaVenda ? <Chip tone="warn">Já é {NOME_DO_LADO[c.lado_nesta_venda!].um}</Chip> : c.atendimento_do_imovel ? <Chip tone="ok">Atendimento deste imóvel</Chip> : null}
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

/** Nobody found: the person is created IN Social Wiring (name + phone or e-mail), then linked. */
function Cadastro({ formId, inicial, aoMudar }: { formId: string; inicial: string; aoMudar: (c: { nome: string; telefone: string; email: string }) => void }) {
  const [c, setC] = useState({ nome: /\d/.test(inicial) ? "" : inicial, telefone: /\d/.test(inicial) && !inicial.includes("@") ? inicial : "", email: inicial.includes("@") ? inicial : "" });
  const muda = (k: keyof typeof c, v: string) => { const n = { ...c, [k]: v }; setC(n); aoMudar(n); };
  return (
    <fieldset className="grid gap-3" data-testid="cadastro-lead">
      <legend className="mb-2 font-medium">Cadastrar no Social Wiring</legend>
      <Meta>A pessoa vira um lead deste imóvel no Social Wiring e fica ligada a esta venda.</Meta>
      <input {...campoProps(`${formId}-nome`, undefined)} aria-label="Nome completo" placeholder="Nome completo" className={INPUT} value={c.nome} onChange={(e) => muda("nome", e.target.value)} />
      <input {...campoProps(`${formId}-tel`, undefined)} aria-label="Telefone" placeholder="Telefone" className={INPUT} value={c.telefone} onChange={(e) => muda("telefone", e.target.value)} inputMode="tel" />
      <input {...campoProps(`${formId}-email`, undefined)} aria-label="E-mail" placeholder="E-mail" className={INPUT} value={c.email} onChange={(e) => muda("email", e.target.value)} inputMode="email" />
    </fieldset>
  );
}

function AtendimentoParaLigar({ processoId, a }: { processoId: string; a: AtendimentoSugerido }) {
  const comando = useComando(processoId);
  const [erro, setErro] = useState<string | null>(null);
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-[11px] border border-dashed border-border px-4 py-3" data-testid="atendimento-sugerido">
      <span className="min-w-0"><span className="block font-medium">Atendimento de {a.cliente_nome ?? "Cliente sem nome"} neste imóvel</span>
        <Meta>{[a.imoveis.join(", "), a.criado_em ? `aberto em ${fData(a.criado_em)}` : null].filter(Boolean).join(" · ")}. Ligado à venda, os dados e documentos dele completam o contrato.</Meta></span>
      <Btn type="button" busy={comando.isPending} onClick={() => { setErro(null); comando.mutate({ evento: "atendimento_vinculado", payload: { atendimento_id: a.atendimento_id, contrato_id: null } },
        { onError: (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui ligar agora. Tente de novo em instantes.") }); }}>Ligar este atendimento</Btn>
      {erro ? <div className="basis-full"><Alerta>{erro}</Alerta></div> : null}
    </div>
  );
}

function CertidoesSemDono({ processoId }: { processoId: string }) {
  const soltas = useCertidoesSoltas(processoId);
  const vincular = useVincularCertidaoSolta(processoId);
  const [erro, setErro] = useState<string | null>(null);
  const lista = soltas.data?.consultas ?? [];
  if (!lista.length) return null;
  return (
    <section className="space-y-2" data-testid="certidoes-sem-dono" aria-label="Certidões sem dono">
      <strong className="block font-medium">Certidões emitidas sem dono</strong>
      <Meta>Estas certidões foram emitidas no Social Wiring sem dizer de quem eram, e combinam com uma pessoa desta venda. Confirme antes de ligar.</Meta>
      {erro ? <Alerta>{erro}</Alerta> : null}
      <ul className="divide-y divide-border">
        {lista.map((c) => (
          <li key={`${c.consulta_id}:${c.para.cliente_id}`} className="flex flex-wrap items-center justify-between gap-3 py-2.5">
            <span className="min-w-0"><span className="block break-words font-medium">{c.nome ?? "Sem nome"}{c.documento ? ` · ${c.documento}` : ""}</span>
              <Meta>{[`${c.certidoes} certidões`, c.criado_em ? `emitidas em ${fData(c.criado_em)}` : null, c.motivo === "documento" ? "mesmo documento" : "mesmo nome"].filter(Boolean).join(" · ")}</Meta></span>
            <Btn type="button" variant="outline" busy={vincular.isPending} onClick={() => { setErro(null); vincular.mutate({ consulta_id: c.consulta_id, cliente_id: c.para.cliente_id },
              { onError: (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui ligar agora. Tente de novo em instantes.") }); }}>
              São de {nomeDe(c.para)}</Btn>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function PartesDaVenda({ processoId }: { processoId: string }) {
  const partes = usePartesLeads(processoId);
  const [alvo, setAlvo] = useState<Alvo | null>(null);
  const [busca, setBusca] = useState("");
  const [escolha, setEscolha] = useState<PessoaDoLead | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [cadastro, setCadastro] = useState<{ nome: string; telefone: string; email: string } | null>(null);
  const termo = useDebounced(busca.trim());
  const lista = useBuscaLeads(processoId, termo, !!alvo);
  const vinculo = useVinculoDaParte(processoId);
  const formId = `partes-${useId().replace(/:/g, "")}`;
  const fechar = () => { setAlvo(null); setBusca(""); setEscolha(null); setErro(null); setCadastro(null); };
  const falhou = (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui guardar agora. Tente de novo em instantes.");

  function ligar(lado: LadoDaVenda, pessoa: PessoaDoLead | null, troca: ParteVinculada | null) {
    setErro(null);
    const novo = cadastro && !pessoa ? { cadastro: { nome: cadastro.nome.trim(), ...(cadastro.telefone.trim() ? { telefone: cadastro.telefone.trim() } : {}), ...(cadastro.email.trim() ? { email: cadastro.email.trim() } : {}) } } : {};
    const id = pessoa?.cliente_id ?? "";
    vinculo.mutate(troca ? { lado, cliente_id: troca.cliente_id, novo_cliente_id: id, corrige: true, ...novo } : { lado, cliente_id: id, corrige: false, ...novo },
      { onSuccess: fechar, onError: falhou });
  }
  const podeCadastrar = !!cadastro && cadastro.nome.trim().length >= 3 && !!(cadastro.telefone.trim() || cadastro.email.trim());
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
          {d.atendimento_sugerido ? <AtendimentoParaLigar processoId={processoId} a={d.atendimento_sugerido} /> : null}
          <CertidoesSemDono processoId={processoId} />
          <Gaveta aberta={!!alvo} aoFechar={fechar} formId={formId} principal={cadastro ? "Cadastrar e ligar" : alvo?.troca ? "Trocar" : "Ligar à venda"} sujo={!!escolha || !!cadastro}
            titulo={alvo ? (alvo.troca ? `Trocar o lead de ${nomeDe(alvo.troca)}` : `Quem é o ${NOME_DO_LADO[alvo.lado].um}?`) : ""}
            descricao="Procure pelo nome, telefone, e-mail, CPF ou RG. Os documentos e as certidões que já estão no Social Wiring passam a contar nesta venda."
            ocupado={vinculo.isPending} bloquear={cadastro ? !podeCadastrar : !escolha}>
            <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); if (alvo && (cadastro ? podeCadastrar : escolha)) ligar(alvo.lado, cadastro ? null : escolha, alvo.troca); }}>
              {erro ? <Alerta>{erro}</Alerta> : null}
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-3 h-5 w-5 text-muted-foreground" aria-hidden="true" />
                <input {...campoProps(`${formId}-busca`, undefined)} aria-label="Procurar o lead" placeholder="Nome, telefone, e-mail, CPF ou RG" className={cx(INPUT, "pl-10")}
                  value={busca} onChange={(e) => { setBusca(e.target.value); setEscolha(null); }} autoComplete="off" />
              </div>
              {cadastro ? <Cadastro formId={formId} inicial={termo} aoMudar={setCadastro} /> : termo.length < 3 ? <Meta>Digite pelo menos 3 letras ou números.</Meta> : (
                <Estados q={lista} skeletonRows={2} isEmpty={(x) => x.candidatos.length === 0} vazio={<Meta>Ninguém encontrado para “{termo}” no Social Wiring.</Meta>}>
                  {(x) => <ul className="grid gap-3" aria-label="Leads encontrados">{x.candidatos.map((c) => <Candidato key={c.cliente_id} c={c} marcado={escolha?.cliente_id === c.cliente_id} onEscolher={() => setEscolha(c)} />)}</ul>}
                </Estados>
              )}
              {!cadastro && termo.length >= 3 && lista.data ? (
                <Btn type="button" variant="outline" onClick={() => { setEscolha(null); setCadastro({ nome: /\d/.test(termo) ? "" : termo, telefone: /\d/.test(termo) && !termo.includes("@") ? termo : "", email: termo.includes("@") ? termo : "" }); }}>
                  Não está na lista: cadastrar no Social Wiring</Btn>
              ) : null}
            </form>
          </Gaveta>
        </div>
      )}
    </Estados>
  );
}
