/**
 * "O que fazer agora": every button on a case comes from the server's `passos_possiveis` (rotulo, what it asks for, where each
 * answer goes, what blocks it). The screen invents no action, no label, no option. `montarCorpo` builds the request body exactly
 * as the API expects: `{trilha?, data?, motivo?, composicao?, <raiz>}`; `expected_version` is added by the command hook.
 */
import { useId, useRef, useState } from "react";
import { toast } from "sonner";

import { DateField, MoneyInput } from "@noctusai/lib/inputs";

import { falhaDoUsuario } from "../errors";
import { useMinuta, useRodar } from "../hooks";
import type { Catalogo, Composicao, Passo, Pede } from "../types";
import {
  ComposicaoForm, MSG_DATA_INVALIDA, composicaoVazia, deComposicao, temErros, toComposicao, validarComposicao, SEED_GRANDE,
  type ComposicaoState, type DatasInvalidasRef, type ErrosComposicao,
} from "./ComposicaoForm";
import { ConfirmarValor, valorForaDaTabela } from "./ConfirmarValor";
import { EnviarContrato } from "./EnviarContrato";
import { Alerta, Btn, Field, INPUT, Meta, TEXTAREA, campoProps, cx } from "./ui";

export type Valores = Record<string, unknown>;

const vazio = (v: unknown): boolean => v === undefined || v === null || v === "";

/** The body of `POST /{id}/comandos/{comando}` (without `expected_version`): each answer goes where its `onde` says. */
export function montarCorpo(passo: Passo, valores: Valores): Record<string, unknown> {
  const body: Record<string, unknown> = {};
  if (passo.trilha) body.trilha = passo.trilha;
  const data: Record<string, unknown> = {};
  for (const p of passo.pede) {
    // `padrao`: the server's own default (e.g. the latest contract version) goes out silently when the user typed nothing.
    const v = vazio(valores[p.chave]) ? p.padrao : valores[p.chave];
    if (vazio(v)) continue;
    if (p.onde === "data") data[p.chave] = v;
    else if (p.onde === "motivo") body.motivo = v;
    else body[p.chave] = v;
  }
  if (Object.keys(data).length) body.data = data;
  return body;
}

/** Steps that need a contract file to exist (the server blocks them with "Envie primeiro o arquivo do contrato."). */
const ARQUIVO_DO_CONTRATO = new Set(["minuta_enviada_para_aprovacao", "minuta_aprovada"]);

const idDe = (prefixo: string, chave: string) => `${prefixo}-${chave}`;

