import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation } from "@tanstack/react-query";
import { useDependencias } from "../infra/dependencias";
import { mensagemDeAcesso } from "../infra/erroDeAcesso";
import { senhaNovaSchema } from "../infra/senhas";
import { acesso } from "../textos/pendentes";
import { Recusa } from "./basicos";
import { CampoSenha } from "./CampoSenha";

type SenhaNova = { senha: string; repetir: string };

export function FormularioSenhaNova({ aoSalvar }: { aoSalvar: () => void }) {
  const { supabase } = useDependencias();
  const form = useForm<SenhaNova>({ resolver: zodResolver(senhaNovaSchema), defaultValues: { senha: "", repetir: "" } });
  const salvar = useMutation({
    mutationFn: async ({ senha }: SenhaNova) => {
      const { error } = await supabase.auth.updateUser({ password: senha });
      if (error) throw error;
    },
    onSuccess: () => {
      form.reset();
      aoSalvar();
    },
  });
  const { errors } = form.formState;
  return (
    <form className="pilha" noValidate onSubmit={form.handleSubmit((v) => salvar.mutate(v))}>
      <CampoSenha nova rotulo={acesso.campos.senhaNova} ajuda={acesso.campos.ajudaSenha} registro={form.register("senha")} erro={errors.senha?.message} />
      <CampoSenha nova rotulo={acesso.campos.repetir} registro={form.register("repetir")} erro={errors.repetir?.message} />
      {salvar.isError && <Recusa>{mensagemDeAcesso(salvar.error)}</Recusa>}
      <button type="submit" className="botao" disabled={salvar.isPending}>{salvar.isPending ? acesso.recuperar.salvando : acesso.recuperar.salvar}</button>
    </form>
  );
}
