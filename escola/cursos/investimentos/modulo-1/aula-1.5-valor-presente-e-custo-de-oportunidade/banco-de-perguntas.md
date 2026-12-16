# Banco de perguntas — Aula 1.5 — Valor presente, valor futuro e custo de oportunidade

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando"; `→ aula 1.4 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 1.5 da GRADE ("trazer um valor futuro a valor presente com uma taxa de desconto e explicar a taxa como 'o que eu ganharia na alternativa'"; cobre CFA IF, Damodaran), com `05` §1 e §5 item 1, com `08` §2 (M1: "VP × VF") e com o caderno M3 §1.1 (conceito vem para esta aula; a régua fica em 3.10).

**1. Conceitos**
- capitalizar × descontar → §2
- valor presente, valor futuro, taxa de desconto → §2, A1
- um real hoje vale mais que um real amanhã → §2
- custo de oportunidade: melhor alternativa comparável (risco, prazo, líquida) → §2, A2
- risco eleva a taxa (só a ideia; módulo 2) → §4, A2
- regra de ouro: real com real, nominal com nominal → A3
- séries: aportes e parcelas → A4

**2. Números e contas**
- VP = VF ÷ (1 + i)ⁿ: R$ 14.000 em 2 anos a 13,65% → R$ 10.839 → §2
- sensibilidade: 8% → R$ 12.003; 16% → R$ 10.404 → §4
- PU do Prefixado 2031: 1.000 ÷ 1,1294^4,15 ≈ 603 (oficial R$ 603,15); a 15,87% → R$ 542,58 → §3
- R$ 1.000 em 5 anos: CDI → R$ 527,42 → A1
- R$ 15.000 em 2 anos: bruta → R$ 11.613; líquida 11,71% → R$ 12.020 → A2
- real 7,49% → R$ 696,88; nominal: R$ 1.265,38 a 12,67% → ≈ R$ 696,9; mistura → R$ 550,76 → A3
- aporte com juros: R$ 63.269 em 60 meses a 0,92% → R$ 795 (início do mês: R$ 788; sem juros R$ 1.054) → A4
- VP de 12 parcelas de R$ 1.000 a 0,92% → R$ 11.313 → A4

**3. Como fazer**
- os quatro passos e a conferência → A1
- três perguntas para escolher a taxa → A2
- funções VP, PGTO (e VF) e o sinal de menos → A5
- Calculadora do Cidadão → "Aplicação com depósitos regulares" (depósito no início do mês) → A4
- escrever a alternativa antes da conta [análise] → §5

**4. Julgamento**
- o valor presente é tão bom quanto a taxa → §4
- a taxa líquida pode virar a resposta → A2
- dinheiro incerto pede taxa maior → §4, A2
- taxa líquida aplicada mês a mês é aproximação → A4

**5. Crenças erradas (e o caso que refuta)**
- "R$ 1.000 daqui a 5 anos = R$ 1.000" → R$ 527,42 (A1, A5)
- "qualquer taxa serve" → sensibilidade e o caso dos R$ 15.000 (§4, A2, A5)
- "dinheiro parado não custa nada" → custo de oportunidade (A2, A5)
- "posso descontar valor real com o CDI" → R$ 550,76 sem sentido (A3)

**6. Casos reais**
- Tesouro Prefixado 2031, 23 e 26/10/2026 (Tesouro Transparente, caderno M3 §6) → §3
- Tesouro IPCA+ 2035 a IPCA + 7,49% (dez/2026, caderno M3 §3) → A3

**7. Ligações**
- vem de: aula 1.1 (VF, função VF, → aula 1.1 §2, A4), aula 1.2 (conversão, → aula 1.2 A1; dias úteis, → aula 1.2 A2; o salto da taxa, → aula 1.2 §3), aula 1.4 (real × nominal, caminho de volta, → aula 1.4 A1), aula 0.6 (meta da Bia, → aula 0.6 A2; queda do Prefixado, → aula 0.6 §3), aula 0.5 (CDI líquido, → aula 0.5 A2)
- vai para: 1.6 (à vista × parcelado), 2.4 (juros sobem, preço cai), 3.3 e 3.7 (PU e preço dos títulos), 3.10 (a régua), 7.x e 12.x (preço justo por desconto de fluxos)
- confunde-se com: capitalizar × descontar; taxa bruta × líquida; real × nominal; depósito no início × no fim do mês

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar valor presente e por que um real hoje vale mais que amanhã (§2)
- **O2** calcular o valor presente de um valor futuro e comparar opções em datas diferentes (§2, A1)
- **O3** escolher a taxa de desconto como custo de oportunidade (risco, prazo, líquida) (A2)
- **O4** aplicar a regra de ouro real × nominal (A3)
- **O5** calcular o aporte de uma meta com juros e o valor presente de parcelas (A4)
- **O6** fazer as contas na planilha e na Calculadora do Cidadão (A4, A5)
- **O7** interpretar o preço de um título prefixado como valor presente (§3)
- **O8** criticar uma conta de valor presente feita por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que R$ 1.000 hoje valem mais que R$ 1.000 daqui a um ano, mesmo sem inflação.
- *Gabarito:* porque os R$ 1.000 de hoje podem ser aplicados e virar mais que R$ 1.000 em um ano; esperar tem o custo de não aplicar (custo de oportunidade). A inflação só aumenta a diferença.
- *Erro típico:* "só por causa da inflação".

