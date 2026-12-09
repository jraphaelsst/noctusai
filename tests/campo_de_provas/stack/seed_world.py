"""Seed the campo-de-provas world: personas BY ROLE, two organisations, invented properties, the BFF's test-only keys.

Everything goes through the seams production uses: GoTrue admin API for the sign-ins (passwords generated here, at run time,
never committed), service-role PostgREST writes for the core rows, and the seed's own `make_product_token_admin` to mint the
platform `noc_` token (the same door `noctus.dev.platform_service_key` uses). The Ed25519 pair the BFF signs its user assertions
with is generated per run. Output: `<run_dir>/world.json` (0600) -- read by the launcher and by the browser tests.

Invented data only: no real person, client or property. Names are role labels + generic invented names.
"""
from __future__ import annotations

import json
import os
import secrets
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from supabase import create_client
from supabase.lib.client_options import ClientOptions

REPO = Path(__file__).resolve().parents[3]
for p in (REPO / "seed" / "lib" / "backend", REPO / "seed" / "framework" / "backend"):
    sys.path.insert(0, str(p))

from noctusai_lib.api.auth.session import PLATFORM_TOKEN_ISSUER, TokenScopeAllowList, make_product_token_admin  # noqa: E402

# role -> (org_role in the org, display name, org key). `papel` is what the module resolves it to (identidade.py).
PERSONAS = {
    "dono": ("owner", "Dona da Imobiliaria Teste", "a"),
    "aprovador": ("admin", "Aprovador de Contrato Teste", "a"),
    "posvenda": ("admin", "Responsavel Pos-venda Teste", "a"),
    "documentos": ("admin", "Responsavel por Documentos Teste", "a"),
    "corretor": ("corretor", "Corretor de Teste", "a"),
    "corretor2": ("corretor", "Outro Corretor de Teste", "a"),
    "membro": ("viewer", "Membro Sem Acesso Teste", "a"),
    # one person in BOTH organisations (the org picker, a second browser tab): home is A, and a second active membership in B
    "duas_orgs": ("corretor", "Pessoa Em Duas Organizacoes", "a"),
    "outra_org": ("owner", "Dono da Outra Organizacao", "b"),
    # the lead module (pre_venda): its two working roles are DATA (PUT /equipe), these members just hold them in the tests
    "coordenacao": ("member", "Coordenacao de Leads Teste", "a"),
    "gerencia": ("member", "Gerencia de Leads Teste", "a"),
    "gerencia_b": ("member", "Gerencia da Outra Organizacao", "b"),
}
BAIRROS = ["Centro", "Jardim das Acacias", "Vila Nova Esperanca", "Bela Vista", "Parque dos Ipes", "Alto da Colina"]
TITULOS_LONGOS = "Casa de esquina com quintal amplo, edicula, churrasqueira e portao eletronico " * 3


def _client(url: str, key: str, schema: str | None = None):
    return create_client(url, key, options=ClientOptions(schema=schema) if schema else None)


