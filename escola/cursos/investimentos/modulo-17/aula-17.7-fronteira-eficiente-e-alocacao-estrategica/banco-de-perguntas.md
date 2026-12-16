# Banco de perguntas — Aula 17.7 — Fronteira eficiente e alocação estratégica

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 17.5 A2` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.7 da GRADE ("explicar a fronteira de Markowitz com 2–3 ativos e escolher uma alocação"; pré-req. 17.6; C-Pro I 4; era a v0 15.3), com `08` §1 (C-Pro I: Markowitz, alocação), com o CFA IPS 2010 (seção 3b: pesos-alvo com faixas) e com as aulas 2.7, 3.10, 17.2, 17.4, 17.5 e 17.6.

**1. Conceitos**
- carteira dominada → §2
- fronteira eficiente (Markowitz, 1952) → §2
- carteira de menor risco → A2
- alocação estratégica (pesos-alvo com faixas) × tática → §2, A4

**2. Números e contas**
- retorno e risco de uma mistura de dois ativos (fórmula da 17.5) → A1
- quando a curva "dobra": ρ < σmenor ÷ σmaior → A1
- média mensal × 12 e desvio × √12 (e por que não misturar com o anualizado) → A1
- misturar o CDI com uma carteira de risco: quase uma reta → A2

**3. Como fazer**
- montar a tabela de misturas e marcar as dominadas → §3, A2; Exercício
- escolher o ponto com um teto de risco → A3
- escrever a escolha em pesos-alvo e faixas → A4
- testar a escolha em metades do período → A5

**4. Julgamento**
- a fronteira não escolhe: o perfil (teto) escolhe → A3
- a fronteira não vê a finalidade (renda mensal isenta) → A3, A5
- tática é aposta e precisa de regra para voltar → A4
- o otimizador abandona o que foi mal no passado; erro de estimativa → A5
- CDI bruto × FII de preço: não estão na mesma conta → §3; aula 3.10 A3

**5. Crenças erradas (e o caso que refuta)**
- "a fronteira diz a carteira certa para mim" → A3, A5
- "o ponto de maior retorno é o melhor" → A5
- "a fronteira do passado vale para o futuro" → A5 (as duas metades)
- "tática é onde se ganha dinheiro" → A4, A5

**6. Casos reais**
- XFIX11 × BOVA11, fev/2025–nov/2026: tabela 100/0 a 0/100; não dobra (ρ 0,545) → §3, A1
- BOVA11 × IVVB11 (ρ −0,61): mistura com 6,8% de risco, menos que cada um → A1
- CDI/XFIX11/BOVA11: 30/40/30 dominada pela 50/20/30; C1 dominada pela 80/0/20; XFIX11 = 0% em toda a fronteira → §3, A2
- metades do período: retornos de ~20% → ~9–10%; correlação 0,46 → 0,74 → A5

**7. Ligações**
- vem de: 17.6 (risco que fica), 17.5 (fórmula de dois ativos), 17.4 (anualizar), 17.2 (perfil), 2.7 (desvio padrão), 3.10 (mesma conta)
- vai para: 17.8 (diversificar de verdade); rebalanceamento e política mais adiante no módulo (menção)
- confunde-se com: "a melhor carteira"; recomendação de investimento

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que é uma carteira dominada e a fronteira eficiente (§2)
- **O2** calcular retorno e risco de misturas de dois ativos e dizer quando a curva dobra (A1)
- **O3** montar a tabela de três ativos, achar as dominadas e a carteira de menor risco (§3, A2)
- **O4** escolher um ponto pelo teto de risco e escrevê-lo como alocação estratégica, diferenciando da tática (A3, A4)
- **O5** criticar a fronteira do passado e refutar as crenças (A5)
- **O6** conferir uma fronteira feita por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique o que é uma carteira dominada e por que a fronteira eficiente é "a borda de cima e à esquerda" do gráfico risco × retorno.
- *Gabarito:* dominada é a que tem outra com mais retorno e o mesmo ou menos risco (ou menos risco e o mesmo ou mais retorno). Tiradas as dominadas, sobram as misturas em que mais retorno só vem com mais risco: elas ficam na borda de cima (mais retorno) e da esquerda (menos risco).
- *Erro típico:* achar que a fronteira é "as carteiras de maior retorno".

**P2 · O1 · decidir · → §2**
Mistura M: 11% de retorno e 4% de risco. Mistura N: 11% e 6%. Mistura O: 14% e 6%. Quais são dominadas?
- *Gabarito:* N é dominada por M (mesmo retorno, menos risco) e por O (mais retorno, mesmo risco). M e O não são dominadas entre si.
- *Erro típico:* marcar M como dominada por ter retorno menor que O.

**P3 · O2 · calcular · → A1; aula 17.5 A2**
Ativo A: retorno 10%, risco 8%. Ativo B: retorno 18%, risco 24%. Correlação 0,3. Calcule retorno e risco de 70% A + 30% B.
- *Gabarito:* retorno = 0,7 × 10 + 0,3 × 18 = **12,4%**. Variância = 0,49 × 0,0064 + 0,09 × 0,0576 + 2 × 0,7 × 0,3 × 0,3 × 0,08 × 0,24 = 0,003136 + 0,005184 + 0,002419 = 0,010739 → risco ≈ **10,4%**.
- *Erro típico:* risco = 0,7 × 8 + 0,3 × 24 = 12,8%, sem a correlação.

**P4 · O2 · calcular · → A1**
Nos ativos da P3, alguma mistura tem menos risco que o ativo A sozinho? Use a regra da aula.
- *Gabarito:* σA ÷ σB = 8 ÷ 24 = 0,33; a correlação (0,3) é menor que 0,33 → sim, a curva dobra um pouco: há mistura com um pouco de B e risco abaixo de 8%.
- *Erro típico:* "nunca, porque B é mais arriscado".

**P5 · O2 · explicar · → A1**
Por que a aula avisa para não misturar, na mesma tabela, o retorno "média mensal × 12" com o retorno acumulado e anualizado da aula 17.4?
- *Gabarito:* são contas diferentes do mesmo período (a média aritmética × 12 é a que a fórmula de Markowitz usa; o anualizado composto dá outro número, ex.: 14,1% × 14,9% na C1); misturar as duas deixa a comparação torta.
- *Erro típico:* achar que a diferença é arredondamento.

**P6 · O3 · interpretar · → §3, A2**
Na tabela do A2, 60% CDI + 40% XFIX11 deu 12,3% de retorno e 2,8% de risco; o CDI sozinho deu 13,4% e 0,3%. O que isso diz, e o que você confere antes de concluir "tire o FII"?
- *Gabarito:* a 60/40 está dominada pelo CDI neste período. Antes de concluir: o FII entrou só com o preço (sem rendimentos) e o CDI bruto (não estão na mesma conta), o período é curto e foi ruim para FII, e a finalidade (renda mensal isenta) não aparece no gráfico.
- *Erro típico:* concluir que FII "não serve" a partir de 22 meses de preço.

**P7 · O3 · achar · → Exercício; aula 17.5 A2**
Para montar a sua própria fronteira com CDI, um ETF de fundos imobiliários e um ETF de ações, de onde vêm os dados e o que você calcula numa planilha?
- *Gabarito:* CDI mensal no SGS do Banco Central (série 4391); fechamentos mensais dos ETFs no COTAHIST da B3; calcula retorno mensal, média × 12, desvio × √12 e correlações, e depois retorno e risco de cada mistura.
- *Erro típico:* usar o retorno anunciado de um site sem saber se é bruto, líquido, preço ou total.

**P8 · O4 · decidir · → A3**
Com a tabela do A2 e um teto de risco de 3,5% ao ano, qual mistura você escolheria, e o que mais você precisaria saber da pessoa antes de escrever a alocação?
- *Gabarito:* a de maior retorno com risco ≤ 3,5%: 80/0/20 (14,9%; 3,5%). Antes de escrever: a finalidade (ex.: renda mensal), o prazo e as restrições, que o gráfico não vê.
- *Erro típico:* escolher a de maior retorno da tabela, ignorando o teto.

**P9 · O4 · diferenciar · → A4**
Diferencie alocação estratégica de alocação tática, com um exemplo de cada.
- *Gabarito:* estratégica: pesos-alvo de longo prazo com faixas (ex.: renda fixa 60% [55–65], FII 20% [15–25], ações 20% [15–25]); muda com a vida ou a política. Tática: desvio temporário por visão de mercado (ex.: "subo ações para 25% porque acho que estão baratas"); é aposta e precisa de regra para voltar.
- *Erro típico:* chamar de tática qualquer mudança de peso.

**P10 · O4 · achar · → A4**
Que documento de referência a aula cita para "pesos-alvo por classe, com faixas permitidas", e qual a frase?
- *Gabarito:* CFA Institute, *Elements of an Investment Policy Statement for Individual Investors* (2010): "An asset allocation policy should designate target allocations to each asset class, with allowable ranges around the targets".
- *Erro típico:* atribuir a frase a Markowitz.

**P11 · O4 · decidir · → A4**
Seu alvo é 20% em ações (faixa 15–25%). Um amigo diz que a bolsa vai subir e você leva as ações a 30% "por uns meses". O que mudou na sua carteira, e o que falta?
- *Gabarito:* você fez alocação tática, e fora da faixa: é uma aposta, não a estratégia. Falta uma regra escrita para voltar ao alvo (quando e como); sem ela, a tática vira a nova estratégia sem decisão.
- *Erro típico:* "é só ajustar a estratégia, já que agora acredito mais na bolsa".

**P12 · O5 · interpretar · → A5**
Nas duas metades do período, a mistura 60/20/20 rendeu 18,6% (2025) e 10,2% (2026), e a correlação bolsa × FII foi de 0,46 a 0,74. O que isso ensina sobre usar a fronteira?
- *Gabarito:* retorno e correlação mudam de um período para o outro; a fronteira do passado é um retrato e a "melhor" mistura muda com ele. Serve para descartar o claramente pior, não para cravar a mistura do futuro.
- *Erro típico:* escolher o período que "deu a resposta certa".

**P13 · O5 · explicar · → A5**
O que é o "efeito traiçoeiro" do otimizador citado na aula, e como ele apareceu no caso do XFIX11?
- *Gabarito:* o cálculo da "melhor" mistura dá peso grande ao que foi bem no passado e zero ao que foi mal; pequenos erros ou um ano atípico viram pesos extremos. O XFIX11, com um ano ruim e só o preço, saiu de toda a fronteira.
- *Erro típico:* achar que o otimizador "descobriu" que FII é ruim.

**P14 · O5 · refutar · → A3, A5**
"Rodei a fronteira e ela me disse a carteira certa: 75% CDI e 25% bolsa." Responda.
- *Gabarito:* a fronteira só diz as misturas não dominadas com aqueles dados; o ponto vem do teto de risco (perfil), a finalidade e as restrições não estão no gráfico, e os dados são do passado. É uma checagem, não a dona da carteira.
- *Erro típico:* aceitar porque "é matemática".

**P15 · O6 · interpretar · → IA1**
A IA montou a tabela de misturas calculando o risco como média ponderada dos riscos. O que muda, e para que lado?
- *Gabarito:* falta o termo da correlação; com correlação menor que 1, o risco real da mistura é **menor** que a média ponderada. A tabela exagera o risco das misturas e esconde o ganho da diversificação.
- *Erro típico:* achar que a média é uma boa aproximação.

**P16 · O6 · interpretar · → IA2, A5**
A IA respondeu: "a carteira ótima é 37,42% CDI, 0,00% FII e 62,58% ações". O que você pede a seguir?
- *Gabarito:* as duas metades do período (a mistura aguenta?), a separação entre dado e estimativa, a mesma conta para todos os ativos (preço × total; bruto × líquido) e o teto de risco e a finalidade; e lembrar que duas casas decimais dão falsa certeza.
- *Erro típico:* arredondar e adotar.

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4, P5 · O3: P6, P7 · O4: P8, P9, P10, P11 · O5: P12, P13, P14 · O6: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** dominada e fronteira em §2; caso XFIX11/BOVA11 e o CDI em §3; fórmula, dobra e média × 12 em A1 (aula 17.5 A2); tabela de três ativos, dominadas e menor risco em A2; teto e finalidade em A3; estratégica × tática e a frase do CFA em A4; metades, otimizador e crenças em A5; onde achar os dados no Exercício (e aula 17.5 A2); IA no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta. O índice de Sharpe não é cobrado (aula 17.11).
- **Contagem por tipo:** explicar 3 · calcular 2 · achar 2 · diferenciar 1 · decidir 3 · refutar 1 · interpretar 4. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. Dados: COTAHIST 2025–2026 e SGS 4391, contas nossas [análise]; tetos de risco dos três investidores [exemplo]. Referência de Markowitz (1952) conferida na Econlib; texto do artigo não aberto. Frase do CFA IPS 2010 conferida no PDF em 2026-12-16.
