# Banco de perguntas — Aula 1.2 — Taxas equivalentes e ponto percentual

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando"; `→ aula 1.1 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 1.2 da GRADE ("converter taxa mensal em anual e vice-versa; diferenciar 'subiu 2 pontos' de 'subiu 2%'"; cobre CFA IF, C-Pro I 1.7), com `08` §2 (M1: "equivalência") e com o caderno M3 §0 (item "ponto percentual", que vem para esta aula).

**1. Conceitos**
- taxas equivalentes → §2
- taxa proporcional (só nos simples) → §2, A1
- ponto percentual × variação percentual → §2, §3, A4
- ponto-base → A4
- ano de 252 dias úteis (Selic, CDI) → A2
- taxa nominal × efetiva; capitalização → A3

**2. Números e contas**
- (1 + ao ano) = (1 + ao mês)¹²; 1% ao mês = 12,68% ao ano → §2
- regra geral: (1 + i)^(novo ÷ velho) − 1; 2% a.m. = 26,82% a.a.; 13,65% a.a. = 1,07% a.m. = 6,61% ao semestre; 18% a.a. = 1,39% a.m. → A1
- 13,65% a.a. → 0,0508% por dia útil; 21 du → 1,07%; 19 du → 0,97% → A2
- 12% nominal capitalizada mensalmente → 12,68% efetiva → A3
- variação = novo ÷ antigo − 1; Selic −1,25 p.p. / −8,3%; Prefixado +2,93 p.p. / +22,6%; IPCA +0,56 p.p. / +13,1% → §2, §3
- +10% −10% = −1%; −50% exige +100% → A4

**3. Como fazer**
- converter na planilha: `=(1+i)^12-1`, `=(1+i)^(1/12)-1`, `=(1+i)^(1/252)-1` → A5
- planilha mostra "−1,25%" numa diferença de taxas: ler como pontos → A5
- teste da conversão: anual equivalente > mensal × 12 → A1
- ler uma notícia de juros: pontos? %? período? [análise] → §5

**4. Julgamento**
- aproximação proporcional só para ideia rápida; decidir com a equivalente → §4
- comparar ofertas pela taxa efetiva, no mesmo período (CET) → A3
- a escolha entre "pontos" e "%" pode ser usada para causar efeito → §3
- o CDI do mês varia com os dias úteis mesmo com a taxa parada → A2
- evitar grandes quedas importa (só menção; módulo 2) → A4

**5. Crenças erradas (e o caso que refuta)**
- "taxa mensal × 12 = anual" → 1% = 12,68% (§2, A5)
- "18% ao ano = 1,5% ao mês" → 1,39% (A1)
- "a Selic subiu 0,5%" → subiu 0,5 ponto (§2, A5)
- "subiu 10% e caiu 10%, fiquei igual" → −1% (A4)

**6. Casos reais**
- Selic 15,00% (19/06/2025, SGS 432) → 13,75% (dez/2026) → §3
- taxa do Prefixado 2031: 12,94% → 15,87% (23→26/10/2026, Tesouro Transparente, caderno M3 §6) → §3
- IPCA 12m: 4,26% (dez/2025) → 4,82% (nov/2026), SGS 13522 → §3
- CDI out × nov/2026 e os dias úteis (SGS 4391) → A2

