# Banco de perguntas — Aula 17.4 — Retorno de uma carteira

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 1.1 A1` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.4 da GRADE ("calcular o retorno ponderado pelos pesos"; C-Pro I 4; v0 15.1), com o CFA IPS 2010 §4a (medição de desempenho) e com as aulas 1.1, 1.4, 3.10, 5.1, 11.7, 14.6 e 17.3.

**1. Conceitos**
- peso; retorno da carteira como média ponderada → §2, A1
- deriva dos pesos → §3, A2
- acumular e anualizar → A3
- retorno da carteira (cota) × retorno do investidor → A4

**2. Números e contas**
- média ponderada × média simples (C1: 9,84% × 9,22%) → §3
- um mês da C1 com retorno negativo → A1
- peso novo = peso × (1 + r) ÷ (1 + r carteira) → A2
- PRODUTO e (1 + r)^(12/n) − 1; retorno real → A3; aulas 1.1 A1, 1.4 §2
- método das cotas → A4

**3. Como fazer**
- foto mensal no último dia útil, antes do aporte → §5, A1
- SOMARPRODUTO e PRODUTO na planilha → A1, A3
- incluir proventos no valor final → A1; aula 11.7 A3

**4. Julgamento**
- usar os pesos do início de cada período → A1, A2
- líquido com líquido ao comparar (CDI bruto × FII isento) → A3; aula 3.10 A3
- retorno da cota julga a carteira; o do investidor julga o momento das decisões → A4
- olhar o conjunto antes das partes → §4

**5. Crenças erradas (e o caso que refuta)**
- "é a média dos retornos" → A5, §3
- "somar os meses" → A5, A3
- "saldo subiu = rendeu" → A5, A4
- "sem mexer, os pesos ficam" → A5, A2

**6. Casos reais**
- C1 em 12 meses (dez/2025–nov/2026): +9,84%, pesos 52,0/27,5/20,6 → §3
- C1 em 22 meses: 29,09% × 28,73%, 14,94% ao ano → A3
- aporte no BOVA11 antes de out/2026: +19,3% × +43,1% → A4

**7. Ligações**
- vem de: 1.1 (juros compostos), 1.4 (taxa real), 5.1 (cota), 11.7 (retorno total), 14.6 (fundo × investidor), 17.3 (camadas)
- vai para: 17.5 (risco da carteira); rebalanceamento (bloco D, menção)
- confunde-se com: média simples; variação do saldo

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar por que o retorno da carteira é uma média ponderada (§2)
- **O2** calcular pesos e retorno ponderado na mão e na planilha (A1, §3)
- **O3** calcular a deriva dos pesos e dizer suas consequências (A2)
- **O4** acumular e anualizar retornos e descontar a inflação (A3)
- **O5** diferenciar e calcular o retorno da cota e o do investidor (A4)
- **O6** refutar as crenças e conferir as contas de uma IA (A5, §7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Por que a média simples dos retornos dos ativos não é o retorno da carteira?
- *Gabarito:* porque cada retorno deve contar na proporção do dinheiro que estava nele; a média simples dá o mesmo peso a um investimento de R$ 1 mil e a um de R$ 100 mil. Só coincide quando os valores são iguais.
- *Erro típico:* "porque falta descontar o imposto".

**P2 · O2 · calcular · → §2, A1**
R$ 25 mil em A (+8%), R$ 15 mil em B (+16%) e R$ 10 mil em C (−6%). Calcule os pesos e o retorno da carteira, e confira pelos valores.
- *Gabarito:* pesos 50/30/20; 0,5 × 8 + 0,3 × 16 + 0,2 × (−6) = 4 + 4,8 − 1,2 = **7,6%**. Valores: 27.000 + 17.400 + 9.400 = 53.800 → 53.800 ÷ 50.000 − 1 = 7,6% ✓.
- *Erro típico:* média simples (6%).

**P3 · O2 · achar · → A1**
Na planilha, os pesos estão em B2:B6 e os retornos em C2:C6. Que fórmula dá o retorno da carteira? E onde você conseguiria o valor de cada ativo no início do mês?
- *Gabarito:* =SOMARPRODUTO(B2:B6;C2:C6). O valor vem da foto do último dia útil do mês anterior (posição na corretora / extrato da B3), antes de qualquer aporte.
- *Erro típico:* =MÉDIA(C2:C6).

**P4 · O2 · decidir · → A1; aula 11.7 A3**
Um fundo imobiliário da carteira caiu de R$ 100 para R$ 99 no mês e pagou R$ 0,90 de rendimento por cota. Que retorno você põe na conta do mês, e por quê?
- *Gabarito:* (99 + 0,90) ÷ 100 − 1 = **−0,1%**, e não −1%: o rendimento recebido faz parte do retorno; sem ele, o fundo parece pior do que foi.
- *Erro típico:* usar só a variação do preço.

**P5 · O3 · calcular · → A2**
Pesos no início do mês: 60% renda fixa, 40% ações. No mês, renda fixa +1%, ações +10%. Quais os pesos no fim do mês?
- *Gabarito:* carteira: 0,6 × 1 + 0,4 × 10 = 4,6%. Ações: 0,4 × 1,10 ÷ 1,046 ≈ **42,1%**; renda fixa: 0,6 × 1,01 ÷ 1,046 ≈ **57,9%**.
- *Erro típico:* somar 10 pontos ao peso das ações (50%).

**P6 · O3 · explicar · → A2**
Que duas consequências tem a deriva dos pesos, uma para a conta e outra para a estratégia?
- *Gabarito:* conta: o retorno de cada mês usa os pesos do início daquele mês; estratégia: a carteira escolhida vai virando outra, para o lado do que subiu (voltar aos pesos é o rebalanceamento).
- *Erro típico:* citar só a da conta.

**P7 · O4 · calcular · → A3; aula 1.1 A1**
Uma carteira teve +1,2%, +0,8%, −2,0% e +1,5% em quatro meses. Qual o acumulado? Qual a taxa ao ano equivalente?
- *Gabarito:* 1,012 × 1,008 × 0,98 × 1,015 − 1 ≈ 1,01471 − 1 ≈ **1,47%**; ao ano: 1,01471³ − 1 ≈ **4,5%**.
- *Erro típico:* somar os meses (1,5%) e multiplicar por 3: aqui os números ficam perto porque os retornos são pequenos, mas o caminho esquece os juros sobre juros e erra com retornos maiores (A3).

**P8 · O4 · calcular · → A3; aula 1.4 §2**
Uma carteira acumulou 31% em 30 meses, com inflação de 12% no período. Anualize o retorno nominal e calcule o retorno real do período.
- *Gabarito:* 1,31^(12/30) − 1 ≈ **11,4% ao ano**; real: 1,31 ÷ 1,12 − 1 ≈ **17,0%** no período.
- *Erro típico:* 31 ÷ 30 × 12 = 12,4% ao ano.

**P9 · O4 · decidir · → A3; aula 3.10 A3**
Sua carteira de fundos imobiliários (isentos) rendeu 11% no ano, e a do seu amigo, em CDB, 12,5% bruto, com 15% de IR. Quem rendeu mais?
- *Gabarito:* líquido com líquido: 12,5 × 0,85 = **10,6%** líquido no CDB, contra 11% isento. A sua rendeu mais, por pouco (e com mais risco).
- *Erro típico:* comparar 11% com 12,5%.

**P10 · O5 · calcular · → A4**
Você começou com R$ 20.000 (2.000 cotas a R$ 10). Quando a carteira valia R$ 22.000, aportou R$ 11.000. No fim, tinha R$ 30.000. Calcule o retorno da cota e o seu ganho em reais.
- *Gabarito:* cota no aporte: 22.000 ÷ 2.000 = R$ 11; cotas novas: 11.000 ÷ 11 = 1.000 → 3.000 cotas. Cota final: 30.000 ÷ 3.000 = R$ 10 → retorno da cota **0%**. Ganho em reais: 30.000 − 20.000 − 11.000 = **−R$ 1.000**.
- *Erro típico:* 30.000 ÷ 20.000 − 1 = +50%.

**P11 · O5 · diferenciar · → A4; aula 14.6 §3**
Diferencie o retorno da carteira (cota) e o retorno do investidor. Qual dos dois julga as suas decisões de quando aportar?
- *Gabarito:* a cota mede o que a carteira fez, sem o efeito dos aportes; o do investidor mede o que o dinheiro dele fez, com o momento das entradas e saídas. O do investidor julga o momento; a diferença entre os dois é o efeito de comportamento (Morningstar, aula 14.6).
- *Erro típico:* achar que são a mesma coisa com nomes diferentes.

**P12 · O5 · interpretar · → A4, §3**
No caso da aula, a cota do ETF subiu 43,1% e o investidor ganhou 19,3%. O ETF "rendeu mal para ele"? O que explica a diferença?
- *Gabarito:* não: o ETF rendeu 43,1%; a diferença vem do aporte de R$ 10 mil feito logo antes de outubro de 2026 (−10%), que pegou a queda com mais dinheiro dentro.
- *Erro típico:* culpar o ETF.

**P13 · O6 · refutar · → A5, A4**
"Meu saldo foi de R$ 80 mil para R$ 95 mil no ano: rendi quase 19%." Você aportou R$ 12 mil. Responda.
- *Gabarito:* o ganho foi 95 − 80 − 12 = R$ 3 mil; o retorno depende de quando foram os aportes (método das cotas), mas não é 19%: aporte não é rendimento.
- *Erro típico:* dividir 15 por 92 sem separar o aporte.

**P14 · O6 · refutar · → A5, A2**
"Montei 50/30/20 em janeiro e não mexi: continua 50/30/20." Responda com o caso da C1.
- *Gabarito:* os pesos andam: a C1, sem ajuste, estava em 47,4/31,1/21,5 em dez/2025 e 46,1/30,6/23,3 em jan/2026. O que sobe ganha peso.
- *Erro típico:* "só muda se eu aportar".

**P15 · O6 · interpretar · → IA1, A1**
A IA calculou o retorno de uma carteira com os pesos do fim do ano. Por que isso dá errado, e para que lado tende a errar?
- *Gabarito:* os pesos do fim já incorporam o desempenho (o que subiu pesa mais), então a conta dá peso extra a quem subiu e tende a **superestimar** o retorno; o certo são os pesos do início do período.
- *Erro típico:* achar que a diferença é desprezível.

**P16 · O6 · interpretar · → IA2, A3**
A IA anualizou um retorno médio mensal de 1,1% como 13,2% ao ano. O que está errado, e qual o número certo?
- *Gabarito:* multiplicou por 12 (juros simples); o certo é 1,011¹² − 1 ≈ **14,0%** ao ano (e, com a série real, acumular os meses pelo produto).
- *Erro típico:* aceitar por ser "aproximação".

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1 · O2: P2, P3, P4 · O3: P5, P6 · O4: P7, P8, P9 · O5: P10, P11, P12 · O6: P13, P14, P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** média ponderada em §2 e A1 (proventos: aula 11.7 A3); C1 em §3; deriva em A2; acumular, anualizar e real em A3 (aulas 1.1 A1, 1.4 §2, 3.10 A3); cotas e retorno do investidor em A4 (aula 14.6 §3); crenças em A5; IA no §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 2 · calcular 5 · achar 1 · diferenciar 1 · decidir 2 · refutar 2 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. Retornos da C1 e do aporte no BOVA11 calculados com COTAHIST e SGS lidos em 2026-12-16 ([análise], retorno de preço da cota, CDI bruto). CFA IPS 2010 §4a lido em 2026-12-16.
