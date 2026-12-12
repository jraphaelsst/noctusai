/**
 * `<NegocioFechamentoCard/>` — is the deal CLOSED? (migration negocio_fechamento)
 *
 * The owner's rule: a deal is closed when the purchase contract is SIGNED and
 * the sinal is confirmed PAID. Both are facts recorded server-side as
 * immutable events; this card shows them, lets the operator confirm a sinal
 * payment, revert a confirmation (estorno, with a reason) and register a
 * distrato of a closed deal.
 *
 * 🔴 NOTHING IS DERIVED HERE. Closed / not closed, and the distrato's money
 * (who keeps the sinal, the multa), are the server's: the dialog shows
 * `distrato_previa` BEFORE confirming, and the write answers with the new
 * state, which replaces the cache entry.
 */
import { useState } from "react";
import { AlertCircle, CheckCircle2, Circle, Loader2 } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

import {
  useConfirmarSinal,
  useDistratar,
  useEstornarSinal,
  useNegocioEstado,
} from "@/hooks/useNegocioFechamento";
import { mensagemErroServidor } from "@/lib/erroServidor";
import { exibirData, exibirMoeda, formatarValorEditavel, lerValorDigitado } from "@/lib/moedaDecimal";
import type { NegocioEstado, ParteDesistente, SinalParcelaEstado } from "@/types/negocioFechamento";

interface Props {
  clienteId: string;
}

const moeda = (v: number | null | undefined) => exibirMoeda(v == null ? null : String(v));

/** A server timestamp shown as the LOCAL day (dd/mm/aaaa). */
function dia(ts: string | null | undefined): string {
  if (!ts) return "—";
  const d = new Date(ts);
  return Number.isNaN(d.getTime()) ? ts : d.toLocaleDateString("pt-BR");
}

