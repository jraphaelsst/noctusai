import { useState } from "react";
import { Link } from "react-router-dom";
import { useMeAtiva } from "../dados/useMe";
import type { MeAtiva } from "../dados/tipos";
import { geral } from "../textos/pendentes";

function iniciaisDe(nome: string): string {
  const partes = nome.trim().split(/\s+/).filter(Boolean);
  return [partes[0], partes.length > 1 ? partes[partes.length - 1] : undefined].map((p) => p?.[0] ?? "").join("").toUpperCase();
}

/** Her photo in a circle, or her initials. The photo's address is signed and short-lived: when it lapses the initials take over. */
export function Avatar({ me, alt = "", grande = false }: { me: MeAtiva; alt?: string; grande?: boolean }) {
  const [quebrada, setQuebrada] = useState<string | null>(null);
  const classe = grande ? "avatar avatar--grande" : "avatar";
  const lado = grande ? 96 : 44;
  return me.photo_url && quebrada !== me.photo_url ? (
    <img src={me.photo_url} alt={alt} width={lado} height={lado} className={classe} onError={() => setQuebrada(me.photo_url)} />
  ) : (
    <span className={classe} aria-hidden="true">{iniciaisDe(me.name)}</span>
  );
}

/** In the header, beside "Sair". */
export function AvatarDoTopo() {
  const me = useMeAtiva();
  return me ? <Link to="/perfil" className="topo__avatar" aria-label={geral.abrirPerfil}><Avatar me={me} /></Link> : null;
}