**P2 · O2 · calcular · → A1**
Quanto valem hoje R$ 25.000 a receber daqui a 4 anos, com taxa de desconto de 11% ao ano?
- *Gabarito:* 25.000 ÷ 1,11⁴ ≈ **R$ 16.468,27**.
- *Erro típico:* 25.000 × (1 − 0,11 × 4) = R$ 14.000 (desconto "simples"), ou 25.000 ÷ 1,44.

**P3 · O2 · decidir · → §2, A1**
Um parente propõe devolver um empréstimo assim: R$ 4.000 hoje ou R$ 5.000 daqui a 3 anos. A sua alternativa segura rende 10% ao ano líquido. Qual aceita?
- *Gabarito:* VP de R$ 5.000 = 5.000 ÷ 1,1³ ≈ R$ 3.756,57 < R$ 4.000: **aceite os R$ 4.000 hoje**.
- *Erro típico:* escolher R$ 5.000 "porque é mais".

**P4 · O3 · explicar · → A2**
Que três perguntas você faz para escolher a taxa de desconto de um valor futuro?
- *Gabarito:* a alternativa tem risco parecido? tem prazo parecido? é líquida de imposto? A taxa é o que você ganharia, de verdade, na melhor alternativa comparável.
- *Erro típico:* "uso sempre o CDI do dia", sem pensar em risco, prazo e imposto.

**P5 · O3 · calcular · → A2**
Você vai receber R$ 9.000 sem imposto daqui a 2 anos. A sua alternativa é um CDB de 12% ao ano, com 15% de IR sobre o ganho no resgate. Qual a taxa líquida da alternativa, e quanto valem hoje os R$ 9.000?
- *Gabarito:* ganho em 2 anos: 1,12² − 1 = 25,44%; líquido: 25,44% × 0,85 = 21,62%; taxa líquida ao ano: 1,2162^(1/2) − 1 ≈ 10,28%. VP = 9.000 ÷ 1,2162 ≈ **R$ 7.400**. (Com a taxa bruta, daria R$ 7.175: subestima.)
- *Erro típico:* usar a taxa bruta.

**P6 · O3 · decidir · → §4, A2**
Duas promessas de R$ 10.000 daqui a 2 anos: uma de um título do governo, outra de um amigo que já atrasou pagamentos. Você usaria a mesma taxa de desconto para as duas? Por quê?
- *Gabarito:* não. A do amigo tem risco de não chegar; a taxa tem de ser maior, e o valor presente, menor. A taxa do título do governo serve para o dinheiro quase certo.
- *Erro típico:* mesma taxa "porque o valor e o prazo são iguais".

**P7 · O4 · diferenciar · → A3**
Qual a diferença entre descontar "R$ 2.000 em poder de compra de hoje, daqui a 8 anos" e "R$ 2.000 no extrato, daqui a 8 anos"? Que taxa vai com cada um?
- *Gabarito:* o primeiro é um valor **real**: desconta-se com taxa real (ex.: 7% → 2.000 ÷ 1,07⁸ ≈ R$ 1.164). O segundo é **nominal**: desconta-se com taxa nominal (ex.: 7% real com 4% de inflação → 1,07 × 1,04 − 1 = 11,28% → 2.000 ÷ 1,1128⁸ ≈ R$ 850,54).
- *Erro típico:* usar a mesma taxa nos dois.

**P8 · O4 · refutar · → A3**
Alguém diz: "para trazer a valor presente um aluguel que vai ser corrigido pela inflação, em reais de hoje, uso o CDI". Responda.
- *Gabarito:* valor em reais de hoje é valor real; o CDI é taxa nominal (inclui inflação). Misturar dá um valor presente baixo demais e sem sentido. Use uma taxa real (ex.: a do Tesouro IPCA+) ou projete o aluguel em reais nominais e desconte com a nominal.
- *Erro típico:* achar que "o CDI é a taxa certa para tudo".

**P9 · O5 · calcular · → A4**
Meta: R$ 50.000 em 36 meses, com uma aplicação de 0,9% ao mês. Quanto aplicar por mês, com depósito no fim do mês? E sem juros?
- *Gabarito:* 50.000 × 0,009 ÷ (1,009³⁶ − 1) ≈ **R$ 1.182 por mês**; sem juros: 50.000 ÷ 36 ≈ R$ 1.389.
- *Erro típico:* dividir pelo número de meses e chamar isso de "com juros".

**P10 · O5 · calcular · → A4**
Quanto valem hoje 24 parcelas de R$ 400, se a sua taxa é de 1% ao mês?
- *Gabarito:* 400 × (1 − 1,01⁻²⁴) ÷ 0,01 ≈ **R$ 8.497**, menos que os R$ 9.600 da soma.
- *Erro típico:* somar as parcelas (R$ 9.600).

