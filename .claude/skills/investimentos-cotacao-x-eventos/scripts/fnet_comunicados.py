"""Lista os documentos de um fundo no Fundos.NET (B3) numa janela e extrai os rendimentos estruturados.
uso: python -I fnet_comunicados.py <CNPJ 14 dígitos> <desde AAAA-MM-DD> [pasta_para_baixar]
Saída: data/hora de entrega (o horário importa: entregue depois das 18h ⇒ o mercado reage no pregão seguinte),
categoria, tipo, referência, id; e, para "Rendimentos e Amortizações", data-base, valor e pagamento.
Ex-data = primeiro pregão DEPOIS da data-base.
"""
import json, re, sys, urllib.request, os
cnpj, desde = sys.argv[1], sys.argv[2]; pasta = sys.argv[3] if len(sys.argv) > 3 else None
H = {"X-Requested-With": "XMLHttpRequest", "User-Agent": "Mozilla/5.0"}
url = ("https://fnet.bmfbovespa.com.br/fnet/publico/pesquisarGerenciadorDocumentosDados?d=1&s=0&l=200"
       "&o%5B0%5D%5BdataEntrega%5D=desc&tipoFundo=1&cnpjFundo=" + cnpj)
docs = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=60))["data"]
def iso(s): return f"{s[6:10]}-{s[3:5]}-{s[:2]}"
for x in sorted(docs, key=lambda x: iso(x["dataEntrega"]) + x["dataEntrega"][11:]):
    if iso(x["dataEntrega"]) < desde: continue
    linha = f'{x["dataEntrega"]} | {x["categoriaDocumento"]} | {x["tipoDocumento"].strip()} | ref {x["dataReferencia"]} | id {x["id"]} | v{x.get("versao")}'
    if "Rendimentos" in x["tipoDocumento"] or pasta:
        raw = urllib.request.urlopen(urllib.request.Request(
            f'https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id={x["id"]}', headers=H), timeout=60).read()
        if pasta:
            os.makedirs(pasta, exist_ok=True); open(os.path.join(pasta, f'{x["id"]}'), "wb").write(raw)
        if "Rendimentos" in x["tipoDocumento"]:
            t = raw.decode("utf-8", "replace")
            g = lambda tag: (re.search(f"<{tag}>([^<]*)</{tag}>", t) or [None, "?"])[1]
            linha += f' | data-base {g("DataBase")} valor R$ {g("ValorProvento")} pagamento {g("DataPagamento")}'
    print(linha)
