"""Os mesmos quatro acidentes na etapa 3 (um processo), na 4 (dois) e na 5 (dois, corrigida)."""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from lab import sistema


def mostrar(rotulo, r, s):
    status = r.json().get("status", "-") if r.headers["content-type"] == "application/json" else "-"
    print(f"  {rotulo:<46} HTTP {r.status_code}  pedido={status:<11} saldo do café={s.saldo()}")


for etapa in "345":
    print(f"\nETAPA {etapa}   (saldo inicial do café: 5; cada acidente compra 1)")

    with sistema(etapa) as s:
        mostrar("A. banco de pedidos recusa a gravação", s.comprar(cliente=""), s)

    if not s.distribuido:
        print("  B, C, D não existem aqui: não há rede entre pedidos e estoque")
        continue

    with sistema(etapa) as s:
        s.estoque.post("/_laboratorio/atrasar/1")
        mostrar("B. 1 resposta perdida, 2ª tentativa responde", s.comprar(), s)

    with sistema(etapa) as s:
        s.estoque.post("/_laboratorio/atrasar/2")
        r = s.comprar()
        mostrar("C. 2 respostas perdidas, o cliente desiste", r, s)
        if etapa == "5":
            print(f"     ...reconciliar: {s.loja.post('/_laboratorio/reconciliar').json()}")
            mostrar("     C, depois de reconciliar", s.loja.get(f"/pedidos/{r.json()['id']}"), s)

    with sistema(etapa) as s:
        antigo = s.comprar().json()["id"]
        s.p_estoque.kill()
        s.p_estoque.wait()
        mostrar("D. serviço de estoque fora do ar: comprar", s.comprar(), s)
        mostrar("D. serviço fora do ar: ver pedido antigo", s.loja.get(f"/pedidos/{antigo}"), s)
