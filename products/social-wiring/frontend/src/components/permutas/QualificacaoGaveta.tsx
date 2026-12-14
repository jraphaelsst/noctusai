/**
 * QualificacaoGaveta — a ficha de um imóvel em permuta a qualificar (migration 416).
 *
 * Mostra o dono (nome e telefone), o imóvel (código, endereço, valor), a linha do tempo das tentativas e o formulário do que o
 * proprietário respondeu. Ações: "Registrar tentativa", "Salvar respostas", "Concluir" (com resultado) e "Não contatar" em um clique
 * (com confirmação). As palavras do dono vão LITERAIS para as observações; os campos estruturados vão para as colunas existentes,
 * marcados campo a campo como preenchidos por pessoa (`criterios_origem[campo] = 'corretor'`).
 *
 * Quem pergunta é dado (humano agora, agente depois). A cadência de follow-up é outra fatia: aqui só se registram tentativas com data.
 * Toda recusa do servidor fica visível dentro da gaveta; nenhum estado fica em branco (carregando, erro, sem qualificação aberta).
 */
import { useState, type ReactNode } from "react";
import { toast } from "sonner";
import { Ban, Loader2, MessageCircle, Phone, Send } from "lucide-react";

import {
  RESULTADO_LABELS,
  useConcluirQualificacao,
  useFichaQualificacao,
  useIniciarQualificacao,
  useNaoContatar,
  useRegistrarResposta,
  useRegistrarTentativa,
  type Canal,
  type Criterios,
  type Evento,
  type Ficha,
  type Resultado,
} from "@/hooks/usePermutaQualificacao";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Skeleton } from "@noctusai/lib/design-system";

const SELECT_CLASSE =
  "flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-xs focus-visible:outline-hidden focus-visible:ring-1 focus-visible:ring-ring";

const TIPOS = ["apartamento", "casa", "casa em condomínio", "cobertura", "terreno", "comercial"];
/** As regiões que a One atende; o campo livre cobre o resto. */
const REGIOES = ["Granja Viana", "Cotia", "Butantã", "Raposo Tavares km 18-30+", "Jandira", "Barueri", "Alphaville"];
const CANAIS: { valor: Canal; rotulo: string }[] = [
  { valor: "whatsapp", rotulo: "WhatsApp" },
  { valor: "ligacao", rotulo: "Ligação" },
  { valor: "email", rotulo: "E-mail" },
  { valor: "outro", rotulo: "Outro" },
];
const RESULTADOS = Object.keys(RESULTADO_LABELS) as Resultado[];

const brl = (v: number | null | undefined) =>
  v == null ? "—" : v.toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
const quando = (iso: string) =>
  new Date(iso).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
const apenasDigitos = (t: string | null) => (t ?? "").replace(/\D/g, "");

function erroDoServidor(err: unknown, fallback: string): string {
  const msg = (err as { message?: string } | null)?.message;
  return msg && msg.trim() ? msg : fallback;
}

function Campo({ rotulo, children }: { rotulo: string; children: ReactNode }) {
  return (
    <div className="space-y-1">
      <Label className="text-xs text-muted-foreground">{rotulo}</Label>
      {children}
    </div>
  );
}

function textoDoEvento(e: Evento): string {
  const p = e.payload as Record<string, unknown>;
  switch (e.evento) {
    case "qualificacao_iniciada":
      return "Qualificação iniciada";
    case "tentativa_registrada":
      return `Tentativa ${Number(p.toque ?? 0) + 1} (toque ${String(p.toque)}) por ${String(p.canal ?? "")}`;
    case "resposta_registrada":
      return `Respondeu: “${String(p.texto ?? "")}”`;
    case "criterios_registrados":
      return "Critérios registrados";
    case "qualificacao_concluida":
      return `Concluída: ${RESULTADO_LABELS[p.resultado as Resultado] ?? String(p.resultado)}`;
  }
}

