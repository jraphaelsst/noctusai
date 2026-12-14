import { api } from '../../lib/api';
import { TriagemChamadosPage } from '@noctusai/lib/components';

// Platform-admin triage of every org's support tickets (seed Suporte organ; server tier `platform`).
export default function AdminChamados() {
  return <TriagemChamadosPage api={api} equipePath="/api/admin/suporte/chamados" />;
}
