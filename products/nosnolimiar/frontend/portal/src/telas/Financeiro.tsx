import { formatCents } from "@noctusai/lib/organ-kit/money";
import { useFinanceiro } from "../dados/useSessoes";
import type { Lancamento } from "../dados/tipos";
import { dataSimples, diaLongo } from "../infra/formatos";
import { Atualizando, Carregando, Falha, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { financeiro as t } from "../textos/pendentes";

function Linha({ item }: { item: Lancamento }) {
  const parcial = item.settled_cents > 0 && item.settled_cents < item.amount_cents;
  return (
    <li className="cartao linha-valor">
      <div className="pilha pilha--curta">
        <p><strong>{item.session_starts_at ? `${t.sessaoDe} ${diaLongo(item.session_starts_at)}` : t.semSessao}</strong></p>
        <p className="etiquetas">
          <span className={item.overdue ? "etiqueta etiqueta--atencao" : "etiqueta"}>
            {item.overdue ? t.atrasado : (t.situacao[item.status] ?? t.aberto)}
          </span>
        </p>
        {item.due_date && item.settled_cents < item.amount_cents && (
          <p className="ajuda">{item.overdue ? t.venceu : t.vence} {dataSimples(item.due_date)}</p>
        )}
        {parcial && <p className="ajuda">{t.pagoAte}: {formatCents(item.settled_cents)}</p>}
      </div>
      <p className="lead">{formatCents(item.amount_cents)}</p>
    </li>
  );
}

export default function Financeiro() {
  useTituloDaPagina(t.pagina);
  const financeiro = useFinanceiro();
  const dado = financeiro.data;
  return (
    <div className="pilha leitura">
      <Titulo>{t.titulo}</Titulo>
      <p>{t.texto}</p>
      <Atualizando ativo={financeiro.isFetching && !!dado} />
      {!dado ? (
        financeiro.isError ? <Falha erro={financeiro.error} aoTentar={() => void financeiro.refetch()} tentando={financeiro.isFetching} /> : <Carregando linhas={4} />
      ) : (
        <>
          <dl className="totais">
            <div className="cartao"><dt>{t.pago}</dt><dd>{formatCents(dado.paid_cents)}</dd></div>
            <div className="cartao"><dt>{t.aberto}</dt><dd>{formatCents(dado.open_cents)}</dd>
              {dado.overdue_cents > 0 && <dd className="totais__parte">{t.sendo} {formatCents(dado.overdue_cents)} {t.emAtraso}</dd>}
            </div>
          </dl>
          {dado.entries.length === 0 ? (
            <p className="cartao">{t.vazio}</p>
          ) : (
            <ul className="lista">{dado.entries.map((item, i) => <Linha key={`${item.session_starts_at}-${i}`} item={item} />)}</ul>
          )}
        </>
      )}
    </div>
  );
}
