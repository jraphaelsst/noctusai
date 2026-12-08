/**
 * Step-up on a Bearer SPA (campo de provas, sales journey 14): the approver clicks "Aprovar o contrato", the screen answers 403 mfa_required, the
 * person types the 6 digits, `/api/auth/mfa/verify` returns the aal2 pair -- and the retry went out with the OLD aal1 token (403 again), because the
 * product api client had no `onMfaVerified`: the new pair was never stored in the supabase session `getAuthToken` reads.
 */
import { describe, it, expect, vi } from 'vitest';

import { createSupabaseMfaVerifiedHandler } from './auth';

describe('createSupabaseMfaVerifiedHandler', () => {
  it('stores the aal2 pair in the supabase session so the retry carries it', async () => {
    const setSession = vi.fn().mockResolvedValue({ error: null });
    const handler = createSupabaseMfaVerifiedHandler({ auth: { setSession } } as never);
    await handler({ aal: 'aal2', access_token: 'aal2-access', refresh_token: 'aal2-refresh' });
    expect(setSession).toHaveBeenCalledWith({ access_token: 'aal2-access', refresh_token: 'aal2-refresh' });
  });

  it('does nothing for a cookie-session answer (no tokens in it)', async () => {
    const setSession = vi.fn();
    const handler = createSupabaseMfaVerifiedHandler({ auth: { setSession } } as never);
    await handler({ aal: 'aal2' });
    expect(setSession).not.toHaveBeenCalled();
  });

  it('fails loud when the session cannot take the pair (the retry would 403 again, silently)', async () => {
    const setSession = vi.fn().mockResolvedValue({ error: { message: 'bad refresh token' } });
    const handler = createSupabaseMfaVerifiedHandler({ auth: { setSession } } as never);
    await expect(handler({ aal: 'aal2', access_token: 'a', refresh_token: 'r' })).rejects.toThrow(/bad refresh token/);
  });
});
