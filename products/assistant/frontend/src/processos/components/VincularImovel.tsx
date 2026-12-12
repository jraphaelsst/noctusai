/**
 * A sale registered WITHOUT a property (a partner sale): the sale's page lets the team attach it later (command `imovel_vinculado`).
 * Same search as "Nova proposta" and the same "O imóvel não está na lista — cadastrar". The server applies the one-sale-per-property rule
 * when this sale already holds its place, and says so in words; the refusal stays next to the button.
 */
import { useId, useState } from "react";
import { Search } from "lucide-react";

import { falhaDoUsuario } from "../errors";
import { brl } from "../format";
import { useComando, useImoveis } from "../hooks";
import type { Imovel } from "../types";
import { CadastrarImovel } from "./CadastrarImovel";
import { Gaveta } from "./Gaveta";
import { EmNegociacaoBadge } from "@noctusai/lib/components";

import { Alerta, Btn, Estados, INPUT, Meta, campoProps, cx, useDebounced } from "./ui";

/** One property of a result list: the same row in "Nova proposta" and here. */
export function ImovelItem({ i, onEscolher }: { i: Imovel; onEscolher: (i: Imovel) => void }) {
  return (
    <li>
      <button type="button" className="flex min-h-[60px] w-full items-center justify-between gap-3 rounded-[11px] border border-border bg-background px-4 py-[13px] text-left font-semibold transition hover:bg-muted focus-visible:outline-3 focus-visible:outline-offset-[-3px] focus-visible:outline-primary/55"
        onClick={() => onEscolher(i)}>
        <span className="min-w-0"><strong className="block truncate font-semibold">{i.titulo}</strong><span className="text-sm font-normal text-muted-foreground">{i.codigo}{i.bairro ? ` · ${i.bairro}` : ""}{i.parceira ? ` · Parceiro: ${i.parceira.nome}` : ""}</span>
          {i.em_negociacao ? <span className="mt-1 block"><EmNegociacaoBadge /></span> : null}</span>
        <span className="shrink-0 font-semibold tabular-nums">{i.valor_tabela_centavos ? brl(i.valor_tabela_centavos) : ""}</span>
      </button>
    </li>
  );
}

export function VincularImovel({ processoId, onFeito, className }: { processoId: string; onFeito?: (mensagem: string) => void; className?: string }) {
  const [aberta, setAberta] = useState(false);
  const [imovel, setImovel] = useState<Imovel | null>(null);
  const [busca, setBusca] = useState("");
  const [cadastrando, setCadastrando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const termo = useDebounced(busca);
  const imoveis = useImoveis(termo, aberta && !imovel && !cadastrando);
  const comando = useComando(processoId);
  const formId = `vinc-${useId().replace(/:/g, "")}`;

  const fechar = () => { setAberta(false); setImovel(null); setBusca(""); setCadastrando(false); setErro(null); };
  function vincular() {
    if (!imovel) return setErro("Escolha o imóvel para continuar.");
    setErro(null);
    comando.mutate({ evento: "imovel_vinculado", payload: { imovel_codigo: imovel.codigo } }, {
      onSuccess: () => { fechar(); onFeito?.("Imóvel vinculado à venda."); },
      onError: (e: unknown) => setErro(falhaDoUsuario(e)?.mensagem ?? "Não consegui vincular agora. Tente de novo em instantes."),
    });
  }

  return (
    <>
      <button type="button" onClick={() => setAberta(true)}
        className={cx("min-h-[46px] rounded-[11px] border border-border bg-background px-[18px] font-semibold transition hover:brightness-95 active:scale-[0.97] focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-primary/55", className)}>
        Vincular o imóvel
      </button>
      <Gaveta aberta={aberta} aoFechar={fechar} titulo="Qual é o imóvel desta venda?" sujo={!!imovel} formId={formId} principal="Vincular" ocupado={comando.isPending} bloquear={!imovel}>
        <form id={formId} noValidate className="grid gap-[18px]" onSubmit={(e) => { e.preventDefault(); vincular(); }}>
          {erro ? <Alerta>{erro}</Alerta> : null}
          {imovel ? (
            <div className="flex items-center justify-between gap-3 rounded-md border border-border px-4 py-3" data-testid="imovel-escolhido">
              <span className="min-w-0"><strong className="block truncate font-medium">{imovel.titulo}</strong><span className="text-sm text-muted-foreground">{imovel.codigo}{imovel.valor_tabela_centavos ? ` · ${brl(imovel.valor_tabela_centavos)}` : ""}</span></span>
              <Btn type="button" variant="outline" onClick={() => setImovel(null)}>Trocar</Btn>
            </div>
          ) : cadastrando ? (
            <CadastrarImovel id={`${formId}-novo`} onCadastrado={(i) => { setImovel(i); setCadastrando(false); }} onCancelar={() => setCadastrando(false)} />
          ) : (
            <div className="grid gap-3">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-3 h-5 w-5 text-muted-foreground" aria-hidden="true" />
                <input {...campoProps(`${formId}-busca`, undefined)} aria-label="Procurar imóvel" placeholder="Digite o nome ou o código" className={cx(INPUT, "pl-10")} value={busca} onChange={(e) => setBusca(e.target.value)} autoComplete="off" />
              </div>
              <Estados q={imoveis} skeletonRows={3} isEmpty={(d) => d.length === 0} vazio={<Meta>{termo.trim() ? `Nenhum imóvel à venda encontrado para “${termo.trim()}”.` : "Nenhum imóvel à venda cadastrado."}</Meta>}>
                {(d) => <ul className="grid gap-3" aria-label="Imóveis encontrados">{d.map((i) => <ImovelItem key={i.codigo} i={i} onEscolher={setImovel} />)}</ul>}
              </Estados>
              <Btn type="button" variant="outline" onClick={() => setCadastrando(true)}>O imóvel não está na lista — cadastrar</Btn>
            </div>
          )}
        </form>
      </Gaveta>
    </>
  );
}
