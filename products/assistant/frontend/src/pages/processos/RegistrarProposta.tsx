/**
 * `/processos/novo` -- Nova proposta, one question at a time: Imóvel, Comprador, Pagamento, Conferir. A small progress ("2 de 4"),
 * "Continuar" on the left, "Voltar" always there, nothing is lost going back, each step is checked before the next. The last step
 * reads everything back as plain text with an "Alterar" for each part, which returns straight to the summary. The balance is
 * calculated, never typed. Optional things are opt-in ("+ Adicionar ..."). Money = integer centavos, phone E.164, CPF/CNPJ digits
 * (check digits verified here). The body carries NO `valor_tabela_centavos`.
 */
import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Plus, Search } from "lucide-react";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";
import { DateField, MaskedInput, isValidDocumento, toE164 } from "@noctusai/lib/inputs";

import { falhaDoUsuario, type Falha } from "@/processos/errors";
import { brl, fData, hojeIso, nomeDoBanco } from "@/processos/format";
import { useCatalogo, useEquipe, useEu, useImoveis, useKeyFor, useRegistrarProposta } from "@/processos/hooks";
import type { Imovel } from "@/processos/types";
import type { EstadoProposta } from "@/pages/leads/LeadFicha";
import { useCasoMudouNoServidor } from "@/leads/hooks";
import { CadastrarImovel } from "@/processos/components/CadastrarImovel";
import { ConfirmarValor, valorForaDaTabela } from "@/processos/components/ConfirmarValor";
import { ImovelItem } from "@/processos/components/VincularImovel";
import { EscreventeCampos, erroDoEscrevente, escreventeVazio, toEscrevente, type EscreventeState } from "@/processos/components/Escrevente";
import { linhasDoPagamento } from "@/processos/valores";
import {
  ComposicaoForm, Escolhas, SEED_GRANDE, composicaoVazia, toComposicao, validarComposicao, type ComposicaoState, type ErrosComposicao,
} from "@/processos/components/ComposicaoForm";
import { Alerta, Btn, Estados, FOCO, Field, INPUT, ListSkeleton, Meta, PAGE, TEXTAREA, campoProps, cx, useAoAbrir, useDebounced } from "@/processos/components/ui";

type Erros = ErrosComposicao & { escrevente?: string; imovel?: string; corretor?: string; parceiro?: string; comprador?: string; tel?: string; doc?: string; validade?: string };
type Passo = 1 | 2 | 3 | 4;

const reais = (c: number) => new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 }).format(c / 100);
const PASSOS: [Passo, string][] = [[1, "Imóvel"], [2, "Comprador"], [3, "Pagamento"], [4, "Conferir"]];

/** Which server field belongs to which field on screen. */
const CAMPO_DO_SERVIDOR: Record<string, keyof Erros> = {
  imovel_codigo: "imovel", comprador_nome: "comprador", comprador_telefone: "tel", comprador_documento: "doc", validade: "validade",
  banco: "banco", banco_texto: "bancoTexto", origem_financiamento: "origem", credito_aprovado_origem: "credito", valor_proposto_centavos: "valor", escrevente: "escrevente", corretor_parceiro_nome: "parceiro",
};
const ORDEM: [keyof Erros, string][] = [
  ["imovel", "np-imovel-busca"], ["corretor", "np-corretor"], ["parceiro", "np-parceiro"], ["comprador", "np-comprador"], ["tel", "p-tel"], ["doc", "p-doc"], ["valor", "np-pag-valor"], ["sinal", "np-pag-sinal"], ["sinalVenc", "np-pag-sinal-venc"],
  ["sinalData", "np-pag-sinal-data"], ["entradas", "np-pag-ent-0"], ["entradasMarco", "np-pag-ent-0-marco"], ["entradasData", "np-pag-ent-0-data"], ["banco", "np-pag-banco"], ["bancoTexto", "np-pag-banco-texto"], ["origem", "np-pag-origem"], ["credito", "np-pag-credito"], ["escrevente", "np-pag-escrevente-nome"], ["validade", "p-validade"],
];
/** The step a field lives in (a server refusal sends the person back to it). */
const PASSO_DO_CAMPO = (k: string): Passo => (k === "corretor" || k === "parceiro" ? 4 : k === "imovel" ? 1 : k === "comprador" || k === "tel" || k === "doc" ? 2 : 3);

