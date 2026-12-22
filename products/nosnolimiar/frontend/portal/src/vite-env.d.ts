/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_SUPABASE_URL?: string;
  readonly VITE_SUPABASE_PUBLISHABLE_KEY?: string;
  /** "1" shows the Google button (still hidden when the auth server reports the provider off). */
  readonly VITE_PORTAL_GOOGLE?: string;
  /** Minutes without use before the site signs out. Default 15. */
  readonly VITE_PORTAL_IDLE_MINUTES?: string;
}
