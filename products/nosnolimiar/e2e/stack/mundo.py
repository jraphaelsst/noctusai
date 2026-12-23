"""Who exists before the first journey: two clinics and their teams. Invented people only; passwords are made at run time.

Everything else (patients, hours, invites, who may read) is created by the journeys, through the screens. Rows go in through the
same doors production uses: the auth service's admin API and service-role writes.
"""
from __future__ import annotations

import secrets

from supabase import create_client

#: key -> (clinic, org_role, name)
EQUIPE = {
    "dona": ("a", "owner", "Dona Clinica Teste"),
    "admin": ("a", "admin", "Secretaria Administradora Teste"),
    "terapeuta": ("a", "member", "Terapeuta Autorizada Teste"),
    "outra": ("b", "owner", "Dona de Outra Clinica"),
    "suporte": ("plataforma", "admin", "Suporte da Plataforma Teste"),
}


def povoar(url: str, service_key: str) -> dict:
    core = create_client(url, service_key)
    product = core.table("products").select("id").eq("slug", "nosnolimiar").single().execute().data["id"]
    orgs = {}
    for key, nome in (("a", "Clinica de Teste"), ("b", "Outra Clinica de Teste")):
        orgs[key] = core.table("organizations").insert({"nome": nome, "slug": f"es-{key}-{secrets.token_hex(3)}", "plano": "enterprise", "category": "test"}).execute().data[0]["id"]
        core.table("licenses").insert({"org_id": orgs[key], "product_id": product, "status": "active"}).execute()
    # the platform's own organisation (licensed by the migrations' own trigger): its admins may enter a clinic as support, through the organisation picker
    orgs["plataforma"] = core.table("organizations").insert({"nome": "Plataforma de Teste", "slug": f"es-p-{secrets.token_hex(3)}", "plano": "enterprise", "category": "test", "is_platform": True}).execute().data[0]["id"]
    core.table("products").update({"org_picker_ready": True}).eq("id", product).execute()
    equipe = {}
    for key, (org, role, nome) in EQUIPE.items():
        email, senha = f"{key}@clinica.test", secrets.token_urlsafe(16)
        uid = str(core.auth.admin.create_user({"email": email, "password": senha, "email_confirm": True, "user_metadata": {"nome": nome}}).user.id)
        core.table("noctus_users").upsert({"id": uid, "email": email, "nome": nome, "org_id": orgs[org], "role": "admin" if key == "suporte" else "user", "org_role": role}).execute()
        core.table("org_memberships").upsert({"user_id": uid, "org_id": orgs[org], "org_role": role, "status": "active"}, on_conflict="user_id,org_id").execute()
        equipe[key] = {"id": uid, "email": email, "senha": senha, "nome": nome, "org": orgs[org]}
    return {"orgs": orgs, "equipe": equipe}
