# Banco de perguntas — Aula 2.7 — Volatilidade: medir o sobe e desce

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando"; `→ aula 2.6 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 2.7 da GRADE ("calcular e interpretar o desvio padrão de uma série curta de retornos"; cobre C-Pro I 4, CFA IF; base de 12.6 e 17.5).

**1. Conceitos**
- retorno do período; média → §2, A1
- desvio, variância, desvio padrão → §2, A1
- volatilidade = desvio padrão dos retornos → §2
- amostra (n − 1) × população (n) → A1, A2
- faixa típica (média ± 1 dp) e a hipótese da distribuição normal → A3
- anualizar por √12 (hipótese de independência) → A3
- maior queda; o que a volatilidade não mede → §4, A4

**2. Números e contas**
- série exemplo: média 1, dp 1,58 (população 1,41) → A1
- Ibovespa 2018: média 1,37, dp 6,48, anual ≈ 22,4%, ano ≈ +15%; 7 de 12 na faixa; mai+jun ≈ −15,5% → §3, A2, A3, A4
- CDI 2018: média 0,52, dp 0,04, anual ≈ 0,13%, ano ≈ +6,4% → §3, A3

**3. Como fazer**
- conta à mão em cinco passos → A1
- planilha: MÉDIA, DESVPAD.A, DESVPAD.P, RAIZ; ano composto → A2
- séries no SGS para praticar → A5, exercício

**4. Julgamento**
- volatilidade alta não é ruim em si: depende do prazo → A5
- volatilidade baixa não é seguro (crédito, inflação) → §4, A4
- teste de estresse: média − 2 dp no mês em que precisar [análise] → §5

**5. Crenças erradas (e o caso que refuta)**
- "volátil = ruim" → bolsa 2018 rendeu mais (A5)
- "baixa volatilidade = seguro" → CDB de banco que quebra; CDI de 2021 (A4, A5)
- "a média diz tudo" → mesma média, balanços diferentes; ano ≠ 12 × média (§2, A2, A5)
- "a volatilidade de ontem é a de amanhã" (§4, A5)

**6. Casos reais**
- Ibovespa × CDI em 2018 (BCB) → §3

**7. Ligações**
- vem de: aula 2.6 (risco de mercado, → aula 2.6 A1, A4), aula 1.1 (planilha e compor, → aula 1.1 A1, A4), aula 0.1 (SGS, → aula 0.1 A2)
- vai para: 2.8 (o risco que a volatilidade não mede: crédito), 12.6 (retorno exigido), 17.5 (correlação e carteira)
- confunde-se com: desvio padrão × variância; mensal × anual; risco × volatilidade

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que a volatilidade mede (§2)
- **O2** calcular média e desvio padrão amostral à mão e na planilha (A1, A2)
- **O3** interpretar a faixa típica e anualizar a volatilidade (A3)
- **O4** interpretar a volatilidade de dois investimentos reais e o risco × retorno (§3)
- **O5** explicar o que a volatilidade não mede (§4, A4)
- **O6** refutar as crenças erradas (A5)
- **O7** criticar a conta de volatilidade feita por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique com suas palavras o que é volatilidade e dê um exemplo de duas séries com a mesma média e volatilidades diferentes.
- *Gabarito:* o tamanho típico do sobe e desce dos retornos em torno da média (desvio padrão). Ex.: +1, +1, +1 × +4, −2, +1.
- *Erro típico:* "é quanto o investimento rende".

**P2 · O2 · calcular · → A1**
Retornos: +2%, 0%, −3%, +5%, +1%. Média e desvio padrão amostral?
- *Gabarito:* média **1%**; desvios +1, −1, −4, +4, 0; quadrados 1, 1, 16, 16, 0 = 34; ÷ 4 = 8,5; √8,5 ≈ **2,92 pontos**.
- *Erro típico:* dividir por 5 (2,61) sem saber por quê, ou esquecer a raiz.

**P3 · O2 · explicar · → A1**
Por que, na conta do desvio padrão, os desvios são elevados ao quadrado?
- *Gabarito:* para tirar os sinais (os de cima e os de baixo não se anulam) e dar mais peso aos afastamentos grandes; a raiz no fim volta à unidade.
- *Erro típico:* "para o número ficar maior".

**P4 · O2 · achar · → A2**
Na planilha, com 24 retornos mensais nas células B1 a B24, que fórmula dá o desvio padrão amostral? E qual dá o retorno composto do período?
- *Gabarito:* =DESVPAD.A(B1:B24) (Excel em português); composto: produto de (1 + retorno) menos 1, como na aula 1.1.
- *Erro típico:* usar =MÉDIA(B1:B24)*24 como retorno do período.

**P5 · O3 · calcular · → A3**
Volatilidade mensal de 2,5 pontos. Anual aproximada?
- *Gabarito:* 2,5 × √12 ≈ **8,7% ao ano**.
- *Erro típico:* 2,5 × 12 = 30%.

**P6 · O3 · calcular · → A3**
Uma volatilidade anual de 18%. Qual a mensal aproximada?
- *Gabarito:* 18 ÷ √12 ≈ **5,2 pontos ao mês**.
- *Erro típico:* 18 ÷ 12 = 1,5.

