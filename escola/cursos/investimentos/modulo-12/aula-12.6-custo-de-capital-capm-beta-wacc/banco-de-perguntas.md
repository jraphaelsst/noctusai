# Banco de perguntas — Aula 12.6 — Custo de capital: CAPM, beta e WACC

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 3.10 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 12.6 da GRADE ("montar a taxa de desconto com dado brasileiro (taxa livre de risco da régua + prêmio)"; cobre CFG 6.6 · AF6; fontes `05` §6 item 6 · `09` AF6), com `05` §2 (WACC, dois caminhos para o ke, erro do risco-país em dobro, dados de Damodaran de julho de 2026), com a régua da aula 3.10 e com os preços da B3 (COTAHIST 2025–2026). Sem seção do caderno destinada.

**1. Conceitos**
- custo de capital como custo de oportunidade com risco → §2
- CAPM: taxa livre, beta, prêmio; ke → §2, A1
- WACC; fluxo do acionista × fluxo da firma → §2, A5
- taxa livre em reais; default spread; risco-país → A2, A4
- beta; correlação; beta ajustado e beta do setor → A3
- prêmio de mercado maduro e prêmio total do Brasil → A4
- só se paga prêmio pelo risco que a diversificação não tira (menção; módulo 17) → A1

**2. Números e contas**
- ke = rf + β × prêmio → §3, A1, IA1
- rf em R$ = título nominal − default spread (12,67% − 1,99% = 10,68%) → §3, A2
- nominal pela régua (Fisher) e taxa real do ke → A1, A2 (e aula 1.4 A1)
- β = cov ÷ var = correlação × σ ação ÷ σ mercado → A3, IA2
- β ajustado = ⅔ β + ⅓ → A3
- caminho em US$ e conversão pela inflação → A4
- WACC = E/(D+E) × ke + D/(D+E) × kd × (1 − t), pesos de mercado → A5, IA2

**3. Como fazer**
- tirar a taxa livre da régua do dia (Tesouro Direto + IPCA) → A2, Exercício (e aula 3.10 A1)
- baixar preços (COTAHIST/BOVA11), calcular retornos e o beta pela inclinação na planilha → A3, Exercício
- achar o prêmio do Brasil na planilha de Damodaran → A4
- pesar o WACC pelo valor de mercado (aula 11.1 A3) e pela dívida do balanço (aula 10.8 A1) → A5

**4. Julgamento**
- a taxa é uma faixa; testar ± 2 pontos → §4, §5
- beta com correlação baixa é ruído; escolher período, frequência, ajuste → A3
- escolher um caminho (local ou US$) e não misturar → A2, A4
- dívida baixa → WACC ≈ ke; mais dívida sobe o ke → A5

**5. Crenças erradas (e o caso que refuta)**
- "a taxa de desconto é o CDI" → régua + prêmio (§2, A5)
- "beta baixo = empresa sem risco" → WEG: β 0,41 e volatilidade de 31% (A3, A5)
- "mais dívida barata sempre baixa o WACC" → o ke sobe (A5)
- "somar o prêmio do Brasil ao título cheio" → risco-país em dobro, 19,97% (A2)

**6. Casos reais**
- WEG, dez/2026: rf 10,68%; prêmio 7,30%; β 0,41 (diário) e 0,32 (semanal); ke 13,7%–18,0%; dívida 2,3% do valor → WACC ≈ ke; caso base 15% → §3, A3, A5
- Damodaran, jul/2026: 4,20% + 3,10% = 7,30%; default spread 1,99%; rf US$ 4,23% → A4

**7. Ligações**
- vem de: aula 1.5 (custo de oportunidade, → aula 1.5 A2, A3), aula 1.4 (Fisher, → aula 1.4 A1), aula 2.7 (desvio padrão, → aula 2.7 A1, A2), aula 3.10 (régua, → aula 3.10 A1, A4), aula 10.3 (imposto, → aula 10.3 A4), aula 10.8 (dívida, → aula 10.8 A1), aula 11.1 (valor de mercado, → aula 11.1 A3), aula 11.7 (BOVA11, → aula 11.7 A4), aula 12.3 (ROIC × custo de capital, → aula 12.3 A1), aula 12.5 (r do Gordon, → aula 12.5 A1)
- vai para: 12.7 (desconto dos fluxos), 12.8 (cenários), módulo 17 (risco sistemático × específico; menção)
- confunde-se com: ke × WACC; taxa livre × CDI; beta × volatilidade; correlação × beta

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o custo de capital e o CAPM (§2, A1)
- **O2** calcular o ke com dado brasileiro, tirando o default spread da régua (§3, A1, A2)
- **O3** calcular um beta e julgar se ele é confiável (A3)
- **O4** encontrar as peças: régua do dia, preços para o beta, prêmio do Brasil (A2, A3, A4)
- **O5** calcular o WACC com pesos de mercado (A5)
- **O6** refutar as crenças erradas (A2, A5)
- **O7** conferir uma taxa de desconto feita por IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com suas palavras, por que a taxa para descontar os dividendos de uma ação é maior que a taxa do Tesouro.
- *Gabarito:* a taxa de desconto é o custo de oportunidade com risco; o Tesouro é a alternativa sem risco de bolsa, e quem aceita o sobe e desce de uma ação exige um prêmio acima dele.
- *Erro típico:* "porque a ação rende mais" (confunde o retorno exigido com uma promessa de retorno).

