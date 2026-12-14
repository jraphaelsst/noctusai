/**
 * The ONE tinted card of a lead: the single question its situation asks, with normal 46 px answers (the kit's NextStepCard). What it
 * offers is only what `acoes` allows this person (the coordination sees "Quem vai atender?", the management sees the rest, the owner
 * both); a person with nothing to answer sees the situation in a sentence. A lead that is not due yet says when it comes back, and
 * "Já tenho notícia" opens the question anyway. Commands with no question are sent straight; the others open their drawer.
 */
import { useState } from "react";
import { NextStepCard } from "@noctusai/lib/components";

import { Alerta, Btn, Meta, cx } from "@/processos/components/ui";
import { fData } from "@/processos/format";
import { Av } from "@/processos/components/pv";
import type { Acao, CasoLead, FormaPagamento, ImovelDaProposta } from "../types";
import { PropostasDoLead } from "./PropostasDoLead";
import { PilulaSituacao, PrazoLead, quando } from "../status";
import type { Rodar } from "./Gavetas";

export interface Pergunta {
  eyebrow: string;
  titulo: string;
  respostas: Resposta[];
  /** A sentence under the title (who has it, how it ended). */
  texto?: string;
}
type Resposta = { chave: string; rotulo: string; principal?: boolean } & (
  | { tipo: "gaveta"; comando: string; inicial?: string }
  | { tipo: "direto"; comando: string; payload?: Record<string, unknown>; aviso: string }
  | { tipo: "proposta"; imovel?: ImovelDaProposta }
);

export const emQuando = (iso: string): string => { const q = quando(iso); return q === "hoje" || q === "amanhã" ? q : `em ${q}`; };

const nomeDe = (c: CasoLead) => c.corretor?.nome ?? "o corretor";

/** The question of a situation (before the filter by what the person may do). `forcar` = "Já tenho notícia" on a lead that is not due. */
export function perguntaDe(c: CasoLead, forcar: boolean): Pergunta {
  const vencida = c.tarefa !== null || forcar;
  const base = { eyebrow: "Próximo passo" };
  switch (c.situacao) {
    case "novo":
      return { ...base, titulo: "Quem vai atender?", respostas: [{ chave: "designar", tipo: "gaveta", comando: "designar", rotulo: "Escolher o corretor", principal: true }] };
    case "conferir":
      return { ...base, titulo: "Em que ponto está?", respostas: [{ chave: "conferir", tipo: "gaveta", comando: "conferir", rotulo: "Dizer em que ponto está", principal: true }] };
    case "proposta":
      // Several deals may run at the same time: "Fazer outra proposta" lives in the lead's menu and the form asks which property.
      return { eyebrow: "Situação", titulo: "Virou proposta", respostas: [] };
    case "encerrado":
      return { eyebrow: "Situação", titulo: "Encerrado", respostas: [{ chave: "reabrir", tipo: "direto", comando: "reabrir", rotulo: "Reabrir", principal: true, aviso: "Atendimento reaberto." }] };
    default:
  }
  if (!vencida) return { eyebrow: "Situação", titulo: c.volta_em ? `Volta para você ${emQuando(c.volta_em)}` : c.rotulo, respostas: [{ chave: "noticia", tipo: "gaveta", comando: "noticia", rotulo: "Já tenho notícia" }] };
  if (c.situacao === "credito") {
    // The credit column: waiting for the approval; once approved the proposal is the next thing.
    if (c.credito?.aprovado) return { ...base, titulo: "Crédito aprovado. Já pode fazer a proposta.", respostas: [{ chave: "proposta", tipo: "proposta", rotulo: "Fazer a proposta", principal: true }] };
    return { ...base, titulo: "O crédito foi aprovado?", respostas: [
      { chave: "credito-ok", tipo: "direto", comando: "aprovar_credito", rotulo: "Crédito aprovado", principal: true, aviso: "Anotado: crédito aprovado. Já pode fazer a proposta." },
      { chave: "credito-nao", tipo: "gaveta", comando: "recusar_credito", rotulo: "Crédito recusado" },
    ] };
  }
  if (c.situacao === "visita_marcada")
    return { ...base, titulo: "A visita aconteceu?", respostas: [
      // "Sim" asks WHEN (the booked moment, or now, editable): a visit recorded late keeps its real day and hour.
      { chave: "sim", tipo: "gaveta", comando: "visita_resultado", rotulo: "Sim, aconteceu", principal: true },
      { chave: "nao", tipo: "direto", comando: "visita_resultado", payload: { aconteceu: false }, rotulo: "Não aconteceu", aviso: "Anotado: a visita não aconteceu." },
    ] };
  if (c.situacao === "sem_resposta")
    return { ...base, titulo: "O cliente respondeu?", respostas: [
      { chave: "respondeu", tipo: "direto", comando: "cliente_respondeu", rotulo: "Sim, respondeu", principal: true, aviso: "Anotado: o cliente respondeu." },
      { chave: "ainda-nao", tipo: "gaveta", comando: "tentar_depois", rotulo: "Ainda não" },
    ] };
  // com_corretor, conversando, visitou: what the broker said
  return { ...base, titulo: `O que ${nomeDe(c)} disse?`, respostas: [
    // "Quer fazer proposta": cash, or credit already approved, goes straight to the proposal; otherwise a dialog asks how the person pays.
    ...(c.situacao === "visitou" ? propostasDaVisita(c) : []),
    { chave: "visita", tipo: "gaveta", comando: "marcar_visita", rotulo: "Visita marcada" },
    { chave: "conversa", tipo: "gaveta", comando: "continuar_conversa", rotulo: "Continua conversando" },
    { chave: "sem-resposta", tipo: "direto", comando: "marcar_sem_resposta", rotulo: "Não responde", aviso: "Anotado: o cliente não responde." },
    { chave: "sem-interesse", tipo: "gaveta", comando: "encerrar", inicial: "sem_interesse", rotulo: "Sem interesse" },
  ] };
}

