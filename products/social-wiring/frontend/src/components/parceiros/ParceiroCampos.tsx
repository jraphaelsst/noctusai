/**
 * The partner-corretor form fields (the owner's minimum: nome, CPF, RG, e-mail, telefone, imobiliária + optional CNPJ
 * and CRECI). ONE form, used by the Parceiros page and inline by the chaveiro's holder picker, so a partner is
 * registered the same way everywhere. `edicao` = the edit form: CPF / RG are never shown (the server only answers
 * them masked) and a blank one keeps the stored value.
 */
import { WORK_INPUT, WorkField } from "@noctusai/lib/components";

import type { ParceiroNovo } from "@/hooks/useParceiros";

export function ParceiroCampos({ idPrefixo, valor, onChange, edicao }: {
  idPrefixo: string;
  valor: ParceiroNovo;
  onChange: (proximo: ParceiroNovo) => void;
  edicao?: { cpfMascarado: string | null; rgMascarado: string | null };
}) {
  const campo = (k: keyof ParceiroNovo) => (e: React.ChangeEvent<HTMLInputElement>) =>
    onChange({ ...valor, [k]: e.target.value });
  const id = (k: string) => `${idPrefixo}-${k}`;
  return (
    <>
      <WorkField id={id("nome")} label="Nome completo">
        <input id={id("nome")} className={WORK_INPUT} value={valor.nome} maxLength={120} onChange={campo("nome")} autoComplete="off" />
      </WorkField>
      <WorkField
        id={id("cpf")}
        label="CPF"
        hint={edicao ? `Atual: ${edicao.cpfMascarado ?? "—"}. Deixe em branco para manter.` : "Sai no termo. Nas listas aparece mascarado."}
      >
        <input id={id("cpf")} className={WORK_INPUT} value={valor.cpf} inputMode="numeric" maxLength={14} onChange={campo("cpf")} autoComplete="off" />
      </WorkField>
      <WorkField id={id("rg")} label="RG" hint={edicao ? `Atual: ${edicao.rgMascarado ?? "—"}. Deixe em branco para manter.` : undefined}>
        <input id={id("rg")} className={WORK_INPUT} value={valor.rg} maxLength={20} onChange={campo("rg")} autoComplete="off" />
      </WorkField>
      <WorkField id={id("email")} label="E-mail">
        <input id={id("email")} type="email" className={WORK_INPUT} value={valor.email} maxLength={254} onChange={campo("email")} autoComplete="off" />
      </WorkField>
      <WorkField id={id("telefone")} label="Telefone">
        <input id={id("telefone")} className={WORK_INPUT} value={valor.telefone} inputMode="tel" maxLength={32} onChange={campo("telefone")} autoComplete="off" />
      </WorkField>
      <WorkField id={id("imobiliaria")} label="Imobiliária que representa" hint="Se já existir com o mesmo nome, é reaproveitada.">
        <input id={id("imobiliaria")} className={WORK_INPUT} value={valor.imobiliaria} maxLength={120} onChange={campo("imobiliaria")} autoComplete="off" />
      </WorkField>
      <WorkField id={id("cnpj")} label="CNPJ da imobiliária (opcional)">
        <input id={id("cnpj")} className={WORK_INPUT} value={valor.imobiliaria_cnpj ?? ""} maxLength={18} onChange={campo("imobiliaria_cnpj")} autoComplete="off" />
      </WorkField>
      <WorkField id={id("creci")} label="CRECI (opcional)">
        <input id={id("creci")} className={WORK_INPUT} value={valor.creci ?? ""} maxLength={30} onChange={campo("creci")} autoComplete="off" />
      </WorkField>
    </>
  );
}
