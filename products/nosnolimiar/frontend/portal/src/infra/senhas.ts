import { z } from "zod";
import { acesso } from "../textos/pendentes";

// zod's compiled parser probes `new Function`, which this site's CSP refuses (and reports).
z.config({ jitless: true });

const { validacao } = acesso;
const formatoEmail = z.email();
export const emailSchema = z.string().trim().refine((v) => formatoEmail.safeParse(v).success, validacao.email);

export const entrarSchema = z.object({ email: emailSchema, senha: z.string().min(1, validacao.senhaVazia) });

const senhaNova = { senha: z.string().min(8, validacao.senhaCurta), repetir: z.string() };
const iguais = (v: { senha: string; repetir: string }) => v.senha === v.repetir;
const diferente = { path: ["repetir"], message: validacao.senhaDiferente };

export const criarContaSchema = z.object({ email: emailSchema, ...senhaNova }).refine(iguais, diferente);
export const senhaNovaSchema = z.object(senhaNova).refine(iguais, diferente);
export const pedirLinkSchema = z.object({ email: emailSchema });
