/**
 * Configurações → Leitura de documentos: the org's monthly budget for reading documents with AI.
 *
 * Platform owner only (the backend enforces it; the tab is hidden for everyone else). Shows the limit, the month's
 * spend, the percent used and which warning thresholds were reached; edits the limit. Passing the limit only notifies:
 * reading goes on. `leitura_paga_permitida` is false only while the month's spend cannot be read.
 * Server-state rules: skeleton only while there is no data, a refused save keeps what was typed and shows the server's
 * sentence, the answered state is written to the cache by the hook, unsaved edits are flagged.
 */
import { useState } from "react";
import { FileSearch, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { UnsavedChangesNotice, useBeforeUnloadGuard } from "@noctusai/lib/components";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { mensagemErroServidor } from "@/lib/erroServidor";
import { useOrcamentoExtracao, useSalvarOrcamentoExtracao } from "@/hooks/useOrcamentoExtracao";

const MAXIMO = 1_000_000;

const brl = (n: number) => n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

/** The typed text as a number (accepts "250" and "250,50"), or `null` when it is not a valid limit. */
export function lerValor(texto: string): number | null {
  const limpo = texto.trim().replace(/\./g, "").replace(",", ".");
  if (!/^\d+(\.\d{1,2})?$/.test(limpo)) return null;
  const n = Number(limpo);
  return n > 0 && n <= MAXIMO ? n : null;
}

export function OrcamentoExtracaoSection() {
  const { data, loading, isError, refetch, isRefreshing } = useOrcamentoExtracao();
  const salvar = useSalvarOrcamentoExtracao();
  const [texto, setTexto] = useState<string | undefined>(undefined);

  const atual = data ? String(data.orcamento_mensal_brl).replace(".", ",") : "";
  const sujo = texto !== undefined && texto !== atual;
  const valor = texto !== undefined ? lerValor(texto) : null;
  const erro = sujo && valor === null ? `Informe um valor em reais maior que zero e até ${brl(MAXIMO)}.` : null;
  useBeforeUnloadGuard(sujo);

  async function onSalvar() {
    if (!sujo || valor === null) return;
    try {
      await salvar.mutateAsync(valor);
      setTexto(undefined);
      toast.success("Orçamento mensal atualizado.");
    } catch (e) {
      // The typed value stays so the user can fix and retry.
      toast.error(mensagemErroServidor(e, "Não foi possível salvar o orçamento."));
    }
  }

  if (loading) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center p-12" data-testid="orcamento-carregando">
          <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
        </CardContent>
      </Card>
    );
  }

  if (isError && !data) {
    return (
      <Card>
        <CardContent className="flex flex-col items-center gap-3 p-12 text-center" data-testid="orcamento-erro">
          <p className="text-sm text-muted-foreground">Não foi possível carregar o orçamento de leitura de documentos.</p>
          <Button variant="outline" size="sm" onClick={() => refetch()} data-testid="orcamento-tentar-novamente">
            Tentar novamente
          </Button>
        </CardContent>
      </Card>
    );
  }

  if (!data) return null;

  const uso = data.uso_percentual;
  return (
    <Card id="orcamento-leitura-documentos">
      <CardHeader>
        <div className="flex items-center gap-3">
          <FileSearch className="h-5 w-5 text-muted-foreground" />
          <div>
            <CardTitle>Orçamento de leitura de documentos</CardTitle>
            <CardDescription>
              Quanto você espera gastar por mês com a leitura de documentos com IA nesta organização. Você recebe avisos
              ao se aproximar do limite e ao passar dele. A leitura não para: os documentos continuam sendo lidos.
            </CardDescription>
          </div>
          {isRefreshing && <Loader2 className="ml-auto h-4 w-4 animate-spin text-muted-foreground" />}
        </div>
      </CardHeader>
      <CardContent className="space-y-5">
        <div className="grid gap-3 sm:grid-cols-3" data-testid="orcamento-resumo">
          <div>
            <p className="text-xs text-muted-foreground">Gasto neste mês</p>
            <p className="text-lg font-semibold" data-testid="orcamento-gasto">
              {data.leitura_paga_permitida ? brl(data.gasto_mes_brl) : "—"}
            </p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground">Limite do mês{data.padrao ? " (padrão)" : ""}</p>
            <p className="text-lg font-semibold" data-testid="orcamento-limite">
              {brl(data.orcamento_mensal_brl)}
            </p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground">Usado</p>
            <p className="text-lg font-semibold" data-testid="orcamento-uso">
              {uso === null ? "—" : `${uso.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2" data-testid="orcamento-limiares">
          <span className="text-xs text-muted-foreground">Avisos ao dono:</span>
          {data.limiares.map((l) => {
            const atingido = data.limiar_atual !== null && l <= data.limiar_atual;
            return (
              <Badge key={l} variant={atingido ? "destructive" : "outline"} data-testid={`orcamento-limiar-${l}`}>
                {l}% {atingido ? "atingido" : "ainda não"}
              </Badge>
            );
          })}
        </div>

        {!data.leitura_paga_permitida ? (
          <p className="text-sm font-medium text-destructive" role="alert" data-testid="orcamento-status-indisponivel">
            Não foi possível conferir o gasto do mês. Enquanto isso, os documentos que precisam de IA ficam salvos,
            aguardando a leitura.
          </p>
        ) : data.limiar_atual !== null && data.limiar_atual >= 100 ? (
          <p className="text-sm font-medium" role="status" data-testid="orcamento-status-limite">
            O gasto do mês passou do limite. A leitura de documentos com IA continua normalmente.
          </p>
        ) : (
          <p className="text-sm text-muted-foreground" data-testid="orcamento-status-ok">
            A leitura de documentos com IA está funcionando normalmente.
          </p>
        )}

        <div className="flex flex-wrap items-end gap-3">
          <div className="space-y-1">
            <Label htmlFor="orcamento-input">Novo limite mensal (R$)</Label>
            <Input
              id="orcamento-input"
              data-testid="orcamento-input"
              inputMode="decimal"
              className="w-40"
              value={texto ?? atual}
              disabled={salvar.isPending}
              onChange={(e) => setTexto(e.target.value)}
            />
            {erro && (
              <p className="text-xs text-destructive" role="alert" data-testid="orcamento-erro-valor">
                {erro}
              </p>
            )}
          </div>
          <Button
            onClick={() => void onSalvar()}
            disabled={!sujo || valor === null || salvar.isPending}
            data-testid="orcamento-salvar"
          >
            {salvar.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Salvar
          </Button>
          <UnsavedChangesNotice dirty={sujo} data-testid="orcamento-nao-salvo" />
        </div>
      </CardContent>
    </Card>
  );
}
