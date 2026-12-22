/** pt-BR dates in the clinic's time zone, whatever the phone says. A missing value never becomes a made-up one. */
const FUSO = "America/Sao_Paulo";
const comFuso = (opcoes: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat("pt-BR", { timeZone: FUSO, ...opcoes });

const DIA_LONGO = comFuso({ weekday: "long", day: "numeric", month: "long" });
const DIA_CURTO = comFuso({ day: "2-digit", month: "2-digit", year: "numeric" });
const HORA = comFuso({ hour: "2-digit", minute: "2-digit", hourCycle: "h23" });

export const diaLongo = (iso: string) => DIA_LONGO.format(new Date(iso));
export const diaCurto = (iso: string) => DIA_CURTO.format(new Date(iso));
/** `14:00` → `14h`, `14:30` → `14h30`. */
export function hora(iso: string): string {
  const [h, m] = HORA.format(new Date(iso)).split(":");
  return m === "00" ? `${Number(h)}h` : `${Number(h)}h${m}`;
}
export const diaEHora = (iso: string) => `${diaLongo(iso)}, às ${hora(iso)}`;
/** A calendar date (`2027-01-05`) has no time zone: read it as written. */
export function dataSimples(data: string): string {
  const [ano, mes, dia] = data.slice(0, 10).split("-");
  return `${dia}/${mes}/${ano}`;
}
export const maiuscula = (texto: string) => texto.charAt(0).toUpperCase() + texto.slice(1);
export const primeiroNome = (nome: string) => nome.trim().split(/\s+/)[0] ?? "";
