# Banco de perguntas — Aula 4.6 — Custos e preço médio

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 4.4 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 4.6 da GRADE ("somar corretagem e taxas da B3 e calcular o preço médio de compra"; cobre C-Pro I 1.12; vem de C-M6 §7, custos, e `06` §1), com o caderno M6 §4 (parte geral do preço médio, destinada pela GRADE a 4.6), com o *Guia CVM Como funciona a bolsa* (custos, nota de corretagem) e com a tabela de tarifas da B3. O imposto do caderno M6 §4 (20%, DARF, dedo-duro, day trade) não é cobrado aqui: vai para 6.9.

**1. Conceitos**
- corretagem, tarifas da B3, custódia, spread → §2, A1
- preço médio como referência de custo → §2
- nota de corretagem → A2
- média ponderada → A3
- resultado da venda → §3, A4

**2. Números e contas**
- tarifas da B3: 0,030% (até R$ 3 mi/dia de média no mês); 0,0225% acima; day trade 0,023%; leilão 0,007% na negociação → §3, A1
- preço médio = Σ(pago com custos) ÷ cotas → §2, §3, A3
- resultado = (venda − custos da venda) − PM × qtd → §3, A4
- peso da corretagem fixa: fixa ÷ valor da compra; custo no ano → §4, A5

**3. Como fazer**
- achar a corretagem (tabela da corretora) e as tarifas (página da B3) → A1
- ler e conferir a nota de corretagem (3 conferências) → A2
- manter a planilha de preço médio → §5, A3

**4. Julgamento**
- custo zero não existe (B3 + spread) → §4, A5
- frequência e tamanho das compras decidem o custo → A5
- vender não muda o PM do que fica; provento isento não mexe no PM → A3, A4

**5. Crenças erradas (e o caso que refuta)**
- "corretagem zero = custo zero" → R$ 1,80 em 12 compras, mais spread (A5)
- "preço médio = média dos preços" → R$ 10,10 × R$ 10,043 (A3, A5)
- "vendi uma parte, o PM mudou" (A4, A5)
- "não preciso guardar notas" (A5, §5)

**6. Casos reais**
- tabela de tarifas da B3 lida em 15/12/2026 → §3, A1
- exemplo do caderno: R$ 2.004 / R$ 2.196 / R$ 192 → §3

**7. Ligações**
- vem de: aula 4.4 (execução, preço médio da execução; → aula 4.4 A1, A2), aula 4.3 (spread; → aula 4.3 A3), aula 4.2 (custódia, D+2; → aula 4.2 A2, §3)
- vai para: 4.7 (conferir as operações na B3), 6.9 e 6.10 (IR do FII), 11.8 (IR de ações), 5.3 (taxas de fundo)
- confunde-se com: preço médio da execução (4.4) × preço médio da carteira; tarifa × spread

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar os custos de uma operação de bolsa e onde cada um aparece (§2, A1)
- **O2** calcular as tarifas da B3 e o peso da corretagem (§3, §4, A1, A5)
- **O3** encontrar e conferir os campos de uma nota de corretagem (A2)
- **O4** calcular o preço médio com várias compras (§3, A3)
- **O5** calcular o resultado de uma venda e dizer o preço médio do que fica (§3, A4)
- **O6** refutar as crenças erradas sobre custos e preço médio (A5)
- **O7** conferir uma planilha ou conta de preço médio feita por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2, A1**
Liste os custos de uma compra de cotas na bolsa e diga qual deles não aparece na nota de corretagem.
- *Gabarito:* corretagem, tarifas da B3 (negociação e liquidação), custódia (se repassada) e spread; o spread não aparece na nota.
- *Erro típico:* esquecer as tarifas da B3 quando a corretagem é zero.

**P2 · O2 · calcular · → §3, A1**
Pela tabela da B3 de 2026 (investidor comum), quanto custa em tarifas uma compra de R$ 12.500? E a venda do mesmo valor?
- *Gabarito:* 0,030% × 12.500 = **R$ 3,75** na compra e **R$ 3,75** na venda.
- *Erro típico:* cobrar só de um lado.

**P3 · O2 · calcular · → §4, A5**
Corretagem fixa de R$ 6,50 por ordem. Qual o peso dela numa compra de R$ 650 e numa de R$ 6.500?
- *Gabarito:* **1,0%** e **0,1%**. Compras pequenas pesam dez vezes mais.
- *Erro típico:* "o custo é o mesmo nas duas" (em reais é; em % não).

**P4 · O3 · achar · → A2**
Na nota de corretagem, onde você confere se a ordem foi executada como pediu, e qual valor saiu da sua conta?
- *Gabarito:* nas linhas de negócio (C/V, ativo, quantidade, preço) e no "líquido" do resumo.
- *Erro típico:* olhar só o "valor das operações" (sem tarifas).

**P5 · O3 · interpretar · → A2**
Uma nota mostra duas linhas de compra do mesmo ativo, no mesmo dia: 70 a R$ 15,02 e 30 a R$ 15,05. Você mandou uma única ordem de 100 cotas a mercado. Isso está errado?
- *Gabarito:* não necessariamente: a ordem subiu o livro e executou em dois preços (aula 4.4 A1); confira só se a soma é 100 e se o preço é compatível com o livro naquela hora.
- *Erro típico:* "a corretora executou duas ordens por engano".

