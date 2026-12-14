/**
 * "Novo lead": the button of the Leads screens and the kit's side drawer behind it. FEW fields, plain words: name, cell phone, where it came
 * from (the sources come from the server, portals and Meta first, the others one tap away), and two optional things (the property code,
 * the broker). A refusal is written inside the drawer and what was typed stays. A person who already has an open case is NOT an error: the
 * drawer closes and the person is taken to that lead, with a sentence saying so.
 */
import { useEffect, useId, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { MaskedInput, toE164 } from "@noctusai/lib/inputs";
import { RecusaDoFormulario } from "@noctusai/lib/components";
import { focarPrimeiroInvalido, useRecusaDoFormulario } from "@noctusai/lib/form-refusal";

import { falhaDoUsuario } from "@/processos/errors";
import { SEED_GRANDE } from "@/processos/components/ComposicaoForm";
import { Gaveta } from "@/processos/components/Gaveta";
import { Alerta, Btn, Field, INPUT, Meta, campoProps, cx } from "@/processos/components/ui";
import { useCorretores } from "../hooks";
import { captadorSugerido, useImovelFicha } from "../ficha";
import { useCriarLead, useOrigensLead, type OrigemLead } from "../novoLead";
import { erroDoMomento, instanteDe, momentoDe, type Momento } from "../datas";
import { CampoMomento } from "./CampoMomento";

const BOTAO = "min-h-[46px] rounded-[11px] border px-[18px] font-semibold transition hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55";
export const JA_ATENDIDO = "Esta pessoa já está em atendimento. Aqui está o lead dela.";

interface Erros { nome?: string; tel?: string; origem?: string; codigo?: string; corretor?: string; chegou?: string }

/** A refusal that names no field but is about one (the server's own codes). */
const CAMPO_DO_CODIGO: Record<string, keyof Erros> = { origem_invalida: "origem", imovel_invalido: "codigo", corretor_invalido: "corretor" };
/** The wire name the server uses for each field of the body -> the field of this form (a 422 `campos[].chave`). */
const CAMPO_DO_SERVIDOR: Record<string, keyof Erros> = { nome: "nome", telefone: "tel", origem: "origem", imovel_codigo: "codigo", corretor_id: "corretor", chegou_em: "chegou" };

export function GavetaNovoLead({ aoFechar, aoCriado }: { aoFechar: () => void; aoCriado: (nome: string) => void }) {
  const formId = `novo-lead-${useId().replace(/:/g, "")}`;
  const navigate = useNavigate();
  const origens = useOrigensLead();
  const corretores = useCorretores();
  const criar = useCriarLead();
  const [nome, setNome] = useState("");
  const [tel, setTel] = useState("");
  const [origem, setOrigem] = useState("");
  const [maisOrigens, setMaisOrigens] = useState(false);
  const [codigo, setCodigo] = useState("");
  const [corretor, setCorretor] = useState("");
  const [corretorTocado, setCorretorTocado] = useState(false);
  // "Chegou em": now, unless the lead is being typed in late. Sent only when the person changed it (else the server's now is the arrival).
  const [chegouInicial] = useState<Momento>(() => momentoDe(new Date()));
  const [chegou, setChegou] = useState<Momento>(chegouInicial);
  const [chegouInvalido, setChegouInvalido] = useState(false);
  const chegouMudou = chegouInvalido || chegou.dia !== chegouInicial.dia || chegou.hora !== chegouInicial.hora;
  const [erros, setErros] = useState<Erros>({});
  // A server refusal (the seed's form-refusal organ): the sentence at the top of the drawer (it scrolls itself into view: the body scrolls and
  // the button sits at the bottom) and each field the server named, marked; the first marked field takes the focus.
  const recusa = useRecusaDoFormulario();
  const falha = recusa.recusa;
  const errosDoServidor = useMemo(() => {
    const marcados: Erros = {};
    for (const [chave, msg] of Object.entries(falha?.campos ?? {})) {
      const campo = CAMPO_DO_SERVIDOR[chave.split(".")[0]];
      if (campo) marcados[campo] = msg;
    }
    const doCodigo = falha?.codigo ? CAMPO_DO_CODIGO[falha.codigo] : undefined;
    if (doCodigo && !marcados[doCodigo]) marcados[doCodigo] = falha!.mensagem;
    return marcados;
  }, [falha]);
  useEffect(() => {
    if (falha && Object.keys(errosDoServidor).length) requestAnimationFrame(() => focarPrimeiroInvalido());
  }, [falha, errosDoServidor]);

  // Once a known property is named, its captador is suggested as the broker: optional, changeable, never imposed over a choice the person made.
  const imovel = useImovelFicha(codigo);
  const captador = imovel.data?.conhecido ? captadorSugerido(imovel.data.captador) : null;
  const naLista = captador && (corretores.data ?? []).some((c) => c.id === captador.id) ? captador : null;
  const corretorFinal = corretorTocado ? corretor : corretor || naLista?.id || "";

  const lista = origens.data ?? [];
  const destaque = useMemo(() => lista.filter((o) => o.destaque), [lista]);
  const outras = useMemo(() => lista.filter((o) => !o.destaque), [lista]);
  // The one chosen from "the others" stays visible even when that list is folded.
  const escolhidaOutra = outras.find((o) => o.slug === origem);
  const erro = (k: keyof Erros) => erros[k] ?? errosDoServidor[k];
  const sujo = !!(nome.trim() || tel || origem || codigo.trim() || corretor);

  function enviar() {
    const e: Erros = {};
    if (!nome.trim()) e.nome = "Digite o nome do cliente.";
    if (!tel || !toE164(tel)) e.tel = "Digite o celular com DDD.";
    if (!origem) e.origem = "Escolha de onde o lead veio.";
    const eChegou = chegouInvalido ? null : chegouMudou ? erroDoMomento(chegou) : null;
    if (eChegou) e.chegou = eChegou;
    if (chegouInvalido) e.chegou = undefined;
    setErros(e);
    if (Object.values(e).some(Boolean) || chegouInvalido) {
      const alvo = e.nome ? "nl-nome" : e.tel ? "nl-tel" : null;
      if (alvo) requestAnimationFrame(() => document.getElementById(alvo)?.focus());
      return;
    }
    recusa.limpar();
    criar.enviar(
      { nome: nome.trim(), telefone: toE164(tel)!, origem, ...(codigo.trim() ? { imovel_codigo: codigo.trim() } : {}), ...(corretorFinal ? { corretor_id: corretorFinal } : {}), ...(chegouMudou ? { chegou_em: instanteDe(chegou)! } : {}) },
      {
        onSuccess: (r) => {
          aoFechar();
          if (r.reentrada) navigate(`/leads/${r.caso_id}`, { state: { mensagem: JA_ATENDIDO } });
          else aoCriado(r.caso.cliente.nome || nome.trim());
        },
        // The product's own wording (code -> sentence) is the sentence; the organ reads which fields the server named.
        onError: (err) => { recusa.registrar(err, { mensagem: falhaDoUsuario(err)?.mensagem }); },
      },
    );
  }

  const opcao = (o: OrigemLead) => (
    <button key={o.slug} type="button" role="radio" aria-checked={origem === o.slug} onClick={() => { setOrigem(o.slug); setErros((x) => ({ ...x, origem: undefined })); }}
      className={cx(BOTAO, "flex w-full items-center justify-between text-left", origem === o.slug ? "border-primary bg-primary/[0.13]" : "border-border bg-background")}>
      <span>{o.label}</span>{origem === o.slug ? <span aria-hidden="true">✓</span> : null}
    </button>
  );

  return (
    <Gaveta aberta aoFechar={aoFechar} titulo="Novo lead" sujo={sujo} formId={formId} principal="Salvar lead" ocupado={criar.isPending}>
      <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <RecusaDoFormulario recusa={falha} id="falha-gaveta" />
        <Field id="nl-nome" label="Nome do cliente" erro={erro("nome")}>
          <input {...campoProps("nl-nome", erro("nome"))} className={INPUT} value={nome} maxLength={120} autoComplete="off" onChange={(e) => setNome(e.target.value)} />
        </Field>
        <div className={SEED_GRANDE}>
          <MaskedInput id="nl-tel" label="Celular com DDD" kind="tel" value={tel} onChange={setTel} error={erro("tel")} />
        </div>
        <div className="grid gap-[7px] font-semibold">
          <span id="nl-origem-q">De onde veio?</span>
          {origens.showSkeleton ? <Meta>Carregando as opções…</Meta> : null}
          {origens.isError ? <Alerta>Não consegui carregar as opções. Feche e abra de novo.</Alerta> : null}
          <div role="radiogroup" aria-labelledby="nl-origem-q" className="grid gap-2">
            {destaque.map(opcao)}
            {maisOrigens ? outras.map(opcao) : escolhidaOutra ? opcao(escolhidaOutra) : null}
          </div>
          {outras.length && !maisOrigens ? (
            <button type="button" onClick={() => setMaisOrigens(true)} className="min-h-11 self-start font-semibold text-primary underline">Ver outras origens</button>
          ) : null}
          {erro("origem") ? <p role="alert" className="font-normal text-destructive">{erro("origem")}</p> : null}
        </div>
        <Field id="nl-codigo" label="Código do imóvel (se souber)" hint="Pode deixar em branco." erro={erro("codigo")}>
          <input {...campoProps("nl-codigo", erro("codigo"), "dica")} className={INPUT} value={codigo} maxLength={60} autoComplete="off" onChange={(e) => setCodigo(e.target.value)} />
        </Field>
        <Field id="nl-corretor" label="Corretor (se já souber)" erro={erro("corretor")} hint={naLista && corretorFinal === naLista.id && !corretorTocado ? `Sugerido: ${naLista.nome}, captador do imóvel. Pode trocar ou deixar em branco.` : "Pode deixar em branco. Depois dá para escolher."}>
          <select {...campoProps("nl-corretor", erro("corretor"), "dica")} className={INPUT} value={corretorFinal} onChange={(e) => { setCorretor(e.target.value); setCorretorTocado(true); }}>
            <option value="">Escolher depois</option>
            {(corretores.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
          </select>
        </Field>
        <CampoMomento id="nl-chegou" rotuloDia="Chegou em" rotuloHora="Hora" valor={chegou} erro={erro("chegou")}
          dica="Já vem com agora. Se o lead chegou antes, troque o dia e a hora."
          aoValidade={setChegouInvalido} aoMudar={(v) => { setChegou(v); setErros((x) => ({ ...x, chegou: undefined })); }} />
        <p className="sr-only" aria-live="polite">{criar.isPending ? "Salvando o lead" : ""}</p>
      </form>
    </Gaveta>
  );
}

/** The page-shell button: it opens the drawer; the page keeps the "lead cadastrado" sentence. */
export function BotaoNovoLead({ aoClicar }: { aoClicar: () => void }) {
  return <Btn type="button" variant="primary" onClick={aoClicar}>Novo lead</Btn>;
}
