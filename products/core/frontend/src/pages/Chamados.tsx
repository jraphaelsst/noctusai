import { api } from '../lib/api';
import { useAuth } from '../lib/auth-context';
import { MeusChamadosPage } from '@noctusai/lib';
import { useIsOrgAdmin } from '@noctusai/lib/design-system';

// "Meus chamados" -- the canonical seed Suporte organ (member list/detail, open-ticket form, org-admin read-only tab).
// The org-admin tab is UX only: `escopo=org` is refused (403) by the server for anyone who is not an admin of the org.
export default function Chamados() {
  const { user } = useAuth();
  const isOrgAdmin = useIsOrgAdmin();
  return <MeusChamadosPage api={api} userId={user?.id ?? null} isOrgAdmin={isOrgAdmin} />;
}
