/**
 * Questions for the agency. The agenda is a DRAFT kept only in this browser
 * (the contract has no endpoint for it; the server's agenda.txt is built from
 * the alerts and decisions): the card says so, never pretends it is saved.
 */
import { useEffect, useState } from "react";
import { MessageSquare, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { alertQuestion, describeAlert, type FlatAlert } from "./semanaFormat";
import { StatusChip } from "./semanaUi";

interface PautaDraft {
  picked: string[];
  custom: string[];
}

const EMPTY: PautaDraft = { picked: [], custom: [] };
const storageKey = (weekStart: string) => `sw:meta-meeting:pauta:${weekStart}`;

function load(weekStart: string): PautaDraft {
  try {
    const raw = localStorage.getItem(storageKey(weekStart));
    const parsed = raw ? JSON.parse(raw) : null;
    if (parsed && Array.isArray(parsed.picked) && Array.isArray(parsed.custom)) return parsed as PautaDraft;
  } catch {
    /* unreadable draft: start empty */
  }
  return EMPTY;
}

/** The agenda draft of one week, persisted per week in this browser only. */
export function usePautaDraft(weekStart: string) {
  const [state, setState] = useState<{ weekStart: string; draft: PautaDraft }>(() => ({ weekStart, draft: load(weekStart) }));
  // Another week: derive its draft during render (no effect-sync of props into state).
  if (state.weekStart !== weekStart) setState({ weekStart, draft: load(weekStart) });
  const draft = state.weekStart === weekStart ? state.draft : EMPTY;

  useEffect(() => {
    try {
      if (draft.picked.length || draft.custom.length) localStorage.setItem(storageKey(weekStart), JSON.stringify(draft));
      else localStorage.removeItem(storageKey(weekStart));
    } catch {
      /* private mode / quota: the draft just won't survive a reload */
    }
  }, [draft, weekStart]);

  const update = (fn: (d: PautaDraft) => PautaDraft) => setState((s) => ({ ...s, draft: fn(s.draft) }));
  return {
    picked: new Set(draft.picked),
    custom: draft.custom,
    togglePicked: (key: string) =>
      update((d) => ({ ...d, picked: d.picked.includes(key) ? d.picked.filter((k) => k !== key) : [...d.picked, key] })),
    addCustom: (text: string) => update((d) => ({ ...d, custom: [...d.custom, text] })),
    removeCustom: (index: number) => update((d) => ({ ...d, custom: d.custom.filter((_, i) => i !== index) })),
  };
}

export function PautaCard({
  alerts,
  picked,
  custom,
  loading,
  onTogglePicked,
  onAddCustom,
  onRemoveCustom,
}: {
  alerts: FlatAlert[];
  picked: Set<string>;
  custom: string[];
  loading: boolean;
  onTogglePicked: (key: string) => void;
  onAddCustom: (text: string) => void;
  onRemoveCustom: (index: number) => void;
}) {
  const [text, setText] = useState("");
  const fromAlerts = alerts.filter((a) => picked.has(a.key));
  const empty = fromAlerts.length === 0 && custom.length === 0;

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const t = text.trim();
    if (!t) return;
    onAddCustom(t);
    setText("");
  };

  return (
    <Card role="region" aria-labelledby="semana-pauta">
      <CardHeader>
        <CardTitle id="semana-pauta" className="flex flex-wrap items-center gap-2 text-base">
          <MessageSquare className="h-4 w-4" aria-hidden="true" />
          Perguntas para a Senseys
          {!empty && <StatusChip tone="warn">rascunho salvo só neste navegador</StatusChip>}
        </CardTitle>
        <CardDescription>
          O que vai para a pauta. Perguntas vindas de alertas citam o alerta de origem. Não escreva nome de pessoa nem
          dado de lead.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {!loading && empty && (
          <p className="mb-3 text-sm text-muted-foreground">
            Nenhuma pergunta na pauta ainda. Use &ldquo;Levar à pauta&rdquo; em um alerta ou escreva uma pergunta abaixo.
          </p>
        )}
        <ul className="divide-y">
          {fromAlerts.map(({ key, propertyCode, alert }) => (
            <li key={key} className="flex items-start justify-between gap-2 py-2">
              <div>
                <div className="text-sm">{alertQuestion(propertyCode, alert)}</div>
                <div className="text-xs text-muted-foreground">Origem: {describeAlert(alert).title} ({propertyCode})</div>
              </div>
              <Button
                type="button"
                size="icon"
                variant="ghost"
                aria-label={`Tirar da pauta: ${alertQuestion(propertyCode, alert)}`}
                onClick={() => onTogglePicked(key)}
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </Button>
            </li>
          ))}
          {custom.map((q, i) => (
            <li key={`${i}-${q}`} className="flex items-start justify-between gap-2 py-2">
              <div className="text-sm">{q}</div>
              <Button type="button" size="icon" variant="ghost" aria-label={`Remover pergunta: ${q}`} onClick={() => onRemoveCustom(i)}>
                <X className="h-4 w-4" aria-hidden="true" />
              </Button>
            </li>
          ))}
        </ul>
        <form onSubmit={submit} className="mt-3 flex flex-wrap items-end gap-2">
          <div className="min-w-48 flex-1 space-y-1">
            <Label htmlFor="pauta-nova">Nova pergunta</Label>
            <Input
              id="pauta-nova"
              value={text}
              maxLength={300}
              autoComplete="off"
              placeholder="Ex.: qual é a verba de dezembro?"
              onChange={(e) => setText(e.target.value)}
            />
          </div>
          <Button type="submit" variant="secondary" disabled={!text.trim()}>
            Adicionar pergunta
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
