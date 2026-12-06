/** "Histórico (auditoria)": everything that happened, who/what/before-after/when, append-only (D37). Staff only. */
import { fDataHora } from "@/processos/format";
import { useHistorico } from "@/processos/hooks";
import { Estados, Meta, Vazio } from "@/processos/components/ui";

export default function TabHistorico({ processoId }: { processoId: string }) {
  const q = useHistorico(processoId);
  return (
    <section className="space-y-3 rounded-lg border border-border bg-card p-4" aria-labelledby="hist-h">
      <h2 id="hist-h" className="text-base font-semibold">Histórico (auditoria)</h2>
      <Meta>Tudo o que aconteceu: quem, o quê, antes e depois, quando. Nada é apagado nem editado.</Meta>
      <Estados q={q} isEmpty={(d) => d.length === 0} vazio={<Vazio>Ainda não há registros neste processo.</Vazio>} skeletonRows={3}>
        {(itens) => (
          <ol className="space-y-2" data-testid="historico">
            {itens.map((h) => {
              const quem = "sistema" in h.ator ? `sistema (${h.ator.sistema})` : `${h.ator.nome} (${h.ator.papel})`;
              return (
                <li key={h.seq} className="rounded-md border border-border p-3 text-sm">
                  <Meta>{fDataHora(h.quando)} · {quem}{h.trilha ? ` · ${h.trilha}` : ""}</Meta>
                  <p className="font-medium">{h.titulo}</p>
                  {h.antes || h.depois ? <p className="text-muted-foreground">{h.antes ?? "—"} → <span className="text-foreground">{h.depois ?? "—"}</span></p> : null}
                  {h.motivo ? <p className="text-muted-foreground">Motivo: {h.motivo}</p> : null}
                </li>
              );
            })}
          </ol>
        )}
      </Estados>
    </section>
  );
}
