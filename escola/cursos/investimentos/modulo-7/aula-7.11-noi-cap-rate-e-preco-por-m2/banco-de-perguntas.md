# Banco de perguntas — Aula 7.11 — NOI, cap rate e preço por m²

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 3.10 A1` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 7.11 da GRADE ("calcular o cap rate implícito e o preço por m², e comparar com o Tesouro IPCA+ e com o laudo"; cobre C-Pro I 2.6, CGE 1.3 e AF7; vem de C-M7 §5.3, `05` §4a, §4d), com o caderno M7 §5.3, o objetivo O8 e o banco B9, com `02` §4 (cap rate contra o juro real), com a aula 3.10 (régua real e líquida) e com o relatório do HGLG11 de nov/2026. Lacuna L4 da GRADE (NOI, cap rate e rent roll sem ementa T1; custo de reposição não pesquisado) continua: a aula usa a convenção de `05` e marca o custo de reposição [não verificado].

**1. Conceitos**
- NOI: aluguel recebido − custos do imóvel; antes das despesas do fundo → §2, A1
- valor do fundo para o mercado (soma a dívida, tira o caixa) → §2, A1
- cap rate implícito × cap rate do laudo → §2, A2
- ABL e preço por m² → §2, A4
- custo de reposição → A4
- cap rate exigido e preço justo → A4
- cap rate ≈ juro real exigido − crescimento real do aluguel → A3

**2. Números e contas**
- valor para o mercado, cap implícito, cap do laudo, R$/m² → A1, A2, A4
- VP por cota e P/VP do mesmo fundo → A2; aula 7.6 A1
- diferença contra o IPCA+ bruto e contra o IPCA+ real líquido → A3; aula 3.10 A1
- preço justo = (NOI ÷ cap exigido + caixa − dívida) ÷ cotas → A4
- aluguel bruto anual por m² ÷ valor por m² (não é cap rate) → §3

**3. Como fazer**
- achar preço, cotas, caixa, dívida, NOI, laudo e ABL no relatório e nos informes → A1, exercício; aula 7.1 A1, A2
- quando o NOI não é publicado: estimar e dizer que é estimativa → §4, exercício
- pegar a taxa do IPCA+ do dia e calcular a versão líquida → A3; aula 3.10 A1, A5

**4. Julgamento**
- cap implícito > cap do laudo ⇔ P/VP < 1: desconfiança do laudo ou mais retorno exigido → A2
- prêmio "verdadeiro" fica entre as contas bruta e líquida (despesas do fundo, aluguel futuro) [análise] → A3
- preço por m² × custo de reposição protege (ou não) o aluguel [análise; custo não verificado] → A4
- o preço justo depende do cap rate que você exige; a aula não escolhe → A4

**5. Crenças erradas (e o caso que refuta)**
- "cap rate alto é sempre barato" → A5
- "o laudo é o valor de verdade" → A2, A5
- "cap rate menor que o CDI = ruim" (real × nominal) → A3, A5
- "preço por m² baixo é pechincha" → A4, A5

**6. Casos reais**
- HGLG11, relatório de nov/2026: R$ 3.306/m² a mercado, aluguel médio R$ 28,9/m², P/VP 0,88; renda bruta ≈ 10,5% [análise] → §3, A4
- Tesouro IPCA+ 2035: 7,49% real em 14/12/2026; 5,68% real líquido (aula 3.10) → A3

**7. Ligações**
- vem de: aula 7.10 A1 (aluguel recebido × potencial), aula 7.6 A1, A2 (VP, laudo, P/VP), aula 3.10 A1, A3 (régua real e líquida), aula 6.4 A2 (juros sobem, preço cai no tijolo), aula 1.4 A1 (taxa real), aula 6.2 A2 (renda líquida de um imóvel)
- vai para: aula 7.12 (a dívida), aula 7.13 (o tijolo no ciclo de juros), módulo 8 (qualidade dos imóveis)
- confunde-se com: cap rate × DY; NOI × provento; cap implícito × cap do laudo; real × nominal

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que é o NOI e por que o valor do fundo para o mercado soma a dívida e tira o caixa (§2, A1)
- **O2** calcular o cap rate implícito, o do laudo e o preço por m² (A1, A2, A4)
- **O3** relacionar cap rate e P/VP e interpretar a distância entre os dois cap rates (A2)
- **O4** comparar o cap rate com o Tesouro IPCA+, real com real e líquido com líquido (A3)
- **O5** calcular o preço justo da cota por um cap rate exigido (A4)
- **O6** refutar as crenças erradas sobre cap rate e preço por m² (A5)
- **O7** conferir as contas e as comparações feitas por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2, A1**
Por que o valor do fundo para o mercado soma a dívida e tira o caixa?
- *Gabarito:* quem compra o fundo inteiro herda o que ele deve, então a dívida faz parte do preço dos imóveis; e o caixa não é imóvel, então sai da conta. Assim o cap rate compara o aluguel com o que se paga só pelos imóveis.
- *Erro típico:* "porque a dívida aumenta o patrimônio".

**P2 · O1 · diferenciar · → §2, A1**
Qual a diferença entre o NOI e o provento distribuído?
- *Gabarito:* o NOI é o aluguel recebido menos os custos do imóvel, antes das despesas do fundo. O provento vem depois de tirar a taxa de administração, as outras despesas do fundo e os juros de dívida, e somar outras receitas. Por isso o provento costuma ser menor que o NOI.
- *Erro típico:* usar o provento como NOI.

**P3 · O2 · calcular · → A1, A2**
Fundo com 6 milhões de cotas a R$ 90, caixa de R$ 25 milhões, sem dívida, NOI de R$ 44 milhões e laudo de R$ 610 milhões. Calcule o valor para o mercado, o cap rate implícito e o do laudo.
- *Gabarito:* valor = 540 + 0 − 25 = **R$ 515 milhões**; implícito = 44 ÷ 515 ≈ **8,5%**; laudo = 44 ÷ 610 ≈ **7,2%**.
- *Erro típico:* esquecer de tirar o caixa (44 ÷ 540 ≈ 8,1%).

**P4 · O2 · calcular · → A4**
Com o fundo da P3 e ABL de 75.000 m², qual o preço por m²?
- *Gabarito:* 515 milhões ÷ 75.000 ≈ **R$ 6.867 por m²**.
- *Erro típico:* dividir o laudo, e não o valor para o mercado, pela ABL.

**P5 · O2 · calcular · → A1, A2, A3, A4 (era B9 do caderno)**
Fundo de tijolo com 5 milhões de cotas a R$ 90, dívida de R$ 60 milhões, caixa de R$ 10 milhões, NOI de R$ 42 milhões, laudo de R$ 560 milhões e ABL de 50.000 m². Calcule o valor para o mercado, o cap rate implícito, o cap rate do laudo, o preço por m² e a diferença para um IPCA+ de 7,49% (bruto).
- *Gabarito:*
  - valor = 450 + 60 − 10 = **R$ 500 milhões**;
  - cap implícito = 42 ÷ 500 = **8,4%**;
  - cap do laudo = 42 ÷ 560 = **7,5%**;
  - **R$ 10.000 por m²**;
  - diferença ≈ **+0,9 ponto** sobre o IPCA+ bruto (contra o real líquido de 5,68%, ≈ +2,7).
- *Erro típico:* esquecer a dívida (usar R$ 450 milhões) e superestimar o cap rate (9,3%).

**P6 · O3 · interpretar · → A2; aula 7.6 A1**
Num fundo, o cap rate implícito é 9,5% e o do laudo, 7,0%. O que você espera do P/VP desse fundo, e o que essa distância pode significar?
- *Gabarito:* P/VP bem abaixo de 1: o mercado paga muito menos do que o laudo. Pode ser desconfiança do laudo (avaliação otimista ou antiga), expectativa de vacância ou de aluguel caindo, ou simplesmente mais retorno exigido. A distância é a pergunta a investigar.
- *Erro típico:* "é uma pechincha: o mercado está errado".

**P7 · O4 · explicar · → A3**
Por que o cap rate de um fundo de tijolo se compara com o Tesouro IPCA+, e não com o CDI?
- *Gabarito:* porque o aluguel costuma ser reajustado pela inflação; o cap rate se parece com um rendimento real. O IPCA+ também paga um ganho real. O CDI é nominal: tem a inflação dentro.
- *Erro típico:* "porque o CDI é para fundo de papel", sem explicar real × nominal.

**P8 · O4 · calcular · → A3; aula 3.10 A1**
Um fundo tem cap rate implícito de 7,9%. O IPCA+ de prazo longo paga 7,0% real bruto e, na conta da aula da régua, ≈ 5,3% real líquido. Calcule as duas diferenças e diga por que nenhuma é o prêmio exato.
- *Gabarito:* contra o bruto, **+0,9 ponto**; contra o líquido, **+2,6 pontos**. O cap rate é isento como a renda do fundo (por isso o líquido é a comparação coerente), mas ainda não tirou as despesas do fundo e supõe o aluguel de hoje. O prêmio de verdade fica entre as duas.
- *Erro típico:* escolher a conta que dá o número maior sem dizer qual usou.

**P9 · O5 · calcular · → A4**
Fundo com NOI de R$ 30 milhões, caixa de R$ 15 milhões, dívida de R$ 45 milhões e 4 milhões de cotas. Qual o preço justo da cota exigindo cap rate de 8% e de 10%?
- *Gabarito:* 8%: (375 + 15 − 45) ÷ 4 = **R$ 86,25**. 10%: (300 + 15 − 45) ÷ 4 = **R$ 67,50**.
- *Erro típico:* esquecer de tirar a dívida (8%: R$ 97,50).

**P10 · O5 · decidir · → A3, A4**
O juro real do Tesouro subiu 1 ponto e você decide exigir 1 ponto a mais de cap rate de um fundo, de 8% para 9%. NOI de R$ 50 milhões, sem dívida nem caixa, 10 milhões de cotas. O que acontece com o preço justo, e o que isso explica sobre a cota de fundos de tijolo?
- *Gabarito:* 8%: 625 ÷ 10 = R$ 62,50; 9%: 555,6 ÷ 10 ≈ R$ 55,56, queda de ~11%, com o mesmo aluguel. É por isso que fundos de tijolo caem quando os juros reais sobem (aula 6.4 A2).
- *Erro típico:* "o preço justo não muda porque o aluguel é o mesmo".

**P11 · O6 · refutar · → A5**
"Esse fundo tem cap rate de 11%, os outros têm 8%: é o mais barato do segmento." Responda com o que a aula ensinou.
- *Gabarito:* cap rate alto pode significar que o mercado espera vacância, saída de inquilino ou aluguel acima do mercado que vai cair. O cap rate usa o aluguel de hoje. Antes, veja a vacância e a tendência (aula 7.10), os contratos e a distância para o laudo.
- *Erro típico:* aceitar o cap rate alto como prova de barganha.

**P12 · O6 · refutar · → A4, A5**
"O fundo A vale R$ 3.000 por m² e o B, R$ 9.000. O A está três vezes mais barato." O que falta?
- *Gabarito:* saber o tipo de imóvel (galpão custa muito menos por m² que escritório), a região, o estado e o custo de construir um igual (custo de reposição). Preço por m² só se compara entre imóveis parecidos.
- *Erro típico:* comparar m² de galpão com m² de escritório.

**P13 · O3 · interpretar · → §3**
No relatório do caso real, aluguel médio de R$ 28,9 por m² por mês e valor a mercado de R$ 3.306 por m². Um colega diz que "o cap rate é 10,5%". O que está certo e o que está errado?
- *Gabarito:* a conta 28,9 × 12 ÷ 3.306 ≈ 10,5% está certa como renda **bruta** sobre o valor por m². Mas não é o cap rate: falta tirar a vacância e os custos do imóvel para chegar ao NOI. O cap rate de verdade é menor.
- *Erro típico:* chamar a renda bruta de cap rate.

**P14 · O4 · achar · → A3; aula 3.10 A5**
Onde você acha a taxa do IPCA+ de prazo longo do dia, e o que precisa fazer com ela antes de comparar com o cap rate?
- *Gabarito:* na planilha oficial do Tesouro (Tesouro Transparente), como a aula da régua ensinou; anote a data. Depois, calcule a versão real líquida (nominal, tira 15% de IR, desconta a inflação) para comparar líquido com líquido, ou mostre as duas e diga qual usou.
- *Erro típico:* usar uma taxa de notícia sem data e sem dizer se é bruta.

**P15 · O7 · interpretar · → IA1**
A IA calculou: "cotas 10 milhões × R$ 50 = R$ 500 milhões; NOI R$ 45 milhões; cap rate = 9%". O fundo tem dívida de R$ 100 milhões e caixa de R$ 10 milhões. O que ela errou?
- *Gabarito:* não somou a dívida nem tirou o caixa. Valor = 500 + 100 − 10 = R$ 590 milhões; cap rate = 45 ÷ 590 ≈ **7,6%**, não 9%.
- *Erro típico:* aceitar o 9% porque "a divisão está certa".

**P16 · O7 · decidir · → IA2, A3**
A IA respondeu: "o cap rate de 8,5% perde para o CDI de 13,65%, então o fundo não compensa". O que você responde a ela?
- *Gabarito:* a comparação mistura real com nominal. Peça a comparação com o Tesouro IPCA+ do dia, com data, bruta e líquida, dizendo qual usou.
- *Erro típico:* concordar com a IA porque 8,5 é menor que 13,65.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4, P5 · O3: P6, P13 · O4: P7, P8, P14 · O5: P9, P10 · O6: P11, P12 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** NOI, valor para o mercado e a ordem das despesas em §2 e A1; cap implícito, do laudo e P/VP em A2 (P/VP: aula 7.6 A1); real × nominal, bruto × líquido e cap ≈ juro real − crescimento em A3 (IPCA+ líquido: aula 3.10 A1; onde achar a taxa: aula 3.10 A5); preço por m², custo de reposição e preço justo em A4; renda bruta × cap rate no §3; crenças em A5; juros sobem, preço cai no tijolo: aula 6.4 A2; IA no §7.
- **Todo item do mapa tem seção:** sim. O custo de reposição é ensinado como ideia, sem número (L4). O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 2 · calcular 5 · achar 1 · diferenciar 1 · decidir 2 · refutar 2 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Traz do caderno M7 o §5.3, o objetivo O8 e o B9 (como P5, com a diferença também contra o IPCA+ líquido). De `05` §4a, o preço justo pelo cap rate exigido. Fato novo conferido com o documento aberto (lido 2026-12-15): relatório gerencial do HGLG11 de nov/2026 (Fundos.NET id 1407904). [não verificado]: definição exata do "valor médio do portfólio (mercado)" e do "aluguel médio" no glossário do gestor; custo de reposição por m² (L4). [análise]: renda bruta de ≈ 10,5%; prêmio entre as contas bruta e líquida. Correção de método: o caderno comparava o cap rate só com o IPCA+ bruto.
