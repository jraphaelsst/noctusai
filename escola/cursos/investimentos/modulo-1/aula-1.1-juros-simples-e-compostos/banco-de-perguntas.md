# Banco de perguntas — Aula 1.1 — Juros simples × compostos

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando"; `→ aula 0.5 An` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 1.1 da GRADE ("calcular juro sobre juro e explicar por que 1% ao mês em 12 meses dá 12,68%"; cobre CFA IF, C-Pro I 1.7, BCB), com `08` §2 (M1: "calcular juros compostos… VP × VF"; checagem "5 problemas novos sem o exemplo à vista") e com o caderno M3 §0 (item "juros compostos", que vem para esta aula).

**1. Conceitos**
- juro como preço do dinheiro no tempo (→ aula 0.5 §2) → §2
- juros simples: sempre sobre o valor inicial → §2, A1
- juros compostos: juro sobre juro → §2, §3
- valor presente (VP) e valor futuro (VF) → §2
- taxa e prazo na mesma unidade → §2, A1
- quase tudo no mercado usa compostos → §2
- a taxa da conta é a líquida, e é um cenário (taxa constante) → A1

**2. Números e contas**
- R$ 1.000 a 1% → R$ 1.010 → R$ 1.020,10 → R$ 1.030,30; 12 meses = 12,68% (caderno M3 §0) → §2
- VF = VP × (1 + i)ⁿ; simples: VF = VP × (1 + i × n) → §2, A1
- R$ 10.000 a 1% por 120 meses: R$ 22.000 × R$ 33.003,87 → §1
- CDI 2026 jan–nov: soma 12,08% × composto 12,77% → §3
- tempo (20 × 30 anos) e taxa (10% × 12%) → A2
- regra do 72 e a conta exata → A3

**3. Como fazer**
- os quatro passos da conta (taxa como número, conferir unidade) → A1
- fórmula na planilha `=VP*(1+i)^n` e função VF com sinal de menos → A4
- coluna mês a mês → A4
- achar o CDI do mês: série 4391 do SGS (o caminho do SGS vem da aula 0.1 A2) → §3

**4. Julgamento**
- começar cedo vale mais do que começar com muito → A2
- custo pequeno composto por décadas pesa (taxa de administração: só menção, módulo 5) → A2
- regra do 72 é atalho; erra mais com taxas altas; "dobrar em um ano" = 72% ao ano → A3
- a mesma força atua na dívida → §4, A5
- comparar ofertas pelo valor final, não pelo número do anúncio [análise] → §5

**5. Crenças erradas (e o caso que refuta)**
- "1% ao mês = 12% ao ano" → 12,68% (§2, A5)
- "a soma dos meses é o rendimento do ano" → CDI 2026: 12,08% × 12,77% (§3)
- "juros compostos estão sempre a meu favor" → dívida a 8% ao mês ≈ 152% ao ano (aula 0.5 A2; A5)
- "taxa parecida, tanto faz" → R$ 67 mil × R$ 96 mil em 20 anos (A2, A5)

**6. Casos reais**
- CDI mensal de 2026, BCB/SGS 4391 (lido 2026-12-15) → §3
- *lacuna que fica:* nenhum caso público datado de "promessa de dobrar o dinheiro" verificado nesta rodada; golpes ficam para o módulo 15.

**7. Ligações**
- vem de: aula 0.5 (juros como preço; mensal → anual em versão curta, → aula 0.5 A2), aula 0.6 (inflação composta, → aula 0.6 A2), aula 0.1 (SGS, → aula 0.1 A2)
- vai para: 1.2 (taxas equivalentes), 1.5 (VP e aporte com juros), 1.6 (dívida), módulo 3 (IR e preço dos títulos), módulo 5 (taxa de administração)
- confunde-se com: simples × compostos; soma × produto das taxas; taxa ao mês × prazo em anos

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a diferença entre juros simples e compostos (§2)
- **O2** calcular o valor futuro com juros compostos e com juros simples (§2, A1)
- **O3** explicar e calcular por que taxas mensais se compõem, e não se somam (§2, §3)
- **O4** julgar o peso do tempo e da taxa no resultado (A2)
- **O5** estimar o tempo para dobrar com a regra do 72 e saber quando ela erra (A3)
- **O6** fazer a conta numa planilha (A4)
- **O7** refutar as crenças erradas com números (A5, §3)
- **O8** criticar uma conta de juros feita por uma IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique, com suas palavras, por que um dinheiro aplicado a juros compostos cresce cada mês um pouco mais do que no mês anterior.
- *Gabarito:* porque os juros de cada mês entram na base do mês seguinte; a mesma taxa incide sobre um valor maior a cada mês, então os juros em reais crescem. Nos simples, a base é sempre o valor inicial e os juros em reais são sempre iguais.
- *Erro típico:* "porque a taxa aumenta". A taxa é a mesma; o que cresce é a base.

