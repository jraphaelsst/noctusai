# Banco de perguntas — Aula 4.3 — Home broker, livro de ofertas e spread

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 4.1 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 4.3 da GRADE ("ler o livro de ofertas e calcular o spread"; cobre C-Pro I 1.12; vem de C-M6 §7, home broker, livro e spread), com o *Guia CVM Como funciona a bolsa* (2020) e com as páginas de horários e do mercado fracionário da B3. Traz do caderno M6 os itens do §7 (home broker, livro, spread, quantidade mínima) e a pergunta Q26 (aqui P5).

**1. Conceitos**
- home broker (acesso direto via corretora), boleta, mesa como contingência → §2
- cotação: último, variação, abertura, máxima, mínima, negócios, quantidade, volume → §2, A1
- livro de ofertas; melhor compra e melhor venda; prioridade preço-tempo → §2, §3, A2
- spread de compra e venda → §2, A3
- profundidade do livro → A2
- pré-abertura, negociação, call de fechamento, after-market → A4
- lote-padrão (FII 1 cota; ações 100), fracionário (1–99, "F") → A5

**2. Números e contas**
- spread em R$ e em % (referência: melhor compra; ou ponto médio) → A3
- custo de entrar e sair na hora ≈ quantidade × spread → §4, A3
- variação = último ÷ fechamento anterior − 1 → A1

**3. Como fazer**
- achar no home broker os campos da cotação e o livro → A1, A2
- conferir o horário do pregão no site da B3 → A4
- comprar menos de 100 ações pelo código com F → A5

**4. Julgamento**
- o número grande é passado; o livro é o presente → §2, §5
- livro raso = aviso → A2
- horário muda com o horário de verão dos EUA → A4

**5. Crenças erradas (e o caso que refuta)**
- "o preço da tela é o que vou pagar" → exemplo da CVM: ordem a mercado paga R$ 21,50, não R$ 20,50 (§3, A5)
- "variação negativa = ativo ruim" (A5)
- "spread não é custo" → 500 × R$ 0,08 = R$ 40 (A3, A5)
- "o livro só tem a primeira linha" → 300 cotas a R$ 10,04 (A2, A5)

**6. Casos reais**
- exemplo de livro do guia da CVM (2020) → §3
- horários da B3 desde 03/11/2026 (e 10h–16h55 de mar. a nov./2026) → A4
- lote de 1 cota no SIGR11 (B3, 2022) → A5

