/**
 * `<VistaSaidaSection/>` — "Envio de clientes e leads ao Vista" block of the Vista card (owner only; nothing renders for anyone else).
 *
 * Three states: desligada / simulação (records what would go, sends nothing) / ligada. Turning it on asks first: Vista is the agency's
 * live system. The comparison ("O que o Vista já tem") only reads Vista and works in any state. Below, the queue: what waits, what went, what failed and what needs a person, each with its action. It governs people
 * only; editing imóveis in Vista keeps its own switch in "Sincronização com o Vista".
 */
import { useState } from "react";
import { Loader2, RotateCcw } from "lucide-react";
import { useEffectiveSSOContext } from "@noctusai/lib/design-system";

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
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  useAgirNoItemVistaSaida,
  useCompararVistaSaida,
  useMudarModoVistaSaida,
  useVistaSaida,
  useVistaSaidaItens,
  type VistaSaidaAcao,
  type VistaSaidaComparacao,
  type VistaSaidaItem,
  type VistaSaidaModo,
  type VistaSaidaOrigem,
  type VistaSaidaSituacao,
} from "@/hooks/useVistaSaida";
import { mensagemErroServidor } from "@/lib/erroServidor";

const MODOS: { modo: VistaSaidaModo; titulo: string; texto: string }[] = [
  { modo: "desligada", titulo: "Desligada", texto: "Nada é registrado nem enviado." },
  { modo: "simulacao", titulo: "Simulação", texto: "Registra o que seria enviado, sem enviar nada." },
  { modo: "ligada", titulo: "Ligada", texto: "Envia ao Vista a cada 5 minutos, com uma nota datada no cadastro." },
];

const SITUACOES: { situacao: VistaSaidaSituacao; rotulo: string; sempre?: boolean }[] = [
  { situacao: "esperando_pessoa", rotulo: "Esperando decisão", sempre: true },
  { situacao: "falhou", rotulo: "Não enviados", sempre: true },
  { situacao: "na_fila", rotulo: "Na fila", sempre: true },
  { situacao: "tentando_de_novo", rotulo: "Tentando de novo" },
  { situacao: "parado", rotulo: "Parados" },
  { situacao: "enviado", rotulo: "Enviados", sempre: true },
  { situacao: "simulado", rotulo: "Simulados" },
];

const MOTIVOS: Record<string, string> = {
  sem_mudanca: "O valor voltou ao que era",
  veio_do_vista: "O valor veio do próprio Vista",
  origem_desconhecida: "Não se sabe de onde veio o valor",
  campo_vazio: "O campo foi apagado (apagar não é enviado)",
  valor_nao_enviavel: "Valor sem formato aceito",
  sem_vinculo: "Cliente sem cadastro ligado no Vista",
  sem_canal: "Lead sem canal informado",
  canal_alimenta_vista: "Lead de portal ou do site, que o Vista já recebe",
  sem_nome: "Lead sem nome",
  sem_contato: "Lead sem telefone ou e-mail",
  sem_telefone: "Lead só com e-mail (o Vista exige telefone)",
  nasceu_no_vista: "Lead que veio do próprio Vista",
  registro_removido: "Cadastro removido antes do envio",
  envio_mudou: "O envio foi ligado ou desligado antes de preparar",
};

const ORIGENS: Record<VistaSaidaOrigem, string> = {
  nosso: "social-wiring",
  senseys: "Senseys",
  lais: "Laís",
  outro: "outro canal",
  sem_rotulo: "origem não informada",
};

const VERIFICACOES: Record<string, string> = {
  criado: "Criado no Vista",
  ja_existia: "Já existia no Vista",
  duvidoso: "O Vista tem outro nome com este telefone",
  falhou: "Não entrou no Vista",
};
const CORRETORES: Record<string, string> = {
  confirmado: "corretor padrão confirmado",
  nao_confirmado: "corretor padrão não confirmado",
  mantido: "corretores mantidos",
  sem_padrao: "sem corretor padrão definido",
};

