/**
 * `/parceiros` — corretores parceiros (de outras imobiliárias), cadastrados UMA vez e usados pelos módulos (hoje o
 * chaveiro: quem retirou a chave). Lista com busca por nome / imobiliária; "Cadastrar parceiro" abre o formulário com
 * o mínimo (nome, CPF, RG, e-mail, telefone, imobiliária); uma linha abre a edição (`?editar=<id>`), onde também se
 * arquiva / reativa (admin; o arquivado sai das listas de escolha). CPF e RG só aparecem mascarados.
 */
import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useBreadcrumbTrail } from "@noctusai/lib/design-system";
import {
  ChoicePill,
  QueryStates,
  WORK_PAGE,
  WORK_TOOLBAR_FIELD,
  WorkButton,
  WorkCell,
  WorkEmpty,
  WorkHeader,
  WorkList,
  WorkListHead,
  WorkRow,
  WorkScreen,
  useOnOpen,
} from "@noctusai/lib/components";

import { ParceiroDrawer } from "@/components/parceiros/ParceiroDrawer";
import { useParceiros } from "@/hooks/useParceiros";

function normal(s: string): string {
  return s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

export default function Parceiros() {
  useOnOpen("Parceiros");
  useBreadcrumbTrail([{ label: "Parceiros" }]);
  const [params, setParams] = useSearchParams();
  const [arquivados, setArquivados] = useState(false);
  const [busca, setBusca] = useState("");
  const [novoAberto, setNovoAberto] = useState(false);
  const lista = useParceiros({ arquivados });
  const editarId = params.get("editar");
  const emEdicao = editarId ? (lista.data ?? []).find((p) => p.id === editarId) ?? null : null;

  const filtrados = useMemo(() => {
    const termo = normal(busca.trim());
    const todos = lista.data ?? [];
    return termo ? todos.filter((p) => normal(`${p.nome} ${p.imobiliaria?.nome ?? ""}`).includes(termo)) : todos;
  }, [lista.data, busca]);

  const fecharEdicao = () => { params.delete("editar"); setParams(params, { replace: true }); };

  return (
    <WorkScreen>
      <div className={WORK_PAGE}>
        <WorkHeader
          title="Parceiros"
          action={<WorkButton type="button" variant="primary" onClick={() => setNovoAberto(true)}>Cadastrar parceiro</WorkButton>}
        />

        <div className="flex flex-wrap items-center gap-2.5" role="search">
          <label className="sr-only" htmlFor="parceiros-busca">Buscar por nome ou imobiliária</label>
          <input id="parceiros-busca" className={`${WORK_TOOLBAR_FIELD} min-w-[260px] flex-1`} value={busca}
            placeholder="Nome ou imobiliária" onChange={(e) => setBusca(e.target.value)} />
          <ChoicePill pressed={arquivados} onClick={() => setArquivados(!arquivados)}>Mostrar arquivados</ChoicePill>
        </div>

        <QueryStates
          q={lista}
          isEmpty={() => filtrados.length === 0}
          empty={<WorkEmpty>{busca ? "Nenhum parceiro encontrado." : "Nenhum corretor parceiro cadastrado ainda. Use “Cadastrar parceiro”."}</WorkEmpty>}
        >
          {() => (
            <div data-testid="parceiros-lista">
              <WorkListHead compact>
                <span>Nome</span><span>Imobiliária</span><span>Contato</span><span /><span>CPF</span><span>CRECI</span>
              </WorkListHead>
              <WorkList>
                {filtrados.map((p) => (
                  <WorkRow key={p.id} to={`/parceiros?editar=${encodeURIComponent(p.id)}`} compact ended={!!p.arquivado_em}>
                    <WorkCell col={1}><b>{p.nome}</b>{p.arquivado_em ? <small>Arquivado</small> : null}</WorkCell>
                    <WorkCell col={2}>{p.imobiliaria?.nome ?? "—"}</WorkCell>
                    <WorkCell col={4}><span>{p.telefone ?? "—"}</span><small>{p.email ?? ""}</small></WorkCell>
                    <WorkCell col={5} />
                    <WorkCell col={6}><small>{p.cpf_mascarado ?? "—"}</small></WorkCell>
                    <WorkCell col={7}><small>{p.creci ?? "—"}</small></WorkCell>
                  </WorkRow>
                ))}
              </WorkList>
            </div>
          )}
        </QueryStates>
      </div>
      {novoAberto ? <ParceiroDrawer parceiro={null} aoFechar={() => setNovoAberto(false)} /> : null}
      {emEdicao ? <ParceiroDrawer key={emEdicao.id} parceiro={emEdicao} aoFechar={fecharEdicao} /> : null}
    </WorkScreen>
  );
}
