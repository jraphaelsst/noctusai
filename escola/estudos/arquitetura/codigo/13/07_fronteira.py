"""A transação e o mundo de fora: cobrar um sinal de R$ 100 num gateway de pagamento falso.
O gateway às vezes cobra e a resposta se perde (timeout). Quantas cobranças o cliente paga?"""
import uuid

from comum import conectar, sql


class Gateway:
    """Falso. Cobra de verdade (soma na lista) e perde a resposta da primeira chamada."""

    def __init__(self):
        self.cobrancas, self.por_chave, self.chamadas = [], {}, 0

    def cobrar(self, valor, chave=None):
        self.chamadas += 1
        if chave not in self.por_chave or chave is None:
            self.cobrancas.append(valor)
            self.por_chave[chave] = f"cob_{len(self.cobrancas)}"
        if self.chamadas == 1:
            raise TimeoutError("cobrou, mas a resposta se perdeu")
        return self.por_chave[chave]


def preparar():
    sql("""drop table if exists sinal; create table sinal (
             id uuid primary key, visita int unique, valor int, estado text, cobranca text)""")


def ingenuo(g):
    """Chamada externa DENTRO da transação: o timeout desfaz o banco, mas não desfaz o cartão."""
    c = conectar(autocommit=False); cur = c.cursor()
    try:
        cur.execute("insert into sinal values (%s, 7, 100, 'pago', null)", (str(uuid.uuid4()),))
        cod = g.cobrar(100)
        cur.execute("update sinal set cobranca = %s where visita = 7", (cod,))
        c.commit()
    except TimeoutError:
        c.rollback(); raise
    finally:
        c.close()


def em_tres_passos(g):
    """1) grava a intenção e confirma; 2) chama fora da transação, com chave; 3) grava o resultado."""
    c = conectar(); cur = c.cursor()
    cur.execute("insert into sinal values (%s, 7, 100, 'pendente', null) on conflict (visita) do nothing",
                (str(uuid.uuid4()),))
    cur.execute("select id, estado from sinal where visita = 7")
    chave, estado = cur.fetchone()
    if estado == "pago":
        return
    cod = g.cobrar(100, chave=chave)       # a MESMA chave em toda tentativa
    cur.execute("update sinal set estado = 'pago', cobranca = %s where id = %s and estado = 'pendente'", (cod, chave))
    c.close()


if __name__ == "__main__":
    for nome, fn in [("dentro da transação, sem chave", ingenuo), ("intenção + chave de idempotência", em_tres_passos)]:
        preparar(); g = Gateway()
        for tentativa in (1, 2, 3):
            try:
                fn(g); print(f"{nome}: tentativa {tentativa} ok"); break
            except TimeoutError as e:
                print(f"{nome}: tentativa {tentativa} falhou ({e}); no banco: {sql('select estado from sinal')}")
        print(f"   cliente pagou {len(g.cobrancas)}x; no banco: {sql('select estado, cobranca from sinal')}\n")
