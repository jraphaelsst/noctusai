# Banco de perguntas — Aula 17.22 — Rebalancear por calendário × por faixa

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 11.8 A2` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.22 da GRADE ("executar uma regra de rebalanceamento numa carteira histórica, com o custo e o imposto de cada venda"; C-Pro I 4; v0 15.5), com `08` §2 (linha M15 antiga: exercício com dados reais, checagem "executar a regra sem consulta"), `06` §3, o CFA IPS 2010 (item 4c), e com as aulas 3.2, 4.6, 6.9, 6.10, 11.7, 11.8, 14.2, 14.3, 17.4 e 17.9.

**1. Conceitos**
- para que serve: manter o risco escolhido, não aumentar o retorno → §2
- regra de calendário; regra de faixa (absoluta, relativa, mista) → §2, A1
- até onde voltar: alvo ou borda → A1
- rebalancear com aportes e proventos → §2, A4
- giro → A2

**2. Números e contas**
- pesos atuais, alvo em reais e ordens → A2
- disparo da faixa (absoluta e relativa) → A1, A3
- ganho na venda pela fração 1 − preço médio ÷ preço; 15% no ETF de ações → A4; aula 11.7 A5
- tarifas 0,030% por lado → A4; aula 4.6 A1
- meses de aporte para fechar um desvio → A4

**3. Como fazer**
- rodar a regra mês a mês numa planilha → A2, A3
- achar os preços (COTAHIST) e o CDI (SGS) → Exercício; aula 4.5 A3
- registrar cada rebalanceamento no diário → §5

**4. Julgamento**
- faixa larga quase nunca age numa carteira com muita renda fixa → A3
- calendário frequente gira mais sem mudar muito o risco → A2, A5
- comprar o que caiu é a parte difícil; a regra decide antes do medo → A3, A5
- rebalancear ≠ efeito disposição: regra e peso × emoção e preço pago → A5
- quem acumula quase nunca precisa vender → A4
- ETF de FII: imposto [não verificado], perguntar ao contador → A4

**5. Crenças erradas (e o caso que refuta)**
- "rebalancear aumenta o retorno" → §3, A5
- "rebalancear todo mês é mais seguro" → A2, A5
- "se subiu, vai continuar subindo" → A5
- "faixa larga é sempre melhor" → A3, A5

**6. Casos reais**
- C1 (50% CDI, 30% XFIX11, 20% BOVA11), fev/2025–nov/2026: sem rebalancear R$ 128.728; anual R$ 129.364; semestral R$ 129.317; ±5 pp nunca dispara; ±3 pp R$ 129.494 (jan/26 e out/26) → §3, A2, A3
- venda de BOVA11 em jan/2026: R$ 4.142, PM 123,00, preço 178,20, imposto ≈ R$ 192 → A4

**7. Ligações**
- vem de: 17.4 (pesos andam), 17.9 (pesos e tetos), 6.10 (vender e recomprar), 11.8 (imposto de ações), 14.3 (efeito disposição)
- vai para: 17.23 (comparar composições), 17.25 (a regra entra na política)
- confunde-se com: efeito disposição; "realizar lucro"; trocar de ativo

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar para que serve rebalancear (§2)
- **O2** diferenciar as regras e as suas escolhas (A1)
- **O3** executar uma regra numa carteira (pesos, alvo em reais, ordens, giro) (A2, A3)
- **O4** calcular o custo e o imposto de uma venda e rebalancear com aportes (A4)
- **O5** decidir diante do impulso e refutar as crenças (A3, A5)
- **O6** conferir uma simulação feita por IA (§7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Se rebalancear não promete mais retorno, por que fazer?
- *Gabarito:* para manter o risco que a política escolheu: sem rebalancear, o que sobe ganha peso e a carteira fica mais arriscada (ou menos) do que você decidiu.
- *Erro típico:* "para vender caro e comprar barato e ganhar mais".

**P2 · O2 · diferenciar · → §2, A1**
Diferencie a regra de calendário da de faixa, com uma vantagem e uma desvantagem de cada.
- *Gabarito:* calendário: datas fixas; simples; mas pode mexer sem precisar ou deixar passar um desvio grande. Faixa: só quando um peso sai da margem; mexe só quando precisa; mas exige olhar todo mês e, se larga, pode nunca agir.
- *Erro típico:* "faixa é olhar uma vez por ano".

**P3 · O2 · calcular · → A1**
Alvo: 35% em FII e 65% em renda fixa. Faixa relativa de 25%. Quais os limites de cada peso?
- *Gabarito:* FII: 35% ± 8,75 → 26,25% a 43,75%. Renda fixa: 65% ± 16,25 → 48,75% a 81,25%.
- *Erro típico:* somar 25 pontos (10% a 60%).

**P4 · O3 · calcular · → A2**
Carteira de R$ 150.000: renda fixa R$ 69.000, FII R$ 48.000, ações R$ 33.000. Alvo 50/30/20. Quais as ordens para voltar ao alvo, e qual o giro?
- *Gabarito:* alvos R$ 75.000 / 45.000 / 30.000 → comprar R$ 6.000 de renda fixa; vender R$ 3.000 de FII e R$ 3.000 de ações. Giro R$ 6.000.
- *Erro típico:* calcular o alvo sobre o valor inicial da carteira, não sobre o atual.

**P5 · O3 · interpretar · → A3**
Nos 22 meses da carteira C1, a faixa de ±5 pontos nunca disparou. O que isso diz sobre faixas largas?
- *Gabarito:* numa carteira com muita renda fixa e pesos pequenos em risco, os pesos raramente se afastam 5 pontos; a regra pode nunca agir. A largura da faixa decide quanto risco você aceita deixar andar.
- *Erro típico:* "então a faixa de 5 pontos é a melhor, porque não gasta nada".

**P6 · O3 · interpretar · → §3, A2**
Sem rebalancear, a C1 terminou com R$ 128.728; com a regra anual, R$ 129.364; com a semestral, R$ 129.317. O que concluir, e o que não concluir?
- *Gabarito:* as diferenças são pequenas (< R$ 800) e anteriores a custos e imposto; a semestral girou quase o dobro para o mesmo resultado. Não dá para concluir que uma regra "rende mais": a série é curta, e numa alta longa quem não rebalanceia termina com mais.
- *Erro típico:* "rebalancear anual é a melhor regra".

**P7 · O4 · calcular · → A4; aula 11.7 A5**
Venda de R$ 9.000 de ETF de ações, preço médio R$ 64, preço de venda R$ 90, num mês em que as vendas de ações somam R$ 9.000. Qual o imposto?
- *Gabarito:* fração de ganho 1 − 64 ÷ 90 ≈ 28,9% → ganho ≈ R$ 2.600; ETF de ações não tem a isenção de R$ 20 mil → 15% ≈ **R$ 390**.
- *Erro típico:* aplicar a isenção porque as vendas foram abaixo de R$ 20 mil.

**P8 · O4 · calcular · → A4**
Falta R$ 3.600 de renda fixa para o alvo. Você aporta R$ 800 por mês. Em quanto tempo o aporte fecha o desvio sem vender, supondo que os preços fiquem parados?
- *Gabarito:* 3.600 ÷ 800 = 4,5 → **5 meses** (na prática, o alvo em reais também sobe com os aportes, então pode levar um pouco mais).
- *Erro típico:* vender agora "para não perder tempo", pagando imposto à toa.

**P9 · O4 · achar · → A4; aula 4.6 A1**
Onde você confere (a) a tarifa da B3 de uma operação e (b) o preço médio de uma posição para calcular o ganho?
- *Gabarito:* (a) a tabela de tarifas da B3 e a nota de corretagem (0,030% por lado para o investidor comum em 2026); (b) a sua planilha de preço médio, conferida com as notas de corretagem (aula 4.6 A2, A3).
- *Erro típico:* usar o preço médio que a corretora mostra sem conferir eventos e custos.

**P10 · O4 · decidir · → A4**
Você recebeu R$ 1.400 de proventos dos FIIs, e os FIIs estão acima do peso; a renda fixa está abaixo. O que fazer com os proventos?
- *Gabarito:* pôr os proventos no que está abaixo do peso (renda fixa): rebalanceia sem vender e sem imposto (`06` §3).
- *Erro típico:* reinvestir automaticamente nos próprios FIIs, aumentando o desvio.

**P11 · O5 · decidir · → A3, A5**
A bolsa caiu 15% no mês, e a sua regra de faixa manda vender renda fixa e comprar bolsa. Um amigo diz: "espera estabilizar". O que você faz e por quê?
- *Gabarito:* segue a regra escrita: ela existe para decidir antes do medo; comprar o que caiu é exatamente o que ela prevê. Não garante acerto naquele mês; garante o risco escolhido. Registra no diário.
- *Erro típico:* esperar "estabilizar", o que é decidir pelo preço e pela emoção.

**P12 · O5 · diferenciar · → A5; aula 14.3 A1**
Diferencie rebalancear de efeito disposição.
- *Gabarito:* efeito disposição: vender o ganhador cedo e segurar o perdedor, por emoção e olhando o preço pago. Rebalancear: vender o que passou do peso e comprar o que ficou abaixo, por uma regra escrita antes, olhando o peso; a âncora é o peso-alvo.
- *Erro típico:* "são a mesma coisa, os dois vendem o que subiu".

**P13 · O5 · refutar · → A2, A5**
"Rebalancear todo mês é o mais seguro: a carteira fica sempre certinha." Responda.
- *Gabarito:* gira mais, paga mais custo e imposto e quase não muda o risco (na C1, a semestral girou quase o dobro da anual para o mesmo resultado); o controle de risco vem da faixa ou de uma frequência razoável.
- *Erro típico:* concordar porque "pesos exatos = risco exato".

**P14 · O5 · refutar · → §3, A5**
"Rebalancear é a forma de ganhar mais: vende caro, compra barato." Responda com o caso da aula.
- *Gabarito:* na C1, as diferenças ficaram abaixo de R$ 800 em 22 meses, antes de custos e imposto; numa alta longa, quem não rebalanceia termina com mais. O objetivo é o risco.
- *Erro típico:* citar só o mês de outubro de 2026, em que a compra depois da queda deu certo.

**P15 · O6 · interpretar · → IA1**
A IA calculou o rebalanceamento só com um aporte de R$ 5.000 usando os alvos em reais da carteira antes do aporte. O que está errado?
- *Gabarito:* o aporte entra no total: primeiro soma-se o aporte, depois se calcula o alvo em reais de cada classe, e o aporte vai para o que está abaixo.
- *Erro típico:* aceitar porque "o aporte é pequeno".

**P16 · O6 · interpretar · → IA2, A4**
Na simulação da IA, a venda de R$ 12.000 de um ETF de ações num mês sem outras vendas aparece "isenta (abaixo de R$ 20 mil)". O que corrigir?
- *Gabarito:* a isenção de R$ 20 mil vale só para ações no mercado à vista; cota de ETF de ações não tem isenção: 15% sobre o ganho, não sobre o valor vendido.
- *Erro típico:* corrigir para 15% sobre os R$ 12.000.

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3 · O3: P4, P5, P6 · O4: P7, P8, P9, P10 · O5: P11, P12, P13, P14 · O6: P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** para que serve e as regras em §2; escolhas e faixa relativa em A1; execução, alvo em reais e giro em A2; faixas no histórico em A3; imposto, tarifas, aportes e proventos em A4 (aulas 11.7 A5, 4.6 A1); disposição e crenças em A5 (aula 14.3 A1); IA no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta. Nenhuma pergunta cobra o imposto do ETF de FII ([não verificado]).
- **Contagem por tipo:** explicar 1 · calcular 4 · achar 1 · diferenciar 2 · decidir 2 · refutar 2 · interpretar 4. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. Simulações com dados reais (B3, BCB), conta nossa [análise]. Imposto da venda de ETF de FII [não verificado]. Cumpre as promessas das aulas 6.10, 14.3, README do M14 e README do M11.
