# Banco de perguntas — Aula 12.7 — Fluxo de caixa descontado

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 10.7 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 12.7 da GRADE ("projetar FCFF/FCFE, calcular valor terminal e sensibilidade"; cobre CFG 6.6 · CNPI · AF6; fontes `05` §2, §6 item 7), com `05` §2 (fórmulas, valor terminal, erros comuns), com a leitura do CFA sobre fluxo de caixa livre e com Damodaran sobre o valor terminal (g ≤ taxa livre; reinvestimento = g ÷ ROC), e com a DFP 2025 e o ITR 3T26 da WEG. Sem seção do caderno destinada.

**1. Conceitos**
- FCD: projetar, valor terminal, descontar, passar à ação → §2
- fluxo de caixa livre (aula 10.4) → §2, A2
- FCFF × FCFE e a taxa de cada um → A1
- reinvestimento = g ÷ ROIC → A2
- valor terminal; crescimento perpétuo; múltiplo de saída → §2, A3
- valor da firma × valor das ações; não controladores → §2, A4
- sensibilidade; DCF reverso → A5

**2. Números e contas**
- VP de cada fluxo: FCFF ÷ (1 + WACC)^t → §3, IA1 (e aula 1.5 A1)
- FCFF = NOPAT × (1 − g ÷ ROIC) → §3, A2, IA2
- VT = FCFF(n+1) ÷ (WACC − g), trazido por (1 + WACC)^n → §3, A3, IA1
- peso do VT no total → §3, §4, IA1
- valor por ação = (EV + caixa líquido − não controladores) ÷ ações → §3, A4
- tabela taxa × g; DCF reverso (busca por tentativa / atingir meta) → A5, IA2

**3. Como fazer**
- tirar NOPAT, ROIC, caixa, dívida, não controladores e ações dos arquivos (DFP, ITR, B3) → A2, A4, Exercício (e aulas 10.6 A5, 10.7 A3, 10.8 A1, 11.1 A3)
- montar a planilha de 5 anos + VT → §3, A3, Exercício
- montar a sensibilidade e o DCF reverso → A5, Exercício

**4. Julgamento**
- um ano de FCL não é base (capital de giro de 2025) → A2
- crescimento recente parado (12 meses até set/2026) × premissa de 10% → A2
- g perpétuo abaixo do crescimento nominal da economia e da taxa; reinvestimento acompanha g → A3
- ROIC eterno? (ROIC = WACC na perpetuidade: 14,37 × 17,06) → A3
- coerência fluxo × taxa; arrendamentos × dívida → A1, A4
- valor abaixo do preço não é veredito → §3, A5

**5. Crenças erradas (e o caso que refuta)**
- "o DCF dá o preço certo" → faixa de 13,57 a 23,42 (A5)
- "basta repetir o fluxo do último ano" → FCL 2025 de 3,76 com 3,96 presos em giro (A2, A5)
- "valor abaixo do preço = ação cara" → DCF reverso (A5)
- "crescer é sempre bom" → com ROIC 10%, crescer 10% consome todo o NOPAT (A2)

**6. Casos reais**
- FCD didático da WEG: NOPAT 6,65; ROIC 38%; 10% por 5 anos; 5% depois; WACC 15% → EV 70,04 (69% VT); R$ 17,06 × R$ 47,40 → §3
- sensibilidade e DCF reverso (~27% a.a. por 10 anos; WACC ~8,7%) → A5
- lucro de 12 meses parado (6,27 × 6,38) → A2

**7. Ligações**
- vem de: aula 1.5 (VP, → aula 1.5 A1), aula 10.4 (capex e FCL, → aula 10.4 A2, A4), aula 10.6 (12 meses, → aula 10.6 A5), aula 10.7 (NOPAT e ROIC, → aula 10.7 A3), aula 10.8 (dívida líquida, → aula 10.8 A1), aula 11.1 (ações, → aula 11.1 A3), aula 12.1 (valor intrínseco e o que o preço embute, → aula 12.1 A1, A4), aula 12.3 (ROIC × custo de capital, → aula 12.3 A1, A2), aula 12.4 (múltiplos, → aula 12.4 A5), aula 12.5 (Gordon, → aula 12.5 A1, A3), aula 12.6 (WACC, → aula 12.6 §3, A5)
- vai para: 12.8 (cenários e margem de segurança), 12.9 (tese e relatório)
- confunde-se com: FCFF × FCFE; valor da firma × valor de mercado das ações; FCL simples (FCO − capex) × FCFF projetado

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar os passos do FCD e diferenciar FCFF de FCFE (§2, A1)
- **O2** calcular o fluxo livre projetado pela regra do reinvestimento (A2)
- **O3** calcular o valor terminal e o peso dele no valor (A3)
- **O4** passar do valor da firma ao valor por ação, com dados da CVM e da B3 (A4)
- **O5** decidir o que fazer com um valor diferente do preço, usando sensibilidade e DCF reverso (A5)
- **O6** refutar as crenças erradas (A2, A5)
- **O7** conferir um FCD feito por IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com suas palavras, por que um FCD precisa de um valor terminal.
- *Gabarito:* a empresa continua gerando caixa depois dos anos projetados; como não se projeta ano a ano para sempre, junta-se tudo o que vem depois num valor, na data final, supondo crescimento constante (Gordon).
- *Erro típico:* "o valor terminal é o preço pelo qual vou vender a ação".

