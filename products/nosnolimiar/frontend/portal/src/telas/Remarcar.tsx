import { useId, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { useConfirm } from "@noctusai/lib/components/confirm/ConfirmProvider";
import { estaAberto, remarcacaoChaves, useHorarios, usePedidos, usePedirRemarcacao, useResponderPedido } from "../dados/useRemarcacao";
import { useSessoes } from "../dados/useSessoes";
import type { Horario, Pedido, PreferenciaHorario } from "../dados/tipos";
import { codigoDe } from "../infra/api";
import { diaEHora, diaLongo, hora, maiuscula } from "../infra/formatos";
import { useAvisar } from "../componentes/avisos";
import { Carregando, Falha, RecusaDe, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { CartaoPedido } from "../componentes/CartaoPedido";
import { geral, remarcar as t } from "../textos/pendentes";

const LIMITE_TEXTO = 500;
const OUTRO = "outro";

export default function Remarcar() {
  useTituloDaPagina(t.pagina);
  const { sessionId = "" } = useParams();
  const sessoes = useSessoes();
  const pedidos = usePedidos();
  const pedir = usePedirRemarcacao();
  const navegar = useNavigate();
  const avisar = useAvisar();
  const aberto = pedidos.data?.find((p) => p.session_id === sessionId && estaAberto(p));
  const sessao = sessoes.data?.next?.id === sessionId ? sessoes.data.next : null;
  const falha = !sessoes.data ? sessoes : !pedidos.data ? pedidos : null;

  return (
    <div className="pilha leitura">
      <Link to="/" className="link">{geral.voltarInicio}</Link>
      <Titulo>{t.titulo}</Titulo>
      {falha ? (
        falha.isError ? <Falha erro={falha.error} aoTentar={() => void falha.refetch()} tentando={falha.isFetching} /> : <Carregando />
      ) : aberto ? (
        <PedidoAberto key={`${aberto.id}-${aberto.status}`} pedido={aberto} />
      ) : !sessao ? (
        <p className="cartao">{t.naoPode}</p>
      ) : (
        <>
          <p>{t.sessaoAtual}: <strong>{diaEHora(sessao.starts_at)}</strong></p>
          <p>{t.mantem}</p>
          <EscolherHorario
            sessaoId={sessionId}
            enviando={pedir.isPending}
            erro={pedir.error}
            aoEnviar={(preferencia) =>
              pedir.mutate({ sessaoId: sessionId, preferencia }, {
                onSuccess: () => {
                  avisar(t.enviado);
                  navegar("/", { replace: true });
                },
              })
            }
          />
        </>
      )}
    </div>
  );
}

function PedidoAberto({ pedido }: { pedido: Pedido }) {
  const responder = useResponderPedido();
  const confirmar = useConfirm();
  const avisar = useAvisar();
  const navegar = useNavigate();
  const [outro, setOutro] = useState(false);
  const acaoAtual = responder.isPending ? responder.variables?.acao : null;
  const feito = (aviso: string) => () => {
    avisar(aviso);
    navegar("/", { replace: true });
  };
  const desistir = async () => {
    const c = t.confirmarCancelar;
    if (await confirmar({ title: c.titulo, description: c.texto, confirmLabel: c.sim, cancelLabel: c.nao })) {
      responder.mutate({ id: pedido.id, acao: "cancel" }, { onSuccess: feito(t.cancelado) });
    }
  };
  return (
    <>
      <CartaoPedido pedido={pedido} />
      <p>{t.mantem}</p>
      {!outro && <RecusaDe erro={responder.error} />}
      {pedido.status === "aguardando_paciente" && (
        <>
          <button type="button" className="botao" disabled={responder.isPending} onClick={() => responder.mutate({ id: pedido.id, acao: "accept" }, { onSuccess: feito(t.aceito) })}>
            {acaoAtual === "accept" ? t.aceitando : t.aceitar}
          </button>
          {outro ? (
            <EscolherHorario
              sessaoId={pedido.session_id}
              enviando={acaoAtual === "reply"}
              erro={responder.error}
              aoEnviar={(preferencia) => responder.mutate({ id: pedido.id, acao: "reply", preferencia }, { onSuccess: feito(t.enviado) })}
            />
          ) : (
            <button type="button" className="botao botao--contorno" onClick={() => setOutro(true)}>{t.sugerirOutro}</button>
          )}
        </>
      )}
      <button type="button" className="botao botao--texto" disabled={responder.isPending} onClick={() => void desistir()}>{t.cancelar}</button>
    </>
  );
}

function porDia(horarios: Horario[]): Array<[string, Horario[]]> {
  const dias = new Map<string, Horario[]>();
  for (const h of horarios) {
    const dia = diaLongo(h.starts_at);
    dias.set(dia, [...(dias.get(dia) ?? []), h]);
  }
  return [...dias];
}

interface EscolherProps {
  sessaoId: string;
  enviando: boolean;
  erro: unknown;
  aoEnviar: (preferencia: PreferenciaHorario) => void;
}

function EscolherHorario({ sessaoId, enviando, erro, aoEnviar }: EscolherProps) {
  const horarios = useHorarios(sessaoId, true);
  const consultas = useQueryClient();
  const [escolha, setEscolha] = useState<string | null>(null);
  const [texto, setTexto] = useState("");
  const [validacao, setValidacao] = useState<string | null>(null);
  const id = useId();
  const [erroVisto, setErroVisto] = useState<unknown>(null);

  if (erro && erro !== erroVisto) {
    setErroVisto(erro);
    if (codigoDe(erro) === "HORARIO_INDISPONIVEL") {
      setEscolha(null);
      void consultas.invalidateQueries({ queryKey: remarcacaoChaves.horarios(sessaoId) });
    }
  }

  const enviar = (evento: FormEvent) => {
    evento.preventDefault();
    if (!escolha) return setValidacao(t.validacaoEscolha);
    if (escolha === OUTRO && !texto.trim()) return setValidacao(t.validacaoTexto);
    setValidacao(null);
    aoEnviar(escolha === OUTRO ? { preference_text: texto.trim() } : { starts_at: escolha });
  };
  const escolher = (valor: string) => {
    setEscolha(valor);
    setValidacao(null);
  };

  return (
    <form className="pilha" noValidate onSubmit={enviar}>
      <fieldset className="opcoes" aria-describedby={validacao ? `${id}-erro` : undefined}>
        <legend className="titulo-secao">{t.escolha}</legend>
        {!horarios.data ? (
          horarios.isError ? <Falha erro={horarios.error} aoTentar={() => void horarios.refetch()} tentando={horarios.isFetching} /> : <Carregando linhas={2} />
        ) : horarios.data.length === 0 ? (
          <p>{t.semHorarios}</p>
        ) : (
          porDia(horarios.data).map(([dia, doDia]) => (
            <div key={dia} role="group" aria-label={dia} className="pilha pilha--curta">
              <p className="rotulo">{maiuscula(dia)}</p>
              <div className="opcoes__lista opcoes__lista--compacta">
                {doDia.map((h) => (
                  <label key={h.starts_at} className="opcao">
                    <input type="radio" name={id} checked={escolha === h.starts_at} onChange={() => escolher(h.starts_at)} />
                    <span>{hora(h.starts_at)}</span>
                  </label>
                ))}
              </div>
            </div>
          ))
        )}
        <label className="opcao">
          <input type="radio" name={id} checked={escolha === OUTRO} onChange={() => escolher(OUTRO)} />
          <span>{t.outro}</span>
        </label>
      </fieldset>
      {escolha === OUTRO && (
        <div className="campo">
          <label htmlFor={`${id}-texto`}>{t.outroRotulo}</label>
          <textarea
            id={`${id}-texto`}
            rows={4}
            maxLength={LIMITE_TEXTO}
            value={texto}
            placeholder={t.outroExemplo}
            aria-invalid={validacao ? true : undefined}
            aria-describedby={validacao ? `${id}-erro` : undefined}
            autoComplete="off"
            onChange={(e) => {
              setTexto(e.target.value);
              setValidacao(null);
            }}
          />
        </div>
      )}
      {validacao && <p id={`${id}-erro`} className="erro" role="alert">{validacao}</p>}
      <RecusaDe erro={erro} />
      <button type="submit" className="botao" disabled={enviando}>{enviando ? t.enviando : t.enviar}</button>
    </form>
  );
}
