import { useEffect, useRef, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { codigoDe } from "../infra/api";
import { convite as conviteGuardado } from "../infra/enderecoInicial";
import { useDependencias } from "../infra/dependencias";
import { mensagemDeAcesso } from "../infra/erroDeAcesso";
import { criarContaSchema } from "../infra/senhas";
import { useSessao } from "../infra/sessao";
import { apagarSessaoLocal } from "../infra/supabase";
import { useConferirConvite, useUsarConvite } from "../dados/useAcesso";
import { useMe } from "../dados/useMe";
import { BotaoGoogle } from "../componentes/BotaoGoogle";
import { Campo, Carregando, FalarComMonica, Falha, Recusa, RecusaDe, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { CampoSenha } from "../componentes/CampoSenha";
import { ConfirmarSenha } from "../componentes/ConfirmarSenha";
import { FormularioEntrar } from "../componentes/FormularioEntrar";
import { Moldura } from "../componentes/moldura";
import { acesso, erros } from "../textos/pendentes";
import { ABERTURA_TITULO } from "../textos/oficiais";
import capa from "../assets/imagens/w23.webp";

const t = acesso.convite;
type Conta = { email: string; senha: string; repetir: string };

export default function Convite() {
  useTituloDaPagina(t.pagina);
  const { fase, problema } = useSessao();
  const temConvite = conviteGuardado.ler() !== null;
  return (
    <Moldura sair={fase === "dentro"}>
      <div className="pilha">
        {problema && (
          <Recusa>
            {problema === "google" ? acesso.googleCancelado : problema === "link-vencido" ? acesso.linkVencido : acesso.outroNavegador}
          </Recusa>
        )}
        {fase === "carregando" ? <Carregando /> : temConvite ? <ComConvite /> : <SemLink />}
      </div>
    </Moldura>
  );
}

function SemLink() {
  const { fase } = useSessao();
  return (
    <>
      <Titulo>{t.semLink.titulo}</Titulo>
      {fase === "dentro" && <p>{acesso.voltouSemConvite}</p>}
      <p>{t.semLink.texto}</p>
      <Link to="/entrar" className="botao botao--contorno">{t.jaTenho}</Link>
    </>
  );
}

function ComConvite() {
  const { fase } = useSessao();
  const conferencia = useConferirConvite(true);
  if (conferencia.isPending) return <><p>{t.conferindo}</p><Carregando /></>;
  if (conferencia.isError) {
    return codigoDe(conferencia.error) === "CONVITE_INVALIDO"
      ? <ConviteInvalido />
      : <Falha erro={conferencia.error} aoTentar={() => void conferencia.refetch()} tentando={conferencia.isFetching} />;
  }
  return fase === "dentro" ? <Ligar /> : <CriarOuEntrar />;
}

function ConviteInvalido() {
  const { fase } = useSessao();
  const me = useMe({ ativo: fase === "dentro" });
  useEffect(() => conviteGuardado.esquecer(), []);
  if (fase === "dentro" && me.isPending) return <Carregando />;
  // Another tab of hers already used this link: her account is the answer, not "ask for a new one".
  if (me.data && me.data.status !== "sem_vinculo") return <Navigate to="/" replace />;
  return (
    <>
      <Titulo focar>{t.invalido.titulo}</Titulo>
      <p>{t.invalido.texto}</p>
      <FalarComMonica />
      <Link to="/entrar" className="botao botao--texto">{t.jaTenho}</Link>
    </>
  );
}

/**
 * Signed in, with an invite in hand. Claims by itself only when she signed in from this very page, and never with a
 * session opened by an e-mail link: there she types her password first (contract §14, AC21).
 */
function Ligar() {
  const { email, porLink } = useSessao();
  const { supabase } = useDependencias();
  const navegar = useNavigate();
  const usar = useUsarConvite();
  const [recusa, setRecusa] = useState<string | null>(null);
  const comecou = useRef(false);
  const [pedirSenha, setPedirSenha] = useState(porLink);
  /** The password was just accepted here: a second ENTRE_COM_SENHA would only send her round in circles. */
  const senhaAceita = useRef(false);

  const esquecerConta = async () => {
    const { error } = await supabase.auth.signOut({ scope: "local" });
    if (error) console.warn("[convite] o servidor não confirmou a saída", error.name);
    apagarSessaoLocal();
  };

  const ligar = () => {
    setRecusa(null);
    setPedirSenha(false);
    usar.mutate(undefined, {
      onSuccess: () => {
        conviteGuardado.esquecer();
        navegar("/", { replace: true });
      },
      onError: (erro) => {
        const codigo = codigoDe(erro);
        if (codigo === "REAUTENTICAR") {
          // The clinic's link is kept; every old way into this account was closed (contract §11 S2).
          conviteGuardado.esquecer();
          navegar("/entrar?motivo=reautenticar", { replace: true });
          void esquecerConta();
        } else if (codigo === "ENTRE_COM_SENHA") {
          if (senhaAceita.current) setRecusa(t.naoLigou);
          else setPedirSenha(true);
        } else if (codigo === "CONVITE_INVALIDO") {
          conviteGuardado.esquecer();
        } else if (codigo === "CONTA_DE_EQUIPE") {
          setRecusa(erros.CONTA_DE_EQUIPE);
        }
      },
    });
  };

  useEffect(() => {
    if (comecou.current || porLink || !conviteGuardado.deveContinuar()) return;
    comecou.current = true;
    ligar();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, on arrival
  }, []);

  if (codigoDe(usar.error) === "CONVITE_INVALIDO") return <ConviteInvalido />;
  if (pedirSenha) {
    return (
      <ConfirmarSenha
        aoEntrar={() => {
          senhaAceita.current = true;
          ligar();
        }}
        aoTrocar={() => {
          conviteGuardado.esperarEmail(null);
          void esquecerConta();
        }}
      />
    );
  }
  if (usar.isPending || usar.isSuccess) return <><p role="status">{t.ligando}</p><Carregando /></>;
  return (
    <>
      <Titulo>{t.outraConta.titulo}</Titulo>
      <p className="quebra">{t.outraConta.texto} <strong>{email}</strong>.</p>
      {recusa ? <Recusa>{recusa}</Recusa> : <RecusaDe erro={usar.error} />}
      {codigoDe(usar.error) === "CONTA_JA_VINCULADA" ? (
        <Link to="/" className="botao" onClick={() => conviteGuardado.esquecer()}>{acesso.entrar.botao}</Link>
      ) : (
        !recusa && <button type="button" className="botao" onClick={ligar}>{t.outraConta.usar}</button>
      )}
      {recusa === t.naoLigou && <FalarComMonica />}
      <button type="button" className="botao botao--contorno" onClick={() => void esquecerConta()}>{t.outraConta.trocar}</button>
    </>
  );
}

function CriarOuEntrar() {
  const [modo, setModo] = useState<"criar" | "entrar">("criar");
  const [enviadoPara, setEnviadoPara] = useState(() => conviteGuardado.email());
  const [email, setEmail] = useState<string | null>(null);
  const esperar = (endereco: string | null) => {
    conviteGuardado.esperarEmail(endereco);
    setEnviadoPara(endereco);
  };
  if (enviadoPara) {
    return <ConfirmeEmail email={enviadoPara} aoCorrigir={() => esperar(null)} aoEntrar={() => { setEmail(enviadoPara); setEnviadoPara(null); setModo("entrar"); }} />;
  }
  return (
    <div className="abertura">
      <img src={capa} alt="" width={440} height={782} className="abertura__capa" />
      <div className="pilha">
        <p className="lead">{ABERTURA_TITULO}</p>
        <Titulo>{modo === "criar" ? t.titulo : acesso.entrar.titulo}</Titulo>
        {modo === "criar" && <p>{t.texto}</p>}
        <BotaoGoogle voltarPara="/convite" antes={conviteGuardado.marcarContinuar} />
        {modo === "criar" ? <CriarConta aoEnviar={esperar} /> : <FormularioEntrar antes={conviteGuardado.marcarContinuar} emailInicial={email} comConvite />}
        <button type="button" className="botao botao--texto" onClick={() => setModo(modo === "criar" ? "entrar" : "criar")}>
          {modo === "criar" ? t.jaTenho : t.querCriar}
        </button>
      </div>
    </div>
  );
}

const redirecionarPara = () => `${window.location.origin}/convite`;

function CriarConta({ aoEnviar }: { aoEnviar: (email: string) => void }) {
  const { supabase } = useDependencias();
  const form = useForm<Conta>({ resolver: zodResolver(criarContaSchema), defaultValues: { email: "", senha: "", repetir: "" } });
  const criar = useMutation({
    mutationFn: async ({ email, senha }: Conta) => {
      conviteGuardado.marcarContinuar();
      const { data, error } = await supabase.auth.signUp({ email, password: senha, options: { emailRedirectTo: redirecionarPara() } });
      if (error) throw error;
      return data.session !== null;
    },
    // With a session already, `useSessao` moves this page on by itself.
    onSuccess: (entrou, { email }) => { if (!entrou) aoEnviar(email); },
  });
  const { errors } = form.formState;
  return (
    <form className="pilha" noValidate onSubmit={form.handleSubmit((v) => criar.mutate(v))}>
      <Campo rotulo={acesso.campos.email} type="email" inputMode="email" autoComplete="email" autoCapitalize="none" registro={form.register("email")} erro={errors.email?.message} />
      <CampoSenha nova rotulo={acesso.campos.senha} ajuda={acesso.campos.ajudaSenha} registro={form.register("senha")} erro={errors.senha?.message} />
      <CampoSenha nova rotulo={acesso.campos.repetir} registro={form.register("repetir")} erro={errors.repetir?.message} />
      {criar.isError && <Recusa>{mensagemDeAcesso(criar.error)}</Recusa>}
      <button type="submit" className="botao" disabled={criar.isPending}>{criar.isPending ? t.criando : t.criar}</button>
    </form>
  );
}

function ConfirmeEmail({ email, aoCorrigir, aoEntrar }: { email: string; aoCorrigir: () => void; aoEntrar: () => void }) {
  const { supabase } = useDependencias();
  const c = acesso.confirmeEmail;
  const reenviar = useMutation({
    mutationFn: async () => {
      const { error } = await supabase.auth.resend({ type: "signup", email, options: { emailRedirectTo: redirecionarPara() } });
      if (error) throw error;
    },
  });
  return (
    <>
      <Titulo focar>{c.titulo}</Titulo>
      <p className="quebra">{c.texto} <strong>{email}</strong>.</p>
      <p>{c.passos}</p>
      <p>{c.jaTem}</p>
      <button type="button" className="botao" disabled={reenviar.isPending} onClick={() => reenviar.mutate()}>{c.reenviar}</button>
      <p role="status">{reenviar.isSuccess ? c.reenviado : ""}</p>
      {reenviar.isError && <Recusa>{mensagemDeAcesso(reenviar.error)}</Recusa>}
      <button type="button" className="botao botao--contorno" onClick={aoEntrar}>{t.jaTenho}</button>
      <button type="button" className="botao botao--texto" onClick={aoCorrigir}>{c.corrigir}</button>
    </>
  );
}