const Opcional = ({ onClick, children }: { onClick: () => void; children: React.ReactNode }) => (
  <button type="button" onClick={onClick} className={cx("inline-flex min-h-11 items-center gap-2 rounded-md px-1 text-base font-medium text-primary hover:underline", FOCO)}>
    <Plus className="h-4 w-4" aria-hidden="true" />{children}
  </button>
);

/**
 * The credit question of the sale form ("Crédito já aprovado?") starts answered when the lead already recorded it, so the person is not asked twice:
 * `app_do_banco` (approved in the bank's own app) or `com_a_one` (approved through the agency). It is only a starting answer; the form's own answer wins.
 */
function creditoInicial(lead: NonNullable<Partial<EstadoProposta>["lead"]> | null): string {
  const credito = lead?.credito;
  if (!credito?.aprovado || !credito.origem) return "";
  return credito.origem === "banco" ? "app_do_banco" : "com_a_one";
}

export default function RegistrarProposta() {
  useAoAbrir("Nova proposta");
  useBreadcrumbTrail([{ label: "Processos", href: "/processos" }, { label: "Nova proposta" }]);
  const navigate = useNavigate();
  const eu = useEu();
  const staff = eu.data ? eu.data.papel !== "corretor" : false;
  const catalogo = useCatalogo();
  const registrar = useRegistrarProposta();
  const equipe = useEquipe(staff);
  const keyFor = useKeyFor();
  // Coming from a lead ("Fazer proposta"): the form starts filled from what the lead knows; the create command carries the lead and the server
  // links both in the same write (a proposal without its lead is refused).
  const lead = (useLocation().state as Partial<EstadoProposta> | null)?.lead ?? null;
  const sugerida = lead?.sugerida ?? null;
  const leadMudou = useCasoMudouNoServidor(lead?.id ?? "");
  const preenchido = useRef(false);

  const [passo, setPasso] = useState<Passo>(1);
  /** Set when a part is changed from the summary: "Continuar" then goes straight back to it. */
  const [aoConferir, setAoConferir] = useState(false);
  const titulo = useRef<HTMLHeadingElement>(null);
  const primeira = useRef(true);
  const [busca, setBusca] = useState(sugerida?.imovel_codigo ?? "");
  const termo = useDebounced(busca);
  const [imovel, setImovel] = useState<Imovel | null>(null);
  // Partner sale: the property is not in the list. The person either registers it on the spot or goes on without one (it can be attached later).
  const [semImovel, setSemImovel] = useState(false);
  const [cadastrando, setCadastrando] = useState(false);
  const imoveis = useImoveis(imovel ? "" : termo);
  const [corretorId, setCorretorId] = useState(sugerida?.corretor_id ?? "");
  const [comprador, setComprador] = useState(sugerida?.cliente_nome ?? lead?.nome ?? "");
  const [tel, setTel] = useState("");
  const [doc, setDoc] = useState("");
  const [maisComprador, setMaisComprador] = useState(false);
  const [comp, setComp] = useState<ComposicaoState>(() => ({ ...composicaoVazia(), credito: creditoInicial(lead), banco: lead?.credito?.banco ?? "", fgtsUsa: !!lead?.credito?.usa_fgts,
    clt: lead?.credito?.clt == null ? "" : lead.credito.clt ? "sim" : "nao", ...(lead?.forma === "financiado" ? { via: "financiamento_bancario" as const } : {}) }));
  const [escrevente, setEscrevente] = useState<EscreventeState>(escreventeVazio());
  const [comParceiro, setComParceiro] = useState(false);
  const [parceiro, setParceiro] = useState("");
  const [validade, setValidade] = useState("");
  const [obs, setObs] = useState("");
  const [comValidade, setComValidade] = useState(false);
  const [comObs, setComObs] = useState(false);
  const [erros, setErros] = useState<Erros>({});
  const [falha, setFalha] = useState<Falha | null>(null);
  // Dates the field itself rejects (the field hands the parent '' for those, the same as for "empty"): they block the submit.
  const datasComposicao = useRef<Record<string, boolean>>({});
  const validadeInvalida = useRef(false);
  // The offer is far from the property's list price: ask once, showing both values. `valorConfirmado` = the value the user vouched for.
  const [perguntarValor, setPerguntarValor] = useState(false);
  const [valorConfirmado, setValorConfirmado] = useState<number | null>(null);

  const corretores = (equipe.data ?? []).filter((m) => m.corretor && m.ativo);
  const euId = eu.data?.user_id ?? "";
  // The lead's broker comes from the Vista roster and often has no platform account: only an id the select can show is ever used or sent.
  const sugeridoValido = corretorId !== "" && corretores.some((m) => m.user_id === corretorId);
  const corretorSemAcesso = !!sugerida?.corretor_id && corretorId === sugerida.corretor_id && !sugeridoValido && equipe.data !== undefined;
  const corretorEfetivo = sugeridoValido ? corretorId : (corretores.some((m) => m.user_id === euId) ? euId : "");
  const nomeCorretor = corretores.find((m) => m.user_id === corretorEfetivo)?.nome;

  // The lead's property, once the search answers with exactly that code: chosen, and the form moves on to the buyer.
  useEffect(() => {
    const codigo = sugerida?.imovel_codigo;
    if (!codigo || preenchido.current || imovel || !imoveis.data) return;
    const achado = imoveis.data.find((i) => i.codigo === codigo);
    if (!achado) return;
    preenchido.current = true;
    setImovel(achado);
    setPasso(2);
  }, [sugerida, imovel, imoveis.data]);

  // A new step starts with its heading focused (screen readers say where they are) and the page at the top.
  useEffect(() => {
    if (primeira.current) { primeira.current = false; return; }
    titulo.current?.focus();
  }, [passo]);

  function escolherImovel(i: Imovel) {
    setImovel(i);
    setSemImovel(false);
    setCadastrando(false);
    ir(aoConferir ? 4 : 2);
  }
  function seguirSemImovel() {
    setImovel(null);
    setSemImovel(true);
    setCadastrando(false);
    ir(aoConferir ? 4 : 2);
  }

  function focar(e: Erros) {
    const alvo = ORDEM.find(([k]) => e[k]);
    if (alvo) requestAnimationFrame(() => document.getElementById(alvo[1])?.focus());
  }

  /** The problems of one step (the whole form is checked once more at the end). */
  function errosDo(p: Passo): Erros {
    const e: Erros = {};
    if (p === 1 && !imovel && !semImovel) e.imovel = "Escolha o imóvel da proposta.";
    if (p === 4 && staff && corretores.length > 0 && !corretorEfetivo) e.corretor = "Escolha o corretor da proposta.";
    if (p === 4 && comParceiro && !parceiro.trim()) e.parceiro = "Digite o nome do corretor parceiro.";
    if (p === 2) {
      if (!comprador.trim()) e.comprador = "Digite o nome do comprador.";
      if (tel && !toE164(tel)) e.tel = "O telefone está incompleto. Digite o DDD e o número.";
      if (doc && !isValidDocumento(doc)) e.doc = "O CPF ou CNPJ não confere. Confira os números.";
    }
    if (p === 3) {
      Object.assign(e, validarComposicao(comp, datasComposicao.current));
      const eEscrevente = comp.via === "escritura" ? erroDoEscrevente(escrevente) : null;
      if (eEscrevente) e.escrevente = eEscrevente;
      if (validadeInvalida.current) e.validade = "A data da validade não está certa. Use dia/mês/ano, a partir de hoje, por exemplo 25/12/2026.";
      else if (validade && validade < hojeIso()) e.validade = "A validade não pode ser uma data que já passou.";
    }
    return e;
  }

  function ir(p: Passo) {
    setErros({});
    setFalha(null);
    setPasso(p);
  }

  function continuar() {
    const e = errosDo(passo);
    setErros(e);
    if (Object.keys(e).length) return focar(e);
    ir(aoConferir ? 4 : ((passo + 1) as Passo));
  }
  function voltar() {
    if (aoConferir) return ir(4);
    if (passo === 1) return navigate(lead ? `/leads/${lead.id}` : "/processos");
    ir((passo - 1) as Passo);
  }
  function alterar(p: Passo) {
    setAoConferir(true);
    ir(p);
  }

  function enviar(valorJaConfirmado?: number) {
    setFalha(null);
    const e: Erros = { ...errosDo(1), ...errosDo(2), ...errosDo(3), ...errosDo(4) };
    setErros(e);
    if (Object.keys(e).length) {
      const k = Object.keys(e)[0]!;
      setPasso(PASSO_DO_CAMPO(k));
      return focar(e);
    }
    if (imovel && valorForaDaTabela(comp.valor, imovel.valor_tabela_centavos) && valorConfirmado !== comp.valor && valorJaConfirmado !== comp.valor) {
      setPerguntarValor(true);
      return;
    }
    setPerguntarValor(false);
    const body: Record<string, unknown> = {
      ...(lead?.id ? { caso_id: lead.id } : {}),
      ...(imovel ? { imovel_codigo: imovel.codigo } : {}),
      comprador_nome: comprador.trim(),
      forma: comp.via === "financiamento_bancario" ? "financiado" : "a_vista",
      composicao: toComposicao(comp),
      ...(validade ? { validade } : {}),
      ...(obs.trim() ? { condicoes: obs.trim() } : {}),
      ...(staff && corretorEfetivo ? { corretor_user_id: corretorEfetivo } : {}),
      ...(comParceiro && parceiro.trim() ? { corretor_parceiro_nome: parceiro.trim() } : {}),
      ...(tel ? { comprador_telefone: toE164(tel) } : {}),
      ...(doc ? { comprador_documento: doc } : {}),
      ...(comp.via === "escritura" && escrevente.codigo ? { escrevente: toEscrevente(escrevente) } : {}),     // cash only: a financed sale never carries it
    };
    registrar.mutate({ body, key: keyFor(body) }, {
      onSuccess: (r) => {
        if (!lead) return navigate(`/processos/${r.processo_id}`, { state: { mensagem: "Proposta registrada." } });
        // The server moved the lead in the same write: its case and its card in every list take the new state now. This is a READ of the
        // case, not a submit: the proposal is already saved; if it fails, its settle still refreshes the lists and the lead screen reads its own case.
        // noc-allow: silent-refusal — a re-read after the saved create, not a form submit; its failure falls back to the settle refetch + the lead screen's own read
        leadMudou.mutate();
        navigate(`/leads/${lead.id}`, { state: { mensagem: "Proposta registrada e ligada ao lead." } });
      },
      onError: (err) => {
        const f = falhaDoUsuario(err);
        setFalha(f);
        const dosCampos: Erros = {};
        for (const [chave, msg] of Object.entries(f?.campos ?? {})) {
          const k = CAMPO_DO_SERVIDOR[chave];
          if (k) (dosCampos as Record<string, string>)[k] = msg;
        }
        if (Object.keys(dosCampos).length) {
          setErros((x) => ({ ...x, ...dosCampos }));
          setPasso(PASSO_DO_CAMPO(Object.keys(dosCampos)[0]!));
          focar(dosCampos);
        }
      },
    });
  }

  const rotuloPasso = PASSOS.find(([n]) => n === passo)![1];
  const linhasValores = catalogo.data ? linhasDoPagamento(toComposicao(comp), catalogo.data) : [];

  return (
    <div className={cx("ws", PAGE, "!mx-0 !max-w-[560px] !space-y-5")}>
      <h1 className="text-[26px] font-bold leading-[1.1] sm:text-[30px]">Nova proposta</h1>
      <p className="sr-only" data-testid="progresso">{passo} de 4</p>
      <ol className="grid grid-cols-4 gap-1.5 text-sm text-muted-foreground" aria-label="Passos da proposta">
        {PASSOS.map(([n, nome]) => (
          <li key={n} aria-current={n === passo ? "step" : undefined} className={cx("rounded border-t-[6px] pt-1.5", n <= passo ? "border-primary" : "border-border", n <= passo && "font-semibold text-foreground")}>
            {nome}<span className="sr-only">{n < passo ? " (feito)" : n === passo ? " (agora)" : ""}</span>
          </li>
        ))}
      </ol>

      {!eu.data && eu.showSkeleton ? <ListSkeleton rows={2} /> : null}

      <form onSubmit={(ev) => { ev.preventDefault(); if (passo === 4) enviar(); else continuar(); }} noValidate className="grid gap-5">
        <h2 ref={titulo} tabIndex={-1} className="text-lg font-semibold outline-hidden">
          {passo === 1 ? "Qual é o imóvel?" : passo === 2 ? "Quem quer comprar?" : passo === 3 ? "Quanto a pessoa oferece?" : "Confira antes de registrar"}
          <span className="sr-only"> (passo {passo} de 4: {rotuloPasso})</span>
        </h2>

        {passo === 1 ? (
          <div className="space-y-6">
            {semImovel && !imovel ? (
              <div className="grid gap-3 rounded-md border border-border px-4 py-3" data-testid="sem-imovel">
                <span><strong className="block font-medium">Sem imóvel vinculado</strong><span className="text-sm text-muted-foreground">Você pode vincular o imóvel depois, na página da venda.</span></span>
                <div><Btn type="button" variant="outline" onClick={() => setSemImovel(false)}>Escolher um imóvel</Btn></div>
              </div>
            ) : cadastrando ? (
              <CadastrarImovel id="np-novo-imovel" onCadastrado={escolherImovel} onCancelar={() => setCadastrando(false)} />
            ) : (
            <Field id="np-imovel-busca" label="Imóvel" oculto erro={erros.imovel} hint={imovel ? undefined : "Digite o nome ou o código e escolha na lista."}>
              {imovel ? (
                <div className="flex items-center justify-between gap-3 rounded-md border border-border px-4 py-3">
                  <span className="min-w-0"><strong className="block truncate font-medium">{imovel.titulo}</strong><span className="text-sm text-muted-foreground">{imovel.codigo}{imovel.valor_tabela_centavos ? ` · ${brl(imovel.valor_tabela_centavos)}` : ""}</span></span>
                  <Btn type="button" variant="outline" onClick={() => { setImovel(null); setBusca(""); }}>Trocar</Btn>
                </div>
              ) : (
                <>
                  <div className="relative">
                    <Search className="pointer-events-none absolute left-3 top-3 h-5 w-5 text-muted-foreground" aria-hidden="true" />
                    <input {...campoProps("np-imovel-busca", erros.imovel, "dica")} className={cx(INPUT, "pl-10")} value={busca} onChange={(e) => setBusca(e.target.value)} autoComplete="off" />
                  </div>
                  {(
                    <Estados q={imoveis} skeletonRows={3} isEmpty={(d) => d.length === 0} vazio={<Meta>{termo.trim() ? `Nenhum imóvel à venda encontrado para “${termo.trim()}”.` : "Nenhum imóvel à venda cadastrado."}</Meta>}>
                      {(d) => (
                        <><ul className="mt-2 grid gap-3" aria-label="Imóveis encontrados">
                          {d.map((i) => <ImovelItem key={i.codigo} i={i} onEscolher={escolherImovel} />)}
                        </ul>
                        {d.length >= 20 ? <Meta className="mt-3" data-testid="imoveis-cheia">Mostrando só os primeiros 20 imóveis. Se o seu não está aqui, digite o nome ou o código para procurar.</Meta> : null}
                        </>
                      )}
                    </Estados>
                  )}
                </>
              )}
            </Field>
            )}
            {!imovel && !semImovel && !cadastrando ? (
              <div className="grid gap-3 border-t border-border pt-5" data-testid="imovel-fora-da-lista">
                <Meta>Venda em parceria ou imóvel que não aparece na lista?</Meta>
                <div className="flex flex-wrap gap-2">
                  <Btn type="button" variant="outline" onClick={() => setCadastrando(true)}>O imóvel não está na lista — cadastrar</Btn>
                  <Btn type="button" variant="outline" onClick={seguirSemImovel}>Seguir sem imóvel</Btn>
                </div>
              </div>
            ) : null}
          </div>
        ) : null}

        {passo === 2 ? (
          <div className="space-y-5">
            <Field id="np-comprador" label="Nome do comprador" oculto erro={erros.comprador}>
              <input {...campoProps("np-comprador", erros.comprador)} placeholder="Nome do comprador" className={INPUT} value={comprador} maxLength={120} autoComplete="off" onChange={(e) => setComprador(e.target.value)} />
            </Field>
            {maisComprador || tel || doc ? (
              <div className={cx("grid gap-4 sm:grid-cols-2", SEED_GRANDE)}>
                <MaskedInput id="p-tel" label="Celular do comprador" kind="tel" value={tel} onChange={setTel} error={erros.tel} />
                <MaskedInput id="p-doc" label="CPF ou CNPJ do comprador" kind="doc" value={doc} onChange={setDoc} error={erros.doc} />
              </div>
            ) : <Opcional onClick={() => setMaisComprador(true)}>Adicionar celular e CPF</Opcional>}
          </div>
        ) : null}

        {passo === 3 ? (
          <div className="space-y-6">
            {catalogo.data ? (
              <ComposicaoForm id="np-pag" value={comp} onChange={(c) => { setComp(c); setPerguntarValor(false); if (c.via !== "escritura") setEscrevente(escreventeVazio()); }} erros={erros} catalogo={catalogo.data} datasInvalidas={datasComposicao} guiado valorTabela={imovel?.valor_tabela_centavos}
                extraDetalhesAberto={comValidade || comObs || !!validade || !!obs || !!erros.validade}
                extraDetalhes={
                  <div className="flex flex-wrap items-start gap-x-6 border-t border-border pt-4">
                    {comValidade ? (
                      <div className={SEED_GRANDE}><DateField id="p-validade" label="A proposta vale até" value={validade} onChange={setValidade} min={hojeIso()} error={erros.validade}
                        onValidityChange={(inv) => { validadeInvalida.current = inv; }} /></div>
                    ) : <div><Opcional onClick={() => setComValidade(true)}>Adicionar validade da proposta</Opcional></div>}
                    {comObs ? (
                      <Field id="p-obs" label="Observações">
                        <textarea id="p-obs" className={TEXTAREA} rows={3} maxLength={2000} value={obs} onChange={(e) => setObs(e.target.value)} />
                      </Field>
                    ) : <div><Opcional onClick={() => setComObs(true)}>Adicionar observação</Opcional></div>}
                  </div>
                } />
            ) : catalogo.showSkeleton ? <ListSkeleton rows={2} /> : <Alerta>Não consegui carregar as opções de pagamento. Atualize a página e tente de novo.</Alerta>}
            {catalogo.data && comp.via === "escritura" ? <EscreventeCampos id="np-pag" value={escrevente} onChange={setEscrevente} catalogo={catalogo.data} erro={erros.escrevente} /> : null}
          </div>
        ) : null}

        {passo === 4 ? (
          <div className="space-y-6">
            <dl className="ws-shadow rounded-2xl border border-border p-5" data-testid="conferir">
              {([
                ["Imóvel", imovel ? <>{imovel.titulo}<span className="sr-only"> {imovel.codigo}</span></> : <>Sem imóvel vinculado</>],
                ["Comprador", <>{comprador}{tel || doc ? <span className="block text-sm font-normal text-muted-foreground">{[tel, doc].filter(Boolean).join(" · ")}</span> : null}</>],
                ["Oferta", <>{comp.valor != null ? reais(comp.valor) : "—"}</>],
                ["Pagamento", <>{comp.via === "financiamento_bancario" ? "Financiado" : "À vista"}{validade ? <span className="block text-sm font-normal text-muted-foreground">vale até {fData(validade)}</span> : null}{obs.trim() ? <span className="block text-sm font-normal text-muted-foreground">{obs.trim()}</span> : null}</>],
                ...(comp.via === "financiamento_bancario" ? [["Banco (agente financeiro)", <>{nomeDoBanco(comp.banco, comp.bancoTexto, catalogo.data?.bancos) ?? "—"}</>] as [string, React.ReactNode]] : []),
                ...linhasValores.map((l) => [l.rotulo, <>{l.valor}{l.quando ? <span className="block text-sm font-normal text-muted-foreground">{l.quando}</span> : null}</>] as [string, React.ReactNode]),
                ...(comp.via === "escritura" && escrevente.codigo ? [["Escrevente", <>{escrevente.codigo === "outro" ? escrevente.nome.trim() : (catalogo.data?.escreventes ?? []).find((o) => o.valor === escrevente.codigo)?.rotulo}</>] as [string, React.ReactNode]] : []),
                ...(staff && nomeCorretor ? [["Corretor", <>{nomeCorretor}</>] as [string, React.ReactNode]] : []),
              ] as [string, React.ReactNode][]).map(([rotulo, valor]) => (
                <div key={rotulo} className="flex justify-between gap-4 border-b border-border py-[9px] last:border-0">
                  <dt className="text-muted-foreground">{rotulo}</dt><dd className="min-w-0 text-right font-semibold [overflow-wrap:anywhere]">{valor}</dd>
                </div>
              ))}
            </dl>
            {staff ? (
              <Escolhas id="np-corretor" legenda="Corretor da proposta" value={corretorEfetivo} onChange={setCorretorId} erro={erros.corretor}
                opcoes={corretores.map((m) => ({ valor: m.user_id, rotulo: m.nome }))} />
            ) : null}
            {staff && corretorSemAcesso ? (
              <p className="text-sm text-muted-foreground" data-testid="corretor-sem-acesso">
                O corretor do lead{sugerida?.corretor_nome ? ` (${sugerida.corretor_nome})` : ""} não tem acesso à plataforma. Escolha quem acompanha a venda.
              </p>
            ) : null}
            <div className="space-y-3">
              <label className="flex min-h-11 items-center gap-3 font-medium">
                <input type="checkbox" className="h-5 w-5 accent-primary" checked={comParceiro} onChange={(e) => { setComParceiro(e.target.checked); if (!e.target.checked) setParceiro(""); }} />
                Tem corretor parceiro
              </label>
              {comParceiro ? (
                <Field id="np-parceiro" label="Nome do corretor parceiro" erro={erros.parceiro}>
                  <input {...campoProps("np-parceiro", erros.parceiro)} className={INPUT} value={parceiro} maxLength={120} autoComplete="off" onChange={(e) => setParceiro(e.target.value)} />
                </Field>
              ) : null}
            </div>
            {falha ? <Alerta>{falha.mensagem}</Alerta> : null}
            {perguntarValor && comp.valor && imovel?.valor_tabela_centavos ? (
              <ConfirmarValor valor={comp.valor} tabela={imovel.valor_tabela_centavos}
                onConfirmar={() => { setValorConfirmado(comp.valor); enviar(comp.valor ?? undefined); }}
                onCorrigir={() => { setPerguntarValor(false); alterar(3); requestAnimationFrame(() => document.getElementById("np-pag-valor")?.focus()); }} />
            ) : null}
          </div>
        ) : null}

        <div className="flex flex-wrap gap-2">
          {passo === 1 && !aoConferir ? (
            <Link to={lead ? `/leads/${lead.id}` : "/processos"} className="inline-flex min-h-[46px] items-center rounded-[11px] border border-border bg-background px-[18px] font-semibold transition hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55">Voltar</Link>
          ) : (
            <Btn type="button" variant="outline" onClick={voltar}>Voltar</Btn>
          )}
          {passo === 4 ? (
            <Btn type="submit" variant="primary" busy={registrar.isPending} disabled={!catalogo.data || perguntarValor}>{registrar.isPending ? "Registrando…" : "Registrar proposta"}</Btn>
          ) : passo === 1 && !imovel && !semImovel ? null : (
            <Btn type="submit" variant="primary">{aoConferir ? "Voltar ao resumo" : "Continuar"}</Btn>
          )}
        </div>
        {Object.values(erros).some(Boolean) ? <Meta>Corrija o que está marcado para continuar.</Meta> : null}
      </form>
    </div>
  );
}
