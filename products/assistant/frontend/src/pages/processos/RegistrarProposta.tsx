/**
 * `/processos/novo` -- Nova proposta, three short blocks: imóvel, comprador, pagamento. The balance is calculated, never typed.
 * Optional things sit behind "Mais detalhes". The corretor is preselected (himself). 10 fields to fill in the common case.
 * Money = integer centavos, phone E.164, CPF/CNPJ digits (check digits verified here). The body carries NO `valor_tabela_centavos`.
 */
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";
import { DateField, MaskedInput, isValidDocumento, toE164 } from "@noctusai/lib/inputs";

import { falhaDoUsuario, type Falha } from "@/processos/errors";
import { brl, hojeIso } from "@/processos/format";
import { useCatalogo, useEquipe, useEu, useImoveis, useKeyFor, useRegistrarProposta } from "@/processos/hooks";
import type { Imovel } from "@/processos/types";
import { ConfirmarValor, valorForaDaTabela } from "@/processos/components/ConfirmarValor";
import {
  ComposicaoForm, SEED_GRANDE, composicaoVazia, toComposicao, validarComposicao, type ComposicaoState, type ErrosComposicao,
} from "@/processos/components/ComposicaoForm";
import { Alerta, Btn, Card, Estados, Field, INPUT, ListSkeleton, Meta, PAGE, TEXTAREA, campoProps, useAoAbrir } from "@/processos/components/ui";

type Erros = ErrosComposicao & { imovel?: string; corretor?: string; comprador?: string; tel?: string; doc?: string; validade?: string };

/** Which server field belongs to which field on screen. */
const CAMPO_DO_SERVIDOR: Record<string, keyof Erros> = {
  imovel_codigo: "imovel", comprador_nome: "comprador", comprador_telefone: "tel", comprador_documento: "doc", validade: "validade",
  banco: "banco", banco_texto: "bancoTexto", origem_financiamento: "origem", valor_proposto_centavos: "valor",
};
const ORDEM: [keyof Erros, string][] = [
  ["imovel", "np-imovel-busca"], ["corretor", "np-corretor"], ["comprador", "np-comprador"], ["valor", "np-pag-valor"], ["sinalVenc", "np-pag-sinal-venc"],
  ["sinalData", "np-pag-sinal-data"], ["banco", "np-pag-banco"], ["bancoTexto", "np-pag-banco-texto"], ["origem", "np-pag-origem"], ["tel", "p-tel"], ["doc", "p-doc"], ["validade", "p-validade"],
];

