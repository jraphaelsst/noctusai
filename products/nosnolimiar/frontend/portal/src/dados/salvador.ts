/**
 * Autosave engine: gathers what changed, sends ONE request at a time, and never drops a change.
 * A failed batch goes back to the queue under whatever she typed meanwhile. Outside React so it outlives a render.
 */
export type SituacaoSalvar = "parado" | "pendente" | "salvando" | "salvo" | "erro";

export interface OpcoesSalvador<C extends object> {
  enviar(campos: Partial<C>): Promise<void>;
  aoMudar(situacao: SituacaoSalvar, erro: unknown): void;
  /** `false`: only `salvarAgora` sends (a concluded entry is stored when she says so). */
  automatico: boolean;
  /** Is this failure worth trying again without her asking? */
  passageiro(erro: unknown): boolean;
  esperaMs?: number;
  novaTentativaMs?: number;
}

export class Salvador<C extends object> {
  private pendentes: Partial<C> = {};
  private relogio: ReturnType<typeof setTimeout> | null = null;
  private corrente: Promise<void> | null = null;
  private encerrado = false;

  constructor(private readonly opcoes: OpcoesSalvador<C>) {}

  temPendencia(): boolean {
    return Object.keys(this.pendentes).length > 0 || this.corrente !== null;
  }

  definir(campos: Partial<C>): void {
    this.pendentes = { ...this.pendentes, ...campos };
    this.opcoes.aoMudar("pendente", null);
    if (this.opcoes.automatico) this.agendar(this.opcoes.esperaMs ?? 1200);
  }

  /** Resolves when nothing is left to store; rejects when the last attempt failed (the text stays queued). */
  salvarAgora(): Promise<void> {
    this.cancelarRelogio();
    this.corrente ??= this.esvaziar().finally(() => {
      this.corrente = null;
    });
    return this.corrente;
  }

  /** Forgets what was not sent. Resolves once a request already on its way has answered. */
  async descartar(): Promise<void> {
    this.pendentes = {};
    this.cancelarRelogio();
    await this.corrente?.catch(() => undefined);
    this.pendentes = {};
  }

  encerrar(): void {
    this.encerrado = true;
    this.cancelarRelogio();
  }

  private async esvaziar(): Promise<void> {
    while (Object.keys(this.pendentes).length > 0) {
      const lote = this.pendentes;
      this.pendentes = {};
      this.opcoes.aoMudar("salvando", null);
      try {
        await this.opcoes.enviar(lote);
      } catch (erro) {
        this.pendentes = { ...lote, ...this.pendentes };
        this.opcoes.aoMudar("erro", erro);
        if (this.opcoes.automatico && this.opcoes.passageiro(erro)) this.agendar(this.opcoes.novaTentativaMs ?? 15_000);
        throw erro;
      }
      if (Object.keys(this.pendentes).length === 0) this.opcoes.aoMudar("salvo", null);
    }
  }

  private agendar(ms: number): void {
    this.cancelarRelogio();
    if (this.encerrado) return;
    this.relogio = setTimeout(() => {
      // The failure was already shown through `aoMudar`.
      this.salvarAgora().catch(() => undefined);
    }, ms);
  }

  private cancelarRelogio(): void {
    if (this.relogio !== null) clearTimeout(this.relogio);
    this.relogio = null;
  }
}
