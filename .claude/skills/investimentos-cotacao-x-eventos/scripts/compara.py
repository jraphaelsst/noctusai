"""Retorno diário do alvo vs mediana de pares (papel/tijolo) + taxas do Tesouro no mesmo dia.
uso: python -I compara.py precos.csv PrecoTaxaTesouroDireto.csv ALVO PARES_MESMO_SEGMENTO PARES_OUTRO_SEGMENTO AAAA-MM-DD
Colunas: ret_alvo, mediana dos pares, excesso (alvo - pares do segmento), taxa e variação diária (pp) do Tesouro IPCA+ 2035 e Prefixado 2031, volume relativo à mediana.
Preços NÃO ajustados: no dia ex-provento, o excesso inclui o provento (≈ provento ÷ preço).
"""
import sys, csv, statistics as st
from collections import defaultdict
pc, tc, alvo, papel, tij, desde = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(","), sys.argv[5].split(","), sys.argv[6]
px = defaultdict(dict)
for r in csv.DictReader(open(pc)): px[r["ticker"]][r["data"]] = float(r["fech"])
dias = sorted(px[alvo])
def ret(t, i):
    a, b = px[t].get(dias[i-1]), px[t].get(dias[i])
    return (b/a-1)*100 if a and b else None
tx = defaultdict(dict)  # data -> título -> taxa
for r in csv.DictReader(open(tc, encoding="latin-1"), delimiter=";"):
    k = (r["Tipo Titulo"], r["Data Vencimento"])
    if k in {("Tesouro IPCA+","15/05/2035"), ("Tesouro Prefixado","01/01/2031")}:
        d = r["Data Base"]; iso = f"{d[6:]}-{d[3:5]}-{d[:2]}"
        tx[iso][k[0]] = float(r["Taxa Compra Manha"].replace(",", "."))
print("data,fech,ret_alvo,med_papel,med_tijolo,excesso_vs_papel,ipca35,dpre31,dipca35,vol_rel")
vols = {r["data"]: float(r["volume"]) for r in csv.DictReader(open(pc)) if r["ticker"] == alvo}
vm = st.median(vols.values())
exc = []
for i in range(1, len(dias)):
    d = dias[i]
    if d < desde: continue
    ra = ret(alvo, i); mp = [x for x in (ret(t, i) for t in papel) if x is not None]; mt = [x for x in (ret(t, i) for t in tij) if x is not None]
    p, ti = (st.median(mp) if mp else None), (st.median(mt) if mt else None)
    ip, pr = tx.get(d, {}).get("Tesouro IPCA+"), tx.get(d, {}).get("Tesouro Prefixado")
    pd = tx.get(dias[i-1], {})
    dpre = (pr - pd["Tesouro Prefixado"]) if pr and pd.get("Tesouro Prefixado") else None
    dip = (ip - pd["Tesouro IPCA+"]) if ip and pd.get("Tesouro IPCA+") else None
    f = lambda v, n=2: "" if v is None else f"{v:.{n}f}"
    if p is not None and ra is not None: exc.append(ra-p)
    print(",".join([d, f(px[alvo][d]), f(ra), f(p), f(ti), f(ra-p if p is not None else None), f(ip), f(dpre), f(dip), f(vols[d]/vm, 1)]))
if len(exc) > 2:
    sd = st.pstdev(exc)
    print(f"# ruído: desvio-padrão do excesso diário = {sd:.2f} pp; |excesso| < 2x ({2*sd:.2f} pp) é ruído até prova em contrário", file=sys.stderr)