function useDebounced<T>(value: T, ms = 300): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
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

  const [busca, setBusca] = useState("");
  const termo = useDebounced(busca);
  const [imovel, setImovel] = useState<Imovel | null>(null);
  const imoveis = useImoveis(imovel ? "" : termo);
  const [corretorId, setCorretorId] = useState("");
  const [comprador, setComprador] = useState("");
  const [tel, setTel] = useState("");
  const [doc, setDoc] = useState("");
  const [comp, setComp] = useState<ComposicaoState>(composicaoVazia());
  const [validade, setValidade] = useState("");
  const [obs, setObs] = useState("");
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
  const corretorEfetivo = corretorId || (corretores.some((m) => m.user_id === euId) ? euId : "");

  function focar(e: Erros) {
    const alvo = ORDEM.find(([k]) => e[k]);
    if (alvo) requestAnimationFrame(() => document.getElementById(alvo[1])?.focus());
  }

  function enviar(ev?: React.FormEvent, valorJaConfirmado?: number) {
    ev?.preventDefault();
    setFalha(null);
    const e: Erros = { ...validarComposicao(comp, datasComposicao.current) };
    if (!imovel) e.imovel = "Escolha o imóvel da proposta.";
    if (!comprador.trim()) e.comprador = "Digite o nome do comprador.";
    if (tel && !toE164(tel)) e.tel = "O telefone está incompleto. Digite o DDD e o número.";
    if (doc && !isValidDocumento(doc)) e.doc = "O CPF ou CNPJ não confere. Confira os números.";
    if (validadeInvalida.current) e.validade = "A data da validade não está certa. Use dia/mês/ano, a partir de hoje, por exemplo 25/12/2026.";
    else if (validade && validade < hojeIso()) e.validade = "A validade não pode ser uma data que já passou.";
    setErros(e);
    if (Object.keys(e).length) return focar(e);
    if (valorForaDaTabela(comp.valor, imovel!.valor_tabela_centavos) && valorConfirmado !== comp.valor && valorJaConfirmado !== comp.valor) {
      setPerguntarValor(true);
      return;
    }
    setPerguntarValor(false);
    const body: Record<string, unknown> = {
      imovel_codigo: imovel!.codigo,
      comprador_nome: comprador.trim(),
      forma: comp.via === "financiamento_bancario" ? "financiado" : "a_vista",
      composicao: toComposicao(comp),
      ...(validade ? { validade } : {}),
      ...(obs.trim() ? { condicoes: obs.trim() } : {}),
      ...(staff && corretorEfetivo ? { corretor_user_id: corretorEfetivo } : {}),
      ...(tel ? { comprador_telefone: toE164(tel) } : {}),
      ...(doc ? { comprador_documento: doc } : {}),
    };
    registrar.mutate({ body, key: keyFor(body) }, {
      onSuccess: (r) => navigate(`/processos/${r.processo_id}`, { state: { mensagem: "Proposta registrada." } }),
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
          focar(dosCampos);
        }
      },
    });
  }

  return (
    <div className={PAGE}>
      <h1 className="text-3xl font-bold">Nova proposta</h1>
      <Meta>Preencha os três blocos. A equipe da ONE vê a proposta assim que você registrar.</Meta>
      {!eu.data && eu.showSkeleton ? <ListSkeleton rows={2} /> : null}
      <form onSubmit={enviar} noValidate className="space-y-5">
        <Card as="div">
          <h2 className="text-2xl font-bold">1. Imóvel</h2>
          <Field id="np-imovel-busca" label="Qual é o imóvel?" erro={erros.imovel} hint={imovel ? undefined : "Digite o nome ou o código e escolha na lista."}>
            {imovel ? (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border-2 border-foreground/30 p-3">
                <span><strong>{imovel.titulo}</strong> · {imovel.codigo}</span>
                <Btn type="button" variant="outline" onClick={() => { setImovel(null); setBusca(""); }}>Trocar imóvel</Btn>
              </div>
            ) : (
              <>
                <input {...campoProps("np-imovel-busca", erros.imovel, "dica")} className={INPUT} value={busca} onChange={(e) => setBusca(e.target.value)} autoComplete="off" />
                {termo.trim().length >= 2 ? (
                  <Estados q={imoveis} skeletonRows={1} isEmpty={(d) => d.length === 0} vazio={<Meta>Nenhum imóvel à venda encontrado para “{termo.trim()}”.</Meta>}>
                    {(d) => (
                      <ul className="mt-2 space-y-2" aria-label="Imóveis encontrados">
                        {d.map((i) => (
                          <li key={i.codigo}>
                            <button type="button" className="min-h-14 w-full rounded-lg border-2 border-foreground/30 px-4 text-left text-lg hover:bg-accent focus-visible:outline-hidden focus-visible:ring-4 focus-visible:ring-ring"
                              onClick={() => { setImovel(i); setErros((x) => ({ ...x, imovel: undefined })); }}>
                              <strong>{i.titulo}</strong> · {i.codigo}{i.valor_tabela_centavos ? ` · ${brl(i.valor_tabela_centavos)}` : ""}
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </Estados>
                ) : null}
              </>
            )}
          </Field>
          {staff ? (
            <Field id="np-corretor" label="Corretor" erro={erros.corretor}>
              <select {...campoProps("np-corretor", erros.corretor)} className={INPUT} value={corretorEfetivo} onChange={(e) => setCorretorId(e.target.value)}>
                <option value="">Escolha o corretor…</option>
                {corretores.map((m) => <option key={m.user_id} value={m.user_id}>{m.nome}</option>)}
              </select>
            </Field>
          ) : null}
        </Card>

        <Card as="div">
          <h2 className="text-2xl font-bold">2. Comprador</h2>
          <Field id="np-comprador" label="Nome do comprador" erro={erros.comprador}>
            <input {...campoProps("np-comprador", erros.comprador)} className={INPUT} value={comprador} maxLength={120} autoComplete="off" onChange={(e) => setComprador(e.target.value)} />
          </Field>
        </Card>

        <Card as="div">
          <h2 className="text-2xl font-bold">3. Pagamento</h2>
          {catalogo.data ? (
            <ComposicaoForm id="np-pag" value={comp} onChange={(c) => { setComp(c); setPerguntarValor(false); }} erros={erros} catalogo={catalogo.data} datasInvalidas={datasComposicao} />
          ) : catalogo.showSkeleton ? <ListSkeleton rows={2} /> : <Alerta>Não consegui carregar as opções de pagamento. Atualize a página e tente de novo.</Alerta>}
        </Card>

        <details className="rounded-xl border-2 border-foreground/30 bg-card">
          <summary className="min-h-14 cursor-pointer px-5 text-xl font-bold py-3.5">Mais detalhes (se quiser)</summary>
          <div className="space-y-4 px-5 pb-5">
            <div className={`grid gap-4 sm:grid-cols-2 ${SEED_GRANDE}`}>
              <MaskedInput id="p-tel" label="Celular do comprador" kind="tel" value={tel} onChange={setTel} error={erros.tel} />
              <MaskedInput id="p-doc" label="CPF ou CNPJ do comprador" kind="doc" value={doc} onChange={setDoc} error={erros.doc} />
            </div>
            <div className={SEED_GRANDE}><DateField id="p-validade" label="A proposta vale até" value={validade} onChange={setValidade} min={hojeIso()} error={erros.validade}
              onValidityChange={(inv) => { validadeInvalida.current = inv; }} /></div>
            <Field id="p-obs" label="Observações">
              <textarea id="p-obs" className={TEXTAREA} rows={3} maxLength={2000} value={obs} onChange={(e) => setObs(e.target.value)} />
            </Field>
          </div>
        </details>

        {falha ? <Alerta onAtualizar={undefined}>{falha.mensagem}</Alerta> : null}
        {perguntarValor && comp.valor && imovel?.valor_tabela_centavos ? (
          <ConfirmarValor valor={comp.valor} tabela={imovel.valor_tabela_centavos}
            onConfirmar={() => { setValorConfirmado(comp.valor); enviar(undefined, comp.valor ?? undefined); }}
            onCorrigir={() => { setPerguntarValor(false); requestAnimationFrame(() => document.getElementById("np-pag-valor")?.focus()); }} />
        ) : null}
        <Btn type="submit" variant="primary" className="min-h-16 w-full text-xl font-bold sm:w-auto" busy={registrar.isPending} disabled={!catalogo.data || perguntarValor}>
          {registrar.isPending ? "Registrando…" : "Registrar proposta"}
        </Btn>
        {Object.values(erros).some(Boolean) ? <Meta>Corrija os campos marcados acima para continuar.</Meta> : null}
      </form>
    </div>
  );
}
