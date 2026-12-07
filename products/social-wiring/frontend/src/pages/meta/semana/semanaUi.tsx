/**
 * Small presentational pieces shared by the "Semana por imóvel" cards.
 *
 * Status colour is NEVER the text colour: the seed `--success` / `--warning` /
 * `--danger` pastels fail 4.5:1 as text (WCAG 1.4.3), so a status is the
 * foreground text beside a coloured dot (colour is never the only signal: the
 * word carries the meaning).
 */
import type { ReactNode } from "react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

export type ChipTone = "ok" | "warn" | "err" | "info" | "line";

const DOT: Record<ChipTone, string> = {
  ok: "bg-success",
  warn: "bg-warning",
  err: "bg-danger",
  info: "bg-info",
  line: "bg-muted-foreground",
};

export function StatusChip({ tone = "line", children, className }: { tone?: ChipTone; children: ReactNode; className?: string }) {
  return (
    <Badge variant="outline" className={cn("gap-1.5 bg-muted font-semibold text-foreground", className)}>
      <span aria-hidden="true" className={cn("h-2 w-2 shrink-0 rounded-full", DOT[tone])} />
      {children}
    </Badge>
  );
}

export const fieldClass =
  "h-9 w-full rounded-md border border-input bg-background px-2 text-sm text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-60";

export function Kpi({
  label,
  value,
  sub,
  loading,
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  loading?: boolean;
}) {
  return (
    <Card>
      <CardContent className="p-4">
        <div className="text-sm text-muted-foreground">{label}</div>
        {loading ? (
          <>
            <Skeleton className="mb-2 mt-2 h-8 w-32" />
            <Skeleton className="h-3 w-44" />
          </>
        ) : (
          <>
            <div className="my-1 text-2xl font-extrabold tabular-nums">{value}</div>
            {sub ? <div className="text-xs text-muted-foreground">{sub}</div> : null}
          </>
        )}
      </CardContent>
    </Card>
  );
}
