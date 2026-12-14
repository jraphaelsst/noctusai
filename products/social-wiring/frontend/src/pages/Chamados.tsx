import { api, useAuthStore } from "@noctusai/seed/infra";
import { MeusChamadosPage } from "@noctusai/lib";

// "Meus chamados" -- the canonical seed Suporte organ (member list/detail, open-ticket form, org-admin read-only tab).
// → seed/lib/frontend/src/components/suporte/MeusChamadosPage.tsx
export default function Chamados() {
  return <MeusChamadosPage api={api} user={useAuthStore((s) => s.user)} />;
}
