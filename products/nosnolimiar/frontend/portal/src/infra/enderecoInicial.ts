/**
 * What the address bar carried when the page opened. Read and ERASED before anything else runs (`main.tsx`), so an
 * invite token or a sign-in code never stays in the address, the history or a shared link.
 *
 * The invite token lives in `sessionStorage` only (contract §11 S9): it survives the full-page trip to Google and back
 * in the same tab, and dies with the tab. It is never sent in a redirect address.
 */
const CHAVE_CONVITE = "es.convite";
const CHAVE_CONTINUAR = "es.convite.continuar";
const CHAVE_EMAIL = "es.convite.email";
const CHAVE_RECUPERANDO = "es.recuperando";
const FORMATO_TOKEN = /^[A-Za-z0-9._~-]{16,512}$/;

export interface Retorno {
  /** Authorization code of a Google / e-mail link round trip (PKCE). */
  codigo: string | null;
  /** The auth server's error code when the round trip failed. */
  erro: string | null;
}

function parametrosDoFragmento(hash: string): URLSearchParams {
  return new URLSearchParams(hash.startsWith("#") ? hash.slice(1) : hash);
}

export function tokenDoFragmento(hash: string): string | null {
  const bruto = hash.startsWith("#") ? hash.slice(1) : hash;
  return FORMATO_TOKEN.test(bruto) ? bruto : null;
}

/** Moves the token from `/convite#<token>` to this tab's storage and cleans the address. */
export function capturarConvite(janela: Window = window): boolean {
  if (janela.location.pathname.replace(/\/$/, "") !== "/convite") return false;
  const token = tokenDoFragmento(janela.location.hash);
  if (!token) return false;
  janela.sessionStorage.setItem(CHAVE_CONVITE, token);
  janela.sessionStorage.removeItem(CHAVE_CONTINUAR);
  janela.sessionStorage.removeItem(CHAVE_EMAIL);
  janela.history.replaceState(janela.history.state, "", janela.location.pathname);
  return true;
}

export function capturarRetorno(janela: Window = window): Retorno {
  const busca = new URLSearchParams(janela.location.search);
  const fragmento = parametrosDoFragmento(janela.location.hash);
  const codigo = busca.get("code");
  const erro =
    busca.get("error_code") ?? fragmento.get("error_code") ?? busca.get("error") ?? fragmento.get("error");
  if (codigo || erro) janela.history.replaceState(janela.history.state, "", janela.location.pathname);
  return { codigo, erro };
}

export const convite = {
  ler: () => sessionStorage.getItem(CHAVE_CONVITE),
  esquecer() {
    sessionStorage.removeItem(CHAVE_CONVITE);
    sessionStorage.removeItem(CHAVE_CONTINUAR);
    sessionStorage.removeItem(CHAVE_EMAIL);
  },
  /** The address waiting for confirmation: a reload comes back to the same step, with the e-mail filled in. */
  email: () => sessionStorage.getItem(CHAVE_EMAIL),
  esperarEmail: (email: string | null) => (email ? sessionStorage.setItem(CHAVE_EMAIL, email) : sessionStorage.removeItem(CHAVE_EMAIL)),
  /** She started signing in from the invite page: on the way back, claim without asking again. */
  marcarContinuar: () => sessionStorage.setItem(CHAVE_CONTINUAR, "1"),
  deveContinuar: () => sessionStorage.getItem(CHAVE_CONTINUAR) === "1",
};

/** She opened a recovery link in this tab and has not saved the new password yet. Survives a reload. */
export const recuperacao = {
  comecar: () => sessionStorage.setItem(CHAVE_RECUPERANDO, "1"),
  emCurso: () => sessionStorage.getItem(CHAVE_RECUPERANDO) === "1",
  terminar: () => sessionStorage.removeItem(CHAVE_RECUPERANDO),
};
