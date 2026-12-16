"""The chaveiro's printed documents: the termo (withdrawal / handover to the owner) and the key labels.

* **Termo** -- built from the key, the person and the moment; the person signs it ON SCREEN (a drawn signature,
  PNG). The text is ONE function (:func:`termo_paragrafos`): the preview the screen shows before signing and the
  PDF stored with the event are the same words. PDF through the seed's ONE HTML->PDF call site
  (``noctusai_lib.integrations.documents.html_pdf.render_html_pdf``: nothing fetched, failure raises); the
  signature travels as a ``data:`` URI, never a URL.
* **Labels** -- one per key: the reference (CH-000123), the imóvel code, the key type and a QR code that opens the
  key's page (``<product url>/chaveiro/<referencia>``). Drawn with reportlab (already the PDF engine underneath
  xhtml2pdf -- its QR widget needs no new dependency). ``a4``: a 3x8 sheet of 70x37 mm labels; ``rolo``: one
  62x30 mm label per page (label printers).
"""
from __future__ import annotations

import base64
import binascii
import html
import io
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Sequence
from zoneinfo import ZoneInfo

from noctusai_lib.integrations.documents.html_pdf import cp1252_safe, render_html_pdf
from noctusai_lib.primitives.exceptions import ValidationError_

TZ = ZoneInfo("America/Sao_Paulo")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_DATA_URL_PREFIX = "data:image/png;base64,"

TIPO_CHAVE_ROTULO = {
    "porta": "Porta", "portao": "Portão", "apartamento": "Apartamento", "controle_remoto": "Controle remoto",
    "cadeado": "Cadeado", "tag": "Tag / cartão", "outra": "Chave",
}
PAPEL_ROTULO = {
    "corretor": "corretor(a) da imobiliária", "corretor_parceiro": "corretor(a) parceiro(a)",
    "proprietario": "proprietário(a) do imóvel", "novo_proprietario": "novo(a) proprietário(a) do imóvel",
}


@dataclass(frozen=True)
class DadosTermo:
    acao: str  # retirar | entregar_proprietario
    referencia: str
    tipo_chave: str
    descricao: Optional[str]
    codigo_imovel: str
    portador_tipo: str
    portador_nome: str
    portador_cpf: Optional[str]
    portador_creci: Optional[str]
    imobiliaria: Optional[str]
    finalidade: Optional[str]
    momento: datetime


def formatar_cpf(cpf: Optional[str]) -> Optional[str]:
    if not cpf or len(cpf) != 11:
        return cpf
    return f"{cpf[:3]}.{cpf[3:6]}.{cpf[6:9]}-{cpf[9:]}"


def mascarar_cpf(cpf: Optional[str]) -> Optional[str]:
    """`***.456.789-**` -- the only CPF form a list or a history line ever shows (LGPD)."""
    if not cpf or len(cpf) != 11:
        return None
    return f"***.{cpf[3:6]}.{cpf[6:9]}-**"


def _quando(momento: datetime) -> str:
    local = momento.astimezone(TZ)
    return local.strftime("%d/%m/%Y às %H:%M")


def termo_titulo(acao: str) -> str:
    return "Termo de entrega de chave ao proprietário" if acao == "entregar_proprietario" else "Termo de retirada de chave"


def termo_paragrafos(d: DadosTermo) -> list[str]:
    """The termo's words (preview and PDF alike)."""
    quem = d.portador_nome
    if d.portador_cpf:
        quem += f", CPF {formatar_cpf(d.portador_cpf)}"
    if d.portador_creci:
        quem += f", CRECI {d.portador_creci}"
    papel = PAPEL_ROTULO.get(d.portador_tipo, "portador(a)")
    casa = d.imobiliaria or "a imobiliária"
    chave = f"{d.referencia} ({TIPO_CHAVE_ROTULO.get(d.tipo_chave, 'Chave')}"
    chave += f" — {d.descricao})" if d.descricao else ")"
    if d.acao == "entregar_proprietario":
        corpo = (f"Eu, {quem}, na qualidade de {papel}, declaro ter recebido de {casa}, nesta data, a chave abaixo "
                 f"identificada, encerrando a guarda dela pela imobiliária.")
    else:
        corpo = (f"Eu, {quem}, na qualidade de {papel}, declaro ter retirado de {casa}, nesta data, a chave abaixo "
                 f"identificada. Comprometo-me a guardá-la com cuidado, a não fazer cópias, a não entregá-la a "
                 f"terceiros e a devolvê-la ao escritório assim que concluída a finalidade da retirada, "
                 f"respondendo por seu extravio ou uso indevido enquanto estiver comigo.")
    linhas = [
        corpo,
        f"Chave: {chave}",
        f"Imóvel: {d.codigo_imovel}",
    ]
    if d.finalidade:
        linhas.append(f"Finalidade: {d.finalidade}")
    linhas.append(f"Data e hora: {_quando(d.momento)}")
    return linhas


