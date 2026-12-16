---
name: investimentos-cotacao-x-eventos
description: Use to explain why a FII/stock price moved — "por que a cota caiu", "o que derrubou o preço", "cruzar cotação com notícias", "cotação × comunicados". Macro vs provento vs fundamento.
version: 0.1.0
---

> **Scope + triggers:** Use when the owner (or the agent `engenheiro-de-investimentos`) asks why an asset's price moved in a window — "por que o MXRF11 caiu", "o que aconteceu no fim de novembro", "o que derrubou a cota", "cruzar cotação com notícias/comunicados/relatórios", "foi macro ou foi o fundo?". Codified on 2026-12-15 at the owner's request after the MXRF11 out–dez/2026 case. Output in pt-BR.

# investimentos-cotacao-x-eventos — separar o que é do mercado, do provento e do fundo

**A pergunta certa não é "o que aconteceu?", é "quanto da queda foi de todo mundo, quanto foi o provento e quanto foi só deste ativo?".** Uma notícia achada depois do fato explica qualquer gráfico; por isso o número vem primeiro e a notícia depois, e ela só entra se bater com o número.

## Workflow

1. **Delimite.** Ativo, janela (comece ~1 mês antes do movimento) e os dias do movimento lidos no gráfico. Anote a pergunta do dono com as palavras dele.
2. **Preços oficiais — B3 COTAHIST** (uso pessoal; termos B3). Baixe `https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{AAAA}.ZIP` para `~/.noctusai/private/investimentos/dados/` (nunca no repo) e extraia **alvo + cesta do mesmo segmento + cesta de outro segmento**:
   `python3 -I scripts/cotahist_extract.py <zip> <AAAAMMDD> MXRF11,KNCR11,KNIP11,CPTS11,HGCR11,IRDM11,VGIR11,RECR11,HGLG11,XPML11,KNRI11 > precos.csv` (ordene por data). A cesta é o **grupo de controle**: sem ela não dá para separar mercado de fundo.
3. **Juros do mesmo dia — Tesouro Transparente** `PrecoTaxaTesouroDireto.csv` (link em `project-history/plans/escola-investimentos/03-fontes-de-dados.md`). IPCA+ longo e Prefixado são o termômetro: FII de papel e tijolo andam contra os juros longos.
4. **Decomponha dia a dia:** `python3 -I scripts/compara.py precos.csv PrecoTaxaTesouroDireto.csv ALVO PARES_SEGMENTO PARES_OUTRO AAAA-MM-DD`. Ele imprime retorno do alvo, mediana dos pares, **excesso** (alvo − pares), Δ das taxas e volume relativo, e no stderr o **ruído** (desvio-padrão do excesso). **|excesso| < 2× ruído = ruído**, não evento.
5. **Comunicados do fundo — Fundos.NET:** `python3 -I scripts/fnet_comunicados.py <CNPJ> <AAAA-MM-DD> [pasta]`. Traz cada documento **com hora de entrega** (depois das 18h ⇒ o mercado reage no pregão seguinte) e, nos avisos de rendimento, data-base e valor. **Ex-data = primeiro pregão após a data-base**; nesse dia a queda esperada ≈ provento ÷ preço (o COTAHIST não é ajustado). Leia os relatórios que caírem perto dos dias de excesso.
6. **Notícias, por último e por dia.** Só para os dias com movimento relevante: busque o fato do dia (Copom, votação fiscal, eleição, nomeação, rebaixamento). Siga a skill `noc-research`: trecho de busca é paráfrase, não citação; a notícia é aceita quando **bate com o dado T1** (ex.: "juros desabaram" ⇔ Δ IPCA+ negativo grande no CSV do Tesouro).
7. **Classifique cada movimento** — `macro` (pares caíram junto, juros subiram) · `provento` (ex-data, ≈ provento/preço) · `fundamento` (excesso > 2× ruído com comunicado/relatório que explica) · `indefinido` (diga isso; não invente causa). Atribua confiança.
8. **Entregue** no formato do agente: tabela por evento (data · Δ alvo · Δ pares · Δ juros · ex-data? · comunicado · notícia · classificação), a conclusão em uma frase, e **o que me faria mudar de ideia**. Depois: registre na ficha do ativo (privada, `~/.noctusai/private/investimentos/fichas/<ticker>-tese.md`) e, se ensina algo, vire caso no caderno (`project-history/investimentos/arquivo/caderno-2026-12-15/`, sem dado pessoal).

## Guardrails

- **Correlação no mesmo dia não é causa.** Notícia sem dado que a confirme fica como hipótese.
- **Dado da B3 é para uso pessoal:** arquivos brutos só na pasta privada; no caderno, poucos números arredondados citando a fonte.
- **Nunca** concluir "o fundo está mal" por uma queda que os pares também tiveram; e nunca ignorar um excesso grande só porque houve notícia macro no dia.
- Ex-data e corte de provento costumam vir juntos (o aviso sai na data-base): separe o valor do provento (mecânico) da reação ao corte (fundamento).
- **Destino nomeado:** quando a ingestão de dados de `03-fontes-de-dados.md` (passos 1–3) for construída, estes scripts viram ferramenta `noctus.*` (regra MCP-first) e esta skill passa a chamá-la.

## Depth
Caso que originou o método: aula 7.14 "Caso: por que a cota caiu" (`escola/cursos/investimentos/modulo-7/aula-7.14-caso-por-que-a-cota-caiu/`; original no caderno arquivado, `project-history/investimentos/arquivo/caderno-2026-12-15/M7-metricas-de-fii.md`) · fontes e endpoints: `project-history/plans/escola-investimentos/03-fontes-de-dados.md` · pesquisa e gradação de fontes: skill `noc-research`.
