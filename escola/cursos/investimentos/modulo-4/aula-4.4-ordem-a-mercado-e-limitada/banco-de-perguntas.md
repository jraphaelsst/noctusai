# Banco de perguntas — Aula 4.4 — Ordem a mercado × limitada

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 4.3 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 4.4 da GRADE ("escolher o tipo de ordem e dizer o risco de cada um"; cobre C-Pro I 1.12; vem de C-M6 §7, "dois tipos de ordem") e com o *Guia CVM Como funciona a bolsa* (2020), que define a mercado, limitada, casada, stop e as validades. Traz do caderno M6 o item "Dois tipos de ordem" e a Q27 (aqui P7).

**1. Conceitos**
- ordem; a mercado (execução certa, preço incerto); limitada (preço certo, execução incerta) → §2
- preço-limite "igual ou melhor"; compra limitada acima da melhor venda executa na hora → §2, A2
- execução total, parcial, nenhuma; status da ordem → A2
- validade: do dia, VAD, VAC, TON, EOC → A3
- ordem stop (gatilho), stop de compra, ordem casada → A4

**2. Números e contas**
- preço médio da execução = Σ(quantidade × preço) ÷ quantidade (subir o livro) → §3, A1
- custo da pressa em R$ e em % sobre a melhor venda → A1

**3. Como fazer**
- olhar o livro antes de escolher a ordem → §5, A5
- montar uma limitada (quantidade, limite, validade) sem enviar → exercício; §2, A2, A3
- acompanhar o status no home broker → A2

**4. Julgamento**
- livro raso / pouco negociado → limitada → §5, A5
- leilões: preço só no fim → limitada [análise] → A5
- VAC esquecida é risco → A3
- stop não é piso [análise a partir da definição da CVM] → A4

**5. Crenças erradas (e o caso que refuta)**
- "a mercado é melhor porque é rápida" → 0,94% a mais no livro raso (A1, A5)
- "limitada garante a compra" → 300 de 1.000 (§3, A5)
- "stop garante o preço" → abertura a R$ 16,40 (A4, A5)
- "ordem enviada = comprei" (A2, A5)

**6. Casos reais**
- definições oficiais da CVM (2020); nenhum caso público de execução ruim (lacuna) → §2, A3, A4