**P6 · O4 · calcular · → A3**
Compras: 60 cotas a R$ 52,00 (custos R$ 0,94) e 140 cotas a R$ 49,50 (custos R$ 2,08). Qual o preço médio?
- *Gabarito:* (3.120 + 0,94 + 6.930 + 2,08) ÷ 200 = 10.053,02 ÷ 200 = **R$ 50,27**.
- *Erro típico:* média simples (50,75).

**P7 · O4 · diferenciar · → A3**
Qual a diferença entre o preço médio da execução de uma ordem (aula 4.4) e o preço médio da sua carteira?
- *Gabarito:* o da execução é a média de uma ordem que subiu o livro; o da carteira junta todas as compras, com custos, e é a referência de resultado.
- *Erro típico:* tratar como a mesma coisa.

**P8 · O5 · calcular · → A4**
Preço médio de R$ 50,27 e 200 cotas. Você vende 80 a R$ 55,00, com R$ 1,32 de custos. Qual o resultado e o preço médio das 120 restantes?
- *Gabarito:* recebe 4.400 − 1,32 = 4.398,68; custo 80 × 50,2651 = 4.021,21; resultado ≈ **R$ 377,47**. As 120 seguem a **R$ 50,27**.
- *Erro típico:* recalcular o preço médio das restantes com o preço de venda.

**P9 · O5 · calcular · → §3, A4**
Você comprou 300 cotas a R$ 8,00 com R$ 0,72 de custos e vendeu todas a R$ 7,60 com R$ 0,68 de custos. Qual o resultado?
- *Gabarito:* pago 2.400,72; recebido 2.280 − 0,68 = 2.279,32; resultado **−R$ 121,40** (prejuízo).
- *Erro típico:* esquecer os custos (−R$ 120).

**P10 · O5 · explicar · → A3**
Você recebeu R$ 45 de rendimentos de um fundo imobiliário este mês. Isso muda o seu preço médio?
- *Gabarito:* não; rendimentos recebidos não mexem no preço médio (Receita, P&R IRPF 2026, perg. 708); só nova compra muda.
- *Erro típico:* "abate do preço médio".

**P11 · O2 · decidir · → A5, §4**
Você vai investir R$ 6.000 no ano. Opção 1: 12 compras de R$ 500 com corretagem de R$ 4,90. Opção 2: 4 compras de R$ 1.500 com a mesma corretagem. Qual o custo de corretagem de cada uma, em R$ e em %?
- *Gabarito:* 1: 12 × 4,90 = R$ 58,80 (**0,98%**). 2: 4 × 4,90 = R$ 19,60 (**0,33%**). Com corretagem fixa, menos compras maiores custam menos (ou buscar corretagem zero).
- *Erro típico:* olhar só o custo de uma ordem.

**P12 · O6 · refutar · → A5, §4**
"Minha corretora é taxa zero, então não pago nada para investir." Responda.
- *Gabarito:* paga as tarifas da B3 (0,030% em cada compra e venda) e o spread; a corretagem zero tira só um dos custos.
- *Erro típico:* aceitar.

**P13 · O6 · refutar · → A3, A5**
"Comprei a R$ 20 e depois a R$ 30; meu preço médio é R$ 25." Quando isso está certo e quando está errado?
- *Gabarito:* só se as quantidades forem iguais e sem custos; com 300 a R$ 20 e 100 a R$ 30, é R$ 22,50 (fora custos). É média ponderada.
- *Erro típico:* aceitar sempre a média simples.

**P14 · O1 · decidir · → §5, A5**
Você nunca guardou notas de corretagem e tem compras de três anos. O que faz agora?
- *Gabarito:* recuperar as notas com a corretora (e as movimentações na B3, próxima aula), montar a planilha desde a primeira compra e, daqui em diante, lançar cada nota.
- *Erro típico:* "uso o preço de hoje como custo".

**P15 · O7 · refutar · → IA1, A3**
A planilha que uma IA montou usa =MÉDIA(coluna de preços) para o preço médio. O que está errado e como testa?
- *Gabarito:* é média simples; o certo é total pago com custos ÷ cotas. Teste refazendo uma linha à mão.
- *Erro típico:* confiar na fórmula porque "a planilha calculou".

**P16 · O7 · refutar · → IA2, A4**
Depois de lançar uma venda parcial, a IA diz: "seu novo preço médio é R$ 11,20". Você não comprou nada. O que aconteceu?
- *Gabarito:* ela recalculou o preço médio na venda; vender não muda o preço médio do que fica.
- *Erro típico:* aceitar o novo número.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P14 · O2: P2, P3, P11 · O3: P4, P5 · O4: P6, P7 · O5: P8, P9, P10 · O6: P12, P13 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** custos e preço médio em §2; tarifa de 0,030% e exemplo do caderno em §3; peso da corretagem fixa em §4; guardar notas em §5; custos um por um em A1; nota de corretagem em A2 (várias linhas por ordem: A2 e aula 4.4 A1); média ponderada e provento em A3; venda e PM que fica em A4; custo no ano e crenças em A5; IA1 (média simples na planilha); IA2 (PM recalculado na venda). A P7 usa o preço médio da execução da aula 4.4 A1. A P14 cita a "próxima aula" só como menção, sem cobrar.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 2 · calcular 5 · achar 1 · diferenciar 1 · decidir 2 · refutar 4 · interpretar 1. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Traz do caderno M6 o item "Custos" do §7 e a parte geral do preço médio do §4. Fatos conferidos com a página aberta (lidos 2026-12-15): Guia CVM *Como funciona a bolsa* (2020), página de tarifas de renda variável da B3 (sem data de vigência na página: reconferir antes de gravar).
