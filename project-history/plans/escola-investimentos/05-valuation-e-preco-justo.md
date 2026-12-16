# Valuation e preço justo (camada M1 do agente — parte 2)

> Pesquisa de 2026-12-15; fontes lidas nessa data. Tiers: **T1** CVM · **T2** CFA Institute · **T3** Damodaran/NYU, academia · **T4** corretoras/portais, só sinal · **[análise]** conta nossa. **Exemplos são didáticos, não recomendação.** Isenção do provento e regra dos 95% já verificadas em T1: `02-metodo-de-analise-fii.md` §2 e §7.

## 1 · Fundamentos

```
VP = VF / (1 + r)^n                      perpetuidade: VP = C / r
perpetuidade crescente: VP = C1 / (r − g), com r > g
Fisher: (1 + nominal) = (1 + real) × (1 + inflação)
```
- **Taxa de desconto = custo de oportunidade** (CDI/Tesouro para renda fixa; retorno exigido em ações para ações).
- Ex.: R$ 1.000 em 5 anos valem hoje 1.000 / 1,1365⁵ = **R$ 527,42** (CDI 13,65%); taxa real equivalente 1,1365/1,0482 − 1 = **8,42% a.a.**
- 🔴 **Regra de ouro:** fluxo real com taxa real, fluxo nominal com taxa nominal — nunca misturar.
- **Valor intrínseco × preço:** preço é o que o mercado cobra; valor é o VP dos fluxos esperados. CFA (DDM): "judge whether a stock is overvalued, fairly valued or undervalued" — https://cfainstitute.org/insights/professional-learning/refresher-readings/2026/discounted-dividend-valuation (T2)
- **Margem de segurança (Graham):** comprar com desconto relevante sobre o valor estimado para absorver o erro. Valor R$ 50, margem 30% → preço máximo **R$ 35**. (*O Investidor Inteligente*, cap. 20 — redação literal não verificada.)

## 2 · Fluxo de caixa descontado (FCD)

```
FCFF = FCO + Juros×(1−t) − Investimento        → valor da firma (desconta pelo WACC, depois tira a dívida líquida)
FCFE = FCFF − Juros×(1−t) + Endividamento líq. → valor do acionista (desconta pelo ke)
WACC = E/(D+E)·ke + D/(D+E)·kd·(1−t)
Firma: V = FCFF1/(WACC − g)      Acionista: V = FCFE1/(ke − g)
Valor terminal: Gordon VT = FCF(n+1)/(WACC − g)  ou múltiplo de saída VT = EBITDA(n) × múltiplo
```
Fontes: CFA "Free Cash Flow Valuation" 2026 https://cfainstitute.org/insights/professional-learning/refresher-readings/2026/free-cash-flow-valuation (T2) · Damodaran sobre valor terminal (g ≤ taxa livre de risco; reinvestimento = g/ROC): https://pages.stern.nyu.edu/~adamodar/pdfiles/blog/TermValueMyth2.pdf (T3)

