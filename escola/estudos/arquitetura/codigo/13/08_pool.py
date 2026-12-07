"""O que quebra quando o pool troca de conexão a cada transação. Pool de brinquedo, mesma regra do modo transaction:
uma conexão do servidor só é sua entre BEGIN e COMMIT."""
from comum import conectar


class PoolPorTransacao:
    def __init__(self, n):
        self.livres = [conectar() for _ in range(n)]

    def transacao(self, *comandos):
        c = self.livres.pop(0)                 # pega a da frente da fila...
        cur = c.cursor(); cur.execute("BEGIN")
        r = None
        for x in comandos:
            cur.execute(x)
            r = cur.fetchall() if cur.description else None
        cur.execute("COMMIT")
        self.livres.append(c)                  # ...e devolve no fim
        return r


p = PoolPorTransacao(2)
print("1) SET de sessão vaza para outro cliente")
p.transacao("SET app.org = 'imobiliaria-A'")                       # cliente A
p.transacao("SELECT 1")                                            # outro cliente qualquer
print("   cliente B, que nunca deu SET, lê:", p.transacao("SELECT current_setting('app.org', true)"))
print("   cliente A, na transação seguinte, lê:", p.transacao("SELECT current_setting('app.org', true)"))

print("2) SET LOCAL morre no COMMIT")
p2 = PoolPorTransacao(2)
print("   dentro:", p2.transacao("SET LOCAL app.org = 'imobiliaria-A'", "SELECT current_setting('app.org', true)"))
p2.transacao("SELECT 1")
print("   depois, mesma conexão:", p2.transacao("SELECT current_setting('app.org', true)"))

print("3) trava consultiva de sessão: quem soltou não foi quem prendeu")
p3 = PoolPorTransacao(2)
print("   A prende:", p3.transacao("SELECT pg_try_advisory_lock(42)"))
print("   A solta (caiu em outra conexão):", p3.transacao("SELECT pg_advisory_unlock(42)"))
print("   ainda presa no servidor:", p3.transacao("SELECT count(*) FROM pg_locks WHERE locktype = 'advisory'"))