**7. Ligações**
- vem de: aula 4.3 (livro, profundidade, leilões; → aula 4.3 §2, A2, A4)
- vai para: 4.5 (liquidez), 4.6 (custos e preço médio da carteira), 4.7 (conferir a ordem executada na área do investidor), 13.3 (derivativos)
- confunde-se com: preço médio da execução × preço médio da carteira (4.6); stop × limitada

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a diferença entre ordem a mercado e limitada e o risco de cada uma (§2, §4)
- **O2** calcular o preço médio de uma ordem a mercado que sobe o livro e o custo da pressa (§3, A1)
- **O3** explicar os desfechos de uma limitada e o "igual ou melhor" (A2)
- **O4** diferenciar as validades e escolher uma (A3)
- **O5** explicar o que a ordem stop faz e o que não garante (A4)
- **O6** decidir o tipo de ordem pelo livro, pela pressa e pelo momento do pregão (§5, A5)
- **O7** conferir a ajuda de uma IA na escolha e na conta (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, em uma frase para cada uma, o que você garante e o que arrisca com uma ordem a mercado e com uma limitada.
- *Gabarito:* a mercado garante a execução e arrisca o preço; limitada garante o preço (ou melhor) e arrisca não executar, ou executar em parte.
- *Erro típico:* "a limitada é mais segura em tudo".

**P2 · O2 · calcular · → A1**
Livro de venda: "R$ 47,30 · 80", "R$ 47,60 · 120", "R$ 48,50 · 300". Calcule o preço médio de uma compra a mercado de 250 cotas e quanto acima da melhor venda ele ficou, em %.
- *Gabarito:* 80 × 47,30 = 3.784; 120 × 47,60 = 5.712; 50 × 48,50 = 2.425; total 11.921 ÷ 250 = **R$ 47,684**; (47,684 − 47,30) ÷ 47,30 ≈ **0,81%**.
- *Erro típico:* média simples dos três preços (47,80).

**P3 · O2 · calcular · → §3, A1**
Mesmo livro da P2. Uma pessoa manda uma compra limitada a R$ 47,60 de 250 cotas. Quantas executam na hora, a que preços, e o que acontece com o resto?
- *Gabarito:* 80 a 47,30 e 120 a 47,60 (igual ou melhor que o limite) = 200; as outras 50 ficam no livro a 47,60, esperando.
- *Erro típico:* "nenhuma executa, porque a melhor venda é diferente do limite".

**P4 · O3 · explicar · → A2**
Você põe uma compra limitada a R$ 22,00 e a melhor venda está a R$ 21,85. A que preço a ordem executa? Por quê?
- *Gabarito:* na hora, a R$ 21,85 (e nas linhas seguintes até R$ 22,00, se a quantidade pedir): a limitada executa ao limite ou melhor.
- *Erro típico:* "executa a R$ 22,00, o preço que eu pus".

**P5 · O4 · diferenciar · → A3**
Qual a diferença entre as validades "tudo ou nada" e "execute ou cancele"? Dê um exemplo de cada com 1.000 cotas e 600 disponíveis no preço.
- *Gabarito:* TON: como não há 1.000, é cancelada inteira. EOC: executa as 600 e cancela as 400.
- *Erro típico:* tratar as duas como iguais.

**P6 · O4 · decidir · → A3**
Você manda uma venda limitada "até cancelar" num ativo e esquece. Três semanas depois, o preço chega ao seu limite. O que acontece, e qual o risco?
- *Gabarito:* a ordem executa; o risco é vender num momento em que a decisão já não fazia sentido (ex.: a situação mudou). Prefira a ordem do dia ou acompanhe as ordens abertas.
- *Erro típico:* "ordem velha é cancelada sozinha".

**P7 · O6 · decidir · → §5, A5** *(do caderno M6, Q27)*
Você quer comprar 300 cotas de um FII que negocia pouco por dia e tem spread largo. Usa ordem a mercado ou limitada? Por quê?
- *Gabarito:* limitada: com pouca liquidez, a ordem a mercado pode "subir o livro" e comprar caro. Com a limitada você fixa o preço máximo, aceitando que pode não ser executada na hora.
- *Erro típico:* "a mercado, porque é mais rápido". Rapidez sai cara em fundo de pouca liquidez.

**P8 · O6 · decidir · → A5**
Você quer comprar às 9h50, durante a pré-abertura. Que tipo de ordem prefere e por quê?
- *Gabarito:* limitada: no leilão o preço só se define no fim; a ordem a mercado entra sem saber o preço de execução.
- *Erro típico:* "a mercado, para garantir que pega a abertura".

**P9 · O5 · explicar · → A4**
O que acontece, passo a passo, com uma ordem stop de venda a R$ 40,00 quando o preço cai?
- *Gabarito:* quando sai um negócio a R$ 40,00 ou menos, a corretora cria uma ordem de venda; ela executa contra o livro naquele momento, que pode estar abaixo de R$ 40,00.
- *Erro típico:* "a corretora vende a R$ 40,00 automaticamente".

**P10 · O5 · refutar · → A4, A5**
"Coloquei stop de venda a R$ 15; minha perda máxima está garantida." Responda com um exemplo numérico.
- *Gabarito:* se o preço abrir a R$ 13,20 depois de uma notícia ruim, o gatilho dispara ali e a venda sai perto de R$ 13,20. Stop é gatilho, não piso.
- *Erro típico:* tratar stop como seguro.

**P11 · O1 · refutar · → A1, A5**
"Ordem a mercado é sempre melhor: pega o preço da hora." Responda com uma conta.
- *Gabarito:* "o preço da hora" só vale para a quantidade da primeira linha; acima disso, sobe o livro (ex. da aula: 200 cotas a R$ 82,87 contra R$ 82,10, quase 1% a mais).
- *Erro típico:* ignorar a quantidade disponível.

**P12 · O3 · refutar · → A2, A5**
"Mandei a ordem, então já tenho as cotas." O que falta conferir?
- *Gabarito:* o status: aceita não é executada; pode estar parcial ou não executada. Só a execução conta (e a liquidação vem em D+2).
- *Erro típico:* confundir envio com negócio.

**P13 · O6 · interpretar · → A5, §5**
Dois livros. Ativo X: spread de 0,1%, 50.000 cotas nas três primeiras linhas de venda. Ativo Y: spread de 2,0%, 120 cotas nas três primeiras linhas. Você quer 500 cotas de cada. Que ordem usa em cada um?
- *Gabarito:* X: a mercado custa pouco (ou limitada um pouco acima da melhor venda como teto). Y: limitada, sem dúvida; 500 cotas atravessariam um livro raso e com spread largo.
- *Erro típico:* usar a mesma ordem para os dois.

**P14 · O4 · achar · → A2**
Depois de enviar uma ordem, onde você vê se ela foi executada, e quais os status possíveis?
- *Gabarito:* na lista de ordens do home broker: aceita, executada, parcialmente executada, cancelada (ou expirada).
- *Erro típico:* "só no extrato do mês".

**P15 · O7 · refutar · → IA2, A1**
Uma IA calcula o preço médio de uma ordem a mercado somando os preços das três linhas e dividindo por três. O que está errado?
- *Gabarito:* é média ponderada pelas quantidades executadas em cada linha, não média simples dos preços.
- *Erro típico:* aceitar a conta porque "os preços estão certos".

**P16 · O7 · refutar · → IA1, §2**
Você pede ajuda a uma IA e ela responde "use ordem a mercado, é mais prática", sem citar o livro que você colou. O que você pede de volta?
- *Gabarito:* que ela use o livro dado, diga o risco das duas (preço × execução) e proponha um preço-limite com motivo.
- *Erro típico:* aceitar a regra genérica.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P11 · O2: P2, P3 · O3: P4, P12 · O4: P5, P6, P14 · O5: P9, P10 · O6: P7, P8, P13 · O7: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** tipos e riscos em §2 e §4; exemplo de 1.000 cotas em §3; livro raso → limitada em §5; conta de subir o livro em A1; desfechos, "igual ou melhor", status em A2; validades em A3; stop, gatilho, casada em A4; escolha, leilão, crenças em A5; IA1 (usar o livro, risco das duas); IA2 (média ponderada, validade, stop). A P8 usa os leilões da aula 4.3 A4.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 3 · calcular 2 · achar 1 · diferenciar 1 · decidir 3 · refutar 5 · interpretar 1. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas (P7 = Q27 do caderno M6). Fatos conferidos com a página aberta (lido 2026-12-15): Guia CVM *Como funciona a bolsa* (2020), tipos de ordem e validades. Sem caso público de execução ruim (lacuna no README do módulo).
