/**
 * `/processos/novo` -- Registrar proposta (D18/D23/D24/D29). A corretor registers as himself and becomes a participant at
 * once; an admin chooses the corretor. Payment conditions are structured (sinal + entradas + FGTS + saldo) with a live sum
 * check; money is integer centavos, dates ISO, phone E.164, CPF/CNPJ digits (check digits verified on screen).
 */
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { DateField, MaskedInput, isValidDocumento, toE164 } from "@noctusai/lib/inputs";

import { hojeIso } from "@/processos/format";
import { toastErro, toProcessoError } from "@/processos/errors";
import { useEquipe, useImoveis, useKeyFor, usePapel, useRegistrarProposta } from "@/processos/hooks";
import type { Imovel } from "@/processos/types";
import {
  ComposicaoForm, composicaoVazia, somaDe, temErros, toComposicao, validarComposicao, type ComposicaoState, type ErrosComposicao,
} from "@/processos/components/ComposicaoForm";
import { Btn, Card, Estados, Field, INPUT, Meta, TEXTAREA, Voltar, cx } from "@/processos/components/ui";

export default function RegistrarProposta() {
  const navigate = useNavigate();
  const papel = usePapel();
  const staff = papel !== "corretor";
  const registrar = useRegistrarProposta();
  const equipe = useEquipe(staff);
  const keyFor = useKeyFor();

  const [busca, setBusca] = useState("");
  const [imovel, setImovel] = useState<Imovel | null>(null);
  const imoveis = useImoveis(imovel ? "" : busca);
  const [corretorId, setCorretorId] = useState("");
  const [comprador, setComprador] = useState("");
  const [tel, setTel] = useState("");
  const [doc, setDoc] = useState("");
  const [comp, setComp] = useState<ComposicaoState>(composicaoVazia());
  const [validade, setValidade] = useState("");
  const [obs, setObs] = useState("");
  const [erros, setErros] = useState<ErrosComposicao & { imovel?: string; comprador?: string; tel?: string; doc?: string; validade?: string }>({});
  const [erroServidor, setErroServidor] = useState<string | null>(null);

  function validar() {
    const e: typeof erros = { ...validarComposicao(comp) };
    if (!imovel) e.imovel = "Escolha o imóvel.";
    if (!comprador.trim()) e.comprador = "Informe o nome do comprador.";
    if (tel && !toE164(tel)) e.tel = "Telefone incompleto. Informe o DDD e o número.";
    if (doc && !isValidDocumento(doc)) e.doc = "CPF ou CNPJ inválido. Confira os números.";
    if (validade && validade < hojeIso()) e.validade = "A validade não pode estar no passado.";
    setErros(e);
    return !temErros(e);
  }

  function enviar(ev: React.FormEvent) {
    ev.preventDefault();
    setErroServidor(null);
    if (!validar()) return;
    const body: Record<string, unknown> = {
      imovel_codigo: imovel!.codigo,
      comprador_nome: comprador.trim(),
      forma: comp.via === "financiamento_bancario" ? "financiado" : "a_vista",
      composicao: toComposicao(comp, imovel!.valor_tabela_centavos),
      ...(validade ? { validade } : {}),
      ...(obs.trim() ? { condicoes: obs.trim() } : {}),
      ...(staff && corretorId ? { corretor_user_id: corretorId } : {}),
      ...(tel ? { comprador_telefone: toE164(tel) } : {}),
      ...(doc ? { comprador_documento: doc } : {}),
    };
    registrar.mutate({ body, key: keyFor(body) }, {
      onSuccess: (r) => {
        toast.success(staff ? "Proposta registrada como v1." : "Proposta registrada. O Gilson foi avisado.");
        navigate(`/processos/${r.processo_id}`);
      },
      onError: (e) => {
        const err = toProcessoError(e);
        if (err.code === "composicao_nao_confere" || err.code === "entrada_apos_financiamento") {
          setErros((x) => ({ ...x, soma: err.message }));
          setErroServidor(err.message);
        } else if (err.code === "documento_invalido") setErros((x) => ({ ...x, doc: err.message }));
        else if (err.code === "telefone_invalido") setErros((x) => ({ ...x, tel: err.message }));
        else if (err.code === "imovel_nao_encontrado") setErros((x) => ({ ...x, imovel: err.message }));
        else toastErro(e);
      },
    });
  }

  const corretores = (equipe.data ?? []).filter((m) => m.corretor && m.ativo);

  return (
    <div className="mx-auto w-full max-w-2xl space-y-4">
      <Voltar to="/processos">Voltar</Voltar>
      <h1 className="text-2xl font-bold">Registrar proposta</h1>
      <Meta>A proposta abre um processo novo como v1. O Gilson é avisado no WhatsApp na hora.</Meta>
      <form onSubmit={enviar} noValidate className="space-y-4">
        <Card as="div">
          <Field id="p-imovel-busca" label="Imóvel (busca no Vista)">
            {imovel ? (
              <div className="flex items-center justify-between gap-2 rounded-md border border-border p-3">
                <span className="text-sm"><b>{imovel.titulo}</b> · {imovel.codigo}</span>
                <Btn type="button" variant="outline" onClick={() => { setImovel(null); setBusca(""); }}>Trocar imóvel</Btn>
              </div>
            ) : (
              <>
                <input id="p-imovel-busca" className={INPUT} value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Digite o código ou o nome do imóvel"
                  aria-invalid={erros.imovel ? true : undefined} autoComplete="off" />
                {busca.trim().length >= 2 ? (
                  <Estados q={imoveis} skeletonRows={2} isEmpty={(d) => d.length === 0} vazio={<Meta>Nenhum imóvel encontrado para “{busca.trim()}”.</Meta>}>
                    {(d) => (
                      <ul className="mt-2 space-y-1" aria-label="Imóveis encontrados">
                        {d.map((i) => (
                          <li key={i.codigo}>
                            <button type="button" className="min-h-11 w-full rounded-md border border-border px-3 text-left text-sm hover:bg-accent" onClick={() => { setImovel(i); setErros((x) => ({ ...x, imovel: undefined })); }}>
                              {i.titulo} · {i.codigo}
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </Estados>
                ) : null}
              </>
            )}
            {erros.imovel ? <p role="alert" className="text-xs text-destructive">{erros.imovel}</p> : null}
          </Field>

          {staff ? (
            <Field id="p-corretor" label="Corretor" hint="O corretor escolhido passa a acompanhar o processo na hora.">
              <select id="p-corretor" className={INPUT} value={corretorId} onChange={(e) => setCorretorId(e.target.value)}>
                <option value="">Escolha o corretor</option>
                {corretores.map((m) => <option key={m.user_id} value={m.user_id}>{m.nome}</option>)}
              </select>
            </Field>
          ) : null}

          <Field id="p-comprador" label="Comprador">
            <input id="p-comprador" className={INPUT} value={comprador} maxLength={120} autoComplete="off" aria-invalid={erros.comprador ? true : undefined}
              onChange={(e) => setComprador(e.target.value)} />
            {erros.comprador ? <p role="alert" className="text-xs text-destructive">{erros.comprador}</p> : null}
          </Field>

          <details className="rounded-md border border-border p-3">
            <summary className="min-h-11 cursor-pointer text-sm font-medium leading-[2.75rem]">Contato e documento do comprador (opcional)</summary>
            <div className="mt-2 grid gap-3 sm:grid-cols-2">
              <MaskedInput id="p-tel" label="Telefone (WhatsApp)" kind="tel" value={tel} onChange={setTel} error={erros.tel} />
              <MaskedInput id="p-doc" label="CPF ou CNPJ" kind="doc" value={doc} onChange={setDoc} error={erros.doc} />
            </div>
            <Meta className="mt-2">Só a equipe ONE vê estes dados depois de registrados. CPF e CNPJ têm os dígitos conferidos.</Meta>
          </details>
        </Card>

        <Card as="div">
          <h2 className="text-base font-semibold">Condições de pagamento</h2>
          <ComposicaoForm id="np" value={comp} onChange={setComp} erros={erros} valorTabela={imovel?.valor_tabela_centavos ?? null} />
        </Card>

        <Card as="div">
          <DateField id="p-validade" label="Validade da proposta" value={validade} onChange={setValidade} min={hojeIso()} error={erros.validade} />
          <Field id="p-obs" label="Observações (opcional)">
            <textarea id="p-obs" className={TEXTAREA} rows={2} maxLength={2000} value={obs} onChange={(e) => setObs(e.target.value)} placeholder="Ex.: comprador pede 60 dias para a vistoria do banco" />
          </Field>
        </Card>

        {erroServidor ? <p role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">{erroServidor}</p> : null}
        <Btn type="submit" variant="primary" className={cx("w-full sm:w-auto")} busy={registrar.isPending} data-soma={somaDe(comp)}>
          {registrar.isPending ? "Registrando…" : "Registrar proposta"}
        </Btn>
      </form>
    </div>
  );
}