**P2 · O1 · diferenciar · → A1**
Qual a diferença entre FCFF e FCFE? Com que taxa se desconta cada um e o que cada resultado representa?
- *Gabarito:* FCFF é o fluxo para todos os financiadores, antes da dívida, descontado pelo WACC → valor da firma (depois tira a dívida líquida); FCFE é o fluxo depois de juros e de tomar/pagar dívida, descontado pelo ke → valor das ações direto.
- *Erro típico:* descontar o FCFE pelo WACC.

**P3 · O2 · calcular · → A2**
NOPAT de R$ 4 bi; ROIC de 16%; crescimento projetado de 8%. Qual o reinvestimento e o FCFF do próximo ano?
- *Gabarito:* NOPAT do ano 1 = 4 × 1,08 = **4,32**; reinvestimento = 8% ÷ 16% = 50% → **2,16**; FCFF = **2,16** bi.
- *Erro típico:* FCFF = 4,32 (sem reinvestir) ou reinvestimento = 8% do NOPAT.

**P4 · O2 · decidir · → A2**
O fluxo de caixa livre (FCO − capex) de uma empresa saltou de R$ 1,0 bi para R$ 2,4 bi num ano, porque ela reduziu estoques. Você usaria R$ 2,4 bi como base para crescer 10% ao ano? Por quê?
- *Gabarito:* não: a liberação de capital de giro é pontual, não se repete todo ano; parta do NOPAT com a regra do reinvestimento, ou normalize o capital de giro.
- *Erro típico:* projetar 2,4 crescendo 10% (o mesmo erro, ao contrário, do ano de 2025 da WEG).

**P5 · O3 · calcular · → A3**
FCFF do ano 5 = R$ 900 mi; crescimento perpétuo 4,5%; WACC 14%. Calcule o valor terminal no ano 5 e o valor de hoje.
- *Gabarito:* FCFF6 = 900 × 1,045 = **940,5**; VT = 940,5 ÷ 9,5% ≈ **R$ 9.900 mi**; hoje: 9.900 ÷ 1,14⁵ = 9.900 ÷ 1,925 ≈ **R$ 5.142 mi**.
- *Erro típico:* usar o FCFF do ano 5 sem crescer um ano, ou não trazer o VT para hoje.

**P6 · O3 · interpretar · → A3, §4**
Num FCD, o VP dos 5 anos é R$ 12 bi e o VP do valor terminal, R$ 36 bi. O que isso diz sobre o resultado?
- *Gabarito:* 75% do valor (36 ÷ 48) depende do que acontece depois do ano 5 — crescimento perpétuo, retorno e taxa; o resultado é muito sensível a essas premissas e precisa de sensibilidade.
- *Erro típico:* achar que é um erro de conta, ou que os 5 anos são "a parte importante".

**P7 · O3 · decidir · → A3**
Um modelo usa crescimento perpétuo de 9% com inflação esperada de 4,5% e taxa livre em reais de 10,5%. O que você muda e por quê?
- *Gabarito:* reduzir o g para perto da inflação mais algum crescimento real (bem abaixo da taxa livre): 9% para sempre faria a empresa crescer mais que a economia e ficar maior que ela; e o reinvestimento precisa acompanhar o g.
- *Erro típico:* aceitar porque "a empresa cresceu 9% nos últimos anos".

**P8 · O4 · calcular · → A4**
Valor da firma de R$ 30 bi; caixa e aplicações R$ 2 bi; empréstimos R$ 9 bi; não controladores R$ 0,5 bi; 1,5 bilhão de ações. Qual o valor por ação?
- *Gabarito:* dívida líquida = 9 − 2 = 7; ações = 30 − 7 − 0,5 = **22,5** bi; ÷ 1,5 = **R$ 15,00**.
- *Erro típico:* somar a dívida ou esquecer os não controladores (R$ 15,33).

**P9 · O4 · achar · → A4 (e aulas 10.8 A1, 11.1 A3)**
Onde você encontra, para uma companhia aberta, a dívida, o caixa, a participação de não controladores e o número de ações para passar do valor da firma ao valor por ação?
- *Gabarito:* dívida, caixa e aplicações e não controladores no balanço consolidado da DFP/ITR (dados abertos da CVM; contas de empréstimos, caixa, aplicações e "participação dos acionistas não controladores"); número de ações na página da empresa na B3 ou na composição do capital da DFP.
- *Erro típico:* tirar o número de ações de um site de cotações sem data.

