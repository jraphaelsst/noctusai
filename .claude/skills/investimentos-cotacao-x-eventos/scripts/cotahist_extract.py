"""Extrai fechamentos diários de tickers do COTAHIST (B3, layout fixo 245 chars). Uso pessoal (termos B3).
uso: python -I cotahist_extract.py <zip> <desde AAAAMMDD> <T1,T2,...>  -> CSV data,ticker,abert,max,min,fech,negocios,volume
"""
import sys, zipfile, io, csv
zp, desde, tick = sys.argv[1], sys.argv[2], set(sys.argv[3].split(","))
w = csv.writer(sys.stdout); w.writerow(["data","ticker","abert","max","min","fech","negocios","volume"])
with zipfile.ZipFile(zp) as z:
    name = z.namelist()[0]
    with z.open(name) as f:
        for raw in io.TextIOWrapper(f, encoding="latin-1"):
            if raw[:2] != "01": continue
            d, cod, mkt = raw[2:10], raw[12:24].strip(), raw[24:27]
            if d < desde or cod not in tick or mkt != "010": continue
            p = lambda a,b: int(raw[a:b])/100
            w.writerow([f"{d[:4]}-{d[4:6]}-{d[6:]}", cod, p(56,69), p(69,82), p(82,95), p(108,121), int(raw[147:152]), int(raw[170:188])/100])
