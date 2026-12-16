/**
 * AssinaturaCanvas — the person signs with a finger / mouse / pen on screen; the drawing is handed up as a PNG data
 * URL (what the backend embeds in the termo PDF). Pointer events cover touch, mouse and stylus alike; the canvas is
 * drawn at the device's pixel ratio so a phone signature is not blurry. "Limpar" starts over.
 *
 * No seed organ draws a signature yet (the seed signature module is the remote D4Sign flow) -- this is the first
 * in-app one; a second consumer lifts it to `@noctusai/lib`.
 */
import { useCallback, useEffect, useRef, useState } from "react";

import { WorkButton } from "@noctusai/lib/components";

export function AssinaturaCanvas({ onChange, rotulo = "Assinatura" }: {
  onChange: (pngDataUrl: string | null) => void;
  rotulo?: string;
}) {
  const ref = useRef<HTMLCanvasElement | null>(null);
  const desenhando = useRef(false);
  const ultimo = useRef<{ x: number; y: number } | null>(null);
  const [vazio, setVazio] = useState(true);
  const tracou = useRef(false); // read inside the pointer handlers (the state may lag one render)

  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const dpr = window.devicePixelRatio || 1;
    const { width, height } = c.getBoundingClientRect();
    c.width = Math.max(1, Math.round((width || 480) * dpr));
    c.height = Math.max(1, Math.round((height || 160) * dpr));
    const ctx = c.getContext("2d");
    if (!ctx) return;
    ctx.scale(dpr, dpr);
    ctx.lineWidth = 2.2;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.strokeStyle = "#111827";
  }, []);

  const ponto = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  };

  const inicio = (e: React.PointerEvent<HTMLCanvasElement>) => {
    e.currentTarget.setPointerCapture?.(e.pointerId);
    desenhando.current = true;
    ultimo.current = ponto(e);
  };

  const mover = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!desenhando.current) return;
    const ctx = e.currentTarget.getContext("2d");
    const p = ponto(e);
    if (ctx && ultimo.current) {
      ctx.beginPath();
      ctx.moveTo(ultimo.current.x, ultimo.current.y);
      ctx.lineTo(p.x, p.y);
      ctx.stroke();
    }
    ultimo.current = p;
    if (!tracou.current) {
      tracou.current = true;
      setVazio(false);
    }
  };

  const fim = () => {
    if (!desenhando.current) return;
    desenhando.current = false;
    ultimo.current = null;
    const c = ref.current;
    if (c && tracou.current) onChange(c.toDataURL("image/png"));
  };

  const limpar = useCallback(() => {
    const c = ref.current;
    const ctx = c?.getContext("2d");
    if (c && ctx) ctx.clearRect(0, 0, c.width, c.height);
    tracou.current = false;
    setVazio(true);
    onChange(null);
  }, [onChange]);

  return (
    <div className="grid gap-2">
      <span className="text-base font-semibold" id="assinatura-rotulo">{rotulo}</span>
      <canvas
        ref={ref}
        aria-labelledby="assinatura-rotulo"
        role="img"
        data-testid="assinatura-canvas"
        className="h-40 w-full touch-none rounded-md border border-input bg-white"
        onPointerDown={inicio}
        onPointerMove={mover}
        onPointerUp={fim}
        onPointerLeave={fim}
        onPointerCancel={fim}
      />
      <div className="flex items-center justify-between gap-2">
        <span className="text-sm text-muted-foreground">{vazio ? "Assine dentro do quadro." : "Assinatura feita."}</span>
        <WorkButton type="button" variant="outline" onClick={limpar} disabled={vazio}>Limpar</WorkButton>
      </div>
    </div>
  );
}