**P10 · O5 · calcular · → A5**
Com WACC de 12% seu FCD dá R$ 30; com 14%, R$ 24; com 16%, R$ 20. A ação está a R$ 26. Em que faixa de taxa o preço se encaixa e o que você diz sobre a ação?
- *Gabarito:* entre 12% e 14% de taxa; o preço embute uma taxa de ~13%; não dá para dizer "cara" ou "barata" sem julgar se ~13% é coerente com o risco (aula 12.6) e com as outras premissas.
- *Erro típico:* olhar só o caso base de 14% e dizer "está cara".

**P11 · O5 · interpretar · → A5, §3**
No DCF reverso da WEG, o preço de R$ 47,40 exigia NOPAT crescendo ~27% ao ano por 10 anos, ou WACC de ~8,7%. Interprete esses dois números.
- *Gabarito:* o mercado ou espera crescimento muito maior por muito mais tempo que o caso base (NOPAT 11 vezes maior em 10 anos), ou desconta a WEG a uma taxa bem menor (abaixo da régua em reais, como empresa global de receita em dólar), ou as duas coisas; cabe à tese julgar se é plausível. Não é veredito de caro.
- *Erro típico:* "o mercado está errado" ou "nosso modelo está errado", sem examinar as premissas.

**P12 · O5 · decidir · → A5, A2**
Você montou o FCD de uma empresa com crescimento de 15% por 5 anos. O lucro dos últimos 12 meses ficou estável. Que dois passos você faz antes de usar o resultado?
- *Gabarito:* testar o crescimento (sensibilidade: 0%, 5%, 10%, 15%) e reconciliar a premissa com o dado recente (ITR, 12 meses); escrever por que 15% seria plausível (fato e fonte).
- *Erro típico:* manter 15% porque "é a média histórica".

**P13 · O6 · refutar · → A5**
"Fiz um DCF: a ação vale R$ 31,47. Ela está a R$ 30, então está barata." Responda.
- *Gabarito:* um FCD dá uma faixa do tamanho das premissas; dois pontos de taxa mudam o valor em ~25%; R$ 31,47 contra R$ 30 está dentro do erro; precisa de sensibilidade, cenários (aula 12.8) e margem de segurança.
- *Erro típico:* confiar nos centavos.

**P14 · O6 · refutar · → A2**
"Crescer sempre aumenta o valor da empresa." Responda com a regra do reinvestimento.
- *Gabarito:* reinvestimento = g ÷ ROIC; com ROIC baixo, crescer consome o caixa (ROIC 10% e g 10% → reinveste tudo); crescer só cria valor com ROIC acima do custo de capital (aula 12.3).
- *Erro típico:* aceitar porque "mais lucro é melhor".

**P15 · O7 · refutar · → IA1, A3**
A IA calculou o valor terminal certo, R$ 5 bi no ano 5, e somou os R$ 5 bi direto ao VP dos fluxos. O que está errado?
- *Gabarito:* o VT está na data do ano 5; precisa ser trazido para hoje, dividindo por (1 + WACC)⁵, antes de somar.
- *Erro típico:* aceitar porque a fórmula do VT estava certa.

**P16 · O7 · refutar · → IA2, A2, A4**
Num FCD feito pela IA, o FCFF de cada ano é igual ao NOPAT, e a dívida líquida foi somada ao valor da firma. Aponte os dois erros e o efeito de cada um.
- *Gabarito:* FCFF = NOPAT ignora o reinvestimento (crescer sem investir) e infla o valor; somar a dívida em vez de tirar também infla o valor das ações.
- *Erro típico:* corrigir só um dos dois.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6, P7 · O4: P8, P9 · O5: P10, P11, P12 · O6: P13, P14 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** passos do FCD em §2; caso WEG em §3; peso do VT em §3 e §4; FCFF × FCFE em A1; reinvestimento, base de um ano e 12 meses em A2; VT, g perpétuo e ROIC eterno em A3; da firma à ação em A4; sensibilidade, DCF reverso e crenças em A5; IA1 e IA2. Onde achar os dados vem das aulas 10.6 A5, 10.7 A3, 10.8 A1 e 11.1 A3 (já escritas).
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta (a função "atingir meta" aparece na IA2 como um jeito de fazer a conta da A5, que já ensina a busca por tentativa).
- **Contagem por tipo:** explicar 1 · calcular 4 · achar 1 · diferenciar 1 · decidir 3 · refutar 4 · interpretar 2. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Fatos: DFP 2025 e ITR 3T26 da WEG (CVM, dados abertos), número de ações e preço (B3), lidos 2026-12-15; fórmulas e regras de valor terminal de `05` §2 (CFA 2026; Damodaran). Modelo, sensibilidade e DCF reverso: [análise], contas nossas (script `dcf.py`).
