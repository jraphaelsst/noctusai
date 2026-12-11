/**
 * NoctusAI Core -- API Client (powered by shared factory)
 */
import {
  createApiClient,
  isTransientHttpStatus,
  refreshWithBackoff,
  type RefreshAttempt,
} from '@noctusai/lib/api';
import type { MfaVerifyResult } from '@noctusai/lib';
import { adoptRotatedPair, endSessionLocally } from '@noctusai/lib/auth';

// core's API is SAME-ORIGIN (single-container house model serves FE + API on
// one host). Default to window.location.origin so core is deploy-host-agnostic
// — no baked URL needed for its own backend. VITE_CORE_API_URL stays as an
// explicit override for the rare split-origin core. (The cross-product "reach
// core" URL is VITE_CORE_URL, used by OTHER products' SSO/nav — not this.)
const API_URL =
  import.meta.env.VITE_CORE_API_URL ||
  (typeof window !== 'undefined' ? window.location.origin : 'http://localhost:8000');

/** Base URL + bearer for callers that need a raw `fetch` (SSE streaming: the help-chat bubble) -- the same two the `api` client uses. */
export const coreApiBaseUrl = (): string => API_URL;
export const coreAuthToken = async (): Promise<string | null> => getToken();

function getToken(): string | null {
  return localStorage.getItem('noctus_token');
}

// Re-entrancy guard: a burst of concurrent 401s on one dead session must
// collapse to ONE redirect, not one per in-flight request (mirrors the
// seed's own `handleDeadSession` in `seed/framework/frontend/src/infra.tsx`).
let _handlingDeadSession = false;

/**
 * ONE refresh attempt via core's stored refresh token, classified. Raw `fetch`
 * (not the `api`/`client` object being constructed below) — routing this
 * through the client would re-enter `onTokenExpired` if the refresh call
 * itself 401s.
 *
 * Only an ANSWERED 4xx from `/api/auth/refresh` (core answers 401 only when
 * Supabase refused the refresh token) means the session is dead. A network
 * error, a 5xx, a Cloudflare 52x (the tunnel restarts on every deploy) or a
 * 429 is transient — `refreshWithBackoff` retries it and, if it persists,
 * throws `TransientAuthError`, which the api client treats as "keep the
 * session". Treating both as "dead" logged the owner out after prod deploys
 * (2026-10-03).
 */
async function refreshAttempt(): Promise<RefreshAttempt> {
  const startedWith = getRefreshToken();
  if (!startedWith) return { kind: 'dead' };
  // ONE refresher per chain across every core tab (2026-10-23 prod: core tabs
  // refreshing the same chain independently presented superseded tokens ->
  // GoTrue `refresh_token_already_used` -> the chain revoked). The Web Lock
  // serialises tabs; inside it the CURRENT stored token is the only one sent.
  const locks = typeof navigator !== 'undefined' ? navigator.locks : undefined;
  return locks?.request
    ? locks.request(CORE_REFRESH_LOCK, () => refreshUnderLock(startedWith))
    : refreshUnderLock(startedWith);
}

const CORE_REFRESH_LOCK = 'noctus-core-session-refresh';

async function refreshUnderLock(startedWith: string): Promise<RefreshAttempt> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return { kind: 'dead' };
  const stored = getToken();
  if (refreshToken !== startedWith && stored) {
    // Another tab rotated the chain while we waited: adopt its pair, never
    // present a second refresh of a token that is already spent.
    return { kind: 'token', token: stored };
  }
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  } catch (err) {
    return { kind: 'transient', reason: err instanceof Error ? err.message : 'network error' };
  }
  if (isTransientHttpStatus(response.status)) {
    return { kind: 'transient', reason: `HTTP ${response.status}` };
  }
  if (!response.ok) {
    // Refused (`refresh_token_not_found` / already used / reuse detection). If the
    // shared slot meanwhile holds a DIFFERENT pair, another core tab rotated the
    // chain outside this lock (e.g. a tab still running a pre-lock bundle): the
    // session is alive -- adopt it. Only a refusal of the token the slot still
    // holds is a death, and a death is LOCAL: no server /logout (2026-10-24).
    const adopted = adoptRotatedPair(refreshToken, { accessToken: getToken(), refreshToken: getRefreshToken() });
    return adopted ? { kind: 'token', token: adopted } : { kind: 'dead' };
  }
  const data = await response.json().catch(() => null);
  if (!data?.access_token) {
    // A 2xx without a token is not an authoritative refusal (e.g. an edge
    // serving an HTML page) — do not log out on it.
    return { kind: 'transient', reason: 'refresh answered without a token' };
  }
  setToken(data.access_token);
  if (data.refresh_token) setRefreshToken(data.refresh_token);
  return { kind: 'token', token: data.access_token };
}