**P11 · O5 · explicar · → A4**
A Calculadora do Cidadão dá um depósito um pouco menor do que a fórmula da aula para a mesma meta. Por quê?
- *Gabarito:* ela supõe o depósito no início de cada mês; cada depósito rende um mês a mais, então basta depositar um pouco menos (a fórmula da aula supõe o fim do mês).
- *Erro típico:* "a calculadora está errada".

**P12 · O6 · achar · → A5**
Escreva as fórmulas de planilha para: (a) o valor presente de R$ 20.000 em 6 anos a 10% ao ano; (b) o aporte mensal para R$ 40.000 em 48 meses a 0,85% ao mês.
- *Gabarito:* (a) `=VP(10%;6;0;-20000)` ≈ R$ 11.289,48; (b) `=PGTO(0,85%;48;0;-40000)` ≈ R$ 678.
- *Erro típico:* trocar as funções (VF no lugar de VP) ou a ordem dos argumentos.

**P13 · O7 · interpretar · → §3**
Um título prefixado paga R$ 1.000 em 3 anos. Hoje a taxa é 12% e o preço, ~R$ 712. Se a taxa subir para 14% amanhã, o preço sobe ou cai? Calcule aproximadamente.
- *Gabarito:* cai: 1.000 ÷ 1,14³ ≈ **R$ 675**. Taxa de desconto maior, valor presente menor.
- *Erro típico:* "sobe, porque a taxa é maior e eu ganho mais".

**P14 · O7 · explicar · → §3**
Por que se pode dizer que o preço de um Tesouro Prefixado "é um valor presente"?
- *Gabarito:* porque ele paga um valor fixo (R$ 1.000) numa data futura, e o preço de hoje é esse valor descontado pela taxa do dia: PU = 1.000 ÷ (1 + taxa)^prazo. Em 23/10/2026, 1.000 ÷ 1,1294^4,15 ≈ R$ 603, o preço oficial.
- *Erro típico:* "é o preço que o governo escolhe".

**P15 · O8 · interpretar · → §7, A2**
Uma IA respondeu: "R$ 20.000 em 3 anos, com um CDB de 12% bruto, valem hoje 20.000 × 1,12³ = R$ 28.098". O que está errado?
- *Gabarito:* multiplicou (capitalizou) em vez de dividir (descontar); e usou a taxa bruta, sem o IR. Com a taxa líquida (ganho de 3 anos × 0,85): (1,12³ − 1) × 0,85 ≈ 34,42% → VP ≈ 20.000 ÷ 1,3442 ≈ R$ 14.879.
- *Erro típico:* corrigir só a direção e manter a taxa bruta.

**P16 · O8 · interpretar · → §7, A3**
A IA calculou: "para ter daqui a 5 anos o poder de compra de R$ 1.000 de hoje, aplique hoje 1.000 ÷ 1,1267⁵ ≈ R$ 550". O que está errado?
- *Gabarito:* misturou um valor real (poder de compra de hoje) com uma taxa nominal (12,67%). Real com real: 1.000 ÷ 1,0749⁵ ≈ R$ 696,88. Ou nominal com nominal: os R$ 1.265 de daqui a 5 anos ÷ 1,1267⁵ ≈ R$ 697.
- *Erro típico:* achar que a diferença é arredondamento; é a regra de ouro quebrada.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3 · O3: P4, P5, P6 · O4: P7, P8 · O5: P9, P10, P11 · O6: P12 · O7: P13, P14 · O8: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** capitalizar, descontar, "um real hoje" e custo de oportunidade em §2; passos e conferência em A1; risco, prazo, líquida e o caso dos R$ 15.000 em A2 (a conta do IR sobre o ganho de 2 anos usa a tabela da aula 0.4 A3); dinheiro incerto em §4; real × nominal em A3 (com o caminho de volta da aula 1.4 A1); séries, Calculadora e depósito no início em A4; funções e sinal em A5; PU como valor presente em §3; erros da IA em §7; demonstração com IA (IA1, IA2) e a saída da IA de P16 em §7.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 4 · calcular 4 · achar 1 · diferenciar 1 · decidir 2 · refutar 1 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. Traz do caderno M3 o §1.1 (custo de oportunidade como taxa de desconto, R$ 696,88, regra de ouro) e usa os PUs do caso de 23→26/10/2026 (caderno M3 §6). Fato novo conferido: Calculadora do Cidadão, "Aplicação com depósitos regulares" (BCB, lido 2026-12-15).
- **2026-12-15 (ordem nova):** a aula passa a seguir Da prática → Aprofundando → Com a IA; o §7 Com a IA vira demonstração (IA1 básico, IA2 aprofundando) e mantém os erros típicos da versão anterior, então as perguntas que apontam para §7 continuam válidas. Acrescentada P16 (O8, interpretar a saída da IA na IA2, → §7). Total: 16.