**7. Ligações**
- vem de: aula 4.2 (corretora leva a ordem; → aula 4.2 §2), aula 4.1 (secundário, código; → aula 4.1 A3), aula 1.2 (variação percentual; → aula 1.2 A4)
- vai para: 4.4 (ordem a mercado × limitada; subir o livro), 4.5 (liquidez: volume e spread), 4.6 (custos da corretora e da B3)
- confunde-se com: último preço × preço de agora; spread × taxa; variação × qualidade

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar as partes do home broker e por que o último preço não é o preço de agora (§2)
- **O2** encontrar e interpretar os campos da cotação (A1)
- **O3** ler o livro de ofertas: melhor compra, melhor venda, profundidade e prioridade (§3, A2)
- **O4** calcular o spread em R$ e em % e o custo de entrar e sair na hora (§4, A3)
- **O5** encontrar o horário do pregão e o lote de um ativo (A4, A5)
- **O6** refutar as crenças erradas sobre a tela (A5)
- **O7** conferir a leitura que uma IA faz de um livro de ofertas (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que o número grande da tela de cotação não é o preço que você vai pagar ao comprar agora.
- *Gabarito:* é o preço do último negócio; quem compra agora paga a melhor oferta de venda do livro.
- *Erro típico:* "é o preço oficial do ativo".

**P2 · O2 · interpretar · → A1**
Tela: "último R$ 8,40 · fechamento anterior R$ 8,00 · máx. R$ 8,45 · mín. R$ 7,98 · volume R$ 650 mil". Qual a variação do dia? O que o volume diz?
- *Gabarito:* 8,40 ÷ 8,00 − 1 = **+5%**. O volume é o total de dinheiro negociado no dia: R$ 650 mil trocaram de mão.
- *Erro típico:* calcular a variação contra a mínima do dia.

**P3 · O3 · achar · → §2, A2**
No livro de ofertas, onde fica a melhor compra e onde fica a melhor venda?
- *Gabarito:* na primeira linha de cada lado: compra com o maior preço; venda com o menor preço.
- *Erro típico:* inverter (achar que a melhor compra é o menor preço).

**P4 · O3 · explicar · → §3, A2**
Duas ordens de venda a R$ 15,30 estão no livro: a da corretora X entrou às 10h05 e a da Y às 10h02. Chega uma compra a mercado de uma unidade. Qual é executada?
- *Gabarito:* a da Y: mesmo preço, chegou antes (prioridade preço-tempo).
- *Erro típico:* "a da maior corretora".

**P5 · O4 · calcular · → A3** *(do caderno M6, Q26)*
No livro de ofertas, a menor oferta de venda é R$ 9,52 e a maior de compra é R$ 9,40. Qual o spread em reais e em % (sobre R$ 9,40)? Se você comprasse 100 cotas e vendesse em seguida, perderia mais ou menos quanto?
- *Gabarito:* R$ 0,12; 0,12 ÷ 9,40 ≈ **1,3%**. Perderia ≈ 100 × 0,12 = **R$ 12** (fora custos).
- *Erro típico:* achar que compra e vende "pelo preço da tela" sem perda.

**P6 · O4 · calcular · → A3**
Ativo A: compra R$ 31,90, venda R$ 32,00. Ativo B: compra R$ 4,80, venda R$ 4,86. Qual tem o spread maior em %? (Referência: melhor compra.)
- *Gabarito:* A: 0,10 ÷ 31,90 ≈ **0,31%**. B: 0,06 ÷ 4,80 = **1,25%**. B tem o spread maior, apesar dos centavos menores.
- *Erro típico:* comparar só em reais (A parece maior).

**P7 · O4 · decidir · → §4, A3**
Você quer "testar" um fundo comprando 300 cotas e vendendo no dia seguinte se não gostar. O spread é de R$ 0,15. Quanto custa o teste, mais ou menos, só pelo spread, e o que isso diz sobre a ideia?
- *Gabarito:* 300 × 0,15 ≈ **R$ 45**, fora custos da corretora e da bolsa; entrar e sair rápido tem custo certo, por isso "testar" na bolsa não é grátis.
- *Erro típico:* "se o preço não mudar, não perco nada".

**P8 · O3 · interpretar · → A2**
Livro de venda: "R$ 12,10 · 200", "R$ 12,12 · 150", "R$ 12,30 · 1.000". Você quer comprar 300 cotas agora. O que acontece com o preço que você paga?
- *Gabarito:* compra 200 a 12,10 e 100 a 12,12; se quisesse mais de 350, chegaria a 12,30. O livro é raso perto do preço.
- *Erro típico:* "pago 12,10 em todas".

**P9 · O5 · achar · → A4**
Você quer mandar uma ordem às 17h50 de uma sexta de dezembro de 2026. Onde confere se a bolsa ainda está em negociação, e o que a grade de 03/11/2026 diz?
- *Gabarito:* na página de horários do site da B3 (ou nos comunicados dela). Pela grade a partir de 03/11/2026, a negociação vai até 17h55, com call de fechamento até 18h.
- *Erro típico:* "a bolsa fecha às 17h sempre".

**P10 · O5 · explicar · → A4**
O que acontece na pré-abertura e no call de fechamento?
- *Gabarito:* são leilões: as ordens entram, mas os negócios só fecham no fim do leilão, que define o preço de abertura e o de fechamento.
- *Erro típico:* "a bolsa está fechada nesses horários".

**P11 · O5 · decidir · → A5**
Você quer investir R$ 600 numa ação que custa R$ 38. Quantas ações compra e em que mercado?
- *Gabarito:* 600 ÷ 38 ≈ 15,8 → **15 ações**, no fracionário (código com F), porque o lote-padrão é 100.
- *Erro típico:* "não dá: o mínimo é 100 ações".

**P12 · O6 · refutar · → A5, §4**
"Spread não é custo: a corretora não me cobrou nada." Responda com uma conta.
- *Gabarito:* o spread sai do bolso na diferença de preço: com spread de R$ 0,05 e 1.000 cotas, entrar e sair na hora custa ≈ R$ 50, sem aparecer na nota.
- *Erro típico:* considerar custo só o que é cobrado como taxa.

**P13 · O6 · refutar · → A5, A1**
"O fundo caiu 1,8% hoje, então piorou." Responda.
- *Gabarito:* a variação compara o último preço com o fechamento de ontem; sozinha, não diz nada sobre a qualidade do fundo (que tem módulo próprio).
- *Erro típico:* tirar conclusão sobre o ativo a partir da variação do dia.

**P14 · O1 · diferenciar · → §2**
Qual a diferença entre o home broker e a mesa de operações da corretora? Quando a mesa é útil?
- *Gabarito:* no home broker você mesmo envia a ordem pela tela; na mesa, envia por escrito ou por voz a um operador. A mesa é a contingência quando a conexão ou o home broker falham.
- *Erro típico:* "a mesa é só para grandes investidores".

**P15 · O7 · refutar · → IA1, §2**
Você cola um livro numa IA e ela responde: "melhor compra R$ 6,22 (a maior venda), melhor venda R$ 6,15". O que está errado?
- *Gabarito:* inverteu os lados: melhor compra é o maior preço do lado de compra; melhor venda, o menor do lado de venda.
- *Erro típico:* aceitar porque "os números estavam no livro".

**P16 · O7 · refutar · → IA2, A2**
Uma IA calcula o custo de comprar 2.000 cotas como "2.000 × melhor venda", e o livro tem 400 cotas na primeira linha. O que ela ignorou?
- *Gabarito:* a profundidade: as 400 primeiras saem na melhor venda e o resto sobe para as linhas seguintes.
- *Erro típico:* aceitar a conta de uma linha só.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P14 · O2: P2 · O3: P3, P4, P8 · O4: P5, P6, P7 · O5: P9, P10, P11 · O6: P12, P13 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** partes do home broker, livro, mesa de operações como contingência e último preço em §2; exemplo da CVM e prioridade em §3; custo da pressa em §4; campos da cotação em A1; profundidade e fila em A2; contas do spread em A3; relógio e leilões em A4; lote, fracionário e crenças em A5; IA nos IA1 e IA2.
- **Nota da conferência:** a P14 (mesa de operações) pedia conteúdo que o §2 ainda não narrava; a frase sobre a mesa como contingência (guia da CVM) foi acrescentada ao §2 antes de fechar o banco.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta (a conta de preço médio de 1.000 cotas, citada no IA2, é ensinada na 4.4).
- **Contagem por tipo:** explicar 3 · calcular 2 · achar 2 · diferenciar 1 · decidir 2 · refutar 4 · interpretar 2. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas (P5 = Q26 do caderno M6). Fatos novos conferidos com a página aberta (lidos 2026-12-15): Guia CVM *Como funciona a bolsa* (2020), página de horários de ações da B3, notícia da B3 de 28/10/2026, glossário "Ação fracionada" (Bora Investir/B3).