function CampoPede({ pede, prefixo, valor, onChange, erro, catalogo, composicaoInicial, erroComposicao, datas, datasComposicao }: {
  pede: Pede;
  prefixo: string;
  valor: unknown;
  onChange: (v: unknown) => void;
  erro?: string;
  catalogo: Catalogo | undefined;
  composicaoInicial?: Composicao | null;
  erroComposicao?: ErrosComposicao;
  /** Which plain date fields hold a text the field rejects (by `chave`); read at submit. */
  datas: Record<string, boolean>;
  datasComposicao: DatasInvalidasRef;
}) {
  const id = idDe(prefixo, pede.chave);
  const rotulo = pede.obrigatorio ? pede.rotulo : `${pede.rotulo} (se quiser)`;
  switch (pede.tipo) {
    case "valor":
      return <div className={SEED_GRANDE}><MoneyInput id={id} label={rotulo} value={(valor as number | null) ?? null} onChange={onChange} error={erro} /></div>;
    case "data":
      return <div className={SEED_GRANDE}><DateField id={id} label={rotulo} value={(valor as string) ?? ""} onChange={onChange} error={erro}
        onValidityChange={(inv) => { datas[pede.chave] = inv; }} /></div>;
    case "instante":
      return (
        <Field id={id} label={rotulo} erro={erro}>
          <input {...campoProps(id, erro)} type="datetime-local" className={INPUT}
            onChange={(e) => onChange(e.target.value ? new Date(e.target.value).toISOString() : "")} />
        </Field>
      );
    case "inteiro":
      return (
        <Field id={id} label={rotulo} erro={erro}>
          <input {...campoProps(id, erro)} type="number" inputMode="numeric" step={1} className={INPUT} value={(valor as number | undefined) ?? ""}
            onChange={(e) => onChange(e.target.value === "" ? "" : Math.trunc(Number(e.target.value)))} />
        </Field>
      );
    case "booleano":
      return (
        <fieldset className="space-y-1" aria-describedby={erro ? `${id}-erro` : undefined}>
          <legend className="text-lg font-semibold">{rotulo}</legend>
          {([[true, "Sim"], [false, "Não"]] as const).map(([v, l]) => (
            <label key={l} className="mr-8 inline-flex min-h-12 items-center gap-3 text-lg">
              <input id={v ? id : undefined} type="radio" name={id} className="h-6 w-6" checked={valor === v} onChange={() => onChange(v)} />{l}
            </label>
          ))}
          {erro ? <p id={`${id}-erro`} role="alert" className="text-base font-medium">{erro}</p> : null}
        </fieldset>
      );
    case "enum":
      return (
        <Field id={id} label={rotulo} erro={erro}>
          <select {...campoProps(id, erro)} className={INPUT} value={(valor as string) ?? ""} onChange={(e) => onChange(e.target.value)}>
            <option value="">Escolha…</option>
            {(pede.opcoes ?? []).map((o) => <option key={o.valor} value={o.valor}>{o.rotulo}</option>)}
          </select>
        </Field>
      );
    case "composicao":
      return catalogo ? (
        <fieldset className="space-y-3">
          <legend className="text-lg font-semibold">{rotulo}</legend>
          <ComposicaoForm id={id} value={(valor as ComposicaoState) ?? (composicaoInicial ? deComposicao(composicaoInicial) : composicaoVazia())}
            onChange={onChange} erros={erroComposicao ?? {}} catalogo={catalogo} datasInvalidas={datasComposicao} />
        </fieldset>
      ) : <Meta>Carregando as opções…</Meta>;
    default:
      return (
        <Field id={id} label={rotulo} erro={erro}>
          {pede.onde === "motivo"
            ? <textarea {...campoProps(id, erro)} className={TEXTAREA} rows={3} value={(valor as string) ?? ""} onChange={(e) => onChange(e.target.value)} />
            : <input {...campoProps(id, erro)} className={INPUT} value={(valor as string) ?? ""} onChange={(e) => onChange(e.target.value)} />}
        </Field>
      );
  }
}

/**
 * One server-offered action. No questions => the button runs it (a `perigo` one asks "tem certeza?" first). With questions =>
 * the button opens them right under it; the first wrong field gets the focus, a refusal stays next to the button.
 */
