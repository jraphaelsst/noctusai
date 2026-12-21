/**
 * "Cônjuges, procuradores, representantes e empresas" (owner decisions 2026-12-16): who else is in the sale and why. The spouse is recorded
 * IN THIS SALE (a person can be married to X in one sale and to Y in another), asked in the QUALIFICATION (track Documentos, after the
 * accept, before the contract): a missing spouse is a warning, never a block, and an unknown estado civil is asked first. A spouse the person
 * had in another sale is only offered. A company can be a party, with its representante legal. Every row is a fact of the sale; the tree,
 * the warnings and every refusal come from the server. The imóvel's registered owners who are not in the sale yet are OFFERED as sellers
 * (owner 2026-12-18: the house's owner is linked to the seller's record), one click to link, never linked by themselves.
 */
import { useId, useState } from "react";
import { Search } from "lucide-react";

import { getProcessosApi, newKey } from "../../api";
import { falhaDoUsuario } from "../../errors";
import { fData } from "../../format";
import { useBuscaEmpresas, useBuscaLeads, useEnvolvidoDaVenda, useEnvolvidos, useVinculoDaParte, type EnvolvidoVars } from "../../hooks";
import type { CandidatoEmpresa, Envolvido, LadoDaVenda, ParteDoLado, PessoaDoLead, RegimeDeBens, SugestaoDeVendedor } from "../../types";
import { Gaveta } from "../Gaveta";
import { Alerta, Btn, Chip, Estados, INPUT, Meta, campoProps, cx, useDebounced } from "../ui";

const LADO: Record<LadoDaVenda, string> = { comprador: "Compradores", vendedor: "Vendedores" };
export const REGIMES: Record<RegimeDeBens, string> = {
  comunhao_parcial: "Comunhão parcial de bens", comunhao_universal: "Comunhão universal de bens", separacao_total: "Separação total de bens",
  separacao_obrigatoria: "Separação obrigatória de bens", participacao_final_aquestos: "Participação final nos aquestos",
};
const ORIGEM_DO_DONO: Record<string, string> = { manual: "cadastrado à mão", matricula: "pela matrícula", atendimento: "pelo atendimento", venda: "por outra venda", vista: "pelo Vista" };
const nomeDe = (e: { nome?: string | null; encontrado?: boolean }) => (e.encontrado === false ? "cadastro não encontrado" : e.nome ?? "Sem nome");

/** What the drawer adds: who it is for, what they are, and (for a swap) who is there now. */
type Alvo =
  | { quer: "conjuge"; de: ParteDoLado; troca: Envolvido | null; regime?: RegimeDeBens | null; data?: string | null }
  | { quer: "procurador" | "representante_legal"; de: ParteDoLado }
  | { quer: "empresa"; lado: LadoDaVenda }
  | { quer: "anuente" | "interveniente" };
const TITULO: Record<Alvo["quer"], string> = { conjuge: "Cônjuge", procurador: "Procurador", representante_legal: "Representante legal",
  empresa: "Empresa", anuente: "Anuente", interveniente: "Interveniente" };

function Linha({ e, rotulo, onTrocar, onTirar, ocupado }: { e: Envolvido; rotulo: string; onTrocar?: () => void; onTirar: () => void; ocupado: boolean }) {
  return (
    <li className="flex flex-wrap items-center justify-between gap-3 py-2" data-testid={`envolvido-${e.papel}`}>
      <span className="min-w-0"><span className="block break-words font-medium">{rotulo}: {nomeDe(e)}</span>
        <Meta>{[e.tipo === "empresa" && e.cnpj ? `CNPJ ${e.cnpj}` : null, e.regime_de_bens ? REGIMES[e.regime_de_bens] : null,
          e.data_casamento ? `casamento em ${fData(e.data_casamento)}` : null, e.por ? `por ${e.por}${e.em ? ` em ${fData(e.em)}` : ""}` : null].filter(Boolean).join(" · ")}</Meta></span>
      <span className="flex flex-wrap gap-2">
        {onTrocar ? <Btn type="button" variant="outline" onClick={onTrocar} aria-label={`Trocar ${rotulo.toLowerCase()} ${nomeDe(e)}`}>Trocar</Btn> : null}
        <Btn type="button" variant="outline" busy={ocupado} onClick={onTirar} aria-label={`Tirar ${nomeDe(e)} da venda`}>Tirar</Btn>
      </span>
    </li>
  );
}