**7. Ligações**
- vem de: aula 1.1 (juros compostos, → aula 1.1 §2, A1), aula 0.5 (conversão curta e CET, → aula 0.5 A2, §2), aula 0.6 (o caso da eleição, → aula 0.6 §3)
- vai para: 1.3 (inflação acumulada), 1.4 (taxa real), 1.6 (taxas de dívida ao mês e ao ano), 2.2–2.3 (Selic, Copom, CDI e "% do CDI"), 2.4 (taxa sobe, preço cai), módulo 3 (títulos)
- confunde-se com: proporcional × equivalente; nominal × efetiva; ponto × por cento

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que são taxas equivalentes e por que a proporcional erra nos compostos (§2)
- **O2** calcular a conversão entre quaisquer períodos, inclusive dia útil (A1, A2)
- **O3** diferenciar taxa nominal de taxa efetiva e calcular a efetiva (A3)
- **O4** diferenciar ponto percentual, ponto-base e variação percentual, e calcular cada um (§2, §3, A4)
- **O5** explicar a matemática das quedas (A4)
- **O6** fazer as conversões numa planilha e ler a diferença de taxas como pontos (A5)
- **O7** criticar uma notícia ou uma resposta de IA sobre taxas (§3, §5, §7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que 2,5% ao mês não é o mesmo que 30% ao ano quando os juros são compostos.
- *Gabarito:* porque, nos compostos, os juros de cada mês entram na base do mês seguinte; a taxa anual que leva ao mesmo valor é (1,025)¹² − 1 ≈ 34,49%. 30% é a taxa proporcional, que só vale nos juros simples.
- *Erro típico:* "é o mesmo, só muda a forma de escrever".

**P2 · O2 · calcular · → A1**
Converta 22% ao ano para uma taxa ao mês equivalente.
- *Gabarito:* 1,22^(1/12) − 1 ≈ **1,67% ao mês**.
- *Erro típico:* 22 ÷ 12 = 1,83% (proporcional), que exagera a taxa mensal.

**P3 · O2 · calcular · → A1**
Um empréstimo cobra 1,15% ao mês. Qual a taxa ao ano equivalente?
- *Gabarito:* 1,0115¹² − 1 ≈ **14,71% ao ano**.
- *Erro típico:* 13,8% (1,15 × 12).

**P4 · O2 · calcular · → A2**
Com a Selic a 10% ao ano (base 252), quanto rende um dia útil? E um trimestre de 63 dias úteis?
- *Gabarito:* dia: 1,10^(1/252) − 1 ≈ **0,0378%**; 63 du: 1,10^(63/252) − 1 = 1,10^(1/4) − 1 ≈ **2,41%**.
- *Erro típico:* dividir por 365 ou por 4 (2,5%).

**P5 · O2 · explicar · → A2**
A Selic não mudou entre dois meses, mas o CDI rendeu 1,05% num e 0,95% no outro. Como isso é possível?
- *Gabarito:* a taxa anual é contada em dias úteis (base 252); o rendimento do mês depende de quantos dias úteis ele teve. Um mês com feriados tem menos dias úteis e rende menos (em 2026: outubro 21 du, 1,07%; novembro 19 du, 0,97%).
- *Erro típico:* "o CDI caiu", confundindo rendimento do mês com taxa anual.

**P6 · O3 · diferenciar · → A3**
Um contrato diz "taxa de 24% ao ano, capitalizada mensalmente". Qual a taxa ao mês e qual a taxa efetiva ao ano?
- *Gabarito:* ao mês: 24 ÷ 12 = 2%; efetiva: 1,02¹² − 1 ≈ **26,82% ao ano**. Os 24% são a taxa nominal.
- *Erro típico:* dizer que a efetiva é 24%, ou calcular 1,24^(1/12) para achar a mensal (aqui a capitalização manda dividir).

**P7 · O3 · decidir · → A3**
Duas propostas de empréstimo: A, "18% ao ano, capitalizados mensalmente"; B, "1,45% ao mês". Qual é mais barata?
- *Gabarito:* A: 1,5% ao mês (18 ÷ 12), efetiva 1,015¹² − 1 ≈ 19,56% ao ano. B: 1,45% ao mês, efetiva 1,0145¹² − 1 ≈ 18,85%. **B é mais barata.** Compare sempre a efetiva no mesmo período (e o CET).
- *Erro típico:* escolher A "porque 18% parece menor que 1,45 × 12 = 17,4%" (comparou nominal com proporcional).

**P8 · O4 · calcular · → §2, A4**
A taxa de um título foi de 14,25% para 9,50% ao ano. Diga a mudança em pontos percentuais, em pontos-base e em por cento.
- *Gabarito:* −4,75 p.p.; −475 pontos-base; 9,50 ÷ 14,25 − 1 ≈ **−33,3%**.
- *Erro típico:* dizer "caiu 4,75%".

**P9 · O4 · diferenciar · → §2, §3**
Uma manchete diz "inflação sobe 20%" e outra, sobre o mesmo dado, "inflação sobe 0,8 ponto". Elas podem estar certas ao mesmo tempo? Dê um exemplo de números que façam isso.
- *Gabarito:* sim: uma mede a variação relativa, a outra a diferença. Ex.: de 4,0% para 4,8% ao ano: +0,8 p.p. e 4,8 ÷ 4,0 − 1 = +20%. A escolha da forma muda a impressão (§3).
- *Erro típico:* dizer que uma das duas é falsa.

**P10 · O4 · achar · → A5**
Na planilha, você digitou `=9,5%-14,25%` e apareceu "−4,75%". O que esse número é, e qual fórmula dá a variação em por cento?
- *Gabarito:* é a diferença entre duas taxas: −4,75 **pontos percentuais**, apesar do sinal de %. A variação em por cento é `=9,5%/14,25%-1` ≈ −33,3%.
- *Erro típico:* ler "−4,75%" como variação em por cento.

**P11 · O5 · calcular · → A4**
Um fundo caiu 30% e depois subiu 30%. Onde ele está em relação ao início? E quanto precisava subir para voltar ao início?
- *Gabarito:* 0,7 × 1,3 = 0,91: **−9%** do início. Para voltar: 1 ÷ 0,7 − 1 ≈ **+42,9%**.
- *Erro típico:* "voltou ao início".

**P12 · O5 · refutar · → A4**
Um amigo diz: "se a minha cota caiu 15% e depois subiu 15%, estou no zero a zero." Responda com a conta.
- *Gabarito:* 0,85 × 1,15 = 0,9775: está **2,25% abaixo**. As variações se multiplicam, não se somam.
- *Erro típico:* aceitar o zero a zero.

**P13 · O6 · achar · → A5**
Escreva as fórmulas de planilha para: (a) 1,33% ao mês → ao ano; (b) 16% ao ano → ao mês.
- *Gabarito:* (a) `=(1+1,33%)^12-1` ≈ 17,18%; (b) `=(1+16%)^(1/12)-1` ≈ 1,24%.
- *Erro típico:* `=1,33%*12` e `=16%/12`.

**P14 · O7 · interpretar · → §3, §5**
Uma notícia diz: "Copom corta Selic em 0,5%, de 13,75% para 13,25%". O que está impreciso, e como você reescreveria?
- *Gabarito:* a mudança de uma taxa é em pontos: "corta a Selic em 0,5 ponto percentual (50 pontos-base), de 13,75% para 13,25%". Em por cento, a queda foi de 13,25 ÷ 13,75 − 1 ≈ −3,6%.
- *Erro típico:* achar que "0,5%" e "0,5 ponto" são a mesma coisa.

**P15 · O7 · interpretar · → §7, A1**
Uma IA respondeu: "20% ao ano equivale a 1,67% ao mês (20 ÷ 12)". Está certo? Qual o valor certo?
- *Gabarito:* errado: é a taxa proporcional. A equivalente é 1,20^(1/12) − 1 ≈ **1,53% ao mês**.
- *Erro típico:* aceitar porque "a conta de dividir está certa".

**P16 · O7 · interpretar · → §7, A2**
A IA escreveu: "o CDI de 13,65% ao ano rende 13,65 ÷ 365 = 0,037% por dia". Que dois erros há na conta?
- *Gabarito:* (1) a base: o CDI conta 252 dias úteis, não 365 dias corridos; (2) a conta: dividir dá a taxa proporcional; o certo é a equivalente, 1,1365^(1/252) − 1 ≈ 0,05% por dia útil.
- *Erro típico:* corrigir só a base (13,65 ÷ 252) e continuar dividindo.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3, P4, P5 · O3: P6, P7 · O4: P8, P9, P10 · O5: P11, P12 · O6: P13 (e P10) · O7: P14, P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** equivalência e proporcional em §2; regra geral, ida e volta e o teste em A1; base 252, dias úteis e o caso out/nov em A2; nominal, efetiva, capitalização e "compare a efetiva" em A3; pontos, pontos-base, variação e quedas em §2, §3 e A4; fórmulas e o "−1,25% que é ponto" em A5; o hábito de leitura em §5; erros da IA em §7; demonstração com IA (IA1, IA2) e a saída da IA de P16 em §7.
- **Todo item do mapa tem seção:** sim. "% do CDI" fica para a aula 2.3, como na GRADE.
- **Contagem por tipo:** explicar 2 · calcular 5 · achar 2 · diferenciar 2 · decidir 1 · refutar 1 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 15 perguntas. Traz do caderno M3 §0 o item "ponto percentual" (12,94% → 15,87%). Fatos novos conferidos: base 252 (B3, lido 2026-12-15), Selic 15% em 19/06/2025 (SGS 432), IPCA 12m dez/2025 e nov/2026 (SGS 13522).
- **2026-12-15 (ordem nova):** a aula passa a seguir Da prática → Aprofundando → Com a IA; o §7 Com a IA vira demonstração (IA1 básico, IA2 aprofundando) e mantém os erros típicos da versão anterior, então as perguntas que apontam para §7 continuam válidas. Acrescentada P16 (O7, interpretar a saída da IA na IA2, → §7). Total: 16.