export function PassoBotao({ passo, processoId, prefixo, destaque, catalogo, composicaoInicial, valorTabela, onFeito }: {
  passo: Passo;
  processoId: string;
  prefixo: string;
  destaque?: boolean;
  catalogo?: Catalogo;
  composicaoInicial?: Composicao | null;
  /** The property's list price: an offer far from it is confirmed once, in words, before it is sent. */
  valorTabela?: number | null;
  /**
   * Called with the "Pronto: ..." sentence when the step went through. The button may unmount right after (the case moved on and the
   * step left the list), so the confirmation must be shown by a parent that stays; this component also shows a toast.
   */
  onFeito?: (mensagem: string) => void;
}) {
  const rodar = useRodar(processoId);
  const base = `${useId().replace(/:/g, "")}-${prefixo}`;
  const [aberto, setAberto] = useState(false);
  const [valores, setValores] = useState<Valores>({});
  const [erros, setErros] = useState<Record<string, string>>({});
  const [errosComp, setErrosComp] = useState<ErrosComposicao>({});
  const [feito, setFeito] = useState<string | null>(null);
  // Typed dates the field itself rejects: read at submit, so such a date blocks the step instead of being dropped.
  const datas = useRef<Record<string, boolean>>({});
  const datasComposicao = useRef<Record<string, boolean>>({});
  // The offer is far from the list price: ask once. `valorConfirmado` is the value the user said is right.
  const [perguntarValor, setPerguntarValor] = useState(false);
  const [valorConfirmado, setValorConfirmado] = useState<number | null>(null);
  const alertaRef = useRef<HTMLDivElement>(null);
  const perigo = passo.tipo === "perigo";
  // What the user fills in: everything the server asks EXCEPT what it already answered with a `padrao`.
  // A counter-proposal asks the form of payment ONCE, inside the composition ("Financiamento no banco" / "À vista"). A `forma`
  // question next to it would be the same question twice; it is never drawn, its answer follows the composition (see `enviar`).
  const temComposicao = passo.pede.some((p) => p.tipo === "composicao");
  const pedeForma = temComposicao && passo.pede.some((p) => p.chave === "forma");
  const perguntas = passo.pede.filter((p) => (p.padrao === undefined || p.padrao === null) && !(temComposicao && p.chave === "forma"));
  // The server's `confirmar` sentence wins; a dangerous step without one still asks once, in words.
  const frase = passo.confirmar || (perigo ? "Tem certeza? Esta ação não tem volta fácil." : null);
  const precisaAbrir = perguntas.length > 0 || !!frase;
  const bloqueado = passo.bloqueado;
  // Blocked only because the contract FILE is missing => the button itself becomes "Enviar contrato" (pick, send, register: one action).
  const procuraArquivo = !!bloqueado && ARQUIVO_DO_CONTRATO.has(passo.comando);
  const minuta = useMinuta(processoId, procuraArquivo);
  const semArquivo = procuraArquivo && !!minuta.data && minuta.data.versoes.length === 0;
  const campos = { ...erros, ...(rodar.falha?.campos ?? {}) };

  function focarPrimeiroErro(chaves: string[]) {
    const primeira = chaves[0];
    if (!primeira) return;
    requestAnimationFrame(() => document.getElementById(idDe(base, primeira))?.focus());
  }

  function enviar(valorJaConfirmado?: number) {
    setFeito(null);
    const novos: Record<string, string> = {};
    let comp: ErrosComposicao = {};
    const v: Valores = { ...valores };
    let forma: string | undefined;
    let foraDaTabela: number | null = null;
    for (const p of perguntas) {
      if (p.tipo === "composicao") {
        const st = (valores[p.chave] as ComposicaoState | undefined) ?? (composicaoInicial ? deComposicao(composicaoInicial) : composicaoVazia());
        comp = validarComposicao(st, datasComposicao.current);
        if (temErros(comp)) novos[p.chave] = "Confira os dados do pagamento.";
        else {
          v[p.chave] = toComposicao(st);
          // A server that still lists a `forma` question next to the composition needs its answer: it follows the composition (when the
          // user switched financed <-> cash). A server that does not list it derives the form of payment from `saldo.via` itself (rev7).
          if (pedeForma && composicaoInicial && st.via !== composicaoInicial.saldo.via) forma = st.via === "financiamento_bancario" ? "financiado" : "a_vista";
          // A value the user typed now (not the one already on the table) that is far from the list price is confirmed once.
          if (st.valor !== composicaoInicial?.valor_proposto_centavos && valorForaDaTabela(st.valor, valorTabela)
            && valorConfirmado !== st.valor && valorJaConfirmado !== st.valor) foraDaTabela = st.valor;
        }
      } else if (p.tipo === "data" && datas.current[p.chave]) {
        novos[p.chave] = MSG_DATA_INVALIDA;
      } else if (p.obrigatorio && vazio(valores[p.chave])) {
        novos[p.chave] = p.tipo === "enum" || p.tipo === "booleano" ? "Escolha uma opção." : "Preencha este campo.";
      }
    }
    setErros(novos);
    setErrosComp(comp);
    if (Object.keys(novos).length) {
      const primeira = Object.keys(novos)[0]!;
      const composicao = perguntas.find((p) => p.chave === primeira)?.tipo === "composicao";
      requestAnimationFrame(() => {
        const alvo = composicao
          ? (Object.keys(comp)[0] ? document.getElementById(`${idDe(base, primeira)}-${compId(Object.keys(comp)[0]!)}`) : null)
          : document.getElementById(idDe(base, primeira));
        alvo?.focus();
      });
      return;
    }
    if (foraDaTabela !== null) {
      setPerguntarValor(true);
      return;
    }
    setPerguntarValor(false);
    rodar.run(passo.comando, { ...montarCorpo(passo, v), ...(forma ? { forma } : {}) }, {
      onSuccess: () => {
        setAberto(false);
        setValores({});
        setValorConfirmado(null);
        const msg = `Pronto: ${passo.rotulo.toLowerCase()}.`;
        setFeito(msg);
        toast.success(msg);
        onFeito?.(msg);
      },
      onError: (e) => {
        const f = falhaDoUsuario(e);
        const chaves = Object.keys(f?.campos ?? {});
        if (chaves.length) focarPrimeiroErro(chaves);
        else alertaRef.current?.focus();
      },
    });
  }

  const clicar = () => (precisaAbrir ? setAberto((x) => !x) : enviar());
  const compPergunta = perguntas.find((p) => p.tipo === "composicao");
  const compAtual = compPergunta ? ((valores[compPergunta.chave] as ComposicaoState | undefined) ?? (composicaoInicial ? deComposicao(composicaoInicial) : composicaoVazia())) : null;
  const classeBotao = destaque ? "min-h-16 w-full text-xl font-bold sm:w-auto" : "w-full sm:w-auto";
  const variante = perigo ? "outline" : destaque || passo.tipo === "principal" ? "primary" : "outline";

  if (semArquivo) {
    return <EnviarContrato processoId={processoId} rotulo="Enviar contrato" destaque={destaque} explicacao="O contrato ainda não tem arquivo. Escolha o arquivo no seu aparelho; eu envio e registro a versão." onFeito={onFeito} />;
  }

  return (
    <div className="space-y-3">
      <Btn
        type="button"
        variant={variante as never}
        className={cx(classeBotao, perigo && "border-destructive")}
        aria-disabled={bloqueado ? true : undefined}
        aria-describedby={bloqueado ? `${base}-bloq` : undefined}
        aria-expanded={precisaAbrir ? aberto : undefined}
        busy={rodar.isPending && !aberto}
        onClick={bloqueado ? undefined : clicar}
      >
        {passo.rotulo}
      </Btn>
      {bloqueado ? <p id={`${base}-bloq`} className="text-lg">{bloqueado}</p> : null}
      {passo.aal2 && !bloqueado ? <Meta>Para confirmar, vamos pedir o código de 6 números do aplicativo de segurança do seu celular.</Meta> : null}

      {aberto && !bloqueado ? (
        <form
          noValidate
          aria-label={passo.rotulo}
          className="space-y-4 rounded-xl border-2 border-foreground/30 bg-background p-4"
          onSubmit={(e) => { e.preventDefault(); enviar(); }}
        >
          {frase ? <p className="text-lg font-semibold">{frase}</p> : null}
          {perguntas.map((p) => (
            <CampoPede key={p.chave} pede={p} prefixo={base} valor={valores[p.chave]} erro={campos[p.chave]} catalogo={catalogo}
              composicaoInicial={composicaoInicial} erroComposicao={errosComp} datas={datas.current} datasComposicao={datasComposicao}
              onChange={(v) => { setValores((x) => ({ ...x, [p.chave]: v })); setErros((x) => ({ ...x, [p.chave]: "" })); setPerguntarValor(false); }} />
          ))}
          {perguntarValor && compAtual?.valor && valorTabela ? (
            <ConfirmarValor valor={compAtual.valor} tabela={valorTabela}
              onConfirmar={() => { setValorConfirmado(compAtual.valor); enviar(compAtual.valor ?? undefined); }}
              onCorrigir={() => { setPerguntarValor(false); requestAnimationFrame(() => document.getElementById(`${idDe(base, compPergunta!.chave)}-valor`)?.focus()); }} />
          ) : null}
          <div className="flex flex-wrap gap-3">
            <Btn type="submit" variant="primary" busy={rodar.isPending} disabled={perguntarValor}>{passo.confirmar ? "Sim, confirmar" : perigo ? `Sim, ${passo.rotulo.toLowerCase()}` : "Confirmar"}</Btn>
            <Btn type="button" variant="outline" onClick={() => { setAberto(false); setErros({}); setPerguntarValor(false); rodar.limpar(); }}>{frase ? "Voltar" : "Cancelar"}</Btn>
          </div>
        </form>
      ) : null}

      <div ref={alertaRef} tabIndex={-1} className="outline-hidden">
        {rodar.falha ? (
          <Alerta onAtualizar={rodar.falha.desatualizado ? rodar.atualizar : undefined}>{rodar.falha.mensagem}</Alerta>
        ) : null}
      </div>
      {feito ? <p role="status" className="text-lg font-medium">{feito}</p> : null}
    </div>
  );
}

/** The id suffix `ComposicaoForm` gives each of its fields, by error key (so focus can land on the first wrong one). */
const compId = (erro: string): string =>
  ({ valor: "valor", sinal: "sinal", sinalVenc: "sinal-venc", sinalData: "sinal-data", saldo: "valor", banco: "banco", bancoTexto: "banco-texto", origem: "origem", via: "valor", entradas: "ent-0", entradasData: "ent-0-data" } as Record<string, string>)[erro] ?? "valor";
