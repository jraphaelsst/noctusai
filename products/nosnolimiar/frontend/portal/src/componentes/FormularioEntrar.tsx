import { Link } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { atividade } from "../infra/atividade";
import { useDependencias } from "../infra/dependencias";
import { mensagemDeAcesso } from "../infra/erroDeAcesso";
import { entrarSchema } from "../infra/senhas";
import { acesso } from "../textos/pendentes";
import { Campo, Recusa } from "./basicos";
import { CampoSenha } from "./CampoSenha";

// @consumes-organ LoginForm@1 +seam=own-form
// The seed's LoginForm announces failures through `sonner`, whose injected <style> this site's CSP refuses.
type Entrada = { email: string; senha: string };

interface Props {
  antes?: () => void;
  emailInicial?: string | null;
  /** She is on her way to use an invite: a refused password may be one somebody else put on her address. */
  comConvite?: boolean;
  aoEntrar?: () => void;
  botao?: string;
}

const codigoDeAcesso = (erro: unknown) => (erro as { code?: string } | null)?.code;

export function FormularioEntrar({ antes, emailInicial, comConvite = false, aoEntrar, botao = acesso.entrar.botao }: Props) {
  const { supabase } = useDependencias();
  const form = useForm<Entrada>({ resolver: zodResolver(entrarSchema), defaultValues: { email: emailInicial ?? "", senha: "" } });
  const entrar = useMutation({
    mutationFn: async ({ email, senha }: Entrada) => {
      antes?.();
      atividade.registrar();
      const { error } = await supabase.auth.signInWithPassword({ email, password: senha });
      if (error) throw error;
    },
    onSuccess: () => aoEntrar?.(),
  });
  const senhaRecusada = comConvite && codigoDeAcesso(entrar.error) === "invalid_credentials";
  const irParaSenhaNova = { to: "/recuperar-senha", state: { email: form.watch("email") } };
  const { errors } = form.formState;
  return (
    <form className="pilha" noValidate onSubmit={form.handleSubmit((v) => entrar.mutate(v))}>
      <Campo rotulo={acesso.campos.email} type="email" inputMode="email" autoComplete="email" autoCapitalize="none" registro={form.register("email")} erro={errors.email?.message} />
      <CampoSenha rotulo={acesso.campos.senha} registro={form.register("senha")} erro={errors.senha?.message} />
      {entrar.isError && <Recusa>{mensagemDeAcesso(entrar.error)}</Recusa>}
      <button type="submit" className="botao" disabled={entrar.isPending}>{entrar.isPending ? acesso.entrar.entrando : botao}</button>
      {senhaRecusada ? (
        <div className="nota pilha pilha--curta">
          <p>{acesso.convite.senhaRecusada.texto}</p>
          <Link {...irParaSenhaNova} className="botao botao--contorno">{acesso.convite.senhaRecusada.botao}</Link>
        </div>
      ) : (
        <Link {...irParaSenhaNova} className="link">{acesso.entrar.esqueci}</Link>
      )}
    </form>
  );
}
