"""The seam to the supplier contexts (`leads` + `clientes`): leads without a case, attaching the person, who a cliente became after a merge.
Protocol + Fake + Supabase. `pre_venda` never edits an ingestion path: every source ends in `leads`, and intake READS from there.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Optional, Protocol, Sequence

from noctusai_lib.api.auth._blocking import run_parallel

from app.modules.condominios import nomes as condominio_nomes


class Fontes(Protocol):
    def leads_pendentes(self, org_id: str, desde: datetime, fontes: Sequence[str], limite: int) -> list[dict[str, Any]]:
        """Leads of the given source slugs with `created_at >= desde AND data_entrada >= desde` and no case yet, oldest first."""
    def anexar_pessoa(self, org_id: str, lead: dict[str, Any]) -> Optional[str]:
        """Make sure the lead's person (`clientes.id`) exists and is attached; return its id (None = could not, retried next tick)."""
    def clientes_existentes(self, org_id: str, ids: Sequence[str]) -> set[str]: ...
    def unificado_para(self, org_id: str, cliente_id: str) -> Optional[str]:
        """The surviving cliente id when `cliente_id` was merged away, else None."""
    def pessoas(self, org_id: str, ids: Sequence[str]) -> dict[str, dict[str, Any]]:
        """`{cliente_id: {nome, telefone, email}}` for the ids that exist."""
    def corretores(self, org_id: str) -> list[dict[str, Any]]:
        """The org's broker roster (`lead_corretores`): `[{id, nome, ativo}]`, by name. Brokers are not users of this system."""
    def corretor_do_usuario(self, org_id: str, user_id: str) -> Optional[str]:
        """The roster broker (`lead_corretores.id`, active) whose login is `user_id` (`lead_corretores.user_id`, migration 101), else None:
        the only way a login becomes "the broker of this lead" (trusted row, never what the BFF says)."""
    def imoveis(self, org_id: str, codigos: Sequence[str]) -> dict[str, dict[str, Any]]:
        """`{codigo: {titulo, condominio, valor_centavos, codigo_norm, dormitorios, cidade, finalidades}}` for the property codes that exist
        (`valor_centavos` None when there is no price)."""
    def corretores_dos_imoveis(self, org_id: str, canonicos: Sequence[str]) -> dict[str, list[dict[str, Any]]]:
        """`{codigo_norm: [imovel_corretores rows still on the property]}`: `{corretor_id, vista_corretor_codigo, nome, papel, principal_origem}`.
        The rows the ad-lead intake already stored: NOTHING is asked of Vista here."""
    def ficha(self, org_id: str, cliente_ids: Sequence[str], lead_ids: Sequence[str], canonicos: Sequence[str]) -> dict[str, Any]:
        """ONE trip for what the case page adds on top of its core reads: `{pessoas, leads: [{id, created_at, qualificacao_form}], rotulos: {slug: label},
        do_imovel: {codigo_norm: rows}}` (the campaign answers live on the leads; the labels on the sources; the captador rows on the property)."""


    def origens(self, org_id: str) -> list[dict[str, Any]]:
        """The org's lead sources (`lead_sources`): `[{id, slug, label, categoria, ordem, ativo}]`."""
    def resolver_imovel(self, org_id: str, codigo: str) -> Optional[str]:
        """The canonical property code when `codigo` is a known property of the org, else None."""
    def criar_lead(self, org_id: str, lead_id: str, dados: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Create the lead `lead_id` (ONE row, idempotent on that id) through the leads service and attach its person synchronously.
        `dados`: `nome, telefone, origem_id, origem_slug, imovel_codigo|None, corretor_id|None, data_entrada`. Returns the lead row with
        `cliente_id` and `origem_slug`; `cliente_id` None = the lead is saved but the person could not be attached (retry later)."""


class FakeFontes:
    def __init__(self) -> None:
        self.leads: list[dict[str, Any]] = []            # each: id, org_id, created_at, data_entrada, origem_slug, codigo_imovel, cliente_id (the person it resolves to)
        self.clientes: dict[tuple[str, str], dict[str, Any]] = {}
        self.fusoes: dict[tuple[str, str], str] = {}
        self.ja_com_caso: set[tuple[str, str]] = set()
        self.nao_anexa: set[str] = set()
        self.roster: dict[str, list[dict[str, Any]]] = {}
        self.catalogo: dict[tuple[str, str], dict[str, Any]] = {}
        self.fontes_de_lead: dict[str, list[dict[str, Any]]] = {}
        self.pessoa_por_telefone: dict[tuple[str, str], str] = {}
        self.falha_anexar = False
        self.do_imovel: dict[tuple[str, str], list[dict[str, Any]]] = {}
        self.logins: dict[tuple[str, str], str] = {}     # (org, user_id) -> roster broker id

    def adicionar_origem(self, org_id: str, slug: str, label: str, categoria: str = "outro", ordem: int = 0, ativo: bool = True) -> None:
        self.fontes_de_lead.setdefault(org_id, []).append({"id": str(uuid.uuid5(uuid.UUID(org_id), f"origem:{slug}")), "slug": slug, "label": label,
                                                         "categoria": categoria, "ordem": ordem, "ativo": ativo})

    def origens(self, org_id):
        return [dict(o) for o in self.fontes_de_lead.get(org_id, [])]

    def resolver_imovel(self, org_id, codigo):
        c = str(codigo or "").strip().upper()
        return c if (org_id, c) in self.catalogo else None

    def criar_lead(self, org_id, lead_id, dados):
        row = next((x for x in self.leads if x["id"] == lead_id and x["org_id"] == org_id), None)
        if row is None:
            row = {"id": lead_id, "org_id": org_id, "created_at": dados["criado_em"], "data_entrada": date.fromisoformat(str(dados["data_entrada"])), "origem_slug": dados["origem_slug"],
                   "codigo_imovel": dados.get("imovel_codigo"), "cliente_id": None, "corretor_id": dados.get("corretor_id"), "contato": dados["telefone"],
                   "cliente_nome": dados["nome"]}
            self.leads.append(row)
        if self.falha_anexar:
            return dict(row)
        chave = (org_id, "".join(ch for ch in dados["telefone"] if ch.isdigit()))
        cid = self.pessoa_por_telefone.get(chave)
        if cid is None:
            cid = str(uuid.uuid5(uuid.UUID(org_id), f"pessoa:{chave[1]}"))
            self.pessoa_por_telefone[chave] = cid
            self.adicionar_cliente(org_id, cid, nome=dados["nome"], telefone=dados["telefone"])
        row["cliente_id"] = cid
        return dict(row)

    def adicionar_corretor(self, org_id: str, cid: str, nome: str = "Corretor Teste", ativo: bool = True) -> None:
        self.roster.setdefault(org_id, []).append({"id": cid, "nome": nome, "ativo": ativo})

    def adicionar_imovel(self, org_id: str, codigo: str, titulo: str = "Imóvel de teste", valor_centavos: Optional[int] = None, *, dormitorios: Optional[int] = None,
                         cidade: Optional[str] = None, finalidades: Sequence[str] = (), condominio: Optional[str] = None) -> None:
        self.catalogo[(org_id, codigo)] = {"titulo": titulo, "condominio": condominio, "valor_centavos": valor_centavos, "codigo_norm": codigo.strip().upper(), "dormitorios": dormitorios,
                                           "cidade": cidade, "finalidades": list(finalidades)}

    def adicionar_corretor_do_imovel(self, org_id: str, codigo: str, corretor_id: Optional[str], *, papel: str = "parceiro", principal_origem: Optional[str] = None,
                                     vista_codigo: Optional[str] = None, nome: Optional[str] = None) -> None:
        self.do_imovel.setdefault((org_id, codigo.strip().upper()), []).append(
            {"corretor_id": corretor_id, "vista_corretor_codigo": vista_codigo, "nome": nome, "papel": papel, "principal_origem": principal_origem})

    def corretores_dos_imoveis(self, org_id, canonicos):
        return {c: [dict(r) for r in self.do_imovel[(org_id, c)]] for c in canonicos if (org_id, c) in self.do_imovel}

    def ficha(self, org_id, cliente_ids, lead_ids, canonicos):
        quer = set(lead_ids)
        return {"pessoas": self.pessoas(org_id, cliente_ids),
                "leads": [{"id": x["id"], "created_at": x["created_at"], "qualificacao_form": x.get("qualificacao_form")}
                          for x in self.leads if x["org_id"] == org_id and x["id"] in quer],
                "rotulos": {o["slug"]: o.get("label") for o in self.origens(org_id) if o.get("label")},
                "do_imovel": self.corretores_dos_imoveis(org_id, canonicos)}

    def corretores(self, org_id):
        return sorted((dict(c) for c in self.roster.get(org_id, [])), key=lambda c: c["nome"])

    def vincular_login(self, org_id: str, corretor_id: str, user_id: str) -> None:
        self.logins[(org_id, user_id)] = corretor_id

    def corretor_do_usuario(self, org_id, user_id):
        cid = self.logins.get((org_id, user_id))
        ativo = any(c["id"] == cid and c.get("ativo", True) for c in self.roster.get(org_id, []))
        return cid if ativo else None

    def imoveis(self, org_id, codigos):
        return {c: dict(self.catalogo[(org_id, c)]) for c in codigos if (org_id, c) in self.catalogo}

    def adicionar_cliente(self, org_id: str, cid: str, nome: str = "Pessoa Teste", telefone: Optional[str] = "+5511900000000",
                          email: Optional[str] = None) -> None:
        self.clientes[(org_id, cid)] = {"nome": nome, "telefone": telefone, **({"email": email} if email else {})}

    def leads_pendentes(self, org_id, desde, fontes, limite):
        out = [dict(lead) for lead in self.leads if lead["org_id"] == org_id and lead["origem_slug"] in fontes and lead["created_at"] >= desde
               and lead["data_entrada"] >= desde.date() and (org_id, lead["id"]) not in self.ja_com_caso]
        return sorted(out, key=lambda x: x["created_at"])[:limite]

    def anexar_pessoa(self, org_id, lead):
        if lead["id"] in self.nao_anexa:
            return None
        return lead.get("cliente_id")

    def clientes_existentes(self, org_id, ids):
        return {i for i in ids if (org_id, i) in self.clientes}

    def unificado_para(self, org_id, cliente_id):
        return self.fusoes.get((org_id, cliente_id))

    def pessoas(self, org_id, ids):
        return {i: dict(self.clientes[(org_id, i)]) for i in ids if (org_id, i) in self.clientes}


class SupabaseFontes:
    def __init__(self, client: Any) -> None:
        self.c = client

    def leads_pendentes(self, org_id, desde, fontes, limite):
        return self.c.rpc("pre_venda_leads_pendentes", {"p_org": org_id, "p_desde": desde.isoformat(), "p_fontes": list(fontes), "p_limite": int(limite)}).execute().data or []

    def anexar_pessoa(self, org_id, lead):
        from uuid import UUID

        from app.services import clientes_service

        return clientes_service.attach_lead_now(self.c, UUID(org_id), lead)

    def origens(self, org_id):
        rows = self.c.table("lead_sources").select("id,slug,label,categoria,ordem,ativo").eq("org_id", org_id).limit(1000).execute().data or []
        return [{"id": str(r["id"]), "slug": r["slug"], "label": r.get("label"), "categoria": r.get("categoria"), "ordem": r.get("ordem") or 0,
                 "ativo": bool(r.get("ativo", True))} for r in rows]

    def resolver_imovel(self, org_id, codigo):
        from uuid import UUID

        from noctusai_lib.primitives.exceptions import AppException

        from app.modules.imovel_hub import atendimento_imoveis_service

        try:
            return atendimento_imoveis_service.resolver_codigo_para_lead(self.c, UUID(org_id), codigo)
        except AppException as exc:
            if getattr(exc, "code", "") == "IMOVEL_DESCONHECIDO":
                return None
            raise

    def criar_lead(self, org_id, lead_id, dados):
        """The SAME writers as `POST /api/leads` (`leads_service.create_lead` + `clientes_service.attach_lead_now` + the imóvel link): no second
        person resolution. Idempotent on `lead_id`: an existing row is only re-attached (the attach is the sweep's own idempotent step)."""
        from uuid import UUID

        from app.modules.imovel_hub import atendimento_imoveis_service
        from app.modules.leads.services import leads_service
        from app.modules.vista_saida import registro as vista_saida
        from app.services import clientes_service

        org = UUID(org_id)
        row = leads_service.get_lead(self.c, org, UUID(lead_id))
        novo = row is None
        if novo:
            payload: dict[str, Any] = {"id": lead_id, "data_entrada": dados["data_entrada"], "origem_id": dados["origem_id"], "cliente_nome": dados["nome"],
                                       "contato": dados["telefone"]}
            if dados.get("imovel_codigo"):
                payload["codigo_imovel"] = dados["imovel_codigo"]
            if dados.get("corretor_id"):
                payload["corretor_id"] = dados["corretor_id"]
            row = leads_service.create_lead(self.c, org, payload)
        cliente = clientes_service.attach_lead_now(self.c, org, row)
        if novo:
            atendimento_imoveis_service.vincular_lead_seguro(self.c, org, lead_id=row["id"], contexto="POST /api/assistant/pre-venda/leads")
            vista_saida.registrar_lead_manual(self.c, org_id, row, cliente)
        return {**row, "origem_slug": dados["origem_slug"], "cliente_id": str(cliente) if cliente else None}

    def clientes_existentes(self, org_id, ids):
        ids = sorted(set(ids))
        out: set[str] = set()
        for i in range(0, len(ids), 100):
            rows = self.c.table("clientes").select("id").eq("org_id", org_id).in_("id", ids[i:i + 100]).execute().data or []
            out.update(str(r["id"]) for r in rows)
        return out

    def unificado_para(self, org_id, cliente_id):
        rows = (self.c.table("cliente_merges").select("cliente_id_sobrevivente").eq("org_id", org_id).eq("cliente_id_absorvido", cliente_id)
                .is_("desfeito_em", "null").order("created_at", desc=True).limit(1).execute().data or [])
        return str(rows[0]["cliente_id_sobrevivente"]) if rows else None

    def corretores(self, org_id):
        rows = self.c.table("lead_corretores").select("id,nome,ativo").eq("org_id", org_id).order("nome").limit(1000).execute().data or []
        return [{"id": str(r["id"]), "nome": r.get("nome"), "ativo": bool(r.get("ativo", True))} for r in rows]

    def corretor_do_usuario(self, org_id, user_id):
        rows = (self.c.table("lead_corretores").select("id").eq("org_id", org_id).eq("user_id", user_id).eq("ativo", True).limit(1).execute().data or [])
        return str(rows[0]["id"]) if rows else None

    def imoveis(self, org_id, codigos):
        codigos = sorted({c for c in codigos if c})
        out: dict[str, dict[str, Any]] = {}
        nomes = condominio_nomes.nomes_por_codigo(self.c, org_id, codigos)
        for i in range(0, len(codigos), 100):
            rows = (self.c.table("imoveis").select("codigo,codigo_norm,titulo,empreendimento,valor_venda,valor_locacao,dormitorios,cidade,finalidades")
                    .eq("org_id", org_id).in_("codigo", codigos[i:i + 100]).execute().data or [])
            for r in rows:
                valor = r.get("valor_venda") or r.get("valor_locacao")
                out[str(r["codigo"])] = {"titulo": r.get("titulo"), "condominio": condominio_nomes.condominio_de(str(r["codigo"]), r.get("empreendimento"), nomes),
                                         "valor_centavos": int(round(float(valor) * 100)) if valor is not None else None,
                                         "codigo_norm": r.get("codigo_norm") or str(r["codigo"]).strip().upper(), "dormitorios": r.get("dormitorios"),
                                         "cidade": r.get("cidade"), "finalidades": list(r.get("finalidades") or [])}
        return out

    def corretores_dos_imoveis(self, org_id, canonicos):
        canonicos = sorted({c for c in canonicos if c})
        out: dict[str, list[dict[str, Any]]] = {}
        for i in range(0, len(canonicos), 100):
            rows = (self.c.table("imovel_corretores").select("codigo_canonical,corretor_id,vista_corretor_codigo,nome,papel,principal_origem")
                    .eq("org_id", org_id).eq("ativo", True).in_("codigo_canonical", canonicos[i:i + 100]).execute().data or [])
            for r in rows:
                out.setdefault(str(r["codigo_canonical"]), []).append({"corretor_id": str(r["corretor_id"]) if r.get("corretor_id") else None,
                                                                       "vista_corretor_codigo": r.get("vista_corretor_codigo"), "nome": r.get("nome"),
                                                                       "papel": r.get("papel"), "principal_origem": r.get("principal_origem")})
        return out

    def ficha(self, org_id, cliente_ids, lead_ids, canonicos):
        ids = sorted({str(i) for i in lead_ids if i})

        def ler_leads() -> list[dict[str, Any]]:
            leads: list[dict[str, Any]] = []
            for k in range(0, len(ids), 100):
                leads += (self.c.table("leads").select("id,created_at,qualificacao_form").eq("org_id", org_id).in_("id", ids[k:k + 100]).execute().data or [])
            return leads
        # Four independent reads (the leads, the person, the origin labels, the property's captadores): at the same time, not one after the other.
        leads, pessoas, origens, do_imovel = run_parallel(ler_leads, lambda: self.pessoas(org_id, cliente_ids), lambda: self.origens(org_id),
                                                          lambda: self.corretores_dos_imoveis(org_id, canonicos))
        return {"pessoas": pessoas, "leads": leads, "rotulos": {o["slug"]: o.get("label") for o in origens if o.get("label")}, "do_imovel": do_imovel}

    def pessoas(self, org_id, ids):
        ids = sorted({i for i in ids if i})
        out: dict[str, dict[str, Any]] = {}
        for i in range(0, len(ids), 100):
            rows = self.c.table("clientes").select("id,nome,email,chave_canonica,chave_tipo").eq("org_id", org_id).in_("id", ids[i:i + 100]).execute().data or []
            for r in rows:
                out[str(r["id"])] = {"nome": r.get("nome"), "telefone": r["chave_canonica"] if r.get("chave_tipo") == "telefone" else None,
                                     "email": r.get("email") or (r["chave_canonica"] if r.get("chave_tipo") == "email" else None)}
        return out