// ─── Formulário (remontado quando muda o imóvel ou a qualificação — ver `key`) ──

function Formulario({ ficha }: { ficha: Ficha }) {
  const ativoId = ficha.ativo.ativo_id;
  const q = ficha.qualificacao_atual;
  const extras = q?.criterios ?? {};
  const a = ficha.ativo;

  const [texto, setTexto] = useState("");
  const [tipos, setTipos] = useState<string[]>(
    ficha.interesses.filter((i) => i.tipo_imovel).map((i) => i.tipo_imovel as string),
  );
  const [regioes, setRegioes] = useState<string[]>(a.criterios_origem?.regiao_preferida === "corretor" ? (a.regiao_preferida ?? []) : []);
  const [outraRegiao, setOutraRegiao] = useState("");
  const [percentual, setPercentual] = useState(a.criterios_origem?.percentual_max === "corretor" ? String(a.percentual_max ?? "") : "");
  const [valorMax, setValorMax] = useState(a.criterios_origem?.faixa_preco_max === "corretor" ? String(a.faixa_preco_max ?? "") : "");
  const [pagaDiferenca, setPagaDiferenca] = useState(
    a.criterios_origem?.aceita_completar_diferenca === "corretor" && a.aceita_completar_diferenca != null ? (a.aceita_completar_diferenca ? "sim" : "nao") : "",
  );
  const [limiteDiferenca, setLimiteDiferenca] = useState(
    a.criterios_origem?.limite_complemento === "corretor" ? String(a.limite_complemento ?? "") : "",
  );
  const [quartos, setQuartos] = useState(String(extras.quartos_min ?? ""));
  const [vagas, setVagas] = useState(String(extras.vagas_min ?? ""));
  const [condominio, setCondominio] = useState(extras.condominio ?? "");
  const [planta, setPlanta] = useState(extras.aceita_na_planta == null ? "" : extras.aceita_na_planta ? "sim" : "nao");
  const [outrosBens, setOutrosBens] = useState(extras.outros_bens ?? "");

  const [toque, setToque] = useState(String(Math.min(3, ficha.eventos.filter((e) => e.evento === "tentativa_registrada").length)));
  const [canal, setCanal] = useState<Canal>("whatsapp");
  const [resultado, setResultado] = useState<Resultado | "">("");
  const [confirmaNaoContatar, setConfirmaNaoContatar] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  const iniciar = useIniciarQualificacao();
  const tentativa = useRegistrarTentativa();
  const resposta = useRegistrarResposta();
  const concluir = useConcluirQualificacao();
  const naoContatar = useNaoContatar();
  const ocupado = [iniciar, tentativa, resposta, concluir, naoContatar].some((m) => m.isPending);

  const num = (v: string) => (v.trim() === "" ? undefined : Number(v.replace(",", ".")));
  const alternar = (lista: string[], item: string) => (lista.includes(item) ? lista.filter((x) => x !== item) : [...lista, item]);

  async function executar(acao: () => Promise<unknown>, sucesso: string) {
    setErro(null);
    try {
      await acao();
      toast.success(sucesso);
    } catch (err) {
      // A recusa fica na gaveta: nunca silenciosa, nunca fechada por cima.
      setErro(erroDoServidor(err, "Não foi possível salvar. Tente novamente."));
    }
  }

  function montarCriterios(): Criterios {
    const todasRegioes = [...regioes, ...outraRegiao.split(",").map((r) => r.trim()).filter(Boolean)];
    const c: Criterios = {};
    if (tipos.length) c.tipos_aceitos = tipos;
    if (todasRegioes.length) c.regioes = todasRegioes;
    if (num(percentual) !== undefined) c.percentual_max = Math.round(num(percentual) as number);
    if (num(valorMax) !== undefined) c.faixa_preco_max = num(valorMax);
    if (pagaDiferenca) c.aceita_completar_diferenca = pagaDiferenca === "sim";
    if (num(limiteDiferenca) !== undefined) c.limite_complemento = num(limiteDiferenca);
    if (num(quartos) !== undefined) c.quartos_min = Math.round(num(quartos) as number);
    if (num(vagas) !== undefined) c.vagas_min = Math.round(num(vagas) as number);
    if (condominio.trim()) c.condominio = condominio.trim();
    if (planta) c.aceita_na_planta = planta === "sim";
    if (outrosBens.trim()) c.outros_bens = outrosBens.trim();
    return c;
  }

  const fone = apenasDigitos(a.proprietario_telefone);
  const tentativas = ficha.eventos.filter((e) => e.evento === "tentativa_registrada");

  return (
    <div className="space-y-5">
      {/* Imóvel e dono */}
      <section className="space-y-1 rounded-md border p-3 text-sm">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-semibold">{a.codigo ?? "Sem código"}</span>
          {a.titulo && <span className="text-muted-foreground">{a.titulo}</span>}
          <Badge variant="secondary" className="ml-auto">
            {a.matches_potenciais} match{a.matches_potenciais === 1 ? "" : "es"} possíve{a.matches_potenciais === 1 ? "l" : "is"}
          </Badge>
        </div>
        <p className="text-muted-foreground">{a.endereco ?? "Endereço não informado"}</p>
        <p>
          Valor: <span className="font-medium">{brl(a.valor)}</span>
        </p>
        <div className="flex flex-wrap items-center gap-2 pt-1">
          <span className="font-medium">{a.proprietario_nome ?? "Proprietário sem nome"}</span>
          {fone ? (
            <>
              <a className="inline-flex items-center gap-1 text-primary hover:underline" href={`tel:+55${fone}`}>
                <Phone className="h-3.5 w-3.5" />
                {a.proprietario_telefone}
              </a>
              <a
                className="inline-flex items-center gap-1 text-primary hover:underline"
                href={`https://wa.me/55${fone}`}
                target="_blank"
                rel="noreferrer"
              >
                <MessageCircle className="h-3.5 w-3.5" />
                WhatsApp
              </a>
            </>
          ) : (
            <span className="text-muted-foreground">Telefone não informado</span>
          )}
        </div>
        {a.observacoes && (
          <p className="whitespace-pre-line border-t pt-2 text-xs text-muted-foreground">{a.observacoes}</p>
        )}
      </section>

      {!ficha.contato.pode && (
        <div className="flex gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm">
          <Ban className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
          <p>Não contatar este proprietário{ficha.contato.motivo ? `: ${ficha.contato.motivo}` : "."}</p>
        </div>
      )}

      {erro && (
        <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
          {erro}
        </div>
      )}

      {/* Tentativas */}
      <section className="space-y-2">
        <h3 className="text-sm font-semibold">Tentativas</h3>
        {ficha.eventos.length === 0 ? (
          <p className="text-sm text-muted-foreground">Nenhum contato registrado ainda.</p>
        ) : (
          <ol className="space-y-1 text-sm">
            {ficha.eventos.map((e) => (
              <li key={e.id} className="flex gap-2">
                <span className="w-24 shrink-0 tabular-nums text-xs text-muted-foreground">{quando(e.quando)}</span>
                <span className="break-words">
                  {textoDoEvento(e)}
                  <span className="text-xs text-muted-foreground">
                    {" "}
                    · {e.operador_nome} ({e.operador_tipo === "agente" ? "agente" : "pessoa"})
                  </span>
                </span>
              </li>
            ))}
          </ol>
        )}

        {!q ? (
          ficha.contato.pode && (
            <Button disabled={ocupado} onClick={() => executar(() => iniciar.mutateAsync({ ativoId }), "Qualificação iniciada")}>
              {iniciar.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Iniciar qualificação
            </Button>
          )
        ) : (
          <div className="flex flex-wrap items-end gap-2 pt-1">
            <Campo rotulo="Toque">
              <select className={SELECT_CLASSE} value={toque} onChange={(e) => setToque(e.target.value)}>
                {[0, 1, 2, 3].map((n) => (
                  <option key={n} value={n}>
                    {n === 0 ? "0 · primeira mensagem" : `${n} · follow-up`}
                  </option>
                ))}
              </select>
            </Campo>
            <Campo rotulo="Canal">
              <select className={SELECT_CLASSE} value={canal} onChange={(e) => setCanal(e.target.value as Canal)}>
                {CANAIS.map((c) => (
                  <option key={c.valor} value={c.valor}>
                    {c.rotulo}
                  </option>
                ))}
              </select>
            </Campo>
            <Button
              variant="secondary"
              disabled={ocupado || !ficha.contato.pode}
              onClick={() =>
                executar(
                  () => tentativa.mutateAsync({ ativoId, qualificacaoId: q.id, toque: Number(toque), canal }),
                  "Tentativa registrada",
                )
              }
            >
              {tentativa.isPending ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Send className="mr-2 h-4 w-4" />}
              Registrar tentativa
            </Button>
            <span className="text-xs text-muted-foreground">{tentativas.length} registrada(s)</span>
          </div>
        )}
      </section>

      {/* Respostas */}
      {q && (
        <section className="space-y-3">
          <h3 className="text-sm font-semibold">O que o proprietário respondeu</h3>
          <Campo rotulo="Palavras dele (ficam salvas como ele disse, com data e quem registrou)">
            <Textarea rows={3} value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Cole ou digite a resposta do proprietário" />
          </Campo>

          <Campo rotulo="Tipos aceitos">
            <div className="flex flex-wrap gap-2">
              {TIPOS.map((t) => (
                <Button key={t} size="sm" type="button" variant={tipos.includes(t) ? "default" : "outline"} onClick={() => setTipos(alternar(tipos, t))}>
                  {t}
                </Button>
              ))}
            </div>
          </Campo>

          <Campo rotulo="Regiões">
            <div className="flex flex-wrap gap-2">
              {REGIOES.map((r) => (
                <Button key={r} size="sm" type="button" variant={regioes.includes(r) ? "default" : "outline"} onClick={() => setRegioes(alternar(regioes, r))}>
                  {r}
                </Button>
              ))}
            </div>
            <Input className="mt-2" placeholder="Outras regiões (separe por vírgula)" value={outraRegiao} onChange={(e) => setOutraRegiao(e.target.value)} />
          </Campo>

          <div className="grid gap-3 sm:grid-cols-2">
            <Campo rotulo="Até quanto em permuta (% do valor)">
              <Input inputMode="numeric" placeholder="ex.: 50" value={percentual} onChange={(e) => setPercentual(e.target.value)} />
            </Campo>
            <Campo rotulo="…ou até quanto em R$">
              <Input inputMode="decimal" placeholder="ex.: 800000" value={valorMax} onChange={(e) => setValorMax(e.target.value)} />
            </Campo>
            <Campo rotulo="Paga a diferença?">
              <select className={SELECT_CLASSE} value={pagaDiferenca} onChange={(e) => setPagaDiferenca(e.target.value)}>
                <option value="">Não informado</option>
                <option value="sim">Sim</option>
                <option value="nao">Não</option>
              </select>
            </Campo>
            <Campo rotulo="Diferença máxima (R$)">
              <Input inputMode="decimal" value={limiteDiferenca} onChange={(e) => setLimiteDiferenca(e.target.value)} />
            </Campo>
            <Campo rotulo="Quartos (mínimo)">
              <Input inputMode="numeric" value={quartos} onChange={(e) => setQuartos(e.target.value)} />
            </Campo>
            <Campo rotulo="Vagas (mínimo)">
              <Input inputMode="numeric" value={vagas} onChange={(e) => setVagas(e.target.value)} />
            </Campo>
            <Campo rotulo="Condomínio (exigência)">
              <Input placeholder="ex.: só condomínio fechado" value={condominio} onChange={(e) => setCondominio(e.target.value)} />
            </Campo>
            <Campo rotulo="Aceita na planta?">
              <select className={SELECT_CLASSE} value={planta} onChange={(e) => setPlanta(e.target.value)}>
                <option value="">Não informado</option>
                <option value="sim">Sim</option>
                <option value="nao">Não</option>
              </select>
            </Campo>
          </div>
          <Campo rotulo="Outros bens (carro etc.)">
            <Input value={outrosBens} onChange={(e) => setOutrosBens(e.target.value)} />
          </Campo>

          <Button
            disabled={ocupado || (!texto.trim() && Object.keys(montarCriterios()).length === 0)}
            onClick={() =>
              executar(async () => {
                const criterios = montarCriterios();
                await resposta.mutateAsync({
                  ativoId,
                  qualificacaoId: q.id,
                  texto: texto.trim() || undefined,
                  criterios: Object.keys(criterios).length ? criterios : undefined,
                });
                setTexto("");
              }, "Respostas salvas")
            }
          >
            {resposta.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Salvar respostas
          </Button>
        </section>
      )}

      {/* Concluir / não contatar */}
      <section className="flex flex-wrap items-end gap-2 border-t pt-4">
        {q && (
          <>
            <Campo rotulo="Resultado">
              <select className={SELECT_CLASSE} value={resultado} onChange={(e) => setResultado(e.target.value as Resultado | "")}>
                <option value="">Escolha…</option>
                {RESULTADOS.map((r) => (
                  <option key={r} value={r}>
                    {RESULTADO_LABELS[r]}
                  </option>
                ))}
              </select>
            </Campo>
            <Button
              disabled={ocupado || !resultado}
              onClick={() =>
                resultado &&
                executar(() => concluir.mutateAsync({ ativoId, qualificacaoId: q.id, resultado }), "Qualificação concluída")
              }
            >
              {concluir.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Concluir
            </Button>
          </>
        )}
        {ficha.contato.pode && (
          <Button variant="destructive" className="ml-auto" disabled={ocupado} onClick={() => setConfirmaNaoContatar(true)}>
            <Ban className="mr-2 h-4 w-4" />
            Não contatar
          </Button>
        )}
      </section>

      <AlertDialog open={confirmaNaoContatar} onOpenChange={setConfirmaNaoContatar}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Não contatar este proprietário?</AlertDialogTitle>
            <AlertDialogDescription>
              {a.proprietario_nome ?? "O proprietário"} sai da fila e nenhum contato (de pessoa ou do agente) será feito sobre os imóveis dele.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Voltar</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => executar(() => naoContatar.mutateAsync({ ativoId }), "Marcado como não contatar")}
            >
              Não contatar
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}

// ─── Gaveta ─────────────────────────────────────────────────────────────────

export function QualificacaoGaveta({ ativoId, onFechar }: { ativoId: string | null; onFechar: () => void }) {
  const ficha = useFichaQualificacao(ativoId);

  return (
    <Dialog open={ativoId !== null} onOpenChange={(aberto) => !aberto && onFechar()}>
      <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>Qualificar permuta</DialogTitle>
          <DialogDescription>Descubra o que o proprietário aceita em troca e registre cada contato.</DialogDescription>
        </DialogHeader>

        {ficha.isPending && !ficha.data ? (
          <div className="space-y-3" data-testid="qualificacao-carregando">
            <Skeleton width="100%" height={90} label="Carregando imóvel" />
            <Skeleton width="100%" height={140} label="Carregando tentativas" />
          </div>
        ) : ficha.isError && !ficha.data ? (
          <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
            Não foi possível carregar o imóvel. {erroDoServidor(ficha.error, "Tente novamente.")}
          </div>
        ) : ficha.data ? (
          <Formulario key={`${ficha.data.ativo.ativo_id}:${ficha.data.qualificacao_atual?.id ?? "sem"}`} ficha={ficha.data} />
        ) : null}
      </DialogContent>
    </Dialog>
  );
}
