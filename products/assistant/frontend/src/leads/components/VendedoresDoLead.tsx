/**
 * The "Vendedores" block of the lead's Resumo: the owner of the property and the spouse, with what is known and what is still missing; the
 * office may ask Vista again, register one by hand, fix one or take one off. Nobody here is the lead: the lead BUYS.
 */
import { useState } from "react";
import { WorkBox } from "@noctusai/lib/components";

import { Alerta, Btn, ListSkeleton, Meta } from "@/processos/components/ui";
import { Pergunta } from "@/processos/components/Gaveta";
import { REGIMES } from "@/processos/components/caso/EnvolvidosDaVenda";
import { fData } from "@/processos/format";
import { fTelefone } from "../datas";
import { ESTADOS_CIVIS, faltaEmPalavras, fraseDoVista, useAgirNosVendedores, useVendedores, type PessoaVendedor, type Vendedor, type VendedorPessoa } from "../vendedores";
import { Contato } from "./Caso";
import { GavetaVendedor } from "./GavetaVendedor";

const ORIGEM: Record<string, string> = { vista: "veio do Vista", manual: "cadastrado aqui", matricula: "pela matrícula", atendimento: "pelo atendimento", venda: "por uma venda" };

const endereco = (p: PessoaVendedor): string | null => {
  const e = p.endereco;
  return [[e.logradouro, e.numero, e.complemento].filter(Boolean).join(", "), e.bairro, [e.cidade, e.uf].filter(Boolean).join("/"), e.cep].filter(Boolean).join(" · ") || null;
};

function Fatos({ fatos }: { fatos: [string, React.ReactNode][] }) {
  return (
    <dl>
      {fatos.filter(([, v]) => v).map(([k, v]) => (
        <div key={k} className="flex justify-between gap-4 border-b border-border py-[9px] last:border-0">
          <dt className="text-muted-foreground">{k}</dt><dd className="text-right font-semibold [overflow-wrap:anywhere]">{v}</dd>
        </div>
      ))}
    </dl>
  );
}

const fatosDe = (p: PessoaVendedor): [string, React.ReactNode][] => [
  ["Telefone", p.telefone ? <Contato key="tel" telefone={p.telefone} /> : null],
  ["Outros telefones", p.outros_telefones.map((t) => fTelefone(t) ?? t).join(", ")],
  ["E-mail", p.email],
  ["CPF", p.cpf],
  ["RG", p.rg ? [p.rg, p.rg_orgao_expedidor].filter(Boolean).join(" ") : null],
  ["Nascimento", p.data_nascimento ? fData(p.data_nascimento) : null],
  ["Estado civil", p.estado_civil ? [ESTADOS_CIVIS[p.estado_civil], p.regime_bens ? REGIMES[p.regime_bens] : null].filter(Boolean).join(", ") : null],
  ["Profissão", p.profissao],
  ["Endereço", endereco(p)],
];

function Cartao({ v, aoEditar, aoTirar }: { v: Vendedor; aoEditar: (() => void) | null; aoTirar: (() => void) | null }) {
  const nome = v.nome ?? "Sem nome";
  const falta = faltaEmPalavras(v.falta);
  return (
    <li className="rounded-[11px] border border-border px-4 py-3" data-testid="vendedor">
      <h3 className="text-base font-semibold [overflow-wrap:anywhere]">{nome}</h3>
      <Meta>{[v.tipo === "empresa" ? "Empresa proprietária" : "Proprietário(a)", v.origem ? ORIGEM[v.origem] : null].filter(Boolean).join(", ")}</Meta>
      {v.tipo === "pessoa" ? <Fatos fatos={[...fatosDe(v), ["Captado por", v.veiculo_captacao], ["Observações", v.observacoes]]} />
        : <Fatos fatos={[["CNPJ", v.cnpj], ["Telefone", v.telefone ? <Contato key="tel" telefone={v.telefone} /> : null], ["E-mail", v.email], ["Observações", v.observacoes]]} />}
      {falta ? <Meta>{falta}</Meta> : null}
      {v.conjuge ? (
        <div className="mt-3 border-t border-border pt-3" data-testid="conjuge-do-vendedor">
          <h4 className="font-semibold [overflow-wrap:anywhere]">{v.conjuge.nome ?? "Sem nome"}</h4>
          <Meta>Cônjuge</Meta>
          <Fatos fatos={fatosDe(v.conjuge)} />
          {v.conjuge.falta.length ? <Meta>{faltaEmPalavras(v.conjuge.falta)}</Meta> : null}
        </div>
      ) : null}
      {aoEditar || aoTirar ? (
        <div className="mt-3 flex flex-wrap gap-3">
          {aoEditar ? <Btn type="button" variant="outline" onClick={aoEditar} aria-label={`Editar ${nome}`}>Editar</Btn> : null}
          {aoTirar ? <Btn type="button" variant="outline" onClick={aoTirar} aria-label={`Tirar ${nome} deste imóvel`}>Tirar deste imóvel</Btn> : null}
        </div>
      ) : null}
    </li>
  );
}

