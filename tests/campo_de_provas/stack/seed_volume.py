"""Realistic volume for the campo de provas, created THROUGH THE PRODUCT: each case is a `POST /api/processos` to the assistant BFF with
the persona's own GoTrue session, so the whole chain (BFF, signed assertion, SW rules, event store, projections) writes it.

Invented data only. The mix: both brokers, many properties, long and short buyer names, with and without phone/document, cash and
financed, with and without a down payment and a validity date. `python3 seed_volume.py <run_dir> [count]`.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
import uuid
from datetime import date, timedelta
from pathlib import Path

BASE = "http://127.0.0.1:8021"
NOMES = ["Comprador Teste", "Familia Invent de Souza Albuquerque Montenegro Vasconcelos Teixeira", "J", "Maria das Dores Invent",
         "Empresa Invent Participacoes Ltda", "Comprador Com Acentuacao Ação Coração", "Joao Invent", "Casal Invent Alves e Lima"]


def _req(method: str, url: str, body: dict | None = None, headers: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def sign_in(world: dict, role: str) -> str:
    p = world["people"][role]
    status, body = _req("POST", f"{world['supabase_url']}/auth/v1/token?grant_type=password",
                        {"email": p["email"], "password": p["password"]}, {"apikey": world["anon_key"]})
    assert status == 200, f"sign-in {role}: {status} {body}"
    return body["access_token"]


def main(run_dir: str, count: int) -> None:
    world = json.loads((Path(run_dir) / "world.json").read_text())
    token = sign_in(world, "dono")
    corretores = [world["people"]["corretor"]["id"], world["people"]["corretor2"]["id"]]
    ok = 0
    for i in range(count):
        a_vista = i % 3 != 0
        valor = (200_000 + (i % 17) * 23_000) * 100
        sinal = 0 if i % 4 == 0 else valor // 20
        comp = {"valor_proposto_centavos": valor, "sinal": {"valor_centavos": sinal, "vencimento": "na_assinatura"}, "entradas": [],
                "fgts_centavos": 0, "saldo": {"valor_centavos": valor - sinal, "via": "escritura" if a_vista else "financiamento_bancario"}}
        if not a_vista:
            comp["banco"] = "caixa" if i % 2 else "banco_do_brasil"
            comp["credito_aprovado_origem"] = "app_do_banco" if i % 2 else "com_a_one"      # a financed proposal enters with the credit already approved
        body = {"imovel_codigo": f"CP{(i % 39) + 1:04d}", "comprador_nome": f"{NOMES[i % len(NOMES)]} {i}",
                "forma": "a_vista" if a_vista else "financiado", "composicao": comp, "corretor_user_id": corretores[i % 2]}
        if i % 5 == 0:
            body["validade"] = (date.today() + timedelta(days=3 + i)).isoformat()
        if i % 3 == 0:
            body["comprador_telefone"] = f"+5511{98000000 + i}"
        status, resp = _req("POST", f"{BASE}/api/processos/", body, {"Authorization": f"Bearer {token}", "Idempotency-Key": str(uuid.uuid4())})
        if status in (200, 201):
            ok += 1
        else:
            print(f"case {i}: {status} {resp}")
    print(f"volume: {ok}/{count} cases created through the BFF")
    if ok != count:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 60)
