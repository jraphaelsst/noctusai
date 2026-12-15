# Banco de perguntas — Aula 1.4 — Taxa real

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando"; `→ aula 1.3 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 1.4 da GRADE ("calcular a taxa real pela fórmula de Fisher e mostrar por que 'rendeu 10%' pode ser pouco"; cobre CFA IF, C-Pro I 1.7), com `08` §2 (M1: "taxa real") e com o caderno M3 §1 (conceito e conta vêm para esta aula; aplicação à régua fica em 3.3 e 3.10).

**1. Conceitos**
- taxa nominal (antes da inflação) × taxa real (poder de compra) → §2
- "nominal" aqui × "nominal" da aula 1.2 A3 → §2
- fórmula de Fisher → §2, A1
- juro real negativo → §3, A5
- real realizada × real esperada → §4, A3
- expectativa de inflação (Focus) → A3
- taxa real líquida → A4

**2. Números e contas**
- real = (1 + n) ÷ (1 + π) − 1: CDI 13,65% / IPCA 4,82% → 8,42% (subtração 8,83%) → §2
- 11% / 4% → 6,73% (× 7%) (pausa do caderno M3 §1) → A1
- caminho de volta: IPCA + 7,49% com 4,82% → 12,67% → A1
- erro da subtração com taxas altas: 50% / 47% ao mês → 2,0% × 3% → A1
- mês com mês: nov/2026 0,97% / 0,36% → 0,61% → A2
- cenários: 13,65% com π de 4% → 9,28%; de 6% → 7,22% → A3
- real líquida: 11,26% / 4,82% → 6,14% (bruta 8,42%) → A4
- 2021: CDI 4,44%, poupança 2,99%, IPCA 10,06% → −5,11%, −6,42%; 2015: 13,26% / 10,67% → 2,34%; 10% → −0,61% → §3

**3. Como fazer**
- a conta em três passos e na planilha → A1, A5
- casar os períodos: série 13522 do mês final × rendimento acumulado dos mesmos 12 meses → A2
- Calculadora do Cidadão: corrigir pelo CDI e pelo IPCA, dividir → A5
- onde ver expectativas: Relatório Focus (BCB) → A3

**4. Julgamento**
- a mesma taxa nominal pode ser muita ou pouca: depende da inflação do mesmo período → §3
- rendimento nominal garantido ≠ ganho real garantido → §4
- título que paga inflação + taxa troca a incerteza da inflação por oscilação de preço (só menção; módulo 3) → §4, A3
- comparar pela taxa real líquida → A4
- duas perguntas diante de "rendeu X%" [análise] → §5

**5. Crenças erradas (e o caso que refuta)**
- "taxa real é subtrair" → 8,42% × 8,83%; 2,0% × 3% (§2, A1, A5)
- "rendeu, então ganhei" → 2021 (§3, A5)
- "a poupança protege da inflação" → 2021: −6,42% (A5)
- "13% é sempre um bom rendimento" → 2015 × 2026 (§3)

**6. Casos reais**
- 2021 e 2015 (BCB/SGS 4391, 195, 13522) → §3
- dez/2026 (CDI 13,65%, IPCA 4,82%) → §2, §3
- Tesouro IPCA+ 2035 a IPCA + 7,49% em dez/2026 (caderno M3 §3) → A1

**7. Ligações**
- vem de: aula 1.2 (mesmo período, → aula 1.2 §2, A1; "nominal" de contrato, → aula 1.2 A3), aula 1.3 (IPCA, acumular, Calculadora do Cidadão, → aula 1.3 A2, A5), aula 0.4 (CDB líquido 11,26%, → aula 0.4 A3), aula 0.6 (IPCA+ oscila, → aula 0.6 §3)
- vai para: 1.5 (taxa real como taxa de desconto), 3.2 (IR em detalhe), 3.3 (Tesouro IPCA+), 3.5 (inflação implícita), 3.10 (a régua real líquida), 7.x (DY de FII × taxa real)
- confunde-se com: nominal (antes da inflação) × nominal (de contrato); real bruta × real líquida; realizada × esperada

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a diferença entre taxa nominal e taxa real e por que se divide (§2)
- **O2** calcular a taxa real e o caminho de volta (A1)
- **O3** casar os períodos da taxa e da inflação (A2)
- **O4** diferenciar taxa real realizada de esperada e montar cenários (§4, A3)
- **O5** calcular a taxa real líquida e explicar o efeito do imposto (A4)
- **O6** encontrar os dados e calcular a taxa real de um período passado (A5)
- **O7** refutar as crenças erradas com casos reais (§3, A5)
- **O8** criticar a conta de taxa real feita por uma IA (§7)

