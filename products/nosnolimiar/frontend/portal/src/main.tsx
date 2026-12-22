import { createRoot } from "react-dom/client";
import { capturarConvite, capturarRetorno } from "./infra/enderecoInicial";
import { criarApi } from "./infra/api";
import { criarConsultas } from "./infra/consultas";
import { SESSAO_PERDIDA } from "./infra/saida";
import { criarSupabase } from "./infra/supabase";
import type { Config, Dependencias } from "./infra/dependencias";
import { geral } from "./textos/pendentes";
import { App, criarRotas, TelaDeErro } from "./App";
import "./estilo.css";

// First of all: the invite token and the sign-in code leave the address bar before any other code reads it.
capturarConvite();
const retorno = capturarRetorno();
// A second invite link opened in the same tab changes only the fragment.
window.addEventListener("hashchange", () => {
  if (capturarConvite()) window.location.reload();
});

const MINUTOS_PADRAO = 15;
const minutos = Number(import.meta.env.VITE_PORTAL_IDLE_MINUTES);
const config: Config = {
  supabaseUrl: import.meta.env.VITE_SUPABASE_URL ?? "",
  supabaseChave: import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY ?? "",
  google: import.meta.env.VITE_PORTAL_GOOGLE === "1",
  minutosSemUso: minutos > 0 ? minutos : MINUTOS_PADRAO,
};

const raiz = createRoot(document.getElementById("root")!);
if (!config.supabaseUrl || !config.supabaseChave) {
  console.error("[config] faltam VITE_SUPABASE_URL ou VITE_SUPABASE_PUBLISHABLE_KEY no build");
  raiz.render(<TelaDeErro titulo={geral.semConfiguracao} botao={false} />);
} else {
  const supabase = criarSupabase(config.supabaseUrl, config.supabaseChave);
  const navegador = {
    substituir: (url: string) => window.location.replace(url),
    ir: (url: string) => window.location.assign(url),
  };
  const api = criarApi(supabase, () => window.dispatchEvent(new Event(SESSAO_PERDIDA)));
  const dependencias: Dependencias = { config, supabase, api, navegador, retorno };
  raiz.render(<App dependencias={dependencias} consultas={criarConsultas()} rotas={criarRotas()} />);
}