/** `ativo` = the module is on (the server decides again). */
export function VendedoresDoLead({ casoId, ativo }: { casoId: string; ativo: boolean }) {
  const q = useVendedores(casoId);
  const acoes = useAgirNosVendedores(casoId);
  const [gaveta, setGaveta] = useState<"novo" | VendedorPessoa | null>(null);
  const [tirando, setTirando] = useState<Vendedor | null>(null);
  const [pendentes, setPendentes] = useState(false);
  const d = q.data;
  const pode = ativo && !!d?.pode_editar;
  const frase = d ? fraseDoVista(d) : null;

  return (
    <WorkBox aria-labelledby="vend-h" aria-busy={q.isRefreshing || undefined} data-testid="vendedores">
      <h2 id="vend-h" className="text-lg font-semibold">Vendedores</h2>
      <Meta>O proprietário do imóvel e o cônjuge. Valem para todos os leads deste imóvel.</Meta>
      {q.showSkeleton ? <div className="mt-3"><ListSkeleton rows={1} /></div> : null}
      {q.isError && !d ? <div className="mt-3"><Alerta onAtualizar={() => void q.refetch()}>Não consegui carregar os vendedores.</Alerta></div> : null}
      {d ? (
        <div className="mt-3 grid gap-3">
          {!d.imovel ? <Meta>Este lead não tem imóvel.</Meta> : !d.no_catalogo ? <Meta>O imóvel {d.imovel.codigo} não está no nosso cadastro.</Meta> : null}
          {d.vendedores.length ? (
            <ul className="grid gap-3">
              {d.vendedores.map((v) => (
                <Cartao key={v.id} v={v} aoEditar={pode && v.tipo === "pessoa" ? () => { acoes.limpar(); setGaveta(v); } : null}
                  aoTirar={pode && v.pode_tirar ? () => { acoes.limpar(); setTirando(v); } : null} />
              ))}
            </ul>
          ) : d.no_catalogo ? <p>{frase ?? "Ainda não sabemos quem vende este imóvel."}</p> : null}
          {d.vendedores.length && frase ? <Meta>{frase}</Meta> : null}
          {pendentes ? <Alerta>Um dado veio de um documento. A sua mudança foi enviada para o administrador confirmar; o resto foi salvo.</Alerta> : null}
          {acoes.falha && !gaveta && !tirando ? <Alerta>{acoes.falha.mensagem}</Alerta> : null}
          {pode ? (
            <div className="flex flex-wrap gap-3">
              <Btn type="button" variant="outline" busy={acoes.ocupado === "importar"} onClick={() => acoes.agir({ tipo: "importar" })}>Buscar no Vista</Btn>
              <Btn type="button" variant="outline" onClick={() => { acoes.limpar(); setGaveta("novo"); }}>Cadastrar vendedor</Btn>
            </div>
          ) : null}
        </div>
      ) : null}
      {gaveta ? (
        <GavetaVendedor vendedor={gaveta === "novo" ? null : gaveta} ocupado={acoes.ocupado !== null} falha={acoes.falha} aoFechar={() => { setGaveta(null); acoes.limpar(); }}
          aoSalvar={(corpo) => acoes.agir(gaveta === "novo" ? { tipo: "registrar", corpo } : { tipo: "editar", id: gaveta.id, corpo },
            (r) => { setGaveta(null); setPendentes(!!r.pendentes?.length); })} />
      ) : null}
      <Pergunta aberta={!!tirando} aoFechar={() => { setTirando(null); acoes.limpar(); }} titulo="Tirar deste imóvel?">
        <div className="grid gap-4">
          <p>{tirando?.nome ?? "Esta pessoa"} deixa de ser proprietário(a) deste imóvel. O cadastro da pessoa continua, e o Vista não a traz de volta.</p>
          {acoes.falha ? <Alerta>{acoes.falha.mensagem}</Alerta> : null}
          <div className="flex flex-wrap gap-3">
            <Btn type="button" variant="primary" busy={acoes.ocupado === "tirar"} onClick={() => tirando && acoes.agir({ tipo: "tirar", id: tirando.id }, () => setTirando(null))}>Sim, tirar</Btn>
            <Btn type="button" variant="outline" onClick={() => { setTirando(null); acoes.limpar(); }}>Cancelar</Btn>
          </div>
        </div>
      </Pergunta>
    </WorkBox>
  );
}
