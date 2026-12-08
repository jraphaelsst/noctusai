/** What just happened, in a few words, as the dark note at the bottom (the same as a sale's), with "Ver o próximo" when more tasks wait. */
import { useEffect } from "react";

export function Aviso({ texto, aoSumir, proximo }: { texto: string; aoSumir: () => void; proximo?: { aoVer: () => void } | null }) {
  useEffect(() => { const t = setTimeout(aoSumir, proximo ? 12000 : 6000); return () => clearTimeout(t); }, [texto, aoSumir, proximo]);
  return (
    <div role="status" data-testid="aviso" className="ws-fade fixed bottom-6 left-1/2 z-20 flex w-max max-w-[calc(100vw-2rem)] -translate-x-1/2 flex-wrap items-center gap-x-4 rounded-xl bg-[#14233f] px-5 py-[13px] font-semibold text-white shadow-[0_8px_30px_rgb(0_0_0/0.3)]">
      <span>{texto}</span>
      {proximo ? <button type="button" onClick={proximo.aoVer} className="min-h-11 font-semibold text-white underline focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-white/70">Ver o próximo</button> : null}
    </div>
  );
}