**Taxa de desconto no Brasil — Damodaran, atualização de 01/07/2026** (planilha https://pages.stern.nyu.edu/~adamodar/pc/datasets/ctrypremJuly26.xlsx · post https://aswathdamodaran.blogspot.com/2026/07/country-risk-drivers-measures-and.html, T3):

| Item | Valor |
|---|---|
| Prêmio de mercado maduro (ERP) | **4,20%** |
| Rating Moody's Brasil / default spread | Ba1 / 1,99% |
| **Prêmio de risco-país (CRP)** = 1,99% × 1,55 | **3,10%** |
| **ERP total Brasil** | **7,30%** |
| Taxa livre de risco US$ | 4,23% |

Dois caminhos para o custo do capital próprio (β = 1) [análise]:
- **(A) em US$ e converter:** 4,23% + 7,30% = 11,53% em US$ → ~**13,9% em R$** (inflação BR 4,5% suposta).
- **(B) local:** taxa livre em R$ = NTN-B nominal (~13,0%) − default spread (1,99%) = 11,0% → ke = 11,0% + 7,30% ≈ **18,3%** (método: https://pages.stern.nyu.edu/~adamodar/pdfiles/papers/riskfreerate.pdf).
- A diferença de ~4 p.p. **é** o juro real brasileiro alto. Escolher um caminho e ser coerente. 🔴 **Erro clássico:** somar o CRP a uma NTN-B cheia (conta o risco-país duas vezes).
- A planilha também traz taxa livre em R$ de 5,13% "por diferencial de inflação" — **não usar**, diverge do mercado.

**Exemplo [análise]:** E 70% / D 30%; kd = (CDI + 2%)×(1 − 34%) = 10,33%; ke 18,3% → **WACC 15,9%**. FCFF 100 crescendo 10% por 5 anos, depois 5% → **valor da firma ≈ 1.063**, dos quais **63% é valor terminal**.

| WACC \ g | 4% | 5% | 6% |
|---|---|---|---|
| 14,9% | 1.096 | 1.173 | 1.268 |
| 15,9% | 1.000 | 1.063 | 1.138 |
| 16,9% | 920 | 971 | 1.031 |

**Erros comuns:** g perpétuo acima do crescimento da economia; valor terminal dominando sem checar reinvestimento; misturar real/nominal ou moedas; CRP em dobro; β de outro mercado sem ajuste.

## 3 · Modelos de dividendos, Bazin e Graham

```
Gordon: V0 = D1/(r − g)        g implícito no preço = r − D1/P0       g sustentável = retenção × ROE
H-model: V0 = D0(1+gL)/(r−gL) + D0·H·(gS−gL)/(r−gL)
```
CFA "Discounted Dividend Valuation" 2026 (T2, link §1). Ex.: D1 = R$ 2, r = 15%, g = 5% → **R$ 20**.

| r \ g | 4% | 5% | 6% |
|---|---|---|---|
| 14% | 20,00 | 22,22 | 25,00 |
| 15% | 18,18 | 20,00 | 22,22 |
| 16% | 16,67 | 18,18 | 20,00 |

**Bazin — preço teto = dividendo ÷ 6%** (ex.: R$ 2 → R$ 33,33; fonte do método T4: https://numerando.com.br/calculadoras/investimento/preco-teto-bazin).
- **Crítica [análise, via Gordon]:** yield de 6% = r − g. Com ke em R$ de 15–18%, aceitar 6% supõe **crescimento nominal perpétuo de 9–12%**, acima da economia. O 6% fixo ignora juros, risco, crescimento e payout: é **filtro de yield, não valuation**. A versão coerente é dividendo ÷ (taxa livre + prêmio) — o método do §4c.

**Número de Graham — √(22,5 × LPA × VPA)** (ex.: LPA 4, VPA 30 → R$ 51,96; T4 https://en.wikipedia.org/wiki/Graham_number — Graham nunca escreveu a fórmula; é derivada dos critérios dele). Não serve para lucro negativo, empresa de crescimento ou asset-light; P/L 15 foi pensado para o juro americano antigo; **não se aplica a FII**.

## 4 · Valuation de FII

Moldura: laudo de avaliação a valor justo (Res. CVM 175 Anexo III, T1 https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid_Anexo03.pdf); ferramental internacional de REITs (NAV, FFO/AFFO, P/FFO, DCF): https://www.cfainstitute.org/insights/professional-learning/refresher-readings/2026/investments-real-estate-pubicly-traded-securities (T2).

### 4a · Tijolo

```
VP/cota = (imóveis pelo laudo + caixa − passivos) / cotas
EV de mercado = preço × cotas + dívida − caixa
Cap rate implícito = NOI 12m / EV de mercado        Cap do laudo = NOI / valor do laudo
Preço justo por cap exigido = (NOI / cap_exigido + caixa − dívida) / cotas
Cap ≈ r_real − g_real                               WALT = Σ(aluguel_i × prazo_i) / Σ aluguel_i
Custo implícito por m² = EV / ABL  vs. custo de reposição (terreno + construção)
```
**Exemplo hipotético [análise]:** 10 mi de cotas a R$ 100; caixa R$ 20 mi; sem dívida; NOI R$ 85 mi; laudo R$ 1.100 mi; ABL 100.000 m² → EV 980 mi; **cap implícito 8,67%** × cap do laudo 7,73%; VP R$ 112; P/VP 0,89; **R$ 9.800/m²**. Preço justo: R$ 108,25 (cap 8%) · R$ 96,44 (9%) · R$ 87,00 (10%). Leitura: o mercado exige cap maior que o do laudo — desconfia do laudo ou exige mais retorno.

**Contra a NTN-B:** aluguel corrigido por IPCA → cap rate ≈ yield real → comparar com NTN-B real (~7,8%). Spread do exemplo = 0,87 p.p. — estreito para ativo ilíquido com vacância; só se justifica com aluguel acima da inflação ou queda da NTN-B.

**DCF dos contratos (real, 5 anos) [análise]:** NOI 85 · 85 · 76,5 (vacância 10% no ano 3) · 80,3 · 85; saída a cap 8,5%; desconto real 10% (NTN-B + 2,2 p.p.) → **≈ R$ 95,4/cota**, 66% no valor terminal.

| desconto real \ cap de saída | 7,5% | 8,5% | 9,5% |
|---|---|---|---|
| 9% | 107,7 | 99,1 | 92,2 |
| 10% | 103,6 | 95,4 | 88,8 |
| 11% | 99,7 | 91,8 | 85,6 |

### 4b · Papel (CRI)

```
Valor = marcação a mercado da carteira de CRI (já está no VP) → P/VP ≈ 1 é a âncora natural
y_VP = distribuição 12m / VP          P/VP justo (perpetuidade) ≈ y_VP / r_exigido
P/VP justo (com prazo) ≈ 1 + (spread_carteira − spread_exigido) × duration
spread_exigido = spread "livre" + perda esperada (PD × LGD) + prêmio de iliquidez
```
Ex. [análise]: spread da carteira 0,5 p.p. abaixo do exigido, duration 4 anos → P/VP ≈ 0,98. 🔴 **Armadilha:** em CRI IPCA+ o fundo distribui a correção monetária, então o DY é nominal; comparar com NTN-B **real** superestima o prêmio — e se a correção é distribuída, o VP real da cota se erode.

### 4c · Preço justo por yield exigido — exemplo MXRF11

```
Preço justo = distribuição esperada 12m / yield exigido
Yield exigido = referência LÍQUIDA comparável + prêmio de risco
```
Insumos (relatório de out/2026 e BCB, ver `02` §0 e §6): provento R$ 0,095/mês → **R$ 1,14/ano**; VP R$ 9,1639; preço R$ 8,88; CDI 13,65%; IPCA+ ~7,8% real.
- DY sobre o preço **12,84%** · P/VP **0,969**.
- Provento isento → comparar com renda fixa **líquida**: CDI líquido **11,60%** (IR 15%); NTN-B nominal 13,00% bruto / **11,05% líquido**. Para fundo de CRI, o CDI líquido é a referência mais natural.
- **Prêmio implícito hoje:** +1,24 p.p. sobre o CDI líquido; +1,79 p.p. sobre a NTN-B líquida (contra a NTN-B **bruta** daria −0,16 — comparação errada, mas comum).

| Prêmio sobre CDI líq. | Yield exigido | Preço justo | P/VP |
|---|---|---|---|
| 0,0 | 11,60% | 9,83 | 1,07 |
| 0,5 | 12,10% | 9,42 | 1,03 |
| 1,0 | 12,60% | **9,05** | 0,99 |
| 1,5 | 13,10% | **8,70** | 0,95 |
| 2,0 | 13,60% | 8,38 | 0,92 |
| 3,0 | 14,60% | 7,81 | 0,85 |

| Provento/mês \ yield exigido | 11,6% | 12,6% | 13,6% |
|---|---|---|---|
| 0,085 | 8,79 | 8,10 | 7,50 |
| 0,090 | 9,31 | 8,57 | 7,94 |
| 0,095 | 9,83 | 9,05 | 8,38 |
| 0,100 | 10,34 | 9,52 | 8,82 |

- **O prêmio cobre:** crédito da carteira (rating, concentração) · iliquidez e volatilidade da cota · taxa e risco de gestão · risco de o provento cair quando o CDI cair.
- **Leitura:** R$ 8,88 está na faixa de 1,0–1,5 p.p. de prêmio.
- 🔴 **O preço justo é mais sensível ao provento esperado do que ao prêmio.** Projetar o provento de 12 meses pela curva de DI futuro, não pelo último pagamento.

### 4d · Múltiplos de FII

- **P/VP:** no papel, âncora ~1 (VP é marcação). No tijolo, depende da qualidade e da data do laudo (anual, contratado pelo gestor) → sempre comparar cap implícito × cap do laudo × transações.
- **P/FFO, P/AFFO:** FFO ≈ resultado caixa recorrente; AFFO desconta capex recorrente. Como o FII distribui ≥ 95% do lucro caixa semestral, DY e P/FFO quase coincidem.
- **Spread do IFIX sobre a NTN-B** (termômetro de ciclo, **não** preço justo; só T4, metodologias diferentes): XP 5,03 p.p. vs. média 2,49 (dez/2024) https://www.infomoney.com.br/onde-investir/retorno-com-dividendos-do-ifix-alcanca-nivel-historico-aponta-xp-hora-de-investir/ · Órama 5,12 vs. 3,66 (jul/2023) https://www.moneytimes.com.br/fundos-imobiliarios-dividendos-estao-com-premio-acima-da-media-historica/. Mistura DY nominal com juro real e papel com tijolo → nossa base vai calcular o nosso, separado por tipo.

## 5 · Empresas (fase 2, resumo)

- **Múltiplos:** P/L, EV/EBITDA; **P/VP para bancos** — P/VP justificado = (ROE − g)/(r − g); ROE 18%, r 15%, g 5% → **1,3×**.
- **Lucro residual / EVA** (CFA 2026 https://cfainstitute.org/insights/professional-learning/refresher-readings/2026/residual-income-valuation): RI = (ROE − r) × B; V0 = B0 + Σ RI/(1+r)^t; EVA = NOPAT − WACC × capital. B0 20, ROE 18%, r 15%, g 5% → **V0 = 26** (coerente com P/VP 1,3).
- **Soma das partes:** cada negócio pelo seu método, somar, tirar dívida líquida e desconto de holding.
- **Armadilhas do relativo:** pares não comparáveis; "barato contra o setor" com o setor caro; EBITDA ignora capex e capital de giro; lucro não recorrente; P/L baixo no pico do ciclo.

## 6 · Trilha de estudo (base do currículo da escola)

1. Valor do dinheiro no tempo, real × nominal, custo de oportunidade.
2. Renda fixa: preço × taxa, duration (base do FII de papel).
3. Gordon e perpetuidade → preço justo por yield (§4c).
4. FII de papel (marcação, spread, P/VP ≈ 1).
5. FII de tijolo (cap rate, laudo, WALT, DCF dos contratos).
6. Taxa de desconto: CAPM, β, ERP/CRP.
7. FCFF/FCFE e WACC, com valor terminal e sensibilidade.
8. Múltiplos e lucro residual/EVA.
9. Bazin e Graham como estudo **crítico**.

| Referência | URL | Tier |
|---|---|---|
| Damodaran — aulas gratuitas (valuation, finanças corporativas) | https://pages.stern.nyu.edu/~adamodar/onlineclass.htm | T3 |
| Damodaran — dados e planilhas | https://pages.stern.nyu.edu/~adamodar/data.html · https://pages.stern.nyu.edu/~adamodar/spreadsh.htm | T3 |
| Damodaran — apostila de valuation (2026) | https://pages.stern.nyu.edu/~adamodar/pdfiles/eqnotes/ValIntroSpr26.pdf | T3 |
| Damodaran — Country Risk 2026 | https://pages.stern.nyu.edu/~adamodar/pdfiles/blog/countryrisk2026.pdf | T3 |
| CFA — leituras de DDM, FCF, lucro residual, REITs (2026) | links acima | T2 |
| McKinsey, *Valuation*, 8ª ed. (2025) | https://www.mckinsey.com/featured-insights/themes/the-no-1-best-selling-guide-to-business-valuation-updated-for-2025 | T2/T3 |
| Graham, *O Investidor Inteligente* (caps. 8 e 20) | livro | T3 |
| Assaf Neto, *Valuation*, 4ª ed. (Atlas, 2021) | https://minhabiblioteca.com.br/catalogo/livro/99350/valuation | T3 |

## 7 · Resumo das técnicas

| Técnica | Melhor para | Fraqueza |
|---|---|---|
| FCD (FCFF/FCFE) | empresas com fluxo previsível | valor terminal domina; sensível a WACC e g |
| Gordon / multiestágio | pagadoras maduras, bancos, FIIs | explode quando g → r |
| CAPM + risco-país | taxa de desconto no Brasil | dupla contagem; β instável |
| **Preço por yield exigido** | **FII papel e tijolo** | prêmio subjetivo; provento muda com o CDI |
| Cap rate implícito / NAV | FII tijolo | laudo anual, contratado pelo gestor |
| DCF dos contratos | tijolo com contratos conhecidos | cap de saída domina (~66%) |
| P/VP | papel (âncora ~1), bancos | no tijolo depende do laudo |
| Spread IFIX × NTN-B | termômetro de ciclo | só T4; nominal × real |
| Bazin | filtro didático | 6% fixo ignora juros, risco e g |
| Graham | filtro clássico | ignora juros, ROE, crescimento; não vale para FII |
| Lucro residual / EVA | bancos, capital intensivo | qualidade contábil |

## 8 · Em aberto

1. Spread IFIX × NTN-B em fonte T2/T3 (Scholar, SciELO, RBFin, FGV) — ou calcular o nosso com a base (`03`).
2. Cap rates de mercado por segmento e custo de reposição por m² (CUB/Sinduscon + terreno) — calibrar §4a.
3. Juro real do Tesouro IPCA+ de hoje (Tesouro Transparente, `03` §4).
4. Premissa de inflação da planilha do Damodaran.
5. Texto integral das leituras CFA (só os objetivos são públicos).
6. Resultado da consulta pública CVM sobre o Anexo III (out/2025–jan/2026).
