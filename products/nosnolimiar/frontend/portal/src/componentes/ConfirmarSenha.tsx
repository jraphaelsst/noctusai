import { useSessao } from "../infra/sessao";
import { BotaoGoogle } from "./BotaoGoogle";
import { convite } from "../infra/enderecoInicial";
import { acesso } from "../textos/pendentes";
import { FormularioEntrar } from "./FormularioEntrar";
import { Titulo } from "./basicos";

const t = acesso.convite.confirmarSenha;

/**
 * Contract §14 (AC21): a session opened by an e-mail link cannot use the invite. She types her password once; that
 * proves the stored password is hers and not one somebody planted on her address before she arrived.
 */
export function ConfirmarSenha({ aoEntrar, aoTrocar }: { aoEntrar: () => void; aoTrocar: () => void }) {
  const { email } = useSessao();
  return (
    <>
      <Titulo focar>{t.titulo}</Titulo>
      <p>{t.texto}</p>
      <BotaoGoogle voltarPara="/convite" antes={convite.marcarContinuar} />
      <FormularioEntrar emailInicial={email ?? convite.email()} comConvite aoEntrar={aoEntrar} botao={t.botao} />
      <button type="button" className="botao botao--texto" onClick={aoTrocar}>{acesso.convite.outraConta.trocar}</button>
    </>
  );
}