**P2 · O1 · diferenciar · → §2, A5**
Qual a diferença entre o custo do capital próprio e o WACC? Quando se usa cada um?
- *Gabarito:* ke é o retorno exigido pelo acionista; o WACC mistura ke e custo da dívida depois do imposto, pesados pelo valor de mercado. Fluxo do acionista se desconta pelo ke; fluxo da empresa inteira, pelo WACC.
- *Erro típico:* usar o WACC para descontar dividendos.

**P3 · O2 · calcular · → A1, A2**
O título longo do governo paga IPCA + 6,80%; a inflação esperada é 5,00%; o default spread é 2,40% e o prêmio total do país, 8,10%. Beta 1,1. Calcule o ke nominal.
- *Gabarito:* nominal = 1,068 × 1,05 − 1 = **12,14%**; rf = 12,14% − 2,40% = **9,74%**; ke = 9,74% + 1,1 × 8,10% = 9,74% + 8,91% = **18,65%**.
- *Erro típico:* somar 6,80% + 5,00% (= 11,80%) em vez de compor, ou não tirar o default spread.

**P4 · O2 · calcular · → A1 (e aula 1.4 A1)**
Um ke nominal de 16,0% com inflação esperada de 4,5%: qual o ke real? Para que fluxo ele serve?
- *Gabarito:* 1,16 ÷ 1,045 − 1 = **11,0%**; serve para fluxos em termos reais (sem inflação).
- *Erro típico:* 16,0% − 4,5% = 11,5% e usar o real com fluxo nominal.

**P5 · O3 · calcular · → A3**
A correlação entre uma ação e o índice é 0,60; a volatilidade anual da ação é 36% e a do índice, 24%. Qual o beta?
- *Gabarito:* β = 0,60 × 36 ÷ 24 = **0,90**.
- *Erro típico:* 36 ÷ 24 = 1,5, esquecendo a correlação.

**P6 · O3 · interpretar · → A3**
O beta de uma ação medido com retornos diários em dois anos foi 1,30; com retornos semanais no mesmo período, 0,95; a correlação diária foi 0,22. O que esses números dizem?
- *Gabarito:* o beta mudou muito com a frequência e a correlação é baixa: o índice explica pouco do movimento da ação; o beta é ruidoso e não deve ser usado cru (beta ajustado ou do setor).
- *Erro típico:* escolher o beta que dá o valor mais alto (ou mais baixo) para a conta "fechar".

**P7 · O3 · calcular · → A3**
O beta medido de uma ação é 0,30. Qual o beta ajustado pela prática de puxar para 1? Com rf 10% e prêmio 7%, qual o ke em cada caso?
- *Gabarito:* β ajustado = ⅔ × 0,30 + ⅓ = **0,53**; ke cru = 10% + 2,1% = **12,1%**; ajustado = 10% + 0,53 × 7% ≈ **13,7%**.
- *Erro típico:* tirar a média simples (0,30 + 1) ÷ 2 = 0,65 e chamar de "ajustado".

**P8 · O4 · achar · → A2, A3, A4**
Para montar o ke de uma empresa hoje, onde você acha: (a) a taxa livre, (b) os preços para o beta, (c) o prêmio do Brasil?
- *Gabarito:* (a) a taxa do Tesouro IPCA+ longo no Tesouro Direto e o IPCA de 12 meses (régua, aula 3.10), menos o default spread; (b) preços de fechamento da ação e do BOVA11 (COTAHIST da B3); (c) a planilha de prêmio por país de Damodaran (atualização mais recente), com a data.
- *Erro típico:* "num site que já dá o ke pronto", sem data nem método.

**P9 · O4 · decidir · → A2, A4**
Você vai descontar fluxos em reais e tem o prêmio total do Brasil de Damodaran (que já inclui o risco-país). Que taxa livre você usa: o título cheio ou o título menos o default spread? E se usar o título cheio, que prêmio entraria?
- *Gabarito:* com o prêmio total do Brasil, o título menos o default spread; com o título cheio, só o prêmio de mercado maduro. Um caminho só, escrito.
- *Erro típico:* título cheio + prêmio total (risco-país duas vezes).

