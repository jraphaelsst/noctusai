# Fontes de dados oficiais e arquitetura da nossa base (camada M3 do agente)

> Pesquisa de 2026-12-15; todas as URLs abertas nessa data (curl/WebFetch) salvo **[não verificado]**. Foco: FII. Arquivos de teste no scratchpad da sessão, nada baixado no repositório.

## Resumo

| Classe de dado | Fonte oficial (sistema de registro) | Licença / termo | Frequência |
|---|---|---|---|
| **Proventos** (valor/cota, data-com, pagamento, rendimento × amortização, isento) | **Fundos.NET** — aviso estruturado "Rendimentos e Amortizações" (XML), desde 30/11/2016 | documento regulatório público; termo de uso **[não verificado]** — consultar devagar, parecer jurídico antes de redistribuir | diária |
| **Preço e volume** | **B3 COTAHIST** (desde 1986) | **uso pessoal apenas**; uso comercial/redistribuição exige contrato B3 (UP2DATA) | diária |
| **PL, VP/cota, cotistas, DY%, balanço** | **CVM Dados Abertos** — Informe Mensal FII | **ODbL** (uso comercial permitido com atribuição) | semanal |
| **Imóveis, vacância, inadimplência, vencimento de contratos, indexadores, DRE** | **CVM** — Informe Trimestral FII | ODbL | semanal |
| **Gestão e pessoas** (gestor, prestadores, diretor responsável, experiência, processos) | **CVM** — Informe Anual FII + cadastros + processos sancionadores | ODbL; **contém CPF → LGPD** | anual / diária |
| **Locatários (nomes), contratos, guidance** | **só em PDF**: relatório gerencial e fatos relevantes no Fundos.NET | — | mensal |
| **Selic, CDI, IPCA, Focus, Tesouro IPCA+** | **BCB SGS / Olinda** + **Tesouro Transparente** | ODbL (Tesouro); BCB ODbL em datasets vizinhos | diária |

**Maior lacuna:** **nome do locatário**. A CVM tem vacância e inadimplência **por imóvel**, mas o locatário só aparece como **setor**, e quase sempre como marcador ("Setor1", "Setor2"…). Nomes, contratos típicos/atípicos e WALT só existem nos relatórios gerenciais em PDF → extração com citação da página.

## 1 · CVM Dados Abertos (T1, ODbL)

Licença confirmada pela API CKAN: https://dados.cvm.gov.br/api/3/action/package_show?id=fii-doc-inf_trimestral

- **Informe Mensal FII** — https://dados.cvm.gov.br/dados/FII/DOC/INF_MENSAL/DADOS/ (`inf_mensal_fii_AAAA.zip`, 2016–2026; dicionário em `…/META/meta_inf_mensal_fii.zip`). ZIP com 3 CSVs (`;`, Latin-1, coluna `Versao` para reapresentações): `geral` (ISIN, segmento, mandato, administrador), `complemento` (cotistas por tipo, PL, VP/cota, taxa, rentabilidade, **DY do mês**, amortização), `ativo_passivo` (~50 linhas: imóveis, CRI, LCI, cotas de FII, aluguéis a receber, rendimentos a distribuir). 1.457 CNPJs em 2026; atraso de entrega (~1 mês).
- **Informe Trimestral FII (o mais rico)** — https://dados.cvm.gov.br/dados/FII/DOC/INF_TRIMESTRAL/DADOS/ — 16 CSVs: `imovel` (nome, **endereço**, área, **% vacância, % inadimplência**, % das receitas, % locado), `imovel_renda_acabado_inquilino` (**setor**, não nome; % da receita), `complemento` (**vencimento dos contratos** por faixa até > 36 meses, **indexadores** IGPM/IPCA/INCC como % da receita), `ativo` (CRIs com emissor e série), aquisições/alienações, `resultado_contabil_financeiro` (DRE trimestral contábil **e caixa**, rendimentos declarados, % distribuído). Dicionário trimestral tem muitas descrições em branco.
- **Informe Anual FII** — https://dados.cvm.gov.br/dados/FII/DOC/INF_ANUAL/DADOS/ — gestor, custodiante, auditor, formador de mercado, consultor (nomes e CNPJ); política de remuneração; `diretor_responsavel` (nome, **CPF**, formação, cotas, condenações), `experiencia_profissional`, `distribuicao_cotistas`, `ativo_valor_contabil` (contábil × justo por ativo), `ativo_transacao` (contraparte), `processo` (processos judiciais com chance de perda).
- **Demonstrações financeiras FII** — https://dados.cvm.gov.br/dados/FII/DOC/DFIN/DADOS/ — só índice dos PDFs + parecer do auditor.
- **Cadastros:** fundos https://dados.cvm.gov.br/dados/FI/CAD/DADOS/cad_fi.csv (diário; 518 FIIs) · administradores https://dados.cvm.gov.br/dados/ADM_FII/CAD/DADOS/cad_adm_fii.csv · gestores https://dados.cvm.gov.br/dados/ADM_CART/CAD/DADOS/cad_adm_cart.zip. (`registro_fundo_classe.zip` da Res. 175 estava vazio hoje.)
- **Processos sancionadores** — https://dados.cvm.gov.br/dados/PROCESSO/SANCIONADOR/DADOS/processo_sancionador.zip (diário): `processo` (objeto, ementa, fase) e `acusado` (nome, situação) — **liga só por nome**, sem CNPJ.
- **Empresas (fase 2):** https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ — DFP (2010+), ITR (2011+), FRE (2010+), FCA, IPE (2003+), VLMO (negociações de administradores).

