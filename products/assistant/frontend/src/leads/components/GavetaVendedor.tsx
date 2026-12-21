/**
 * Register or fix a seller: the owner and, when married, the spouse. Only the name is asked for; what a person did not touch is not sent, so a
 * masked CPF / RG is never written back over the real one. A refusal stays in the drawer, with the field it is about marked.
 */
import { useEffect, useId, useState } from "react";
import { MaskedInput, digitsOnly, isValidCpf, toE164 } from "@noctusai/lib/inputs";
import { RecusaDoFormulario } from "@noctusai/lib/components";
import { focarPrimeiroInvalido } from "@noctusai/lib/form-refusal";

import type { Falha } from "@/processos/errors";
import { REGIMES } from "@/processos/components/caso/EnvolvidosDaVenda";
import { SEED_GRANDE } from "@/processos/components/ComposicaoForm";
import { Gaveta } from "@/processos/components/Gaveta";
import { Field, INPUT, TEXTAREA, campoProps } from "@/processos/components/ui";
import { ESTADOS_CIVIS, temConjuge, type EnderecoVendedor, type PessoaCorpo, type PessoaVendedor, type VendedorCorpo, type VendedorPessoa } from "../vendedores";

const ENDERECO = [["cep", "CEP"], ["logradouro", "Rua"], ["numero", "Número"], ["complemento", "Complemento"], ["bairro", "Bairro"], ["cidade", "Cidade"], ["uf", "Estado (sigla)"]] as const;
const TEXTOS = ["email", "rg_orgao_expedidor", "data_nascimento", "estado_civil", "regime_bens", "profissao", "nacionalidade"] as const;

type Texto = (typeof TEXTOS)[number];
type Valores = Record<Texto | "nome" | "celular" | "cpf" | "rg", string> & { endereco: Record<keyof EnderecoVendedor, string> };

const nacional = (e164: string | null | undefined): string => digitsOnly(e164 ?? "").replace(/^55(?=\d{10,11}$)/, "");
function valoresDe(p: PessoaVendedor | null): Valores {
  const endereco = Object.fromEntries(ENDERECO.map(([k]) => [k, k === "cep" ? digitsOnly(p?.endereco.cep ?? "") : p?.endereco[k] ?? ""])) as Valores["endereco"];
  const textos = Object.fromEntries(TEXTOS.map((k) => [k, p?.[k] ?? ""])) as Record<Texto, string>;
  return { ...textos, nome: p?.nome ?? "", celular: nacional(p?.telefone), cpf: "", rg: "", endereco };
}

/** Only what changed from what the form opened with. */
export function mudancas(antes: Valores, agora: Valores): PessoaCorpo {
  const corpo: PessoaCorpo = {};
  if (agora.nome.trim() !== antes.nome) corpo.nome = agora.nome.trim();
  if (agora.celular !== antes.celular) corpo.celular = agora.celular ? toE164(agora.celular) ?? agora.celular : null;
  if (agora.cpf) corpo.cpf = agora.cpf;
  if (agora.rg.trim()) corpo.rg = agora.rg.trim();
  for (const k of TEXTOS) if (agora[k].trim() !== antes[k]) corpo[k] = agora[k].trim() || null;
  const endereco = Object.fromEntries(ENDERECO.filter(([k]) => agora.endereco[k].trim() !== antes.endereco[k]).map(([k]) => [k, agora.endereco[k].trim() || null]));
  if (Object.keys(endereco).length) corpo.endereco = endereco;
  return corpo;
}
const mudou = (c: PessoaCorpo): boolean => Object.keys(c).length > 0;