**P10 · O5 · calcular · → A5**
Valor de mercado das ações R$ 12 bi; dívida R$ 8 bi a CDI + 2,5% (CDI 13,65%); alíquota 34%; ke 19%. Calcule o WACC.
- *Gabarito:* pesos 60% e 40%; kd = 16,15% × 0,66 = **10,66%**; WACC = 0,6 × 19% + 0,4 × 10,66% = 11,40% + 4,26% ≈ **15,7%**.
- *Erro típico:* não aplicar (1 − t) (WACC ≈ 17,9%) ou pesar pelo patrimônio contábil.

**P11 · O5 · decidir · → A5, §3**
Uma empresa tem quase nenhuma dívida, como a WEG. Vale o trabalho de calcular o custo da dívida para o WACC? Por quê?
- *Gabarito:* quase não muda: com a dívida pesando ~2%, o WACC fica colado no ke (14,9% × 15% na WEG); o esforço deve ir para o ke (beta e prêmio).
- *Erro típico:* achar que dívida barata derruba o WACC mesmo quando ela é minúscula.

**P12 · O5 · interpretar · → A5**
Uma empresa troca ações por dívida: a dívida passa de 10% para 50% do valor. O WACC "pela conta de antes", mantendo o ke, caiu de 15% para 12%. O que falta nessa conta?
- *Gabarito:* com mais dívida, o lucro do acionista fica mais arriscado e o ke (e o beta) sobe; manter o ke fixo superestima a queda do WACC.
- *Erro típico:* aceitar a queda como "dinheiro de graça".

**P13 · O6 · refutar · → §2, A5**
"Para avaliar qualquer ação, desconto pelo CDI: é o custo de oportunidade." Responda.
- *Gabarito:* o CDI é a alternativa sem risco de bolsa; o custo de oportunidade de uma ação é a alternativa de risco parecido, então soma-se o prêmio (beta × prêmio).
- *Erro típico:* aceitar porque "custo de oportunidade" está certo na teoria.

**P14 · O6 · refutar · → A3, A5**
"A ação X tem beta 0,4; é praticamente renda fixa." Responda com o caso da WEG.
- *Gabarito:* a WEG teve beta 0,41 em 2025–2026 e volatilidade de ~31% ao ano; beta mede só o movimento junto com a bolsa, e a correlação de 0,28 mostra que o resto do movimento é próprio da ação.
- *Erro típico:* confundir beta com volatilidade.

**P15 · O7 · refutar · → IA1, A2**
Pedido o ke com título nominal de 12,5%, default spread de 2% e prêmio total do Brasil de 7%, beta 1, a IA respondeu 19,5%. O que está errado e qual o certo?
- *Gabarito:* somou o prêmio ao título cheio, contando o risco-país duas vezes; certo: (12,5% − 2%) + 7% = **17,5%**.
- *Erro típico:* aceitar porque "a soma está certa".

**P16 · O7 · refutar · → IA2, A3**
A IA calculou um beta de 2,4 para uma ação cuja volatilidade é menor que a do índice e cuja correlação com ele é 0,5. Que erro provável ela cometeu?
- *Gabarito:* com correlação 0,5 e volatilidade menor que a do índice, o beta tem de ser menor que 0,5; ela provavelmente inverteu os eixos (beta do índice contra a ação) ou misturou preços com retornos.
- *Erro típico:* aceitar o número porque veio de uma planilha.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6, P7 · O4: P8, P9 · O5: P10, P11, P12 · O6: P13, P14 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** custo de capital, CAPM e WACC em §2; caso WEG em §3; fórmula, nominal/real e prazo em A1; régua, default spread e risco-país em dobro em A2; beta, correlação, frequência e ajuste em A3; prêmio do Brasil e caminho em US$ em A4; WACC, pesos de mercado e crenças em A5; IA1 e IA2. A conta de Fisher vem da aula 1.4 A1 (já escrita).
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 1 · calcular 5 · achar 1 · diferenciar 1 · decidir 2 · refutar 4 · interpretar 2. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Fatos: Damodaran jul/2026 (via `05` §2, lido 2026-12-15); régua da aula 3.10; COTAHIST 2025–2026 da B3 e DFP 2025 da WEG (CVM), lidos 2026-12-15. Beta, correlação, ke e WACC da WEG e o caso base de 15%: [análise], contas nossas. Alíquota de 34% e ajuste de Blume: [não verificado].
