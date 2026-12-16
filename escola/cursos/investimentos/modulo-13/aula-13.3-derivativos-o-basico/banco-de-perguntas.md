# Banco de perguntas — Aula 13.3 — Derivativos: o básico

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 13.1 A2` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 13.3 da GRADE ("explicar contrato futuro e opção (compra, venda, prêmio, exercício) e dizer por que o derivativo transfere risco"; cobre C-Pro I 1.9), com o Programa Detalhado C-Pro I v1.2, item 1.9, o livro da CVM "Mercado de Derivativos no Brasil" (TOP, 2015), as páginas da B3 (WDO, WIN, opções sobre ações), o COTAHIST de 14/12/2026 e o P&R IRPF 2026 (pergs. 706, 707, 709, 724–728). Sem seção do caderno destinada. Itens do C-Pro I 1.9 que ficam fora por serem estratégia (1.9.2 e 1.9.3.5 como decisão, 1.9.4.5: financiamento, box, straddle, strangle, collar, exóticas) ou por exigirem matemática fora do escopo (1.9.4.4.2–3, binomial e Black & Scholes, só nomeados); NDF (1.9.3.4) só nomeado; termo de ações e swap (1.9.5–1.9.6) só definidos. Proteção de carteira com opção é 17.20 (só mencionada).

**1. Conceitos**
- derivativo e ativo-objeto; termo, futuro, opção, swap → §2, A5
- hedger, especulador, arbitrador; transferência de risco; soma zero → §2, A2
- futuro: padronização, ajuste diário, margem, alavancagem → A1
- opção: titular, lançador, prêmio, exercício, vencimento, europeia × americana, exercício automático → §3, A3
- valor intrínseco, valor do tempo; dentro/fora do dinheiro → A4
- fatores do prêmio → A4

**2. Números e contas**
- tamanho do WDO e valor do ponto (R$ 10) → A1, IA2
- ajuste diário dia a dia e total → A1, IA2
- hedge: custo travado → A2
- resultado da opção no vencimento; ponto de equilíbrio (compra: K + prêmio; venda: K − prêmio) → A3, IA2
- resultado do lançador → A3
- prêmio = intrínseco + tempo → A4

**3. Como fazer**
- ler a ficha de um contrato da B3 → A1
- ler o código de uma opção (A–L compra, M–X venda) e conferir preço de exercício e data → A4
- escrever o pior caso antes de abrir → §5

**4. Julgamento**
- proteção custa (prêmio ou abrir mão do cenário bom) → §4, A2
- alavancagem: pequena variação, grande perda; chamada de margem → §4, A1
- quem perde sem limite: lançador descoberto, posição em futuro → A3, A5
- o mesmo contrato é seguro para um e aposta para outro → A5
- imposto trabalhoso: contador → A5

**5. Crenças erradas (e o caso que refuta)**
- "derivativo é aposta" → hedge do importador (A2, A5)
- "comprar opção é seguro" → perder 100% do prêmio (A3, A5)
- "vender opção é renda garantida" → lançador descoberto (A3, A5)
- "o futuro só cobra no vencimento" (A1, A5)
- "o número do código é o preço de exercício" → BOVAL71 = R$ 162 (A4)
- "dólar futuro mais alto = previsão" (A2, aula 13.1 A2)

**6. Casos reais**
- BOVA11 R$ 161,50; BOVAA162 R$ 4,24; BOVAM162 R$ 3,11; BOVAL71 R$ 1,46 (14/12/2026) → §3, A3, A4
- escadas de prêmio por preço de exercício → A4
- especificações do WDO e do WIN (B3) → A1

**7. Ligações**
- vem de: aula 4.1 (B3 e balcão, → aula 4.1 A1, A4), aula 2.6 (risco de mercado, → aula 2.6 A1), aula 2.7 (volatilidade, → aula 2.7 §2), aula 13.1 (dólar futuro, → aula 13.1 A2), aula 11.7 (BOVA11, → aula 11.7 §3), aula 11.8 (DARF, cofrinho, day trade, → aula 11.8 §2, A3, A4)
- vai para: 17.18 (proteger contra o quê), 17.20 (proteção com opção: quanto custa por ano)
- confunde-se com: termo × futuro; titular × lançador; opção de compra × de venda; prêmio × preço de exercício

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar o que é um derivativo, os quatro tipos e os três participantes (§2)
- **O2** calcular o ajuste diário de um futuro e explicar margem e alavancagem (A1)
- **O3** explicar por que o derivativo transfere risco, com o hedge e a soma zero (§2, A2)
- **O4** calcular o resultado de uma opção no vencimento, para titular e lançador, e o ponto de equilíbrio (A3)
- **O5** dizer o que move o prêmio, separar intrínseco e tempo, e ler o código (A4)
- **O6** dizer a regra geral do imposto e refutar as crenças erradas (A5)
- **O7** conferir o que uma IA responde sobre derivativos (§7)

## Banco de perguntas

**P1 · O1 · diferenciar · → §2, A5**
Qual a diferença entre um termo e um futuro? Dê um exemplo de quando a diferença importa.
- *Gabarito:* os dois combinam hoje um preço futuro; o termo acerta só no vencimento, o futuro é padronizado na bolsa e acerta todo dia, com margem. Importa se uma parte quebrar: no termo, a perda acumulada pode não ser paga.
- *Erro típico:* "o futuro tem entrega e o termo não".

**P2 · O1 · explicar · → §2**
O que é o "ativo-objeto" de um derivativo? Dê dois exemplos.
- *Gabarito:* o ativo cujo preço define o valor do contrato: dólar (WDO), Ibovespa (WIN), uma ação ou ETF (opções).
- *Erro típico:* "é o dinheiro da margem".

**P3 · O2 · calcular · → A1**
Comprado em 2 minicontratos de dólar a 5.650. Ajustes: 5.620, 5.700. Quanto entra ou sai em cada dia?
- *Gabarito:* dia 1: −30 × R$ 10 × 2 = **−R$ 600**; dia 2: +80 × 10 × 2 = **+R$ 1.600**; total +R$ 1.000 = (5.700 − 5.650) × 10 × 2.
- *Erro típico:* esquecer os R$ 10 por ponto ou os 2 contratos.

**P4 · O2 · explicar · → A1, §4**
Por que se diz que o futuro é "alavancado"? O que acontece se o ajuste comer a margem?
- *Gabarito:* a margem é uma fração do valor do contrato, então pequenas variações dão perdas grandes perto do depositado; se a margem acaba, a corretora pede mais dinheiro ou encerra a posição.
- *Erro típico:* "alavancado porque é emprestado do banco".

**P5 · O3 · calcular · → A2**
Uma empresa deve US$ 20.000 em 1 mês e compra 2 minicontratos de dólar a 5.500. No vencimento, o dólar está em R$ 5,30. Qual o custo final em reais?
- *Gabarito:* fatura R$ 106.000; futuro: (5.300 − 5.500) × 10 × 2 = −R$ 4.000; custo final **R$ 110.000** (= 5,50 × 20.000).
- *Erro típico:* "R$ 106.000, ela economizou" (ignora a perda do futuro).

**P6 · O3 · explicar · → §2, A2**
Explique por que o hedge não elimina o risco, e para onde ele vai.
- *Gabarito:* o risco do preço passa para quem está do outro lado (um exportador que se protege no sentido contrário ou um especulador); o que um ganha o outro perde.
- *Erro típico:* "a bolsa absorve o risco".

**P7 · O4 · calcular · → A3**
Opção de compra, exercício R$ 40, prêmio R$ 1,50, lote de 100. Qual o ponto de equilíbrio e o resultado com o ativo a R$ 44 e a R$ 39 no vencimento?
- *Gabarito:* equilíbrio **R$ 41,50**; a R$ 44: (4 − 1,50) × 100 = **+R$ 250**; a R$ 39: vale zero, **−R$ 150**.
- *Erro típico:* a R$ 44, +R$ 400 (esquece o prêmio).

**P8 · O4 · calcular · → A3**
Você lançou (vendeu) 100 opções de compra, exercício R$ 25, prêmio R$ 0,80, sem ter o ativo. O ativo vai a R$ 31 no vencimento. Resultado?
- *Gabarito:* recebeu R$ 80; paga (31 − 25) × 100 = R$ 600; resultado **−R$ 520**. Sem teto se o ativo subir mais.
- *Erro típico:* "ganhou os R$ 80 do prêmio".

**P9 · O4 · decidir · → A3, §5**
Antes de abrir uma posição, você escreve o pior caso. Em quais destas o pior caso é limitado: comprar opção de venda; lançar opção de compra sem ter o ativo; comprar futuro de dólar?
- *Gabarito:* só comprar a opção de venda (perde no máximo o prêmio). Lançar compra descoberta e o futuro têm perda sem limite definido (o futuro, enquanto houver variação).
- *Erro típico:* "o futuro é limitado à margem".

**P10 · O5 · interpretar · → A4, §3**
No mesmo dia, uma opção de compra com exercício R$ 162 custava R$ 1,46 vencendo em 4 dias e R$ 4,24 vencendo em um mês. O que explica a diferença?
- *Gabarito:* o tempo: mais prazo, mais chance de o ativo passar do preço de exercício; a diferença é valor do tempo.
- *Erro típico:* "a de janeiro tem mais procura".

**P11 · O5 · calcular · → A4**
Ativo a R$ 48; opção de venda com exercício R$ 50 custa R$ 3,10. Quanto é valor intrínseco e quanto é valor do tempo?
- *Gabarito:* intrínseco 50 − 48 = **R$ 2,00**; tempo **R$ 1,10**.
- *Erro típico:* "intrínseco zero, porque o ativo está abaixo".

**P12 · O5 · achar · → A4**
Você vê os códigos PETRA457 e PETRM457. O que a quinta letra diz de cada um, e onde confirma o preço de exercício?
- *Gabarito:* A = opção de compra de janeiro; M = opção de venda de janeiro; o preço de exercício e a data se confirmam na corretora ou na B3, porque o número da série nem sempre é o preço.
- *Erro típico:* "o exercício é R$ 457".

**P13 · O6 · decidir · → A5**
Num mês, você teve ganho de R$ 1.000 com opções (operação comum) e prejuízo de R$ 400 em ações à vista (operação comum), com vendas de ações acima de R$ 20 mil. Sobre quanto paga, e a que alíquota?
- *Gabarito:* as perdas à vista compensam ganhos em opções (perg. 709): base R$ 600 × 15% = **R$ 90** (menos o retido na fonte).
- *Erro típico:* "opção é isenta até R$ 20 mil" ou "não se compensa entre mercados".

**P14 · O6 · refutar · → A2, A5**
"Derivativo é cassino." Responda com o exemplo da aula.
- *Gabarito:* o mesmo contrato que é aposta para o especulador é proteção para o importador, que trava o custo do dólar; o derivativo transfere risco.
- *Erro típico:* aceitar.

**P15 · O6 · refutar · → A3, A5**
"Vender opção de compra todo mês é renda garantida." Responda.
- *Gabarito:* o lançador recebe só o prêmio e, sem o ativo, perde sem limite se o preço disparar (ex.: −R$ 3.376 no exemplo da aula a R$ 200).
- *Erro típico:* aceitar.

**P16 · O7 · refutar · → IA2, A1**
A IA calculou o ajuste de um minicontrato que foi de 5.800 a 5.830 como "+R$ 30". O que está errado?
- *Gabarito:* cada ponto vale R$ 10 (US$ 10.000, cotado por US$ 1.000): +30 × 10 = **+R$ 300**.
- *Erro típico:* aceitar.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4 · O3: P5, P6 · O4: P7, P8, P9 · O5: P10, P11, P12 · O6: P13, P14, P15 · O7: P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** tipos e participantes em §2; caso do BOVA11 em §3; custos da proteção em §4; pior caso em §5; futuro, ajuste e margem em A1; hedge e soma zero em A2; conta da opção, lançador e regras da B3 em A3; prêmio, intrínseco, tempo e código em A4; termo, swap, imposto e crenças em A5; IA2 (valor do ponto). P12 usa um código de outro ativo: a regra de letras ensinada em A4 vale para qualquer ativo.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 3 · calcular 5 · achar 1 · diferenciar 1 · decidir 2 · refutar 3 · interpretar 1. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Fatos conferidos com a página aberta (lidos 2026-12-15): C-Pro I v1.2, item 1.9; CVM, TOP Derivativos (cap. 3); B3: WDO, WIN, opções sobre ações; COTAHIST de 14/12/2026 e layout (tipos 070/080); P&R IRPF 2026 (pergs. 706, 707, 709, 724–728). **[não verificado]:** valores de margem; estilo (europeu/americano) das séries do BOVA11 citadas. **[exemplo]:** ajustes diários, margem de R$ 3.000, Ibovespa a 160.000 pontos, lote de 100. **[análise]:** "escreva o pior caso antes de abrir".
