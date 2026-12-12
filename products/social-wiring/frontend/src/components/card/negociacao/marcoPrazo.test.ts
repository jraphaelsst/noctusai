import { describe, expect, it } from "vitest";

import { exibirMarco } from "./marcoPrazo";
import type { MarcoPrazoOpcao } from "@/types/negociacaoEstruturada";

const OPCOES: MarcoPrazoOpcao[] = [
  { chave: "data", rotulo: "Em uma data", aceita_prazo_dias: false },
  { chave: "assinatura_escritura", rotulo: "Na assinatura da escritura", aceita_prazo_dias: true },
];

describe("exibirMarco", () => {
  it("is null for a date or no marco (the date is shown instead)", () => {
    expect(exibirMarco("data", null, OPCOES)).toBeNull();
    expect(exibirMarco(null, null, OPCOES)).toBeNull();
    expect(exibirMarco(undefined, 5, OPCOES)).toBeNull();
  });

  it("uses the server's label and adds the dias corridos", () => {
    expect(exibirMarco("assinatura_escritura", null, OPCOES)).toBe("Na assinatura da escritura");
    expect(exibirMarco("assinatura_escritura", 0, OPCOES)).toBe("Na assinatura da escritura");
    expect(exibirMarco("assinatura_escritura", 30, OPCOES)).toBe("Na assinatura da escritura + 30 dias corridos");
    expect(exibirMarco("assinatura_escritura", 1, OPCOES)).toBe("Na assinatura da escritura + 1 dia corrido");
  });
});
