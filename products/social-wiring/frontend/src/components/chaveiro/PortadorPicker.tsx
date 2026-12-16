/**
 * WHO takes the key -- always a reference to where the person already lives:
 *
 * - corretor da casa  → the house corretores (`lead_corretores`);
 * - corretor parceiro → the Parceiros object (`useParceiros`), or registered there inline with the full minimum
 *   (`novo_parceiro`, the same `ParceiroCampos` form as the Parceiros page);
 * - proprietário / novo proprietário → a SW cliente: the imóvel's owners first, any cliente by search, or a new
 *   person typed in once (`novo_cliente`: the server creates the cliente).
 *
 * A typed CPF that already belongs to someone comes back as 409 `PESSOA_JA_CADASTRADA` (from the termo preview,
 * before signing): the parent shows that person and `usarExistente` switches the choice to them -- the typed data is
 * never dropped silently.
 */
import { useEffect, useMemo, useState } from "react";

import { WORK_INPUT, WorkField, useDebouncedValue } from "@noctusai/lib/components";

import { ParceiroCampos } from "@/components/parceiros/ParceiroCampos";
import { PORTADOR_ROTULO, type PessoaExistente, type PortadorRef, type TipoPortador } from "@/hooks/useChaveiro";
import { PARCEIRO_VAZIO, corpoParceiro, parceiroCompleto, useParceiros } from "@/hooks/useParceiros";
import { useClientesBusca } from "@/hooks/useClientes";
import { useImovelProprietarios } from "@/hooks/useImovelRelacionamentos";
import { useLeadCorretores } from "@/hooks/useLeadsCorretores";
import { mensagemErroServidor } from "@/lib/erroServidor";

const NOVA = "__nova__";
const BUSCAR = "__buscar__";

export interface EscolhaPortador {
  ref: PortadorRef | null;
  /** something was typed or picked (the drawer's dirty guard) */
  sujo: boolean;
}

