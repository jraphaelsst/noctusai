"""`VistaSim` -- a stateful MockTransport `/imoveis/detalhes` + `/imoveis/videos` that answers like the live One tenant did in the
NON-mutating probes of 2026-12-16 (vista.md § Video relation, probe table):

- POST `fields={"Video": "<bare id>"}` -> 400 `O video 0 informado (<id>) não é uma URL válida.`
- POST whose `fields` carry no `Video`/`Videos` key (`{"video1": ...}` or a list) -> 200 `{"status":200,"message":"Ok","Codigo":...}`,
  NOTHING created.
- PUT without `codigo_video` (or with `video=`) -> 400 `Você deve informar o código do vídeo`.
- PUT with a `VideoCodigo` field -> 400 `Os campos informados: VideoCodigo são inválidos`.
- PUT naming an entry that does not exist (`999999`, `abc`) -> 200 `{"status":200,"message":"Ok"}`, nothing changed.
- PUT `codigo_video` is matched against ONE key of the entry, `chave_put`: `"VideoCodigo"` by default (prod 2026-12-16 22:57 UTC,
  ONE8048: `codigo_video=11458` -- the entry's tenant `Codigo` -- answered Ok and changed nothing, exactly like `999999`); pass
  `chave_put="Codigo"` to model the other reading. Any other value is a silent 200 no-op.
- `silencioso=True` = prod evidence 2 (ONE11066 / ONE10520): a POST with the full URL answered with no error, relation read `[]`.
- `atraso_leituras=N` = prod 2026-12-17 18:41 UTC (ONE8048): Vista's relation read is EVENTUALLY consistent after a write -- the N
  `GET /imoveis/detalhes` that follow a POST/PUT still show the relation as it was before it; the (N+1)th shows the write.
- Waits never sleep: the client gets `dormir=self._dormir`, which records each wait in `esperas`.
"""
from __future__ import annotations

import copy
import json
from typing import Any, Optional

import httpx

from noctusai_lib.integrations.vista.client import VistaClient

KEY = "0123456789abcdef0123456789ab644c"


class VistaSim:
    """A stateful `/imoveis/detalhes` + `/imoveis/videos` that answers like the live tenant did (module docstring).
    `silencioso=True` = prod evidence 2: a well-formed POST answers Ok and creates nothing."""

    def __init__(self, codigo: str, relacao: dict[str, dict], *, silencioso: bool = False, put_ignora: bool = False,
                 post_corpo: Optional[dict] = None, post_status: int = 200, root: Optional[dict] = None,
                 root_put: Optional[httpx.Response] = None, chave_put: str = "VideoCodigo",
                 atraso_leituras: int = 0) -> None:
        self.codigo = codigo
        self.relacao = relacao
        self.silencioso = silencioso
        self.put_ignora = put_ignora
        self.post_corpo = post_corpo
        self.post_status = post_status
        self.root = root or {}
        self.root_put = root_put
        self.chave_put = chave_put
        self.seen: list[httpx.Request] = []
        self.atraso_leituras = atraso_leituras
        self._defasadas = 0  # reads left that still show `_antiga` (the pre-write relation)
        self._antiga: dict[str, dict] = {}
        self.esperas: list[float] = []

    async def _dormir(self, segundos: float) -> None:
        self.esperas.append(segundos)

    def _antes_de_escrever(self) -> None:
        if self.atraso_leituras and not self._defasadas:
            self._antiga = copy.deepcopy(self.relacao)
        self._defasadas = self.atraso_leituras

    def _ok(self, **extra: Any) -> httpx.Response:
        return httpx.Response(200, text=json.dumps({"status": 200, "message": "Ok", **extra}))

    def _erro(self, status: int, msg: str) -> httpx.Response:
        return httpx.Response(status, text=json.dumps({"status": status, "message": msg}))

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.seen.append(request)
        p = request.url.params
        if request.url.path == "/imoveis/detalhes":
            if request.method == "GET":
                relacao = self.relacao
                if self._defasadas:
                    self._defasadas -= 1
                    relacao = self._antiga
                return httpx.Response(200, text=json.dumps({"Codigo": self.codigo, **self.root, "Video": relacao or []}))
            if self.root_put is not None:
                return self.root_put
            self.root.update(json.loads(p["cadastro"])["fields"])
            return self._ok(Codigo=self.codigo)
        fields = json.loads(p["cadastro"])["fields"]
        self._antes_de_escrever()
        if request.method == "POST":
            if not isinstance(fields, dict) or not ({"Video", "Videos"} & set(fields)):
                return self._ok(Codigo=self.codigo)  # live P5/P7: Ok, nothing created
            itens = fields["Videos"] if "Videos" in fields else [fields]
            for i, item in enumerate(itens):
                if not str(item.get("Video", "")).startswith("http"):
                    return self._erro(400, f"O video {i} informado ({item.get('Video')}) não é uma URL válida.")
            if self.post_corpo is not None:
                return httpx.Response(self.post_status, text=json.dumps(self.post_corpo))
            if not self.silencioso:
                for item in itens:
                    seq = str(len(self.relacao) + 1)
                    vid = str(item["Video"]).rsplit("v=", 1)[-1]
                    self.relacao[seq] = {"Codigo": str(20000 + len(self.relacao)), "VideoCodigo": seq, "Video": vid,
                                         "Tipo": "youtube", "Destaque": item.get("Destaque", "Nao"),
                                         "ExibirNoSite": item.get("ExibirNoSite", "Sim")}
            return self._ok(Codigo=self.codigo)
        # PUT
        if "codigo_video" not in p:
            return self._erro(400, "Você deve informar o código do vídeo")
        invalidos = [k for k in fields if k not in ("Destaque", "ExibirNoSite", "DescricaoWeb")]
        if invalidos:
            return self._erro(400, f"Os campos informados: {', '.join(invalidos)} são inválidos")
        for entrada in self.relacao.values():
            if str(entrada.get(self.chave_put)) == p["codigo_video"] and not self.put_ignora:
                entrada.update(fields)
        return self._ok()  # live Q2/Q4: Ok even when no entry matched

    def client(self) -> VistaClient:
        return VistaClient("https://t-rest.vistahost.com.br", KEY, http_client=httpx.AsyncClient(transport=httpx.MockTransport(self.handler)),
                           dormir=self._dormir)

    def adapter(self):
        from noctusai_lib.integrations.vista.real import VistaRESTAdapter

        return VistaRESTAdapter(base_url="https://t-rest.vistahost.com.br", api_key=KEY,
                                http_client=httpx.AsyncClient(transport=httpx.MockTransport(self.handler)), dormir=self._dormir)

    def chamadas(self) -> list[tuple[str, str]]:
        return [(r.method, r.url.path) for r in self.seen]
