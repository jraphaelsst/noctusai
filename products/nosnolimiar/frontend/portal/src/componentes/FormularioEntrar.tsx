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

export function FormularioEntrar({ antes }: { antes?: () => void }) {
  const { supabase } = useDependencias();
  const form = useForm<Entrada>({ resolver: zodResolver(entrarSchema), defaultValues: { email: "", senha: "" } });
  const entrar = useMutation({
    mutationFn: async ({ email, senha }: Entrada) => {
      antes?.();
      atividade.registrar();
      const { error } = await supabase.auth.signInWithPassword({ email, password: senha });
      if (error) throw error;
    },
  });
  const { errors } = form.formState;
  return (
    <form className="pilha" noValidate onSubmit={form.handleSubmit((v) => entrar.mutate(v))}>
      <Campo rotulo={acesso.campos.email} type="email" inputMode="email" autoComplete="email" autoCapitalize="none" registro={form.register("email")} erro={errors.email?.message} />
      <CampoSenha rotulo={acesso.campos.senha} registro={form.register("senha")} erro={errors.senha?.message} />
      {entrar.isError && <Recusa>{mensagemDeAcesso(entrar.error)}</Recusa>}
      <button type="submit" className="botao" disabled={entrar.isPending}>{entrar.isPending ? acesso.entrar.entrando : acesso.entrar.botao}</button>
      <Link to="/recuperar-senha" className="link">{acesso.entrar.esqueci}</Link>
    </form>
  );
}