**P2 · O2 · calcular · → §2, A1**
R$ 2.500 aplicados a 1,2% ao mês por 30 meses. Quanto no fim, com juros compostos?
- *Gabarito:* 2.500 × 1,012³⁰ ≈ 2.500 × 1,4303 ≈ **R$ 3.575,65**.
- *Erro típico:* 2.500 × (1 + 0,012 × 30) = R$ 3.400 (juros simples).

**P3 · O2 · calcular · → A1**
R$ 7.000 a 11% ao ano por 4 anos. Quanto no fim, com juros compostos e com juros simples?
- *Gabarito:* compostos: 7.000 × 1,11⁴ ≈ **R$ 10.626,49**; simples: 7.000 × (1 + 0,11 × 4) = **R$ 10.080**.
- *Erro típico:* elevar a 48 (meses) com a taxa ao ano: unidade misturada.

**P4 · O2 · diferenciar · → §2, A1**
Qual a diferença entre as fórmulas VF = VP × (1 + i × n) e VF = VP × (1 + i)ⁿ? Dê um exemplo de resultado de cada uma com R$ 1.000 a 2% ao mês por 6 meses.
- *Gabarito:* a primeira é de juros simples (juros só sobre o valor inicial): 1.000 × 1,12 = R$ 1.120. A segunda é de juros compostos (juro sobre juro): 1.000 × 1,02⁶ ≈ R$ 1.126,16.
- *Erro típico:* achar que dão o mesmo em prazos curtos "então tanto faz": a diferença existe e cresce com o prazo.

**P5 · O3 · calcular · → §3**
Um investimento rendeu 1,0%, 0,9% e 1,1% em três meses seguidos. Qual o rendimento acumulado do trimestre?
- *Gabarito:* 1,010 × 1,009 × 1,011 − 1 ≈ **3,03%**. A soma (3,0%) subestima um pouco.
- *Erro típico:* somar as taxas (3,0%) ou tirar a média.

**P6 · O3 · interpretar · → §3**
Uma tabela mostra "CDI no mês" de um ano: a soma dos doze meses dá 10,5%. Um amigo diz que quem aplicou no CDI o ano todo ganhou 10,5%. Ganhou mais ou menos que isso? Por quê?
- *Gabarito:* mais. O rendimento de cada mês ficou aplicado e rendeu nos meses seguintes; o acumulado é o produto (1 + taxa de cada mês) − 1, que é maior que a soma. Em 2026, jan–nov, a soma deu 12,08% e o composto 12,77%.
- *Erro típico:* aceitar a soma como rendimento do ano.

**P7 · O3 · achar · → §3, aula 0.1 A2**
Onde você encontra quanto o CDI rendeu em cada mês, em fonte oficial?
- *Gabarito:* no SGS, o sistema de séries do Banco Central, série 4391 (CDI no mês). O caminho do SGS foi ensinado na aula 0.1 (A2).
- *Erro típico:* usar um site de notícias ou a "taxa anual" do dia (13,65%) como se fosse o rendimento do mês.

**P8 · O4 · decidir · → A2**
Você tem 25 anos e pode aplicar R$ 5.000 agora, ou R$ 10.000 daqui a 10 anos. Vai resgatar aos 55, e a taxa é de 10% ao ano nos dois casos. Qual dá mais no fim?
- *Gabarito:* agora: 5.000 × 1,1³⁰ ≈ **R$ 87.247**. Daqui a 10 anos: 10.000 × 1,1²⁰ ≈ **R$ 67.275**. Metade do valor, começando 10 anos antes, termina com mais.
- *Erro típico:* "o dobro do dinheiro sempre dá mais".

**P9 · O4 · explicar · → A2**
Por que um custo de 1,5% ao ano sobre um investimento, que parece pequeno, importa muito num prazo de 25 anos?
- *Gabarito:* porque o custo reduz a taxa que se compõe todo ano; nos juros compostos, uma diferença pequena de taxa, repetida por muitos anos, vira uma diferença grande no valor final (na aula, 2 pontos a mais deram +43% em 20 anos).
- *Erro típico:* multiplicar 1,5% × 25 = 37,5% e achar que é "só isso", esquecendo o efeito composto sobre o saldo.

**P10 · O5 · calcular · → A3**
Pela regra do 72, em quanto tempo dobra um dinheiro aplicado a 9% ao ano? E uma dívida a 6% ao mês?
- *Gabarito:* 72 ÷ 9 = **8 anos**; 72 ÷ 6 = **12 meses**.
- *Erro típico:* dividir 100 pela taxa (11 anos; 17 meses), ou trocar a unidade (12 anos para a dívida).

