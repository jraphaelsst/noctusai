/** "Quando foi?": a moment that already happened, as the seed day field (dd/mm/aaaa, never after today) + an hour. The drawer checks the whole moment. */
import { DateField } from "@noctusai/lib/inputs";
import { Field, INPUT, campoProps, cx } from "@/processos/components/ui";
import { SEED_GRANDE } from "@/processos/components/ComposicaoForm";
import { hojeIso } from "@/processos/format";
import type { Momento } from "../datas";

export function CampoMomento({ id, rotuloDia, rotuloHora, valor, aoMudar, erro, dica, aoValidade }: {
  id: string; rotuloDia: string; rotuloHora: string; valor: Momento; aoMudar: (m: Momento) => void; erro?: string | null; dica?: string;
  /** The day field rejects what is typed (unreadable, or after today): it shows its own sentence; the drawer then sends nothing. */
  aoValidade?: (invalido: boolean) => void;
}) {
  return (
    <div className="flex flex-wrap items-start gap-4">
      <div className={SEED_GRANDE}>
        <DateField id={`${id}-dia`} label={rotuloDia} value={valor.dia} max={hojeIso()} hint={dica} error={erro}
          onValidityChange={aoValidade} onChange={(v) => aoMudar({ ...valor, dia: v })} />
      </div>
      <Field id={`${id}-hora`} label={rotuloHora}>
        <input {...campoProps(`${id}-hora`, null)} type="time" className={cx(INPUT, "max-w-[160px]")} value={valor.hora}
          onChange={(e) => aoMudar({ ...valor, hora: e.target.value })} />
      </Field>
    </div>
  );
}
