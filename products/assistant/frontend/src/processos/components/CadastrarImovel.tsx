/**
 * "O imóvel não está na lista": a partner sale's property is not in the Vista list, so the person registers it right here, with the few things
 * that identify it (name, address, price). It is the platform's own manual property registration (`POST /imoveis/manuais`, code `SW-NNNN`);
 * on success the new property is handed to the caller already chosen, exactly as if it had been picked from the list.
 *
 * "Imóvel de parceiro": a partner sale is the usual reason to be here, so the form can say whose property it is -- a select of the org's partner
 * agencies, with a small "+" to add a new one (name only) without leaving the form. The new partner is selected at once and the person goes on.
 */
import { useState } from "react";
import { Plus } from "lucide-react";
import { MoneyInput } from "@noctusai/lib/inputs";

import { falhaDoUsuario, type Falha } from "../errors";
import { useCadastrarImovel, useCadastrarParceira, useParceiras } from "../hooks";
import type { Imovel, Parceira } from "../types";
import { Alerta, Btn, Field, INPUT, campoProps, cx } from "./ui";

type Erros = Partial<Record<"titulo" | "logradouro" | "numero" | "bairro" | "cidade" | "uf" | "valor" | "parceira", string>>;

/** Which server field belongs to which field on screen. */
const CAMPO_DO_SERVIDOR: Record<string, keyof Erros> = {
  titulo: "titulo", valor_venda: "valor", "endereco.logradouro": "logradouro", "endereco.numero": "numero", "endereco.bairro": "bairro", "endereco.cidade": "cidade", "endereco.uf": "uf", parceira_id: "parceira",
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
  const [deParceiro, setDeParceiro] = useState(false);
  const [parceiraId, setParceiraId] = useState("");
  const [adicionando, setAdicionando] = useState(false);
  const [novoNome, setNovoNome] = useState("");
  const [erroNovo, setErroNovo] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [recemAdicionadas, setRecemAdicionadas] = useState<Parceira[]>([]);
  const parceiras = useParceiras(deParceiro);
  const cadastrarParceira = useCadastrarParceira();
  // The list comes from the server; a partner just added is shown even if the list read has not come back yet (never lost between the answer and the refetch).
  const opcoes = [...(parceiras.data ?? []), ...recemAdicionadas.filter((n) => !(parceiras.data ?? []).some((p) => p.id === n.id))].sort((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));

  function conferir(): Erros {
    const e: Erros = {};
    if (!titulo.trim()) e.titulo = "Digite um nome para o imóvel, por exemplo “Casa na Rua das Flores”.";
    if (!logradouro.trim()) e.logradouro = "Digite a rua.";
    if (!numero.trim()) e.numero = "Digite o número (ou “s/n”).";
    if (!bairro.trim()) e.bairro = "Digite o bairro.";
    if (!cidade.trim()) e.cidade = "Digite a cidade.";
    if (uf.trim().length !== 2) e.uf = "Digite a sigla do estado, por exemplo SP.";
    if (!valor || valor <= 0) e.valor = "Digite o valor de venda do imóvel.";
    if (deParceiro && !parceiraId) e.parceira = "Escolha a imobiliária parceira ou adicione uma nova com o botão +.";
    return e;
  }

  function adicionarParceira() {
    const nome = novoNome.trim();
    if (!nome) return setErroNovo("Digite o nome da imobiliária.");
    setErroNovo(null);
    setAviso(null);
    cadastrarParceira.mutate({ nome }, {
      onSuccess: (p) => {
        setRecemAdicionadas((x) => [...x, { id: p.id, nome: p.nome }]);
        setParceiraId(p.id);
        setErros((x) => ({ ...x, parceira: undefined }));
        setAdicionando(false);
        setNovoNome("");
        setAviso(p.criada ? `“${p.nome}” foi adicionada e já está escolhida.` : `“${p.nome}” já estava na lista. Deixei ela escolhida.`);
      },
      onError: (err) => setErroNovo(falhaDoUsuario(err)?.mensagem ?? "Não consegui adicionar agora. Tente de novo em instantes."),
    });
  }

  function salvar() {
    setFalha(null);
    const e = conferir();
    setErros(e);
    if (Object.keys(e).length) return;
    const body = {
      titulo: titulo.trim(), valor_venda: valor! / 100,
      endereco: { logradouro: logradouro.trim(), numero: numero.trim(), bairro: bairro.trim(), cidade: cidade.trim(), uf: uf.trim().toUpperCase() },
      ...(deParceiro && parceiraId ? { parceira_id: parceiraId } : {}),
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
      <label className="flex min-h-[46px] cursor-pointer items-center gap-3 font-medium" htmlFor={`${id}-parceiro`}>
        <input id={`${id}-parceiro`} type="checkbox" className="h-5 w-5 shrink-0 accent-primary" checked={deParceiro}
          onChange={(e) => { setDeParceiro(e.target.checked); if (!e.target.checked) { setParceiraId(""); setAdicionando(false); setErros((x) => ({ ...x, parceira: undefined })); } }} />
        Imóvel de parceiro (de outra imobiliária)
      </label>
      {deParceiro ? (
        <div className="grid gap-3" data-testid="parceira-do-imovel">
          <Field id={`${id}-parceira`} label="Imobiliária parceira" erro={erros.parceira}>
            <div className="flex items-start gap-2">
              <select {...campoProps(`${id}-parceira`, erros.parceira)} className={cx(INPUT, "min-w-0 flex-1")} value={parceiraId}
                onChange={(e) => { setParceiraId(e.target.value); setAviso(null); }} disabled={cadastrarParceira.isPending}>
                <option value="">{parceiras.isPending && !parceiras.data ? "Carregando a lista…" : opcoes.length ? "Escolha a imobiliária" : "Nenhuma ainda: use o botão +"}</option>
                {opcoes.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
              </select>
              <Btn type="button" variant="outline" aria-label="Adicionar imobiliária parceira" title="Adicionar imobiliária parceira" aria-expanded={adicionando}
                className="w-[46px] shrink-0 px-0" onClick={() => { setAdicionando((x) => !x); setErroNovo(null); }}>
                <Plus className="h-5 w-5" aria-hidden="true" />
              </Btn>
            </div>
          </Field>
          {parceiras.isError && !parceiras.data ? <Alerta onAtualizar={() => void parceiras.refetch()}>Não consegui carregar a lista de imobiliárias.</Alerta> : null}
          {adicionando ? (
            <div className="grid gap-3 rounded-xl border border-border p-3" role="group" aria-label="Adicionar imobiliária parceira">
              <Field id={`${id}-parceira-nome`} label="Nome da imobiliária" erro={erroNovo}>
                <input {...campoProps(`${id}-parceira-nome`, erroNovo ?? undefined)} className={INPUT} value={novoNome} maxLength={120} autoComplete="off" autoFocus
                  onChange={(e) => setNovoNome(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); e.stopPropagation(); adicionarParceira(); } }} />
              </Field>
              <div className="flex flex-wrap gap-2">
                <Btn type="button" variant="primary" busy={cadastrarParceira.isPending} onClick={adicionarParceira}>{cadastrarParceira.isPending ? "Adicionando…" : "Adicionar à lista"}</Btn>
                <Btn type="button" variant="outline" disabled={cadastrarParceira.isPending} onClick={() => { setAdicionando(false); setErroNovo(null); setNovoNome(""); }}>Cancelar</Btn>
              </div>
            </div>
          ) : null}
          {aviso ? <p className="text-sm font-medium text-foreground" role="status">{aviso}</p> : null}
        </div>
      ) : null}
      {falha ? <Alerta>{falha.mensagem}</Alerta> : null}
      <div className="flex flex-wrap gap-2">
        <Btn type="button" variant="primary" busy={cadastrar.isPending} onClick={salvar}>{cadastrar.isPending ? "Cadastrando…" : "Cadastrar e usar este imóvel"}</Btn>
        <Btn type="button" variant="outline" onClick={onCancelar} disabled={cadastrar.isPending}>Voltar para a lista</Btn>
      </div>
    </div>
  );
}