/**
 * After a visit that happened: "Fazer proposta" belongs to the PROPERTY that was visited (one button each, the first is the main one). A visit with no
 * property recorded offers one button and the form asks which property. Credit still comes first for a financed deal (the question opens, and
 * carries the single visited property on to the form).
 */
function propostasDaVisita(c: CasoLead): Resposta[] {
  const visitados = c.visitados ?? [];
  if (!(c.credito?.aprovado || c.forma_pagamento === "a_vista"))
    return [{ chave: "quer-proposta", tipo: "gaveta", comando: "pedir_credito", rotulo: "Quer fazer proposta", principal: true }];
  if (!visitados.length) return [{ chave: "proposta", tipo: "proposta", imovel: "perguntar", rotulo: "Fazer a proposta", principal: true }];
  return visitados.map((i, k) => ({ chave: `proposta-${i.codigo}`, tipo: "proposta" as const, imovel: i, rotulo: visitados.length > 1 ? `Fazer proposta: ${i.titulo}` : "Fazer a proposta", principal: k === 0 }));
}

/** The answers of the question, minus what this person may not do (and none at all while the module is off). */
export function respostasPermitidas(c: CasoLead, p: Pergunta, ativo: boolean): Resposta[] {
  if (!ativo) return [];
  const acoes: Acao[] = c.acoes;
  const pode = (cmd: string) => acoes.some((a) => a.comando === cmd);
  // "Já tenho notícia" is only worth showing to someone who could answer the question it opens.
  const podeAbrir = () => respostasPermitidas(c, perguntaDe(c, true), ativo).length > 0;
  return p.respostas.filter((r) => (r.tipo === "proposta" ? pode("registrar_proposta") : r.comando === "noticia" ? podeAbrir() : pode(r.comando)));
}