def main(run_dir: str) -> None:
    out = Path(run_dir)
    out.mkdir(parents=True, exist_ok=True)
    url, anon, service = os.environ["SUPABASE_URL"], os.environ["SUPABASE_ANON_KEY"], os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    core = _client(url, service)
    sw = _client(url, service, "social_wiring")

    orgs = {}
    for key, nome in (("a", "Imobiliaria Campo de Provas"), ("b", "Outra Imobiliaria de Teste")):
        slug = f"campo-{key}-{secrets.token_hex(3)}"
        orgs[key] = core.table("organizations").insert({"nome": nome, "slug": slug, "plano": "enterprise", "category": "test"}).execute().data[0]["id"]

    products = {r["slug"]: r["id"] for r in core.table("products").select("id,slug").in_("slug", ["assistant", "social-wiring"]).execute().data}
    for key, oid in orgs.items():
        for slug, pid in products.items():
            core.table("licenses").insert({"org_id": oid, "product_id": pid, "status": "active"}).execute()

    people = {}
    for role, (org_role, nome, okey) in PERSONAS.items():
        email, password = f"{role}@campo-de-provas.test", secrets.token_urlsafe(18)
        user = core.auth.admin.create_user({"email": email, "password": password, "email_confirm": True,
                                            "user_metadata": {"nome": nome}}).user
        uid = str(user.id)
        core.table("noctus_users").upsert({"id": uid, "email": email, "nome": nome, "org_id": orgs[okey], "role": "user", "org_role": org_role}).execute()
        core.table("org_memberships").upsert({"user_id": uid, "org_id": orgs[okey], "org_role": org_role, "status": "active"},
                                             on_conflict="user_id,org_id").execute()
        people[role] = {"id": uid, "email": email, "password": password, "nome": nome, "org": orgs[okey], "org_role": org_role}
        if role == "duas_orgs":
            core.table("org_memberships").upsert({"user_id": uid, "org_id": orgs["b"], "org_role": "corretor", "status": "active"},
                                                 on_conflict="user_id,org_id").execute()

    # capability held by the contract approver (org-scoped, the table the module reads -- identidade.py)
    sw.table("processo_permissoes").insert({"org_id": orgs["a"], "user_id": people["aprovador"]["id"], "permissao": "minuta.aprovar"}).execute()
    # the two org settings the sale REQUIRES (exactly one holder each): default responsible and post-sale responsible
    sw.table("processo_permissoes").insert({"org_id": orgs["a"], "user_id": people["posvenda"]["id"], "permissao": "processos.responsavel"}).execute()
    sw.table("processo_permissoes").insert({"org_id": orgs["a"], "user_id": people["documentos"]["id"], "permissao": "processos.pos_venda"}).execute()

    imoveis = []
    # CP0001-100 are claimed by the journeys 10-16; CP0101-120 are journey 15-kanban-anda's own (101-106 desktop, 111-116 phone); CP0121-140 are journey 17-venda-por-caminho's (121-123 desktop, 131-133 phone); CP0141-160 are journey 18-venda-icones-do-passo's (CP0141 desktop, CP0151 phone)
    for i in range(1, 161):
        imoveis.append({
            "org_id": orgs["a"], "codigo": f"CP{i:04d}",
            "titulo": (TITULOS_LONGOS if i == 7 else f"Apartamento {i} dormitorios {BAIRROS[i % len(BAIRROS)]}"),
            "bairro": BAIRROS[i % len(BAIRROS)], "status": "Venda", "finalidades": ["venda"],
            "valor_venda": 180000 + i * 17500, "corretores": [],
        })
    imoveis.append({"org_id": orgs["b"], "codigo": "OB0001", "titulo": "Imovel de outra organizacao", "bairro": "Centro",
                    "status": "Venda", "finalidades": ["venda"], "valor_venda": 250000, "corretores": []})
    sw.table("imoveis").insert(imoveis).execute()

    # lead sources + the broker roster the lead module reads (brokers are roster rows, not users)
    roster = {}
    for key in ("a", "b"):
        sw.table("lead_sources").insert({"org_id": orgs[key], "slug": "meta", "label": "Meta (formulario)", "categoria": "social"}).execute()
        nomes = ["Corretor Roster Um", "Corretor Roster Dois", "Corretor Roster Tres"] if key == "a" else ["Corretor Outra Org"]
        roster[key] = [sw.table("lead_corretores").insert({"org_id": orgs[key], "nome": n, "nome_norm": n.lower()}).execute().data[0]["id"] for n in nomes]
    sw.table("imoveis").insert([{"org_id": orgs["b"], "codigo": f"OB{i:04d}", "titulo": f"Imovel B {i}", "bairro": "Centro", "status": "Venda",
                                 "finalidades": ["venda"], "valor_venda": 200000, "corretores": []} for i in range(2, 6)]).execute()

    # hop 1: the platform token, minted by the seed's own admin (hash-only at rest), issuer noctus-platform
    admin = make_product_token_admin(_client(url, service), scope_allow_list=TokenScopeAllowList(["processos:*"]))
    minted = admin.mint("social_wiring", org_id=uuid.UUID(orgs["a"]), label="campo-de-provas-bff", scopes=["processos:*"],
                        expires_at=datetime.now(timezone.utc) + timedelta(days=1), issuer=PLATFORM_TOKEN_ISSUER)
    # a SECOND org's token (the token serves ONE org): proves row isolation at social-wiring itself, with both orgs licensed
    minted_b = admin.mint("social_wiring", org_id=uuid.UUID(orgs["b"]), label="campo-de-provas-bff-b", scopes=["processos:*"],
                          expires_at=datetime.now(timezone.utc) + timedelta(days=1), issuer=PLATFORM_TOKEN_ISSUER)
    # hop 2: a per-run Ed25519 pair
    priv = Ed25519PrivateKey.generate()
    private_pem = priv.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    public_pem = priv.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    kid = "campo-" + secrets.token_hex(4)

    world = {
        "supabase_url": url, "anon_key": anon, "service_key": service,
        "orgs": orgs, "people": people, "roster": roster,
        "sw_direct": {"token_a": minted.secret, "token_b": minted_b.secret, "kid": kid, "private_pem": private_pem, "url": "http://127.0.0.1:8011"},
        "sw_env": {
            "SUPABASE_URL": url, "SUPABASE_ANON_KEY": anon, "SUPABASE_SERVICE_ROLE_KEY": service,
            "JWT_SECRET": secrets.token_urlsafe(32), "SSO_JWT_SECRET": secrets.token_urlsafe(32),
            "ENCRYPTION_KEY": Fernet.generate_key().decode(),
            "ASSISTANT_BFF_PUBLIC_KEYS": json.dumps({kid: public_pem}),
            # the marker production's compose sets so the scheduler (intake cron) runs; without it the app logs "Scheduler NOT started"
            "NOCTUS_SCHEDULERS_ENABLED": "1",
            # the test-only BUSINESS clock (app/relogio.py): seconds added to the real clock for due dates / overdue / the lead's due-day
            # rollover, read from this file on every call. The app refuses to boot with it unless debug is on, hence DEBUG here.
            "DEBUG": "true", "SW_TEST_CLOCK_OFFSET_FILE": str((out / "relogio-sw").resolve()),
        },
        "core_env": {
            "SUPABASE_URL": url, "SUPABASE_ANON_KEY": anon, "SUPABASE_SERVICE_ROLE_KEY": service,
            "JWT_SECRET": secrets.token_urlsafe(32), "SSO_JWT_SECRET": secrets.token_urlsafe(32),
            "ENCRYPTION_KEY": Fernet.generate_key().decode(),
            # deploy-config pins (the same knobs production sets): where core and the assistant live in THIS stack
            "PRODUCT_URL_CORE": "http://localhost:8000", "PRODUCT_URL_ASSISTANT": "http://localhost:8021",
            "CORS_ORIGINS": "http://localhost:8021,http://localhost:8000",
        },
        "assistant_env": {
            "SUPABASE_URL": url, "SUPABASE_ANON_KEY": anon, "SUPABASE_SERVICE_ROLE_KEY": service,
            "JWT_SECRET": secrets.token_urlsafe(32), "SSO_JWT_SECRET": secrets.token_urlsafe(32),
            "ENCRYPTION_KEY": Fernet.generate_key().decode(),
            "ASSISTANT_WAHA_WEBHOOK_HMAC_SECRET": secrets.token_urlsafe(16), "ASSISTANT_IDENTITY_HMAC_KEY": secrets.token_urlsafe(16),
            "ASSISTANT_SW_BASE_URL": "http://127.0.0.1:8011", "ASSISTANT_SW_PROCESSOS_TOKEN": minted.secret,
            "ASSISTANT_SW_ASSERTION_PRIVATE_KEY": private_pem.replace("\n", "\\n"), "ASSISTANT_SW_ASSERTION_KID": kid,
        },
    }
    (out / "relogio-sw").write_text("0")
    path = out / "world.json"
    path.write_text(json.dumps(world, indent=2))
    path.chmod(0o600)
    print(f"world ready: {len(people)} personas, 2 orgs, {len(imoveis)} properties -> {path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(REPO / "tests" / "campo_de_provas" / ".run"))
