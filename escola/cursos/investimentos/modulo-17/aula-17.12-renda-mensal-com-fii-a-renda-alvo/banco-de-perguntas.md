# Banco de perguntas — Aula 17.12 — Renda mensal com FII: a renda-alvo

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 7.2 A4` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.12 da GRADE ("calcular o patrimônio necessário para uma renda mensal com um yield suposto, e o efeito de um corte de provento"; C-Pro I 2.6; `00` marcos; v0 9.1), com o caderno C-M6 "Decisões" (primeira carteira só de FIIs, renda mensal, pessoa física) e com as aulas 1.4, 6.7, 6.9, 7.2, 7.3, 7.5, 7.7, 7.9, 8.2 e 17.9.

**1. Conceitos**
- renda = patrimônio × yield; patrimônio = renda × 12 ÷ yield → §2
- yield suposto, não prometido; soma simples → §2; aula 7.2 A2
- composição de exemplo: só FIIs, renda mensal, pessoa física → §2; aula 6.9 A1
- renda nominal × renda real → A4

**2. Números e contas**
- tabela de marcos × yields → §3, A1
- a volta: renda de um patrimônio → §2, A1
- corte na carteira = peso × corte → A3
- meta com margem para cortes → A3
- renda real: taxa real e patrimônio → A4; aula 1.4 A1
- poder de compra em 5 e 10 anos → A4

**3. Como fazer**
- escolher o yield: passado × projetado, tela × recorrente, fôlego, prêmio → A2
- as fórmulas na planilha → A1

**4. Julgamento**
- três yields (otimista, base, prudente); a aula não escolhe → A2, §5
- yield muito acima do prêmio típico = risco cobrado → A2
- só rendimento; amortização é capital → A2; aula 6.7 A5
- o teto por fundo limita o efeito de um corte → A3; aula 17.9 A3

**5. Crenças erradas (e o caso que refuta)**
- "o fundo paga 14%, a meta está resolvida" → A5 (XPML11 −13%)
- "renda-alvo = patrimônio × DY da lista" → A2, A5
- "R$ 1.000 hoje = R$ 1.000 em 10 anos" → A4, A5
- "um fundo que paga bem basta" → A3, A5

**6. Casos reais**
- XPML11: R$ 0,92 → R$ 0,80 (nov/2026), −13% → §3, A3
- fundo do curso: DY 12m ≈ 13,9% × projetado ≈ 13,4% (R$ 8,53, 15/12/2026) → A2
- CDI líquido de hoje 11,60%; prêmio mediano 2023–2026 +1,36 → A2

**7. Ligações**
- vem de: 7.2, 7.3, 7.5, 7.7 (as réguas do yield), 7.9 (inflação no provento), 6.7, 6.9, 1.4, 8.2, 17.9 (teto)
- vai para: 17.13 (a renda mês a mês), 17.15 (reinvestir), 17.16 (carteira-modelo)
- confunde-se com: DY de um fundo; yield on cost

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar a relação renda–patrimônio–yield e por que o yield é suposto (§2)
- **O2** calcular o patrimônio de uma renda-alvo e a renda de um patrimônio (§2, A1)
- **O3** escolher e justificar o yield da conta com as réguas do módulo 7 (A2)
- **O4** calcular o efeito de cortes de provento na renda da carteira e a meta com margem (A3)
- **O5** diferenciar renda nominal de real e calcular o patrimônio da renda real (A4)
- **O6** refutar as crenças erradas e conferir a conta feita por uma IA (A5, §7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique por que a renda-alvo depende de duas alavancas e por que o yield da conta é "suposto".
- *Gabarito:* renda = patrimônio × yield; para uma renda dada, ou se tem mais patrimônio ou se supõe mais yield. O yield vem do que os fundos pagam, que muda (cortes, juros, vacância); ninguém o promete.
- *Erro típico:* tratar o DY como taxa contratada.

**P2 · O2 · calcular · → §2, A1**
Que patrimônio pede uma renda de R$ 1.800 por mês com yield de 12,5% ao ano? E qual a renda de R$ 64.000 ao mesmo yield?
- *Gabarito:* 1.800 × 12 = 21.600 ÷ 0,125 = **R$ 172.800**. Volta: 64.000 × 0,125 ÷ 12 ≈ **R$ 666,67** por mês.
- *Erro típico:* 1.800 ÷ 0,125 = 14.400 (esqueceu o × 12).

**P3 · O2 · calcular · → A1**
Para R$ 4.000 por mês, quanto muda o patrimônio entre yield de 9% e de 12%?
- *Gabarito:* 48.000 ÷ 0,09 ≈ R$ 533.333; 48.000 ÷ 0,12 = R$ 400.000 → diferença ≈ **R$ 133.333**.
- *Erro típico:* achar que 3 pontos de yield mudam só 3% do patrimônio.

**P4 · O3 · achar · → A2; aula 7.2 A4, aula 7.3 A2**
Para um fundo da sua carteira de exemplo, onde você acha (a) os proventos dos últimos 12 meses, (b) o último provento, (c) o que não é recorrente?
- *Gabarito:* (a) os 12 avisos de rendimento no Fundos.NET ou a tabela do relatório gerencial; (b) o último aviso; (c) no relatório gerencial, as receitas que não se repetem (venda de imóvel, ganho extraordinário), aula 7.3.
- *Erro típico:* usar o DY do site como recorrente.

**P5 · O3 · decidir · → A2; aula 7.5 A2**
Um fundo tem DY de tela de 15,5%, DY recorrente de 12,8% e payout de 12 meses sobre o recorrente de 112%. Que yield você põe na conta da renda-alvo, e por quê?
- *Gabarito:* no máximo o recorrente (12,8%) e, com payout acima de 100%, de preferência o prudente (≈ 11–12%): o fundo paga mais do que ganha, então o provento tende a cair até o recorrente. O de tela inclui o que não se repete.
- *Erro típico:* usar 15,5%.

**P6 · O3 · interpretar · → A2; aula 7.7 A5**
Um fundo de papel high grade mostra yield de 19% com CDI líquido de 11,60%. O que esse número sugere para a sua conta?
- *Gabarito:* prêmio de ~7,4 pontos, muito acima da mediana histórica (~1,4) e das faixas de high grade: o mercado está cobrando risco (crédito, desconto da cota), não dando um presente; não é um yield para supor na renda-alvo.
- *Erro típico:* "ótimo, preciso de menos patrimônio".

**P7 · O4 · calcular · → A3**
Sua carteira paga R$ 3.000 por mês. Um fundo com 25% dela corta 16% e outro com 15% corta 10%. Qual a nova renda?
- *Gabarito:* queda = 0,25 × 0,16 + 0,15 × 0,10 = 0,04 + 0,015 = 5,5% → 3.000 × 0,945 = **R$ 2.835**.
- *Erro típico:* somar os cortes (26%) e aplicar à carteira toda.

**P8 · O4 · calcular · → A3**
Você quer R$ 1.500 por mês mesmo com 20% de cortes na carteira, supondo yield de 11%. Que patrimônio?
- *Gabarito:* 18.000 ÷ (0,11 × 0,80) = 18.000 ÷ 0,088 ≈ **R$ 204.545** (sem margem: ≈ R$ 163.636).
- *Erro típico:* somar 20% ao patrimônio sem margem (≈ R$ 196.364): a margem divide o yield, não multiplica o patrimônio por 1,2.

**P9 · O4 · decidir · → A3; aula 17.9 A3**
Duas carteiras com a mesma renda: (A) 3 fundos de 33%; (B) 8 fundos de 12,5%. Um corte de 15% num fundo qualquer: qual protege mais a renda e o que isso tem a ver com o teto por fundo?
- *Gabarito:* A: 0,33 × 0,15 ≈ 5% de queda; B: 0,125 × 0,15 ≈ 1,9%. B protege mais; o teto por fundo é exatamente o limite dessa queda (peso máximo × corte possível).
- *Erro típico:* "dá no mesmo, a renda total é igual".

**P10 · O5 · diferenciar · → A4**
Diferencie renda nominal de renda real, com um exemplo numérico de 10 anos.
- *Gabarito:* nominal: os reais que entram; real: o poder de compra deles. Ex.: R$ 1.000 por mês fixos, inflação de 4,82% ao ano → em 10 anos compram o que hoje compram ~R$ 625.
- *Erro típico:* "renda real é a renda líquida de imposto".

**P11 · O5 · calcular · → A4; aula 1.4 A1**
Meta de R$ 2.000 por mês em dinheiro de hoje; yield 12%; inflação 5% ao ano. Patrimônio da meta real e da nominal?
- *Gabarito:* real = 1,12 ÷ 1,05 − 1 ≈ 6,67% → 24.000 ÷ 0,0667 ≈ **R$ 360.000**; nominal = 24.000 ÷ 0,12 = **R$ 200.000**.
- *Erro típico:* real por subtração (7%) → R$ 342.857.

**P12 · O5 · explicar · → A4; aula 7.9 A1**
Por que gastar todo o provento de um fundo de papel IPCA+ "come o capital aos poucos"?
- *Gabarito:* parte do provento (perto da inflação do período) só repõe o poder de compra perdido pelo capital; gastá-la deixa o capital com o mesmo valor nominal e menos poder de compra a cada ano.
- *Erro típico:* "o fundo devolve o capital no fim".

**P13 · O6 · refutar · → A5, §3**
"O fundo paga R$ 0,90 por cota há dois anos; faço a conta da minha renda com esse valor e está garantido." Responda com o caso da aula.
- *Gabarito:* provento constante não é garantia: o XPML11 pagou R$ 0,92 por ~29 meses acima do recorrente e cortou para R$ 0,80 (−13%). Use o recorrente, olhe o payout e o fôlego, deixe margem.
- *Erro típico:* "dois anos é histórico suficiente".

**P14 · O6 · refutar · → A5, A3**
"Para chegar mais rápido, coloco tudo no fundo que paga mais." Responda.
- *Gabarito:* concentração aumenta o efeito de um corte (peso × corte: 100% × 13% = −13% da renda) e yield alto costuma ser risco cobrado; o teto por fundo existe para isso.
- *Erro típico:* responder só "diversificar é bom", sem a conta.

**P15 · O6 · interpretar · → IA1**
A IA respondeu: "para R$ 600 por mês a 10% ao ano, você precisa de R$ 6.000". O que aconteceu?
- *Gabarito:* dividiu a renda mensal pelo yield anual e não multiplicou por 12: o certo é 600 × 12 ÷ 0,10 = **R$ 72.000**.
- *Erro típico:* aceitar por parecer "conta fechada".

**P16 · O6 · interpretar · → IA2, A4**
A IA calculou a meta real com "yield real = 11% − 4% = 7%". Por que isso é um erro, e qual o número certo para R$ 1.000 por mês?
- *Gabarito:* taxa real é por divisão (aula 1.4): 1,11 ÷ 1,04 − 1 ≈ 6,73% → 12.000 ÷ 0,0673 ≈ R$ 178.300 (com 7%, R$ 171.429: subestima o patrimônio).
- *Erro típico:* achar que a diferença é desprezível.

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3 · O3: P4, P5, P6 · O4: P7, P8, P9 · O5: P10, P11, P12 · O6: P13, P14, P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** fórmulas em §2 e A1; réguas do yield em A2 (aulas 7.2 A4, 7.3 A2, 7.5 A2, 7.7 A5); corte, margem e teto em A3 (aula 17.9 A3); nominal × real em A4 (aulas 1.4 A1, 7.9 A1); crenças e o caso XPML11 em §3 e A5; IA no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 2 · calcular 5 · achar 1 · diferenciar 1 · decidir 2 · refutar 2 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. Traz os marcos de `00` (como marcos de exemplo) e a decisão do caderno C-M6 (carteira só de FIIs, renda mensal, pessoa física) como composição de exemplo. [análise]: tabelas, efeito dos cortes, renda real; [exemplo]: Bia, yields e pesos.
