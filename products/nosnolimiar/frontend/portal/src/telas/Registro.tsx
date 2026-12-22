import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { useConfirm } from "@noctusai/lib/components/confirm/ConfirmProvider";
import { useApagarRegistro, useConcluirRegistro, useDescartarMudancas, useRegistro } from "../dados/useDiario";
import { diaLongo, hora } from "../infra/formatos";
import { useAvisar } from "../componentes/avisos";
import { Carregando, Falha, RecusaDe, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { CorpoDoRegistro, dataDoRegistro, versaoNova } from "../componentes/registro";
import { diario as t, escrita, geral } from "../textos/pendentes";
import { AVISO_APAGADO } from "../textos/oficiais";

export default function Registro() {
  useTituloDaPagina(t.pagina);
  const { id = "" } = useParams();
  const consulta = useRegistro(id);
  const apagar = useApagarRegistro();
  const enviar = useConcluirRegistro();
  const descartar = useDescartarMudancas();
  const confirmar = useConfirm();
  const avisar = useAvisar();
  const navegar = useNavigate();
  const r = consulta.data;

  if (!r || consulta.isError) {
    return (
      <div className="pilha leitura">
        <Titulo>{t.pagina}</Titulo>
        {consulta.isError ? <Falha erro={consulta.error} aoTentar={() => void consulta.refetch()} tentando={consulta.isFetching} /> : <Carregando linhas={4} />}
        <Link to="/diario" className="link">{geral.voltar}</Link>
      </div>
    );
  }
  if (r.status === "rascunho") return <Navigate to={`/diario/${r.id}/escrever`} replace />;

  const aoApagar = async () => {
    const c = t.confirmarApagar;
    if (!(await confirmar({ title: c.titulo, description: c.texto, confirmLabel: c.sim, cancelLabel: c.nao, tone: "danger" }))) return;
    apagar.mutate(r.id, {
      onSuccess: () => {
        avisar(AVISO_APAGADO);
        navegar("/diario", { replace: true });
      },
    });
  };

  const aoDescartar = async () => {
    const c = escrita.confirmarDescartar;
    if (!(await confirmar({ title: c.titulo, description: c.texto, confirmLabel: c.sim, cancelLabel: c.nao, tone: "danger" }))) return;
    descartar.mutate(r.id, { onSuccess: () => avisar(escrita.mudancasDescartadas) });
  };
  const ocupado = enviar.isPending || descartar.isPending;

  return (
    <article className="pilha leitura">
      <Link to="/diario" className="link">{geral.voltar}</Link>
      <Titulo>{t.registroDe} {diaLongo(dataDoRegistro(r))}</Titulo>
      <p className="ajuda">{hora(dataDoRegistro(r))}</p>
      {r.pending && (
        <section className="nota pilha pilha--curta" aria-labelledby="mudancas">
          <h2 id="mudancas" className="lead">{t.pendentes.titulo}</h2>
          <p>{t.pendentes.texto}</p>
          <details>
            <summary>{t.pendentes.ver}</summary>
            <CorpoDoRegistro registro={versaoNova(r)} />
          </details>
          <RecusaDe erro={enviar.error ?? descartar.error} />
          <button type="button" className="botao" disabled={ocupado} onClick={() => enviar.mutate(r.id, { onSuccess: () => avisar(escrita.mudancasEnviadas) })}>
            {enviar.isPending ? escrita.enviandoMudancas : escrita.enviarMudancas}
          </button>
          <button type="button" className="botao botao--texto" disabled={ocupado} onClick={() => void aoDescartar()}>{escrita.descartarMudancas}</button>
        </section>
      )}
      {r.pending && <p className="rotulo">{t.pendentes.versaoAtual}</p>}
      <CorpoDoRegistro registro={r} />
      <RecusaDe erro={apagar.error} />
      <Link to={`/diario/${r.id}/escrever`} className="botao botao--contorno">{r.pending ? t.pendentes.continuar : t.editar}</Link>
      <button type="button" className="botao botao--texto" disabled={apagar.isPending} onClick={() => void aoApagar()}>
        {apagar.isPending ? t.apagando : t.apagar}
      </button>
    </article>
  );
}