def png_da_assinatura(data_url: str) -> bytes:
    """The drawn signature's PNG bytes, refusing anything that is not a PNG data URL (422, never a crash)."""
    if not data_url.startswith(_DATA_URL_PREFIX):
        raise ValidationError_("A assinatura precisa ser desenhada na tela.", field="assinatura_png")
    try:
        raw = base64.b64decode(data_url[len(_DATA_URL_PREFIX):], validate=True)
    except (binascii.Error, ValueError):
        raise ValidationError_("A assinatura não pôde ser lida. Assine de novo.", field="assinatura_png") from None
    if not raw.startswith(PNG_MAGIC) or len(raw) < 64:
        raise ValidationError_("A assinatura não pôde ser lida. Assine de novo.", field="assinatura_png")
    return raw


def termo_pdf(d: DadosTermo, assinatura_png: bytes) -> bytes:
    """The signed termo as a PDF (the signature embedded as a data URI; nothing is fetched)."""
    esc = lambda s: html.escape(cp1252_safe(s))  # noqa: E731
    corpo = "".join(f"<p>{esc(p)}</p>" for p in termo_paragrafos(d))
    img = base64.b64encode(assinatura_png).decode("ascii")
    doc = f"""<html><head><meta charset="utf-8"><style>
@page {{ size: a4 portrait; margin: 2.5cm; }}
body {{ font-family: Helvetica; font-size: 11pt; line-height: 1.5; }}
h1 {{ font-size: 15pt; text-align: center; margin-bottom: 18pt; }}
p {{ margin: 0 0 8pt 0; }}
.assinatura {{ margin-top: 28pt; text-align: center; }}
.linha {{ border-top: 1px solid #000; width: 9cm; margin: 0 auto; padding-top: 4pt; }}
.rodape {{ margin-top: 30pt; font-size: 8pt; color: #555; }}
</style></head><body>
<h1>{esc(termo_titulo(d.acao))}</h1>
{corpo}
<div class="assinatura"><img src="data:image/png;base64,{img}" width="240" height="90"/>
<div class="linha">{esc(d.portador_nome)}</div></div>
<p class="rodape">Assinado na tela do sistema em {esc(_quando(d.momento))}. Chave {esc(d.referencia)} — imóvel {esc(d.codigo_imovel)}.</p>
</body></html>"""
    return render_html_pdf(doc)


@dataclass(frozen=True)
class Etiqueta:
    referencia: str
    codigo_imovel: str
    tipo_chave: str
    url: str


def etiquetas_pdf(etiquetas: Sequence[Etiqueta], *, formato: str = "a4") -> bytes:
    """The labels as one PDF (``a4`` sheet 3x8 of 70x37 mm, or ``rolo``: one 62x30 mm label per page)."""
    from reportlab.graphics import renderPDF
    from reportlab.graphics.barcode.qr import QrCodeWidget
    from reportlab.graphics.shapes import Drawing
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    if not etiquetas:
        raise ValidationError_("Escolha ao menos uma chave para imprimir a etiqueta.")
    buf = io.BytesIO()
    if formato == "rolo":
        largura, altura, cols, linhas, margem_x, margem_y = 62 * mm, 30 * mm, 1, 1, 0, 0
        pagina = (largura, altura)
    else:
        largura, altura, cols, linhas = 70 * mm, 37 * mm, 3, 8
        pagina = A4
        margem_x = (A4[0] - cols * largura) / 2
        margem_y = (A4[1] - linhas * altura) / 2
    c = canvas.Canvas(buf, pagesize=pagina, invariant=1)
    c.setTitle("Etiquetas de chaves")
    por_pagina = cols * linhas
    for i, e in enumerate(etiquetas):
        if i and i % por_pagina == 0:
            c.showPage()
        pos = i % por_pagina
        x = margem_x + (pos % cols) * largura
        y = pagina[1] - margem_y - (pos // cols + 1) * altura
        lado = altura - 6 * mm
        qr = QrCodeWidget(e.url)
        bx0, by0, bx1, by1 = qr.getBounds()
        desenho = Drawing(lado, lado, transform=[lado / (bx1 - bx0), 0, 0, lado / (by1 - by0), 0, 0])
        desenho.add(qr)
        renderPDF.draw(desenho, c, x + 3 * mm, y + 3 * mm)
        tx = x + lado + 5 * mm
        c.setFont("Helvetica-Bold", 13)
        c.drawString(tx, y + altura - 11 * mm, cp1252_safe(e.referencia))
        c.setFont("Helvetica", 10)
        c.drawString(tx, y + altura - 17 * mm, cp1252_safe(f"Imóvel {e.codigo_imovel}"))
        c.drawString(tx, y + altura - 22 * mm, cp1252_safe(TIPO_CHAVE_ROTULO.get(e.tipo_chave, "Chave")))
    c.save()
    return buf.getvalue()


__all__ = [
    "DadosTermo",
    "Etiqueta",
    "PAPEL_ROTULO",
    "TIPO_CHAVE_ROTULO",
    "etiquetas_pdf",
    "formatar_cpf",
    "mascarar_cpf",
    "png_da_assinatura",
    "termo_paragrafos",
    "termo_pdf",
    "termo_titulo",
]