/** The drawer body: a person (from the org's leads, or created in SW) or a company (by razão social / CNPJ, or created by a valid CNPJ). */
function Escolha({ processoId, empresa, formId, onEscolha, onCadastro }: {
  processoId: string; empresa: boolean; formId: string;
  onEscolha: (x: { id: string } | null) => void; onCadastro: (c: Record<string, string> | null) => void;
}) {
  const [busca, setBusca] = useState("");
  const [marcado, setMarcado] = useState<string | null>(null);
  const [novo, setNovo] = useState<Record<string, string> | null>(null);
  const termo = useDebounced(busca.trim());
  const pessoas = useBuscaLeads(processoId, termo, !empresa);
  const firmas = useBuscaEmpresas(processoId, termo, empresa);
  const escolher = (id: string) => { setMarcado(id); onEscolha({ id }); };
  const muda = (k: string, v: string) => { const n = { ...(novo ?? {}), [k]: v }; setNovo(n); onCadastro(n); };
  const opcao = (id: string, titulo: string, detalhe: string, jaNaVenda: string | null) => (
    <li key={id}>
      <button type="button" aria-pressed={marcado === id} disabled={!!jaNaVenda} onClick={() => escolher(id)}
        className={cx("flex min-h-[56px] w-full items-center justify-between gap-3 rounded-[11px] border bg-background px-4 py-3 text-left transition hover:bg-muted disabled:opacity-60", marcado === id ? "border-primary" : "border-border")}>
        <span className="min-w-0"><strong className="block truncate font-semibold">{titulo}</strong><span className="block text-sm text-muted-foreground">{detalhe}</span></span>
        {jaNaVenda ? <Chip tone="warn">Já é {jaNaVenda}</Chip> : null}
      </button>
    </li>
  );
  return (
    <>
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-3 h-5 w-5 text-muted-foreground" aria-hidden="true" />
        <input {...campoProps(`${formId}-busca`, undefined)} aria-label={empresa ? "Procurar a empresa" : "Procurar a pessoa"} autoComplete="off"
          placeholder={empresa ? "Razão social, nome fantasia ou CNPJ" : "Nome, telefone, e-mail, CPF ou RG"} className={cx(INPUT, "pl-10")}
          value={busca} onChange={(e) => { setBusca(e.target.value); setMarcado(null); onEscolha(null); }} />
      </div>
      {novo ? (
        <fieldset className="grid gap-3" data-testid={empresa ? "cadastro-empresa" : "cadastro-pessoa"}>
          <legend className="mb-2 font-medium">Cadastrar no Social Wiring</legend>
          {empresa ? (<>
            <input {...campoProps(`${formId}-cnpj`, undefined)} aria-label="CNPJ" placeholder="CNPJ" inputMode="numeric" className={INPUT} value={novo.cnpj ?? ""} onChange={(e) => muda("cnpj", e.target.value)} />
            <input {...campoProps(`${formId}-razao`, undefined)} aria-label="Razão social" placeholder="Razão social" className={INPUT} value={novo.razao_social ?? ""} onChange={(e) => muda("razao_social", e.target.value)} />
          </>) : (<>
            <input {...campoProps(`${formId}-nome`, undefined)} aria-label="Nome completo" placeholder="Nome completo" className={INPUT} value={novo.nome ?? ""} onChange={(e) => muda("nome", e.target.value)} />
            <input {...campoProps(`${formId}-tel`, undefined)} aria-label="Telefone" placeholder="Telefone" inputMode="tel" className={INPUT} value={novo.telefone ?? ""} onChange={(e) => muda("telefone", e.target.value)} />
            <input {...campoProps(`${formId}-email`, undefined)} aria-label="E-mail" placeholder="E-mail" inputMode="email" className={INPUT} value={novo.email ?? ""} onChange={(e) => muda("email", e.target.value)} />
          </>)}
        </fieldset>
      ) : termo.length < 3 ? <Meta>Digite pelo menos 3 letras ou números.</Meta> : empresa ? (
        <Estados q={firmas} skeletonRows={2} isEmpty={(x) => x.candidatos.length === 0} vazio={<Meta>Nenhuma empresa encontrada para “{termo}”.</Meta>}>
          {(x) => <ul className="grid gap-3" aria-label="Empresas encontradas">{x.candidatos.map((c: CandidatoEmpresa) =>
            opcao(c.empresa_id, c.nome ?? "Empresa sem nome", c.cnpj ? `CNPJ ${c.cnpj}` : "Sem CNPJ", c.lado_nesta_venda))}</ul>}
        </Estados>
      ) : (
        <Estados q={pessoas} skeletonRows={2} isEmpty={(x) => x.candidatos.length === 0} vazio={<Meta>Ninguém encontrado para “{termo}”.</Meta>}>
          {(x) => <ul className="grid gap-3" aria-label="Pessoas encontradas">{x.candidatos.map((c: PessoaDoLead) =>
            opcao(c.cliente_id, c.nome ?? "Pessoa sem nome", [c.cpf ? `CPF ${c.cpf}` : null, c.telefone, c.email].filter(Boolean).join(" · ") || "Sem outros dados", null))}</ul>}
        </Estados>
      )}
      {!novo && termo.length >= 3 ? (
        <Btn type="button" variant="outline" onClick={() => { const n = empresa ? { cnpj: /\d/.test(termo) ? termo : "", razao_social: /\d/.test(termo) ? "" : termo } : { nome: /\d/.test(termo) ? "" : termo };
          setMarcado(null); onEscolha(null); setNovo(n); onCadastro(n); }}>Não está na lista: cadastrar no Social Wiring</Btn>
      ) : null}
    </>
  );
}

