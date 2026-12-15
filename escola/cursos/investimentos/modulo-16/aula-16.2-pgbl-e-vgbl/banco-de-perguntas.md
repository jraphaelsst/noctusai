# Banco de perguntas — Aula 16.2 — PGBL × VGBL

> Documento interno do curso (skill `escola-conteudo-e-perguntas`). Ponteiros: `→ §n` = seção do roteiro desta aula; `→ An` = parte da seção "Aprofundando" (§6); `→ IA1`/`→ IA2` = partes do "Com a IA" (§7); `→ aula 3.2 §2` = aula anterior. Os números das perguntas são diferentes dos exemplos da aula.

## Mapa do assunto

Comparado com a linha 16.2 da GRADE ("dizer quem deduz no IR e sobre o que incide o imposto no resgate"; pré-requisitos 16.1 e 3.2; "a escrever") e com o Programa Detalhado ANBIMA C-Pro I v1.2, itens 3.3.1 (VGBL como acumulação de longo prazo), 3.3.4 e 3.3.4.1 (tributação do VGBL: fato gerador e base), 3.4.2–3.4.4 (tributação e benefício fiscal do PGBL, limites) e 3.4.6 (diferimento fiscal); com a Lei 9.532/1997 (art. 11), a Lei 9.250/1995 (arts. 8º e 10), a Lei 11.053/2004 (arts. 1º e 3º) e o Decreto 6.306/2007 (art. 22, redação do Decreto 12.499/2025).

**1. Conceitos**
- base de cálculo e dedução do IR → §2
- PGBL: dedução até 12%, declaração completa, contribuição ao INSS/regime próprio (exceção: aposentado ou pensionista desses regimes); IR sobre o valor total → §2
- VGBL: sem dedução; IR só sobre o rendimento → §2
- alíquota marginal → A1
- diferimento fiscal → A3
- IOF sobre aportes em VGBL acima de R$ 600 mil/ano (2026) → §3, A4

**2. Números e contas**
- limite = 12% × rendimentos tributáveis → A1
- economia = aporte (até o limite) × alíquota marginal → A1
- imposto anual pela tabela de 2026 (27,5% − R$ 10.904,66) → A1
- base do resgate: PGBL = valor total; VGBL = valor − aportes → A2
- IOF = 5% × (aportes do ano − 600 mil) → A4

**3. Como fazer**
- decidir pela árvore: declaração → contribuição → 12% → renda com imposto zero → A5
- simular no programa da Receita quando a renda cai na faixa de redução (R$ 60 mil a R$ 88,2 mil) → A1
- conferir o texto vigente do IOF antes de um aporte grande → A4

**4. Julgamento**
- a dedução só vale se a restituição for reinvestida e o resgate não for cedo → A3, A5
- excedente acima de 12% vai melhor no VGBL [análise] → A3
- comparar as duas pontas (entrada e saída), não só o resgate → A2

**5. Crenças erradas (e o caso que refuta)**
- "PGBL é sempre melhor porque deduz" → simplificada, sem INSS, renda com imposto zero (A5)
- "VGBL não paga imposto" → IR sobre o rendimento (A2, A5)
- "posso deduzir o PGBL na declaração simplificada" → Lei 9.250, art. 10 (A5)
- "a dedução é dinheiro de graça" → diferimento (A3, A5)

**6. Casos reais**
- Decreto 12.499/2025: IOF de 5% sobre aportes em VGBL acima de R$ 300 mil (2025, mesma seguradora) e R$ 600 mil (2026, todas) → §3
- tabela anual do IR de 2026 e a redução da Lei 15.270/2025 (imposto zero até R$ 60 mil) → A1

**7. Ligações**
- vem de: aula 16.1 (previdência aberta, PGBL/VGBL apresentados, → aula 16.1 §2, A3), aula 3.2 (imposto sobre o ganho e tabela regressiva da renda fixa, → aula 3.2 §2, A1)
- vai para: 16.3 (regimes e a alíquota de 10%), 16.4 (taxas e regras), 16.7 (a conta completa contra a régua), 17.21 (lugar na carteira; só menção)
- confunde-se com: limite de 12% × economia de 12%; base do resgate do PGBL × do VGBL; tabela regressiva da renda fixa (aula 3.2) × a da previdência (16.3)

**Lacunas encontradas e o que foi feito:** a regra de cálculo da redução da Lei 15.270 (antes ou depois das deduções) não foi verificada: a aula usa só casos fora da faixa e manda simular. O desfecho da ADC 96 não foi lido: a aula manda conferir o texto vigente.

## Objetivos

