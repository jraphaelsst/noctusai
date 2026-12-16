/**
 * `/chaveiro` — every key the office holds: where it is now (no escritório / retirada / com o proprietário / perdida /
 * baixada), with whom and since when. One search box takes a key reference (CH-000123, also what the label's QR
 * opens) or an imóvel code; a second filters by who has the key. "Cadastrar chave" registers new keys; "Imprimir
 * etiquetas" prints the labels of the keys on screen. A row opens the key's page (history, withdraw, return, termo).
 */
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";
import {
  ChoicePill,
  QueryStates,
  StagePill,
  WORK_PAGE,
  WORK_TOOLBAR_FIELD,
  WorkAlert,
  WorkButton,
  WorkCell,
  WorkEmpty,
  WorkHeader,
  WorkList,
  WorkListHead,
  WorkRow,
  WorkScreen,
  useDebouncedValue,
  useOnOpen,
} from "@noctusai/lib/components";

import { NovaChaveDrawer } from "@/components/chaveiro/NovaChaveDrawer";
import {
  PORTADOR_ROTULO,
  STATUS_COR,
  STATUS_ROTULO,
  type FiltrosChaves,
  type StatusChave,
  abrirPdf,
  desdeQuando,
  urlEtiquetas,
  useChaves,
} from "@/hooks/useChaveiro";

const STATUS: StatusChave[] = ["no_escritorio", "retirada", "com_proprietario", "perdida", "baixada"];

export default function ChaveiroLista() {
  useOnOpen("Chaveiro");
  useBreadcrumbTrail([{ label: "Chaveiro" }]);
  const navigate = useNavigate();
  const [status, setStatus] = useState<StatusChave | undefined>(undefined);
  const [busca, setBusca] = useState("");
  const [portador, setPortador] = useState("");
  const [novaAberta, setNovaAberta] = useState(false);
  const [erroPdf, setErroPdf] = useState<string | null>(null);
  const q = useDebouncedValue(busca.trim(), 300);
  const quem = useDebouncedValue(portador.trim(), 300);
  const filtros: FiltrosChaves = { status, q: q || undefined, portador: quem || undefined };
  const lista = useChaves(filtros);
  const contagem = lista.data?.por_status;

  const imprimir = () => {
    const ids = (lista.data?.chaves ?? []).filter((c) => c.status !== "baixada").map((c) => c.referencia);
    setErroPdf(null);
    abrirPdf(urlEtiquetas({ ids })).catch((e: Error) => setErroPdf(e.message));
  };

  return (
    <WorkScreen>
      <div className={WORK_PAGE}>
        <WorkHeader
          title="Chaveiro"
          action={
            <div className="flex flex-wrap gap-2.5">
              <WorkButton type="button" variant="outline" onClick={imprimir} disabled={!lista.data?.chaves.length}>Imprimir etiquetas</WorkButton>
              <WorkButton type="button" variant="primary" onClick={() => setNovaAberta(true)}>Cadastrar chave</WorkButton>
            </div>
          }
        />

        <div className="flex flex-wrap items-center gap-2.5" role="search">
          <label className="sr-only" htmlFor="chaveiro-busca">Buscar por chave ou imóvel</label>
          <input id="chaveiro-busca" className={`${WORK_TOOLBAR_FIELD} min-w-[260px] flex-1`} value={busca}
            placeholder="Chave (CH-000123) ou imóvel (ONE10520)" onChange={(e) => setBusca(e.target.value)} />
          <label className="sr-only" htmlFor="chaveiro-portador">Com quem está</label>
          <input id="chaveiro-portador" className={`${WORK_TOOLBAR_FIELD} min-w-[200px]`} value={portador}
            placeholder="Com quem está" onChange={(e) => setPortador(e.target.value)} />
        </div>

        <div className="flex flex-wrap gap-2" aria-label="Situação">
          <ChoicePill pressed={!status} onClick={() => setStatus(undefined)}>Todas</ChoicePill>
          {STATUS.map((s) => (
            <ChoicePill key={s} pressed={status === s} onClick={() => setStatus(status === s ? undefined : s)}>
              {STATUS_ROTULO[s]}{contagem ? ` (${contagem[s] ?? 0})` : ""}
            </ChoicePill>
          ))}
        </div>

        {erroPdf ? <WorkAlert>{erroPdf}</WorkAlert> : null}

        <QueryStates
          q={lista}
          isEmpty={(d) => d.chaves.length === 0}
          empty={<WorkEmpty>{q || quem || status ? "Nenhuma chave encontrada com esses filtros." : "Nenhuma chave cadastrada ainda. Use “Cadastrar chave”."}</WorkEmpty>}
        >
          {(d) => (
            <div data-testid="chaveiro-lista">
              <WorkListHead compact>
                <span>Chave</span><span>Imóvel</span><span>Situação</span><span /><span>Com quem</span><span>Desde</span>
              </WorkListHead>
              <WorkList>
                {d.chaves.map((c) => (
                  <WorkRow key={c.id} to={`/chaveiro/${c.referencia}`} compact ended={c.status === "baixada"}>
                    <WorkCell col={1}><b>{c.referencia}</b><small>{c.tipo_rotulo}{c.descricao ? ` · ${c.descricao}` : ""}</small></WorkCell>
                    <WorkCell col={2}>{c.codigo_imovel}</WorkCell>
                    <WorkCell col={4}><StagePill color={STATUS_COR[c.status]} label={c.status_rotulo} /></WorkCell>
                    <WorkCell col={5} />
                    <WorkCell col={6}>
                      {c.portador_atual ? (<><b>{c.portador_atual.nome}</b><small>{PORTADOR_ROTULO[c.portador_atual.tipo]}</small></>) : <small>—</small>}
                    </WorkCell>
                    <WorkCell col={7}><small>{c.portador_atual ? desdeQuando(c.portador_atual.desde) : ""}</small></WorkCell>
                  </WorkRow>
                ))}
              </WorkList>
            </div>
          )}
        </QueryStates>
      </div>
      {novaAberta ? (
        <NovaChaveDrawer
          aberto
          aoFechar={() => setNovaAberta(false)}
          aoCriar={(chaves) => { if (chaves.length === 1) navigate(`/chaveiro/${chaves[0].referencia}`); }}
        />
      ) : null}
    </WorkScreen>
  );
}
