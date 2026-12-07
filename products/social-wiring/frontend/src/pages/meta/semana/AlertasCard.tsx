/**
 * Alerts of the week: each one shows the numbers that fired it (the server's
 * `numbers`, never recomputed here) and a "Levar à pauta" toggle.
 */
import { BellRing } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { describeAlert, SEVERITY_LABEL, type FlatAlert } from "./semanaFormat";
import { StatusChip } from "./semanaUi";

export function AlertasCard({
  alerts,
  loading,
  partial,
  onAgenda,
  onToggle,
}: {
  alerts: FlatAlert[];
  loading: boolean;
  /** Partial week: the numbers behind an alert may still move. */
  partial: boolean;
  onAgenda: Set<string>;
  onToggle: (key: string) => void;
}) {
  const firing = alerts.filter((a) => a.alert.severity !== "info").length;
  return (
    <Card role="region" aria-labelledby="semana-alertas">
      <CardHeader>
        <CardTitle id="semana-alertas" className="flex flex-wrap items-center gap-2 text-base">
          <BellRing className="h-4 w-4" aria-hidden="true" />
          Alertas automáticos
          {!loading && <StatusChip tone={firing ? "warn" : "ok"}>{firing === 1 ? "1 alerta" : `${firing} alertas`}</StatusChip>}
          {partial && !loading && <StatusChip tone="line">semana parcial</StatusChip>}
        </CardTitle>
        <CardDescription>
          Cada alerta mostra os números que o dispararam. &ldquo;Levar à pauta&rdquo; põe a pergunta na lista da reunião.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="space-y-3" aria-busy="true" aria-label="Carregando alertas">
            {[0, 1, 2].map((i) => (
              <Skeleton key={i} className="h-14 w-full" />
            ))}
          </div>
        ) : alerts.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Nenhum alerta nesta semana. Os números de cada imóvel estão dentro dos limites configurados.
          </p>
        ) : (
          <ul className="divide-y">
            {alerts.map(({ key, propertyCode, alert }) => {
              const d = describeAlert(alert);
              const picked = onAgenda.has(key);
              return (
                <li key={key} className="flex flex-wrap items-start justify-between gap-3 py-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold">{propertyCode}</span>
                      <StatusChip tone={alert.severity === "red" ? "err" : alert.severity === "warn" ? "warn" : "info"}>
                        {SEVERITY_LABEL[alert.severity]}
                      </StatusChip>
                    </div>
                    <div className="text-sm">{d.title}</div>
                    <div className="text-sm tabular-nums text-muted-foreground">{d.numbers}</div>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant={picked ? "default" : "outline"}
                    aria-pressed={picked}
                    aria-label={`${picked ? "Tirar da pauta" : "Levar à pauta"}: ${d.title} (${propertyCode})`}
                    onClick={() => onToggle(key)}
                  >
                    {picked ? "Na pauta" : "Levar à pauta"}
                  </Button>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