function hojeLocal(): string {
  const d = new Date();
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const dd = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${mm}-${dd}`;
}

export const ROTULO_PARTE: Record<ParteDesistente, string> = {
  comprador: "O comprador desistiu",
  vendedor: "O vendedor desistiu",
};

/** The money consequence in words — numbers are the server's `distrato_previa` / `distrato`. */
export function consequenciaTexto(parte: ParteDesistente, sinal: number, multa: number): string {
  if (parte === "comprador") {
    return `O comprador perde o sinal de ${moeda(sinal)}, que fica com o vendedor. Não há multa.`;
  }
  return (
    `O vendedor devolve o sinal de ${moeda(sinal)} e paga multa de ${moeda(multa)} ao comprador ` +
    `(total de ${moeda(sinal + multa)}).`
  );
}

function Item({ ok, children, testId }: { ok: boolean; children: React.ReactNode; testId: string }) {
  return (
    <li className="flex items-center gap-2 text-sm" data-testid={testId} data-ok={ok}>
      {ok ? (
        <CheckCircle2 className="h-4 w-4 text-success" aria-label="feito" />
      ) : (
        <Circle className="h-4 w-4 text-muted-foreground" aria-label="pendente" />
      )}
      {children}
    </li>
  );
}

export default function NegocioFechamentoCard({ clienteId }: Props) {
  const query = useNegocioEstado(clienteId);
  const [confirmando, setConfirmando] = useState<SinalParcelaEstado | null>(null);
  const [estornando, setEstornando] = useState<SinalParcelaEstado | null>(null);
  const [distratoAberto, setDistratoAberto] = useState(false);

  // Two signals, never `isLoading` (KB § PATTERNS/frontend/lying-loading-state.md).
  if (query.isPending && !query.data) {
    return (
      <Card data-testid="negocio-carregando">
        <CardContent className="flex items-center gap-2 py-4 text-sm text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" />
          Carregando o fechamento do negócio…
        </CardContent>
      </Card>
    );
  }
  if (query.isError && !query.data) {
    return (
      <Card data-testid="negocio-erro">
        <CardContent className="flex items-center justify-between gap-3 py-4">
          <p className="text-sm text-destructive">Não foi possível carregar o fechamento do negócio.</p>
          <Button size="sm" variant="outline" onClick={() => query.refetch()}>
            Tentar novamente
          </Button>
        </CardContent>
      </Card>
    );
  }

  const e = query.data as NegocioEstado;
  const distratado = e.distrato != null;

  return (
    <Card data-testid="negocio-fechamento">
      <CardHeader className="flex flex-row items-center justify-between gap-3 space-y-0">
        <CardTitle className="text-base">Fechamento do negócio</CardTitle>
        {distratado ? (
          <Badge variant="destructive" data-testid="negocio-status">
            Distratado em {dia(e.distrato!.distratado_em)}
          </Badge>
        ) : e.fechado ? (
          <Badge data-testid="negocio-status">Fechado em {dia(e.fechado_em)}</Badge>
        ) : (
          <Badge variant="outline" data-testid="negocio-status">
            Em aberto
          </Badge>
        )}
      </CardHeader>
      <CardContent className="space-y-4">
        <p className="text-xs text-muted-foreground">
          O negócio fecha quando o contrato de compra e venda está assinado e o sinal está pago.
        </p>
        <ul className="space-y-1.5">
          <Item ok={e.contrato_assinado != null} testId="negocio-item-contrato">
            {e.contrato_assinado
              ? `Contrato assinado em ${dia(e.contrato_assinado.assinado_em)}`
              : "Contrato de compra e venda ainda não assinado"}
          </Item>
          <Item ok={e.sinais_total > 0 && e.sinais_confirmados === e.sinais_total} testId="negocio-item-sinal">
            {e.sinais_total === 0
              ? "Sem parcela de sinal"
              : `Sinal pago (${e.sinais_confirmados} de ${e.sinais_total} ${e.sinais_total === 1 ? "parcela" : "parcelas"})`}
          </Item>
        </ul>

        {e.sinais_total === 0 ? (
          <p className="text-sm text-muted-foreground" data-testid="negocio-sem-sinal">
            Cadastre a parcela de sinal na aba Parcelas para poder confirmar o pagamento.
          </p>
        ) : (
          <ul className="divide-y rounded-md border" data-testid="negocio-sinais">
            {e.sinais.map((s, i) => (
              <li
                key={s.parcela_id}
                className="flex flex-wrap items-center justify-between gap-2 p-3"
                data-testid={`negocio-sinal-${s.parcela_id}`}
              >
                <div className="text-sm">
                  <p className="font-medium">
                    Sinal{e.sinais.length > 1 ? ` ${i + 1}` : ""} — {moeda(s.valor)}
                  </p>
                  {s.confirmacao ? (
                    <p className="text-xs text-muted-foreground">
                      Pago em {exibirData(s.confirmacao.pago_em)} · {moeda(s.confirmacao.valor)}
                    </p>
                  ) : (
                    <p className="text-xs text-muted-foreground">Pagamento não confirmado</p>
                  )}
                </div>
                {!distratado &&
                  (s.confirmacao ? (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => setEstornando(s)}
                      data-testid={`negocio-estornar-${s.parcela_id}`}
                    >
                      Estornar
                    </Button>
                  ) : (
                    <Button
                      size="sm"
                      onClick={() => setConfirmando(s)}
                      data-testid={`negocio-confirmar-${s.parcela_id}`}
                    >
                      Confirmar pagamento
                    </Button>
                  ))}
              </li>
            ))}
          </ul>
        )}

        {distratado ? (
          <div className="rounded-md border border-destructive/40 p-3 text-sm" data-testid="negocio-distrato">
            <p className="font-medium">{ROTULO_PARTE[e.distrato!.parte_desistente]}</p>
            <p>
              {consequenciaTexto(e.distrato!.parte_desistente, e.distrato!.sinal_valor, e.distrato!.multa_valor)}
            </p>
            {e.distrato!.motivo && <p className="text-xs text-muted-foreground">Motivo: {e.distrato!.motivo}</p>}
          </div>
        ) : (
          e.fechado && (
            <div className="flex justify-end">
              <Button variant="destructive" size="sm" onClick={() => setDistratoAberto(true)} data-testid="negocio-distratar">
                Registrar distrato
              </Button>
            </div>
          )
        )}
      </CardContent>

      <ConfirmarSinalDialog clienteId={clienteId} sinal={confirmando} onClose={() => setConfirmando(null)} />
      <EstornoDialog clienteId={clienteId} sinal={estornando} onClose={() => setEstornando(null)} />
      <DistratoDialog clienteId={clienteId} estado={e} open={distratoAberto} onClose={() => setDistratoAberto(false)} />
    </Card>
  );
}

function ErroNoDialogo({ erro, testId }: { erro: string | null; testId: string }) {
  if (!erro) return null;
  return (
    <div role="alert" className="flex items-start gap-2 rounded-md bg-destructive/10 p-2 text-sm text-destructive" data-testid={testId}>
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
      {erro}
    </div>
  );
}

function ConfirmarSinalDialog({
  clienteId,
  sinal,
  onClose,
}: {
  clienteId: string;
  sinal: SinalParcelaEstado | null;
  onClose: () => void;
}) {
  const mutation = useConfirmarSinal(clienteId);
  const [valor, setValor] = useState("");
  const [pagoEm, setPagoEm] = useState(hojeLocal());
  const [erro, setErro] = useState<string | null>(null);
  const [abertoPara, setAbertoPara] = useState<string | null>(null);

  // Re-seed the form each time it opens for a parcela.
  if (sinal && abertoPara !== sinal.parcela_id) {
    setAbertoPara(sinal.parcela_id);
    setValor(formatarValorEditavel(String(sinal.valor)));
    setPagoEm(hojeLocal());
    setErro(null);
  }
  if (!sinal && abertoPara !== null) setAbertoPara(null);

  const valorWire = lerValorDigitado(valor);
  const podeSalvar = valorWire.trim() !== "" && Number(valorWire) > 0 && pagoEm !== "";

  function submit() {
    if (!sinal || !podeSalvar) return;
    setErro(null);
    mutation.mutate(
      { parcela_id: sinal.parcela_id, valor: valorWire, pago_em: pagoEm },
      {
        onSuccess: (estado) => {
          toast.success(estado.fechado ? "Pagamento confirmado — negócio fechado." : "Pagamento do sinal confirmado.");
          onClose();
        },
        onError: (err: unknown) => setErro(mensagemErroServidor(err, "Não foi possível confirmar o pagamento.")),
      },
    );
  }

  return (
    <Dialog open={sinal != null} onOpenChange={(v) => !v && onClose()}>
      <DialogContent data-testid="negocio-confirmar-dialog">
        <DialogHeader>
          <DialogTitle>Confirmar pagamento do sinal</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <Label htmlFor="negocio-confirmar-valor">Valor pago</Label>
            <Input
              id="negocio-confirmar-valor"
              data-testid="negocio-confirmar-valor"
              value={valor}
              inputMode="decimal"
              onChange={(ev) => setValor(ev.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="negocio-confirmar-data">Data do pagamento</Label>
            <Input
              id="negocio-confirmar-data"
              data-testid="negocio-confirmar-data"
              type="date"
              max={hojeLocal()}
              value={pagoEm}
              onChange={(ev) => setPagoEm(ev.target.value)}
            />
          </div>
          <p className="text-xs text-muted-foreground">
            O comprovante pode ser anexado na aba Documentos do atendimento.
          </p>
          <ErroNoDialogo erro={erro} testId="negocio-confirmar-erro" />
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancelar
          </Button>
          <Button onClick={submit} disabled={!podeSalvar || mutation.isPending} data-testid="negocio-confirmar-salvar">
            {mutation.isPending ? "Confirmando…" : "Confirmar pagamento"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function EstornoDialog({
  clienteId,
  sinal,
  onClose,
}: {
  clienteId: string;
  sinal: SinalParcelaEstado | null;
  onClose: () => void;
}) {
  const mutation = useEstornarSinal(clienteId);
  const [motivo, setMotivo] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [abertoPara, setAbertoPara] = useState<string | null>(null);

  if (sinal && abertoPara !== sinal.parcela_id) {
    setAbertoPara(sinal.parcela_id);
    setMotivo("");
    setErro(null);
  }
  if (!sinal && abertoPara !== null) setAbertoPara(null);

  function submit() {
    if (!sinal?.confirmacao || !motivo.trim()) return;
    setErro(null);
    mutation.mutate(
      { eventoId: sinal.confirmacao.evento_id, motivo: motivo.trim() },
      {
        onSuccess: () => {
          toast.success("Confirmação estornada.");
          onClose();
        },
        onError: (err: unknown) => setErro(mensagemErroServidor(err, "Não foi possível estornar a confirmação.")),
      },
    );
  }

  return (
    <Dialog open={sinal != null} onOpenChange={(v) => !v && onClose()}>
      <DialogContent data-testid="negocio-estorno-dialog">
        <DialogHeader>
          <DialogTitle>Estornar confirmação de pagamento</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <p className="text-sm text-muted-foreground">
            A confirmação fica no histórico e o estorno é registrado como um novo fato. Se o negócio estava fechado, ele
            volta a ficar em aberto.
          </p>
          <div className="space-y-1.5">
            <Label htmlFor="negocio-estorno-motivo">Motivo</Label>
            <Textarea
              id="negocio-estorno-motivo"
              data-testid="negocio-estorno-motivo"
              value={motivo}
              onChange={(ev) => setMotivo(ev.target.value)}
            />
          </div>
          <ErroNoDialogo erro={erro} testId="negocio-estorno-erro" />
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancelar
          </Button>
          <Button
            variant="destructive"
            onClick={submit}
            disabled={!motivo.trim() || mutation.isPending}
            data-testid="negocio-estorno-salvar"
          >
            {mutation.isPending ? "Estornando…" : "Estornar"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function DistratoDialog({
  clienteId,
  estado,
  open,
  onClose,
}: {
  clienteId: string;
  estado: NegocioEstado;
  open: boolean;
  onClose: () => void;
}) {
  const mutation = useDistratar(clienteId);
  const [parte, setParte] = useState<ParteDesistente | "">("");
  const [motivo, setMotivo] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [estavaAberto, setEstavaAberto] = useState(false);

  if (open && !estavaAberto) {
    setEstavaAberto(true);
    setParte("");
    setMotivo("");
    setErro(null);
  }
  if (!open && estavaAberto) setEstavaAberto(false);

  const previa = parte ? estado.distrato_previa[parte] : null;

  function submit() {
    if (!parte) return;
    setErro(null);
    mutation.mutate(
      { parte_desistente: parte, motivo: motivo.trim() || null },
      {
        onSuccess: () => {
          toast.success("Distrato registrado.");
          onClose();
        },
        onError: (err: unknown) => setErro(mensagemErroServidor(err, "Não foi possível registrar o distrato.")),
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent data-testid="negocio-distrato-dialog">
        <DialogHeader>
          <DialogTitle>Registrar distrato</DialogTitle>
        </DialogHeader>
        <div className="space-y-3">
          <div className="space-y-1.5">
            <p className="text-sm font-medium" id="negocio-distrato-parte-rotulo">
              Quem desistiu?
            </p>
            <div role="radiogroup" aria-labelledby="negocio-distrato-parte-rotulo" className="flex gap-2">
              {(["comprador", "vendedor"] as const).map((p) => (
                <Button
                  key={p}
                  type="button"
                  size="sm"
                  role="radio"
                  aria-checked={parte === p}
                  variant={parte === p ? "default" : "outline"}
                  onClick={() => setParte(p)}
                  data-testid={`negocio-distrato-parte-${p}`}
                >
                  {p === "comprador" ? "Comprador" : "Vendedor"}
                </Button>
              ))}
            </div>
          </div>
          {previa ? (
            <div className="rounded-md border bg-muted/40 p-3 text-sm" data-testid="negocio-distrato-previa">
              {consequenciaTexto(parte as ParteDesistente, previa.sinal_valor, previa.multa_valor)}
            </div>
          ) : (
            <p className="text-xs text-muted-foreground">Escolha quem desistiu para ver as consequências.</p>
          )}
          <div className="space-y-1.5">
            <Label htmlFor="negocio-distrato-motivo">Motivo (opcional)</Label>
            <Textarea
              id="negocio-distrato-motivo"
              data-testid="negocio-distrato-motivo"
              value={motivo}
              onChange={(ev) => setMotivo(ev.target.value)}
            />
          </div>
          <ErroNoDialogo erro={erro} testId="negocio-distrato-erro" />
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Cancelar
          </Button>
          <Button
            variant="destructive"
            onClick={submit}
            disabled={!parte || mutation.isPending}
            data-testid="negocio-distrato-salvar"
          >
            {mutation.isPending ? "Registrando…" : "Confirmar distrato"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