**P7 · O3 · interpretar · → A3**
Um ativo tem média de 0,8% e desvio de 3 pontos ao mês. Qual a faixa típica? Num mês ele cai 6%: é raro?
- *Gabarito:* faixa típica de −2,2% a +3,8%; −6% está a cerca de 2,3 desvios abaixo da média: incomum, mas não impossível (e mercados reais têm mais extremos que o sino).
- *Erro típico:* "impossível, está fora da faixa".

**P8 · O4 · interpretar · → §3**
Em 2018, o Ibovespa teve desvio mensal de 6,48 pontos e rendeu ≈ 15%; o CDI, 0,04 ponto e ≈ 6,4%. O que esses números dizem sobre risco e retorno?
- *Gabarito:* o ativo que mais balançou rendeu mais naquele ano: retorno maior veio com volatilidade muito maior. Não é regra para todo ano.
- *Erro típico:* "a bolsa é sempre melhor" ou "a bolsa é sempre pior".

**P9 · O4 · decidir · → §3, §5**
Você vai precisar de um dinheiro em 6 meses. Um investimento tem média de 1,2% e desvio de 7 pontos ao mês; outro, média de 0,9% e desvio de 0,05. Qual combina com o prazo? Por quê?
- *Gabarito:* o segundo: com 6 meses, uma queda de dois desvios (−12,8% num mês) do primeiro poderia acontecer justo antes da data.
- *Erro típico:* escolher pela média.

**P10 · O5 · explicar · → §4, A4**
Cite dois riscos que a volatilidade não mostra, com um caso de cada.
- *Gabarito:* crédito (CDB de banco que quebra tem volatilidade quase zero até a liquidação — Master); inflação (CDI de 2021, estável, perdeu ~5% real).
- *Erro típico:* "a volatilidade mede todos os riscos".

**P11 · O5 · diferenciar · → A4**
Qual a diferença entre a volatilidade de um ano e a maior queda do mesmo ano? Dê o exemplo de 2018.
- *Gabarito:* volatilidade é o tamanho típico do balanço, sem ordem; maior queda é a pior sequência. Em 2018, dp 6,48 ao mês; maio e junho seguidos ≈ −15,5%.
- *Erro típico:* "são a mesma coisa".

**P12 · O6 · refutar · → A5**
"Investimento volátil é sempre ruim." Responda.
- *Gabarito:* depende do prazo e do uso: para a reserva, é ruim; para dinheiro de longo prazo, pode ser o preço de um retorno maior (bolsa em 2018).
- *Erro típico:* concordar.

**P13 · O6 · refutar · → A5, §2**
"Os dois fundos têm média de 1% ao mês, então são iguais." Responda.
- *Gabarito:* a média não diz o balanço; com desvios diferentes, a experiência e o risco de vender em baixa são diferentes.
- *Erro típico:* aceitar.

**P14 · O2 · calcular · → A1**
Retornos: +6%, −5%, +9%, −2%, +2%. Média e desvio amostral?
- *Gabarito:* média **2%**; desvios +4, −7, +7, −4, 0; quadrados 16, 49, 49, 16, 0 = 130; ÷ 4 = 32,5; √ ≈ **5,70 pontos**.
- *Erro típico:* esquecer de subtrair a média.

**P15 · O7 · refutar · → §7**
Uma IA diz: "desvio mensal de 3 pontos = volatilidade anual de 36%". Corrija.
- *Gabarito:* anualiza-se por √12: 3 × 3,46 ≈ **10,4%**.
- *Erro típico:* aceitar o × 12.

**P16 · O7 · interpretar · → §7, A2**
A IA calculou o desvio padrão dos 12 meses do Ibovespa de 2018 com a função DESVPAD.P e chegou a 6,20 pontos. O que você confere?
- *Gabarito:* a função: a .P divide por n (população); para uma amostra de meses usa-se a DESVPAD.A, que divide por n − 1 e dá 6,48. A IA deveria dizer qual usou. Com só 12 meses, a diferença não some.
- *Erro típico:* achar que tanto faz qual função; só em séries longas a diferença desaparece.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3, P4, P14 · O3: P5, P6, P7 · O4: P8, P9 · O5: P10, P11 · O6: P12, P13 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** conceito em §2; cinco passos e n − 1 em A1; fórmulas em A2 (compor da aula 1.1 A1); faixa típica e √12 (nos dois sentidos) em A3; caso 2018 em §3; limites em §4 e A4; crenças em A5; teste de estresse em §5; IA em §7; demonstração com IA (IA1, IA2) e a saída da IA de P16 em §7.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 3 · calcular 4 · achar 1 · diferenciar 1 · decidir 1 · refutar 3 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 15 perguntas. Fatos novos conferidos com a página aberta (lidos 2026-12-15): Ibovespa mensal 2018 (BCB/SGS 7832) e CDI mensal 2018 (SGS 4391); estatísticas [conta nossa]. Sem verificar em página oficial: nomes das funções do Excel em português.
- **2026-12-15 (ordem nova):** a aula passa a seguir Da prática → Aprofundando → Com a IA; o §7 Com a IA vira demonstração (IA1 básico, IA2 aprofundando) e mantém os erros típicos da versão anterior, então as perguntas que apontam para §7 continuam válidas. Acrescentada P16 (O7, interpretar a saída da IA na IA2, → §7). Total: 16.