export function PortadorPicker({ tipo, codigoImovel, aberto, existente, onChange }: {
  tipo: TipoPortador;
  codigoImovel: string;
  aberto: boolean;
  /** the person a typed CPF already belongs to; picking it replaces the typed one */
  existente: PessoaExistente | null;
  onChange: (escolha: EscolhaPortador) => void;
}) {
  const ehCliente = tipo === "proprietario" || tipo === "novo_proprietario";
  const [escolha, setEscolha] = useState("");
  const [escolhidoNome, setEscolhidoNome] = useState("");
  const [busca, setBusca] = useState("");
  const [nome, setNome] = useState("");
  const [cpf, setCpf] = useState("");
  const [telefone, setTelefone] = useState("");
  const [parceiro, setParceiro] = useState(PARCEIRO_VAZIO);

  useEffect(() => {
    setEscolha(""); setEscolhidoNome(""); setBusca("");
  }, [tipo]);

  const corretores = useLeadCorretores();
  const parceiros = useParceiros({ enabled: aberto && tipo === "corretor_parceiro" });
  const donos = useImovelProprietarios(aberto && ehCliente ? codigoImovel : undefined);
  const buscaDebounced = useDebouncedValue(busca, 300);
  const achados = useClientesBusca(ehCliente && escolha === BUSCAR ? buscaDebounced : "");

  const donosPf = (donos.data?.items ?? []).filter((d) => d.cliente_id);
  const listaParceiros = parceiros.data ?? [];
  const temLista = ehCliente ? true : tipo === "corretor_parceiro" && listaParceiros.length > 0;
  const pessoaNova = tipo !== "corretor" && (escolha === NOVA || (!temLista && escolha === ""));

  const ref: PortadorRef | null = useMemo(() => {
    if (tipo === "corretor") return escolha ? { tipo, corretor_id: escolha } : null;
    if (pessoaNova && tipo === "corretor_parceiro") {
      return parceiroCompleto(parceiro) ? { tipo, novo_parceiro: corpoParceiro(parceiro) } : null;
    }
    if (pessoaNova) {
      if (nome.trim().length < 2) return null;
      return { tipo, novo_cliente: { nome: nome.trim(), cpf: cpf.trim() || undefined, celular: telefone.trim() || undefined } };
    }
    if (!escolha || escolha === BUSCAR) return null;
    return tipo === "corretor_parceiro" ? { tipo, parceiro_id: escolha } : { tipo, cliente_id: escolha };
  }, [tipo, escolha, pessoaNova, nome, cpf, telefone, parceiro]);

  const parceiroDigitado = Object.values(parceiro).some((v) => !!v);
  useEffect(() => {
    onChange({ ref, sujo: !!(escolha || nome || cpf || telefone || parceiroDigitado) });
  }, [ref, escolha, nome, cpf, telefone, parceiroDigitado, onChange]);

  const usarExistente = () => {
    if (!existente) return;
    setEscolha(existente.id);
    setEscolhidoNome(existente.nome);
    setNome(""); setCpf(""); setTelefone(""); setParceiro(PARCEIRO_VAZIO);
  };

  if (tipo === "corretor") {
    return (
      <WorkField id="chave-corretor" label="Corretor">
        <select id="chave-corretor" className={WORK_INPUT} value={escolha} onChange={(e) => setEscolha(e.target.value)}>
          <option value="">{corretores.data ? "Escolha o corretor" : "Carregando corretores…"}</option>
          {(corretores.data ?? []).filter((c) => c.ativo).map((c) => <option key={c.id} value={c.id}>{c.nome}</option>)}
        </select>
      </WorkField>
    );
  }

  const escolhidoForaDaLista = !!escolha && escolha !== NOVA && escolha !== BUSCAR
    && !donosPf.some((d) => d.cliente_id === escolha) && !listaParceiros.some((p) => p.id === escolha);

  return (
    <>
      {existente && (
        <div role="alert" className="grid gap-2 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm" data-testid="pessoa-existente">
          <p>
            Este CPF já é de <strong>{existente.nome}</strong>
            {existente.cpf_mascarado ? ` (CPF ${existente.cpf_mascarado})` : ""}. É a mesma pessoa?
          </p>
          <div>
            <button type="button" className="rounded-md border border-border bg-background px-3 py-1.5 font-medium" onClick={usarExistente}>
              Sim, usar {existente.nome}
            </button>
          </div>
          <p className="text-muted-foreground">Se não for, corrija o CPF digitado.</p>
        </div>
      )}

      {temLista && (
        <WorkField id="chave-portador" label={PORTADOR_ROTULO[tipo]}>
          <select
            id="chave-portador"
            className={WORK_INPUT}
            value={escolha}
            onChange={(e) => { setEscolha(e.target.value); setEscolhidoNome(""); }}
          >
            <option value="">Escolha a pessoa</option>
            {ehCliente && donosPf.length > 0 && (
              <optgroup label="Proprietários deste imóvel">
                {donosPf.map((d) => <option key={d.id} value={d.cliente_id as string}>{d.nome}</option>)}
              </optgroup>
            )}
            {!ehCliente && listaParceiros.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nome}{p.imobiliaria?.nome ? ` (${p.imobiliaria.nome})` : ""}{p.cpf_mascarado ? ` — CPF ${p.cpf_mascarado}` : ""}
              </option>
            ))}
            {escolhidoForaDaLista && <option value={escolha}>{escolhidoNome || "Pessoa escolhida"}</option>}
            {ehCliente && <option value={BUSCAR}>Buscar outra pessoa nos clientes…</option>}
            <option value={NOVA}>+ Cadastrar pessoa nova</option>
          </select>
        </WorkField>
      )}

      {ehCliente && escolha === BUSCAR && (
        <WorkField id="chave-busca-cliente" label="Buscar cliente" hint="Nome, telefone, e-mail ou CPF (mín. 2 letras).">
          <input id="chave-busca-cliente" className={WORK_INPUT} value={busca} onChange={(e) => setBusca(e.target.value)} autoComplete="off" />
          {buscaDebounced.trim().length >= 2 && (
            <ul className="mt-2 grid gap-1" data-testid="clientes-achados">
              {achados.data === undefined && achados.isFetching ? (
                <li className="text-sm text-muted-foreground">Buscando…</li>
              ) : achados.isError && !achados.data ? (
                <li className="text-sm text-destructive">{mensagemErroServidor(achados.error, "Não foi possível buscar os clientes.")}</li>
              ) : (achados.data?.items ?? []).length === 0 ? (
                <li className="text-sm text-muted-foreground">Ninguém encontrado. Cadastre como pessoa nova.</li>
              ) : (
                (achados.data?.items ?? []).map((c) => (
                  <li key={c.id}>
                    <button
                      type="button"
                      className="w-full rounded-md border border-border px-3 py-1.5 text-left text-sm hover:bg-muted"
                      onClick={() => { setEscolha(c.id); setEscolhidoNome(c.nome); }}
                    >
                      {c.nome}
                    </button>
                  </li>
                ))
              )}
            </ul>
          )}
        </WorkField>
      )}

      {pessoaNova && tipo === "corretor_parceiro" && (
        <>
          <ParceiroCampos idPrefixo="chave-parceiro" valor={parceiro} onChange={setParceiro} />
          <p className="text-sm text-muted-foreground">O corretor parceiro fica cadastrado em Parceiros ao confirmar.</p>
        </>
      )}

      {pessoaNova && ehCliente && (
        <>
          <WorkField id="chave-nome" label="Nome completo">
            <input id="chave-nome" className={WORK_INPUT} value={nome} maxLength={120} onChange={(e) => setNome(e.target.value)} autoComplete="off" />
          </WorkField>
          <WorkField id="chave-cpf" label="CPF" hint="Sai no termo. Nas listas aparece mascarado.">
            <input id="chave-cpf" className={WORK_INPUT} value={cpf} inputMode="numeric" maxLength={14} onChange={(e) => setCpf(e.target.value)} autoComplete="off" />
          </WorkField>
          <WorkField id="chave-telefone" label="Celular">
            <input id="chave-telefone" className={WORK_INPUT} value={telefone} inputMode="tel" maxLength={32} onChange={(e) => setTelefone(e.target.value)} autoComplete="off" />
          </WorkField>
          <p className="text-sm text-muted-foreground">A pessoa entra nos clientes ao confirmar.</p>
        </>
      )}
    </>
  );
}
