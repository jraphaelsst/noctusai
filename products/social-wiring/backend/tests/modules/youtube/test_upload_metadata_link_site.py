"""The YouTube description opens with the listing's link on the org's own site (owner 2026-12-23)."""
from __future__ import annotations

from typing import Any

from app.modules.youtube.services.upload_metadata import link_site_do_imovel

ORG = "fd169d29-4d0a-4b04-9a5e-25e69407614d"


class _Q:
    def __init__(self, rows: list[dict[str, Any]]):
        self._rows = rows

    def select(self, *_a: Any, **_k: Any) -> "_Q":
        return self

    def eq(self, *_a: Any, **_k: Any) -> "_Q":
        return self

    def execute(self) -> Any:
        return type("R", (), {"data": self._rows})()


class _Client:
    def __init__(self, rows: list[dict[str, Any]]):
        self._rows = rows

    def schema(self, _name: str) -> "_Client":
        return self

    def table(self, _name: str) -> _Q:
        return _Q(self._rows)


def _perfil(site: str) -> list[dict[str, Any]]:
    return [{"org_id": ORG, "secao": "perfil_whatsapp", "versao": 1, "updated_at": None,
             "dados": {"site": site, "link_imovel": "{site}/imovel/{codigo}"}}]


def test_link_site_is_the_listing_page_on_the_org_site():
    link = link_site_do_imovel(_Client(_perfil("https://oneconsultoriaimobiliaria.com.br")), ORG, "ONE11253")
    assert link == "https://oneconsultoriaimobiliaria.com.br/imovel/ONE11253"


def test_no_site_saved_means_no_link():
    assert link_site_do_imovel(_Client(_perfil("")), ORG, "ONE11253") is None