Ao final, o aluno consegue…
- **O1** explicar quem pode deduzir o PGBL e sobre o que incide o imposto no resgate de cada plano (§2, A2)
- **O2** calcular o limite e a economia de imposto de um aporte no PGBL (A1)
- **O3** explicar o diferimento e o papel da restituição (A3)
- **O4** calcular o IOF de aportes em VGBL em 2026 (§3, A4)
- **O5** decidir entre PGBL e VGBL pelo tipo de declaração e pela renda (A5)
- **O6** refutar as crenças erradas sobre PGBL e VGBL (A5)
- **O7** conferir explicações e contas de uma IA sobre PGBL e VGBL (§7)

## Banco de perguntas

**P1 · O1 · diferenciar · → §2**
Qual a diferença entre PGBL e VGBL na entrada (aporte) e na saída (resgate)?
- *Gabarito:* PGBL: o aporte deduz até 12% dos rendimentos tributáveis (declaração completa, com contribuição ao INSS/regime próprio); no resgate, IR sobre o valor total. VGBL: o aporte não deduz; no resgate, IR só sobre o rendimento.
- *Erro típico:* "o PGBL é para quem quer renda e o VGBL para quem quer resgatar" (o nome "benefício livre" vale para os dois; a diferença é o imposto).

**P2 · O1 · explicar · → §2**
Por que faz sentido que o PGBL pague imposto sobre o valor total no resgate?
- *Gabarito:* porque o aporte saiu da base do imposto na entrada (não pagou IR); o imposto adiado é cobrado na saída, sobre aporte e rendimento.
- *Erro típico:* "é uma punição por ter deduzido".

**P3 · O1 · calcular · → A2**
Você aportou R$ 8.000 num VGBL e R$ 8.000 num PGBL; no resgate, cada um vale R$ 19.000. Sobre quanto incide o IR em cada um?
- *Gabarito:* VGBL: R$ 19.000 − 8.000 = **R$ 11.000**; PGBL: **R$ 19.000**.
- *Erro típico:* usar a mesma base para os dois.

**P4 · O2 · calcular · → A1**
Rendimentos tributáveis de R$ 140.000 em 2026, declaração completa, contribui para o INSS, base termina na faixa de 27,5%. Qual o limite do PGBL e quanto de imposto deixa de pagar com o aporte no limite?
- *Gabarito:* 12% × 140.000 = **R$ 16.800**; 27,5% × 16.800 = **R$ 4.620**.
- *Erro típico:* responder que economiza 12% da renda (R$ 16.800).

**P5 · O2 · interpretar · → A1**
Um simulador mostra: "base R$ 110.000 → IR R$ 19.345,34; base R$ 96.800 → IR R$ 15.715,34". Qual foi o aporte no PGBL e qual a alíquota da economia?
- *Gabarito:* aporte = 110.000 − 96.800 = R$ 13.200 (12% de 110 mil); economia = R$ 3.630 = 27,5% × 13.200: a alíquota marginal.
- *Erro típico:* dividir a economia pela renda (3,3%) e chamar de alíquota.

**P6 · O2 · decidir · → A1, A5**
Uma pessoa tem R$ 55 mil de rendimentos tributáveis em 2026 e faz a declaração completa. Vale abrir um PGBL pelo desconto?
- *Gabarito:* não pelo desconto: até R$ 60 mil no ano, a redução da Lei 15.270 já zera o imposto de 2026; não há o que deduzir. Se quiser previdência, o VGBL cobra imposto só sobre o ganho.
- *Erro típico:* "sim, todo mundo que declara completo ganha com o PGBL".

**P7 · O3 · explicar · → A3**
O que é diferimento fiscal e por que ele pode ser vantajoso?
- *Gabarito:* adiar o imposto para o resgate; vantagem: o valor do imposto rende enquanto isso (se a restituição for investida) e a alíquota na saída pode ser menor que a da entrada.
- *Erro típico:* "é isenção do imposto".

**P8 · O3 · decidir · → A3**
Você recebeu R$ 4.000 de restituição graças ao PGBL. Pela aula, o que fazer com ela para a escolha do PGBL fazer sentido?
- *Gabarito:* investir (por exemplo, de volta na previdência ou num investimento de longo prazo); se gastar, a vantagem do diferimento encolhe.
- *Erro típico:* "não importa, a economia já aconteceu".

**P9 · O3 · refutar · → A3**
"Ponho R$ 30 mil no PGBL, mesmo meu limite sendo R$ 18 mil: o que passa só não deduz, nenhum problema." Responda.
- *Gabarito:* os R$ 12 mil acima do limite não deduzem, mas, no resgate, o IR do PGBL incide sobre o valor total, inclusive sobre esse excesso; o excedente vai melhor num VGBL, que só tributa o ganho ([análise] da aula a partir da lei).
- *Erro típico:* aceitar.

