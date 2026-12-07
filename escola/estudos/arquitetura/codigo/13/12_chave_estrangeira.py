"""FOR UPDATE ou FOR NO KEY UPDATE? Ana trava a linha da corretora; outro programa grava uma visita dela sem pedir trava."""
from comum import Sessao
from importlib import import_module

lab = import_module("03_reserva_dupla")
for modo in ("FOR UPDATE", "FOR NO KEY UPDATE"):
    print(f"\n=== {modo}")
    lab.preparar()
    a, b = Sessao("Ana"), Sessao("Outro")
    a.faz("BEGIN")
    a.faz(f"SELECT id FROM corretor WHERE id = 1 {modo}")
    r = b.faz(lab.grava("Outro", "15:00", "16:00"))
    a.faz("ROLLBACK")
    if r == "ESPERANDO":
        b.termina()
    a.fecha(); b.fecha()