**P11 · O5 · refutar · → A3, aula 0.5 A2**
Um site promete "dobre o seu capital em 18 meses, sem risco". Responda com a regra do 72.
- *Gabarito:* 72 ÷ 18 meses = 4% ao mês, uns 60% ao ano (1,04¹² − 1), mais de quatro vezes o CDI de 13,65%. Retorno desses sem risco não existe; é preciso perguntar de onde viria o retorno.
- *Erro típico:* achar plausível porque "18 meses é bastante tempo".

**P12 · O6 · achar · → A4**
Numa planilha, você tem o valor de hoje em B1, a taxa ao mês em B2 e o número de meses em B3. Escreva duas fórmulas diferentes que dão o valor futuro.
- *Gabarito:* `=B1*(1+B2)^B3` e `=VF(B2;B3;0;-B1)` (em português, com ponto e vírgula).
- *Erro típico:* `=B1*B2*B3` (juros simples, e sem somar o principal) ou esquecer o sinal de menos na função VF (o resultado sai negativo).

**P13 · O7 · refutar · → §2, A5**
"Uma aplicação de 1,5% ao mês rende 18% ao ano." Certo ou errado? Corrija.
- *Gabarito:* errado. 1,015¹² − 1 ≈ **19,56% ao ano**. Multiplicar por 12 ignora o juro sobre juro.
- *Erro típico:* aceitar 18%.

**P14 · O7 · diferenciar · → §4, A5**
Qual a diferença entre o efeito dos juros compostos num investimento e numa dívida do cartão?
- *Gabarito:* a matemática é a mesma (juro sobre juro); muda quem recebe. No investimento, o saldo a seu favor cresce cada vez mais rápido; na dívida, o saldo devido é que cresce, a favor do credor, e com taxas muito maiores (aula 0.5 A2: 8% ao mês ≈ 152% ao ano).
- *Erro típico:* "compostos só existem em investimento".

**P15 · O8 · interpretar · → §7**
Uma IA respondeu: "R$ 4.000 a 0,9% ao mês por 2 anos: 4.000 × 1,009² = R$ 4.072,32". O que está errado? Qual o valor certo?
- *Gabarito:* misturou unidades: a taxa é ao mês, então o prazo deve ir em meses (24). Certo: 4.000 × 1,009²⁴ ≈ **R$ 4.959,62**.
- *Erro típico:* aceitar porque "a fórmula está certa"; a fórmula está, a unidade não.

**P16 · O8 · interpretar · → §7, A1, A4**
Para R$ 5.000 a 1% ao mês por 24 meses, a IA escreveu na planilha =A1*(1+A2*A3) e chegou a R$ 6.200. O que ela fez, e qual é a fórmula certa?
- *Gabarito:* usou juros simples sem avisar: multiplicou a taxa pelo prazo. Nos compostos, eleva-se: =A1*(1+A2)^A3, que dá R$ 6.348,67 (o mesmo que a função VF).
- *Erro típico:* aceitar porque o número "está perto"; a diferença cresce com o prazo.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3, P4 · O3: P5, P6, P7 · O4: P8, P9 · O5: P10, P11 · O6: P12 · O7: P13, P14 · O8: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** simples × compostos e a fórmula em §2; passos, unidade e fórmula dos simples em A1; produto × soma com o CDI de 2026 em §3; SGS na aula 0.1 A2 (série 4391 citada em §3); tempo, taxa e custo composto em A2; regra do 72, "dobrar" e o erro com taxas altas em A3; fórmula, VF e sinal de menos em A4; crenças em A5; erros da IA (unidade misturada, simples, × 12) em §7. A P9 cobra o raciocínio de A2, não o conteúdo do módulo 5; demonstração com IA (IA1, IA2) e a saída da IA de P16 em §7.
- **Todo item do mapa tem seção:** sim; fica a lacuna de um caso público de "promessa de dobrar".
- **Contagem por tipo:** explicar 2 · calcular 4 · achar 2 · diferenciar 2 · decidir 1 · refutar 2 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O8; banco de 15 perguntas. Traz do caderno M3 §0 o item "juros compostos" (R$ 1.000 a 1%, 12,68%). Caso novo: CDI mensal de 2026 (BCB/SGS 4391, lido 2026-12-15). Regra do 72 conferida contra a conta exata.
- **2026-12-15 (ordem nova):** a aula passa a seguir Da prática → Aprofundando → Com a IA; o §7 Com a IA vira demonstração (IA1 básico, IA2 aprofundando) e mantém os erros típicos da versão anterior, então as perguntas que apontam para §7 continuam válidas. Acrescentada P16 (O8, interpretar a saída da IA na IA2, → §7). Total: 16.