**P10 · O4 · calcular · → A4**
Em 2026, uma pessoa aporta R$ 380 mil num VGBL de uma seguradora e R$ 320 mil num VGBL de outra. Quanto de IOF?
- *Gabarito:* soma 700 mil; 5% × (700 − 600) mil = **R$ 5.000**.
- *Erro típico:* olhar cada seguradora separada (nenhuma passa de 600 mil) e dizer zero.

**P11 · O4 · achar · → §3, A4**
Onde você confere a regra do IOF do VGBL em vigor antes de um aporte grande, e o que observa na página?
- *Gabarito:* no Decreto 6.306/2007 compilado, no Planalto (art. 22, § 1º); observar a redação vigente (Decreto 12.499/2025) e as remissões ("Vide Decreto Legislativo 176/2025", "Vide ADC 96"), sinal de que a regra foi contestada.
- *Erro típico:* confiar numa notícia ou na regra de 2025.

**P12 · O5 · decidir · → A5**
Um autônomo que não contribui para o INSS faz a declaração completa e quer previdência. PGBL ou VGBL?
- *Gabarito:* VGBL: sem contribuir para o INSS (e sem ser aposentado por ele ou por regime próprio), a dedução do PGBL não vale; ele pagaria IR sobre o total no fim sem ter deduzido.
- *Erro típico:* PGBL "porque declara completo".

**P13 · O5 · decidir · → A5, A3**
Rendimentos de R$ 120 mil, declaração completa, contribui para o INSS, quer aportar R$ 20 mil por ano. Como dividir?
- *Gabarito:* até 12% (R$ 14.400) no PGBL, se reinvestir a restituição e não for resgatar cedo; o excedente (R$ 5.600) no VGBL.
- *Erro típico:* tudo no PGBL.

**P14 · O6 · refutar · → §2, A5**
"VGBL é isento de imposto de renda." Responda.
- *Gabarito:* não: no resgate ou no benefício há IR sobre o rendimento; ele só não deduz na entrada.
- *Erro típico:* confundir "não deduz" com "não paga".

**P15 · O6 · refutar · → A5**
"Faço a declaração simplificada, mas vou lançar o PGBL como dedução." Responda.
- *Gabarito:* o desconto simplificado substitui todas as deduções (Lei 9.250, art. 10); o PGBL só deduz na completa.
- *Erro típico:* achar que a previdência é uma exceção.

**P16 · O7 · refutar · → IA1, IA2, A1, A4**
A IA disse: "No PGBL você economiza 12% da renda, e o IOF do VGBL só vale acima de R$ 300 mil por seguradora". Corrija as duas partes.
- *Gabarito:* 12% é o limite do aporte; a economia é o aporte vezes a alíquota marginal. E, desde 2026, o IOF vale acima de R$ 600 mil no ano, somando todas as seguradoras (R$ 300 mil por seguradora era a regra de 2025).
- *Erro típico:* aceitar uma das partes.

### Conferência nos dois sentidos (2026-12-15)
- **Todo objetivo tem pergunta:** O1: P1, P2, P3 · O2: P4, P5, P6 · O3: P7, P8, P9 · O4: P10, P11 · O5: P12, P13 · O6: P14, P15 · O7: P16.
- **Toda pergunta aponta seção que existe e ensina aquilo:** quem deduz e base do resgate em §2 e A2; limite, alíquota marginal, tabela de 2026 e renda com imposto zero em A1; diferimento, restituição e excedente em A3; IOF em §3 e A4 (onde conferir, remissões); escolha e crenças em A5; IA1 e IA2. O Aprofundando não usa nada que só o "Com a IA" apresenta.
- **Todo item do mapa tem seção:** sim.
- **Contagem por tipo:** explicar 2 · calcular 3 · achar 1 · diferenciar 1 · decidir 4 · refutar 4 · interpretar 1. **Total: 16.**
- **Teste da aula:** perguntas próprias, com números diferentes do banco (R$ 200 mil; simplificada; R$ 20 mil → R$ 50 mil).

## Revisão

- **2026-12-15 (v1):** primeira versão. Mapa em 7 camadas; objetivos O1–O7; banco de 16 perguntas. Escrita do zero (GRADE: "a escrever"). Fatos conferidos com a página aberta (lidos 2026-12-15): Lei 9.532/1997 (art. 11, § 5º), Lei 9.250/1995 (arts. 8º e 10), Lei 11.053/2004 (arts. 1º e 3º), Decreto 6.306/2007 (arts. 20 e 22), Decreto Legislativo 176/2025, Receita Federal (tabelas de 2026), Susep (perguntas e respostas), ANBIMA C-Pro I v1.2. Ficam [não verificado]: o desfecho da ADC 96 e a base da redução da Lei 15.270 (a aula evita a faixa).
