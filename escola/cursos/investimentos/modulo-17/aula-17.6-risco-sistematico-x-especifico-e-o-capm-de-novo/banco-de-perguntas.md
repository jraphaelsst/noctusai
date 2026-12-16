# Banco de perguntas — Aula 17.6 — Risco sistemático × específico e o CAPM de novo

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 12.6 A1` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.6 da GRADE ("separar o risco que a diversificação tira do que fica"; pré-req. 17.5 e 12.6; C-Pro I 4; era a v0 15.4), com `07` §7 (fatores), com as aulas 2.6, 2.7, 6.4, 6.11, 8.3, 12.6 e 17.5, e com o que as aulas anteriores prometeram ao módulo (2.6: sistemático × específico; 12.6 A1: "o CAPM só cobra pelo risco que a diversificação não tira").

**1. Conceitos**
- risco específico (diversificável) × sistemático (de mercado) → §2
- piso do risco de uma carteira → §2, A1
- beta como medida do sistemático; beta da carteira → §2, A2
- R² (correlação²): a parte que acompanha o índice → §3
- CAPM: só o sistemático é pago → A3

**2. Números e contas**
- variância de n ativos iguais: σ²/n + (1 − 1/n)ρσ²; piso √(ρσ²) → A1
- beta da carteira = média ponderada → A2
- retorno exigido de dois ativos com o mesmo σ e betas diferentes → A3
- queda esperada da carteira = beta × queda do índice → A2

**3. Como fazer**
- medir o risco de uma carteira real com dados da B3 → §3; Exercício
- medir o beta contra um índice dito e conferir pela média ponderada → A2
- ler o R² para saber quanto do risco é do mercado → §3, A4

**4. Julgamento**
- os primeiros ativos tiram muito risco; depois, quase nada → A1
- beta é sempre contra um mercado: dizer qual → A2
- carteira só de FII ainda carrega o risco do mercado de FII; mexer nele pede outras classes → A4
- série curta e só de preço: mecanismo, não previsão → §3

**5. Crenças erradas (e o caso que refuta)**
- "com vinte ativos não tenho mais risco" → A5 (piso de 16,4%)
- "ativo mais arriscado sempre paga mais" → A3, A5
- "beta baixo = seguro" → A5 (MXRF11, β 0,39, queda mensal de 22,4%)
- "diversificar é perder dinheiro" → §4, A5

**6. Casos reais**
- cinco FIIs, fev/2025–nov/2026: 7,2% → 4,9%; R² 0,80 com o XFIX11; outubro de 2026 → §3
- betas contra o XFIX11 e contra o BOVA11 → A2
- 26/10/2026: IFIX −5,68%, 97 fundos em queda → A4

**7. Ligações**
- vem de: 17.5 (correlação; risco de dois ativos), 12.6 (CAPM, beta), 2.6 (risco de mercado e concentração), 2.7 (desvio padrão), 6.4 (juros e tijolo), 6.11 (IFIX), 8.3 (concentração dentro do fundo)
- vai para: 17.7 (fronteira eficiente); as dimensões da diversificação mais adiante no módulo
- confunde-se com: volatilidade total; concentração dentro de um fundo (8.3)

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a diferença entre risco específico e sistemático e por que só um sai com a diversificação (§2)
- **O2** calcular o risco de uma carteira de n ativos iguais e o seu piso (A1)
- **O3** calcular e interpretar o beta de uma carteira, dizendo contra que índice (A2)
- **O4** explicar com o CAPM por que só o risco sistemático tem prêmio (A3)
- **O5** decidir o que fazer com o risco que sobra numa carteira só de FII e refutar as crenças (§3, A4, A5)
- **O6** conferir o trabalho de uma IA sobre riscos e betas (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com um exemplo de cada, a diferença entre risco específico e risco sistemático, e por que só o primeiro some quando se juntam muitos ativos.
- *Gabarito:* específico é o que acontece só com aquele ativo (ex.: o inquilino principal de um galpão sai); sistemático atinge quase todos ao mesmo tempo (ex.: alta dos juros). Os azares específicos de ativos diferentes não andam juntos e se compensam numa carteira grande; o sistemático pega todos na mesma direção.
- *Erro típico:* chamar de "específico" tudo o que é ruim para um ativo, inclusive a alta dos juros.

**P2 · O1 · diferenciar · → §2; aula 8.3 A1**
Qual a diferença entre o risco de concentração **dentro** de um fundo (aula 8.3) e o risco específico de um fundo **numa carteira**?
- *Gabarito:* dentro do fundo, é depender de um inquilino ou devedor no patrimônio do fundo; na carteira, é o fundo inteiro (com seus inquilinos, devedores e gestor) carregar riscos que só ele tem. Os dois são específicos e caem com diversificação, um no nível do fundo, outro no nível da carteira.
- *Erro típico:* achar que um fundo bem diversificado por dentro dispensa diversificar a carteira.

**P3 · O2 · calcular · → A1**
Ativos inventados com volatilidade de 25% e correlação de 0,2 entre todos. Calcule o risco da carteira com 1, 5 e infinitos ativos de pesos iguais.
- *Gabarito:* σ² = 0,0625. n=1: 25%. n=5: 0,0625/5 + 0,8 × 0,2 × 0,0625 = 0,0125 + 0,01 = 0,0225 → **15%**. Infinitos: √(0,2 × 0,0625) = √0,0125 ≈ **11,2%**.
- *Erro típico:* dividir a volatilidade por n (25/5 = 5%), como se não houvesse correlação.

**P4 · O2 · interpretar · → A1**
Na tabela do A1, o risco cai de 30% para 18,3% entre 1 e 10 ativos, e só de 18,3% para 16,4% de 10 para infinitos. O que isso diz sobre "quantos ativos ter"?
- *Gabarito:* os primeiros ativos tiram quase todo o risco específico; depois, cada ativo a mais tira pouco, e o resto é o piso sistemático, que mais ativos do mesmo mercado não tiram. O ganho de diversificar está em misturar coisas diferentes, não em contar muitas parecidas.
- *Erro típico:* concluir que "quanto mais ativos, sempre melhor, na mesma proporção".

**P5 · O2 · decidir · → A1**
Num mercado em que a correlação entre os ativos subiu de 0,3 para 0,7 (todos passaram a andar juntos), o que acontece com o piso do risco? Vale a pena comprar mais ativos desse mercado para compensar?
- *Gabarito:* o piso sobe (√(ρσ²) cresce com ρ): com σ = 30%, de 16,4% para ≈ 25,1%. Comprar mais ativos do mesmo mercado não baixa o piso; só misturar classes com correlação menor.
- *Erro típico:* "compro o dobro de ativos e o risco cai pela metade".

**P6 · O3 · calcular · → A2**
Carteira: 40% num fundo com beta 1,1, 35% num com beta 0,6 e 25% num com beta 0,2, todos contra o mesmo índice de FII. Qual o beta da carteira, e quanto ela tende a cair se o índice cair 6%?
- *Gabarito:* 0,4 × 1,1 + 0,35 × 0,6 + 0,25 × 0,2 = 0,44 + 0,21 + 0,05 = **0,70**; queda tendencial ≈ 0,70 × 6% = **4,2%** (tendência: o específico ainda mexe).
- *Erro típico:* somar os betas (1,9) ou tirar a média simples (0,63).

**P7 · O3 · achar · → A2; aula 12.6 A3**
Você quer o beta de um fundo imobiliário. Onde acha os dados, contra o que mede, e como confere a conta da carteira?
- *Gabarito:* fechamentos no COTAHIST da B3 (do fundo e do índice ou do ETF do índice, como o XFIX11), no mesmo período e frequência; beta = covariância ÷ variância do índice (ou inclinação na planilha); diz o índice usado; confere o beta da carteira medindo direto os retornos dela e comparando com a média ponderada.
- *Erro típico:* medir contra o Ibovespa sem perceber que o fundo segue outro mercado.

**P8 · O3 · interpretar · → A2**
Os betas dos mesmos cinco fundos foram de 0,20 a 1,15 contra o XFIX11 e de 0,02 a 0,28 contra o BOVA11. O que isso mostra?
- *Gabarito:* que o beta depende do índice escolhido: esses fundos seguem o mercado de fundos imobiliários e quase nada a bolsa de ações. "Beta baixo" contra o Ibovespa não quer dizer pouco risco de mercado de FII.
- *Erro típico:* concluir que FII "não tem risco de mercado" porque o beta contra o Ibovespa é baixo.

**P9 · O4 · calcular · → A3; aula 12.6 A1**
Taxa livre de 11% e prêmio de 6,5%. Ativo X: volatilidade 40%, beta 0,5. Ativo Y: volatilidade 25%, beta 1,0. Qual o retorno exigido de cada um pelo CAPM? Qual parece "mais arriscado" e qual exige mais retorno?
- *Gabarito:* X: 11% + 0,5 × 6,5% = **14,25%**; Y: 11% + 6,5% = **17,5%**. X balança mais (mais risco total, quase todo específico), mas Y exige mais, porque o CAPM paga só o risco sistemático.
- *Erro típico:* exigir mais de X por ter volatilidade maior.

**P10 · O4 · explicar · → A3**
Por que, segundo o raciocínio do CAPM, o mercado não paga prêmio pelo risco específico?
- *Gabarito:* porque qualquer investidor o elimina de graça, juntando ativos; se houvesse prêmio só por ele, todos comprariam o ativo dentro de carteiras diversificadas, o preço subiria e o prêmio sumiria. Fica pago só o risco que ninguém consegue tirar.
- *Erro típico:* "porque o risco específico é pequeno".

**P11 · O5 · decidir · → A4**
Sua carteira tem 9 fundos imobiliários de segmentos diferentes, e o R² dela com o IFIX é 0,85. Você quer reduzir o risco que sobra. Comprar o 10º fundo ajuda? O que ajudaria?
- *Gabarito:* pouco: 85% do movimento já é o mercado de FII, que mais um fundo não tira. Ajudaria misturar classes que reagem diferente aos mesmos choques (ex.: renda fixa pós-fixada, ativos ligados ao dólar), medindo a correlação.
- *Erro típico:* "mais um fundo, de outro segmento, resolve".

**P12 · O5 · interpretar · → §3**
Em outubro de 2026, o XFIX11 caiu 2,6% e quatro de cinco fundos caíram entre 1,3% e 4,1%. O que esse mês mostra sobre o tipo de risco?
- *Gabarito:* quedas simultâneas no mesmo mês apontam um choque de mercado (sistemático), não azares específicos; é o risco que fica numa carteira só de FII.
- *Erro típico:* procurar um problema em cada fundo.

**P13 · O5 · refutar · → A5**
"Tenho 25 ações, então a minha carteira não tem mais risco." Responda com a conta da aula.
- *Gabarito:* o risco específico caiu, mas o sistemático é um piso: no exemplo (σ 30%, ρ 0,3), mesmo infinitos ativos deixam ≈ 16,4% de volatilidade. 25 ações da mesma bolsa caem juntas numa crise.
- *Erro típico:* aceitar porque "25 é muito".

**P14 · O5 · refutar · → A5; aula 8.8**
"Esse fundo tem beta 0,3 contra o índice: é seguro." Responda.
- *Gabarito:* beta mede só a parte que acompanha o mercado; o risco próprio pode ser grande. O MXRF11, com beta ≈ 0,39 contra o XFIX11 no período, já teve queda mensal de 22,4%.
- *Erro típico:* confundir beta baixo com volatilidade baixa.

**P15 · O6 · interpretar · → IA1**
Você pediu à IA os riscos dos seus fundos e ela listou "alta dos juros" como risco específico de cada um e concluiu "carteira diversificada". O que está errado?
- *Gabarito:* juros atingem todos ao mesmo tempo: é sistemático; e ter vários fundos não garante diversificação se todos dependem dos mesmos fatores. Pedir de novo, separando as duas fatias.
- *Erro típico:* aceitar a lista porque é longa.

**P16 · O6 · interpretar · → IA2, A2**
A IA calculou o beta da sua carteira somando os betas dos fundos (0,5 + 0,9 + 0,4 = 1,8) e usou a volatilidade total no lugar do beta no CAPM. Corrija os dois erros.
- *Gabarito:* o beta da carteira é a média ponderada pelos pesos (com pesos iguais, 0,6), conferida medindo direto; o CAPM usa o beta, não a volatilidade total.
- *Erro típico:* corrigir só um dos dois.

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4, P5 · O3: P6, P7, P8 · O4: P9, P10 · O5: P11, P12, P13, P14 · O6: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** dois riscos em §2; caso dos cinco fundos e R² em §3; fórmula, tabela e piso em A1; beta da carteira, índice dito e conferência em A2 (onde achar o dado: aula 12.6 A3 e Exercício); CAPM com os dois ativos em A3 (aula 12.6 A1); risco que fica em FII em A4; crenças em A5 (queda de 22,4%: aula 8.8); IA no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 2 · calcular 3 · achar 1 · diferenciar 1 · decidir 2 · refutar 2 · interpretar 5. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. Dados: COTAHIST 2025–2026, contas nossas [análise] (retorno de preço, 22 meses). Fórmula de n ativos e os dois ativos P e Q: [exemplo]. Nobel de 1990 conferido na Econlib em 2026-12-16.
