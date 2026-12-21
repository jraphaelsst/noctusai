"""The scene of the `vista_saida` tests: our tables on the validating mock, the Fake outbox store, the Fake Vista. Synthetic people only.

`mudar` plays the capture trigger of migration 429 (the real one is proven on Postgres in `test_migration.py`)."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import uuid4

from noctusai_lib.domain.outbox import build_outbox_store
from noctusai_lib.domain.outbox.store import T_EVENTS, T_MENSAGENS
from noctusai_lib.integrations.vista import FakeVistaAdapter
from noctusai_lib.testing import MockSupabaseClient

from app.modules.leads.services import vista_clientes_sync as sync
from app.modules.vista_saida import registro, scheduler
from app.modules.vista_saida.servico import Ponte

ORG, OUTRA = str(uuid4()), str(uuid4())
DONO = str(uuid4())
ANA, BIA = str(uuid4()), str(uuid4())
SITE, INDICACAO, ZAP = str(uuid4()), str(uuid4()), str(uuid4())
VISTA_ANA = {"Codigo": "100", "Nome": "Ana Souza", "Celular": "(11) 99999-0001", "EmailResidencial": "ana@x.com", "Profissao": "Engenheira",
             "EnderecoResidencial": "Rua A", "EnderecoNumero": "10", "CidadeResidencial": "São Paulo", "UFResidencial": "SP", "Observacoes": "Cliente antiga"}


class Cena:
    def __init__(self, modo: Optional[str] = registro.LIGADA, *, vista: Optional[list[dict]] = None, adapter: Any = None) -> None:
        self.db = MockSupabaseClient().schema("social_wiring")
        agora = datetime.now(timezone.utc)
        self.db.set_table_data("clientes", [{
            "id": ANA, "org_id": ORG, "nome": "Ana", "nome_completo": "Ana Souza", "celular": "+5511999990001", "email": "ana@x.com", "email_origem": "manual",
            "profissao": "Engenheira", "profissao_origem": "manual", "endereco_logradouro": "Rua A", "endereco_numero": "10", "endereco_cidade": "São Paulo",
            "endereco_uf": "SP", "endereco_origem": "manual", "chave_canonica": "+5511999990001", "chave_tipo": "telefone", "ativo": True,
            "updated_at": (agora - timedelta(days=2)).isoformat()}])
        self.db.set_table_data("vista_cliente_links", [{
            "id": str(uuid4()), "org_id": ORG, "cliente_id": ANA, "vista_codigo": "100", "casado_por": "telefone", "campos_preenchidos": [], "flags": {},
            "created_at": (agora - timedelta(days=30)).isoformat(), "ultima_sync_em": (agora - timedelta(days=30)).isoformat()}])
        for t in ("vista_cliente_avisos", "vista_saida_mudancas", "vista_saida_eventos", "vista_saida_verificacoes", "imoveis", "leads", "vista_clientes_sync_estado", "vista_divergencias_config"):
            self.db.set_table_data(t, [])
        self.db.set_table_data("vista_saida_config", [{"org_id": ORG, "modo": modo, "modo_desde": (agora - timedelta(days=1)).isoformat(), "corretor_padrao_vista": "16",
                                                        "corretor_existente": "manter"}] if modo else [])
        self.db.set_table_data("lead_sources", [
            {"id": SITE, "org_id": ORG, "slug": "site", "label": "Site", "categoria": "direto"},
            {"id": INDICACAO, "org_id": ORG, "slug": "indicacao", "label": "Indicação", "categoria": "direto"},
            {"id": ZAP, "org_id": ORG, "slug": "zap", "label": "Zap", "categoria": "portal"}])
        self.vista = adapter or FakeVistaAdapter(clientes=[dict(c) for c in (vista if vista is not None else [VISTA_ANA])])
        self.store = build_outbox_store(registro.OUTBOX_CFG, use_fake=True)
        self.pedidos_de_adapter: list[str] = []
        #: `(org, stopped, without broker)` per notice to the owners
        self.notificacoes: list[tuple] = []
        self.relogio = [agora + timedelta(seconds=5)]
        self.ponte = Ponte(self.db, store=self.store, adapter_for_org=self._adapter, clock=lambda: self.relogio[0],
                           notificar=lambda *a: self.notificacoes.append(a))

    def _adapter(self, org_id: str) -> Any:
        self.pedidos_de_adapter.append(org_id)
        return self.vista

    # -- what people do ------------------------------------------------------------------------------------------------

    def mudar(self, cliente_id: str = ANA, *, org: str = ORG, automatico: bool = False, quando: Optional[datetime] = None, origem: Optional[str] = "manual", **campos: Any) -> None:
        atual = dict(self.linhas("clientes", id=cliente_id)[0])
        patch = dict(campos)
        for c in campos:
            if c in sync.PROVENIENCIA:
                patch[sync.PROVENIENCIA[c][0]] = origem
        self.db.table("clientes").update(patch).eq("id", cliente_id).execute()
        modo = registro.ler_modo(self.db, org)
        if modo != registro.DESLIGADA:
            self.db.table("vista_saida_mudancas").insert({
                "id": str(uuid4()), "org_id": org, "tipo": "cliente", "cliente_id": cliente_id, "lead_id": None, "modo": modo, "campos": sorted(campos),
                "antes": {c: atual.get(c) for c in campos}, "automatico": automatico, "created_at": (quando or datetime.now(timezone.utc)).isoformat(),
                "processada_em": None, "resultado": None}).execute()

    def lead(self, org: str = ORG, **kw: Any) -> dict:
        row = {"id": str(uuid4()), "org_id": org, "cliente_nome": "Caio Lima", "contato": "11 98888-0002", "contato_norm": "+5511988880002",
               "contato_tipo": "telefone", "codigo_imovel": "ONE100", "transacao": "venda", "origem_id": INDICACAO,
               "created_at": datetime.now(timezone.utc).isoformat(), **kw}
        self.db.table("leads").insert(row).execute()
        return row

    def tick(self, minutos: int = 0) -> dict[str, int]:
        """One worker run."""
        self.relogio[0] += timedelta(minutes=minutos)
        return scheduler.run(self.ponte, agora=self.relogio[0])

    # -- what we look at -----------------------------------------------------------------------------------------------

    def linhas(self, tabela: str, **eq: Any) -> list[dict]:
        return [r for r in self.db.table(tabela).select("*").execute().data if all(r.get(k) == v for k, v in eq.items())]

    def mensagens(self, org: str = ORG) -> list[dict]:
        return self.store.tables.select(T_MENSAGENS, org, order=[("created_at", False)])

    def eventos(self, org: str = ORG) -> list[dict]:
        return self.store.tables.select(T_EVENTS, org, order=[("created_at", False)])

    def itens(self, situacao: Optional[str] = None, org: str = ORG) -> list[dict]:
        return self.ponte.itens(org, situacao, 100)

    def resultados(self) -> list[str]:
        return [r["resultado"] for r in self.linhas("vista_saida_mudancas")]

    @property
    def enviados(self) -> list[tuple[str, dict]]:
        """`[(code, fields)]` written to Vista, without the note."""
        return [(c, {k: v for k, v in f.items() if k != "Observacoes"}) for c, f in self.vista.clientes_atualizados]


def sincronizar(cena: Cena, **kw: Any) -> dict:
    return asyncio.run(sync.sincronizar(cena.db, cena.vista, ORG, dry_run=False, modo="refazer", **kw))
