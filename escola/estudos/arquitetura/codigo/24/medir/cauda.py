"""A aritmética da distribuição: disponibilidade em série, cauda de latência e novas tentativas."""
import random

print("Disponibilidade de uma compra que precisa de N serviços, todos no ar (99,9% cada):")
for n in (1, 2, 5, 10, 30):
    d = 0.999**n
    print(f"  N={n:<3} {d:8.4%}   fora do ar ≈ {(1 - d) * 30 * 24 * 60:6.0f} min por mês de 30 dias")

print("\nChance de a compra pegar ao menos 1 resposta lenta (cada serviço é lento em 1% das vezes):")
for n in (1, 2, 5, 10, 30, 100):
    print(f"  N={n:<3} {1 - 0.99**n:7.1%}")

random.seed(24)


def resposta():
    return 1000 if random.random() < 0.01 else 10  # ms


print("\nSimulação: 100.000 compras, cada serviço responde em 10 ms (99%) ou 1.000 ms (1%):")
for n in (1, 5, 10):
    for nome, junta in (("em fila", sum), ("em paralelo", max)):
        t = sorted(junta(resposta() for _ in range(n)) for _ in range(100_000))
        lentas = sum(x >= 1000 for x in t) / len(t)
        print(f"  N={n:<3} {nome:<12} p50 {t[50_000]:>4} ms   p95 {t[95_000]:>4} ms   acima de 1 s: {lentas:5.1%}")

print("\nChamadas que chegam ao último da fila se TODAS as camadas tentam 3 vezes:")
for camadas in (1, 2, 3, 5):
    print(f"  {camadas} camada(s): {3**camadas}")
