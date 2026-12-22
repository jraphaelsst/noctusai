/** Time of the last use, shared by the tabs of this device. A date, never content. */
const CHAVE = "es.ultima-atividade";

export const atividade = {
  registrar: (agora = Date.now()) => localStorage.setItem(CHAVE, String(agora)),
  esquecer: () => localStorage.removeItem(CHAVE),
  /** No record yet counts as fresh: the clock starts now. */
  expirou(minutos: number, agora = Date.now()): boolean {
    const ultima = Number(localStorage.getItem(CHAVE));
    return ultima > 0 && agora - ultima >= minutos * 60_000;
  },
};