function quando(iso: string | null): string {
  const d = iso ? new Date(iso) : null;
  return !d || Number.isNaN(d.getTime()) ? "—" : d.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

export function VistaSaidaSection() {
  const dono = useEffectiveSSOContext().org.role === "owner";
  return dono ? <Conteudo /> : null;
}

function Conteudo() {
  const { data, showSkeleton, isRefreshing, isError, refetch } = useVistaSaida();
  const mudar = useMudarModoVistaSaida();
  const [confirmando, setConfirmando] = useState(false);
  const [filtro, setFiltro] = useState<VistaSaidaSituacao | null>(null);

  if (showSkeleton) {
    return (
      <div className="flex items-center justify-center p-4" data-testid="vista-saida-skeleton">
        <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
      </div>
    );
  }
  if (!data) {
    return (
      <div className="space-y-2 rounded-md border p-3 text-center" data-testid="vista-saida-erro">
        <p className="text-sm text-muted-foreground">Não foi possível carregar o envio ao Vista.</p>
        <Button variant="outline" size="sm" onClick={() => void refetch()}>
          <RotateCcw className="mr-1 h-3.5 w-3.5" />
          Tentar novamente
        </Button>
      </div>
    );
  }

  const motivos = Object.entries(data.nao_enviadas).sort((a, b) => b[1] - a[1]);
  const visiveis = SITUACOES.filter((s) => s.sempre || data.contagem[s.situacao] > 0);

  return (
    <section className="space-y-4 rounded-md border p-3" data-testid="vista-saida">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h4 className="text-sm font-medium">Envio de clientes e leads ao Vista</h4>
          <p className="text-xs text-muted-foreground">
            Leva ao Vista o contato e o cadastro dos clientes ligados a ele e os leads novos (digitados,
            de formulários da Meta e da Julia). Leads de portal e do site ficam de fora: o Vista já os recebe. CPF, RG,
            documentos e dados financeiros nunca são enviados. Imóveis não passam por aqui.
          </p>
        </div>
        {(isRefreshing || mudar.isPending) && (
          <Loader2 className="h-3 w-3 animate-spin text-muted-foreground" data-testid="vista-saida-atualizando" />
        )}
      </div>

      <fieldset className="space-y-2" disabled={mudar.isPending}>
        <legend className="sr-only">Estado do envio ao Vista</legend>
        {MODOS.map(({ modo, titulo, texto }) => (
          <label key={modo} className="flex cursor-pointer items-start gap-2">
            <input
              type="radio"
              name="vista-saida-modo"
              className="mt-1"
              checked={data.modo === modo}
              data-testid={`vista-saida-modo-${modo}`}
              onChange={() => (modo === "ligada" ? setConfirmando(true) : mudar.mutate(modo))}
            />
            <span>
              <span className="text-sm font-medium">{titulo}</span>
              <span className="block text-xs text-muted-foreground">{texto}</span>
            </span>
          </label>
        ))}
      </fieldset>
      {mudar.isError && (
        <p className="text-xs font-medium text-destructive" role="alert" data-testid="vista-saida-erro-modo">
          {mensagemErroServidor(mudar.error, "Não foi possível mudar o envio ao Vista.")}
        </p>
      )}
      {isError && (
        <p className="text-xs text-destructive" role="alert">
          Não foi possível atualizar. Os números podem estar desatualizados.
        </p>
      )}

      <Comparacao dados={data.comparacao} />

      <div className="flex flex-wrap gap-2" data-testid="vista-saida-contagem">
        {visiveis.map(({ situacao, rotulo }) => (
          <Button
            key={situacao}
            type="button"
            size="sm"
            variant={filtro === situacao ? "default" : "outline"}
            aria-pressed={filtro === situacao}
            data-testid={`vista-saida-filtro-${situacao}`}
            onClick={() => setFiltro(filtro === situacao ? null : situacao)}
          >
            {rotulo}: {data.contagem[situacao]}
          </Button>
        ))}
      </div>
      {data.aguardando_preparo > 0 && (
        <p className="text-xs text-muted-foreground" data-testid="vista-saida-preparo">
          {data.aguardando_preparo} {data.aguardando_preparo === 1 ? "mudança entra" : "mudanças entram"} na próxima rodada.
        </p>
      )}
      {data.parcial && <p className="text-xs text-muted-foreground">Contagem dos 1.000 itens mais recentes.</p>}

      <Itens filtro={filtro} />

      {motivos.length > 0 && (
        <details className="text-xs text-muted-foreground" data-testid="vista-saida-motivos">
          <summary className="cursor-pointer">Mudanças que não precisaram ser enviadas</summary>
          <ul className="mt-1 space-y-0.5">
            {motivos.map(([motivo, n]) => (
              <li key={motivo}>
                {MOTIVOS[motivo] ?? motivo}: {n}
              </li>
            ))}
          </ul>
        </details>
      )}

      <AlertDialog open={confirmando} onOpenChange={setConfirmando}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Ligar o envio ao Vista?</AlertDialogTitle>
            <AlertDialogDescription>
              A partir de agora, o que a equipe mudar no cadastro de clientes ligados ao Vista e os leads novos
              serão gravados no Vista da empresa. O que foi mudado antes, ou só simulado, não é enviado.
              {data.contagem.parado > 0 && ` Há ${data.contagem.parado} item(ns) parado(s) que voltam para a fila.`}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction
              data-testid="vista-saida-confirmar"
              onClick={() => {
                mudar.mutate("ligada");
                setConfirmando(false);
              }}
            >
              Ligar o envio
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </section>
  );
}

function Comparacao({ dados }: { dados: VistaSaidaComparacao }) {
  const comparar = useCompararVistaSaida();
  const origens = Object.entries(dados.por_origem) as [VistaSaidaOrigem, number][];
  const corretores = Object.entries(dados.por_corretor).sort((a, b) => b[1] - a[1]);
  const falhas = Object.values(comparar.data?.erros ?? {}).reduce((a, b) => a + b, 0);
  return (
    <div className="space-y-2 rounded-md border p-2 text-xs" data-testid="vista-saida-comparacao">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h5 className="text-sm font-medium">O que o Vista já tem</h5>
          <p className="text-muted-foreground">Procura no Vista os leads que chegaram aqui. Só lê, nunca grava no Vista.</p>
        </div>
        <Button size="sm" variant="outline" disabled={comparar.isPending} onClick={() => comparar.mutate()} data-testid="vista-saida-comparar">
          {comparar.isPending && <Loader2 className="mr-1 h-3 w-3 animate-spin" />}
          Comparar agora
        </Button>
      </div>
      {dados.leads === 0 ? (
        <p className="text-muted-foreground">Nenhum lead comparado nos últimos {dados.dias} dias.</p>
      ) : (
        <ul className="space-y-0.5">
          <li>
            Últimos {dados.dias} dias: {dados.leads} comparados, {dados.encontrados} no Vista, {dados.nao_encontrados} fora do Vista
            {dados.duvidosos > 0 && `, ${dados.duvidosos} com outro nome no mesmo telefone`}.
          </li>
          {origens.length > 0 && <li>Quem criou: {origens.map(([o, n]) => `${ORIGENS[o] ?? o} ${n}`).join(", ")}.</li>}
          {corretores.length > 0 && (
            <li>Corretor no Vista (código): {corretores.map(([c, n]) => `${c === "nenhum" ? "sem corretor" : c} ${n}`).join(", ")}.</li>
          )}
          {dados.imovel_igual + dados.imovel_diferente > 0 && (
            <li>
              Mesmo imóvel em {dados.imovel_igual}, imóvel diferente em {dados.imovel_diferente}.
            </li>
          )}
          {dados.minutos_mediana !== null && (
            <li>
              Diferença típica de chegada: {dados.minutos_mediana} min (medida em {dados.com_hora}; nos demais o Vista só guarda o dia).
            </li>
          )}
          <li className="text-muted-foreground">Última comparação: {quando(dados.ultima_em)}</li>
        </ul>
      )}
      {comparar.data && (
        <p role="status">
          {comparar.data.comparados} comparados agora{comparar.data.restantes > 0 && `, faltam ${comparar.data.restantes}`}
          {falhas > 0 && `. O Vista não respondeu em ${falhas}`}.
        </p>
      )}
      {comparar.isError && (
        <p className="font-medium text-destructive" role="alert">
          {mensagemErroServidor(comparar.error, "Não foi possível comparar com o Vista.")}
        </p>
      )}
    </div>
  );
}

/** What Vista showed for one lead, in one sentence. */
function achadoNoVista(c: NonNullable<VistaSaidaItem["comparacao"]>): string {
  if (c.resultado === "nao_encontrado") return "Ainda não está no Vista.";
  if (c.resultado === "duvidoso") return `O Vista tem outro nome com este telefone (cadastro ${c.codigo_vista}).`;
  const partes = [`Já está no Vista (cadastro ${c.codigo_vista})`, `criado por ${ORIGENS[c.origem ?? "sem_rotulo"]}`];
  partes.push(c.corretores.length ? `corretor ${c.corretores.join(", ")}` : "sem corretor");
  if (c.imovel_confere === false) partes.push(`imóvel ${c.imovel}`);
  if (c.minutos !== null) partes.push(c.minutos >= 0 ? `${c.minutos} min depois daqui` : `${-c.minutos} min antes daqui`);
  return `${partes.join(", ")}.`;
}

function Itens({ filtro }: { filtro: VistaSaidaSituacao | null }) {
  const { data, showSkeleton, isError, refetch } = useVistaSaidaItens(filtro);
  const agir = useAgirNoItemVistaSaida();

  if (showSkeleton) return <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" data-testid="vista-saida-itens-carregando" />;
  if (!data) {
    return (
      <div className="space-y-2" data-testid="vista-saida-itens-erro">
        <p className="text-xs text-destructive">Não foi possível carregar os itens.</p>
        <Button variant="outline" size="sm" onClick={() => void refetch()}>
          Tentar novamente
        </Button>
      </div>
    );
  }
  return (
    <div className="space-y-2">
      {isError && (
        <p className="text-xs text-destructive" role="alert">
          Não foi possível atualizar a lista.
        </p>
      )}
      {data.length === 0 && (
        <p className="text-xs text-muted-foreground" data-testid="vista-saida-vazio">
          Nenhum item {filtro ? "nesta situação" : "ainda"}.
        </p>
      )}
      {data.map((item) => (
        <Item
          key={item.id}
          item={item}
          ocupado={agir.isPending && agir.variables?.id === item.id}
          erro={agir.isError && agir.variables?.id === item.id ? mensagemErroServidor(agir.error, "Não foi possível concluir.") : null}
          onAgir={(a) => agir.mutate(a)}
        />
      ))}
    </div>
  );
}

function Item({
  item,
  ocupado,
  erro,
  onAgir,
}: {
  item: VistaSaidaItem;
  ocupado: boolean;
  erro: string | null;
  onAgir: (a: VistaSaidaAcao) => void;
}) {
  const rotulo = SITUACOES.find((s) => s.situacao === item.situacao)?.rotulo ?? item.situacao;
  return (
    <article className="space-y-2 rounded-md border p-2 text-xs" data-testid={`vista-saida-item-${item.id}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm font-medium">{item.nome || "Sem nome"}</span>
        <Badge variant="outline">{item.tipo === "lead" ? "Lead novo" : "Cadastro"}</Badge>
        <Badge variant={item.situacao === "falhou" || item.situacao === "esperando_pessoa" ? "destructive" : "outline"}>{rotulo}</Badge>
        <span className="text-muted-foreground">
          {quando(item.criado_em)}
          {item.codigo_vista ? ` · Vista ${item.codigo_vista}` : ""}
        </span>
      </div>
      <dl className="space-y-0.5">
        {item.campos.map((c) => (
          <div key={c.campo} className="flex flex-wrap gap-1">
            <dt className="text-muted-foreground">{c.rotulo}:</dt>
            <dd>
              {c.divergente ? (
                <>
                  aqui <strong>{c.valor || "vazio"}</strong>, no Vista <strong>{c.valor_vista || "vazio"}</strong>
                </>
              ) : (
                c.valor || "vazio"
              )}
            </dd>
          </div>
        ))}
      </dl>
      {item.verificacao && (
        <p>
          {VERIFICACOES[item.verificacao.resultado] ?? item.verificacao.resultado}
          {item.verificacao.corretor && `, ${CORRETORES[item.verificacao.corretor] ?? item.verificacao.corretor}`}.
        </p>
      )}
      {item.comparacao && <p className="text-muted-foreground">{achadoNoVista(item.comparacao)}</p>}
      {item.erro && <p className="text-destructive">{item.erro}</p>}
      {item.decisao === "cadastro" && (
        <div className="flex flex-wrap gap-2">
          <Button size="sm" disabled={ocupado} onClick={() => onAgir({ id: item.id, acao: "decidir", escolha: "mesma_pessoa" })}>
            É a mesma pessoa
          </Button>
          <Button size="sm" variant="outline" disabled={ocupado} onClick={() => onAgir({ id: item.id, acao: "decidir", escolha: "outra_pessoa" })}>
            É outra pessoa
          </Button>
        </div>
      )}
      {item.decisao === "valor" && (
        <div className="flex flex-wrap gap-2">
          <Button size="sm" disabled={ocupado} onClick={() => onAgir({ id: item.id, acao: "decidir", escolha: "enviar_nosso" })}>
            Enviar o nosso valor
          </Button>
          <Button
            size="sm"
            variant="outline"
            disabled={ocupado}
            onClick={() => onAgir({ id: item.id, acao: "decidir", escolha: "manter_vista" })}
          >
            Ficar com o do Vista
          </Button>
        </div>
      )}
      {item.situacao === "falhou" && (
        <div className="space-y-1">
          <Button size="sm" variant="outline" disabled={ocupado} onClick={() => onAgir({ id: item.id, acao: "tentar" })}>
            Tentar de novo
          </Button>
        </div>
      )}
      {erro && (
        <p className="font-medium text-destructive" role="alert">
          {erro}
        </p>
      )}
    </article>
  );
}
