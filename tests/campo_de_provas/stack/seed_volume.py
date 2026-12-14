"""Realistic volume for the campo de provas, created THROUGH THE PRODUCT: each case is a `POST /api/processos` to the assistant BFF with
the persona's own GoTrue session, so the whole chain (BFF, signed assertion, SW rules, event store, projections) writes it.

Every proposal is born from a lead (social-wiring processos, owner 2026-12-11: no `caso_id` -> 422 `lead_obrigatorio`), so each case
first gets its lead the way the office makes one, through the lead module's own door (`/api/pre-venda`): the module switched on if it is
off, the lead added by hand, the broker chosen, the visit held, and for a financed sale the credit already approved in the bank's app.

Invented data only. The mix: both brokers, many properties, long and short buyer names, with and without phone/document, cash and
financed, with and without a down payment and a validity date. `python3 seed_volume.py <run_dir> [count]`.
"""
from __future__ import annotations

import json
import random
import sys
import urllib.error
import urllib.request
import uuid
from datetime import date, timedelta
from pathlib import Path

BASE = "http://127.0.0.1:8021"
PV = f"{BASE}/api/pre-venda"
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


def _ok(what: str, status: int, resp: dict, *esperados: int) -> dict:
    if status not in (esperados or (200,)):
        raise SystemExit(f"{what}: {status} {resp}")
    return resp


def modulo_de_leads_ligado(auth: dict) -> None:
    """The lead module ON (the owner's switch), the rest of its configuration as it is."""
    d = _ok("config read", *_req("GET", f"{PV}/configuracao", None, auth))["data"]
    if not d["ativo"]:
        _ok("config write", *_req("PUT", f"{PV}/configuracao", {"versao_base": d.get("versao") or 0,
                                                                  "conteudo": {"ativo": True, "entrada": d["entrada"], "motivos": d["motivos"]}},
                                  {**auth, "Idempotency-Key": str(uuid.uuid4())}))


def lead_para_proposta(auth: dict, nome: str, telefone: str, corretor_roster: str, credito: bool) -> str:
    """A lead at "Ja visitou" (and, financed, with the credit approved): the case a proposal is made from. Returns its id."""
    novo = _ok(f"lead {nome}", *_req("POST", f"{PV}/leads", {"nome": nome, "telefone": telefone, "origem": "meta"},
                                      {**auth, "Idempotency-Key": str(uuid.uuid4())}), 201)
    caso = novo["data"]["caso_id"]
    passos = [("designar", {"corretor_id": corretor_roster}), ("marcar_visita", {"data": date.today().isoformat()}), ("visita_resultado", {"aconteceu": True})]
    if credito:
        passos.append(("credito_ja_aprovado", {}))
    for cmd, campos in passos:
        versao = _ok(f"lead {caso}", *_req("GET", f"{PV}/{caso}", None, auth))["data"]["versao"]
        _ok(f"lead {caso} {cmd}", *_req("POST", f"{PV}/{caso}/comandos/{cmd}", {"expected_version": versao, **campos},
                                         {**auth, "Idempotency-Key": str(uuid.uuid4())}))
    return caso


def main(run_dir: str, count: int) -> None:
    world = json.loads((Path(run_dir) / "world.json").read_text())
    token = sign_in(world, "dono")
    auth = {"Authorization": f"Bearer {token}"}
    corretores = [world["people"]["corretor"]["id"], world["people"]["corretor2"]["id"]]
    modulo_de_leads_ligado(auth)
    lote = random.randint(1000, 9999)          # one run's phones never repeat a person of another run's volume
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
        comprador = f"{NOMES[i % len(NOMES)]} {i}"
        caso = lead_para_proposta(auth, comprador, f"+5511 97{i:03d}-{lote:04d}", world["roster"]["a"][i % len(world["roster"]["a"])], not a_vista)
        body = {"caso_id": caso, "imovel_codigo": f"CP{(i % 39) + 1:04d}", "comprador_nome": comprador,
                "forma": "a_vista" if a_vista else "financiado", "composicao": comp, "corretor_user_id": corretores[i % 2]}
        if i % 5 == 0:
            body["validade"] = (date.today() + timedelta(days=3 + i)).isoformat()
        if i % 3 == 0:
            body["comprador_telefone"] = f"+5511{98000000 + i}"
        status, resp = _req("POST", f"{BASE}/api/processos/", body, {**auth, "Idempotency-Key": str(uuid.uuid4())})
        if status in (200, 201):
            ok += 1
        else:
            print(f"case {i}: {status} {resp}")
    print(f"volume: {ok}/{count} cases created through the BFF, each from its lead")
    if ok != count:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 60)
