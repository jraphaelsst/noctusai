"""Renderings of a frozen report payload: a short text (WhatsApp), an HTML mail body, an xlsx workbook and a PDF.

Pure functions of the payload (so the same run always renders the same file). The workbook is built with ``openpyxl`` (already a
dependency of the importer); the PDF goes through the seed ``render_html_pdf`` (HTML -> PDF) — the one PDF door of the platform.
No customer data is in a payload (only counts, sums and property codes), so none is in any rendering.
"""
from __future__ import annotations

import html
import io
from typing import Any, Optional

_SEM = "—"


def moeda(centavos: Optional[int]) -> str:
    if centavos is None:
        return _SEM
    reais, cent = divmod(abs(int(centavos)), 100)
    texto = f"{reais:,}".replace(",", ".") + f",{cent:02d}"
    return f"-R$ {texto}" if centavos < 0 else f"R$ {texto}"


def _pct(valor: Optional[float]) -> str:
    return _SEM if valor is None else f"{valor:+.1f}%".replace(".", ",")


def _rotulo_kind(kind: str) -> str:
    return {"semanal": "semanal", "mensal": "mensal", "personalizado": "personalizado"}.get(kind, kind)


def titulo(run: dict[str, Any]) -> str:
    p = run["payload"]["periodo"]
    return f"Relatório de leads {_rotulo_kind(p['kind'])} — {p['rotulo']}"


def texto_resumo(run: dict[str, Any], link: str) -> str:
    """The WhatsApp text: a few lines of totals and the link. Never a name, phone or value of one deal."""
    p = run["payload"]
    leads, vendas = p["leads"], p["vendas"]
    linhas = [
        f"{titulo(run)}",
        f"Leads: {leads['total']} ({_pct(leads['var_anterior_pct'])} vs período anterior)",
        f"Vendas: {vendas['vendas']} · VGV {moeda(vendas['valor_centavos'])}",
    ]
    top = (leads.get("por_canal") or [None])[0]
    if top:
        linhas.append(f"Principal canal: {top['label']} ({top['total']})")
    linhas.append(f"Detalhes: {link}")
    return "\n".join(linhas)


def _linhas_tabela(titulo_secao: str, cabecalho: list[str], linhas: list[list[Any]]) -> str:
    th = "".join(f"<th>{html.escape(c)}</th>" for c in cabecalho)
    tr = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in l) + "</tr>" for l in linhas)
    return f"<h2>{html.escape(titulo_secao)}</h2><table border='1' cellpadding='4' cellspacing='0'><tr>{th}</tr>{tr}</table>"


def _secoes(run: dict[str, Any]) -> list[tuple[str, list[str], list[list[Any]]]]:
    p = run["payload"]
    leads, funil, vendas = p["leads"], p["funil"], p["vendas"]
    secoes: list[tuple[str, list[str], list[list[Any]]]] = [
        (
            "Resumo",
            ["Indicador", "Valor", "Período anterior", "Mesmo período do ano anterior"],
            [
                ["Leads", leads["total"], leads["anterior"], leads["ano_anterior"]],
                ["Novos", leads["novos"], "", ""], ["Retornos", leads["retornos"], "", ""],
                ["Vendas", vendas["vendas"], vendas["anterior"]["vendas"], vendas["ano_anterior"]["vendas"]],
                ["VGV", moeda(vendas["valor_centavos"]), moeda(vendas["anterior"]["valor_centavos"]), moeda(vendas["ano_anterior"]["valor_centavos"])],
            ],
        )
    ]
    for chave, nome in (("por_canal", "Leads por canal"), ("por_corretor", "Leads por corretor"), ("por_atendente", "Leads por atendente")):
        secoes.append(
            (
                nome, ["Nome", "Leads", "%", "Anterior", "Var.", "Ano anterior", "Var."],
                [[i["label"], i["total"], i["share_pct"] if i["share_pct"] is not None else _SEM, i["anterior"], _pct(i["var_anterior_pct"]), i["ano_anterior"], _pct(i["var_ano_pct"])] for i in leads[chave]],
            )
        )
    secoes.append(
        (
            "Funil por canal (leads do período)", ["Canal", "Leads", "Visitas", "Propostas", "Vendas", "Lead→venda %"],
            [[i["label"], i["leads"], i["visitas"], i["propostas"], i["vendas"], i["conv_lead_venda_pct"] if i["conv_lead_venda_pct"] is not None else _SEM] for i in funil["por_canal"]],
        )
    )
    secoes.append(
        (
            "Funil por corretor (leads do período)", ["Corretor", "Leads", "Visitas", "Propostas", "Vendas", "Lead→venda %"],
            [[i["label"], i["leads"], i["visitas"], i["propostas"], i["vendas"], i["conv_lead_venda_pct"] if i["conv_lead_venda_pct"] is not None else _SEM] for i in funil["por_corretor"]],
        )
    )
    for chave, nome in (("por_canal", "Fechamento por canal"), ("por_corretor", "Fechamento por corretor")):
        secoes.append(
            (
                nome, ["Nome", "Vendas", "VGV", "Imóveis", "Dias até a venda (mediana)"],
                [[i["label"], i["vendas"], moeda(i["valor_centavos"]), ", ".join(i["imoveis"]), i["dias_ate_venda"]["mediana"] if i["dias_ate_venda"]["mediana"] is not None else _SEM] for i in vendas[chave]],
            )
        )
    secoes.append(
        (
            "Vendas do período", ["Data", "Imóvel", "Valor", "Canal", "Corretor", "Venda/Locação", "Origem do imóvel", "Fonte"],
            [[v["encerrado_em"], v["imovel_codigo"] or _SEM, moeda(v["valor_centavos"]), v["canal"], v["corretor"], v["transacao"], v["imovel_origem"] or _SEM, v["fonte"]] for v in vendas["lista"]],
        )
    )
    secoes.append(("Imóveis com mais leads", ["Imóvel", "Leads"], [[i["codigo"], i["total"]] for i in leads["top_imoveis"]]))
    secoes.append(
        (
            "Mistura", ["Dimensão", "Valor", "Quantidade"],
            [[dim, k, v] for dim in ("temperatura", "transacao", "plano") for k, v in leads[dim].items()],
        )
    )
    camp = p["campanhas"]
    if camp.get("disponivel"):
        secoes.append(
            (
                "Campanhas", ["Canal", "Investimento", "Leads", "CPL"],
                [[i["label"], moeda(i["investimento_centavos"]), i["leads"], moeda(i["cpl_centavos"])] for i in camp["por_canal"]],
            )
        )
    return secoes


def para_html(run: dict[str, Any]) -> str:
    corpo = "".join(_linhas_tabela(*s) for s in _secoes(run))
    return (
        "<html><head><meta charset='utf-8'><style>body{font-family:Helvetica,Arial,sans-serif;font-size:10pt}"
        "table{border-collapse:collapse;margin-bottom:10px}th{background:#eee}</style></head><body>"
        f"<h1>{html.escape(titulo(run))}</h1>{corpo}</body></html>"
    )


def para_xlsx(run: dict[str, Any]) -> bytes:
    import openpyxl

    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for nome, cabecalho, linhas in _secoes(run):
        ws = wb.create_sheet(nome[:31])
        ws.append(cabecalho)
        for l in linhas:
            ws.append(list(l))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def para_pdf(run: dict[str, Any]) -> bytes:
    from noctusai_lib.integrations.documents.html_pdf import render_html_pdf

    return render_html_pdf(para_html(run))


__all__ = ["moeda", "titulo", "texto_resumo", "para_html", "para_xlsx", "para_pdf"]