export function ProximoPasso({ caso, ativo, rodar, aoAbrir, aoProposta, aoFeito, falhaAqui }: {
  caso: CasoLead;
  /** The module is switched on for the organisation (off: the lead can be read, not changed). */
  ativo: boolean;
  rodar: Rodar;
  aoAbrir: (comando: string, inicial?: string) => void;
  aoProposta: (forma?: FormaPagamento, imovel?: ImovelDaProposta) => void;
  aoFeito: (mensagem: string) => void;
  /** No drawer is open, so a refusal is written here, under the answers. */
  falhaAqui: boolean;
}) {
  const [forcar, setForcar] = useState(false);
  const pergunta = perguntaDe(caso, forcar);
  const respostas = respostasPermitidas(caso, pergunta, ativo);
  const aberto = caso.situacao !== "proposta" && caso.situacao !== "encerrado";
  const encerrado = caso.situacao === "encerrado";
  const motivo = caso.encerramento?.motivo ?? caso.encerramento?.motivo_texto ?? null;

  function enviar(r: Resposta) {
    if (r.tipo === "proposta") return aoProposta(undefined, r.imovel);
    if (r.tipo === "gaveta") {
      if (r.comando === "noticia") return setForcar(true);
      return aoAbrir(r.comando, r.inicial);
    }
    rodar.run(r.comando, r.payload ?? {}, { onSuccess: () => { setForcar(false); aoFeito(r.aviso); } });
  }

  return (
    <NextStepCard id="prox-h" tint={caso.situacao === "proposta" ? "#16874b" : "hsl(var(--primary))"} eyebrow={pergunta.eyebrow} title={pergunta.titulo}>
      <div className="ws-person flex-wrap">
        <PilulaSituacao situacao={caso.situacao} rotulo={caso.rotulo} />
        {caso.corretor ? <><Av id={caso.corretor.id} nome={caso.corretor.nome} /><b>Com {caso.corretor.nome}</b></> : null}
        {aberto && (caso.volta_em || caso.atrasado_dias) ? <span className="whitespace-nowrap text-[15px]"><PrazoLead voltaEm={caso.volta_em} atrasadoDias={caso.atrasado_dias} /></span> : null}
      </div>
      {aberto && caso.passo_livre ? <p className="mt-3.5" data-testid="passo-livre"><strong className="font-semibold">Próximo passo:</strong> <span className="[overflow-wrap:anywhere]">{caso.passo_livre}</span></p> : null}
      {encerrado && motivo ?<p className="mt-3.5"><strong className="font-semibold">Motivo:</strong> {motivo}</p> : null}
      {caso.processos.length ? <PropostasDoLead processos={caso.processos} /> : null}
      {!ativo ? <Meta className="mt-3.5">O módulo Leads ainda não está ligado nesta organização. Por enquanto, só dá para olhar.</Meta> : null}
      {ativo && !respostas.length && aberto && caso.tarefa !== null ? <Meta className="mt-3.5">Esta etapa é de outra pessoa da equipe.</Meta> : null}
      {respostas.length ? (
        <div className="mt-5 flex flex-wrap items-start gap-x-2.5 gap-y-2.5 max-[600px]:flex-col max-[600px]:items-stretch">
          {respostas.map((r) => (
            <Btn key={r.chave} type="button" variant={r.principal ? "primary" : "outline"} busy={rodar.isPending && r.tipo === "direto"} disabled={rodar.isPending} onClick={() => enviar(r)} className={cx("max-[600px]:w-full")}>
              {r.rotulo}
            </Btn>
          ))}
        </div>
      ) : null}
      {falhaAqui && rodar.falha ? <div className="mt-4"><Alerta>{rodar.falha.mensagem}</Alerta></div> : null}
      {caso.visita_em && caso.situacao === "visita_marcada" ? <p className="mt-3.5 text-base">Visita marcada para {fData(caso.visita_em)}.</p> : null}
    </NextStepCard>
  );
}
