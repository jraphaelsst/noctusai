/**
 * Egress policy for an agent's reply (Bia v0, S3) — the browser half of
 * `projects/bia-v0/CONTRACT.md` §11.1. The server already filters what it
 * stores and emits; this is the SECOND layer the contract asks for, applied
 * to whatever is about to be rendered:
 *
 *   1. markdown images never render (only the alt text survives);
 *   2. embedded HTML is removed;
 *   3. a link survives only when it is an internal route or its host is on the
 *      allow-list (exact host, no wildcard subdomains); every other URL
 *      disappears and the text says `[link removido]`.
 *
 * Pure string -> string, so it is testable without React and cheap to run on
 * every streamed render.
 */

export interface EgressPolicy {
  /** Exact hostnames whose links may stay (e.g. the agency's public site). */
  allowedLinkHosts?: readonly string[];
}

export interface SanitizeOptions {
  /** The reply is still streaming: hold back a tail that may become an image/link. */
  emAndamento?: boolean;
}

export const LINK_REMOVIDO = '[link removido]';

/** Internal route ("/processos/…") or an allow-listed host. Nothing else. */
export function linkPermitido(href: string, politica: EgressPolicy | undefined): boolean {
  const alvo = href.trim();
  if (alvo.startsWith('/') && !alvo.startsWith('//')) return true;
  let url: URL;
  try {
    url = new URL(alvo);
  } catch {
    return false;
  }
  if (url.protocol !== 'https:' && url.protocol !== 'http:') return false;
  const hosts = politica?.allowedLinkHosts ?? [];
  return hosts.some((h) => h.toLowerCase() === url.hostname.toLowerCase());
}

// One pass, alternation ordered most-specific first, so a URL inside an image or
// an allowed link is never re-scanned as a bare URL.
const PADRAO = new RegExp(
  [
    String.raw`!\[([^\]]*)\]\([^)]*\)`, //            1: inline image
    String.raw`!\[([^\]]*)\]\[[^\]]*\]`, //           2: reference image
    String.raw`\[([^\]]*)\]\(\s*([^)\s]*)[^)]*\)`, // 3,4: inline link
    String.raw`\[([^\]]*)\]\[[^\]]*\]`, //            5: reference link
    String.raw`<(https?:[^>\s]+)>`, //                 6: autolink
    String.raw`((?:https?:\/\/|www\.)[^\s<>)\]]+)`, // 7: bare URL
  ].join('|'),
  'g',
);

const DEFINICAO_REFERENCIA = /^[ \t]{0,3}\[[^\]]+\]:[ \t]*\S.*$/gm;
const TAG_HTML = /<\/?[a-zA-Z!][^>]*>/g;
// An unterminated `![...`, `![...](...` or `[...](...` at the very end.
const CAUDA_PENDENTE = /!?\[[^\]]*(?:\]\([^)]*)?$/;

export function sanitizarSaida(
  texto: string,
  politica: EgressPolicy | undefined,
  opcoes: SanitizeOptions = {},
): string {
  let t = texto;
  if (opcoes.emAndamento) t = t.replace(CAUDA_PENDENTE, '');

  t = t.replace(DEFINICAO_REFERENCIA, '');
  t = t.replace(
    PADRAO,
    (
      match: string,
      altImg: string | undefined,
      altRef: string | undefined,
      textoLink: string | undefined,
      hrefLink: string | undefined,
      textoRef: string | undefined,
      auto: string | undefined,
      solto: string | undefined,
    ) => {
      if (altImg !== undefined) return altImg;
      if (altRef !== undefined) return altRef;
      if (textoLink !== undefined) {
        return linkPermitido(hrefLink ?? '', politica) ? match : `${textoLink} ${LINK_REMOVIDO}`;
      }
      if (textoRef !== undefined) return textoRef;
      if (auto !== undefined) return linkPermitido(auto, politica) ? match : LINK_REMOVIDO;
      if (solto !== undefined) {
        const href = solto.startsWith('www.') ? `https://${solto}` : solto;
        return linkPermitido(href, politica) ? match : LINK_REMOVIDO;
      }
      return match;
    },
  );
  // HTML last: drop real tags, keep an allowed `<https://…>` autolink.
  t = t.replace(TAG_HTML, (m) => (/^<https?:/i.test(m) ? m : ''));
  return t;
}
