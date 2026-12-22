/**
 * Stand-in for `/api/portal` + Supabase Auth at the NETWORK edge, stateful, shaped by CONTRACT.md §5 and §11.
 * Strict like the real one: unknown fields 422, wrong state 409, wrong id 404. Never imported by the app.
 */
import type { Pedido, Registro, Sessao } from "../dados/tipos.ts";

export const SUPABASE = "https://exemplo.supabase.co";
export const TOKEN_CONVITE = "convite-valido-0123456789abcdefghijklmnopqrs";
export const EMAIL = "ana@example.com";

const DIA = 86_400_000;
const as = (dias: number, h: number, m = 0) => {
  const d = new Date(Date.now() + dias * DIA);
  const data = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo" }).format(d);
  return `${data}T${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:00-03:00`;
};

const b64 = (o: object) => btoa(JSON.stringify(o)).replace(/=+$/, "").replace(/\+/g, "-").replace(/\//g, "_");
export function sessaoAuth(segundos = 3600, metodo = "password") {
  const exp = Math.floor(Date.now() / 1000) + segundos;
  return {
    access_token: `${b64({ alg: "HS256" })}.${b64({ sub: "u1", exp, session_id: "s1", amr: [{ method: metodo, timestamp: exp - segundos }] })}.x`,
    refresh_token: "r1",
    token_type: "bearer",
    expires_in: segundos,
    expires_at: exp,
    user: { id: "u1", email: EMAIL, aud: "authenticated", app_metadata: {}, user_metadata: {}, created_at: as(-1, 10) },
  };
}

export const registro = (campos: Partial<Registro> = {}): Registro => ({
  id: "e1", status: "concluida", session_id: "s-passada", happened: "Minha mãe ligou.", mind: null, emotions: ["culpa"], did: null,
  question_id: "p3", question_text: "Existe alguma coisa que você faz por costume, mas que hoje talvez já não combine tanto com quem você é?",
  answer: "Dizer que está tudo bem.", awakened_ids: ["d2"], extra: null, bring: "sim",
  created_at: as(-3, 20), updated_at: as(-3, 20), concluded_at: as(-3, 20, 15), edited_at: null, pending: null, ...campos,
});

export const sessao = (campos: Partial<Sessao> = {}): Sessao => ({
  id: "s-proxima", starts_at: as(4, 14, 30), duration_min: 50, status: "agendada", status_label: "Agendada", open_request_id: null, entries_count: 0, ...campos,
});

export const pedido = (campos: Partial<Pedido> = {}): Pedido => ({
  id: "r-1", session_id: "s-proxima", session_starts_at: as(4, 14, 30), status: "aguardando_clinica", requested_starts_at: as(6, 10),
  preference_text: null, proposed_starts_at: null, reply_text: null, created_at: as(0, 9), updated_at: as(0, 9), ...campos,
});

const CAMPOS_REGISTRO = ["happened", "mind", "emotions", "did", "question_id", "answer", "awakened_ids", "extra", "bring"];
const CAMPOS_ME = ["name", "phone", "birth_date"];

export interface Chamada { metodo: string; caminho: string; corpo: unknown }
type Resposta = { status: number; corpo?: unknown };
const ok = (data: unknown, status = 200): Resposta => ({ status, corpo: { data } });
const erro = (status: number, code: string, extra: object = {}): Resposta => ({ status, corpo: { error: { code, message: `servidor: ${code}`, details: extra } } });

export function criarServidorFalso() {
  const estado = {
    me: { status: "ativa", name: "Ana Souza", email: EMAIL, phone: "+5511912345678", birth_date: "1990-05-10", photo_url: null, consent_pending: false, closure_requested_at: null, clinic_name: "Nós no Limiar" } as Record<string, unknown>,
    vinculo: true,
    suspensa: false,
    encerramento: false,
    termo: { version: "1", title: "Como o Entre Sessões cuida do que você escreve", body_md: "## Quem lê\n\nA Mônica lê os registros que você salva.\n\n- Rascunhos são só seus.", accepted_at: null as string | null },
    sessoes: { next: sessao() as Sessao | null, past: [sessao({ id: "s-passada", starts_at: as(-3, 14, 30), status: "realizada", status_label: "Realizada", entries_count: 1 })] },
    horarios: [{ starts_at: as(6, 10), duration_min: 50 }, { starts_at: as(6, 16, 30), duration_min: 50 }, { starts_at: as(8, 9), duration_min: 50 }],
    pedidos: [] as Pedido[],
    registros: [registro()] as Registro[],
    financeiro: { paid_cents: 40000, open_cents: 20000, overdue_cents: 20000, entries: [
      { session_starts_at: as(-3, 14, 30), amount_cents: 20000, settled_cents: 0, due_date: as(-1, 0).slice(0, 10), status: "open", overdue: true },
      { session_starts_at: as(-10, 14, 30), amount_cents: 20000, settled_cents: 20000, due_date: null, status: "settled", overdue: false },
    ] },
    google: false,
    /** The password stored on her address. A different one than she types = somebody registered first. */
    senha: "senha-correta",
    /** How the session in use was opened; a claim needs `password` or `oauth` (contract §14). */
    metodo: "password",
    /** What the next e-mail link / Google round trip opens. */
    metodoDoLink: "email/signup",
    /** Next answer for `"POST /invites/claim"` and the like, once per entry. `"rede"` drops the connection. */
    proximas: {} as Record<string, Array<Resposta | "rede">>,
    chamadas: [] as Chamada[],
  };
  let n = 0;

  function portal(metodo: string, caminho: string, corpo: Record<string, unknown>, busca: URLSearchParams): Resposta {
    const [, recurso, id, acao] = caminho.split("/");
    if (caminho === "/logout") return { status: 204 };
    if (caminho === "/invites/inspect") return corpo.token === TOKEN_CONVITE ? ok({ status: "valido" }) : erro(404, "CONVITE_INVALIDO");
    if (caminho === "/invites/claim") {
      if (corpo.token !== TOKEN_CONVITE) return erro(404, "CONVITE_INVALIDO");
      if (!["password", "oauth"].includes(estado.metodo)) return erro(409, "ENTRE_COM_SENHA");
      estado.vinculo = true;
      estado.me = { ...estado.me, status: "aguardando_confirmacao" };
      return ok({ status: "aguardando_confirmacao" });
    }
    if (estado.suspensa) return erro(403, "CONTA_SUSPENSA");
    if (!estado.vinculo) return erro(403, "SEM_VINCULO");
    if (estado.me.status === "aguardando_confirmacao") return caminho === "/me" ? ok({ status: "aguardando_confirmacao" }) : erro(403, "AGUARDANDO_CONFIRMACAO");
    if (caminho === "/consent") {
      if (metodo === "GET") return ok(estado.termo);
      if (corpo.version !== estado.termo.version) return erro(409, "TERMO_DESATUALIZADO");
      estado.termo.accepted_at = as(0, 12);
      estado.me.consent_pending = false;
      return ok({ ...estado.me });
    }
    if (caminho === "/me" && metodo === "GET") return ok({ ...estado.me });
    if (estado.me.consent_pending) return erro(403, "TERMO_PENDENTE");
    if (caminho === "/me") {
      if (Object.keys(corpo).some((k) => !CAMPOS_ME.includes(k))) return erro(422, "CAMPO_DESCONHECIDO");
      Object.assign(estado.me, corpo);
      return ok({ ...estado.me });
    }
    if (caminho === "/me/closure-request") {
      estado.encerramento = true;
      estado.me.closure_requested_at = as(0, 9);
      return { status: 204 };
    }
    if (caminho === "/me/photo") {
      estado.me.photo_url = metodo === "PUT" ? `${SUPABASE}/storage/v1/object/sign/fotos/ana.png?token=x` : null;
      return ok({ ...estado.me });
    }
    if (caminho === "/sessions") return ok(estado.sessoes);
    if (caminho === "/finance") return ok(estado.financeiro);
    if (recurso === "reschedule") {
      if (id === "slots") return busca.get("session_id") ? ok(estado.horarios) : erro(422, "FALTA_SESSAO");
      if (!id && metodo === "GET") return ok(estado.pedidos);
      const preferencia = { requested_starts_at: (corpo.starts_at as string) ?? null, preference_text: (corpo.preference_text as string) ?? null };
      if (("starts_at" in corpo) === ("preference_text" in corpo) && acao !== "accept" && acao !== "cancel") return erro(422, "ESCOLHA_UMA");
      if (!id) {
        const novo = pedido({ id: `r-${++n}`, session_id: corpo.session_id as string, ...preferencia });
        estado.pedidos.unshift(novo);
        if (estado.sessoes.next) estado.sessoes.next = { ...estado.sessoes.next, open_request_id: novo.id };
        return ok(novo, 201);
      }
      const p = estado.pedidos.find((x) => x.id === id);
      if (!p) return erro(404, "NAO_ENCONTRADO");
      if (acao !== "cancel" && p.status !== "aguardando_paciente") return erro(409, "ESTADO_INVALIDO");
      Object.assign(p, acao === "accept" ? { status: "confirmada" } : acao === "cancel" ? { status: "cancelada" } : { status: "aguardando_clinica", ...preferencia });
      if (p.status !== "aguardando_clinica" && estado.sessoes.next) estado.sessoes.next = { ...estado.sessoes.next, open_request_id: null };
      return ok({ ...p });
    }
    if (recurso === "diary") {
      if (!acao && metodo !== "GET" && Object.keys(corpo).some((k) => !CAMPOS_REGISTRO.includes(k))) return erro(422, "CAMPO_DESCONHECIDO");
      if (!id && metodo === "GET") return ok(estado.registros);
      if (!id) {
        const novo = { ...registro({ id: `novo-${++n}`, status: "rascunho", session_id: null, happened: null, emotions: [], question_id: null, question_text: null, answer: null, awakened_ids: [], bring: null, concluded_at: null }), ...corpo } as Registro;
        estado.registros.unshift(novo);
        return ok(novo, 201);
      }
      const i = estado.registros.findIndex((r) => r.id === id);
      if (i < 0) return erro(404, "NAO_ENCONTRADO");
      const r = estado.registros[i]!;
      if (acao === "pending") {
        estado.registros[i] = { ...r, pending: null };
      } else if (acao === "conclude" && r.status === "concluida") {
        estado.registros[i] = r.pending ? ({ ...r, ...r.pending, pending: null, edited_at: as(0, 13) } as Registro) : r;
      } else if (acao === "conclude") {
        const faltam = (["happened", "question_id", "bring"] as const).filter((c) => !r[c]);
        if (faltam.length) return erro(422, "ANOTACAO_INCOMPLETA", { fields: faltam });
        estado.registros[i] = { ...r, status: "concluida", concluded_at: as(0, 12) };
      } else if (metodo === "PATCH") {
        if (r.status === "concluida") {
          const campos = Object.fromEntries(CAMPOS_REGISTRO.map((c) => [c, r[c as keyof Registro]]));
          estado.registros[i] = { ...r, pending: { ...campos, ...r.pending, ...corpo } } as Registro;
        } else estado.registros[i] = { ...r, ...corpo } as Registro;
      } else if (metodo === "DELETE") {
        estado.registros.splice(i, 1);
        return { status: 204 };
      }
      return ok(estado.registros[i]);
    }
    return erro(404, "NAO_ENCONTRADO");
  }

  function acesso(metodo: string, caminho: string, corpo: Record<string, unknown>): Resposta {
    if (caminho === "/settings") return { status: 200, corpo: { external: { google: estado.google } } };
    if (caminho === "/token") {
      if (corpo.auth_code) estado.metodo = estado.metodoDoLink;
      else if (corpo.password && corpo.password !== estado.senha) return { status: 400, corpo: { code: 400, error_code: "invalid_credentials", msg: "Invalid login credentials" } };
      else if (corpo.password) estado.metodo = "password";
      return { status: 200, corpo: sessaoAuth(3600, estado.metodo) };
    }
    if (caminho === "/signup") return { status: 200, corpo: { id: "u1", email: corpo.email, aud: "authenticated", app_metadata: {}, user_metadata: {}, identities: [], created_at: as(0, 9) } };
    if (caminho === "/user" && corpo.password) estado.senha = corpo.password as string;
    if (caminho === "/user") return { status: 200, corpo: sessaoAuth().user };
    if (caminho === "/logout") return { status: 204 };
    return { status: 200, corpo: {} };
  }

  function responder(metodo: string, endereco: string, corpo: unknown): Resposta | "rede" {
    const url = new URL(endereco);
    const doPortal = url.pathname.startsWith("/api/portal");
    const caminho = url.pathname.replace(doPortal ? "/api/portal" : "/auth/v1", "");
    estado.chamadas.push({ metodo, caminho: doPortal ? caminho : `auth:${caminho}`, corpo });
    const programada = estado.proximas[`${metodo} ${doPortal ? "" : "auth:"}${caminho}`]?.shift();
    if (programada) return programada;
    const objeto = corpo && typeof corpo === "object" ? (corpo as Record<string, unknown>) : {};
    return doPortal ? portal(metodo, caminho, objeto, url.searchParams) : acesso(metodo, caminho, objeto);
  }

  return {
    estado,
    responder,
    erro,
    chamadas: (filtro: string) => estado.chamadas.filter((c) => `${c.metodo} ${c.caminho}` === filtro),
  };
}
export type ServidorFalso = ReturnType<typeof criarServidorFalso>;