export function EnvolvidosDaVenda({ processoId }: { processoId: string }) {
  const env = useEnvolvidos(processoId);
  const escrever = useEnvolvidoDaVenda(processoId);
  const vincularParte = useVinculoDaParte(processoId);
  const [alvo, setAlvo] = useState<Alvo | null>(null);
  const [escolha, setEscolha] = useState<{ id: string } | null>(null);
  const [cadastro, setCadastro] = useState<Record<string, string> | null>(null);
  const [regime, setRegime] = useState<RegimeDeBens | "">("");
  const [dataCasamento, setDataCasamento] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [novaEmpresa, setNovaEmpresa] = useState(false);
  const formId = `envolvidos-${useId().replace(/:/g, "")}`;
  const fechar = () => { setAlvo(null); setEscolha(null); setCadastro(null); setRegime(""); setDataCasamento(""); setErro(null); };
  const falhou = (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui guardar agora. Tente de novo em instantes.");
  const abrir = (a: Alvo) => { fechar(); setAlvo(a); if (a.quer === "conjuge") { setRegime(a.regime ?? ""); setDataCasamento(a.data ?? ""); } };
  const enviar = (v: EnvolvidoVars, extra: { cadastro?: { nome: string; telefone?: string; email?: string } } = {}) =>
    escrever.mutate({ ...v, ...extra } as never, { onSuccess: fechar, onError: falhou });
  const tirarConjuge = (de: ParteDoLado, c: Envolvido) =>
    enviar({ evento: "vinculo_do_conjuge_corrigido", payload: { conjuge_de: de.id, cliente_id: c.id, novo_cliente_id: null } });
  /** The correction names who is there now (with whose procurador / representante they are) and replaces them by nobody. */
  const tirar = (e: Envolvido, de?: ParteDoLado) => enviar({ evento: "vinculo_do_participante_corrigido",
    payload: { papel: e.papel as Exclude<Envolvido["papel"], "conjuge">, tipo: e.tipo, id: e.id, novo_id: null, ...(de ? { de_tipo: de.tipo, de_id: de.id } : {}) } });

  /** One click: a person owner becomes a seller of this sale (`parte_vinculada_ao_lead`), a company owner a company seller. */
  const ligarDono = (s: SugestaoDeVendedor) => {
    setErro(null);
    if (s.tipo === "pessoa") vincularParte.mutate({ lado: "vendedor", cliente_id: s.id, corrige: false }, { onError: falhou });
    else enviar({ evento: "participante_vinculado", payload: { papel: "vendedor", tipo: "empresa", id: s.id } });
  };

  const pessoaNova = cadastro && !alvoEmpresa(alvo) && (cadastro.nome ?? "").trim().length >= 3 && !!((cadastro.telefone ?? "").trim() || (cadastro.email ?? "").trim());
  const empresaNova = cadastro && alvoEmpresa(alvo) && (cadastro.cnpj ?? "").replace(/\D/g, "").length === 14 && (cadastro.razao_social ?? "").trim().length >= 2;
  const pronto = !!escolha || !!pessoaNova || !!empresaNova;

  async function salvar() {
    if (!alvo || !pronto) return;
    setErro(null);
    let id = escolha?.id ?? "";
    const pessoaCadastro = pessoaNova ? { cadastro: { nome: cadastro!.nome.trim(), ...(cadastro!.telefone?.trim() ? { telefone: cadastro!.telefone.trim() } : {}),
      ...(cadastro!.email?.trim() ? { email: cadastro!.email.trim() } : {}) } } : {};
    if (empresaNova) {
      setNovaEmpresa(true);
      try { id = (await getProcessosApi().cadastrarEmpresa(processoId, { cnpj: cadastro!.cnpj, razao_social: cadastro!.razao_social.trim() }, newKey())).empresa_id; }
      catch (e) { falhou(e); return; } finally { setNovaEmpresa(false); }
    }
    if (alvo.quer === "conjuge") {
      const comum = { regime_de_bens: regime || null, data_casamento: dataCasamento || null };
      enviar(alvo.troca
        ? { evento: "vinculo_do_conjuge_corrigido", payload: { conjuge_de: alvo.de.id, cliente_id: alvo.troca.id, novo_cliente_id: id || alvo.troca.id, ...comum } }
        : { evento: "conjuge_vinculado", payload: { conjuge_de: alvo.de.id, cliente_id: id, ...comum } }, pessoaCadastro);
    } else if (alvo.quer === "empresa") {
      enviar({ evento: "participante_vinculado", payload: { papel: alvo.lado, tipo: "empresa", id } });
    } else if (alvo.quer === "procurador" || alvo.quer === "representante_legal") {
      enviar({ evento: "participante_vinculado", payload: { papel: alvo.quer, tipo: "pessoa", id, de_tipo: alvo.de.tipo, de_id: alvo.de.id } }, pessoaCadastro);
    } else {
      enviar({ evento: "participante_vinculado", payload: { papel: alvo.quer, tipo: "pessoa", id } }, pessoaCadastro);
    }
  }

  return (
    <Estados q={env} skeletonRows={2} vazio={null}>
      {(d) => (
        <div className="space-y-4" data-testid="envolvidos-da-venda">
          <div><strong className="block font-medium">Cônjuges, procuradores, representantes e empresas</strong>
            <Meta>O cônjuge é registrado nesta venda (na qualificação, depois da proposta aceita). Nada vem de outra venda sem a equipe confirmar.</Meta></div>
          {erro && !alvo ? <Alerta>{erro}</Alerta> : null}
          {d.qualificacao.aberta && d.qualificacao.pendencias.length ? (
            <ul className="space-y-2" aria-label="Pendências da qualificação" data-testid="qualificacao-pendencias">
              {d.qualificacao.pendencias.map((p) => (
                <li key={`${p.cliente_id}:${p.codigo}`} className="flex flex-wrap items-center gap-2">
                  <Chip tone="warn">Aviso</Chip>
                  <span>{p.codigo === "estado_civil_desconhecido"
                    ? `Falta o estado civil de ${p.nome ?? "uma parte"}: pergunte e registre no Social Wiring antes de pedir o cônjuge.`
                    : `Falta o cônjuge de ${p.nome ?? "uma parte"} (${p.estado_civil?.replace(/_/g, " ")}).`}</span>
                </li>
              ))}
            </ul>
          ) : null}
          {(d.sugestoes_de_vendedor ?? []).map((s) => (
            <div key={`${s.tipo}:${s.id}`} className="flex flex-wrap items-center justify-between gap-3 rounded-[11px] border border-dashed border-border px-4 py-3" data-testid="sugestao-vendedor">
              <span className="min-w-0"><span className="block font-medium">{s.nome ?? (s.tipo === "empresa" ? "Uma empresa" : "Uma pessoa")} é proprietári{s.tipo === "empresa" ? "a" : "o(a)"} deste imóvel no Social Wiring. É vendedor(a) nesta venda?</span>
                <Meta>{[s.tipo === "empresa" ? "Empresa" : "Pessoa", s.origem ? `registrado ${ORIGEM_DO_DONO[s.origem] ?? s.origem}` : null,
                  s.tipo === "empresa" ? (s.cnpj ? `CNPJ ${s.cnpj}` : null) : (s.cpf ? `CPF ${s.cpf}` : null),
                  s.conjuge?.nome ? `Cônjuge: ${s.conjuge.nome}` : null].filter(Boolean).join(" · ")}</Meta></span>
              <Btn type="button" busy={escrever.isPending || vincularParte.isPending} onClick={() => ligarDono(s)}
                aria-label={`Ligar ${s.nome ?? "o proprietário"} como vendedor`}>Sim, ligar como vendedor</Btn>
            </div>
          ))}
          {d.sugestoes_de_conjuge.map((s) => {
            const parte = d.lados[s.lado].find((x) => x.id === s.cliente_id);
            return (
              <div key={`${s.cliente_id}:${s.processo_id ?? "cadastro"}`} className="flex flex-wrap items-center justify-between gap-3 rounded-[11px] border border-dashed border-border px-4 py-3" data-testid="sugestao-conjuge">
                <span className="min-w-0"><span className="block font-medium">{s.nome ?? "A pessoa"} foi registrada como casada com {s.conjuge.nome ?? "outra pessoa"} {s.processo_id ? "em outra venda" : "no cadastro dela"}. É o mesmo cônjuge?</span>
                  <Meta>{s.regime_de_bens ? REGIMES[s.regime_de_bens] : "Regime não informado"}</Meta></span>
                <Btn type="button" busy={escrever.isPending} disabled={!parte} onClick={() => parte && enviar({ evento: "conjuge_vinculado",
                  payload: { conjuge_de: parte.id, cliente_id: s.conjuge.cliente_id, regime_de_bens: s.regime_de_bens, data_casamento: s.data_casamento } })}>Sim, é o mesmo</Btn>
              </div>
            );
          })}
          {(["comprador", "vendedor"] as const).map((lado) => (
            <section key={lado} aria-label={`${LADO[lado]}: cônjuges e representantes`} className="space-y-2">
              <h3 className="text-base font-semibold">{LADO[lado]}</h3>
              {d.lados[lado].map((p) => (
                <div key={`${p.tipo}:${p.id}`} className="rounded-[11px] border border-border px-4 py-2" data-testid="parte-do-lado">
                  <strong className="block">{nomeDe(p)}{p.tipo === "empresa" ? " (empresa)" : ""}</strong>
                  <ul className="divide-y divide-border">
                    {p.tipo === "empresa" ? (
                      <Linha e={p} rotulo="Empresa" ocupado={escrever.isPending} onTirar={() => tirar(p)} />
                    ) : null}
                    {p.conjuge ? <Linha e={p.conjuge} rotulo="Cônjuge nesta venda" ocupado={escrever.isPending}
                      onTrocar={() => abrir({ quer: "conjuge", de: p, troca: p.conjuge, regime: p.conjuge!.regime_de_bens, data: p.conjuge!.data_casamento })}
                      onTirar={() => tirarConjuge(p, p.conjuge!)} /> : null}
                    {p.procuradores.map((x) => <Linha key={x.id} e={x} rotulo="Procurador" ocupado={escrever.isPending} onTirar={() => tirar(x, p)} />)}
                    {p.representantes.map((x) => <Linha key={x.id} e={x} rotulo="Representante legal" ocupado={escrever.isPending} onTirar={() => tirar(x, p)} />)}
                  </ul>
                  <span className="mt-2 flex flex-wrap gap-2">
                    {p.tipo === "pessoa" && !p.conjuge ? <Btn type="button" variant="outline" onClick={() => abrir({ quer: "conjuge", de: p, troca: null })}>Adicionar cônjuge</Btn> : null}
                    <Btn type="button" variant="outline" onClick={() => abrir({ quer: "procurador", de: p })}>Adicionar procurador</Btn>
                    {p.tipo === "empresa" ? <Btn type="button" variant="outline" onClick={() => abrir({ quer: "representante_legal", de: p })}>Adicionar representante</Btn> : null}
                  </span>
                </div>
              ))}
              <Btn type="button" variant="outline" onClick={() => abrir({ quer: "empresa", lado })}>Adicionar empresa como {lado}</Btn>
            </section>
          ))}
          <section aria-label="Anuentes e intervenientes" className="space-y-2">
            <h3 className="text-base font-semibold">Anuentes e intervenientes</h3>
            {d.outros.length ? <ul className="divide-y divide-border">{d.outros.map((x) => (
              <Linha key={`${x.papel}:${x.id}`} e={x} rotulo={x.papel === "anuente" ? "Anuente" : "Interveniente"} ocupado={escrever.isPending} onTirar={() => tirar(x)} />))}</ul>
              : <Meta>Ninguém ainda.</Meta>}
            <span className="flex flex-wrap gap-2">
              <Btn type="button" variant="outline" onClick={() => abrir({ quer: "anuente" })}>Adicionar anuente</Btn>
              <Btn type="button" variant="outline" onClick={() => abrir({ quer: "interveniente" })}>Adicionar interveniente</Btn>
            </span>
          </section>
          <Gaveta aberta={!!alvo} aoFechar={fechar} formId={formId} sujo={!!escolha || !!cadastro} ocupado={escrever.isPending || novaEmpresa} bloquear={!pronto && !(alvo?.quer === "conjuge" && alvo.troca)}
            principal={cadastro ? "Cadastrar e ligar" : "Ligar à venda"}
            titulo={alvo ? `${TITULO[alvo.quer]}${"de" in alvo ? ` de ${nomeDe(alvo.de)}` : ""}` : ""}
            descricao={alvoEmpresa(alvo) ? "Procure pela razão social, nome fantasia ou CNPJ. Se não houver, cadastre com um CNPJ válido." : "Procure a pessoa no Social Wiring. Os documentos dela contam nesta venda."}>
            <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); void salvar(); }}>
              {erro ? <Alerta>{erro}</Alerta> : null}
              {alvo ? <Escolha key={`${alvo.quer}`} processoId={processoId} empresa={alvoEmpresa(alvo)} formId={formId} onEscolha={setEscolha} onCadastro={setCadastro} /> : null}
              {alvo?.quer === "conjuge" ? (
                <fieldset className="grid gap-3">
                  <legend className="mb-2 font-medium">Casamento (opcional)</legend>
                  <select {...campoProps(`${formId}-regime`, undefined)} aria-label="Regime de bens" className={INPUT} value={regime} onChange={(e) => setRegime(e.target.value as RegimeDeBens | "")}>
                    <option value="">Regime não informado</option>
                    {(Object.keys(REGIMES) as RegimeDeBens[]).map((r) => <option key={r} value={r}>{REGIMES[r]}</option>)}
                  </select>
                  <input {...campoProps(`${formId}-data`, undefined)} type="date" aria-label="Data do casamento" className={INPUT} value={dataCasamento} onChange={(e) => setDataCasamento(e.target.value)} />
                </fieldset>
              ) : null}
            </form>
          </Gaveta>
        </div>
      )}
    </Estados>
  );
}

function alvoEmpresa(a: Alvo | null): boolean { return a?.quer === "empresa"; }