/**
 * The ONE core session refresh (activity timer, "Continuar" on the inactivity
 * warning, and the api client's 401 path all go through it). Rejects unless a
 * fresh access token is now stored.
 */
export async function refreshCoreSession(): Promise<void> {
  const attempt = await refreshAttempt();
  if (attempt.kind !== 'token') {
    throw new Error(attempt.kind === 'transient' ? `refresh unavailable: ${attempt.reason}` : 'refresh refused');
  }
}

/** `onTokenExpired`: token | null (refused → dead) | throws (unanswered → keep). */
function refreshAccessToken(): Promise<string | null> {
  return refreshWithBackoff(refreshAttempt);
}

/**
 * Dead session: the server rejected auth and refresh couldn't recover it.
 * Clear stored tokens + bounce to `/login` instead of stranding the user on
 * a shell where every subsequent call 401s. Never redirects while already
 * on `/login` (no loop); re-entrancy-guarded so concurrent 401s collapse to
 * one redirect. Guard resets after a few seconds so a LATER genuine dead
 * session (re-login → expiry again) can still redirect.
 */
function handleDeadSession(): void {
  if (_handlingDeadSession) return;
  if (typeof window === 'undefined' || window.location.pathname.startsWith('/login')) return;
  _handlingDeadSession = true;
  // An ending the user did not ask for: local only, never the server /logout.
  endSessionLocally({ clearLocal: clearToken, redirectTo: '/login' });
  window.setTimeout(() => { _handlingDeadSession = false; }, 3000);
}

/**
 * Step-up (`403 mfa_required` -> `MfaChallengeDialog` -> `/api/auth/mfa/verify`)
 * returns aal2 tokens for a Bearer SPA; swap them in BEFORE the api client
 * retries the blocked request (platform-admin-mfa M4 `onMfaVerified` seam).
 */
export function storeMfaTokens(result: MfaVerifyResult): void {
  if (result.access_token) setToken(result.access_token);
  if (result.refresh_token) setRefreshToken(result.refresh_token);
}

const client = createApiClient({
  getBaseUrl: () => API_URL,
  getAuthToken: async () => getToken(),
  onTokenExpired: refreshAccessToken,
  onUnauthenticated: handleDeadSession,
  onMfaVerified: storeMfaTokens,
});

export const api = client;

/**
 * Transport for the LOGIN challenge: sends the pending aal1 token (which is NOT
 * stored yet) as Bearer to the seed `/api/auth/mfa/*` router. No refresh /
 * dead-session handlers and no step-up interceptor hooks: a 401 or 403 here is
 * a plain error for the dialog to show, never a redirect.
 */
export function createLoginMfaTransport(pendingAccessToken: string) {
  return createApiClient({
    getBaseUrl: () => API_URL,
    getAuthToken: async () => pendingAccessToken,
  });
}

export function setToken(token: string) {
  localStorage.setItem('noctus_token', token);
}

export function setRefreshToken(token: string) {
  localStorage.setItem('noctus_refresh_token', token);
}

export function getRefreshToken(): string | null {
  return localStorage.getItem('noctus_refresh_token');
}

export function clearToken() {
  localStorage.removeItem('noctus_token');
  localStorage.removeItem('noctus_refresh_token');
}

export function isAuthenticated(): boolean {
  return !!getToken();
}
