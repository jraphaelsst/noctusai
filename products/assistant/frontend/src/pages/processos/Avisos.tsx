/**
 * `/processos/avisos` -- which notices YOU receive. Notices go out through the ONE internal WhatsApp staff line and e-mail;
 * the messages carry only the property code, the stage and a link (never names, CPF or values). Preferences are your own
 * (silenced kinds); the Dono also sets the time of the daily digest. A toggle applies at once (optimistic, rolled back on a refusal).
 */
import { useState } from "react";
import { toast } from "sonner";

import { toastErro } from "@/processos/errors";
import { useAvisos, usePapel, usePutAvisos, usePutResumoDiario, useResumoDiario } from "@/processos/hooks";
import { Btn, Card, Estados, Field, INPUT, Meta, Vazio } from "@/processos/components/ui";

function Resumo() {
  const q = useResumoDiario(true);
  const put = usePutResumoDiario();
  const [horario, setHorario] = useState<string | null>(null);
  const [ativo, setAtivo] = useState<boolean | null>(null);
  return (
    <Estados q={q} vazio={null} skeletonRows={1} titleLoad="Não foi possível carregar o resumo diário.">
      {(r) => {
        const h = horario ?? r.horario;
        const a = ativo ?? r.ativo;
        return (
          <Card aria-labelledby="resumo-h">
            <h2 id="resumo-h" className="text-base font-semibold">Resumo diário do Gilson</h2>
            <Field id="av-hora" label="Horário do resumo">
              <input id="av-hora" type="time" className={INPUT + " sm:w-40"} value={h} onChange={(e) => setHorario(e.target.value)} />
            </Field>
            <label className="flex min-h-11 items-center gap-2 text-sm"><input type="checkbox" className="h-4 w-4" checked={a} onChange={(e) => setAtivo(e.target.checked)} />Enviar o resumo todo dia</label>
            <p className="rounded-md bg-muted/50 p-3 text-sm"><b>Prévia ({r.horario}):</b> {r.previa}</p>
            <Btn type="button" variant="primary" busy={put.isPending} disabled={h === r.horario && a === r.ativo}
              onClick={() => put.mutate({ horario: h, ativo: a }, { onSuccess: () => { setHorario(null); setAtivo(null); toast.success("Resumo diário salvo."); }, onError: (e) => toastErro(e) })}>
              Salvar resumo
            </Btn>
          </Card>
        );
      }}
    </Estados>
  );
}

export default function Avisos() {
  const papel = usePapel();
  const q = useAvisos();
  const put = usePutAvisos();
  return (
    <div className="mx-auto w-full max-w-3xl space-y-4">
      <h1 className="text-2xl font-bold">Avisos</h1>
      <Meta className="text-sm">O envio de avisos ainda não está ligado: suas escolhas ficam salvas para quando estiver. As mensagens levarão só o código do imóvel, a etapa e um link: nunca nomes, CPF ou valores.</Meta>
      {papel === "dono" ? <Resumo /> : null}
      <Estados q={q} isEmpty={(d) => d.filter((t) => t.aplica_ao_papel).length === 0} skeletonRows={2} vazio={<Vazio>Nenhum aviso se aplica ao seu perfil.</Vazio>}>
        {(tipos) => {
          const aplica = tipos.filter((t) => t.aplica_ao_papel);
          const alternar = (chave: string, receber: boolean) => {
            const silenciados = tipos.filter((t) => (t.chave === chave ? !receber : t.silenciado)).map((t) => t.chave);
            put.mutate(silenciados, { onError: (e) => toastErro(e) });
          };
          return (
            <Card as="div">
              <fieldset className="space-y-1">
                <legend className="mb-2 text-base font-semibold">Receber avisos</legend>
                {aplica.map((t) => (
                  <label key={t.chave} className="flex min-h-11 items-start gap-3 py-2 text-sm">
                    <input type="checkbox" className="mt-0.5 h-5 w-5" checked={!t.silenciado} onChange={(e) => alternar(t.chave, e.target.checked)} />
                    <span>{t.rotulo} <span className="text-xs text-muted-foreground">· {t.canais.join(" + ")}</span></span>
                  </label>
                ))}
              </fieldset>
            </Card>
          );
        }}
      </Estados>
    </div>
  );
}