function CamposPessoa({ id, prefixo, v, guardado, erros, rotuloNome, comEndereco, aoMudar }: {
  id: string; prefixo: string; v: Valores; guardado: PessoaVendedor | null; erros: Record<string, string>; rotuloNome: string; comEndereco?: boolean; aoMudar: (p: Partial<Valores>) => void;
}) {
  const erro = (k: string) => erros[`${prefixo}${k}`];
  const manter = (tem: string | null | undefined, vazio: string) => (tem ? `Já guardado: ${tem}. Deixe em branco para manter.` : vazio);
  const texto = (k: Texto | "nome" | "rg", label: string, extra: React.InputHTMLAttributes<HTMLInputElement> = {}, hint?: string) => (
    <Field id={`${id}-${k}`} label={label} erro={erro(k)} hint={hint}>
      <input {...campoProps(`${id}-${k}`, erro(k), hint ? "dica" : undefined)} className={INPUT} value={v[k]} maxLength={120} autoComplete="off" onChange={(e) => aoMudar({ [k]: e.target.value })} {...extra} />
    </Field>
  );
  return (
    <>
      {texto("nome", rotuloNome)}
      <div className={SEED_GRANDE}><MaskedInput id={`${id}-celular`} label="Celular com DDD" kind="tel" value={v.celular} onChange={(celular) => aoMudar({ celular })} error={erro("celular")} /></div>
      {texto("email", "E-mail", { type: "email", maxLength: 200 })}
      <div className={SEED_GRANDE}><MaskedInput id={`${id}-cpf`} label="CPF" kind="cpf" value={v.cpf} onChange={(cpf) => aoMudar({ cpf })} error={erro("cpf")} hint={manter(guardado?.cpf, "Pode deixar em branco.")} /></div>
      {texto("rg", "RG", { maxLength: 30 }, manter(guardado?.rg, "Pode deixar em branco."))}
      {texto("rg_orgao_expedidor", "Órgão que emitiu o RG", { maxLength: 30 })}
      {texto("data_nascimento", "Data de nascimento", { type: "date" })}
      <Field id={`${id}-estado_civil`} label="Estado civil" erro={erro("estado_civil")}>
        <select {...campoProps(`${id}-estado_civil`, erro("estado_civil"))} className={INPUT} value={v.estado_civil} onChange={(e) => aoMudar({ estado_civil: e.target.value })}>
          <option value="">Não sabemos</option>
          {Object.entries(ESTADOS_CIVIS).map(([k, r]) => <option key={k} value={k}>{r}</option>)}
        </select>
      </Field>
      {temConjuge(v.estado_civil) ? (
        <Field id={`${id}-regime_bens`} label="Regime de bens" erro={erro("regime_bens")}>
          <select {...campoProps(`${id}-regime_bens`, erro("regime_bens"))} className={INPUT} value={v.regime_bens} onChange={(e) => aoMudar({ regime_bens: e.target.value })}>
            <option value="">Não sabemos</option>
            {Object.entries(REGIMES).map(([k, r]) => <option key={k} value={k}>{r}</option>)}
          </select>
        </Field>
      ) : null}
      {texto("profissao", "Profissão")}
      {texto("nacionalidade", "Nacionalidade")}
      {comEndereco ? (
        <fieldset className="grid gap-[18px]">
          <legend className="mb-3 text-base font-semibold">Endereço de quem vende</legend>
          {ENDERECO.map(([k, rotulo]) => k === "cep" ? (
            <div key={k} className={SEED_GRANDE}><MaskedInput id={`${id}-cep`} label={rotulo} kind="cep" value={v.endereco.cep} onChange={(cep) => aoMudar({ endereco: { ...v.endereco, cep } })} error={erro("endereco.cep")} /></div>
          ) : (
            <Field key={k} id={`${id}-${k}`} label={rotulo} erro={erro(`endereco.${k}`)}>
              <input {...campoProps(`${id}-${k}`, erro(`endereco.${k}`))} className={INPUT} value={v.endereco[k]} maxLength={k === "uf" ? 2 : 120} autoComplete="off"
                onChange={(e) => aoMudar({ endereco: { ...v.endereco, [k]: e.target.value } })} />
            </Field>
          ))}
        </fieldset>
      ) : null}
    </>
  );
}

