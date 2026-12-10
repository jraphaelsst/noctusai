/**
 * Pure pt-BR input masks + validators (no React). One source for CPF / CNPJ / phone / CEP / dd-mm-aaaa so every product
 * formats and checks them the same way. Values cross the wire normalised (digits only; ISO dates; E.164 phones);
 * the masked text is display only.
 */

export function digitsOnly(value: string | null | undefined): string {
  return (value ?? '').replace(/\D/g, '');
}

function apply(pattern: string, digits: string): string {
  let out = '';
  let i = 0;
  for (const ch of pattern) {
    if (i >= digits.length) break;
    if (ch === '#') out += digits[i++];
    else out += ch;
  }
  return out;
}

/** CEP `12345-678`. */
export function maskCep(value: string): string {
  return apply('#####-###', digitsOnly(value).slice(0, 8));
}

/** CPF `123.456.789-09` (<=11 digits) or CNPJ `12.345.678/0001-95` (12..14 digits): picked by length. */
export function maskCpfCnpj(value: string): string {
  const d = digitsOnly(value).slice(0, 14);
  return d.length <= 11 ? apply('###.###.###-##', d) : apply('##.###.###/####-##', d);
}

/** National BR phone `(11) 99999-8888` / `(11) 3333-4444`. The country code is NOT typed: see {@link toE164}. */
export function maskPhoneBR(value: string): string {
  let d = digitsOnly(value);
  if (d.startsWith('55') && d.length > 11) d = d.slice(2); // pasted `+55…`
  d = d.slice(0, 11);
  if (d.length === 0) return '';
  if (d.length <= 2) return `(${d}`;
  if (d.length <= 10) return apply('(##) ####-####', d);
  return apply('(##) #####-####', d);
}

/**
 * The Brazilian numbering plan, the SAME rule the backend's `normalize_phone` applies (`noctusai_lib.primitives.phone._BR_NATIONAL`): a 2-digit
 * area code 11-99, then a 9-digit mobile that starts with 9 or an 8-digit landline that starts with 2-5. A form that accepts less than the
 * server (any 10 or 11 digits) lets "(11) 11111-1111" through and the server answers 422: keep the two in step.
 */
const BR_NATIONAL = /^[1-9][0-9](9[0-9]{8}|[2-5][0-9]{7})$/;

/** National digits → E.164 (`11999998888` → `+5511999998888`); `null` while incomplete or not a number of the Brazilian plan. */
export function toE164(value: string | null | undefined): string | null {
  let d = digitsOnly(value);
  if (d.startsWith('55') && d.length > 11) d = d.slice(2);
  return BR_NATIONAL.test(d) ? `+55${d}` : null;
}

export function isValidCpf(value: string): boolean {
  const d = digitsOnly(value);
  if (d.length !== 11 || /^(\d)\1{10}$/.test(d)) return false;
  const dv = (len: number) => {
    let sum = 0;
    for (let i = 0; i < len; i++) sum += Number(d[i]) * (len + 1 - i);
    const r = (sum * 10) % 11;
    return r === 10 ? 0 : r;
  };
  return dv(9) === Number(d[9]) && dv(10) === Number(d[10]);
}

export function isValidCnpj(value: string): boolean {
  const d = digitsOnly(value);
  if (d.length !== 14 || /^(\d)\1{13}$/.test(d)) return false;
  const dv = (len: number) => {
    const weights = len === 12 ? [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2] : [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    const sum = weights.reduce((acc, w, i) => acc + Number(d[i]) * w, 0);
    const r = sum % 11;
    return r < 2 ? 0 : 11 - r;
  };
  return dv(12) === Number(d[12]) && dv(13) === Number(d[13]);
}

/** CPF (11 digits) or CNPJ (14 digits) with the check digits verified; anything else is invalid. */
export function isValidDocumento(value: string): boolean {
  const n = digitsOnly(value).length;
  return n === 11 ? isValidCpf(value) : n === 14 ? isValidCnpj(value) : false;
}

/** Typed digits → `dd/mm/aaaa` while typing. */
export function maskDateBr(value: string): string {
  return apply('##/##/####', digitsOnly(value).slice(0, 8));
}

/** ISO `YYYY-MM-DD` → `dd/mm/aaaa` (`''` when not a valid ISO date). */
export function isoToBr(iso: string | null | undefined): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso ?? '');
  return m ? `${m[3]}/${m[2]}/${m[1]}` : '';
}

/** `dd/mm/aaaa` → ISO `YYYY-MM-DD`, or `null` unless it is a real calendar date. */
export function brToIso(br: string): string | null {
  const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(br);
  if (!m) return null;
  const [d, mo, y] = [Number(m[1]), Number(m[2]), Number(m[3])];
  const dt = new Date(Date.UTC(y, mo - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== mo - 1 || dt.getUTCDate() !== d || y < 1900) return null;
  return `${m[3]}-${m[2]}-${m[1]}`;
}