## 2 · Fundos.NET (T1; B3 em convênio com CVM e ANBIMA) — a fonte oficial de proventos

- **Busca (sem login):** `https://fnet.bmfbovespa.com.br/fnet/publico/pesquisarGerenciadorDocumentosDados?d=1&s=<offset>&l=<limite>&o[0][dataEntrega]=desc&tipoFundo=1&idCategoriaDocumento=14&idTipoDocumento=41&idEspecieDocumento=0[&cnpjFundo=<14 dígitos>]` com cabeçalho `X-Requested-With: XMLHttpRequest` → JSON (id, dataEntrega, dataReferencia, fundo, pregão, versão). Página de até 200 (500 devolve 302).
- **Download:** `https://fnet.bmfbovespa.com.br/fnet/publico/downloadDocumento?id=<id>` → XML.
- **Cobertura de proventos:** 36.368 avisos desde 30/11/2016; últimos 12 meses: 5.087 avisos de 520 fundos.
- **Dois formatos de XML** (o leitor precisa dos dois): atual `Provento{CodISIN, CodNegociacao, Rendimento{DataBase, ValorProvento, DataPagamento, PeriodoReferencia, RendimentoIsentoIR}, Amortizacao{…}}`; 2016 `DadosGerais{CodISINCota…}, Rendimento{ValorProventoCota…}`. `DataBase` = data-com (data-ex = próximo pregão, derivar). Avisos são reapresentados: deduplicar por (CNPJ, ISIN, DataBase, tipo) ficando com a última versão.
- **Outras categorias:** fato relevante (1), assembleia (2), comunicado (3), aviso não estruturado (4), regulamento (5), informes periódicos (6), **relatório gerencial (7, PDF)**, laudo de avaliação (13).
- **Termo de uso [não verificado]:** nenhuma página de termos; `robots.txt` 404; manual da B3 diz que a consulta é "sem ser necessário logar": https://www.b3.com.br/data/files/CD/E1/F3/6B/D0CA2810F9BC5928AC094EA8/Manual%20do%20Sistema%20FundosNet%20-%2008.2022-a.pdf. Domínio é da B3 → os termos da B3 podem se aplicar. **Consultar com intervalo (≥ 0,7 s) e pedir parecer jurídico antes de redistribuir.**

## 3 · B3

