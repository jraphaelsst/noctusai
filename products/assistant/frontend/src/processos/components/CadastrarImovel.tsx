/**
 * "O imóvel não está na lista": a partner sale's property is not in the Vista list, so the person registers it right here, with the few things
 * that identify it (name, address, price). It is the platform's own manual property registration (`POST /imoveis/manuais`, code `SW-NNNN`);
 * on success the new property is handed to the caller already chosen, exactly as if it had been picked from the list.
 */
import { useState } from "react";
import { MoneyInput } from "@noctusai/lib/inputs";

import { falhaDoUsuario, type Falha } from "../errors";
import { useCadastrarImovel } from "../hooks";
import type { Imovel } from "../types";
import { Alerta, Btn, Field, INPUT, campoProps, cx } from "./ui";

type Erros = Partial<Record<"titulo" | "logradouro" | "numero" | "bairro" | "cidade" | "uf" | "valor", string>>;

/** Which server field belongs to which field on screen. */
const CAMPO_DO_SERVIDOR: Record<string, keyof Erros> = {
  titulo: "titulo", valor_venda: "valor", "endereco.logradouro": "logradouro", "endereco.numero": "numero", "endereco.bairro": "bairro", "endereco.cidade": "cidade", "endereco.uf": "uf",
};

export function CadastrarImovel({ id, onCadastrado, onCancelar }: { id: string; onCadastrado: (imovel: Imovel) => void; onCancelar: () => void }) {
  const cadastrar = useCadastrarImovel();
  const [titulo, setTitulo] = useState("");
  const [logradouro, setLogradouro] = useState("");
  const [numero, setNumero] = useState("");
  const [bairro, setBairro] = useState("");
  const [cidade, setCidade] = useState("");
  const [uf, setUf] = useState("");
  const [valor, setValor] = useState<number | null>(null);
  const [erros, setErros] = useState<Erros>({});
  const [falha, setFalha] = useState<Falha | null>(null);

  function conferir(): Erros {
    const e: Erros = {};
    if (!titulo.trim()) e.titulo = "Digite um nome para o imóvel, por exemplo “Casa na Rua das Flores”.";
    if (!logradouro.trim()) e.logradouro = "Digite a rua.";
    if (!numero.trim()) e.numero = "Digite o número (ou “s/n”).";
    if (!bairro.trim()) e.bairro = "Digite o bairro.";
    if (!cidade.trim()) e.cidade = "Digite a cidade.";
    if (uf.trim().length !== 2) e.uf = "Digite a sigla do estado, por exemplo SP.";
    if (!valor || valor <= 0) e.valor = "Digite o valor de venda do imóvel.";
    return e;
  }

  function salvar() {
    setFalha(null);
    const e = conferir();
    setErros(e);
    if (Object.keys(e).length) return;
    const body = {
      titulo: titulo.trim(), valor_venda: valor! / 100,
      endereco: { logradouro: logradouro.trim(), numero: numero.trim(), bairro: bairro.trim(), cidade: cidade.trim(), uf: uf.trim().toUpperCase() },
    };
    cadastrar.mutate({ body }, {
      onSuccess: onCadastrado,
      onError: (err) => {
        const f = falhaDoUsuario(err);
        setFalha(f);
        const dosCampos: Erros = {};
        for (const [chave, msg] of Object.entries(f?.campos ?? {})) {
          const k = CAMPO_DO_SERVIDOR[chave];
          if (k) dosCampos[k] = msg;
        }
        if (Object.keys(dosCampos).length) setErros((x) => ({ ...x, ...dosCampos }));
      },
    });
  }

  return (
    <div className="grid gap-4 rounded-2xl border border-border p-4" role="group" aria-label="Cadastrar o imóvel" data-testid="cadastrar-imovel"
      onKeyDown={(e) => { if (e.key === "Enter" && (e.target as HTMLElement).tagName === "INPUT") { e.preventDefault(); salvar(); } }}>
      <p className="text-sm text-muted-foreground">Preencha o que for do imóvel. Ele fica guardado e você pode escolhê-lo de novo depois.</p>
      <Field id={`${id}-titulo`} label="Nome do imóvel" erro={erros.titulo}>
        <input {...campoProps(`${id}-titulo`, erros.titulo)} className={INPUT} value={titulo} maxLength={200} autoComplete="off" onChange={(e) => setTitulo(e.target.value)} />
      </Field>
      <Field id={`${id}-rua`} label="Rua" erro={erros.logradouro}>
        <input {...campoProps(`${id}-rua`, erros.logradouro)} className={INPUT} value={logradouro} maxLength={200} autoComplete="off" onChange={(e) => setLogradouro(e.target.value)} />
      </Field>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field id={`${id}-numero`} label="Número" erro={erros.numero}>
          <input {...campoProps(`${id}-numero`, erros.numero)} className={INPUT} value={numero} maxLength={20} autoComplete="off" onChange={(e) => setNumero(e.target.value)} />
        </Field>
        <Field id={`${id}-bairro`} label="Bairro" erro={erros.bairro}>
          <input {...campoProps(`${id}-bairro`, erros.bairro)} className={INPUT} value={bairro} maxLength={120} autoComplete="off" onChange={(e) => setBairro(e.target.value)} />
        </Field>
        <Field id={`${id}-cidade`} label="Cidade" erro={erros.cidade}>
          <input {...campoProps(`${id}-cidade`, erros.cidade)} className={INPUT} value={cidade} maxLength={120} autoComplete="off" onChange={(e) => setCidade(e.target.value)} />
        </Field>
        <Field id={`${id}-uf`} label="Estado (sigla)" erro={erros.uf}>
          <input {...campoProps(`${id}-uf`, erros.uf)} className={cx(INPUT, "uppercase")} value={uf} maxLength={2} autoComplete="off" onChange={(e) => setUf(e.target.value.replace(/[^a-zA-Z]/g, ""))} />
        </Field>
      </div>
      <MoneyInput id={`${id}-valor`} label="Valor de venda" value={valor} onChange={setValor} error={erros.valor} />
      {falha ? <Alerta>{falha.mensagem}</Alerta> : null}
      <div className="flex flex-wrap gap-2">
        <Btn type="button" variant="primary" busy={cadastrar.isPending} onClick={salvar}>{cadastrar.isPending ? "Cadastrando…" : "Cadastrar e usar este imóvel"}</Btn>
        <Btn type="button" variant="outline" onClick={onCancelar} disabled={cadastrar.isPending}>Voltar para a lista</Btn>
      </div>
    </div>
  );
}