## Banco de perguntas

**P1 · O2 · calcular · → §2, A1** *(do caderno M3, P1)*
O CDI rendeu 12% e a inflação foi 5%. Qual o ganho real?
- *Gabarito:* 1,12 ÷ 1,05 − 1 = **6,67%**.
- *Erro típico:* 7% (subtrair), que exagera o ganho.

**P2 · O1 · explicar · → §2**
Explique por que a taxa real não é simplesmente "taxa menos inflação".
- *Gabarito:* porque a inflação também reduz o poder de compra do próprio rendimento: o dinheiro ganho no ano chega em reais que compram menos. Por isso se divide (1 + taxa) por (1 + inflação). A subtração é uma aproximação que exagera o ganho, e o erro cresce com as taxas.
- *Erro típico:* "dá quase igual, então tanto faz" (com taxas altas, não dá).

**P3 · O2 · calcular · → A1**
Um título paga a inflação mais 6,5% ao ano. Se a inflação for de 4%, qual a taxa nominal?
- *Gabarito:* 1,065 × 1,04 − 1 = **10,76%**.
- *Erro típico:* 6,5 + 4 = 10,5% (somar).

**P4 · O2 · calcular · → A1**
Numa inflação muito alta, uma aplicação rendeu 20% no mês e a inflação do mês foi 15%. Qual o ganho real, e qual seria o erro da subtração?
- *Gabarito:* 1,20 ÷ 1,15 − 1 ≈ **4,35%**; a subtração daria 5%, um exagero de ~15% sobre o ganho.
- *Erro típico:* aceitar 5%.

**P5 · O3 · calcular · → A2**
Num mês, o CDI rendeu 0,85% e o IPCA do mês foi 0,40%. Qual o ganho real no mês?
- *Gabarito:* 1,0085 ÷ 1,0040 − 1 ≈ **0,45%**.
- *Erro típico:* dividir a taxa anual do CDI pela inflação do mês.

**P6 · O3 · decidir · → A2**
Você quer saber o ganho real do seu CDB entre março do ano passado e fevereiro deste ano. Que inflação você usa, e onde acha?
- *Gabarito:* o IPCA acumulado nos mesmos 12 meses, que é a série 13522 do SGS no mês de fevereiro (fim do período). Ou a Calculadora do Cidadão pelo IPCA com as mesmas datas.
- *Erro típico:* usar a inflação do "ano passado" (janeiro a dezembro), que é outro período.

**P7 · O4 · diferenciar · → A3**
Qual a diferença entre taxa real realizada e taxa real esperada? Dê um exemplo de cada.
- *Gabarito:* a realizada usa a inflação que já aconteceu: mede o resultado (ex.: CDI de 2021, −5,11%). A esperada usa uma inflação estimada: é um cenário (ex.: CDI de 13,65% com inflação esperada de 4% → 9,28%).
- *Erro típico:* tratar a esperada como garantida.

**P8 · O4 · calcular · → A3**
Um CDB paga 11% ao ano por um ano. Monte dois cenários de ganho real: inflação de 3,5% e de 7%.
- *Gabarito:* 1,11 ÷ 1,035 − 1 ≈ **7,25%**; 1,11 ÷ 1,07 − 1 ≈ **3,74%**.
- *Erro típico:* dar um número só, como se a inflação fosse conhecida.

**P9 · O4 · decidir · → A1, A3**
Para 4 anos, você pode escolher um título prefixado a 13% ao ano ou um que paga a inflação mais 6,5% ao ano. A partir de que inflação média o segundo rende mais?
- *Gabarito:* quando 1,065 × (1 + π) > 1,13 → π > 1,13 ÷ 1,065 − 1 ≈ **6,1% ao ano**. Abaixo disso, o prefixado rende mais; acima, o atrelado à inflação.
- *Erro típico:* 13 − 6,5 = 6,5% (subtração).

**P10 · O5 · calcular · → A4**
Um investimento rendeu 10% bruto em um ano, com 15% de IR sobre o ganho, e a inflação foi 4,5%. Qual o ganho real bruto e o real líquido?
- *Gabarito:* bruto: 1,10 ÷ 1,045 − 1 ≈ **5,26%**. Líquido: 10% × 0,85 = 8,5%; 1,085 ÷ 1,045 − 1 ≈ **3,83%**.
- *Erro típico:* aplicar o IR só sobre o ganho real (o IR incide sobre o ganho nominal inteiro).

