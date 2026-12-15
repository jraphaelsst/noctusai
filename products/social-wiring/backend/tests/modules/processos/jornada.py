"""Drivers shared by the rev6 suites: build the request a screen would build from a `passos_possiveis` item (`pede`), and walk a sale.

A listed, non-blocked item MUST be accepted when sent with exactly what its `pede` asks -- that is the property the rev5 UI broke. The
builder below uses ONLY what the item says (key, type, where it goes, options, default): no knowledge of the pack.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional

from .conftest import GILSON, ORG, composicao_a_vista, composicao_financiada

HOJE_FIXO = date(2026, 12, 7)


def fx(dias: int = 0, hoje: date = HOJE_FIXO) -> str:
    """A date relative to the FIXED clock of the golden worlds (never the real today: the goldens must not change tomorrow)."""
    return (hoje + timedelta(days=dias)).isoformat()


def valor_para(entrada: dict[str, Any], *, forma: str, municipio: str = "sao_paulo", hoje: date = HOJE_FIXO) -> Any:
    tipo, chave = entrada["tipo"], entrada["chave"]
    if "padrao" in entrada:
        return entrada["padrao"]
    if chave == "forma":
        return forma
    if tipo == "composicao":
        return composicao_financiada() if forma in ("financiado", "fgts") else composicao_a_vista()
    if tipo == "enum":
        return entrada["opcoes"][0]["valor"]
    if tipo == "valor":
        return 1_500_000
    if tipo == "data":
        return fx(10, hoje) if chave in ("nova_validade", "prazo_legal_override") else fx(0, hoje)
    if tipo == "inteiro":
        return 1
    if tipo == "booleano":
        return True
    if tipo == "texto":
        return municipio if chave == "itbi_municipio" else f"Texto de {chave}"
    raise AssertionError(f"tipo desconhecido no pede: {tipo}")


def corpo_do_item(item: dict[str, Any], versao: int, *, forma: str = "financiado", opcionais: bool = True, hoje: date = HOJE_FIXO) -> dict[str, Any]:
    corpo: dict[str, Any] = {"expected_version": versao}
    if item["trilha"] is not None:
        corpo["trilha"] = item["trilha"]
    for e in item["pede"]:
        if not e["obrigatorio"] and not opcionais:
            continue
        v = valor_para(e, forma=forma, hoje=hoje)
        if e["onde"] == "data":
            corpo.setdefault("data", {})[e["chave"]] = v
        else:                                              # `motivo` and `raiz`: both a key of the body, named by `chave`
            corpo[e["chave"]] = v
    return corpo


class Jornada:
    """One sale through the real HTTP app, the way the screens drive it: read `passos_possiveis`, send an item, read the new view."""

    def __init__(self, mundo: Any, pid: str, forma: str = "financiado") -> None:
        self.m, self.pid, self.forma = mundo, pid, forma

    def ficha(self, user: str = GILSON) -> dict[str, Any]:
        r = self.m.get(f"/{self.pid}", user)
        assert r.status_code == 200, r.text
        return r.json()["data"]

    def passos(self, user: str = GILSON) -> list[dict[str, Any]]:
        r = self.m.get(f"/{self.pid}" if user in (GILSON,) or self._staff(user) else f"/{self.pid}/status", user)
        assert r.status_code == 200, r.text
        return r.json()["data"]["passos_possiveis"]

    def _staff(self, user: str) -> bool:
        return self.m.identidade.membro(ORG, user)["papel"] != "corretor"

    def item(self, comando: str, user: str = GILSON, trilha: Optional[str] = None) -> dict[str, Any]:
        achados = [i for i in self.passos(user) if i["comando"] == comando and (trilha is None or i["trilha"] == trilha)]
        assert achados, f"{comando} nao esta em passos_possiveis: {[i['comando'] for i in self.passos(user)]}"
        return achados[0]

    def enviar(self, comando: str, user: str = GILSON, *, trilha: Optional[str] = None, corpo_extra: Optional[dict[str, Any]] = None,
               opcionais: bool = True, **kw: Any):
        it = self.item(comando, user, trilha)
        assert it["bloqueado"] is None, f"{comando} esta bloqueado: {it['bloqueado']}"
        versao = self.m.servico.carregar(ORG, self.pid).versao
        corpo = corpo_do_item(it, versao, forma=self.forma, opcionais=opcionais, hoje=self.m.servico.hoje())
        corpo.update(corpo_extra or {})
        return self.m.post(f"/{self.pid}/comandos/{comando}", corpo, user, **kw)

    def ok(self, comando: str, user: str = GILSON, **kw: Any) -> dict[str, Any]:
        r = self.enviar(comando, user, **kw)
        assert r.status_code == 200, f"{comando}: {r.status_code} {r.text}"
        return r.json()["data"]

    # -- the contract is FILES

    def enviar_arquivo_do_contrato(self, user: str = GILSON, nome: str = "contrato.pdf", cap: Any = None) -> dict[str, Any]:
        self.m.documentar(self.pid)                      # a contract only enters the system with the documents of the sale in it (2026-12-14)
        dados = b"%PDF-1.4 contrato " + nome.encode()
        r = self.m.post(f"/{self.pid}/documentos/uploads", {"parte": "venda", "tipo": "contrato", "nome": nome, "mime": "application/pdf",
                                                            "tamanho_bytes": len(dados), "trilha": "contrato"}, user)
        assert r.status_code == 201, r.text
        if cap:
            cap("doc_uploads", r)
        doc = r.json()["data"]["documento_id"]
        assert self.m.chamar("PUT", f"/{self.pid}/documentos/{doc}/conteudo", user, raw=dados, headers={"Content-Type": "application/pdf"}).status_code == 200
        r = self.m.post(f"/{self.pid}/documentos/{doc}/confirmar", {}, user)
        assert r.status_code == 200, r.text
        if cap:
            cap("doc_confirmar", r)
        versao = self.m.servico.carregar(ORG, self.pid).versao
        r = self.m.post(f"/{self.pid}/minuta/versoes", {"documento_id": doc, "expected_version": versao}, user)
        assert r.status_code == 201, r.text
        if cap:
            cap("minuta_versoes", r)
        return r.json()["data"]

    # -- walk

    def um_passo_feliz(self, user: str = GILSON) -> Optional[str]:
        """Take the likeliest unblocked step; returns its command, None when nothing is left to do."""
        from app.modules.processos.passos import CAMINHO_FELIZ, SEM_VERSAO

        itens = self.passos(user)
        for it in itens:
            if it["comando"] == "processo_encerrado" and it["bloqueado"] is None:
                self.ok("processo_encerrado", user)
                return "processo_encerrado"
        for it in itens:
            if it["trilha"] and it["comando"] in CAMINHO_FELIZ.get(it["trilha"], ()):
                if it["bloqueado"] == SEM_VERSAO:
                    self.enviar_arquivo_do_contrato(user)
                    return "contrato_versao_gerada"
                if it["bloqueado"] is None:
                    self.ok(it["comando"], user, trilha=it["trilha"])
                    return it["comando"]
        return None

    def ate_encerrar(self, limite: int = 120) -> list[str]:
        feitos: list[str] = []
        for _ in range(limite):
            f = self.um_passo_feliz()
            if f is None:
                break
            feitos.append(f)
            if f == "processo_encerrado":
                return feitos
        raise AssertionError(f"a venda nao chegou a encerrado: {feitos[-6:]}")
