# Banco de perguntas — Aula 17.15 — Reinvestir: a regra e o efeito acumulado

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 1.1 A4` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 17.15 da GRADE ("escolher uma regra de reinvestimento e calcular o efeito acumulado em 10 anos"; C-Pro I 2.6; `06` §3; v0 9.4), com `06` §3 (inteira) e com as aulas 1.1, 1.4, 4.6, 6.9, 6.10, 11.3, 17.4, 17.9 e 17.12.

**1. Conceitos**
- três regras: gastar tudo, reinvestir tudo, reinvestir a parte da inflação → §2, A1
- reinvestir = aporte sem dinheiro novo → §2
- escrever a regra antes → §2, §5
- reinvestir abaixo do peso = rebalancear sem vender → A3

**2. Números e contas**
- provento → cotas novas, sobra de fração → §3, A4
- parte da inflação: patrimônio × inflação mensal → A1; aula 1.4 A1
- 10 anos mês a mês; planilha =VF; regra do 72 → A2; aula 1.1 A3, A4
- trazer a reais de hoje → A2
- quanto falta para o alvo; meses só com proventos → A3; aula 17.9 A1
- custo da B3 e da corretagem fixa → A4; aula 4.6 A1

**3. Como fazer**
- montar as três regras na planilha → A2
- distribuir o provento pelos abaixo do peso → A3
- dia fixo do mês; juntar proventos quando a corretagem é fixa → §5, A4

**4. Julgamento**
- nenhuma regra é a certa: depende de quando se precisa da renda → §2, §4
- A × C: mais gasto no começo × gasto real constante → A2
- quando esperar os proventos × aportar dinheiro novo → A3
- a regra se revê quando a lei muda → A4; aula 6.9 A4

**5. Crenças erradas (e o caso que refuta)**
- "só vale com muito dinheiro" → §3, A5
- "gastar tudo mantém a renda" → A2, A5
- "reinvestir no que mais subiu" → A3, A5
- "vender e recomprar para ajustar" → A4, A5; aula 6.10 A2

**6. Casos reais**
- fundo do curso: cota R$ 8,53, provento R$ 0,095 → 1.000 cotas viram 1.142 em 12 meses (simplificação) → §3
- Receita P&R IRPF 2026, perg. 708 (provento não muda o preço médio) → A4

**7. Ligações**
- vem de: 1.1 (juro composto), 1.4 (real), 4.6 (custos, preço médio), 6.9 e 6.10 (imposto), 11.3 (ações), 17.4 (anualizar), 17.9 (peso em reais), 17.12 (renda real)
- vai para: 17.16 (carteira-modelo para viver de renda)
- confunde-se com: rebalancear vendendo; aporte novo

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar as três regras e por que escrevê-las antes (§2, A1)
- **O2** calcular o efeito de cada regra em 10 anos, em reais de hoje (§3, A2)
- **O3** reinvestir no que está abaixo do peso e calcular quanto falta para o alvo (A3)
- **O4** contar os custos e o imposto do reinvestimento (A4)
- **O5** escolher uma regra pela finalidade (A2, §4)
- **O6** refutar as crenças erradas e conferir o trabalho de uma IA (A5, §7)

## Banco de perguntas

**P1 · O1 · explicar · → §2**
Explique as três regras de reinvestimento e o que cada uma faz com a renda real.
- *Gabarito:* gastar tudo: renda nominal parada, real caindo com a inflação; reinvestir tudo: patrimônio e renda crescem a juro composto, nada se gasta agora; reinvestir a parte da inflação: patrimônio e renda acompanham os preços, o gasto fica constante em reais de hoje.
- *Erro típico:* dizer que "gastar tudo" mantém a renda.

**P2 · O1 · calcular · → A1**
Patrimônio de R$ 90.000, yield de 1,1% ao mês, inflação de 0,4% ao mês. Na regra C, quanto reinveste e quanto gasta no primeiro mês?
- *Gabarito:* reinveste 90.000 × 0,4% = **R$ 360**; recebe R$ 990; gasta **R$ 630**.
- *Erro típico:* reinvestir 0,4% do provento (R$ 3,96) em vez de 0,4% do patrimônio.

**P3 · O2 · calcular · → §3**
Cota a R$ 9,40, provento de R$ 0,10 por cota, 2.000 cotas. Quantas cotas novas o provento compra e quanto sobra?
- *Gabarito:* provento R$ 200 → 21 cotas (R$ 197,40), sobra **R$ 2,60**.
- *Erro típico:* 200 ÷ 9,40 = 21,28 cotas (fração não existe).

**P4 · O2 · calcular · → A2; aula 1.1 A4**
R$ 200.000, reinvestindo tudo a 0,9% ao mês por 10 anos. Qual o patrimônio e qual a fórmula da planilha?
- *Gabarito:* =VF(0,9%;120;0;-200000) ≈ **R$ 586.098**.
- *Erro típico:* juro simples: 200.000 × (1 + 0,009 × 120) = R$ 416.000.

**P5 · O2 · calcular · → A2**
Uma renda de R$ 1.200 por mês, gasta inteira e sem reinvestir, com inflação de 4,82% ao ano. Quanto ela vale em reais de hoje daqui a 10 anos?
- *Gabarito:* 1.200 ÷ 1,0482^10 ≈ 1.200 ÷ 1,601 ≈ **R$ 749**.
- *Erro típico:* 1.200 × (1 − 0,0482 × 10) = R$ 622 (subtração simples).

**P6 · O2 · interpretar · → A2**
Na tabela de 10 anos da Bia, a regra A termina gastando R$ 937 em reais de hoje e a C, R$ 910. Por que isso não quer dizer que A e C "dão no mesmo"?
- *Gabarito:* A gastou mais no começo (R$ 1.500) e vem caindo; daí em diante continua caindo, enquanto C fica parada em R$ 910 real e tem patrimônio de R$ 240.178 (que acompanha a inflação) contra R$ 150.000 parados. É uma troca de gasto no tempo.
- *Erro típico:* olhar só o último mês.

**P7 · O3 · calcular · → A3; aula 17.9 A1**
Carteira de R$ 120.000, alvo 50/25/25. Hoje: R$ 66.000 · R$ 27.000 · R$ 27.000. Provento de R$ 1.200: onde vai, e quanto falta para o alvo depois?
- *Gabarito:* R$ 600 em cada um dos dois de 25% (abaixo: 22,5%); depois: 66.000 · 27.600 · 27.600 em R$ 121.200; alvo 60.600 · 30.300 · 30.300 → faltam **R$ 2.700** em cada um dos dois (e o primeiro está R$ 5.400 acima).
- *Erro típico:* dividir o provento pelos três fundos.

**P8 · O3 · decidir · → A3**
Um fundo está 15 pontos acima do peso e, só com proventos, voltar ao alvo levaria 4 anos. O que você considera?
- *Gabarito:* um aporte de dinheiro novo nos abaixo do peso acelera sem vender; vender só se o desvio violar um teto (aula 17.9) e contando o imposto da venda (20% sobre o ganho, aula 6.9 A2).
- *Erro típico:* vender logo o que está acima, sem contar o imposto.

**P9 · O4 · calcular · → A4; aula 4.6 A1**
Reinvestindo R$ 2.000 por mês, quanto custa uma compra com taxa da B3 de 0,030%? E com corretagem fixa de R$ 4,90 por ordem, quanto isso representa da compra?
- *Gabarito:* B3: R$ 0,60 por compra; corretagem: 4,90 ÷ 2.000 = **0,245%** por compra, oito vezes a taxa da B3. Com corretagem fixa, juntar proventos e comprar a cada dois ou três meses reduz o custo.
- *Erro típico:* achar que R$ 4,90 "não pesa".

**P10 · O4 · diferenciar · → A4; aula 4.6 A3**
Diferencie o efeito no preço médio de (a) receber um provento e (b) reinvesti-lo comprando cotas.
- *Gabarito:* (a) o provento não muda o preço médio (Receita, P&R IRPF 2026, perg. 708); (b) a compra muda: o preço médio passa a ser a média ponderada das compras, incluindo custos.
- *Erro típico:* abater o provento do preço médio.

**P11 · O4 · achar · → A4; aula 6.9 A1, A4**
Onde você confere se o provento que vai reinvestir é isento e se a regra pode mudar?
- *Gabarito:* as condições da isenção (cotas negociadas em bolsa, número de cotistas, participação máxima) na aula 6.9 A1 e no informe/regulamento do fundo; mudanças de lei (o PL 6.155/2026, aguardando sanção) nas notícias oficiais da Receita e do Planalto, como na aula 6.9 A4.
- *Erro típico:* supor que a isenção é permanente.

**P12 · O5 · decidir · → A2, §4**
Pessoa de 30 anos, sem precisar da renda pelos próximos 15 anos. E pessoa de 65, que precisa da renda já e quer que ela não perca poder de compra. Que regra serve a cada uma?
- *Gabarito:* a de 30 anos: reinvestir tudo (B), porque não precisa gastar agora e o efeito composto é maior no prazo longo; a de 65: reinvestir a parte da inflação (C), gastando o ganho real, para a renda real não cair.
- *Erro típico:* dar a mesma regra para as duas.

**P13 · O5 · explicar · → A1**
Explique a variante "reinvestir tudo até a renda chegar a uma meta" e dê uma vantagem e um risco dela.
- *Gabarito:* acumula até a renda atingir um valor (ex.: R$ 2.000) e então passa a gastar. Vantagem: chega à meta sem dinheiro novo. Risco: depois de passar a gastar tudo, a renda real volta a cair, se não reinvestir a parte da inflação.
- *Erro típico:* tratar a meta nominal como meta real.

**P14 · O6 · refutar · → A5, §3**
"Com R$ 5.000 não adianta reinvestir, o provento é pequeno demais." Responda.
- *Gabarito:* o efeito é percentual: com 1% ao mês, o patrimônio dobra em ~70 meses, seja de R$ 5.000 ou de R$ 500.000; no exemplo do fundo do curso, 1.000 cotas viraram 1.142 num ano. A sobra de fração é o único limite real, e ela só espera o mês seguinte.
- *Erro típico:* concordar porque "são poucos reais".

**P15 · O6 · interpretar · → IA1**
A IA calculou a regra B com "patrimônio final = 80.000 × (1 + 0,009 × 120)". O que está errado?
- *Gabarito:* é juro simples; reinvestir provento é juro composto: 80.000 × 1,009^120 ≈ R$ 234.439. E faltou trazer o resultado para reais de hoje.
- *Erro típico:* aceitar porque "a fórmula tem os números certos".

**P16 · O6 · interpretar · → IA2, A3, A4**
A IA sugeriu: "venda o fundo que está acima do peso e use o dinheiro, mais o provento, para comprar os outros; reinvestir provento gera imposto, então tanto faz". Quais os erros?
- *Gabarito:* (1) reinvestir provento isento não gera imposto (compra não é fato gerador); (2) vender o que está acima do peso gera imposto de 20% sobre o ganho e custo de venda; o caminho é o provento nos abaixo do peso (e aporte novo, se precisar acelerar).
- *Erro típico:* corrigir só um.

### Conferência nos dois sentidos (2026-12-16)
- **Todo objetivo tem pergunta:** O1: P1, P2 · O2: P3, P4, P5, P6 · O3: P7, P8 · O4: P9, P10, P11 · O5: P12, P13 · O6: P14, P15, P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** regras em §2 e A1; o fundo do curso e a fração em §3; a conta de 10 anos, reais de hoje e A × C em A2 (aula 1.1 A4); abaixo do peso em A3 (aula 17.9 A1); custos, preço médio e isenção em A4 (aulas 4.6 A1, A3; 6.9 A1, A4); crenças em A5; IA em §7.
- **Todo item do mapa tem seção:** sim. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Contagem por tipo:** explicar 2 · calcular 6 · achar 1 · diferenciar 1 · decidir 2 · refutar 1 · interpretar 3. **Total: 16.**

## Revisão

- **2026-12-16 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O6; banco de 16 perguntas. Traz `06` §3 (reinvestir proventos isentos; rebalancear com aportes no abaixo do peso; não vender para ajustar; guardar notas). [exemplo]: Bia (R$ 150.000, 1% ao mês, 10 anos) e a carteira de três fundos; [análise]: as simulações e o caso do fundo do curso com preço e provento constantes.
