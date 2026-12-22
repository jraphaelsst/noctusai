import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useDependencias } from "../infra/dependencias";
import { mensagemDeAcesso } from "../infra/erroDeAcesso";
import { pedirLinkSchema } from "../infra/senhas";
import { useSessao } from "../infra/sessao";
import { useAvisar } from "../componentes/avisos";
import { Campo, Carregando, Recusa, Titulo, useTituloDaPagina } from "../componentes/basicos";
import { FormularioSenhaNova } from "../componentes/FormularioSenhaNova";
import { Moldura } from "../componentes/moldura";
import { acesso } from "../textos/pendentes";

const t = acesso.recuperar;

export default function RecuperarSenha() {
  useTituloDaPagina(t.pagina);
  const { fase, recuperando, problema } = useSessao();
  const navegar = useNavigate();
  const avisar = useAvisar();
  return (
    <Moldura sair={fase === "dentro"}>
      <div className="pilha">
        <Titulo>{t.titulo}</Titulo>
        {fase === "carregando" ? (
          <Carregando />
        ) : fase === "dentro" && recuperando ? (
          <FormularioSenhaNova aoSalvar={() => { avisar(t.salva); navegar("/", { replace: true }); }} />
        ) : (
          <>
            {problema && <Recusa>{problema === "outro-navegador" ? acesso.outroNavegador : acesso.linkVencido}</Recusa>}
            <PedirLink />
          </>
        )}
      </div>
    </Moldura>
  );
}

function PedirLink() {
  const { supabase } = useDependencias();
  const form = useForm<{ email: string }>({ resolver: zodResolver(pedirLinkSchema), defaultValues: { email: "" } });
  const pedir = useMutation({
    mutationFn: async ({ email }: { email: string }) => {
      const { error } = await supabase.auth.resetPasswordForEmail(email, { redirectTo: `${window.location.origin}/recuperar-senha` });
      if (error) throw error;
    },
  });
  return (
    <form className="pilha" noValidate onSubmit={form.handleSubmit((v) => pedir.mutate(v))}>
      <p>{t.texto}</p>
      <Campo rotulo={acesso.campos.email} type="email" inputMode="email" autoComplete="email" autoCapitalize="none" registro={form.register("email")} erro={form.formState.errors.email?.message} />
      {pedir.isError && <Recusa>{mensagemDeAcesso(pedir.error)}</Recusa>}
      <button type="submit" className="botao" disabled={pedir.isPending}>{pedir.isPending ? t.enviando : t.botao}</button>
      <p role="status">{pedir.isSuccess ? t.enviado : ""}</p>
      <Link to="/entrar" className="link">{t.voltar}</Link>
    </form>
  );
}