export function GavetaVendedor({ vendedor, ocupado, falha, aoFechar, aoSalvar }: {
  vendedor: VendedorPessoa | null; ocupado: boolean; falha: Falha | null; aoFechar: () => void; aoSalvar: (corpo: VendedorCorpo) => void;
}) {
  const id = `vend-${useId().replace(/:/g, "")}`;
  // What the form opened with: a refresh behind the drawer never changes what "changed" means.
  const [antes] = useState(() => ({ dono: valoresDe(vendedor), conjuge: valoresDe(vendedor?.conjuge ?? null), obs: vendedor?.observacoes ?? "" }));
  const [dono, setDono] = useState(antes.dono);
  const [conjuge, setConjuge] = useState(antes.conjuge);
  const [obs, setObs] = useState(antes.obs);
  const [errosAqui, setErrosAqui] = useState<Record<string, string>>({});
  const erros = { ...(falha?.campos ?? {}), ...errosAqui };
  const comConjuge = !!vendedor?.conjuge || temConjuge(dono.estado_civil);
  const doDono = mudancas(antes.dono, dono);
  const doConjuge = comConjuge ? mudancas(antes.conjuge, conjuge) : {};
  const sujo = mudou(doDono) || mudou(doConjuge) || obs.trim() !== antes.obs;
  useEffect(() => { if (falha && Object.keys(falha.campos).length) requestAnimationFrame(() => focarPrimeiroInvalido()); }, [falha]);

  function enviar() {
    const e: Record<string, string> = {};
    const conferir = (v: Valores, prefixo: string) => {
      if (!v.nome.trim()) e[`${prefixo}nome`] = "Digite o nome completo.";
      if (v.celular && !toE164(v.celular)) e[`${prefixo}celular`] = "Digite o telefone com DDD.";
      if (v.cpf && !isValidCpf(v.cpf)) e[`${prefixo}cpf`] = "Confira o CPF.";
    };
    conferir(dono, "");
    if (mudou(doConjuge)) conferir(conjuge, "conjuge.");
    setErrosAqui(e);
    if (Object.keys(e).length) { requestAnimationFrame(() => focarPrimeiroInvalido()); return; }
    if (!sujo) { aoFechar(); return; }
    aoSalvar({ ...doDono, ...(obs.trim() !== antes.obs ? { observacoes: obs.trim() || null } : {}), ...(mudou(doConjuge) ? { conjuge: doConjuge } : {}) });
  }

  return (
    <Gaveta aberta aoFechar={aoFechar} titulo={vendedor ? "Editar vendedor" : "Cadastrar vendedor"} sujo={sujo} formId={id} principal="Salvar vendedor" ocupado={ocupado}>
      <form id={id} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); enviar(); }}>
        <RecusaDoFormulario recusa={falha ? { mensagem: falha.mensagem, campos: falha.campos, status: null, codigo: null } : null} id="falha-vendedor" />
        <CamposPessoa id={`${id}-d`} prefixo="" v={dono} guardado={vendedor} erros={erros} rotuloNome="Nome do proprietário" comEndereco aoMudar={(p) => setDono((x) => ({ ...x, ...p }))} />
        <Field id={`${id}-obs`} label="Observações" erro={erros.observacoes}>
          <textarea {...campoProps(`${id}-obs`, erros.observacoes)} className={TEXTAREA} rows={3} maxLength={2000} value={obs} onChange={(e) => setObs(e.target.value)} />
        </Field>
        {comConjuge ? (
          <fieldset className="grid gap-[18px] border-t border-border pt-4" data-testid="campos-conjuge">
            <legend className="text-base font-semibold">Cônjuge</legend>
            <CamposPessoa id={`${id}-c`} prefixo="conjuge." v={conjuge} guardado={vendedor?.conjuge ?? null} erros={erros} rotuloNome="Nome do cônjuge" aoMudar={(p) => setConjuge((x) => ({ ...x, ...p }))} />
          </fieldset>
        ) : null}
      </form>
    </Gaveta>
  );
}
