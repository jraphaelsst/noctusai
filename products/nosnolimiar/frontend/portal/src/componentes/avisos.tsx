import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { X } from "lucide-react";
import { geral } from "../textos/pendentes";

const TEMPO_NA_TELA_MS = 7_000;
const Contexto = createContext<(texto: string | null) => void>(() => undefined);

/** Confirmation of something she just did ("Registro salvo."). Refusals are shown in place, never here. `avisar(null)` clears it. */
export function AvisosProvider({ children }: { children: ReactNode }) {
  const [aviso, setAviso] = useState<{ texto: string; n: number } | null>(null);
  const avisar = useCallback((texto: string | null) => setAviso((antes) => (texto === null ? null : { texto, n: (antes?.n ?? 0) + 1 })), []);
  const fechar = useCallback(() => setAviso(null), []);

  useEffect(() => {
    if (!aviso) return;
    const relogio = setTimeout(fechar, TEMPO_NA_TELA_MS);
    return () => clearTimeout(relogio);
  }, [aviso, fechar]);

  const valor = useMemo(() => avisar, [avisar]);
  return (
    <Contexto.Provider value={valor}>
      {children}
      <div className="avisos" role="status" aria-live="polite">
        {aviso && (
          <div key={aviso.n} className="avisos__item">
            <span>{aviso.texto}</span>
            <button type="button" className="botao-icone botao-icone--claro" onClick={fechar} aria-label={geral.fecharAviso}>
              <X aria-hidden="true" />
            </button>
          </div>
        )}
      </div>
    </Contexto.Provider>
  );
}

export const useAvisar = () => useContext(Contexto);
