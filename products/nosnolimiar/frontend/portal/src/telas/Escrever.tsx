import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useBlocker, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, DoorOpen } from "lucide-react";
import { useConfirm } from "@noctusai/lib/components/confirm/ConfirmProvider";
import { ApiError } from "@noctusai/lib/api";
import { isTransientError } from "@noctusai/lib/retry";
import { useApagarRegistro, useConcluirRegistro, useDescartarMudancas, useGuardarRegistro, useRegistro, useRegistros } from "../dados/useDiario";
import { Salvador, type SituacaoSalvar } from "../dados/salvador";
import type { Registro, RegistroInput } from "../dados/tipos";
import { codigoDe, mensagemDeErro } from "../infra/api";
import { useSaida } from "../infra/saida";
import { useAvisar } from "../componentes/avisos";
import { Carregando, Falha, Recusa, RecusaDe, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { Moldura } from "../componentes/moldura";
import { versaoNova } from "../componentes/registro";
import { AntesDeEscrever, NUMERO_DE_PASSOS, orientacaoDoPasso, Passo, type Valores } from "../componentes/passos";
import { diario, escrita as t, leitura, saida as textoSaida } from "../textos/pendentes";
import { AVISO_APAGADO, AVISO_SALVO, AVISO_SALVO_LEVAR, irParaPasso, PASSOS, passoDe, SALVAR_REGISTRO, VALIDACAO } from "../textos/oficiais";
import g1 from "../assets/imagens/g1.webp";
import g2 from "../assets/imagens/g2.webp";
import g3 from "../assets/imagens/g3.webp";
import g4 from "../assets/imagens/g4.webp";
import g5 from "../assets/imagens/g5.webp";
import g6 from "../assets/imagens/g6.webp";
import g7 from "../assets/imagens/g7.webp";

const FIGURAS = [g1, g2, g3, g4, g5, g6, g7];

function SaidaRapida() {
  const { saidaRapida } = useSaida();
  return (
    <button type="button" className="botao botao--contorno botao--menor" onClick={() => void saidaRapida()}>
      <DoorOpen aria-hidden="true" />
      {textoSaida.rapida}
    </button>
  );
}

const MolduraDaEscrita = ({ children }: { children: React.ReactNode }) => (
  <Moldura sair escrita acoes={<SaidaRapida />}>
    <div className="pilha leitura">{children}</div>
  </Moldura>
);

/** `/diario/novo`. The first time, says who reads it before she writes a word. */
export function EscreverNovo() {
  useTituloDaPagina(t.pagina);
  const registros = useRegistros();
  const navegar = useNavigate();
  const [ciente, setCiente] = useState(false);
  if (ciente) return <MolduraDaEscrita><Escrita registro={null} /></MolduraDaEscrita>;
  if (registros.isPending) return <MolduraDaEscrita><Carregando /></MolduraDaEscrita>;
  // When the list cannot be read, the notice is shown again rather than skipped.
  if (registros.data?.some((r) => r.status === "concluida")) return <MolduraDaEscrita><Escrita registro={null} /></MolduraDaEscrita>;
  return (
    <MolduraDaEscrita>
      <Titulo>{leitura.titulo}</Titulo>
      <AntesDeEscrever aoSeguir={() => setCiente(true)} aoVoltar={() => navegar("/diario")} />
    </MolduraDaEscrita>
  );
}

/** `/diario/:id/escrever`: finishes a draft or changes a concluded entry. */
export function EscreverExistente() {
  useTituloDaPagina(t.pagina);
  const { id = "" } = useParams();
  const [carregado, setCarregado] = useState<Registro | null>(null);
  // Read once, fresh. From here on the page owns the text: a background refresh must never replace what she types.
  const consulta = useRegistro(id, !carregado);
  useEffect(() => {
    if (!carregado && consulta.data && !consulta.isPlaceholderData && !consulta.isFetching) setCarregado(consulta.data);
  }, [carregado, consulta.data, consulta.isPlaceholderData, consulta.isFetching]);
  return (
    <MolduraDaEscrita>
      {carregado ? (
        <Escrita key={carregado.id} registro={carregado} />
      ) : consulta.isError ? (
        <Falha erro={consulta.error} aoTentar={() => void consulta.refetch()} tentando={consulta.isFetching} />
      ) : (
        <Carregando />
      )}
    </MolduraDaEscrita>
  );
}

const valoresDe = (registro: Registro | null): Valores => {
  const r = registro && versaoNova(registro);
  return {
  happened: r?.happened ?? "",
  mind: r?.mind ?? "",
  emotions: r?.emotions ?? [],
  did: r?.did ?? "",
  question_id: r?.question_id ?? null,
  answer: r?.answer ?? "",
  awakened_ids: r?.awakened_ids ?? [],
  extra: r?.extra ?? "",
  bring: r?.bring ?? null,
  };
};

function faltaNoPasso(passo: number, v: Valores): string | undefined {
  if (passo === 1 && !v.happened.trim()) return VALIDACAO.passo1;
  if (passo === 5 && !v.question_id) return VALIDACAO.passo5;
  if (passo === 7 && !v.bring) return VALIDACAO.passo7;
  return undefined;
}
const primeiroPassoIncompleto = (v: Valores) => [1, 5, 7].find((n) => faltaNoPasso(n, v));
/** Draft reopened: continue where the writing stopped. */
const passoInicial = (r: Registro | null) => (r?.status === "rascunho" ? (primeiroPassoIncompleto(valoresDe(r)) ?? NUMERO_DE_PASSOS) : 1);

function Escrita({ registro }: { registro: Registro | null }) {
  const editando = registro?.status === "concluida";
  const [valores, setValores] = useState(() => valoresDe(registro));
  const [passo, setPasso] = useState(() => passoInicial(registro));
  const [erroDoPasso, setErroDoPasso] = useState<string>();
  const [situacao, setSituacao] = useState<{ nome: SituacaoSalvar; erro: unknown }>({ nome: "parado", erro: null });
  const [concluindo, setConcluindo] = useState(false);
  const [passoFaltando, setPassoFaltando] = useState<number | null>(null);
  const [mudouDePasso, setMudouDePasso] = useState(false);
  /** Changes to a concluded entry that Mônica does not see yet, here or on the server. */
  const [mudou, setMudou] = useState(Boolean(registro?.pending));
  const mudancasNoServidor = useRef(Boolean(registro?.pending));
  const idAtual = useRef(registro?.id ?? null);
  const liberado = useRef(false);

  const guardar = useGuardarRegistro();
  const concluir = useConcluirRegistro();
  const apagar = useApagarRegistro();
  const descartar = useDescartarMudancas();
  const { registrarEscritor, emSaida } = useSaida();
  const confirmar = useConfirm();
  const avisar = useAvisar();
  const navegar = useNavigate();

  const enviar = useRef(guardar.mutateAsync);
  enviar.current = guardar.mutateAsync;
  const todos = useRef(valores);

  const [salvador] = useState(
    () =>
      // By itself in both cases: a draft and the changes to a concluded entry are private until she sends them.
      new Salvador<RegistroInput>({
        passageiro: isTransientError,
        aoMudar: (nome, erro) => setSituacao({ nome, erro }),
        enviar: async (campos) => {
          // Nothing written yet: an empty draft would only clutter the diary.
          if (!idAtual.current && !Object.values(todos.current).some((v) => v && String(v).trim())) return;
          // Set before the answer: a save whose answer got lost may still have reached the server.
          mudancasNoServidor.current = true;
          try {
            const salvo = await enviar.current({ id: idAtual.current, campos });
            idAtual.current = salvo.id;
          } catch (erro) {
            if (!idAtual.current || editando || !(erro instanceof ApiError) || erro.status !== 404) throw erro;
            // The draft was deleted on another device while she typed here: keep her words in a new one.
            const { question_id, bring, ...textos } = todos.current;
            const salvo = await enviar.current({
              id: null,
              campos: { ...textos, ...(question_id && { question_id }), ...(bring && { bring }) },
            });
            idAtual.current = salvo.id;
          }
          // Reloading (a phone does it by itself) must reopen this draft. The router is not told: same screen.
          const endereco = `/diario/${idAtual.current}/escrever`;
          if (window.location.pathname === "/diario/novo") window.history.replaceState(window.history.state, "", endereco);
        },
      }),
  );

  useEffect(() => () => salvador.encerrar(), [salvador]);
  // Idle sign-out, "Sair" and the quick exit all store the text first.
  useEffect(
    () => registrarEscritor({ pendente: () => salvador.temPendencia(), guardar: () => salvador.salvarAgora() }),
    [registrarEscritor, salvador],
  );

  useEffect(() => {
    const segurar = (evento: BeforeUnloadEvent) => {
      if (salvador.temPendencia() && !emSaida()) evento.preventDefault();
    };
    // The page is going to the background: a phone may never bring it back.
    const esconder = () => {
      if (document.visibilityState === "hidden" && salvador.temPendencia()) salvador.salvarAgora().catch(() => undefined);
    };
    window.addEventListener("beforeunload", segurar);
    document.addEventListener("visibilitychange", esconder);
    return () => {
      window.removeEventListener("beforeunload", segurar);
      document.removeEventListener("visibilitychange", esconder);
    };
  }, [salvador, emSaida]);

  const bloqueio = useBlocker(useCallback(() => salvador.temPendencia() && !liberado.current, [salvador]));
  useEffect(() => {
    if (bloqueio.state !== "blocked") return;
    let vivo = true;
    void (async () => {
      const guardou = await salvador.salvarAgora().then(() => true, () => false);
      if (!vivo) return;
      if (guardou) return bloqueio.proceed();
      const c = t.sairSemSalvar;
      const sair = await confirmar({ title: c.titulo, description: c.texto, confirmLabel: c.sim, cancelLabel: c.nao, tone: "danger" });
      if (!vivo) return;
      if (!sair) return bloqueio.reset();
      await salvador.descartar();
      bloqueio.proceed();
    })();
    return () => { vivo = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- one decision per blocked navigation
  }, [bloqueio.state]);

  const mudar = (campos: RegistroInput) => {
    todos.current = { ...todos.current, ...campos };
    setValores(todos.current);
    setErroDoPasso(undefined);
    setMudou(true);
    salvador.definir(campos);
  };

  const irPara = (destino: number) => {
    setErroDoPasso(undefined);
    setPassoFaltando(null);
    setMudouDePasso(true);
    setPasso(destino);
    window.scrollTo?.({ top: 0 });
  };

  const voltarPasso = () => (passo === 1 ? navegar(editando ? `/diario/${registro.id}` : "/diario") : irPara(passo - 1));

  const finalizar = async () => {
    setConcluindo(true);
    concluir.reset();
    try {
      await salvador.salvarAgora();
      const id = idAtual.current;
      if (!id) return; // unreachable once step 1 is filled; the save above reports its own failure
      await concluir.mutateAsync(id);
      liberado.current = true;
      avisar(editando ? t.mudancasEnviadas : `${valores.bring === "sim" ? AVISO_SALVO_LEVAR : AVISO_SALVO} ${t.podeLer}`);
      navegar(`/diario/${id}`, { replace: true });
    } catch (erro) {
      if (codigoDe(erro) === "ANOTACAO_INCOMPLETA") setPassoFaltando(passoDoCampo(erro as ApiError));
    } finally {
      setConcluindo(false);
    }
  };

  const aoEnviar = (evento: FormEvent) => {
    evento.preventDefault();
    const falta = faltaNoPasso(passo, valores);
    if (falta) {
      setErroDoPasso(falta);
      return;
    }
    if (passo < NUMERO_DE_PASSOS) return irPara(passo + 1);
    concluirAgora();
  };

  const concluirAgora = () => {
    const incompleto = primeiroPassoIncompleto(valores);
    if (incompleto) {
      irPara(incompleto);
      setErroDoPasso(faltaNoPasso(incompleto, valores));
      return;
    }
    void finalizar();
  };

  const aoApagar = async () => {
    const c = diario.confirmarApagar;
    if (!(await confirmar({ title: c.titulo, description: c.textoRascunho, confirmLabel: c.sim, cancelLabel: c.nao, tone: "danger" }))) return;
    await salvador.descartar();
    const id = idAtual.current;
    if (id) {
      try {
        await apagar.mutateAsync(id);
      } catch {
        return; // shown below through `apagar.error`; the draft is still there
      }
    }
    liberado.current = true;
    avisar(AVISO_APAGADO);
    navegar("/diario", { replace: true });
  };

  const aoDescartar = async () => {
    const c = t.confirmarDescartar;
    if (!(await confirmar({ title: c.titulo, description: c.texto, confirmLabel: c.sim, cancelLabel: c.nao, tone: "danger" }))) return;
    await salvador.descartar();
    const id = idAtual.current;
    if (id && mudancasNoServidor.current) {
      try {
        await descartar.mutateAsync(id);
      } catch {
        return; // shown below through `descartar.error`; the changes are still there
      }
    }
    liberado.current = true;
    avisar(t.mudancasDescartadas);
    navegar(`/diario/${id}`, { replace: true });
  };

  const semMudancas = editando && !mudou;
  const ultimo = passo === NUMERO_DE_PASSOS;
  return (
    <form className="pilha escrita" noValidate onSubmit={aoEnviar}>
      <div className="escrita__topo">
        <button type="button" className="botao-icone" onClick={voltarPasso} aria-label={t.voltarPasso}>
          <ArrowLeft aria-hidden="true" />
        </button>
        <div className="escrita__progresso">
          <p className="sobretitulo">{passoDe(passo)}</p>
          <progress value={passo} max={NUMERO_DE_PASSOS} aria-label={passoDe(passo)} />
        </div>
        <img src={FIGURAS[passo - 1]} alt="" width={400} height={365} className="escrita__figura" />
      </div>
      {editando && passo === 1 && (
        <div className="nota">
          <p><strong>{t.editando}</strong></p>
          <p>{t.avisoEdicao}</p>
        </div>
      )}
      <Titulo key={passo} focar={mudouDePasso}>{PASSOS[passo as 1].titulo}</Titulo>
      <p>{orientacaoDoPasso(passo)}</p>
      <Passo numero={passo} valores={valores} mudar={mudar} erro={erroDoPasso} />

      {situacao.nome === "erro" ? (
        <Recusa>
          <p><strong>{t.situacao.erro}.</strong> {mensagemDeErro(situacao.erro)}</p>
          <p>{situacao.erro instanceof ApiError && situacao.erro.status === 401 ? t.erroAjudaExpirou : t.erroAjuda}</p>
          <button type="button" className="botao botao--contorno botao--menor" onClick={() => void salvador.salvarAgora().catch(() => undefined)}>{t.guardarAgora}</button>
        </Recusa>
      ) : (
        <p className="situacao" role="status">{situacao.nome === "parado" ? "" : editando && situacao.nome === "salvo" ? t.situacao.salvoEdicao : t.situacao[situacao.nome]}</p>
      )}
      {ultimo && <p className="nota">{editando ? t.avisoEdicao : leitura.aoSalvar}</p>}
      <RecusaDe erro={concluir.error} />
      {passoFaltando && (
        <button type="button" className="botao botao--contorno" onClick={() => irPara(passoFaltando)}>{t.irParaPassoFaltando(passoFaltando)}</button>
      )}
      {!(ultimo && semMudancas) && (
        <button type="submit" className="botao" disabled={concluindo}>
          {!ultimo ? irParaPasso(passo + 1) : editando ? (concluindo ? t.enviandoMudancas : t.enviarMudancas) : SALVAR_REGISTRO}
        </button>
      )}
      {editando && mudou && !ultimo && (
        <button type="button" className="botao botao--contorno" disabled={concluindo} onClick={concluirAgora}>
          {concluindo ? t.enviandoMudancas : t.enviarMudancas}
        </button>
      )}
      {editando && mudou && (
        <button type="button" className="botao botao--texto" disabled={concluindo || descartar.isPending} onClick={() => void aoDescartar()}>{t.descartarMudancas}</button>
      )}
      {editando && <Link to={`/diario/${registro.id}`} className="link">{t.voltarRegistro}</Link>}
      <RecusaDe erro={descartar.error} />
      {!editando && idAtual.current && (
        <button type="button" className="botao botao--texto" disabled={apagar.isPending} onClick={() => void aoApagar()}>
          {apagar.isPending ? diario.apagando : diario.apagarRascunho}
        </button>
      )}
      <RecusaDe erro={apagar.error} />
      <p className="ajuda"><strong>{textoSaida.rapida}:</strong> {textoSaida.rapidaAjuda}</p>
    </form>
  );
}

function passoDoCampo(erro: ApiError): number | null {
  const campos = erro.field("fields");
  const primeiro = Array.isArray(campos) ? campos[0] : null;
  return primeiro === "happened" ? 1 : primeiro === "question_id" ? 5 : primeiro === "bring" ? 7 : null;
}