**P11 · O5 · explicar · → A4**
Por que o imposto de renda pesa mais sobre o ganho real do que a alíquota sugere?
- *Gabarito:* porque ele incide sobre todo o ganho nominal, inclusive a parte que só repôs a inflação. O corte em reais é calculado sobre um ganho maior que o ganho real; proporcionalmente, o ganho real perde mais (na aula: 17,5% no nominal virou ~27% no real).
- *Erro típico:* "o imposto tira 15% de tudo, igual".

**P12 · O6 · achar · → A5**
Descreva como usar a Calculadora do Cidadão para achar a taxa real da poupança num ano.
- *Gabarito:* em "Correção de valores", aba "Poupança", corrigir um valor (ex.: R$ 1.000) do início ao fim do ano; na aba "Índices de preços", IPCA, corrigir o mesmo valor nas mesmas datas; real = valor pela poupança ÷ valor pelo IPCA − 1.
- *Erro típico:* subtrair os dois valores corrigidos, ou usar datas diferentes.

**P13 · O7 · refutar · → §3, A5**
"Poupança é segura porque nunca perde para ninguém." Responda com um caso real.
- *Gabarito:* em 2021 a poupança rendeu 2,99% e a inflação foi 10,06%: ganho real de −6,42%. O saldo em reais subiu, o poder de compra caiu. Rendimento positivo não é ganho real.
- *Erro típico:* olhar só o extrato em reais.

**P14 · O7 · interpretar · → §3**
Dois anos: no ano A, o CDI rendeu 13,26% e a inflação foi 10,67%; no ano B, o CDI rendeu 13,65% e a inflação foi 4,82%. O que estes números dizem sobre "o CDI rende uns 13%"?
- *Gabarito:* a mesma taxa nominal deu ganhos reais muito diferentes: 2,34% no ano A (2015) e 8,42% no ano B (dez/2026). O que importa é a taxa contra a inflação do mesmo período.
- *Erro típico:* concluir que os dois anos foram iguais para quem aplicou.

**P15 · O8 · interpretar · → §7, A2, A4**
Uma IA escreveu: "seu fundo rendeu 9% em 2026; descontando a inflação de 2025 (4,26%), seu ganho real foi de 4,74%". Aponte os erros.
- *Gabarito:* (1) período errado: o rendimento de 2026 tem de ser comparado à inflação dos mesmos 12 meses; (2) subtraiu em vez de dividir (o certo seria 1,09 ÷ 1,0426 − 1 ≈ 4,55% com aquela inflação); (3) não disse se os 9% são brutos ou líquidos de imposto.
- *Erro típico:* corrigir só um dos três.

**P16 · O8 · interpretar · → §7, A4**
A IA diz: "seu CDB rendeu 13,65% em 12 meses e a inflação foi de 4,82%; seu ganho real foi de 8,42%". A conta de divisão está certa. O que falta?
- *Gabarito:* é a taxa real bruta. O imposto incide sobre o ganho nominal inteiro: com IR de 17,5%, o líquido é 11,26%, e a real líquida é 1,1126 ÷ 1,0482 − 1 ≈ 6,14%. Para comparar investimentos, a régua é a real líquida.
- *Erro típico:* comparar investimentos pela taxa real bruta.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P2 · O2: P1, P3, P4 · O3: P5, P6 · O4: P7, P8, P9 · O5: P10, P11 · O6: P12 (e P6) · O7: P13, P14 · O8: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** conceito, Fisher e por que dividir em §2; três passos, caminho de volta e erro com taxas altas em A1; mesmo período, série 13522 e mês com mês em A2; realizada × esperada, cenários e o limite de inflação (P9) em A1 e A3; IR sobre todo o ganho em A4; Calculadora do Cidadão (abas CDI, Poupança e Índices de preços) em A5 e na aula 1.3 A5; casos de 2021 e 2015 em §3; erros da IA em §7; demonstração com IA (IA1, IA2) e a saída da IA de P16 em §7.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 2 · calcular 6 · achar 1 · diferenciar 1 · decidir 2 · refutar 1 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. Traz do caderno M3 o §1 inteiro (fórmula, crença da subtração, caminho de volta, a pausa de 11%/4% e a P1). Casos novos conferidos nas séries do BCB/SGS (4391, 195, 13522, 433), lidas em 2026-12-15; Relatório Focus citado sem números.
- **2026-12-15 (ordem nova):** a aula passa a seguir Da prática → Aprofundando → Com a IA; o §7 Com a IA vira demonstração (IA1 básico, IA2 aprofundando) e mantém os erros típicos da versão anterior, então as perguntas que apontam para §7 continuam válidas. Acrescentada P16 (O8, interpretar a saída da IA na IA2, → §7). Total: 16.