- **COTAHIST** — anual `https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{AAAA}.ZIP` (1986–2026), mensal `COTAHIST_M{MMAAAA}.ZIP`, diário `COTAHIST_D{DDMMAAAA}.ZIP`. Layout: https://www.b3.com.br/data/files/C8/F3/08/B4/297BE410F816C9E492D828A8/SeriesHistoricas_Layout.pdf. Texto de largura fixa (245 caracteres): data, código, abertura/máx/mín/média/fechamento, negócios, quantidade, volume, ISIN. FII = `NOMRES` começando com "FII " (CODBDI 12). **Preços não ajustados** — ajustar com os proventos.
- **Termos B3** — https://www.b3.com.br/pt_br/termos-de-uso-e-protecao-de-dados/termos-de-uso: "uso exclusivamente pessoal"; **vedado uso comercial** sem autorização escrita. → OK para a carteira do dono; **produto comercial (escola/gestora) exige UP2DATA ou licença** (política: https://b3.com.br/data/files/78/85/A9/CB/DD3F1A108E6A2C1AAC094EA8/UP2DATA_Politica_Comercial_2.4.5.pdf; preços não verificados).
- **API antiga de proventos da B3** (`sistemaswebb3-listados…/fundsProxy`) **está morta** (0 registros / HTTP 500). Eventos corporativos da B3 são pagos. → Fundos.NET é a fonte gratuita oficial.

## 4 · Indicadores de referência

- **BCB SGS:** `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{código}/dados?formato=json&dataInicial=dd/mm/aaaa&dataFinal=…` — 11 Selic diária, 12 CDI diário, 433 IPCA mensal (desde 1980), 432 Selic meta, 4389 CDI anualizado, 13522 IPCA 12m. Séries diárias: janela ≤ 10 anos por chamada.
- **BCB Olinda (Focus):** `https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais?$filter=Indicador eq 'IPCA'&$format=json` (IPCA 2026 mediana 5,20 em 11/12/2026).
- **Tesouro Direto (ODbL):** https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv — taxa e PU diários por título; IPCA+ desde 2005 → régua do juro real para o spread dos FIIs.

## 5 · Comercial e bibliotecas (T4, só sinal)

pycvm, yfinance (`.SA` — raspagem sem licença, proventos não confiáveis), brapi, fundamentus. Termos de Status Invest, Funds Explorer, Clube FII, Fundamentus, brapi **não verificados** → assumir que raspar é proibido até checar. ANBIMA não pesquisada nesta rodada.

## 6 · Arquitetura proposta (fase 1)

**Chaves:** CNPJ (CVM) ↔ CNPJ/ISIN/ticker (XML do Fundos.NET) ↔ ticker/ISIN (COTAHIST). **ISIN é a ponte** entre ticker e CNPJ.

```
fontes oficiais ──► coletores (um por fonte, idempotentes, guardam o arquivo bruto + data)
                     │
                     ▼
               base própria (eventos datados; nada digitado à mão)
                 cotacoes_diarias · proventos · informe_mensal · informe_trimestral(imovel, contratos, indexadores, dre)
                 informe_anual(gestão, prestadores, pessoas*) · processos_cvm · indicadores(selic, cdi, ipca, ipca+)
                 fichas_pdf (locatários, contratos, guidance — extraídos com citação da página)
                     │
                     ▼
               métricas derivadas (DY 12m, P/VP, preço ajustado, resultado × distribuição, spread vs IPCA+, …)
                     │
                     ▼
               agente da carteira (consulta, nunca inventa)      * pessoas: LGPD, só dado profissional
```

- **Começo simples:** SQLite local + coletores em Python, rodando sob demanda. Se der certo, vira ferramenta `noctus.*` (regra MCP-first da casa) e depois serviço.
- **Ordem de construção sugerida:** (1) indicadores BCB/Tesouro · (2) COTAHIST só FIIs · (3) proventos Fundos.NET · (4) informe mensal · (5) informe trimestral · (6) informe anual + processos · (7) extração de PDFs.
- **Fora do repositório:** a base com a carteira do dono e qualquer dado de pessoa.

## 7 · Em aberto

1. **Termo de uso do Fundos.NET** e limite exato de página → `legal-advisor` antes de qualquer uso comercial.
2. **Licença B3 para a fase comercial** (UP2DATA, preços).
3. Endpoint gratuito da B3 para eventos corporativos (não encontrado).
4. Se os 520 fundos com aviso estruturado cobrem todos os que pagaram (alguns podem publicar só aviso não estruturado).
5. ANBIMA Data; termos dos sites T4.
